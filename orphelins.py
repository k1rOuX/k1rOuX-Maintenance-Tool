"""Entrées orphelines du registre : détection prudente, sauvegarde, suppression, restauration.

Seules sont signalées les entrées qui désignent un programme dont l'absence est certaine."""
import base64
import ctypes
import hashlib
import json
import ntpath
import os
import re
from datetime import datetime

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (QDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton,
                             QTreeWidget, QTreeWidgetItem, QVBoxLayout)
try:
    import winreg
except ImportError:  # hors Windows
    winreg = None

import affichage
import erreurs
from demarrage import (CV, CV32, bulle, cle, cle_absente, nom_affiche, propre, sans_piege, sous_cles,
                       valeurs)
from langues import lisible, t
from questions import oui_non

DOSSIER = os.path.join(erreurs.DOSSIER, "sauvegardes_registre")
# réservé aux administrateurs : empreintes des sauvegardes, pour détecter toute modification
EMPREINTES = r"Software\k1rOuX\MaintenanceTool\Sauvegardes"
# variables qui ont la même valeur pour tous les comptes du PC
COMMUNES = {"allusersprofile", "commonprogramfiles", "commonprogramfiles(x86)",
            "commonprogramw6432", "programdata", "programfiles", "programfiles(x86)",
            "programw6432", "public", "systemdrive", "systemroot", "windir"}
EXTENSION = re.compile(r"\.(?:exe|com|bat|cmd|vbs|lnk|scr)(?=$|[\s,])", re.I)
EMPLACEMENTS = {  # type : (ruche, chemin)
    "desinstall": (("HKLM", CV + r"\Uninstall"), ("HKLM", CV32 + r"\Uninstall"),
                   ("HKCU", CV + r"\Uninstall")),
    "demarrage": (("HKCU", CV + r"\Run"), ("HKLM", CV + r"\Run"), ("HKLM", CV32 + r"\Run")),
    # une seule clé pour les programmes 32 et 64 bits : la lire sous CV32 la montrerait deux fois
    "apppaths": (("HKLM", CV + r"\App Paths"), ("HKCU", CV + r"\App Paths")),
}


def disque_fixe(chemin):
    try:
        return ctypes.windll.kernel32.GetDriveTypeW(chemin[:3]) == 3
    except (AttributeError, OSError):
        return False


def existe(chemin):
    try:
        os.stat(chemin)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:  # accès refusé, etc. : dans le doute, le fichier existe
        pass
    return True


def propre_au_compte(texte):
    """Vrai si une variable du texte peut changer d'un compte à l'autre (%LOCALAPPDATA%…)."""
    return any(v.lower() not in COMMUNES for v in re.findall("%([^%]+)%", texte))


def introuvable(commande, ruche):
    """Chemin du programme désigné s'il est absent à coup sûr, sinon None."""
    brut = str(commande or "").strip()
    if ruche == "HKLM" and propre_au_compte(brut):
        return None  # entrée de tous les comptes : le fichier peut exister pour un autre
    variantes = [brut]
    if "%programfiles%" in brut.lower():  # une application 32 bits vise l'autre dossier
        variantes.append(re.sub("%programfiles%", "%ProgramFiles(x86)%", brut, flags=re.I))
    candidats = []
    for texte in variantes:
        texte = ntpath.expandvars(texte)
        if texte.startswith('"'):
            candidats.append(texte[1:].split('"')[0])
        else:  # sans guillemets, plusieurs découpages sont possibles
            candidats += [texte[:m.end()] for m in EXTENSION.finditer(texte)]
    if not candidats:
        return None
    windows = os.environ.get("SystemRoot", r"C:\Windows").lower() + "\\"
    for chemin in candidats:
        bas = chemin.lower()
        # réseau, lecteur amovible, variable inconnue ou composant Windows : on ignore
        if (not re.match(r"[a-z]:\\", bas) or "%" in bas or not EXTENSION.search(bas)
                or bas.startswith(windows) or "\\windowsapps\\" in bas
                or not disque_fixe(chemin) or existe(chemin)):
            return None
    return candidats[0]


def detecter():
    elements = []
    for ruche, base in EMPLACEMENTS["desinstall"]:
        for sous in sous_cles(ruche, base):
            v = valeurs(ruche, f"{base}\\{sous}")
            # composants système, mises à jour et installations MSI : gérés par Windows
            if (not v.get("DisplayName") or v.get("SystemComponent") == 1
                    or v.get("WindowsInstaller") == 1 or v.get("ParentKeyName")):
                continue
            absent = introuvable(v.get("UninstallString"), ruche)
            dossier = ntpath.expandvars(str(v.get("InstallLocation") or "")).strip('" ')
            try:
                if not absent or (ruche == "HKLM" and propre_au_compte(
                        str(v.get("InstallLocation") or ""))) or (dossier and existe(dossier) and os.listdir(dossier)):
                    continue
            except OSError:
                continue
            elements.append({"type": "desinstall", "ruche": ruche, "chemin": f"{base}\\{sous}",
                             "valeur": None, "nom": str(v["DisplayName"]), "fichier": absent})
    for ruche, base in EMPLACEMENTS["demarrage"]:
        for nom, commande in valeurs(ruche, base).items():
            # une valeur nommée mais vide ne lance rien : reste d'un logiciel
            vide = bool(nom) and isinstance(commande, str) and not commande.strip()
            absent = "" if vide else introuvable(commande, ruche)
            if vide or absent:
                elements.append({"type": "demarrage", "ruche": ruche, "chemin": base,
                                 "valeur": nom, "nom": nom, "fichier": absent})
    for ruche, base in EMPLACEMENTS["apppaths"]:
        for sous in sous_cles(ruche, base):
            absent = introuvable(valeurs(ruche, f"{base}\\{sous}").get(""), ruche)
            if absent:
                elements.append({"type": "apppaths", "ruche": ruche, "chemin": f"{base}\\{sous}",
                                 "valeur": None, "nom": sous, "fichier": absent})
    return elements


# ---------- sauvegarde ----------

def lire_cle(ruche, chemin, seulement=None):
    """{"valeurs": [(nom, type, donnée)], "cles": {nom: même chose}}"""
    with cle(ruche, chemin) as k:
        sous, nombre = winreg.QueryInfoKey(k)[:2]
        contenu = [list(winreg.EnumValue(k, i)) for i in range(nombre)]
        noms = [winreg.EnumKey(k, i) for i in range(sous)]
    if seulement is not None:
        return {"valeurs": [[n, d, g] for n, d, g in contenu if n.lower() == seulement.lower()],
                "cles": {}}
    return {"valeurs": [[n, d, g] for n, d, g in contenu],
            "cles": {n: lire_cle(ruche, f"{chemin}\\{n}") for n in noms}}


def coder(donnee):
    return {"base64": base64.b64encode(donnee).decode()} if isinstance(donnee, bytes) else donnee


def decoder(donnee):
    return base64.b64decode(donnee["base64"]) if isinstance(donnee, dict) else donnee


def ligne_reg(nom, donnee, genre):
    def echapper(texte):
        return texte.replace("\\", "\\\\").replace('"', '\\"')

    gauche = "@" if nom == "" else f'"{echapper(nom)}"'
    if genre == 1 and "\n" not in str(donnee) and "\r" not in str(donnee):  # REG_SZ
        return f'{gauche}="{echapper(donnee or "")}"'
    if genre == 4:  # REG_DWORD
        return f"{gauche}=dword:{donnee or 0:08x}"
    if genre in (1, 2):
        octets = ((donnee or "") + "\0").encode("utf-16-le")
    elif genre == 7:  # REG_MULTI_SZ
        octets = ("".join(s + "\0" for s in donnee or []) + "\0").encode("utf-16-le")
    elif genre == 11:  # REG_QWORD
        octets = (donnee or 0).to_bytes(8, "little")
    else:
        octets = donnee or b""
    prefixe = "hex" if genre == 3 else f"hex({genre:x})"
    return f"{gauche}={prefixe}:" + ",".join(f"{o:02x}" for o in octets)


def texte_reg(entrees):
    lignes = ["Windows Registry Editor Version 5.00"]

    def ajouter(chemin, contenu):
        lignes.extend(["", f"[{chemin}]"])
        lignes.extend(ligne_reg(n, d, g) for n, d, g in contenu["valeurs"])
        for nom, sous in contenu["cles"].items():
            ajouter(f"{chemin}\\{nom}", sous)

    for e in entrees:
        racine = "HKEY_LOCAL_MACHINE" if e["ruche"] == "HKLM" else "HKEY_CURRENT_USER"
        ajouter(f"{racine}\\{e['chemin']}", e["contenu"])
    return "\r\n".join(lignes) + "\r\n"


def pour_json(contenu):
    return {"valeurs": [[n, coder(d), g] for n, d, g in contenu["valeurs"]],
            "cles": {n: pour_json(c) for n, c in contenu["cles"].items()}}


def sauvegarder(elements):
    """Écrit un .reg (lisible, importable à la main) et un .json ; retourne le .reg."""
    entrees = [{**e, "contenu": lire_cle(e["ruche"], e["chemin"], e["valeur"])} for e in elements]
    os.makedirs(DOSSIER, exist_ok=True)
    base = os.path.join(DOSSIER, f"registre_{datetime.now():%Y-%m-%d_%H%M%S_%f}")
    try:
        with open(base + ".reg", "w", encoding="utf-16", newline="") as f:
            f.write(texte_reg(entrees))
        octets = json.dumps([{**e, "contenu": pour_json(e["contenu"])} for e in entrees]).encode()
        with open(base + ".json", "wb") as f:
            f.write(octets)
        with cle("HKLM", EMPREINTES, True) as k:
            winreg.SetValueEx(k, os.path.basename(base), 0, winreg.REG_SZ,
                              hashlib.sha256(octets).hexdigest())
    except Exception:
        # sans son empreinte, elle serait « la dernière » tout en étant refusée
        for extension in (".reg", ".json"):
            try:
                os.remove(base + extension)
            except OSError:
                pass
        raise
    return base + ".reg"


# ---------- suppression et restauration ----------

def racine_de(ruche):
    return winreg.HKEY_LOCAL_MACHINE if ruche == "HKLM" else winreg.HKEY_CURRENT_USER


def verifier_droits(ruche, chemin):
    """OSError si Windows refuserait de supprimer la clé ou l'une de ses sous-clés."""
    # 0x10000 : droit de supprimer
    with winreg.OpenKey(racine_de(ruche), chemin, 0,
                        0x10000 | winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
        noms = [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    for nom in noms:
        verifier_droits(ruche, f"{chemin}\\{nom}")


def supprimer_cle(ruche, chemin):
    for sous in sous_cles(ruche, chemin):
        supprimer_cle(ruche, f"{chemin}\\{sous}")
    winreg.DeleteKeyEx(racine_de(ruche), chemin, winreg.KEY_WOW64_64KEY, 0)


def supprimer_entiere(e, contenu):
    """La clé et ses sous-clés, ou rien : un refus en route remet ce qui a été enlevé."""
    verifier_droits(e["ruche"], e["chemin"])
    try:
        supprimer_cle(e["ruche"], e["chemin"])
    except OSError:
        if cle_absente(e["ruche"], e["chemin"]):
            return  # enlevée au même moment par un autre programme
        try:
            completer(e["ruche"], e["chemin"], contenu)
        except OSError as erreur:  # la sauvegarde .reg reste importable à la main
            erreurs.noter(f"Entrées orphelines, remise de {e['chemin']} : {erreur!r}")
        raise


def completer(ruche, chemin, contenu):
    """Remet les seules clés absentes : ce qui existe encore n'est pas touché."""
    if cle_absente(ruche, chemin):
        ecrire(ruche, chemin, pour_json(contenu))
        return
    for nom, sous in contenu["cles"].items():
        completer(ruche, f"{chemin}\\{nom}", sous)


def identite(e):
    return e["ruche"], e["chemin"], e["valeur"]


def supprimer(choisis):
    """Revérifie, sauvegarde, puis supprime. Retourne (supprimées, fichier .reg,
    échecs [(nom, erreur)], laissées car elles ne sont plus orphelines)."""
    voulus = {identite(e) for e in choisis}
    elements = [e for e in detecter() if identite(e) in voulus]  # toujours orphelines ?
    restantes = {identite(e) for e in elements}
    laissees = [e for e in choisis if identite(e) not in restantes]
    if not elements:
        return [], "", [], laissees
    try:
        fichier = sauvegarder(elements)
    except (OSError, ValueError, TypeError) as erreur:  # rien n'est supprimé
        raise erreurs.SauvegardeImpossible from erreur
    faites, echecs = [], []
    for e in elements:
        try:
            if e["valeur"] is None:
                supprimer_entiere(e, lire_cle(e["ruche"], e["chemin"]))
            else:
                with cle(e["ruche"], e["chemin"], True) as k:
                    winreg.DeleteValue(k, e["valeur"])
            faites.append(e)
        except OSError as erreur:
            echecs.append((e["nom"], erreur))
    return faites, fichier, echecs, laissees


def ecrire(ruche, chemin, contenu):
    with cle(ruche, chemin, True) as k:
        for nom, donnee, genre in contenu["valeurs"]:
            winreg.SetValueEx(k, nom, 0, genre, decoder(donnee))
    for nom, sous in contenu["cles"].items():
        ecrire(ruche, f"{chemin}\\{nom}", sous)


class SauvegardeModifiee(ValueError):
    """Le fichier n'est plus celui que l'application a écrit."""


def lire_sauvegarde(nom):
    """Entrées de la sauvegarde. ValueError si elle a été modifiée."""
    with open(os.path.join(DOSSIER, nom + ".json"), "rb") as f:
        octets = f.read()
    if valeurs("HKLM", EMPREINTES).get(nom) != hashlib.sha256(octets).hexdigest():
        raise SauvegardeModifiee(nom)
    return json.loads(octets)


def absente(e):
    """Vrai si l'entrée manque dans le registre : la remettre n'écrase rien."""
    if e["valeur"] is not None:
        return e["valeur"] not in valeurs(e["ruche"], e["chemin"])
    try:
        with cle(e["ruche"], e["chemin"]):
            return False
    except FileNotFoundError:
        return True
    except OSError:  # accès refusé, etc. : dans le doute, elle existe
        return False


def prochaine_sauvegarde():
    """(nom, entrées à remettre) de la plus récente sauvegarde encore utile, sinon None.

    Une fois restaurée, une sauvegarde n'a plus rien à remettre : la précédente prend sa
    place. S'il ne reste qu'un fichier modifié, il est rendu sans entrées : restaurer()
    le refusera avec une explication."""
    try:
        noms = sorted((n[:-5] for n in os.listdir(DOSSIER) if n.endswith(".json")), reverse=True)
    except OSError:
        return None
    refusee = None
    for nom in noms:
        try:
            absentes = [e for e in lire_sauvegarde(nom) if absente(e)]
        except (OSError, ValueError, KeyError, TypeError):
            refusee = refusee or (nom, [])
            continue
        if absentes:
            return nom, absentes
    return refusee


def restaurer(nom):
    """Remet les entrées absentes et les retourne. ValueError si la sauvegarde a été modifiée."""
    remises = []
    for e in lire_sauvegarde(nom):
        if absente(e):
            ecrire(e["ruche"], e["chemin"], e["contenu"])
            remises.append(e)
    return remises


# ---------- fenêtre ----------

class Analyse(QThread):
    fini = pyqtSignal(list, str)

    def run(self):
        try:
            self.fini.emit(detecter(), "")
        except Exception as e:
            erreurs.noter(f"Entrées orphelines : {e!r}")
            self.fini.emit([], repr(e))


class FenetreOrphelins(QDialog):
    def __init__(self, parent, langue):
        super().__init__(parent)
        self.langue, self.lignes = langue, []
        self.setWindowTitle(t(langue, "op_orphans"))
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        affichage.dimensionner(self, 900, 500)
        layout = QVBoxLayout(self)
        avis = QLabel(t(langue, "orph_info"))
        avis.setWordWrap(True)
        layout.addWidget(avis)
        self.etat = QLabel()
        self.etat.setWordWrap(True)
        layout.addWidget(self.etat)
        self.arbre = QTreeWidget()
        self.arbre.setRootIsDecorated(False)
        affichage.defiler_au_doigt(self.arbre)
        self.arbre.setHeaderLabels(t(langue, "orph_colonnes").split("|"))
        self.arbre.itemChanged.connect(self.actualiser_boutons)
        layout.addWidget(self.arbre)
        bas = QHBoxLayout()
        self.boutons = []
        for texte, action in (("orph_supprimer", self.valider), ("orph_restaurer", self.defaire),
                              ("actualiser", self.analyser), ("fermer", self.reject)):
            b = QPushButton(t(langue, texte))
            b.setAutoDefault(False)
            b.clicked.connect(action)
            bas.addWidget(b)
            if texte == "orph_restaurer":
                bas.addStretch()  # suppression et restauration à gauche, le reste à droite
            self.boutons.append(b)
        layout.addLayout(bas)
        self.boutons[3].setDefault(True)  # Entrée ferme la fenêtre : ni suppression ni restauration
        self.analyse = Analyse()
        self.analyse.fini.connect(self.remplir)
        self.analyser()

    def analyser(self):
        self.etat.setText(t(self.langue, "recherche"))
        for b in self.boutons[:3]:
            b.setEnabled(False)
        self.arbre.clear()
        self.lignes = []
        self.analyse.start()

    def remplir(self, elements, erreur):
        def brut(texte, prete=propre):  # écrit par un autre programme
            return lisible(self.langue, prete(texte))

        for e in elements:
            emplacement = f"{e['ruche']}\\{e['chemin']}"
            vide = "" if e["fichier"] else t(self.langue, "orph_vide")
            ligne = QTreeWidgetItem([brut(nom_affiche(e)), t(self.langue, "orph_" + e["type"]),
                                     vide or brut(e["fichier"]),
                                     brut(emplacement.replace(CV, "…").replace(CV32, "…"))])
            ligne.setToolTip(0, brut(nom_affiche(e), bulle))
            ligne.setToolTip(2, vide or brut(e["fichier"], bulle))
            ligne.setToolTip(3, brut(emplacement, bulle))
            ligne.setCheckState(0, Qt.Unchecked)  # rien n'est coché d'office
            self.arbre.addTopLevelItem(ligne)
            self.lignes.append((ligne, e))
        for i, largeur in enumerate((220, 140, 270)):
            self.arbre.setColumnWidth(i, largeur)
        if erreur:  # détail technique : dans erreurs.log
            self.etat.setText(f"❌ {t(self.langue, 'liste_echec')}\n"
                              f"💡 {t(self.langue, 'conseil_reessayer')}")
        else:
            self.etat.setText("" if elements else t(self.langue, "orph_rien"))
        self.boutons[1].setEnabled(prochaine_sauvegarde() is not None)
        self.boutons[2].setEnabled(True)
        self.actualiser_boutons()

    def coches(self):
        return [e for ligne, e in self.lignes if ligne.checkState(0) == Qt.Checked]

    def actualiser_boutons(self, *_):
        self.boutons[0].setEnabled(bool(self.coches()))

    def confirmer(self, texte, entrees):
        noms = "\n".join([lisible(self.langue, nom_affiche(e)) for e in entrees[:15]]
                         + ["…"] * (len(entrees) > 15))
        return oui_non(self, self.windowTitle(), f"{texte}\n\n{noms}".strip(), self.langue)

    def annoncer(self, message, popup=None):
        """Bloc titré dans le journal, puis fenêtre de confirmation."""
        fenetre = self.parent()
        fenetre.ajouter_titre(t(self.langue, "op_orphans"))
        fenetre.ajouter_log(message)
        QMessageBox.information(self, self.windowTitle(), popup or message)

    def par_type(self, entrees):
        lignes = []
        for type_ in EMPLACEMENTS:
            noms = [nom_affiche(e) for e in entrees if e["type"] == type_]
            if noms:
                lignes.append(f"▸ {t(self.langue, 'orph_' + type_)} ({len(noms)})")
                lignes += [f"   • {nom}" for nom in noms]
        return lignes

    def non_supprimees(self, echecs, laissees, limite):
        """Pourquoi des entrées cochées sont encore là : échecs, puis entrées laissées exprès."""
        lignes = []
        if echecs:
            lignes = erreurs.expliquer(self.langue, echecs, "refus_orphelins", limite)
            lignes.append(t(self.langue, "rapport"))
        if laissees:
            lignes.append("🔵 " + t(self.langue, "orph_laissees", n=len(laissees)))
            lignes += [f"   • {nom_affiche(e)}" for e in laissees[:limite]]
            if limite and len(laissees) > limite:
                lignes.append("   …")
        return lignes

    def valider(self):
        choisis = self.coches()
        if not choisis:
            return
        if not self.confirmer(t(self.langue, "orph_confirmer", n=len(choisis)), choisis):
            return
        try:
            faites, fichier, echecs, laissees = supprimer(choisis)
            echecs = sans_piege(echecs)
        except (OSError, ValueError, TypeError, erreurs.SauvegardeImpossible) as e:
            sans_copie = isinstance(e, erreurs.SauvegardeImpossible)
            origine = e.__cause__ if sans_copie else e
            erreurs.noter(f"Suppression d'entrées orphelines : {origine!r}")
            titre = t(self.langue, "orph_sauvegarde_ko" if sans_copie else "orph_echec")
            self.annoncer("\n".join([f"❌ {titre}"] + erreurs.suite(self.langue, origine)))
        else:
            icone = "✅" if faites and not echecs else "⚠️" if faites else "❌" if echecs else "🔵"
            titre = f"{icone} " + (t(self.langue, "orph_supprime", n=len(faites)) if faites
                                   else t(self.langue, "orph_aucune"))
            suite = {limite: self.non_supprimees(echecs, laissees, limite) for limite in (None, 15)}
            if echecs:
                self.parent().rapports.append(erreurs.rapport(self.windowTitle(), echecs))
            sauvegarde = []
            if fichier:
                deux_points = "\u00a0: " if self.langue == "fr" else ": "
                sauvegarde = [f"💾 {t(self.langue, 'orph_sauvegarde')}{deux_points}{os.path.basename(fichier)}",
                              f"📁 {os.path.dirname(fichier)}"]
            self.annoncer("\n".join([titre] + self.par_type(faites) + suite[None] + sauvegarde),
                          "\n".join([titre] + suite[15] + sauvegarde))
        self.analyser()

    def defaire(self):
        sauvegarde = prochaine_sauvegarde()
        if not sauvegarde:
            return
        nom, entrees = sauvegarde
        if not self.confirmer(t(self.langue, "orph_confirmer_restaurer", nom=propre(nom)), entrees):
            return
        try:
            remises = restaurer(nom)
        except (OSError, ValueError, KeyError, TypeError) as e:
            erreurs.noter(f"Restauration du registre : {e!r}")
            if isinstance(e, SauvegardeModifiee):
                lignes = [t(self.langue, "orph_echec"), t(self.langue, "orph_modifiee")]
            else:
                lignes = [t(self.langue, "orph_restaurer_ko")] + erreurs.suite(self.langue, e)
            self.annoncer("❌ " + "\n".join(lignes))
        else:
            titre = f"✅ {t(self.langue, 'orph_restaure', n=len(remises))}"
            suivante = prochaine_sauvegarde()
            autres = ["🔵 " + t(self.langue, "orph_autres")] if suivante and suivante[1] else []
            self.annoncer("\n".join([titre] + self.par_type(remises) + [f"💾 {nom}.reg"] + autres),
                          "\n\n".join([titre] + autres))
        self.analyser()

    def done(self, resultat):
        affichage.laisser_finir(self.analyse)
        super().done(resultat)
