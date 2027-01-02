"""Sécurité du PC en détail, et exclusions de Microsoft Defender.

L'application lit, explique et ouvre Sécurité Windows ; elle n'y change rien. Tout se passe sur le
PC : aucun élément exclu n'est envoyé ni écrit dans le journal."""
import ctypes
import os
import re
import stat
import sys

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

import affichage
import erreurs
import maj
from demarrage import RELAIS, bulle, propre
from gravite import ICONES, INFO, SURVEILLER
from langues import entier, lisible, t

MONTREES = 1000  # exclusions affichées dans la fenêtre, les plus importantes d'abord

# Chaque donnée est isolée : une lecture refusée n'efface pas les autres. Les exclusions d'abord : si
# elles étaient trop nombreuses, la sortie serait coupée par le début.
EXCLUSIONS = r"""$ErrorActionPreference='Stop'
function A($cle, $bloc) { try { & $bloc | ForEach-Object { "$cle|$_" } } catch {} }
A exclusion { $p = Get-MpPreference
  foreach ($c in 'Path','Process','Extension','IpAddress') {
    $p."Exclusion$c" | Where-Object { $_ } | ForEach-Object { "$c|$($_ -replace '[\r\n]',' ')" } }
  'lu|' }
"""
SCRIPT = EXCLUSIONS + r"""A boot { try { Confirm-SecureBootUEFI } catch [PlatformNotSupportedException] { 'absent' } }
A tpm { $m = Get-Tpm; "$($m.TpmPresent) $($m.TpmReady)" }
A tpmversion { (Get-CimInstance -Namespace root/cimv2/Security/MicrosoftTpm Win32_Tpm).SpecVersion.Split(',')[0].Trim() }
A disque { Get-CimInstance -Namespace root/cimv2/Security/MicrosoftVolumeEncryption Win32_EncryptableVolume | Where-Object DriveLetter -eq $env:SystemDrive | ForEach-Object { "$($_.ProtectionStatus) $($_.ConversionStatus) $($_.DriveLetter)" } }
A noyau { $d = Get-CimInstance -Namespace root/Microsoft/Windows/DeviceGuard Win32_DeviceGuard; "$($d.SecurityServicesRunning -join ',')/$($d.SecurityServicesConfigured -join ',')" }
A defender { (Get-MpComputerStatus).RealTimeProtectionEnabled }
A produit { Get-CimInstance -Namespace root/SecurityCenter2 AntiVirusProduct | ForEach-Object { "$($_.productState)|$($_.instanceGuid)|$($_.displayName)" }; 'lu' }
"""
DEFENDER = "{D68DDC3A-831F-4FAE-9E44-DA132C1ACF46}"  # le même dans toutes les langues
INTEGRITE = "2"  # « Intégrité de la mémoire », dans les listes de Win32_DeviceGuard

# ---------- exclusions à vérifier ----------
# D'après la liste de Microsoft, « Common mistakes to avoid when defining exclusions ». Ses dossiers
# d'applications n'y sont pas repris : un jeu ou un logiciel en ajoute souvent, à raison.

VARIABLES = {"%systemdrive%": "c:", "%systemroot%": r"c:\windows", "%windir%": r"c:\windows",
             "%programfiles%": r"c:\program files", "%programfiles(x86)%": r"c:\program files (x86)",
             "%programdata%": r"c:\programdata", "%allusersprofile%": r"c:\programdata",
             "%public%": r"c:\users\public", "%userprofile%": r"c:\users\x",
             "%appdata%": r"c:\users\x\appdata\roaming",
             "%localappdata%": r"c:\users\x\appdata\local",
             "%temp%": r"c:\windows\temp", "%tmp%": r"c:\windows\temp"}
TEMPORAIRE = re.compile(r"[a-z]:\\((windows\\)?te?mp|users\\[^\\]+\\appdata\\local(low)?\\temp)(\\.*)?")
# seulement ces dossiers entiers, pas ce qu'ils contiennent
LARGE = re.compile(
    r"\*?|[a-z]:(\\("
    r"users(\\[^\\]+(\\(desktop|documents|downloads|appdata(\\(local|locallow|roaming))?))?)?|"
    r"windows(\\(prefetch|syswow64|system32(\\(spool|catroot2))?))?|"
    r"programdata|program files( \(x86\))?))?|"
    r".+\\start menu\\programs\\startup")
TYPES_COURANTS = set(
    "* 7z bat bin cab cmd com cpl dll exe gif gz hta inf jar java job jpeg jpg js jse lnk msi ocx pif "
    "png ps1 py rar reg scr sys tar tmp url vbe vbs wsf zip".split())
# ils lancent d'autres programmes : ce que ceux-ci ouvrent ne serait plus analysé
OUTILS = RELAIS | {f"{nom}.exe" for nom in (
    "acrord32 addinprocess addinprocess32 addinutil bginfo cdb csi dbghost dbgsvc dnx dotnet excel fsi "
    "fsianycpu iexplore java javaw kd ntkd ntsd outlook powerpnt psexec python pythonw rcsi windbg "
    "winword wuauclt").split()}
MOTIFS = "temp", "large", "type", "outil"


def motif(genre, valeur):
    """Pourquoi cette exclusion est à vérifier, parmi MOTIFS ; "" si rien ne le demande."""
    texte = valeur.strip().strip('"').lower().replace("/", "\\")
    if genre == "Extension":
        return "type" if texte.lstrip("*.") in TYPES_COURANTS or texte == "*" else ""
    if genre == "IpAddress":
        return ""
    texte = re.sub(r"^\\\\[?.]\\", "", texte)
    for variable, dossier in VARIABLES.items():
        texte = texte.replace(variable, dossier)
    texte = re.sub(r"(\\+(\*(\.\*)?)?)+$", "", texte)  # « C:\ » et « C:\* » valent « C: »
    if TEMPORAIRE.fullmatch(texte):
        return "temp"
    if LARGE.fullmatch(texte):
        return "large"
    return "outil" if texte.rpartition("\\")[2] in OUTILS else ""


# ---------- lecture ----------

def analyser(sortie):
    """{clé: [valeurs]}"""
    donnees = {}
    for ligne in sortie.splitlines():
        cle, sep, valeur = ligne.partition("|")
        if sep:
            donnees.setdefault(cle, []).append(valeur.strip())
    return donnees


def exclusions(donnees):
    """([(genre, valeur)], cachées), ou None si Defender ne les a pas données."""
    lues, cachees, complet = {}, False, False
    for ligne in donnees.get("exclusion", ()):
        genre, _, valeur = ligne.partition("|")
        if genre == "lu":
            complet = True
        elif valeur.startswith("N/A"):  # « N/A: Administrators are not allowed to view exclusions »
            cachees = True
        else:
            lues[genre, valeur] = None
    return (list(lues), cachees) if complet else None


def lire(coeur, script=SCRIPT):
    """Une lecture en échec rend des valeurs absentes : le reste des informations s'affiche."""
    try:
        return analyser(coeur._powershell(script)[1])
    except (OSError, erreurs.SansReponse) as e:
        erreurs.noter(f"Sécurité du PC : {e!r}")
        return {}


def etat_du_chemin(chemin):
    """(type, présent). Seulement sur un disque de ce PC : interroger un autre ordinateur lui enverrait
    l'identité du compte."""
    dossier = chemin.endswith(("\\", "\\*"))
    inconnu = "dossier" if dossier else "chemin", None
    if not re.match(r"[a-z]:\\", chemin, re.I) or re.search("[*?%]", chemin):
        return inconnu
    if sys.platform == "win32" and ctypes.windll.kernel32.GetDriveTypeW(chemin[:3]) not in (2, 3, 6):
        return inconnu  # 2, 3 et 6 : amovible, fixe, en mémoire ; pas un lecteur réseau ou absent
    try:
        present = os.lstat(chemin)
    except (FileNotFoundError, NotADirectoryError):
        return inconnu[0], False
    except (OSError, ValueError):
        return inconnu
    return "dossier" if stat.S_ISDIR(present.st_mode) else "fichier", True


# ---------- résultat dans « Informations système » ----------

def antivirus(donnees):
    """(noms des autres antivirus actifs, Defender actif ou None, liste de Windows lue)."""
    produits = donnees.get("produit", [])
    actifs = {}
    for ligne in produits:
        etat, _, reste = ligne.partition("|")
        identifiant, _, nom = reste.partition("|")
        # 0x1000 : actif ; 0 : arrêté ; 0x2000 : en pause ; 0x3000 : expiré
        if etat.isdigit() and int(etat) & 0xF000 == 0x1000 and identifiant.upper() != DEFENDER:
            actifs[propre(nom) or "—"] = None
    return (list(actifs), {"True": True, "False": False}.get(donnees.get("defender", [""])[0]),
            "lu" in produits)


def examiner(coeur):
    """(lignes du journal, points à vérifier : « antivirus », « exclusions »)."""
    langue, donnees = coeur.langue, lire(coeur)
    lignes, a_voir = [], []

    def ajouter(cle, icone="", texte="—", aide="", **valeurs):
        """texte et aide : fin de la clé d'un texte ; « — » : Windows n'a rien donné."""
        nom = t(langue, "si_" + cle)
        valeur = texte if texte == "—" else t(langue, f"sec_{cle}_{texte}", **valeurs)
        # un symbole a la largeur de deux lettres : sans lui, deux espaces gardent l'alignement
        lignes.append(f"{icone} {nom:<22}: {valeur}" if icone else f"  {nom:<23}: {valeur}")
        if aide:
            lignes.append("💡 " + t(langue, f"sec_{cle}_aide_{aide}"))

    def lu(cle):
        return donnees.get(cle, [""])[0]

    ok, info, alerte = "✅", ICONES[INFO], ICONES[SURVEILLER]

    boot = {"True": (ok, "oui"), "False": (info, "non", "non"), "absent": (info, "absent", "absent")}
    ajouter("secureboot", *boot.get(lu("boot"), ()))

    tpm, version = lu("tpm"), lu("tpmversion")
    if tpm == "True True" and re.fullmatch(r"\d+(\.\d+)?", version):
        ajouter("tpm", ok, "version", v=lisible(langue, version))
    else:
        ajouter("tpm", *{"True True": (ok, "oui"), "True False": (info, "pas_pret", "non"),
                         "False False": (info, "absent", "non")}.get(tpm, ()))

    protege, _, suite = lu("disque").partition(" ")
    etat, _, lettre = suite.partition(" ")
    if protege == "1":
        disque = ok, "oui", "oui"
    elif protege == "0":
        disque = (info, *{"0": ("non", "non"), "1": ("suspendu", "suspendu")}.get(
            etat, ("partiel", "partiel") if etat in tuple("2345") else ("non_protege", "non")))
    else:
        disque = ()
    ajouter("disque", *disque, **({"disque": lisible(langue, lettre)} if disque else {}))

    actifs, sep, regles = lu("noyau").partition("/")
    if not sep:
        ajouter("noyau")
    elif INTEGRITE in actifs.split(","):
        ajouter("noyau", ok, "oui")
    elif INTEGRITE in regles.split(","):
        ajouter("noyau", info, "attente", "attente")
    else:
        ajouter("noyau", info, "non", "non")

    autres, defender, liste_lue = antivirus(donnees)
    if defender:
        ajouter("antivirus", ok, "defender")
    for nom in autres:
        ajouter("antivirus", ok, "autre", nom=lisible(langue, nom))
    if not defender and not autres:
        if defender is None and not liste_lue:
            ajouter("antivirus")
        else:
            ajouter("antivirus", alerte, "aucun" if defender is None else "arrete", "non")
            a_voir.append("antivirus")

    lues = exclusions(donnees)
    if autres and not defender:
        ajouter("exclusions", info, "inutiles")
    elif lues is None:
        ajouter("exclusions")
    else:
        elements, cachees = lues
        suspects = sum(bool(motif(*e)) for e in elements)
        n, m = entier(langue, len(elements)), entier(langue, suspects)
        if cachees:
            ajouter("exclusions", alerte, "cachees", "cachees")
        elif suspects:
            ajouter("exclusions", alerte, "verifier", "oui", n=n, m=m)
        elif elements:
            ajouter("exclusions", info, "nombre", "oui", n=n)
        else:
            ajouter("exclusions", ok, "aucune")
        if cachees or elements:
            a_voir.append("exclusions")
    # une simple information ne change pas le résultat, même si elle a son bouton
    graves = sum(ligne.startswith(alerte) for ligne in lignes)
    return lignes, tuple(a_voir), graves


# ---------- fenêtre ----------

class Lecture(QThread):
    fini = pyqtSignal(object)  # [(genre, valeur, type, présent)], cachées ; None en cas d'échec

    def __init__(self, langue):
        super().__init__()
        self.langue = langue

    def run(self):
        from core import CoreMaintenance  # pas en tête : core a besoin de ce module
        try:
            lues = exclusions(lire(CoreMaintenance(langue=self.langue), EXCLUSIONS))
            if lues:
                lues = [(*e, *decrire(*e)) for e in lues[0]], lues[1]
        except Exception as e:
            erreurs.noter(f"Exclusions de Defender : {e!r}")
            lues = None
        self.fini.emit(lues)


def decrire(genre, valeur):
    """(type, présent) d'une exclusion ; présent vaut None si la question n'a pas de sens."""
    if genre == "Extension":
        return "extension", None
    if genre == "IpAddress":
        return "adresse", None
    sorte, present = etat_du_chemin(valeur)
    return ("programme" if genre == "Process" else sorte), present


class FenetreExclusions(QDialog):
    """Ce que Defender n'analyse pas, les éléments à vérifier en premier. Rien ne s'y modifie."""

    def __init__(self, parent, langue):
        super().__init__(parent)
        self.langue = langue
        self.setWindowTitle(t(langue, "sec_titre"))
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        affichage.dimensionner(self, 820, 460)
        disposition = QVBoxLayout(self)
        self.info, self.consigne = QLabel(), QLabel()
        self.consigne.setObjectName("consigne")
        for texte in (self.info, self.consigne):
            texte.setWordWrap(True)
            disposition.addWidget(texte)
        self.arbre = QTreeWidget()
        self.arbre.setRootIsDecorated(False)
        self.arbre.setUniformRowHeights(True)
        self.arbre.setTextElideMode(Qt.ElideMiddle)  # le début et la fin d'un long chemin restent
        affichage.defiler_au_doigt(self.arbre)
        self.arbre.setHeaderLabels(t(langue, "sec_colonnes").split("|"))
        for i, largeur in enumerate((510, 140)):
            self.arbre.setColumnWidth(i, largeur)
        disposition.addWidget(self.arbre)
        bas = QHBoxLayout()
        self.boutons = {}
        for cle, action in (("sec_ouvrir_exclusions", lambda: maj.ouvrir(maj.EXCLUSIONS_WINDOWS)),
                            ("actualiser", self.lire), ("fermer", self.reject)):
            bouton = self.boutons[cle] = QPushButton(t(langue, cle))
            bouton.setAutoDefault(False)
            bouton.clicked.connect(action)
            bas.addWidget(bouton)
            if cle == "sec_ouvrir_exclusions":
                bas.addStretch()  # l'action à gauche, le reste à droite
        disposition.addLayout(bas)
        self.boutons["fermer"].setDefault(True)
        self.lecture = Lecture(langue)
        self.lecture.fini.connect(self.remplir)
        self.lire()

    def lire(self):
        self.info.setText(t(self.langue, "recherche"))
        self.consigne.hide()
        self.boutons["actualiser"].setEnabled(False)
        self.arbre.clear()
        self.lecture.start()

    def remplir(self, lues):
        def brut(texte, prete=propre):  # écrit par un autre programme
            return lisible(self.langue, prete(texte))

        elements, cachees = lues or ([], False)
        motifs = [motif(*e[:2]) for e in elements]
        ordre = sorted(range(len(elements)), key=lambda i: not motifs[i])  # garde l'ordre de Windows
        for i in ordre[:MONTREES]:
            _, valeur, sorte, present = elements[i]
            ligne = QTreeWidgetItem([
                ("⚠️ " if motifs[i] else "") + brut(valeur), t(self.langue, "sec_type_" + sorte),
                "—" if present is None else t(self.langue, "oui" if present else "non")])
            ligne.setToolTip(0, brut(valeur, bulle))
            self.arbre.addTopLevelItem(ligne)

        infos = [t(self.langue, "sec_info")]
        if len(elements) > MONTREES:
            infos.append(t(self.langue, "hosts_reste", n=entier(self.langue, MONTREES),
                           total=entier(self.langue, len(elements))))
        if elements:
            infos.append(t(self.langue, "sec_retirer"))
        elif lues and not cachees:
            infos.append(t(self.langue, "sec_vide"))
        self.info.setText("\n".join(infos))
        avis = [t(self.langue, "sec_avis_" + m) for m in MOTIFS if m in motifs]
        if cachees:
            avis.append(t(self.langue, "sec_avis_cachees"))
        if lues is None:
            avis.append(t(self.langue, "sec_illisible"))
        self.consigne.setText("\n".join("⚠️ " + a for a in avis))
        self.consigne.setVisible(bool(avis))
        self.boutons["actualiser"].setEnabled(True)

    def done(self, resultat):
        affichage.laisser_finir(self.lecture)
        super().done(resultat)
