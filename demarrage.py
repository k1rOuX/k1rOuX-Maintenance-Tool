"""Programmes au démarrage : détection, désactivation réversible et fenêtre."""
import contextlib
import ctypes
import hashlib
import json
import ntpath
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.parse import quote_plus

from PyQt5.QtCore import QMimeData, Qt, QThread, pyqtSignal
from PyQt5.QtGui import (QColor, QFont, QFontMetrics, QTextBlockFormat, QTextCharFormat, QTextCursor,
                         QTextLength, QTextTableFormat)
from PyQt5.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel,
                             QMessageBox, QPushButton, QTextEdit, QTreeWidget,
                             QTreeWidgetItem, QVBoxLayout)
try:
    import winreg
except ImportError:  # hors Windows
    winreg = None

import affichage
from core import taille_lisible
import erreurs
from historique import date
from langues import lisible, par_phrases, t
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
WINLOGON = r"Software\Microsoft\Windows NT\CurrentVersion\Winlogon"
# jamais masqués, même lancés seuls : ils exécutent aussi ce que leurs réglages leur disent
HOTES = {"rundll32.exe", "cmd.exe", "powershell.exe", "wscript.exe", "cscript.exe", "mshta.exe"}
# outils de Windows qui lancent le programme écrit dans la commande : leur signature et leur
# éditeur ne disent rien de lui
RELAIS = HOTES | {f"{nom}.exe" for nom in (
    "svchost dllhost regsvr32 msiexec conhost explorer pwsh forfiles pcalua schtasks control hh runas "
    "wmic wsl bash wt ssh ftp cmstp msbuild installutil scriptrunner atbroker verclsid xwizard "
    "bitsadmin odbcconf").split()}
# dans la suite d'une commande : un chemin, une adresse ou un autre fichier
AUTRE_FICHIER = re.compile(
    r"\\|[a-z]:/|\.(?:exe|com|scr|pif|bat|cmd|psd?1|psm1|vb[se]?|jse?|ws[cfh]|hta|ms[cipt]|cpl|dll|"
    r"ocx|sys|inf|sct|xsl|xml|csproj|chm|lnk|url|jar|py|pyw|reg|txt|dat|bin|tmp)\b", re.I)
SEULE_BIBLIOTHEQUE = re.compile(r'(?:/d\s+)?"?([^",]+\.dll)"?,\s*#?\w+', re.I)
# Microsoft signe aussi en son nom des pilotes et des composants d'autres éditeurs
SIGNES_POUR_UN_TIERS = re.compile("Hardware Compatibility|3rd Party|Third Party", re.I)
# fin du nom d'un paquet du Store : Windows la calcule d'après le certificat de l'éditeur
PAQUETS_MICROSOFT = ("_8wekyb3d8bbwe", "_cw5n1h2txyewy")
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


class Valeurs(dict):
    """{nom : donnée}, cherché comme le fait Windows : « ServiceDLL » et « ServiceDll » désignent la
    même valeur. Une boucle donne les vrais noms, ceux qui servent à modifier ou à sauvegarder."""

    def _nom(self, nom):
        if super().__contains__(nom):
            return nom
        return next((n for n in self if n.lower() == nom.lower()), nom)

    def __contains__(self, nom):
        return super().__contains__(self._nom(nom))

    def __getitem__(self, nom):
        return super().__getitem__(self._nom(nom))

    def get(self, nom, defaut=None):
        return super().get(self._nom(nom), defaut)


def valeurs(ruche, chemin):
    try:
        with cle(ruche, chemin) as k:
            return Valeurs((n, v) for n, v, _ in (winreg.EnumValue(k, i)
                                                  for i in range(winreg.QueryInfoKey(k)[1])))
    except OSError:
        return Valeurs()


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


def arguments(commande):
    """Ce qui suit le programme dans la commande."""
    texte = os.path.expandvars(str(commande)).strip()
    return texte.removeprefix('"').removeprefix(executable(commande)).removeprefix('"').strip()


def fiche_version(chemin):
    """Informations de version du fichier, ou None s'il n'en contient pas."""
    version = ctypes.windll.version
    taille = version.GetFileVersionInfoSizeW(chemin, None)
    if not taille:
        return None
    tampon = ctypes.create_string_buffer(taille)
    return tampon if version.GetFileVersionInfoW(chemin, 0, taille, tampon) else None


def numero_version(chemin):
    """Le numéro que montre l'Explorateur : « 1.2.3.4 »."""
    try:
        tampon = fiche_version(chemin)
        ptr, n = ctypes.c_void_p(), ctypes.c_uint()
        if not tampon or not ctypes.windll.version.VerQueryValueW(
                tampon, "\\", ctypes.byref(ptr), ctypes.byref(n)) or n.value < 16:
            return ""
        haut, bas = (ctypes.c_uint32 * 4).from_address(ptr.value)[2:]
        return f"{haut >> 16}.{haut & 0xFFFF}.{bas >> 16}.{bas & 0xFFFF}"
    except (AttributeError, OSError):
        return ""


def editeur(chemin, champ="CompanyName"):
    """Texte inscrit dans le fichier (information déclarative, non vérifiée)."""
    try:
        version, tampon = ctypes.windll.version, fiche_version(chemin)
        if not tampon:
            return ""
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
    """L'éditeur est ajouté ensuite, par « reconnaitre »."""
    e = {"type": type_, "nom": nom, "fichier": str(commande), "actif": actif,
         "editeur": "", "microsoft": False, **extra}
    e["id"] = f"{type_}|{e.get('ruche', '')}|{e.get('sous', '')}|{e.get('chemin', '')}|{nom}"
    return e


def nom_court(chemin):
    return ntpath.basename(chemin).lower()


def bibliotheque_service(nom):
    """Fichier d'un service hébergé par svchost.exe, ou ""."""
    base = f"{SERVICES}\\{nom}"
    lues = valeurs("HKLM", base)
    trouvee = valeurs("HKLM", base + r"\Parameters").get("ServiceDll") or lues.get("ServiceDll")
    # service propre à un compte (« CDPUserSvc_3f2a1 ») : seul son modèle a une bibliothèque
    if not trouvee and lues.get("Type", 0) & 0x80:
        return bibliotheque_service(nom.rpartition("_")[0])
    return os.path.expandvars(str(trouvee or ""))


def complet(fichier):
    """Un nom écrit sans son dossier : Windows le cherche d'abord dans les siens."""
    if not ntpath.dirname(fichier):
        for dossier in (systeme.dossier_systeme(), systeme.dossier_windows()):
            if os.path.isfile(ntpath.join(dossier, fichier)):
                return ntpath.join(dossier, fichier)
    return fichier


def lance(commande, service=""):
    """(fichier vraiment lancé, suite de la commande qui reste à expliquer). Pour un service hébergé
    par svchost.exe, ou une fonction appelée par rundll32.exe, c'est la bibliothèque qui compte."""
    fichier, suite = complet(executable(commande)), arguments(commande)
    bibliotheque = ""
    if systeme.de_windows(fichier):
        if service and nom_court(fichier) == "svchost.exe":
            bibliotheque = bibliotheque_service(service)
        elif nom_court(fichier) == "rundll32.exe" and (seule := SEULE_BIBLIOTHEQUE.fullmatch(suite)):
            bibliotheque = seule[1].strip()
    return (complet(bibliotheque), "") if bibliotheque else (fichier, suite)


def est_relais(fichier, suite):
    """Un outil de Windows, qui lance un autre programme."""
    if nom_court(fichier) == "mscoree.dll":  # composant .NET : l'outil de Windows, pas le programme
        return True
    if not suite:
        return False
    # le nom d'origine, inscrit dans le fichier, trahit une copie renommée de cmd.exe
    origine = editeur(fichier, "OriginalFilename").lower().removesuffix(".mui")
    return (not RELAIS.isdisjoint((nom_court(fichier), origine))
            or systeme.de_windows(fichier) and AUTRE_FICHIER.search(suite) is not None)


def signes_microsoft(fichiers):
    """Ceux dont Windows confirme la signature, au nom de Microsoft."""
    lus = interroger(LECTURE_SIGNATURES, F="|".join(sorted(fichiers))) if fichiers else []
    return {x["f"] for x in lus if x["etat"] == "Valid"
            and not SIGNES_POUR_UN_TIERS.search(x["sujet"])
            # entre guillemets : un nom qui contient une virgule, donc pas le sien
            and re.search(r"(?:^|, )O=Microsoft Corporation(?:,|$)", re.sub('"[^"]*"', "", x["sujet"]))}


def reconnaitre(commandes):
    """commandes : [(élément, commande complète)]. Remplit l'éditeur du programme vraiment lancé.
    « microsoft » n'est vrai que si c'est sûr, car la liste masque ces éléments : n'importe quel
    programme peut écrire « Microsoft Corporation » dans son fichier."""
    a_verifier = []
    for e, commande in commandes:
        fichier, suite = lance(commande, e["nom"] if e["type"] == "service" else "")
        e["editeur"] = "" if est_relais(fichier, suite) else editeur(fichier)
        e["microsoft"] = False
        if ("microsoft" in e["editeur"].lower() and ntpath.isabs(fichier)
                and nom_court(fichier) not in HOTES and not AUTRE_FICHIER.search(suite)):
            e["microsoft"] = systeme.de_windows(fichier)
            if not e["microsoft"]:
                a_verifier.append((e, fichier))
    signes = signes_microsoft({fichier for _, fichier in a_verifier})
    for e, fichier in a_verifier:
        e["microsoft"] = fichier in signes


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
    """Éditeur des applications du Store et des programmes du registre et des dossiers."""
    store = [e for e in elements if e["type"] == "store"]
    if store:
        noms = Valeurs(interroger(LECTURE_EDITEURS_STORE,
                                  P=";".join({famille_paquet(e) for e in store})))
        for e in store:
            nom = noms.get(famille_paquet(e)) or ""
            if not nom.startswith("ms-resource:"):
                e["editeur"] = nom
    commandes = []
    for e in elements:
        commande = e["fichier"]
        if e.get("sous") == "StartupFolder" and commande.lower().endswith(".lnk"):
            commande = commande_raccourci(commande) or commande
        if e["type"] != "store":
            commandes.append((e, commande))
    reconnaitre(commandes)


def commande_raccourci(fichier):
    """Commande complète d'un raccourci, ou "" s'il ne désigne aucun fichier."""
    lu = interroger(LECTURE_RACCOURCI, F=fichier)
    return f'"{lu["cible"]}" {lu.get("arguments", "")}'.strip() if lu.get("cible") else ""


def lire_taches():
    lues = json.loads(powershell(LECTURE_TACHES) or "[]")
    elements, commandes = [], []
    for x in lues:
        programme = x["c"] or (composant(x["k"]) if x.get("k") else "")
        elements.append(element("tache", x["n"], f'{programme} {x["g"]}'.strip(), x["a"], chemin=x["p"]))
        # Windows garde la suite à part, et le programme souvent sans guillemets
        debut = f'"{programme}"' if executable(programme) == programme else programme
        commandes.append((elements[-1], f'{debut} {x["g"]}'))
    reconnaitre(commandes)
    for e, x in zip(elements, lues):
        e["microsoft"] &= x["m"] < 2  # plusieurs actions : la liste ne montre que la première
    return elements


def lire_services():
    elements = [element("service", x["n"], x["c"], True, differe=x["d"])
                for x in json.loads(powershell(LECTURE_SERVICES) or "[]")]
    reconnaitre([(e, e["fichier"]) for e in elements])
    return elements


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
                e["microsoft"] = (paquet.startswith(("Microsoft.", "MicrosoftWindows."))
                                  and paquet.endswith(PAQUETS_MICROSOFT))
                liste.append(e)
    for ruche in ("HKCU", "HKLM"):
        for chemin in (CV + r"\RunOnce", CV + r"\Policies\Explorer\Run"):
            for nom, commande in valeurs(ruche, chemin).items():
                liste.append(element("lecture", nom, commande, True, ruche=ruche, chemin=chemin))
    winlogon = valeurs("HKLM", WINLOGON)
    for nom in ("Shell", "Userinit"):
        if nom in winlogon:
            liste.append(element("lecture", nom, winlogon[nom].rstrip(","), True, chemin="Winlogon"))
    # les recherches les plus longues sont lancées en même temps
    with ThreadPoolExecutor(max_workers=3) as groupe:
        complement = groupe.submit(completer_editeurs, list(liste))
        lectures = [("tache", groupe.submit(lire_taches)), ("service", groupe.submit(lire_services))]
    for source, lecture in lectures:
        try:
            liste += lecture.result()
        except (OSError, ValueError) as erreur:
            manque(source, erreur)
    complement.result()
    # les services passés en Manuel ne sont plus « Auto » : on les reprend de la mémoire
    connus = {e["id"] for e in liste}
    try:
        memoire = lire_memoire()
    except originaux.Abimes as erreur:
        manque("memoire", erreur)
    else:
        gardes = [{**m["element"], "actif": False} for i, m in memoire.items()
                  if i not in connus and m["element"]["type"] == "service"
                  and not cle_absente("HKLM", f"{SERVICES}\\{m['element']['nom']}")]
        reconnaitre([(e, e.get("fichier", "")) for e in gardes])
        liste += gardes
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
    base = rf"Software\Classes\CLSID\{classe}"
    for ruche in ("HKCU", "HKLM"):  # Windows regarde d'abord dans le compte
        for serveur in ("InprocServer32", "LocalServer32"):
            chemin = valeurs(ruche, rf"{base}\{serveur}").get("")
            if chemin:
                return str(chemin)
    application = valeurs("HKLM", base).get("AppID")  # composant hébergé par un service
    service = valeurs("HKLM", rf"Software\Classes\AppID\{application}").get("LocalService")
    if not service:
        return ""
    return bibliotheque_service(service) or str(
        valeurs("HKLM", f"{SERVICES}\\{service}").get("ImagePath", ""))


# le nom d'un compte dépend de la langue de Windows, pas son identifiant
SID = ("function sid($n) { if ($n -match '^S-1-') { $n } elseif ($n) { try { "
       "([Security.Principal.NTAccount]$n).Translate([Security.Principal.SecurityIdentifier]).Value "
       "} catch { '' } } }; ")
LECTURE_TACHES = (
    "$r=@(Get-ScheduledTask | Where-Object { $_.Triggers | Where-Object "
    "{ $_.CimClass.CimClassName -match 'LogonTrigger|BootTrigger' } } | ForEach-Object "
    "{ @{n=$_.TaskName; p=$_.TaskPath; c=\"$($_.Actions[0].Execute)\"; g=\"$($_.Actions[0].Arguments)\"; "
    "m=@($_.Actions).Count; a=($_.State -ne 'Disabled'); k=\"$($_.Actions[0].ClassId)\"} }); "
    "ConvertTo-Json -InputObject $r -Compress")
LECTURE_SERVICES = (
    "$r=@(Get-CimInstance Win32_Service -Filter \"StartMode='Auto'\" | ForEach-Object "
    "{ @{n=$_.Name; c=\"$($_.PathName)\"; d=[bool]$_.DelayedAutoStart} }); "
    "ConvertTo-Json -InputObject $r -Compress")
LECTURE_TACHE = (SID + "$t=Get-ScheduledTask -TaskName $env:TN -TaskPath $env:TP; $a=$t.Actions[0]; "
                 "$p=$t.Principal; $c=if ($p.UserId) { $p.UserId } else { $p.GroupId }; "
                 "$d=try { (Get-ScheduledTaskInfo -InputObject $t).LastRunTime.ToString("
                 "'yyyy-MM-dd HH:mm', [Globalization.CultureInfo]::InvariantCulture) } catch { '' }; "
                 "ConvertTo-Json -Compress @{description=\"$($t.Description)\"; "
                 "commande=\"$($a.Execute) $($a.Arguments)\"; classe=\"$($a.ClassId)\"; "
                 "declencheurs=\"$($t.Triggers | Where-Object Enabled | ForEach-Object "
                 "{ $_.CimClass.CimClassName })\"; derniere=\"$d\"; "
                 "compte=\"$c\"; sid=\"$(sid $c)\"; niveau=\"$($p.RunLevel)\"}")
LECTURE_SERVICE = (SID + "$s=Get-CimInstance Win32_Service | Where-Object Name -eq $env:N; "
                   "ConvertTo-Json -Compress @{titre=\"$($s.DisplayName)\"; "
                   "description=\"$($s.Description)\"; etat=\"$($s.State)\"; "
                   "compte=\"$($s.StartName)\"; sid=\"$(sid $s.StartName)\"}")
LECTURE_STORE = ("$p=Get-AppxPackage | Where-Object PackageFamilyName -eq $env:P | "
                 "Select-Object -First 1; "
                 "$m=try { (Get-AppxPackageManifest $p).Package.Properties } catch { $null }; "
                 "ConvertTo-Json -Compress @{titre=\"$($m.DisplayName)\"; "
                 "description=\"$($p.Name)\"; dossier=\"$($p.InstallLocation)\"; version=\"$($p.Version)\"; "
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
LECTURE_SIGNATURES = (  # un fichier illisible n'empêche pas de vérifier les autres
    "$r=@($env:F -split '\\|' | ForEach-Object { try { "
    "$s=Get-AuthenticodeSignature -LiteralPath $_; "
    "@{f=$_; etat=\"$($s.Status)\"; sujet=\"$($s.SignerCertificate.Subject)\"} } catch {} }); "
    "ConvertTo-Json -InputObject $r -Compress")


def interroger(script, **variables):
    try:
        return json.loads(powershell(script, delai=20, **variables) or "{}")
    except (OSError, ValueError):  # une information manquante n'empêche pas les autres
        return {}


def moment_lu(texte):
    """Date écrite par nos scripts, ou None. Windows donne 1999 à une tâche jamais lancée."""
    try:
        moment = datetime.strptime(texte, "%Y-%m-%d %H:%M")
    except ValueError:
        return None
    return moment if moment.year > 2000 else None


def droits(lu):
    """Avec quels droits une tâche ou un service se lance : clé de texte, nom du compte, ou ""."""
    sid, compte = lu.get("sid", ""), lu.get("compte", "")
    nom = compte.rpartition("\\")[2].replace(" ", "").lower()
    if sid == "S-1-5-18" or nom in ("system", "localsystem"):
        return "droits_systeme"
    if sid in ("S-1-5-19", "S-1-5-20") or sid.startswith("S-1-5-80-") \
            or nom in ("localservice", "networkservice"):
        return "droits_limites"
    if lu.get("niveau") in ("Highest", "1"):
        return "droits_max"
    return "droits_compte" if lu.get("niveau") else compte


def details(e):
    """Lecture seule, sans rien exécuter. Retourne (informations, fichier ou dossier)."""
    infos = {"editeur": e["editeur"]}
    commande, cible, service = e["fichier"], "", ""
    if e["type"] == "tache":
        lu = interroger(LECTURE_TACHE, TN=e["nom"], TP=e["chemin"])
        infos["emplacement"] = e["chemin"] + e["nom"]
        infos["description"] = texte_indirect(lu.get("description", ""))
        infos["declencheurs"] = set(lu.get("declencheurs", "").split())
        infos["droits"] = droits(lu)
        infos["derniere"] = moment_lu(lu.get("derniere", ""))
        lancee = lu.get("commande", "").strip()
        if not lancee and lu.get("classe"):
            infos["composant"] = lu["classe"]
            lancee = composant(lu["classe"])
        commande = lancee or commande
    elif e["type"] == "service":
        service = e["nom"]
        lu = interroger(LECTURE_SERVICE, N=service)
        infos["emplacement"] = f"HKLM\\{SERVICES}\\{service}"
        infos["description"] = " — ".join(filter(None, (lu.get("titre"), lu.get("description"))))
        infos["actuel"], infos["droits"] = lu.get("etat", ""), droits(lu)
        # plusieurs services partagent svchost.exe : la bibliothèque les distingue
        bibliotheque = bibliotheque_service(service)
        if bibliotheque:
            infos["bibliotheque"] = bibliotheque
    elif e["type"] == "store":
        paquet = famille_paquet(e)
        lu = interroger(LECTURE_STORE, P=paquet)
        infos["emplacement"] = paquet
        # un « ms-resource:… » renvoie à un texte interne au paquet : illisible tel quel
        lisible = {c: v for c, v in lu.items() if v and not v.startswith("ms-resource:")}
        infos["description"] = lisible.get("titre") or lisible.get("description", "")
        infos["editeur"] = lisible.get("editeur") or e["editeur"]
        infos["version"] = lu.get("version", "")
        cible, commande = lu.get("dossier", ""), ""
    elif e.get("sous") == "StartupFolder":
        infos["emplacement"] = e["fichier"]
        if e["fichier"].lower().endswith(".lnk"):
            commande = commande_raccourci(e["fichier"]) or commande
    elif e.get("ruche"):
        base = e.get("chemin") or (CV32 if e.get("sous") == "Run32" else CV) + r"\Run"
        infos["emplacement"] = f"{e['ruche']}\\{base}"
    elif e.get("chemin") == "Winlogon":
        infos["emplacement"] = "HKLM\\" + WINLOGON
    infos["commande"] = commande
    programme, suite = lance(commande, service)
    fichier = cible or fichier_reel(programme)
    if os.path.isfile(fichier):
        infos["fichier"], infos["relais"] = fichier, est_relais(fichier, suite)
        infos["produit"] = editeur(fichier, "FileDescription")
        infos["logiciel"] = editeur(fichier, "ProductName")
        infos["version"] = numero_version(fichier)
        infos["editeur"] = "" if infos["relais"] else infos["editeur"] or editeur(fichier)
        with contextlib.suppress(OSError, OverflowError, ValueError):  # date impossible comprise
            etat = os.stat(fichier)
            infos["taille"] = etat.st_size
            infos["date"] = datetime.fromtimestamp(etat.st_mtime)
        signature = interroger(LECTURE_SIGNATURE, F=fichier)
        if signature:
            nom = re.search(r'CN=("[^"]+"|[^,]+)', signature.get("sujet", ""))
            infos["signature"] = nom.group(1).strip('"') if nom else "", signature.get("etat", "")
    elif os.path.isdir(fichier):
        infos["fichier"] = fichier
    return infos, fichier


def montrer_dans_explorateur(chemin):
    """Ouvre le dossier et sélectionne le fichier, sans jamais le lancer."""
    option = "/select," if os.path.isfile(chemin) else ""
    subprocess.Popen('"%s" %s"%s"' % (systeme.outil("explorer"), option, chemin))


CACHES = re.compile("[\u200b\u202a-\u202e\u2066-\u2069]")
COUPURE = "\u200b"  # invisible : un long chemin passe à la ligne entre deux dossiers


def propre(texte):
    """Texte écrit par un programme : sur une seule ligne, pour ne pas imiter les nôtres, et sans
    les caractères invisibles qui affichent un nom à l'envers."""
    return CACHES.sub("\ufffd", " ".join(str(texte).split()))


def nom_affiche(e):
    """Pour l'affichage seulement : une action vise toujours le vrai nom, e["nom"]."""
    return propre(e["nom"]) or "—"


def sans_piege(echecs):
    """[(nom, erreur)] prêt à être expliqué dans une fenêtre et dans le journal."""
    return [(propre(nom) or "—", erreur) for nom, erreur in echecs]


def bulle(texte):
    """Texte entier au survol. Sans la coupure invisible, Qt lirait « <b> » comme du HTML."""
    return re.sub("([<&])", rf"\1{COUPURE}", propre(texte))


def probable_securite(e):
    return SENSIBLE.search(f"{e['nom']} {e['editeur']} {e['fichier']}") is not None


def moments(e, infos):
    """Quand l'élément se lance : clés de textes. Rien si Windows ne l'a pas dit."""
    if e["type"] == "service":
        return ["moment_differe" if e.get("differe") else "moment_demarrage"]
    if e["type"] == "tache":
        lus = infos.get("declencheurs", set())
        demarrage, session = (f"MSFT_Task{nom}Trigger" in lus for nom in ("Boot", "Logon"))
        if not demarrage and not session:
            return []
        cle_texte = ("moment_deux" if demarrage and session
                     else "moment_demarrage" if demarrage else "moment_ouverture")
        return [cle_texte] + ["moment_autres"] * (len(lus) > demarrage + session)
    if "RunOnce" in e.get("chemin", ""):
        return ["moment_unique"]
    return ["moment_session" if e["type"] == "store" or e.get("ruche") == "HKCU" else "moment_tous"]


def nom_fichier(langue, infos):
    """Nom seul, prêt à être placé dans une phrase."""
    return lisible(langue, propre(infos["fichier"].replace("\\", "/").rpartition("/")[2]))


def etat_affiche(langue, e, infos):
    if not e["actif"]:
        return t(langue, "det_inactif")
    suite = " • ".join(t(langue, cle_texte) for cle_texte in moments(e, infos))
    return " — ".join(filter(None, (t(langue, "det_actif"), suite)))


def signature_affichee(langue, infos, attente):
    """(couleur, valeur, explication). Windows distingue une signature absente d'une fausse."""
    if "signature" not in infos:
        return "", attente, ""
    signataire, etat = infos["signature"]
    signataire = lisible(langue, propre(signataire))
    conseil = "💡 " + t(langue, "sig_doute", bouton=t(langue, "chercher_web"))
    if etat == "Valid" and infos.get("relais"):  # ni vert ni ✅ : le programme lancé est un autre
        return "", "🔵 " + t(langue, "sig_valide", s=signataire), t(
            langue, "sig_relais", outil=nom_fichier(langue, infos))
    if etat == "Valid":
        return "ok", "✅ " + t(langue, "sig_valide", s=signataire), t(langue, "sig_valide_aide")
    if etat in ("NotSigned", "NotSupportedFileFormat"):
        return "", "🔵 " + t(langue, "sig_sans"), conseil
    if infos["signature"][0] or etat in ("HashMismatch", "NotTrusted"):
        suite = f" — {signataire}" if infos["signature"][0] else ""
        return "alerte", "⚠️ " + t(langue, "sig_non_valide") + suite, ""
    return "", "🔵 " + t(langue, "sig_absente"), conseil


def lignes_details(langue, e, infos, en_cours=False):
    """(avertissements, description, l'essentiel, les détails techniques). Chaque ligne :
    (titre, couleur, valeur, explication). Une information absente s'affiche « — »."""
    def brut(texte):
        return lisible(langue, propre(texte)) if texte else attente

    attente = t(langue, "recherche") if en_cours else "—"
    fichier, commande = infos.get("fichier", ""), infos.get("commande", "")
    relais, genre = infos.get("relais"), e["type"]
    signature = signature_affichee(langue, infos, attente)
    avis = []
    if probable_securite(e):
        avis.append("⚠️ " + t(langue, "sensible"))
    if signature[0] == "alerte":
        avis.append("⚠️ " + t(langue, "sig_non_valide_aide", bouton=t(langue, "chercher_web")))

    essentiel = [("det_etat", "", etat_affiche(langue, e, infos), "")]
    if genre == "service":
        actuel = {"Running": "actuel_oui", "Stopped": "actuel_non"}.get(infos.get("actuel"))
        essentiel.append(("det_actuel", "", t(langue, actuel) if actuel else attente, ""))
    if genre != "store" and not relais:
        essentiel.append(("det_logiciel", "", brut(infos.get("logiciel")), ""))
    essentiel += [("det_editeur", "", brut(infos.get("editeur")), ""), ("det_signature", *signature)]

    # celle du fichier la remplace, sauf pour un outil de Windows : elle ne dirait que son rôle
    produit = infos.get("produit", "")
    description = infos.get("description") or ("" if relais else produit)
    technique = [("det_source", t(langue, "src_" + genre))]
    if genre in ("tache", "service"):
        droit = infos.get("droits", "")
        technique.append(("det_droits", t(langue, droit) if droit.startswith("droits_") else brut(droit)))
    if genre == "tache":
        derniere = infos.get("derniere")
        technique.append(("det_derniere", date(langue, derniere, heure=True) if derniere else attente))
    technique.append(("det_emplacement", brut(infos.get("emplacement"))))
    # un même chemin ne s'écrit qu'une fois
    for titre, texte in (("det_composant", infos.get("composant", "")),
                         ("det_bibliotheque", infos.get("bibliotheque", "")), ("det_commande", commande)):
        if texte and texte.strip('" ').lower() != fichier.lower():
            technique.append((titre, brut(texte)))
    technique.append(("det_fichier", brut(fichier) if fichier or en_cours else t(langue, "det_introuvable")))
    if produit and propre(produit) != propre(description):
        technique.append(("det_produit", brut(produit)))
    if fichier:
        technique.append(("det_version", brut(infos.get("version"))))
        if "taille" in infos:  # pas pour un dossier
            technique += [("det_taille", taille_lisible(infos["taille"], langue)),
                          ("det_date", date(langue, infos["date"]) if "date" in infos else "—"),
                          ("det_empreinte", t(langue, "calcul_en_cours"))]  # en dernier
    return avis, brut(description), essentiel, [(titre, "", valeur, "") for titre, valeur in technique]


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


class Empreinte(QThread):
    """Empreinte SHA-256 d'un fichier, même très gros, sans figer la fenêtre."""
    fini = pyqtSignal()

    def __init__(self, fichier):
        super().__init__()
        self.fichier, self.arret = fichier, False
        self.resultat = self.erreur = None

    def run(self):
        calcul = hashlib.sha256()
        try:
            with open(self.fichier, "rb") as f:
                while not self.arret and (bloc := f.read(1 << 20)):
                    calcul.update(bloc)
            self.resultat = calcul.hexdigest()
        except OSError as e:
            self.erreur = e
        self.fini.emit()


class Texte(QTextEdit):
    """Texte à lire et à copier."""

    def createMimeDataFromSelection(self):
        copie = QMimeData()  # sans nos caractères invisibles : un chemin copié reste utilisable
        copie.setText(CACHES.sub("", self.textCursor().selection().toPlainText()))
        return copie


class FenetreDetails(QDialog):
    MARGE = 10  # pixels autour du texte

    def __init__(self, parent, langue, e, lecture, couleurs):
        super().__init__(parent)
        self.langue, self.element, self.lecture, self.fichier = langue, e, lecture, ""
        self.couleurs, self.infos, self.empreinte, self.termine = couleurs, {}, None, False
        self.setWindowTitle(f"{t(langue, 'details')} — {nom_affiche(e)}")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        affichage.dimensionner(self, 720, 510)
        disposition = QVBoxLayout(self)
        self.consigne = QLabel()
        self.consigne.setObjectName("consigne")
        self.consigne.setWordWrap(True)
        disposition.addWidget(self.consigne)
        self.zone = Texte()
        self.zone.setReadOnly(True)
        affichage.defiler_au_doigt(self.zone)
        disposition.addWidget(self.zone)
        bas = QHBoxLayout()
        boutons = []
        for texte, action in (
                ("ouvrir_dossier", lambda: montrer_dans_explorateur(self.fichier)),
                ("chercher_web", self.chercher), ("voir_virustotal", self.voir_avis),
                ("fermer", self.reject)):
            b = QPushButton(t(langue, texte))
            b.setAutoDefault(False)
            b.clicked.connect(action)
            bas.addWidget(b)
            if texte == "voir_virustotal":
                bas.addStretch()  # « Fermer » seul à droite
            boutons.append(b)
        self.bouton_dossier, _, self.bouton_avis, fermer = boutons
        self.bouton_dossier.setEnabled(False)
        self.bouton_avis.setEnabled(False)
        disposition.addLayout(bas)
        fermer.setDefault(True)  # Entrée ferme la fenêtre, sans risque
        # ce que la liste sait déjà s'affiche tout de suite
        self.montrer({"editeur": e["editeur"],
                      "commande": "" if e["type"] == "store" else e["fichier"]}, en_cours=True)
        lecture.fini.connect(self.completer)  # branché avant de tester : rien n'est manqué
        self.completer()

    def completer(self):
        if self.lecture.resultat is None or self.termine:  # déjà remplie, ou fermée entre-temps
            return
        self.termine = True
        self.infos, self.fichier = self.lecture.resultat
        self.montrer(self.infos)
        self.bouton_dossier.setEnabled(bool(self.fichier))
        if "taille" in self.infos:  # un fichier, pas un dossier
            self.expliquer_avis()
            self.empreinte = Empreinte(self.fichier)
            self.empreinte.fini.connect(self.montrer_empreinte)
            self.empreinte.start(QThread.LowPriority)  # le reste du PC passe d'abord

    def expliquer_avis(self):
        """Bulle de « Voir sur VirusTotal » : ce qui sera envoyé, ou pourquoi il est grisé."""
        nom = nom_fichier(self.langue, self.infos)
        self.bouton_avis.setToolTip(par_phrases(
            t(self.langue, "vt_relais", outil=nom) if self.infos.get("relais")
            else t(self.langue, "vt_aide", fichier=nom)))

    def montrer_empreinte(self):
        """Calculée sur le PC, à l'ouverture : rien n'est envoyé avant un clic."""
        travail = self.empreinte
        if travail.arret:  # fenêtre fermée entre-temps
            return
        # seule cette case change : ni le défilement ni le texte sélectionné ne bougent
        colonne = 1 if self.layoutDirection() == Qt.LeftToRight else 0
        case = self.technique.cellAt(self.technique.rows() - 1, colonne).firstCursorPosition()
        case.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
        case.insertText(lisible(self.langue, travail.resultat) if travail.resultat else "—",
                        self.forme("texte"))
        if travail.erreur:
            erreurs.noter(f"Empreinte d'un programme au démarrage : {travail.erreur!r}")
            self.bouton_avis.setToolTip(t(self.langue, "vt_echec",
                                          fichier=nom_fichier(self.langue, self.infos)))
        # la bonne note d'un outil de Windows ferait croire que le programme qu'il lance est sûr
        self.bouton_avis.setEnabled(bool(travail.resultat) and not self.infos.get("relais"))

    def voir_avis(self):
        maj.ouvrir(f"https://www.virustotal.com/gui/file/{self.empreinte.resultat}/detection")

    def done(self, resultat):
        self.termine = True
        if self.empreinte:
            self.empreinte.arret = True
            affichage.laisser_finir(self.empreinte)
        super().done(resultat)

    def montrer(self, infos, en_cours=False):
        """Ces textes viennent des programmes : insérés tels quels, jamais lus comme du HTML."""
        avis, description, essentiel, technique = lignes_details(
            self.langue, self.element, infos, en_cours)
        self.consigne.setText("\n".join(avis))
        self.consigne.setVisible(bool(avis))
        self.zone.clear()
        self.zone.document().setDocumentMargin(self.MARGE)
        curseur = self.zone.textCursor()
        curseur.beginEditBlock()
        nom = self.paragraphe()
        nom.setLineHeight(0, QTextBlockFormat.SingleHeight)
        curseur.setBlockFormat(nom)
        curseur.insertText(lisible(self.langue, nom_affiche(self.element)),
                           self.forme("texte", gras=True, taille=12))
        suite = self.paragraphe()
        suite.setTopMargin(3)
        curseur.insertBlock(suite)
        if description == "—":
            curseur.insertText(t(self.langue, "det_description") + " —", self.forme("discret"))
        else:
            curseur.insertText(description, self.forme("texte"))
        # la même largeur pour les deux tableaux : leurs colonnes sont alignées
        mesurer = QFontMetrics(self.zone.font()).horizontalAdvance
        largeur = 20 + max(mesurer(t(self.langue, ligne[0])) for ligne in essentiel + technique)
        self.tableau(curseur, essentiel, largeur)
        curseur.insertText(t(self.langue, "det_technique"), self.forme("discret", gras=True))
        self.technique = self.tableau(curseur, technique, largeur, bas=0)
        fin = QTextBlockFormat()  # la ligne vide que Qt garde sous un tableau : presque rien
        fin.setLineHeight(1, QTextBlockFormat.FixedHeight)
        curseur.setBlockFormat(fin)
        curseur.endEditBlock()
        self.zone.moveCursor(QTextCursor.Start)

    def paragraphe(self):
        """Hauteur de ligne fixe : un emoji ou un long chemin ne décale pas sa ligne."""
        bloc = QTextBlockFormat()
        bloc.setLayoutDirection(self.layoutDirection())
        bloc.setLineHeight(round(QFontMetrics(self.zone.font()).height() * 1.15),
                           QTextBlockFormat.FixedHeight)
        return bloc

    def forme(self, couleur, gras=False, taille=None):
        forme = QTextCharFormat()
        forme.setForeground(QColor(self.couleurs[couleur]))
        if gras:
            forme.setFontWeight(QFont.Bold)
        if taille:
            forme.setFontPointSize(taille)
        return forme

    def tableau(self, curseur, lignes, largeur, bas=12):
        """Le titre, discret, puis la valeur. En arabe, le titre est à droite."""
        aspect, a_gauche = QTextTableFormat(), self.layoutDirection() == Qt.LeftToRight
        aspect.setBorder(0)
        aspect.setCellSpacing(0)
        aspect.setCellPadding(4)
        aspect.setTopMargin(8)
        aspect.setBottomMargin(bas)
        aspect.setLeftMargin(-4)  # annule la marge de la case : titres alignés sur le nom
        aspect.setRightMargin(-4)
        aspect.setWidth(QTextLength(QTextLength.PercentageLength, 100))
        colonnes = [QTextLength(QTextLength.FixedLength, largeur),
                    QTextLength(QTextLength.VariableLength, 0)]
        aspect.setColumnWidthConstraints(colonnes if a_gauche else colonnes[::-1])
        table = curseur.insertTable(len(lignes), 2, aspect)
        for i, (titre, couleur, valeur, aide) in enumerate(lignes):
            for colonne, texte, forme in ((0, t(self.langue, titre), self.forme("discret")),
                                          (1, valeur.replace("\\", "\\" + COUPURE),
                                           self.forme(couleur or "texte"))):
                case = table.cellAt(i, colonne if a_gauche else 1 - colonne).firstCursorPosition()
                case.setBlockFormat(self.paragraphe())
                case.insertText(texte, forme)
            if aide:
                case.insertBlock(self.paragraphe())
                case.insertText(aide, self.forme("discret"))
        curseur.movePosition(QTextCursor.End)
        curseur.setBlockFormat(self.paragraphe())
        return table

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
    def __init__(self, parent, langue, couleurs):
        super().__init__(parent)
        self.langue, self.couleurs, self.lignes = langue, couleurs, []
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
        def brut(texte):
            return lisible(self.langue, propre(texte))

        self.arbre.setSortingEnabled(False)
        for e in elements:
            sensible = probable_securite(e)
            ligne = QTreeWidgetItem([("⚠️ " if sensible else "") + brut(e["nom"] or "—"),
                                     brut(e["editeur"] or "—"), t(self.langue, "src_" + e["type"]),
                                     brut(e["fichier"] or "—")])
            ligne.setToolTip(0, t(self.langue, "sensible") if sensible else "")
            ligne.setToolTip(3, lisible(self.langue, bulle(e["fichier"])))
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
        # « En ce moment : arrêté » d'un service : relu à chaque ouverture, jamais une réponse ancienne
        nouvelle = lecture is None or e["type"] == "service" and lecture.isFinished()
        if nouvelle:
            lecture = self.details_lus[e["id"]] = Lecture(e)
            self.lectures.append(lecture)
        fenetre = FenetreDetails(self, self.langue, e, lecture, self.couleurs)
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
        recap = "\n".join(f"{'☑' if a else '☐'} {lisible(self.langue, nom_affiche(e))}"
                          for e, a in changements)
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
            echecs = sans_piege(echecs)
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
