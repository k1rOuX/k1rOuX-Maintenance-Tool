"""Programmes au démarrage : détection, désactivation réversible et fenêtre."""
import ctypes
import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote_plus

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel,
                             QMessageBox, QPushButton, QTextEdit, QTreeWidget,
                             QTreeWidgetItem, QVBoxLayout)
try:
    import winreg
except ImportError:  # hors Windows
    winreg = None

import affichage
import erreurs
from langues import t
import maj
import originaux
import systeme
from questions import oui_non

CV = r"Software\Microsoft\Windows\CurrentVersion"
CV32 = r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion"
SERVICES = r"SYSTEM\CurrentControlSet\Services"
APPROUVE = CV + r"\Explorer\StartupApproved" + "\\"
STORE = (r"Software\Classes\Local Settings\Software\Microsoft\Windows"
         r"\CurrentVersion\AppModel\SystemAppData")
HOTES = {"rundll32.exe", "cmd.exe", "powershell.exe", "wscript.exe", "cscript.exe", "mshta.exe"}
SENSIBLE = re.compile(r"defender|antivirus|security|firewall|eset|kaspersky|bitdefender|avast|\bavg\b|"
                      r"malwarebytes|norton|mcafee|sophos|nvidia|\bamd\b|intel|realtek|synaptics|"
                      r"\belan|driver|vpn", re.I)
# fichier des versions précédentes ; originaux.py garde maintenant ces réglages dans le registre
MEMOIRE = os.path.join(os.environ.get("LOCALAPPDATA", "."), "k1rOuX", "demarrage_original.json")


def cle(ruche, chemin, ecriture=False):
    racine = winreg.HKEY_LOCAL_MACHINE if ruche == "HKLM" else winreg.HKEY_CURRENT_USER
    if ecriture:
        return winreg.CreateKeyEx(racine, chemin, 0,
                                  winreg.KEY_READ | winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY)
    return winreg.OpenKey(racine, chemin, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY)


def valeurs(ruche, chemin):
    try:
        with cle(ruche, chemin) as k:
            return {n: v for n, v, _ in (winreg.EnumValue(k, i)
                                         for i in range(winreg.QueryInfoKey(k)[1]))}
    except OSError:
        return {}


def cle_absente(ruche, chemin):
    """Vrai seulement si Windows répond que la clé n'existe pas (pas en cas de refus)."""
    try:
        with cle(ruche, chemin):
            return False
    except FileNotFoundError:
        return True
    except OSError:
        return False


def sous_cles(ruche, chemin):
    try:
        with cle(ruche, chemin) as k:
            return [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    except OSError:
        return []


def executable(commande):
    texte = os.path.expandvars(str(commande)).strip()
    m = re.match(r'"([^"]+)"|(.+?\.(?:exe|bat|cmd|vbs|lnk))(?=\s|$)', texte, re.I)
    return (m.group(1) or m.group(2)) if m else texte


def editeur(chemin, champ="CompanyName"):
    """Texte inscrit dans le fichier (information déclarative, non vérifiée)."""
    try:
        version = ctypes.windll.version
        taille = version.GetFileVersionInfoSizeW(chemin, None)
        if not taille:
            return ""
        tampon = ctypes.create_string_buffer(taille)
        version.GetFileVersionInfoW(chemin, 0, taille, tampon)
        ptr, n = ctypes.c_void_p(), ctypes.c_uint()
        if not version.VerQueryValueW(tampon, "\\VarFileInfo\\Translation",
                                      ctypes.byref(ptr), ctypes.byref(n)) or not n.value:
            return ""
        lang, page = (ctypes.c_ushort * 2).from_address(ptr.value)
        if not version.VerQueryValueW(tampon, f"\\StringFileInfo\\{lang:04x}{page:04x}\\{champ}",
                                      ctypes.byref(ptr), ctypes.byref(n)) or not n.value:
            return ""
        return ctypes.wstring_at(ptr.value).strip()
    except (AttributeError, OSError):
        return ""


def element(type_, nom, commande, actif, **extra):
    fichier = executable(commande)
    societe = "" if os.path.basename(fichier).lower() in HOTES else editeur(fichier)
    e = {"type": type_, "nom": nom, "fichier": str(commande), "actif": actif,
         "editeur": societe, "microsoft": "microsoft" in societe.lower(), **extra}
    e["id"] = f"{type_}|{e.get('ruche', '')}|{e.get('sous', '')}|{e.get('chemin', '')}|{nom}"
    return e


def code_powershell(reponse):
    """Code Windows d'une erreur PowerShell, lu dans son identifiant (jamais traduit)."""
    if "CmdletizationQuery_NotFound" in reponse:  # tâche supprimée entre-temps
        return 2
    code = re.search(r"HRESULT 0x([0-9A-Fa-f]{8})", reponse)
    return int(code.group(1), 16) if code else None


def powershell(script, delai=60, **variables):
    try:
        r = subprocess.run(
            systeme.commande(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
                 + script]),
            capture_output=True, env={**os.environ, **variables}, timeout=delai,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:  # traité comme les autres échecs de lecture
        raise OSError(f"PowerShell : timeout ({delai} s)") from None
    if r.returncode:
        reponse = r.stderr.decode("utf-8", "replace")
        raise erreurs.EchecWindows(erreurs.phrase_utile(reponse) or f"PowerShell : code {r.returncode}",
                                   code_powershell(reponse), reponse)
    return r.stdout.decode("utf-8-sig", "replace")


def famille_paquet(e):
    return e["chemin"][len(STORE) + 1:].split("\\")[0]


def completer_editeurs(elements):
    """Applications du Store et raccourcis : l'éditeur n'est pas dans la commande."""
    store = [e for e in elements if e["type"] == "store"]
    if store:
        noms = interroger(LECTURE_EDITEURS_STORE, P=";".join({famille_paquet(e) for e in store}))
        for e in store:
            nom = noms.get(famille_paquet(e)) or ""
            if not nom.startswith("ms-resource:"):
                e["editeur"] = nom
    for e in elements:
        if e.get("sous") == "StartupFolder" and e["fichier"].lower().endswith(".lnk"):
            cible = interroger(LECTURE_RACCOURCI, F=e["fichier"]).get("cible")
            if cible and os.path.basename(cible).lower() not in HOTES:
                e["editeur"] = editeur(cible)
                e["microsoft"] = "microsoft" in e["editeur"].lower()


def detecter():
    """Retourne (éléments, lectures en échec) : une source en échec ne masque pas les autres.
    Lectures en échec : « tache », « service » ou « memoire » (réglages d'origine abîmés)."""
    liste, manques = [], []

    def manque(source, erreur):
        manques.append(source)
        erreurs.noter(f"Programmes au démarrage, {source} : {erreur!r}")

    def approuve(ruche, sous, nom):
        octets = valeurs(ruche, APPROUVE + sous).get(nom)
        return not (octets and octets[0] & 1)  # premier octet impair : désactivé

    for ruche, base, sous in (("HKCU", CV, "Run"), ("HKLM", CV, "Run"), ("HKLM", CV32, "Run32")):
        for nom, commande in valeurs(ruche, base + r"\Run").items():
            liste.append(element("approuve", nom, commande, approuve(ruche, sous, nom),
                                 ruche=ruche, sous=sous))
    for ruche, variable in (("HKCU", "APPDATA"), ("HKLM", "ProgramData")):
        dossier = os.path.join(os.environ.get(variable, ""),
                               r"Microsoft\Windows\Start Menu\Programs\Startup")
        if os.path.isdir(dossier):
            for nom in os.listdir(dossier):
                if nom.lower() != "desktop.ini":
                    liste.append(element("approuve", nom, os.path.join(dossier, nom),
                                         approuve(ruche, "StartupFolder", nom),
                                         ruche=ruche, sous="StartupFolder"))
    for paquet in sous_cles("HKCU", STORE):
        for tache in sous_cles("HKCU", f"{STORE}\\{paquet}"):
            chemin = f"{STORE}\\{paquet}\\{tache}"
            etat = valeurs("HKCU", chemin).get("State")
            if etat in (0, 1, 2):  # 3 et 4 sont imposés par une stratégie
                e = element("store", paquet.split("_")[0], tache, etat == 2, chemin=chemin)
                e["microsoft"] = paquet.startswith(("Microsoft.", "MicrosoftWindows."))
                liste.append(e)
    for ruche in ("HKCU", "HKLM"):
        for chemin in (CV + r"\RunOnce", CV + r"\Policies\Explorer\Run"):
            for nom, commande in valeurs(ruche, chemin).items():
                liste.append(element("lecture", nom, commande, True, ruche=ruche, chemin=chemin))
    winlogon = valeurs("HKLM", r"Software\Microsoft\Windows NT\CurrentVersion\Winlogon")
    for nom in ("Shell", "Userinit"):
        if nom in winlogon:
            liste.append(element("lecture", nom, winlogon[nom].rstrip(","), True, chemin="Winlogon"))
    # les deux recherches les plus longues sont lancées en même temps
    with ThreadPoolExecutor(max_workers=3) as groupe:
        complement = groupe.submit(completer_editeurs, list(liste))
        recherche_taches = groupe.submit(
            powershell,
            "$r=@(Get-ScheduledTask | Where-Object { $_.Triggers | Where-Object "
            "{ $_.CimClass.CimClassName -match 'LogonTrigger|BootTrigger' } } | ForEach-Object "
            "{ @{n=$_.TaskName; p=$_.TaskPath; c=\"$($_.Actions[0].Execute)\"; "
            "a=($_.State -ne 'Disabled'); k=\"$($_.Actions[0].ClassId)\"} }); ConvertTo-Json -InputObject $r -Compress")
        recherche_services = groupe.submit(
            powershell,
            "$r=@(Get-CimInstance Win32_Service -Filter \"StartMode='Auto'\" | ForEach-Object "
            "{ @{n=$_.Name; c=\"$($_.PathName)\"; d=[bool]$_.DelayedAutoStart} }); "
            "ConvertTo-Json -InputObject $r -Compress")
    try:
        sortie = recherche_taches.result()
        for x in json.loads(sortie or "[]"):
            commande = x["c"] or (composant(x["k"]) if x.get("k") else "")
            e = element("tache", x["n"], commande, x["a"], chemin=x["p"])
            e["microsoft"] = e["microsoft"] or x["p"].startswith("\\Microsoft\\")
            liste.append(e)
    except (OSError, ValueError) as erreur:
        manque("tache", erreur)
    try:
        sortie = recherche_services.result()
        for x in json.loads(sortie or "[]"):
            liste.append(element("service", x["n"], x["c"], True, differe=x["d"]))
    except (OSError, ValueError) as erreur:
        manque("service", erreur)
    complement.result()
    # les services passés en Manuel ne sont plus « Auto » : on les reprend de la mémoire
    connus = {e["id"] for e in liste}
    try:
        memoire = lire_memoire()
    except originaux.Abimes as erreur:
        manque("memoire", erreur)
    else:
        liste += [{**m["element"], "actif": False} for i, m in memoire.items()
                  if i not in connus and m["element"]["type"] == "service"
                  and not cle_absente("HKLM", f"{SERVICES}\\{m['element']['nom']}")]
    return liste, manques


def _valide(souvenir):
    return (isinstance(souvenir, dict) and "original" in souvenir
            and isinstance(souvenir.get("element"), dict)
            and {"id", "type", "nom"} <= souvenir["element"].keys())


def proteger():
    originaux.proteger(MEMOIRE, _valide)


def lire_memoire():
    """{identifiant : élément et état d'origine}. originaux.Abimes si elle est illisible."""
    return originaux.lire_protege(MEMOIRE, _valide)


def ecrire_memoire(memoire):
    originaux.ecrire_protege(MEMOIRE, memoire)


def etat_initial(e):
    if e["type"] == "approuve":
        octets = valeurs(e["ruche"], APPROUVE + e["sous"]).get(e["nom"])
        return octets.hex() if octets else None
    if e["type"] == "store":
        etat = valeurs("HKCU", e["chemin"]).get("State")
        if etat is None:  # application désinstallée depuis l'ouverture de la fenêtre
            raise FileNotFoundError(e["chemin"])
        return etat
    return e["actif"]


def modifier(e, actif, original=None):
    """original est fourni seulement lors d'une annulation."""
    annulation = original is not None or (e["type"] == "approuve" and actif is None)
    if e["type"] == "approuve":
        with cle(e["ruche"], APPROUVE + e["sous"], True) as k:
            if annulation and original is None:
                winreg.DeleteValue(k, e["nom"])
            else:
                octets = bytes.fromhex(original) if annulation else (
                    bytes([2 if actif else 3]) + bytes(11))
                winreg.SetValueEx(k, e["nom"], 0, winreg.REG_BINARY, octets)
    elif e["type"] == "store":
        with cle("HKCU", e["chemin"]):  # application désinstallée depuis : ne pas recréer sa clé
            pass
        with cle("HKCU", e["chemin"], True) as k:
            winreg.SetValueEx(k, "State", 0, winreg.REG_DWORD,
                              original if annulation else (2 if actif else 1))
    elif e["type"] == "tache":
        verbe = "Enable" if actif else "Disable"
        powershell(f"{verbe}-ScheduledTask -TaskName $env:TN -TaskPath $env:TP | Out-Null",
                   TN=e["nom"], TP=e["chemin"])
    elif e["type"] == "service":
        mode = ("delayed-auto" if e.get("differe") else "auto") if actif else "demand"
        r = subprocess.run([systeme.outil("sc.exe"), "config", e["nom"], "start=", mode], capture_output=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode:
            # les outils en ligne de commande répondent dans l'encodage « oem » de Windows
            reponse = r.stdout.decode("oem" if winreg else "utf-8", "replace")
            raise erreurs.EchecWindows(erreurs.phrase_utile(reponse) or f"sc.exe : code {r.returncode}",
                                       r.returncode, reponse)


def appliquer(changements):
    """Retourne (nombre de changements, échecs [(nom, erreur)]). SauvegardeImpossible si
    l'état d'origine n'a pas pu être enregistré : aucun changement n'est alors fait."""
    faisables, echecs = [], []
    try:
        memoire = originaux.reprendre_protege(MEMOIRE, _valide)
        for e, actif in changements:  # tout est mémorisé AVANT de modifier
            try:
                if e["id"] not in memoire:
                    memoire[e["id"]] = {"element": e, "original": etat_initial(e)}
                faisables.append((e, actif))
            except OSError as erreur:  # les autres changements sont faits quand même
                echecs.append((e["nom"], erreur))
        if faisables:
            ecrire_memoire(memoire)
    except OSError as erreur:
        raise erreurs.SauvegardeImpossible from erreur
    for e, actif in faisables:
        try:
            modifier(e, actif)
        except OSError as erreur:
            echecs.append((e["nom"], erreur))
    return len(changements), echecs


# codes de Windows : tâche introuvable, service inexistant
DISPARU = {"tache": 2, "service": 1060}


def annuler():
    """Retourne (nombre d'éléments à rétablir, échecs [(nom, erreur)])."""
    memoire, echecs = lire_memoire(), []
    total = len(memoire)
    for ident, m in list(memoire.items()):
        e, original = m["element"], m["original"]
        try:
            if e["type"] in ("approuve", "store"):
                modifier(e, None, original)
            else:
                modifier(e, original)
            del memoire[ident]
        except FileNotFoundError:
            del memoire[ident]  # la valeur n'existe déjà plus
        except (OSError, KeyError, TypeError, ValueError) as erreur:  # les autres sont rétablis
            if getattr(erreur, "code", None) == DISPARU.get(e.get("type"), ""):
                del memoire[ident]  # logiciel désinstallé depuis : plus rien à rétablir
            else:
                echecs.append((e["nom"], erreur))
    ecrire_memoire(memoire)
    return total, echecs


def fichier_reel(commande):
    """Chemin du fichier lancé, ou "" s'il est introuvable."""
    fichier = executable(commande)
    if fichier and not os.path.isabs(fichier):
        fichier = shutil.which(fichier) or ""
    return fichier if fichier and os.path.exists(fichier) else ""


def texte_indirect(texte):
    """Traduit les renvois « $(@fichier.dll,-101) » employés par Windows."""
    renvoi = re.match(r"\$\((@.+)\)$|(@.+,-\d+.*)$", texte)
    if renvoi:
        try:
            tampon = ctypes.create_unicode_buffer(1024)
            source = os.path.expandvars(renvoi.group(1) or renvoi.group(2))
            if ctypes.windll.shlwapi.SHLoadIndirectString(source, tampon, 1024, None) == 0:
                return tampon.value
        except (AttributeError, OSError):
            pass
    return texte


def composant(classe):
    """Fichier d'une tâche sans commande : elle appelle un composant de Windows."""
    for serveur in ("InprocServer32", "LocalServer32"):
        chemin = valeurs("HKLM", rf"Software\Classes\CLSID\{classe}\{serveur}").get("")
        if chemin:
            return str(chemin)
    return ""


LECTURE_TACHE = ("$t=Get-ScheduledTask -TaskName $env:TN -TaskPath $env:TP; $a=$t.Actions[0]; "
                 "ConvertTo-Json -Compress @{description=\"$($t.Description)\"; "
                 "commande=\"$($a.Execute) $($a.Arguments)\"; classe=\"$($a.ClassId)\"}")
LECTURE_SERVICE = ("$s=Get-CimInstance Win32_Service | Where-Object Name -eq $env:N; "
                   "ConvertTo-Json -Compress @{titre=\"$($s.DisplayName)\"; "
                   "description=\"$($s.Description)\"}")
LECTURE_STORE = ("$p=Get-AppxPackage | Where-Object PackageFamilyName -eq $env:P | "
                 "Select-Object -First 1; "
                 "$m=try { (Get-AppxPackageManifest $p).Package.Properties } catch { $null }; "
                 "ConvertTo-Json -Compress @{titre=\"$($m.DisplayName)\"; "
                 "description=\"$($p.Name)\"; dossier=\"$($p.InstallLocation)\"; "
                 "editeur=\"$($m.PublisherDisplayName)\"}")
LECTURE_EDITEURS_STORE = (
    "$v=$env:P -split ';'; $r=@{}; "
    "Get-AppxPackage | Where-Object { $v -contains $_.PackageFamilyName } | ForEach-Object "
    "{ try { $r[$_.PackageFamilyName]="
    "\"$((Get-AppxPackageManifest $_).Package.Properties.PublisherDisplayName)\" } catch {} }; "
    "ConvertTo-Json -Compress $r")
LECTURE_RACCOURCI = ("$l=(New-Object -ComObject WScript.Shell).CreateShortcut($env:F); "
                     "ConvertTo-Json -Compress @{cible=\"$($l.TargetPath)\"; "
                     "arguments=\"$($l.Arguments)\"}")
LECTURE_SIGNATURE = ("$s=Get-AuthenticodeSignature -LiteralPath $env:F; ConvertTo-Json -Compress "
                     "@{etat=\"$($s.Status)\"; sujet=\"$($s.SignerCertificate.Subject)\"}")


def interroger(script, **variables):
    try:
        return json.loads(powershell(script, delai=20, **variables) or "{}")
    except (OSError, ValueError):  # une information manquante n'empêche pas les autres
        return {}


def details(e):
    """Lecture seule, sans rien exécuter. Retourne (informations, fichier ou dossier)."""
    infos = {"editeur": e["editeur"]}
    commande, cible = e["fichier"], ""
    if e["type"] == "tache":
        lu = interroger(LECTURE_TACHE, TN=e["nom"], TP=e["chemin"])
        infos["emplacement"] = e["chemin"] + e["nom"]
        infos["description"] = texte_indirect(lu.get("description", ""))
        lancee = lu.get("commande", "").strip()
        if not lancee and lu.get("classe"):
            infos["composant"] = lu["classe"]
            lancee = composant(lu["classe"])
        commande = lancee or commande
    elif e["type"] == "service":
        lu = interroger(LECTURE_SERVICE, N=e["nom"])
        base = rf"SYSTEM\CurrentControlSet\Services\{e['nom']}"
        infos["emplacement"] = "HKLM\\" + base
        infos["description"] = "\n".join(filter(None, (lu.get("titre"), lu.get("description"))))
        # plusieurs services partagent svchost.exe : la bibliothèque les distingue
        bibliotheque = (valeurs("HKLM", base + r"\Parameters").get("ServiceDll")
                        or valeurs("HKLM", base).get("ServiceDll"))
        if bibliotheque:
            infos["bibliotheque"] = os.path.expandvars(str(bibliotheque))
            cible = fichier_reel(bibliotheque)
    elif e["type"] == "store":
        paquet = famille_paquet(e)
        lu = interroger(LECTURE_STORE, P=paquet)
        infos["emplacement"] = paquet
        # un « ms-resource:… » renvoie à un texte interne au paquet : illisible tel quel
        lisible = {c: v for c, v in lu.items() if v and not v.startswith("ms-resource:")}
        infos["description"] = lisible.get("titre") or lisible.get("description", "")
        infos["editeur"] = lisible.get("editeur") or e["editeur"]
        cible, commande = lu.get("dossier", ""), ""
    elif e.get("sous") == "StartupFolder":
        infos["emplacement"] = e["fichier"]
        if e["fichier"].lower().endswith(".lnk"):
            lu = interroger(LECTURE_RACCOURCI, F=e["fichier"])
            if lu.get("cible"):
                commande = f'"{lu["cible"]}" {lu.get("arguments", "")}'.strip()
    elif e.get("ruche"):
        base = e.get("chemin") or (CV32 if e.get("sous") == "Run32" else CV) + r"\Run"
        infos["emplacement"] = f"{e['ruche']}\\{base}"
    infos["commande"] = commande
    fichier = cible or fichier_reel(commande)
    if os.path.isfile(fichier):
        infos["fichier"] = fichier
        infos["produit"] = editeur(fichier, "FileDescription")
        infos["editeur"] = infos["editeur"] or editeur(fichier)
        signature = interroger(LECTURE_SIGNATURE, F=fichier)
        if signature:
            nom = re.search(r'CN=("[^"]+"|[^,]+)', signature.get("sujet", ""))
            infos["signature"] = (nom.group(1).strip('"') if nom else "",
                                  signature.get("etat") == "Valid")
    elif os.path.isdir(fichier):
        infos["fichier"] = fichier
    return infos, fichier


def montrer_dans_explorateur(chemin):
    """Ouvre le dossier et sélectionne le fichier, sans jamais le lancer."""
    option = "/select," if os.path.isfile(chemin) else ""
    subprocess.Popen('"%s" %s"%s"' % (systeme.outil("explorer"), option, chemin))


def texte_details(e, infos, langue, en_cours=False):
    lignes = [("det_nom", e["nom"]), ("det_description", infos.get("description", "")),
              ("det_produit", infos.get("produit", "")), ("det_editeur", infos.get("editeur", ""))]
    if "signature" in infos:
        signataire, valide = infos["signature"]
        lignes.append(("det_signature", t(langue, "sig_valide", s=signataire)
                       if valide else t(langue, "sig_absente")))
    lignes += [("det_source", t(langue, "src_" + e["type"])),
               ("det_etat", t(langue, "det_actif" if e["actif"] else "det_inactif")),
               ("det_emplacement", infos.get("emplacement", "")),
               ("det_composant", infos.get("composant", "")),
               ("det_commande", infos.get("commande", "")),
               ("det_bibliotheque", infos.get("bibliotheque", "")),
               ("det_fichier", infos.get("fichier")
                or t(langue, "recherche" if en_cours else "det_introuvable"))]
    return "\n\n".join(f"{t(langue, cle_texte)}\n{valeur}"
                       for cle_texte, valeur in lignes if valeur)


class Lecture(QThread):
    """Lit les détails d'un élément sans figer la fenêtre."""
    fini = pyqtSignal()

    def __init__(self, e, parent=None):
        super().__init__(parent)
        self.element, self.resultat = e, None

    def run(self):
        try:
            self.resultat = details(self.element)
        except Exception:  # la fenêtre garde au moins les informations déjà connues
            self.resultat = ({"editeur": self.element["editeur"]}, "")
        self.fini.emit()


class FenetreDetails(QDialog):
    def __init__(self, parent, langue, e, lecture):
        super().__init__(parent)
        self.langue, self.element, self.lecture, self.fichier = langue, e, lecture, ""
        self.setWindowTitle(f"{t(langue, 'details')} — {e['nom']}")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        affichage.dimensionner(self, 720, 480)
        disposition = QVBoxLayout(self)
        self.zone = QTextEdit()
        self.zone.setReadOnly(True)
        affichage.defiler_au_doigt(self.zone)
        disposition.addWidget(self.zone)
        bas = QHBoxLayout()
        boutons = []
        for texte, action in (
                ("ouvrir_dossier", lambda: montrer_dans_explorateur(self.fichier)),
                ("chercher_web", self.chercher),
                ("fermer", self.reject)):
            b = QPushButton(t(langue, texte))
            b.setAutoDefault(False)
            b.clicked.connect(action)
            bas.addWidget(b)
            if texte == "chercher_web":
                bas.addStretch()  # « Fermer » seul à droite
            boutons.append(b)
        self.bouton_dossier = boutons[0]
        self.bouton_dossier.setEnabled(False)
        disposition.addLayout(bas)
        boutons[2].setDefault(True)  # Entrée ferme la fenêtre, sans risque
        # ce que la liste sait déjà s'affiche tout de suite
        connu = {"editeur": e["editeur"],
                 "commande": "" if e["type"] == "store" else e["fichier"]}
        self.zone.setPlainText(texte_details(e, connu, langue, en_cours=True))
        lecture.fini.connect(self.completer)  # branché avant de tester : rien n'est manqué
        self.completer()

    def completer(self):
        if self.lecture.resultat is None:
            return
        infos, self.fichier = self.lecture.resultat
        self.zone.setPlainText(texte_details(self.element, infos, self.langue))
        self.bouton_dossier.setEnabled(bool(self.fichier))

    def chercher(self):
        # seuls le nom et le nom du fichier partent dans la recherche, jamais le chemin
        recherche = " ".join(filter(None, (self.element["nom"], os.path.basename(self.fichier))))
        maj.ouvrir("https://www.google.com/search?q=" + quote_plus(recherche))


class Analyse(QThread):
    fini = pyqtSignal(list, list)

    def run(self):
        try:
            self.fini.emit(*detecter())
        except Exception as e:
            erreurs.noter(f"Programmes au démarrage : {e!r}")
            self.fini.emit([], ["tout"])


class Modification(QThread):
    """Applique ou annule des changements ; une erreur est gardée pour la fenêtre."""
    fini = pyqtSignal()

    def __init__(self, fonction, arguments):
        super().__init__()
        self.fonction, self.arguments = fonction, arguments
        self.resultat = self.erreur = None

    def run(self):
        try:
            self.resultat = self.fonction(*self.arguments)
        except Exception as e:
            self.erreur = e
        self.fini.emit()


class FenetreDemarrage(QDialog):
    def __init__(self, parent, langue):
        super().__init__(parent)
        self.langue, self.elements, self.lignes = langue, [], []
        # détails déjà lus (jusqu'à « Actualiser ») et toutes les lectures lancées
        self.details_lus, self.lectures = {}, []
        self.modification = None  # changement en cours
        self.setWindowTitle(t(langue, "op_startup"))
        affichage.dimensionner(self, 1000, 600)
        layout = QVBoxLayout(self)
        self.info = QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.consigne = QLabel()
        self.consigne.setObjectName("consigne")
        self.consigne.setWordWrap(True)
        layout.addWidget(self.consigne)
        self.masquer = QCheckBox(t(langue, "masquer_ms"))
        self.masquer.setChecked(True)
        self.masquer.toggled.connect(self.filtrer)
        layout.addWidget(self.masquer)
        self.arbre = QTreeWidget()
        self.arbre.setRootIsDecorated(False)
        affichage.defiler_au_doigt(self.arbre)
        self.arbre.setHeaderLabels(t(langue, "colonnes").split("|"))
        self.arbre.setSortingEnabled(True)
        self.arbre.itemDoubleClicked.connect(lambda *_: self.voir_details())
        self.arbre.itemSelectionChanged.connect(self.selection_changee)
        layout.addWidget(self.arbre)
        bas = QHBoxLayout()
        self.boutons = []
        for texte, action in (("appliquer", self.valider), ("defaire", self.defaire),
                              ("details", self.voir_details), ("actualiser", self.analyser),
                              ("fermer", self.reject)):
            b = QPushButton(t(langue, texte))
            b.setAutoDefault(False)
            b.clicked.connect(action)
            bas.addWidget(b)
            if texte == "details":
                bas.addStretch()  # actions à gauche, le reste à droite
                self.bouton_details = b  # à part : il dépend de la sélection
            else:
                self.boutons.append(b)
        self.bouton_details.setEnabled(False)
        layout.addLayout(bas)
        self.boutons[3].setDefault(True)  # Entrée ferme la fenêtre, sans rien appliquer
        self.analyse = Analyse()
        self.analyse.fini.connect(self.remplir)
        self.analyser()

    def analyser(self):
        self.info.setText(t(self.langue, "recherche"))
        self.consigne.hide()
        for b in self.boutons[:3]:
            b.setEnabled(False)
        self.arbre.clear()
        self.lignes = []
        self.details_lus = {}
        self.analyse.start()

    def avis(self, manques):
        """Aide de la fenêtre, et avertissement si tout n'a pas pu être lu."""
        conseil = "💡 " + t(self.langue, "conseil_reessayer")
        if "tout" in manques:
            return f"❌ {t(self.langue, 'liste_echec')}\n{conseil}", ""
        lignes = []
        sources = [t(self.langue, "src_" + m) for m in manques if m != "memoire"]
        if sources:
            lignes += [f"⚠️ {t(self.langue, 'erreurs')} {', '.join(sources)}", conseil]
        if "memoire" in manques:
            lignes.append("⚠️ " + t(self.langue, "demarrage_abime"))
        return t(self.langue, "aide_fenetre"), "\n".join(lignes)

    def remplir(self, elements, manques):
        self.arbre.setSortingEnabled(False)
        for e in elements:
            sensible = SENSIBLE.search(f"{e['nom']} {e['editeur']} {e['fichier']}")
            ligne = QTreeWidgetItem([("⚠️ " if sensible else "") + e["nom"], e["editeur"],
                                     t(self.langue, "src_" + e["type"]), e["fichier"]])
            ligne.setToolTip(0, t(self.langue, "sensible") if sensible else "")
            ligne.setToolTip(3, e["fichier"])
            if e["type"] != "lecture":
                ligne.setCheckState(0, Qt.Checked if e["actif"] else Qt.Unchecked)
            self.arbre.addTopLevelItem(ligne)
            self.lignes.append((ligne, e))
        self.arbre.setSortingEnabled(True)
        self.arbre.sortItems(0, Qt.AscendingOrder)
        for i, largeur in enumerate((270, 180, 160)):
            self.arbre.setColumnWidth(i, largeur)
        self.filtrer()
        aide, alerte = self.avis(manques)
        self.info.setText(aide)
        self.consigne.setText(alerte)
        self.consigne.setVisible(bool(alerte))
        for b in self.boutons[:3]:
            b.setEnabled(True)
        self.boutons[1].setEnabled("memoire" not in manques)  # plus rien à annuler

    def element_selectionne(self):
        choix = self.arbre.selectedItems()
        return next((e for ligne, e in self.lignes if choix and ligne is choix[0]), None)

    def selection_changee(self):
        self.bouton_details.setEnabled(self.element_selectionne() is not None)

    def voir_details(self):
        e = self.element_selectionne()
        if not e:
            return
        lecture = self.details_lus.get(e["id"])
        nouvelle = lecture is None
        if nouvelle:
            lecture = self.details_lus[e["id"]] = Lecture(e)
            self.lectures.append(lecture)
        fenetre = FenetreDetails(self, self.langue, e, lecture)
        if nouvelle:
            lecture.start()
        fenetre.exec_()

    def filtrer(self):
        for ligne, e in self.lignes:
            ligne.setHidden(self.masquer.isChecked() and e["microsoft"])

    def confirmer(self, texte):
        return oui_non(self, self.windowTitle(), texte, self.langue)

    def valider(self):
        changements = [(e, ligne.checkState(0) == Qt.Checked) for ligne, e in self.lignes
                       if e["type"] != "lecture" and (ligne.checkState(0) == Qt.Checked) != e["actif"]]
        if not changements:
            return
        recap = "\n".join(f"{'☑' if a else '☐'} {e['nom']}" for e, a in changements)
        if self.confirmer(t(self.langue, "recap") + "\n\n" + recap):
            self.terminer(appliquer, changements)

    def defaire(self):
        if self.confirmer(t(self.langue, "confirmer_defaire")):
            self.terminer(annuler)

    def terminer(self, fonction, *arguments):
        """Modifie hors du fil graphique ; la fenêtre reste ouverte jusqu'à la fin."""
        self.info.setText(t(self.langue, "en_cours", nom=self.windowTitle()))
        self.occuper(True)
        self.modification = Modification(fonction, arguments)
        self.modification.fini.connect(self.conclure)
        self.modification.start()

    def occuper(self, actif):
        for element in (*self.boutons, self.arbre, self.masquer):
            element.setEnabled(not actif)
        self.bouton_details.setEnabled(not actif and self.element_selectionne() is not None)

    def conclure(self):
        travail, self.modification = self.modification, None
        travail.wait()  # terminé : il ne lui reste qu'à rendre la main
        self.occuper(False)
        try:
            if travail.erreur:
                raise travail.erreur
            total, echecs = travail.resultat
        except originaux.Abimes:
            self.annoncer(["❌ " + t(self.langue, "demarrage_abime")])
        except (OSError, erreurs.SauvegardeImpossible) as e:
            perdu = isinstance(e, erreurs.SauvegardeImpossible)
            titre = t(self.langue, "dns_sauvegarde_ko" if perdu else "operation_non")
            erreurs.noter(f"Programmes au démarrage : {e!r} {e.__cause__!r}")
            self.annoncer([f"❌ {titre}"] + erreurs.suite(self.langue, e.__cause__ if perdu else e))
        else:
            if echecs:
                icone = "❌" if len(echecs) == total else "⚠️"
                titre = f"{icone} {t(self.langue, 'demarrage_echecs', k=len(echecs), n=total)}"
                self.parent().rapports.append(erreurs.rapport(self.windowTitle(), echecs))
                self.annoncer(*([titre] + erreurs.expliquer(self.langue, echecs, "refus_demarrage", n)
                                + [t(self.langue, "rapport")] for n in (None, 15)))
            else:
                QMessageBox.information(self, self.windowTitle(), t(self.langue, "fait"))
        self.analyser()

    def annoncer(self, lignes, resume=None):
        """Échec : bloc titré dans le journal, puis fenêtre."""
        fenetre = self.parent()
        fenetre.ajouter_titre(self.windowTitle())
        fenetre.ajouter_log("\n".join(lignes))
        QMessageBox.information(self, self.windowTitle(), "\n".join(resume or lignes))

    def done(self, resultat):
        if self.modification:  # une modification n'est jamais abandonnée en route
            return
        affichage.laisser_finir(self.analyse, *self.lectures)
        super().done(resultat)
