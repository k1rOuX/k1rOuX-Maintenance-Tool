"""
WINDOWS MAINTENANCE CORE LOGIC
Logique de maintenance, sans aucune dépendance à l'interface.
Chaque opération retourne un tuple (succès: bool, message: str).
"""
import codecs
import contextlib
import ctypes
import glob
import heapq
import itertools
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from xml.etree import ElementTree

from diagnostic import DELAI_LECTURE, Diagnostic, dossiers_temp, est_ancien
import erreurs as journal_erreurs
from erreurs import SansReponse, noter, phrase_utile
from langues import entier, par_phrases, t, lisible, nombre
import historique
import memoire
import originaux
import parcours
import serveurs_dns
import performances
import systeme
import smart
import gravite
import suivi_maj
import suppression

POURCENT = re.compile(r"(\d{1,3})(?:[.,]\d+)?\s*%")
# téléchargement winget : « 9.00 MB / 83.2 MB », sans pourcentage
OCTETS = re.compile(r"(\d+(?:[.,]\d+)?)\s*([KMG]?B)\s*/\s*(\d+(?:[.,]\d+)?)\s*([KMG]?B)")
UNITES = {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3}
# identifiants d'erreur de Checkpoint-Computer, identiques dans toutes les langues
POINT_DESACTIVE = {"ServiceDisabled", "CheckpointComputerServiceDisabled"}
REPARSE_POINT = 0x400  # jonctions et liens symboliques Windows
# « Oui » attendu par chkdsk selon la langue principale de Windows (sinon Y)
OUI_CHKDSK = {0x07: "J", 0x0A: "S", 0x0C: "O", 0x10: "S", 0x15: "T", 0x16: "S"}


def reponse_chkdsk(*langues_windows):
    """Lettres à envoyer : celle de la langue de Windows d'abord, puis Y et O."""
    lettres = [OUI_CHKDSK.get(code & 0x3FF, "Y") for code in langues_windows] + ["Y", "O"]
    return "".join(f"{lettre}\r\n" for lettre in dict.fromkeys(lettres)).encode("ascii")


def secteurs_defectueux(sortie):
    """Taille en Ko lue dans le bilan de chkdsk, ou None si ce bilan n'est pas reconnu.

    Le texte change avec la langue de Windows, pas l'ordre des lignes : total, fichiers,
    index, secteurs défectueux, système, journal NTFS (facultatif), espace libre.
    Fichiers et index ont deux nombres, taille et quantité, dans un ordre variable.
    Le bilan n'est accepté que si l'addition est juste, le journal étant compris dans
    le système. Sur un grand disque, certaines lignes sont en Mo."""
    def tailles(nombres):
        return [(n * unite, unite > 1) for unite in (1, 1024) for n in nombres]

    lignes = [[int(n) for n in re.findall(r"\d+", l)] for l in sortie.splitlines() if l.strip()]
    for i in range(len(lignes) - 5):
        bilan = lignes[i:i + 5]
        if [len(l) for l in bilan] != [1, 2, 2, 1, 1] or bilan[0][0] < 1024:
            continue
        for libre in lignes[i + 5:i + 7]:
            if len(libre) != 1:
                break
            for choix in itertools.product(*map(tailles, bilan + [libre])):
                (total, *parts), en_mo = zip(*choix)
                # une taille en Mo est arrondie : écart admis de 1 Mo pour chacune
                if abs(total - sum(parts)) <= 4 + 1024 * sum(en_mo):
                    return parts[2]
    return None


BARRE_DISM = re.compile(r"\[[= ]*\d+(?:[.,]\d+)?\s*%[= ]*\]")
# Codes d'échec courants de DISM (HRESULT ou erreurs système) et leur explication
ERREURS_DISM = {
    0x800F081F: "dism_source", 0x800F0915: "dism_source",
    0x800F0906: "dism_telechargement", 0x800F0907: "dism_strategie",
    112: "conseil_disque", 0x80070070: "conseil_disque",
    1726: "dism_service", 0x800706BE: "dism_service",
    1392: "dism_corrompu", 0x80070570: "dism_corrompu",
    3017: "dism_redemarrer", 0x80070BC9: "dism_redemarrer",
}


def etat_magasin(sortie):
    """Verdict d'une analyse DISM lancée avec /English : sain, abime ou None."""
    if re.search(r"component store (is repairable|cannot be repaired)", sortie, re.IGNORECASE):
        return "abime"
    if re.search(r"no component store corruption detected", sortie, re.IGNORECASE):
        return "sain"
    return None


def message_dism(sortie):
    """Texte qui suit la ligne « Erreur : N » de DISM, quelle que soit la langue."""
    lignes = sortie.splitlines()
    for i, ligne in enumerate(lignes):
        if re.match(r"\D{0,30}[:：]\s*(0x[0-9A-Fa-f]+|\d+)\s*$", ligne):
            suite = []
            for texte in lignes[i + 1:]:
                if "dism.log" in texte.lower():
                    break
                suite.append(texte)
            if suite:
                return phrase_utile(" ".join(suite[:3]))
    return phrase_utile(sortie)


DECIMALE_GB = re.compile(r"(\d+)[.,](\d+)(?= (?:GB|/))")  # « 15.9 » dans « 15.9 GB »


def taille_lisible(octets, langue="fr"):
    if octets >= 1024 ** 3:
        texte = f"{nombre(langue, octets / 1024 ** 3, 2)} {'Go' if langue == 'fr' else 'GB'}"
    elif octets >= 1024 ** 2 - 512:  # en dessous, s'arrondit à moins de 1 024 Ko
        texte = f"{nombre(langue, octets / 1024 ** 2)} {'Mo' if langue == 'fr' else 'MB'}"
    else:  # quelques octets ne font pas « 0 Ko » : le fichier paraîtrait vide
        ko = max(1, round(octets / 1024)) if octets > 0 else 0
        texte = f"{entier(langue, ko)} {'Ko' if langue == 'fr' else 'KB'}"
    return lisible(langue, texte)


class InfoCorbeille(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("i64Size", ctypes.c_int64),
                ("i64NumItems", ctypes.c_int64)]


def lire_corbeille():
    """(nombre d'éléments, octets) des corbeilles de tous les disques, ou None si illisible."""
    info = InfoCorbeille(cbSize=ctypes.sizeof(InfoCorbeille))
    if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)) != 0:
        return None
    return info.i64NumItems, info.i64Size


def chkdsk_planifie():
    """Lit le registre : fiable quelle que soit la langue de Windows."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SYSTEM\CurrentControlSet\Control\Session Manager") as cle:
        lignes = winreg.QueryValueEx(cle, "BootExecute")[0]
    return any("autochk" in l and "/r" in l.lower() and l.lower().endswith("c:")
               for l in lignes)


def lecteur_protege(volumes, lecteur):
    """volumes : entrées « \\\\?\\Volume{…}\\:Nom (C%3A) » des lecteurs protégés."""
    repere = f"({lecteur[0]}%3A)".upper()
    return any(repere in v.upper() for v in volumes)


def protection_desactivee():
    """Vrai si le disque de Windows manque à la liste des lecteurs protégés.
    (RPSessionInterval ne convient pas : il vaut 0 même protection active.)
    Si le registre est illisible, rien n'est demandé."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\SPP\Clients") as cle:
            try:
                volumes = winreg.QueryValueEx(cle, "{09F7EDC5-294E-4180-AF6A-FB0E6A0E9513}")[0]
            except FileNotFoundError:  # aucun lecteur protégé : la valeur disparaît
                volumes = []
    except (ImportError, OSError):
        return False
    return not lecteur_protege(volumes, os.environ.get("SystemDrive", "C:"))


def est_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except AttributeError:  # pas sous Windows
        return False


def cases_affichage(ligne):
    """Une case par colonne à l'écran : winget aligne sur la largeur affichée,
    et un caractère chinois, japonais ou coréen en occupe deux."""
    cases = []
    for c in ligne:
        if cases and unicodedata.category(c) in ("Mn", "Me", "Cf"):
            cases[-1] += c  # accent combiné, etc. : aucune largeur
            continue
        cases.append(c)
        if unicodedata.east_asian_width(c) in ("W", "F"):
            cases.append("")
    return cases


def nom_affiche(nom, version):
    """winget met souvent la version installée dans le nom : elle ferait croire,
    pendant et après la mise à jour, qu'il s'agit de la version obtenue."""
    if not re.search(r"\d", version):
        return nom
    court = re.sub(rf"(?<![\w.\-])(?:version\s+|v)?{re.escape(version)}(?![\w.\-])",
                   "", nom, flags=re.IGNORECASE)
    if court == nom:
        return nom
    court = re.sub(r"\(\s*\)", "", court)              # parenthèses vidées
    court = re.sub(r"\s{2,}", " ", court).strip(" -–,")  # séparateurs restés seuls
    return court or nom


def lire_tableau_winget(lignes):
    """Découpe selon la position des en-têtes, quelle que soit leur langue."""
    paquets, colonnes = [], []
    for i, ligne in enumerate(lignes):
        if ligne.startswith("----------") and i:
            entete = cases_affichage(lignes[i - 1])
            colonnes = [j for j, c in enumerate(entete)
                        if c.strip() and (j == 0 or entete[j - 1] == " ")]
            continue
        cases = cases_affichage(ligne)
        if (len(colonnes) >= 4 and len(cases) > colonnes[3]
                and all(cases[c - 1] == " " for c in colonnes[1:4])):
            fin = colonnes[4] if len(colonnes) > 4 else len(cases)
            paquet = tuple("".join(cases[a:b]).strip() for a, b in (
                (0, colonnes[1]), (colonnes[1], colonnes[2]),
                (colonnes[2], colonnes[3]), (colonnes[3], fin)))
            suivante = lignes[i + 1] if i + 1 < len(lignes) else ""
            if not suivante.startswith("----------"):  # ligne d'en-têtes
                paquets.append(paquet)
    return paquets


def dossier_de_l_application(chemin):
    """Le .exe se décompresse dans Temp : ouverte plus de 24 h, l'application effacerait
    sinon ses propres fichiers."""
    propre = getattr(sys, "_MEIPASS", None)
    try:
        return bool(propre) and os.path.samefile(chemin, propre)
    except OSError:
        return False


def separer_tableaux(lignes):
    """(premier tableau, suite). Un second tableau liste les logiciels que winget ne met à
    jour que si on les désigne un par un."""
    traits = [i for i, l in enumerate(lignes) if l.startswith("----------")]
    if len(traits) < 2:
        return lignes, []
    return lignes[:traits[1] - 1], lignes[traits[1] - 1:]


def classer_sfc(journal, tourne=False):
    """Résultat d'après les lignes [SR] de CBS.log, écrites en anglais quelle que soit
    la langue de Windows. None si le journal ne permet pas de conclure."""
    sr = [l.split("[SR]", 1)[1].strip() for l in journal.splitlines() if "[SR]" in l]
    if any(l.startswith("Cannot repair member file") for l in sr):
        return "sfc_non_repare"
    if tourne:  # journal archivé pendant l'analyse : une partie des lignes manque
        return None
    nombres = [int(m.group(1)) for m in (re.match(r"Repairing (\d+) components", l)
                                         for l in sr) if m]
    termine = any(l.startswith("Repair complete") for l in sr)
    confirme = any(l.startswith("Repaired file") for l in sr)
    engage = any(nombres) or any(l.startswith("Repairing corrupted file") for l in sr)
    if confirme or engage:  # « Repairing » seul ne prouve pas que la réparation a abouti
        return "sfc_repare" if confirme or termine else None
    # « Repairing 0 components / Repair complete » termine aussi une analyse saine
    if 0 in nombres and termine:
        return "sfc_ok"
    return None


def classer_controle_sfc(journal, tourne=False):
    """Même lecture pour « sfc /verifyonly », qui ne répare jamais : d'après Microsoft, le journal
    peut y annoncer des réparations qui n'ont pas lieu. Elles désignent des fichiers endommagés."""
    sr = [l.split("[SR]", 1)[1].strip() for l in journal.splitlines() if "[SR]" in l]
    if any(re.match(r"Cannot (repair|verify)|Repairing corrupted file|Repaired file"
                    r"|Repairing [1-9]\d* components", l) for l in sr):
        return "sfc_abime"
    lots, finis = (sum(l.startswith(debut) for l in sr) for debut in ("Verifying ", "Verify complete"))
    return "sfc_ok" if lots and finis >= lots and not tourne else None


# complément quand le journal ne dit rien : messages français ou anglais de sfc
MESSAGES_SFC = (
    (r"repair pending|réparation système en attente", "sfc_attente"),
    (r"could not (perform|start)|n.a pas (pu|réussi à) (démarrer|exécuter|effectuer)",
     "sfc_impossible"),
    (r"unable to fix|pas (réussi à|pu) (tous |toutes )?(les |en )?(réparer|corriger)",
     "sfc_non_repare"),
    (r"successfully repaired|a pu les réparer|les a réparés", "sfc_repare"),
    (r"did not find any integrity violations|aucune violation d.intégrité", "sfc_ok"),
)


MESSAGES_CONTROLE_SFC = (  # le premier qui correspond ; « did not find any » n'est pas « found »
    *(m for m in MESSAGES_SFC if m[1] in ("sfc_attente", "sfc_impossible", "sfc_ok")),
    (r"found (integrity violations|corrupt)|a (trouvé|détecté|découvert) des (violations|fichiers)",
     "sfc_abime"),
)


def concilier_sfc(journal, message):
    """Aucune source n'est prioritaire : un problème signalé par l'une l'emporte,
    et deux succès différents restent à examiner. None : la source ne conclut pas."""
    if journal is None or message is None or journal == message:
        return journal or message or "sfc_inconnu"
    succes = ("sfc_ok", "sfc_repare")
    if journal not in succes:
        return journal
    return message if message not in succes else "sfc_inconnu"


def taille_fichier(chemin):
    try:
        return os.path.getsize(chemin)
    except OSError:
        return 0


def identite_fichier(chemin):
    """Numéro du fichier sur le disque, qui change quand le journal est remplacé."""
    try:
        with open(chemin, "rb") as fichier:
            return os.fstat(fichier.fileno()).st_ino
    except OSError:
        return 0


def lire_depuis(chemin, debut, identite=0):
    """Retourne (texte ajouté depuis la position « debut », journal archivé entre-temps)."""
    try:
        with open(chemin, "rb") as fichier:
            tourne = fichier.seek(0, os.SEEK_END) < debut or bool(
                identite and os.fstat(fichier.fileno()).st_ino != identite)
            fichier.seek(0 if tourne else debut)
            return fichier.read().decode("utf-8", errors="replace"), tourne
    except OSError:
        return "", False


# codes de retour de winget (AppInstallerErrors.h) et de Windows Installer
REDEMARRAGE_APRES = {0x8A150109, 0x8A15010B, 3010, 1641}  # réussi, à terminer au redémarrage
DEJA_INSTALLE = {0x8A15010D, 0x8A15010E}
CONSEILS_CODES = {
    0x8A15010A: "conseil_redemarrer", 0x8A150101: "conseil_fermer",
    0x8A150103: "conseil_fermer", 0x8A150111: "conseil_fermer",
    0x8A150102: "conseil_en_cours", 0x8A150105: "conseil_disque",
}


def versions_inconnues(lignes):
    """Nombre de logiciels que winget ne liste pas faute de version déterminable."""
    for ligne in lignes:
        if "--include-unknown" in ligne:
            nombre = re.search(r"\d+", ligne)
            if nombre:
                return int(nombre.group())
    return 0


# messages de winget en français ou en anglais -> clé du conseil
CONSEILS = (
    (r"technologie d.installation|install(ation|er)? technology", "conseil_technologie"),
    (r"hachage[^\n]*ne correspond pas|hash does not match", "conseil_hachage"),
    (r"(code de sortie|exit code)\s*:\s*183\b", "conseil_183"),
    (r"méthode fournie par l.éditeur|method provided by the publisher", "conseil_editeur"),
)


def supprimable(chemin):
    """Exclut les dossiers et fichiers du système : jamais proposés ni supprimés."""
    parties = chemin.replace("/", "\\").lower().split("\\")
    racine = parties[1] if len(parties) > 2 else ""
    interdits = {"windows", "program files", "program files (x86)", "programdata",
                 "recovery", "system volume information", "boot", "efi", "esd"}
    # Windows.old (parfois numéroté) sert à revenir à la version précédente ; un « $ »
    # signale un dossier de Windows : $Recycle.Bin, $WINDOWS.~BT, $WinREAgent…
    prefixes = ("windows.old", "$")
    nom = parties[-1]
    return not (racine in interdits or racine.startswith(prefixes) or nom.startswith("ntuser.") or nom in
                {"pagefile.sys", "hiberfil.sys", "swapfile.sys", "dumpstack.log.tmp", "bootmgr"})


class OperationFichier(ctypes.Structure):  # SHFILEOPSTRUCTW
    _fields_ = [("hwnd", ctypes.c_void_p), ("wFunc", ctypes.c_uint),
                ("pFrom", ctypes.c_void_p), ("pTo", ctypes.c_void_p),
                ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", ctypes.c_int),
                ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", ctypes.c_void_p)]


def fiches_corbeille(chemin):
    """Fiches de la corbeille du volume où se trouve ce fichier ; None si elle est illisible.
    Windows écrit une fiche « $I… » pour chaque élément qu'il y met."""
    racine = os.path.dirname(chemin)
    while not os.path.ismount(racine) and os.path.dirname(racine) != racine:
        racine = os.path.dirname(racine)  # un disque peut aussi être monté dans un dossier
    fiches = None
    for dossier in glob.glob(os.path.join(glob.escape(racine), "$Recycle.Bin", "S-*")):
        with contextlib.suppress(OSError):  # corbeille d'un autre compte
            noms = os.listdir(dossier)
            fiches = (fiches or set()) | {os.path.join(dossier, n) for n in noms
                                          if n.upper().startswith("$I")}
    return fiches


def dans_corbeille(chemin, taille, avant):
    """Windows vient-il d'y mettre ce fichier ? None s'il est impossible de le savoir.
    avant : les fiches présentes avant la suppression."""
    apres = fiches_corbeille(chemin)
    if apres is None:
        return None
    nouvelles = apres - (avant or set())
    for nom in nouvelles:
        with contextlib.suppress(OSError), open(nom, "rb") as f:
            fiche = lire_fiche(f.read(70_000))
            # la taille suffit, au cas où Windows aurait noté le chemin sous une autre forme
            if fiche and (fiche[1].lower() == chemin.lower() or fiche[0] == taille):
                return True
    return None if nouvelles else False


def lire_fiche(donnees):
    """(taille, chemin d'origine), ou None. Version, taille, date, puis longueur du chemin (à
    partir de Windows 10) et chemin."""
    if len(donnees) < 28:
        return None
    version, taille = struct.unpack("<2q", donnees[:16])
    if version not in (1, 2):
        return None
    chemin = donnees[28 if version == 2 else 24:].decode("utf-16-le", "replace").split("\0")[0]
    return taille, chemin


def vers_corbeille(chemin):
    """Ce qui s'est vraiment passé : « corbeille », « direct » (trop gros, supprimé
    définitivement après l'accord donné à Windows), « garde » (refusé à cette question) ou
    « inconnu » (supprimé, corbeille illisible). OSError en cas d'échec."""
    avant, taille = fiches_corbeille(chemin), os.path.getsize(chemin)
    source = ctypes.create_unicode_buffer(chemin + "\0")  # double zéro final exigé
    # 3 : supprimer ; corbeille, sans confirmation, mais Windows avertit
    # avant toute suppression définitive (fichier trop gros pour la corbeille)
    op = OperationFichier(wFunc=3, pFrom=ctypes.addressof(source),
                          fFlags=0x40 | 0x10 | 0x4000)
    code = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if os.path.lexists(chemin):
        if op.fAnyOperationsAborted or code in (0x75, 1223):  # réponse « Non », ou annulation
            return "garde"
        raise OSError("corbeille")
    return {True: "corbeille", False: "direct", None: "inconnu"}[
        dans_corbeille(chemin, taille, avant)]


def resume_reseau(box, internet, dns):
    """Clé du résumé du diagnostic. box et internet : réponses au ping sur 4
    (box à None : aucune passerelle) ; dns : la résolution a réussi."""
    if dns:
        if not internet:  # ping bloqué, ou DNS servi par le cache de la box
            return "net_ping"
        if internet <= 2 or 0 < (box or 0) <= 2:
            return "net_instable"
        return "net_ok"
    if internet:
        return "net_dns_ko"
    if box:
        return "net_box_seule"
    return "net_aucune" if box is None else "net_sans_reponse"


class EtatAlimentation(ctypes.Structure):  # SYSTEM_POWER_STATUS
    _fields_ = [("secteur", ctypes.c_ubyte), ("batterie", ctypes.c_ubyte),
                ("charge", ctypes.c_ubyte), ("economie", ctypes.c_ubyte),
                ("duree", ctypes.c_uint32), ("duree_pleine", ctypes.c_uint32)]


def batterie_presente():
    """Réponse immédiate de Windows, sans commande : 128 = aucune batterie, 255 = inconnu."""
    if sys.platform != "win32":
        return False
    etat = EtatAlimentation()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(etat)):
        return False
    return etat.batterie != 255 and not etat.batterie & 128


def sur_batterie():
    """Vrai seulement si Windows indique que le secteur est débranché."""
    if sys.platform != "win32":
        return False
    etat = EtatAlimentation()
    return bool(ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(etat))) and etat.secteur == 0


def lire_batteries(chemin):
    """(nom, capacité d'origine, capacité actuelle, cycles) par batterie du rapport
    powercfg ; capacités en mWh, 0 si la valeur n'est pas fournie."""
    batteries = []
    for element in ElementTree.parse(chemin).iter():
        if element.tag.rsplit("}", 1)[-1] != "Battery":
            continue
        champs = {c.tag.rsplit("}", 1)[-1]: (c.text or "").strip() for c in element}
        nombres = [int(champs[c]) if champs.get(c, "").isdigit() else 0
                   for c in ("DesignCapacity", "FullChargeCapacity", "CycleCount")]
        batteries.append((champs.get("Id") or champs.get("Manufacturer") or "?", *nombres))
    return batteries


def espace_libre():
    """Espace libre du disque de Windows, en %, ou None."""
    try:
        disque = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + os.sep)
        return round(100 * disque.free / disque.total)
    except (OSError, ZeroDivisionError):
        return None


class SuiviMesure:
    """Pendant une mesure : dit quel élément est mesuré et la température du disque de Windows,
    et arrête la mesure à la demande ou si ce disque atteint la limite indiquée par son
    fabricant. Un disque qui n'indique pas de limite n'en reçoit pas une inventée : sa
    température est seulement montrée."""

    PAUSE = 2  # secondes entre deux lectures de la température

    def __init__(self, core):
        self.core = core
        self.disque = smart.disque_de(os.environ.get("SystemDrive", "C:"))
        self.premiere = self.haute = self.limite = self.degres = None
        self.etape, self.vues, self.verrou = "", {}, threading.Lock()
        self.journal, self.debut_journal = performances.journal(), 0
        with contextlib.suppress(OSError):  # rien n'est lu des mesures précédentes
            self.debut_journal = os.path.getsize(self.journal)
        self.arret = ""  # « demande » ou « chaleur »
        self.fini = threading.Event()

    def __enter__(self):
        if self.disque is not None:
            self.lire()
        # à part : un disque lent à répondre ne retarde pas l'arrêt demandé
        for tache in (self.suivre, self.ecouter):
            threading.Thread(target=tache, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.fini.set()

    def lancer(self, commande):
        if self.arret:  # disque déjà trop chaud
            return -1, ""
        try:
            return self.core._executer(commande, lecture=self.reconnaitre)
        except OSError as e:
            return -1, str(e)

    def lire(self):
        temp, limite = smart.temperature(self.disque)
        if temp is None or self.fini.is_set():
            return
        self.premiere = self.premiere or temp
        self.haute = max(self.haute or temp, temp)
        self.limite = self.limite or limite
        self.degres = temp
        self.annoncer()
        if self.limite and temp >= self.limite:
            self.arret = self.arret or "chaleur"

    def reconnaitre(self, texte):
        """texte : la fin de ce que WinSAT a écrit, à l'écran ou dans son journal. Une étape
        annoncée aux deux endroits, ou relue, ne compte qu'une fois."""
        with self.verrou:
            for cle, options in performances.etapes(texte, self.etape):
                if options in self.vues.get(cle, ()) or self.fini.is_set():
                    continue
                self.vues.setdefault(cle, set()).add(options)
                self.etape = cle
                self.annoncer()
                if self.rang():  # sinon, durée encore inconnue : la barre reste animée
                    self.core.progress(performances.avancement(self.vues))

    def rang(self):
        """Combien des mesures gardées ont commencé, dans l'ordre choisi par WinSAT."""
        return sum(cle in performances.PARTS for cle in self.vues)

    def annoncer(self):
        rang = self.rang() if self.etape in performances.PARTS else 0
        self.core.suivi_mesure(self.etape, rang, self.degres)

    def lire_journal(self):
        """Selon la version de Windows, WinSAT n'écrit à l'écran qu'à la fin : son journal, lui,
        avance avec la mesure."""
        try:
            with open(self.journal, "rb") as f:
                if os.path.getsize(self.journal) < self.debut_journal:  # recommencé par WinSAT
                    self.debut_journal = 0
                f.seek(max(self.debut_journal, os.path.getsize(self.journal) - 20_000))
                texte = f.read().replace(b"\0", b"")  # parfois écrit sur deux octets par lettre
        except OSError:
            return
        self.reconnaitre(texte.decode("ascii", errors="replace"))

    def suivre(self):
        while self.disque is not None and not self.fini.wait(self.PAUSE):
            self.lire()

    def ecouter(self):
        while not self.fini.wait(0.3):
            self.lire_journal()
            if self.core.arret():
                self.arret = self.arret or "demande"
            if self.arret:
                self.core.couper()

    def usure(self, modele):
        return None if self.disque is None else smart.lire(self.disque, modele or "").get("usure")

    def explication(self):
        """Lignes du journal après un arrêt."""
        langue = self.core.langue

        def degres(valeur):
            return lisible(langue, f"{valeur}\u00a0°C")

        rien = t(langue, "perf_rien")
        if self.arret == "demande":
            return [t(langue, "perf_arretee"), rien]
        return ["⚠️ " + t(langue, "perf_chaude", temp=degres(self.haute)), rien,
                "💡 " + t(langue, "perf_refroidir"),
                "🌡️ " + t(langue, "perf_temperatures", nom=t(langue, "perf_disque"),
                          debut=degres(self.premiere), haut=degres(self.haute))]


class SuiviMemoire(memoire.Suivi):
    """Pendant le test de la mémoire : la barre, l'essai en cours et le journal."""

    def __init__(self, core, minutes=5):
        self.core, self.avancer = core, core.progress
        # une ligne au journal toutes les cinq minutes ; plus rarement au-delà d'une heure,
        # pour qu'il reste court
        self.pas = next((pas for pas in (5, 10, 15, 30) if minutes <= 12 * pas), 60)
        self.debut, self.point = time.monotonic(), self.pas

    def etape(self, cycle, essai, erreurs):
        self.core.suivi_memoire(cycle, essai, erreurs)

    def premiere_erreur(self, essai):
        langue = self.core.langue
        self.core.log(gravite.marque(gravite.CRITIQUE, t(
            langue, "mem_premiere", essai=t(langue, "mem_t_" + essai))))

    def cycle_fini(self, cycle, erreurs):  # les suivants se lisent sous le journal
        langue, minutes = self.core.langue, int(time.monotonic() - self.debut) // 60
        if cycle == 1 and not erreurs:
            self.core.log(t(langue, "mem_cycle_ok"))
        elif minutes >= self.point:
            self.core.log(t(langue, "mem_point_ko" if erreurs else "mem_point_ok", n=minutes,
                            cycles=entier(langue, cycle), erreurs=entier(langue, erreurs)))
        if minutes >= self.point:
            self.point = (minutes // self.pas + 1) * self.pas

    def rendu(self, octets):
        self.core.log("🔵 " + t(self.core.langue, "mem_rendu", taille=self.core._taille(octets)))

    def repris(self, octets):
        self.core.log("🔵 " + t(self.core.langue, "mem_repris", taille=self.core._taille(octets)))


class CoreMaintenance(Diagnostic):
    def __init__(self, log=print, progress=lambda valeur: None, langue="fr"):
        self.langue = langue
        self.erreurs_disque = None  # None : pas encore analysé
        self.reseau = None  # réparation à proposer ; "" : plus aucune
        self.panne = None  # résumé du dernier diagnostic réseau
        self.a_voir = None  # « hosts » et « proxy », s'ils sont à vérifier, après un diagnostic
        self.securite = None  # « antivirus » et « exclusions », s'ils sont à voir
        self.dns = None  # DNS en panne : ce que la fenêtre de choix doit afficher
        self.dns_restaurable = None  # un réglage DNS d'origine est enregistré
        self.etat = None  # (niveau, nombre) pour la pastille du tableau de bord
        self.rapport = ""
        self.maj_disponibles = None
        self.gros_fichiers = None  # (taille, chemin) proposés à la suppression
        self.partiel = False    # une partie seulement a réussi
        self.annule = False     # arrêtée par l'utilisateur, sans résultat
        self.paquets = []       # (nom, identifiant, version, nouvelle)
        self.selection = None   # identifiants cochés, None : tous
        self.arret = lambda: False  # arrêt demandé par l'interface
        self.suivi_mesure = lambda etape, rang, degres: None  # pendant la mesure des performances
        self.suivi_memoire = lambda cycle, essai, erreurs: None  # pendant le test de la mémoire
        self.erreur_memoire = None  # vrai ou faux après un test de la mémoire
        self.processus = set()  # commandes en cours
        self.a_reparer = False  # contrôle sans réparation : des fichiers de Windows sont endommagés
        self.abandonne = False  # fenêtre fermée pendant une lecture
        self.log = log
        self.progress = progress

    def _taille(self, octets):
        return taille_lisible(octets, self.langue)

    suivi = None  # reçoit les événements de la barre segmentée
    a_cibler = frozenset()  # logiciels que winget ne met à jour que si on les désigne
    suivi_octets = False  # activé pendant l'installation d'un logiciel par winget

    def abandonner(self):
        """Arrête les commandes en cours et empêche les suivantes. Pour les lectures seulement."""
        self.abandonne = True
        self.couper()

    def couper(self):
        """Termine les commandes en cours."""
        for processus in list(self.processus):
            with contextlib.suppress(OSError):  # elle vient de se terminer
                processus.kill()

    def _executer(self, commande, encodage="oem", entree=None, limite=2000, delai=None,
                  lecture=None, avancee=True):
        """Lance une commande, suit sa progression, retourne (code, sortie).
        avancee : la commande peut écrire sa progression (« 50 % »), à suivre et à retirer. Jamais
        pour une liste : un nom peut contenir un pourcentage.
        lecture : reçoit la fin de la sortie, à chaque ajout.
        delai : secondes laissées à une lecture ; ensuite elle est arrêtée (SansReponse).
        Jamais pour une modification : interrompre DISM ou SFC en pleine réparation est risqué."""
        decodeur = codecs.getincrementaldecoder(encodage)(errors="replace")
        sortie, depasse = "", threading.Event()
        avancee = avancee and commande[0] != "powershell"  # nos scripts n'en écrivent jamais
        with subprocess.Popen(
            systeme.commande(commande),
            stdin=subprocess.PIPE if entree else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ) as processus, self._surveiller(processus, delai, depasse):
            if entree:
                processus.stdin.write(entree)
                processus.stdin.close()
            while True:
                bloc = processus.stdout.read1(4096)
                if not bloc:
                    break
                sortie += decodeur.decode(bloc)
                if lecture:
                    lecture(sortie[-2000:])
                valeurs = None if lecture or not avancee else POURCENT.findall(sortie[-200:])
                if valeurs:
                    self.progress(min(int(valeurs[-1]), 100))
                tailles = OCTETS.findall(sortie[-200:]) if self.suivi_octets else None
                if tailles:
                    lu, u1, total, u2 = tailles[-1]
                    lu = float(lu.replace(",", ".")) * UNITES[u1]
                    total = float(total.replace(",", ".")) * UNITES[u2]
                    if total:  # téléchargé : l'installation ne donne plus de mesure
                        self.progress(int(100 * lu / total) if lu < total else -1)
        if depasse.is_set():
            raise SansReponse(delai // 60)
        # DISM peut écrire son verdict à la suite de sa barre : on n'enlève que la barre
        lignes = [BARRE_DISM.sub("", l).strip() for l in re.split(r"[\r\n]+", sortie)]
        utiles = [l for l in lignes if l and not (avancee and POURCENT.search(l))]
        return processus.returncode, "\n".join(utiles)[-limite:]

    @contextlib.contextmanager
    def _surveiller(self, processus, delai, depasse):
        """Le temps de la commande : elle peut être arrêtée par abandonner() ou par le délai."""
        def couper():
            depasse.set()
            processus.kill()

        minuterie = threading.Timer(delai or 0, couper)
        minuterie.daemon = True  # ne retient jamais la fermeture
        self.processus.add(processus)
        if self.abandonne:
            processus.kill()
        elif delai:
            minuterie.start()
        try:
            yield
        finally:
            minuterie.cancel()
            self.processus.discard(processus)

    def clean_temp(self, age_min_heures=24):
        """Supprime les fichiers temporaires créés et modifiés il y a plus de 24 h."""
        uniques, refuses = dossiers_temp()
        refus = ["🟠 " + t(self.langue, cle, d=d) for cle, d in refuses]
        self.partiel = bool(refus)
        limite = time.time() - age_min_heures * 3600
        compte = {"supprimes": 0, "ignores": 0, "octets": 0}

        for i, dossier in enumerate(uniques, 1):
            self.log(t(self.langue, "nettoyage", d=dossier))
            with parcours.fichiers_en_ligne_visibles():  # donc reconnus, et laissés en place
                self._vider(dossier, limite, compte)
            self.progress(int(100 * i / len(uniques)))

        if not uniques:
            return False, "\n".join(refus) or t(self.langue, "aucun_dossier")
        return True, "\n".join(refus + [
            t(self.langue, "supprimes", s=compte["supprimes"], i=compte["ignores"]),
            t(self.langue, "libere", taille=taille_lisible(compte["octets"], self.langue))])

    def _vider(self, dossier, limite, compte):
        try:
            entrees = list(os.scandir(dossier))
        except OSError:
            compte["ignores"] += 1
            return
        for entree in entrees:
            try:
                infos = entree.stat(follow_symlinks=False)
                # Ne jamais traverser un lien : on effacerait des fichiers hors de Temp
                if (stat.S_ISLNK(infos.st_mode)
                        or getattr(infos, "st_file_attributes", 0) & REPARSE_POINT):
                    continue
                if stat.S_ISDIR(infos.st_mode):
                    if dossier_de_l_application(entree.path):
                        continue
                    self._vider(entree.path, limite, compte)
                    if est_ancien(infos, limite) and not os.listdir(entree.path):
                        suppression.effacer(entree.path, dossier=True)
                elif est_ancien(infos, limite):
                    suppression.effacer(entree.path)
                    compte["supprimes"] += 1
                    compte["octets"] += infos.st_size
            except OSError:
                compte["ignores"] += 1

    def battery_health(self):
        """Usure de la batterie d'après le rapport de Windows. Lecture seule."""
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "batterie.xml")
            code, sortie = self._executer(
                ["powercfg", "/batteryreport", "/xml", "/output", chemin], delai=DELAI_LECTURE)
            try:
                batteries = lire_batteries(chemin) if code == 0 else None
            except (OSError, ElementTree.ParseError):
                batteries = None
        if batteries is None:
            return False, self._illisible(sortie, code, "powercfg /batteryreport")
        if not batteries:
            return True, t(self.langue, "bat_aucune")
        lignes, niveaux = [], []
        for i, (nom, origine, actuelle, cycles) in enumerate(batteries, 1):
            lignes.append(t(self.langue, "bat_nom", n=i, nom=nom))
            if not origine or not actuelle:  # rien n'est supposé
                niveaux.append(gravite.INFO)
                lignes.append(gravite.marque(gravite.INFO, t(self.langue, "bat_inconnue")))
                continue
            # une batterie neuve dépasse souvent sa capacité annoncée
            pct = min(100, round(actuelle * 100 / origine))
            lignes.append(t(self.langue, "bat_capacite", actuelle=nombre(self.langue, actuelle / 1000),
                            origine=nombre(self.langue, origine / 1000)))
            lignes.append(t(self.langue, "bat_sante", pct=pct,
                            cycles=cycles or t(self.langue, "bat_cycles_inconnus")))
            if pct >= 80:
                lignes.append("✅ " + t(self.langue, "bat_bon"))
                continue
            niveau = gravite.INFO if pct >= 60 else gravite.SURVEILLER
            niveaux.append(niveau)
            lignes.append(gravite.marque(
                niveau, t(self.langue, "bat_usee" if pct >= 60 else "bat_faible")))
        self.partiel = bool(niveaux)
        self.etat = (max(niveaux, default=0), len(niveaux))
        return not niveaux, "\n".join(lignes)

    def performance_test(self):
        """Mesure avec WinSAT, l'outil de Windows. Ne modifie rien sur le PC."""
        if sur_batterie():  # WinSAT refuse de mesurer
            self.partiel = True
            return False, t(self.langue, "perf_secteur")
        mode = performances.mode_alimentation()
        self.log(t(self.langue, "perf_debut"))
        self.progress(-1)  # durée inconnue
        debut = time.time()
        with SuiviMesure(self) as suivi:
            code, sortie = suivi.lancer(["winsat", "formal", "-restart", "clean"])
        apres = performances.derniere(performances.dossier()) if code == 0 else None
        if not apres or apres[0] < debut - 2:  # jamais un ancien résultat présenté comme neuf
            if suivi.arret:
                self.partiel, self.annule = True, suivi.arret == "demande"
                return False, "\n".join(suivi.explication())
            return False, self._echec(t(self.langue, "perf_echec", code=code & 0xFFFFFFFF),
                                      sortie, f"WinSAT (code {code})")

        date, chemin, notes, debits, materiel = apres
        garde = self._garder_mesure(chemin, historique.mesure(
            date, debits, materiel, "app", libre=espace_libre(), temp=suivi.haute,
            limite=suivi.limite, usure=suivi.usure(materiel["disque"]), mode=mode))

        def debit(cle):
            return historique.debit(self.langue, debits[cle])

        details = {
            "cpu": f"{t(self.langue, 'perf_compression')} {debit('cpu')}",
            "ram": debit("ram"),
            "disque": f"{t(self.langue, 'perf_seq')} {debit('seq')} · "
                      f"{t(self.langue, 'perf_alea')} {debit('alea')}"}
        lignes = ["▸ " + t(self.langue, "perf_titre", max=nombre(self.langue, performances.NOTE_MAX))]
        lignes += [f"{t(self.langue, 'perf_' + cle):<18}: {nombre(self.langue, notes[cle])}   {detail}"
                   for cle, detail in details.items()]
        lignes.append("▸ " + t(self.langue, "perf_comparaison"))
        role, suite = historique.comparaison(self.langue, historique.Analyse(garde))
        lignes += suite
        lignes.append("📈 " + t(self.langue, "perf_toutes", nom=t(self.langue, "op_perf")))
        niveau = {"alerte": gravite.SURVEILLER, "info": gravite.INFO}.get(role, 0)
        self.partiel = bool(niveau)
        self.etat = (niveau, 1 if niveau else 0)
        return not niveau, "\n".join(lignes)

    def _garder_mesure(self, chemin, mesure):
        """Ajoute la mesure à l'historique et le rend, elle en dernier."""
        try:
            historique.ajouter(chemin, mesure)
        except OSError as e:
            noter(f"Historique des performances : {e!r}")
            self.log("🟠 " + t(self.langue, "perf_non_gardee"))
        anciennes = [m for m in historique.charger() if m["date"] < mesure["date"]]
        return anciennes + [mesure]

    def memory_test(self):
        """Test de la mémoire libre. Ne modifie rien sur le PC."""
        totale, libre = memoire.physique()
        zones = memoire.reserver(memoire.taille_a_tester(libre))
        if not zones:
            self.partiel = True
            return False, t(self.langue, "mem_insuffisante")
        reservee = sum(map(len, zones))
        minutes = self.selection or 5  # durée choisie dans la fenêtre de lancement
        debut = time.monotonic()
        try:
            self.log(t(self.langue, "mem_debut", taille=self._taille(reservee), n=minutes))
            fixee = memoire.verrouiller(zones, self.arret) >= reservee
            bilan = memoire.tester(zones, minutes * 60, SuiviMemoire(self, minutes), self.arret,
                                   memoire.a_rendre, memoire.a_reprendre)
        finally:
            memoire.liberer(zones)
        self.erreur_memoire = bool(bilan.erreurs)
        if not bilan.complet and not bilan.erreurs:
            self.partiel = self.annule = True
            return False, t(self.langue, "mem_arrete")
        materiel = self._erreurs_materielles(time.monotonic() - debut) if bilan.complet else 0
        alertes = [gravite.marque(gravite.SURVEILLER, t(self.langue, "mem_whea", n=materiel))
                   ] if materiel else []
        if bilan.erreurs:
            titre = [gravite.marque(gravite.CRITIQUE, t(
                self.langue, "mem_erreurs", n=entier(self.langue, bilan.erreurs),
                total=entier(self.langue, bilan.blocs)))]
            suite = ["💡 " + par_phrases(t(self.langue, "mem_conseil")), "",
                     "▸ " + t(self.langue, "mem_confirmer"),
                     *("• " + t(self.langue, cle)
                       for cle in ("mem_notre", "mem_autre", "mem_microsoft"))]
        else:
            self.partiel = bool(materiel)
            titre = [t(self.langue, "mem_aucune")]
            suite = ["💡 " + t(self.langue, "mem_limite")]
        if not fixee:
            suite.insert(0, "🔵 " + t(self.langue, "mem_non_fixee"))
        return not (bilan.erreurs or materiel), "\n".join(
            [*titre, *alertes, *self._bilan_memoire(bilan, totale), *suite])

    def _bilan_memoire(self, bilan, totale):
        """Ce qui a été testé, et le résultat de chaque essai."""
        testee = bilan.blocs * memoire.MIO
        relus = (f"{entier(self.langue, round(bilan.relus / memoire.GIO))} "
                 f"{'Go' if self.langue == 'fr' else 'GB'}")
        valeurs = [("mem_testee", t(self.langue, "mem_sur", taille=self._taille(testee),
                                    totale=self._taille(totale))),
                   *([("mem_reprise", t(self.langue, "mem_reprise_n",
                                        taille=self._taille(bilan.repris * memoire.MIO),
                                        n=entier(self.langue, bilan.cycles_repris)))]
                     if bilan.repris else []),
                   ("mem_cycles", t(self.langue, "mem_fois", n=entier(self.langue, bilan.cycles))
                    if bilan.cycles > 1 else str(bilan.cycles)),
                   ("mem_relus", lisible(self.langue, relus))]
        if bilan.erreurs:
            valeurs.append(("mem_repete", t(self.langue, "mem_repete_oui" if bilan.repete
                                            else "mem_repete_non")))
        lignes = ["▸ " + t(self.langue, "mem_bilan")]
        lignes += [f"{t(self.langue, cle):<18}: {valeur}" for cle, valeur in valeurs]
        lignes.append("▸ " + t(self.langue, "mem_essais"))
        for essai in memoire.TESTS:
            nom = t(self.langue, "mem_t_" + essai)
            nom = nom[0].upper() + nom[1:]
            touches = len(bilan.essais.get(essai, ()))
            if touches:
                lignes.append("❌ " + t(self.langue, "mem_essai_ko", nom=nom,
                                       n=entier(self.langue, touches)))
            elif bilan.cycles:  # arrêté pendant le premier cycle : tous n'ont pas été faits
                lignes.append("✅ " + nom)
        if totale > testee:
            lignes.append(t(self.langue, "mem_non_testee", taille=self._taille(totale - testee)))
        return lignes

    def _erreurs_materielles(self, secondes):
        """Erreurs notées par Windows (WHEA) pendant le test ; 0 aussi si elles sont illisibles."""
        script = """try { $n = @(Get-WinEvent -FilterHashtable @{LogName='System'
ProviderName='Microsoft-Windows-WHEA-Logger'; Level=1,2,3
StartTime=(Get-Date).AddSeconds(-DUREE)} -ErrorAction Stop).Count
} catch { if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { $_; exit 1 }; $n = 0 }
'whea|{0}' -f $n""".replace("DUREE", str(int(secondes) + 1))
        try:
            code, sortie = self._powershell(script)
        except (OSError, SansReponse) as e:
            noter(f"Erreurs matérielles pendant le test de la mémoire : {e!r}")
            return 0
        lu = re.search(r"^whea\|(\d+)\s*$", sortie, re.M)
        if code or not lu:
            noter(f"Erreurs matérielles pendant le test de la mémoire (code {code}) : {sortie[:500]}")
            return 0
        return int(lu[1])

    def _brut(self, commande):
        """Sortie complète et intacte d'une commande (octets), pour une sauvegarde."""
        resultat = subprocess.run(systeme.commande(commande), capture_output=True, timeout=60,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return resultat.returncode, resultat.stdout

    def sauvegarder_reseau(self):
        """Enregistre la configuration réseau ; chemins des deux fichiers, ou None.
        Le second garde la réponse de netsh telle quelle : « netsh exec » peut la relire."""
        dossier = os.path.join(os.environ.get("LOCALAPPDATA", "."), "k1rOuX")
        base = os.path.join(dossier, f"network_{time.strftime('%Y%m%d_%H%M%S')}")
        contenus = {}
        for commande, chemin in ((["ipconfig", "/all"], base + ".txt"),
                                 (["netsh", "interface", "dump"], base + "_netsh.txt")):
            try:
                code, sortie = self._brut(commande)
            except (OSError, subprocess.SubprocessError):
                return None
            if code != 0 or not sortie.strip():
                return None
            contenus[chemin] = sortie
        lisible = base + ".txt"
        contenus[lisible] = contenus[lisible].decode(
            "oem" if sys.platform == "win32" else "utf-8", "replace").encode("utf-8-sig")
        try:
            os.makedirs(dossier, exist_ok=True)
            for chemin, contenu in contenus.items():
                with open(chemin, "wb") as fichier:
                    fichier.write(contenu)
        except OSError:
            return None
        return tuple(contenus)

    def network_fix(self):
        """Réparation douce, sans redémarrage, puis nouveau diagnostic."""
        for i, commande in enumerate(("/flushdns", "/release", "/renew"), 1):
            self.log("> ipconfig " + commande)
            self._executer(["ipconfig", commande])
            self.progress(i * 25)
        self.reseau = None
        succes, message = self.network_test()
        if succes:
            self.reseau = ""
            return succes, t(self.langue, "netfix_ok") + "\n" + message
        if not self.reseau:  # rien de mesuré ou plus rien de branché : ne rien proposer
            return False, message
        lignes = [t(self.langue, "netfix_ko"), message]
        if self.reseau == "dnschange":
            return False, "\n".join(lignes)
        if self.panne == "net_box_seule":  # la panne est au-delà du PC
            self.reseau = ""
        else:
            self.reseau = "netreset"  # seulement maintenant : la réparation complète
            lignes.append(t(self.langue, "netfix_dernier_recours"))
        return False, "\n".join(lignes)

    def network_reset(self):
        """Réinitialise Winsock et TCP/IP, seulement après sauvegarde."""
        chemins = self.sauvegarder_reseau()
        if not chemins:
            return False, t(self.langue, "netreset_sans_sauvegarde")
        for chemin in chemins:
            self.log(t(self.langue, "netreset_sauvegarde", chemin=chemin))
        codes, sorties = [], []
        for commande in (["netsh", "winsock", "reset"], ["netsh", "int", "ip", "reset"]):
            self.log("> " + " ".join(commande))
            code, sortie = self._executer(commande)
            codes.append(code)
            sorties.append(f"> {' '.join(commande)} (code {code})\n{sortie}")
            self.progress(len(codes) * 50)
        if codes == [0, 0]:
            self.reseau = ""
            return True, t(self.langue, "netreset_ok")
        if 0 in codes:
            # « accès refusé » sur un élément de TCP/IP : le reste est réinitialisé
            self.partiel, self.reseau = True, ""
            self.rapport = "===== netsh =====\n" + "\n".join(sorties)
            return False, t(self.langue, "netreset_partiel") + "\n" + t(self.langue, "rapport")
        return False, self._echec(t(self.langue, "netreset_echec"), "\n".join(sorties),
                                  "netsh", detail=phrase_utile(sortie))

    def run_chkdsk(self):
        """Analyse en ligne : pas de redémarrage ni de question O/N."""
        # Redirigé, chkdsk écrit en ANSI (cp1252) et non dans la page OEM de la console
        code, sortie = self._executer(["chkdsk", "C:", "/scan"], "mbcs", limite=50000)
        self.erreurs_disque = code != 0
        self.rapport = f"===== CHKDSK (code {code}) =====\n{sortie}"
        lignes = [t(self.langue, "fs_ok") if code == 0
                  else t(self.langue, "fs_non", code=code)]
        disque = shutil.disk_usage("C:\\")
        lignes.append(t(self.langue, "espace", libre=round(disque.free / 1024 ** 3),
                        total=round(disque.total / 1024 ** 3),
                        pct=round(100 * disque.free / disque.total)))
        ko = secteurs_defectueux(sortie)
        if ko is not None:
            lignes.append(t(self.langue, "secteurs", icone="⚠️" if ko else "✅", ko=ko))
        elif code == 0:  # jamais passé sous silence ; en cas d'échec, le bilan manque
            lignes.append(t(self.langue, "secteurs", icone="🔵", ko="—"))
        if ko:
            lignes.append("💡 " + t(self.langue, "secteurs_conseil",
                                    nom=t(self.langue, "op_disks")))
            self.partiel = code == 0  # système de fichiers sain, mais disque à surveiller
        elif code:
            lignes += gravite.conseil(self.langue, [gravite.SURVEILLER])
        lignes.append(t(self.langue, "rapport"))
        return code == 0 and not ko, "\n".join(lignes)

    def planifier_chkdsk(self):
        # La réponse attendue dépend de la langue de Windows
        noyau = ctypes.windll.kernel32
        reponse = reponse_chkdsk(noyau.GetUserDefaultUILanguage(),
                                 noyau.GetSystemDefaultUILanguage())
        self._executer(["chkdsk", "C:", "/f", "/r"], "mbcs", reponse)
        ok = chkdsk_planifie()
        return ok, t(self.langue, "repair_ok" if ok else "repair_non")

    def empty_bin(self):
        contenu = lire_corbeille()
        if contenu is None:
            return False, t(self.langue, "bin_erreur")
        if contenu[0] == 0:
            return True, t(self.langue, "bin_vide")
        # 7 : sans confirmation, sans fenêtre de progression, sans son
        if ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7) != 0:
            return False, t(self.langue, "bin_erreur")
        return True, t(self.langue, "bin_ok", taille=taille_lisible(contenu[1], self.langue))

    def flush_dns(self):
        code, sortie = self._executer(["ipconfig", "/flushdns"])
        if code == 0:
            return True, t(self.langue, "dns_ok")
        return False, self._echec(t(self.langue, "dns_non", code=code), sortie,
                                  f"ipconfig /flushdns (code {code})")

    def check_disks(self):
        script = r"""[Console]::OutputEncoding=[Text.Encoding]::UTF8
Get-PhysicalDisk | ForEach-Object { $c = $null
try { $c = $_ | Get-StorageReliabilityCounter -ErrorAction Stop } catch {}
'{0}|{1}|{2}|{3}|{4}|{5}|{6}|{7}|{8}' -f $_.FriendlyName,$_.MediaType,[math]::Round($_.Size/1GB),$_.HealthStatus,$c.Temperature,$c.Wear,$c.PowerOnHours,$_.DeviceId,$_.LogicalSectorSize }"""
        code, sortie = self._executer(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script], "utf-8-sig",
            delai=DELAI_LECTURE)
        disques = [l.split("|") for l in sortie.splitlines() if l.count("|") == 8]
        if code != 0 or not disques:
            return False, self._echec(t(self.langue, "disque_inconnu"), sortie,
                                      f"Get-PhysicalDisk (code {code})")
        lignes, alertes, niveaux = [], 0, []
        for nom, type_, go, etat, temp, usure, heures, numero, secteur in disques:
            # lecture directe du disque : elle complète et prime sur les compteurs de Windows
            direct = smart.lire(numero, nom, secteur)
            signes = direct.get("signes", [])
            icone = {"Healthy": "✅", "Unhealthy": "❌"}.get(etat, "⚠️")
            if signes and icone == "✅":
                icone = "⚠️"
            alertes += icone != "✅"
            if etat == "Unhealthy":
                niveaux.append(gravite.CRITIQUE)
            elif icone != "✅":
                niveaux.append(gravite.SURVEILLER)
            connu = etat if etat in ("Healthy", "Warning", "Unhealthy") else "Unknown"
            lignes.append(t(self.langue, "disque", icone=icone, nom=nom, type=type_,
                            go=go, etat=t(self.langue, connu)))
            if temp.isdigit() and int(temp) == 0:
                temp = ""  # 0 °C : donnée non fournie
            if type_ != "SSD":
                usure = ""
            temp = str(direct.get("temp", temp))
            heures = str(direct.get("heures", heures))
            if type_ == "SSD":
                usure = str(direct.get("usure", usure))
            ecrit = direct.get("ecrit")
            if temp or usure or heures or ecrit:
                ligne = t(self.langue, "disque_details",
                          temp=f"{temp} °C" if temp else "—",
                          usure=f"{usure} %" if usure else "—",
                          heures=heures or "—")
                if ecrit:
                    ligne += "  •  " + t(self.langue, "disque_ecrit", to=nombre(self.langue, ecrit / 1e12))
                lignes.append(ligne)
            demarrages, brutaux = direct.get("demarrages"), direct.get("brutaux")
            if demarrages is not None or brutaux is not None:
                lignes.append(t(self.langue, "disque_demarrages",
                                n="—" if demarrages is None else demarrages,
                                brutaux="—" if brutaux is None else brutaux))
            if "media" in direct:
                lignes.append(t(self.langue, "disque_media", n=direct["media"]))
            elif "realloues" in direct or "instables" in direct:
                lignes.append(t(self.langue, "disque_secteurs",
                                n=direct.get("realloues", "—"), i=direct.get("instables", "—")))
            for cle, n in signes:
                niveau = gravite.SIGNES.get(cle, gravite.SURVEILLER)
                niveaux.append(niveau)
                lignes.append(gravite.marque(niveau, t(self.langue, cle, n=n)))
        self.etat = (max(niveaux, default=0), alertes)
        if alertes:
            resume = t(self.langue, "disques_alerte", n=alertes)
            lignes += gravite.conseil(self.langue, niveaux)
        else:
            resume = t(self.langue, "disques_ok", n=len(disques))
        return not alertes, "\n".join([resume] + lignes)

    def system_info(self):
        import securite  # pas en tête : ce module a besoin de celui-ci
        # chaque donnée est isolée : une requête en échec n'efface pas les autres
        script = r"""[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ErrorActionPreference='Stop'
$i = [Globalization.CultureInfo]::InvariantCulture  # calendrier fixe, quel que soit le pays
function A($cle, $bloc) { try { & $bloc | ForEach-Object { "$cle|$_" } } catch {} }
$o = Get-CimInstance Win32_OperatingSystem
A os { $o.Caption }
A version { $r = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'; "$($r.DisplayVersion) (build $($r.CurrentBuild).$($r.UBR))" }
A installe { $o.InstallDate.ToString('dd/MM/yyyy', $i) }
A allume { $u = (Get-Date) - $o.LastBootUpTime; "$($u.Days) j $($u.Hours) h $($u.Minutes) min" }
A nom { $env:COMPUTERNAME }
A cpu { Get-CimInstance Win32_Processor | ForEach-Object { "$($_.Name.Trim()) ($($_.NumberOfCores) C / $($_.NumberOfLogicalProcessors) T)" } }
A carte { Get-CimInstance Win32_BaseBoard | ForEach-Object { "$($_.Manufacturer) $($_.Product)" } }
A bios { Get-CimInstance Win32_BIOS | ForEach-Object { "$($_.SMBIOSBIOSVersion) ($($_.ReleaseDate.ToString('dd/MM/yyyy', $i)))" } }
A memoire { "{0:F1} / {1:F1} GB" -f ($o.FreePhysicalMemory/1MB), ($o.TotalVisibleMemorySize/1MB) }
A barrette { Get-CimInstance Win32_PhysicalMemory | ForEach-Object { "$($_.Capacity/1GB) GB, $($_.ConfiguredClockSpeed) MT/s, $($_.Manufacturer) $($_.PartNumber)".Trim() } }
A gpu { Get-CimInstance Win32_VideoController | ForEach-Object { "$($_.Name) (driver $($_.DriverVersion))" } }
A ip { CARTES | ForEach-Object { "$($_.IPv4Address.IPAddress) ($($_.InterfaceAlias))" } }
A mac { Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { "$($_.MacAddress) ($($_.Name))" } }
""".replace("CARTES", serveurs_dns.CARTES)
        code, sortie = self._executer(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            "utf-8-sig", limite=8000, delai=DELAI_LECTURE)
        donnees = {}
        for ligne in sortie.splitlines():
            cle, sep, valeur = ligne.partition("|")
            if sep:
                donnees.setdefault(cle, []).append(valeur.strip())
        if "os" not in donnees:
            return False, self._illisible(sortie, code, "PowerShell")
        lignes = []
        for section, cles in (("si_systeme", ("os", "version", "installe", "allume", "nom")),
                              ("si_materiel", ("cpu", "carte", "bios", "memoire", "barrette", "gpu")),
                              ("si_reseau", ("ip", "mac"))):
            lignes.append("▸ " + t(self.langue, section))
            for cle in cles:
                for v in donnees.get(cle, ["—"]):
                    if cle in ("memoire", "barrette"):
                        v = DECIMALE_GB.sub(
                            lambda m: nombre(self.langue, float(f"{m[1]}.{m[2]}")), v)
                    v = lisible(self.langue, v)
                    if self.langue == "fr":
                        v = v.replace(" GB", " Go")
                    else:
                        v = re.sub(r"(\d+) j ", r"\1 d ", v)
                    lignes.append(f"{t(self.langue, 'si_' + cle):<23}: {v}")
        details, self.securite, graves = securite.examiner(self)
        lignes += ["▸ " + t(self.langue, "si_securite"), *details]
        if graves:
            self.partiel = True
            lignes.insert(0, t(self.langue, "sec_points_un" if graves == 1 else "sec_points_deux"))
        return True, "\n".join(lignes)

    def network_test(self):
        import redirections  # pas en tête : ce module a besoin de celui-ci
        script = r"""[Console]::OutputEncoding=[Text.Encoding]::UTF8
function P($cle, $hote) { $p = New-Object Net.NetworkInformation.Ping; $ms = @()
  1..4 | ForEach-Object { try { $r = $p.Send($hote, 1500); if ($r.Status -eq 'Success') { $ms += $r.RoundtripTime } } catch {} }
  $moy = if ($ms.Count) { [math]::Round(($ms | Measure-Object -Average).Average) } else { -1 }
  "$cle|$hote|$($ms.Count)|$moy" }
$c = CARTES | Select-Object -First 1
$g = $c.IPv4DefaultGateway.NextHop
$d = @{}
$srv = ($c.DNSServer | Where-Object AddressFamily -eq 2).ServerAddresses | Select-Object -First 1
if ($srv) { $d.Server = $srv }
if ($g) { P 'gw' $g }
$n = P 'net' '1.1.1.1'
if ($n -like '*|0|-1') { P 'net' 'SECONDE' } else { $n }
$s = [Diagnostics.Stopwatch]::StartNew()
try { Resolve-DnsName 'www.microsoft.com' -DnsOnly -NoHostsFile @d -ErrorAction Stop | Out-Null; "dns|www.microsoft.com|1|$($s.ElapsedMilliseconds)" }
catch { "dns|www.microsoft.com|0|-1" }
try { "cartes|$(@(Get-NetAdapter -Physical -ErrorAction Stop | Where-Object Status -eq 'Up').Count)" } catch {}"""
        pays = serveurs_dns.pays()
        script = script.replace("SECONDE", serveurs_dns.seconde_adresse(pays))
        script = script.replace("CARTES", serveurs_dns.CARTES)
        code, sortie = self._executer(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            "utf-8-sig", delai=DELAI_LECTURE)
        mesures = {p[0]: p[1:] for p in (l.split("|") for l in sortie.splitlines())
                   if len(p) == 4}
        if "net" not in mesures or "dns" not in mesures:
            return False, self._echec(t(self.langue, "net_illisible"), sortie,
                                      f"PowerShell (code {code})")
        hote_dns, ok, ms_dns = mesures["dns"]
        config = self._config_dns()
        analyse = serveurs_dns.analyser(config, pays) if config else None
        resolu, indirect = ok == "1", False
        if analyse and analyse["etat"] is not None:
            resolu = analyse["etat"]  # ce que disent les serveurs eux-mêmes
            if not resolu and self._windows_resout():  # DNS chiffré, filtrage…
                resolu = indirect = True
        recus = {c: int(mesures[c][1]) for c in ("gw", "net") if c in mesures}
        internet = recus["net"]
        if (indirect or not resolu) and analyse and analyse["temoins_ok"]:
            internet = internet or 4  # le ping est bloqué, mais Internet répond
        self.panne = resume_reseau(recus.get("gw"), internet, resolu)
        lignes = []
        for cle, n in recus.items():
            hote, _, ms = mesures[cle]
            icone = "✅" if n > 2 else "⚠️"
            # beaucoup de box ignorent le ping : sans importance si Internet répond
            if cle == "gw" and not n and recus["net"] and resolu:
                icone = "🔵"
            lignes.append(t(self.langue, "net_" + cle, icone=icone,
                            hote=hote, recus=n, ms=ms if n else "—"))
        self.reseau, self.dns = "" if resolu else "netfix", None
        self.dns_restaurable = serveurs_dns.a_restaurer(config)
        # rien de branché : aucune réparation ne peut agir. Une carte connectée sans
        # adresse, ou un nombre illisible, laisse la réparation proposée
        if self.panne == "net_aucune" and "cartes|0" in sortie.splitlines():
            self.reseau = ""
        if analyse:
            lignes += self._lignes_dns(analyse, "⚠️" if indirect else "❌")
        if not (analyse and analyse["mesures"]):  # réglage illisible : test de Windows
            lignes.append(t(self.langue, "net_dns", icone="✅" if resolu else "❌",
                            hote=hote_dns, ms=ms_dns if ok == "1" else "—"))
        if self.panne in ("net_ping", "net_instable"):
            self.partiel = True
        if indirect:
            self.partiel = True
            lignes.append(par_phrases(t(self.langue, "net_dns_indirect")))
        elif resolu and analyse and analyse["muets"]:
            self.partiel = True
            lignes.append(par_phrases(t(self.langue, "net_dns_un_muet")))
        if not resolu and analyse and analyse["etat"] is False:
            if config["vpn"] or config["domaine"]:  # des adresses internes en dépendent
                lignes.append(par_phrases(t(self.langue, "net_dns_vpn")))
            else:
                self.reseau = "dnschange"
                self.dns = self._choix_dns(config, pays, analyse, True)
                lignes.append(par_phrases(t(self.langue, "net_dns_proposer")))
        reglages, self.a_voir = redirections.examiner(self.langue)
        resume = self.panne
        if self.a_voir and resolu:  # une panne reste une panne
            self.partiel = True
            if resume == "net_ok":
                resume = "net_ok_un" if len(self.a_voir) == 1 else "net_ok_deux"
        return resolu, "\n".join([par_phrases(t(self.langue, resume))] + lignes + reglages)

    def _windows_resout(self):
        """Second avis quand le test direct échoue. Un nom tiré au hasard ne peut pas
        venir du cache, et « ce nom n'existe pas » est bien une réponse."""
        nom = f"k1-{os.urandom(8).hex()}.microsoft.com"
        script = (f"try {{ Resolve-DnsName '{nom}' -DnsOnly -NoHostsFile -ErrorAction Stop "
                  "| Out-Null; 'alea|1' } catch { "
                  "if ($_.FullyQualifiedErrorId -like 'DNS_ERROR_RCODE_NAME_ERROR*') "
                  "{ 'alea|1' } else { 'alea|0' } }")
        return "alea|1" in self._powershell(script)[1].splitlines()

    def _lignes_dns(self, analyse, icone_muet="❌"):
        """Une ligne par DNS configuré : l'IPv6 réglé apparaît même s'il n'est pas testé."""
        lignes = []
        for adresse, temps in analyse["mesures"]:
            hote = lisible(self.langue, adresse.split("%")[0])
            if temps is None:
                lignes.append(t(self.langue, "net_serveur_muet", icone=icone_muet, hote=hote))
            else:
                lignes.append(t(self.langue, "net_serveur", icone="✅", hote=hote, ms=temps))
        for cle, adresses in (("net_serveur_non_teste", analyse["non_testes"]),
                              ("net_serveur_inactif", analyse["inactifs"])):
            lignes += [t(self.langue, cle, icone="🔵",
                         hote=lisible(self.langue, a.split("%")[0])) for a in adresses]
        return lignes

    def _choix_dns(self, config, pays, analyse, panne):
        """Ce que la fenêtre de choix des DNS doit afficher."""
        dns = serveurs_dns.propositions(config, pays, analyse["ipv6"])
        ipv6 = serveurs_dns.regler_ipv6(config, analyse["ipv6"])
        garde, retours = serveurs_dns.origine(
            config, ["auto"] + [c["id"] for c in dns["choix"]], ipv6)
        dns.update(carte=config["carte"], panne=panne, abime=serveurs_dns.abimees(),
                   ipv6=ipv6, garde=garde, retours=retours,
                   inactif6=bool(analyse["inactifs"]),
                   manuel=bool(config["fixe4"] or config["fixe6"]),
                   actuel=serveurs_dns.choix_actuel(config),
                   actuels=[a.split("%")[0] for a, _ in analyse["mesures"]])
        return dns

    def dns_list(self):
        """Outil « Changer de DNS » : teste les DNS actuels et proposés, sans rien modifier."""
        config = self._config_dns()
        if not config:
            return False, t(self.langue, "net_illisible")
        self.dns_restaurable = serveurs_dns.a_restaurer(config)
        if config["vpn"] or config["domaine"]:  # des adresses internes en dépendent
            self.partiel = True
            return False, par_phrases(t(self.langue, "net_dns_vpn"))
        pays = serveurs_dns.pays()
        self.progress(20)
        analyse = serveurs_dns.analyser(config, pays)
        self.progress(60)
        indirect = analyse["etat"] is False and self._windows_resout()
        panne = analyse["etat"] is False and not indirect
        self.dns = self._choix_dns(config, pays, analyse, panne)
        lignes = self._lignes_dns(analyse, "⚠️" if indirect else "❌")
        if indirect or analyse["etat"] is None or (analyse["etat"] and analyse["muets"]):
            self.partiel = True
        if indirect:
            lignes.append(par_phrases(t(self.langue, "net_dns_indirect")))
        elif analyse["etat"] and analyse["muets"]:
            lignes.append(par_phrases(t(self.langue, "net_dns_un_muet")))
        return not panne, "\n".join(lignes)

    def _config_dns(self):
        code, sortie = self._powershell(serveurs_dns.SCRIPT_CONFIG)
        return serveurs_dns.lire_config(sortie)

    def _regler_dns(self, guid, adresses, automatique):
        """(réglage accepté, résolution des noms fonctionnelle)."""
        code, sortie = self._powershell(
            serveurs_dns.script_reglage(guid, adresses, automatique), delai=None)
        lignes = sortie.splitlines()
        return "regle|1" in lignes, "resolu|1" in lignes

    def dns_apply(self):
        """Change les DNS après sauvegarde ; revient en arrière si cela échoue."""
        config = self._config_dns()
        if not config:
            return False, t(self.langue, "net_illisible")
        if config["vpn"] or config["domaine"]:
            return False, t(self.langue, "net_dns_vpn")
        choix, ipv6 = self.selection["id"], self.selection["ipv6"]
        adresses = serveurs_dns.adresses_de(choix, ipv6)
        # d'anciens réglages illisibles ne sont pas remplacés en silence
        avis = ["⚠️ " + t(self.langue, "dns_abime")] if serveurs_dns.abimees() else []
        if not serveurs_dns.sauvegarder(config):
            return False, "\n".join([t(self.langue, "dns_sauvegarde_ko")] + avis)
        self.dns_restaurable = True
        self.progress(30)
        regle, resolu = self._regler_dns(config["guid"], adresses, choix == "auto")
        self.progress(70)
        if regle and resolu:
            serveurs_dns.noter_applique(
                config["guid"], serveurs_dns.adresses_appliquees(choix, ipv6, config))
            self.dns_restaurable = serveurs_dns.a_restaurer()
            self.reseau = ""
            nom = (t(self.langue, "dns_automatique") if choix == "auto"
                   else next(serveurs_dns.nom_complet(self.langue, f.marque, f.genre)
                             for f in serveurs_dns.FOURNISSEURS if f.id == choix))
            lignes = [par_phrases(t(self.langue, "dns_change_ok", nom=nom))]
            if not self.dns_restaurable and not avis:  # sinon le bouton manque sans raison visible
                lignes.append("🔵 " + t(self.langue, "dns_origine"))
            if config["fixe6"] and not config["v6"] and choix != "auto":
                lignes.append(par_phrases(t(self.langue, "dns_v6_inactif")))
            return True, "\n".join(lignes + self._dns_en_place(resolu) + avis)
        anciennes = config["fixe4"] + config["fixe6"]
        retour, resolu = self._regler_dns(config["guid"], anciennes, True)
        if retour:  # le réglage d'avant est de nouveau en place
            serveurs_dns.noter_applique(config["guid"], anciennes)
            self.dns_restaurable = serveurs_dns.a_restaurer()
        cle = "dns_echec" if retour else "dns_echec_total"
        return False, "\n".join([self._echec_dns(cle)] + self._dns_en_place(resolu) + avis)

    def _echec_dns(self, cle):
        """Ce qui n'a pas marché, puis le conseil s'il y en a un."""
        return par_phrases(t(self.langue, cle)).replace("\n", "\n💡 ")

    def _dns_en_place(self, resolu):
        """Réglage relu dans Windows après un changement, chaque serveur testé : présenté
        comme « Vos DNS actuels ». Illisible, il n'est pas affiché : rien n'est supposé."""
        self.progress(85)
        try:
            config = self._config_dns()
            analyse = config and serveurs_dns.analyser(config, serveurs_dns.pays())
        except (OSError, SansReponse):  # le changement, lui, est déjà fait
            return []
        # muet alors que Windows trouve les sites : seul le test direct est bloqué
        serveurs = analyse and self._lignes_dns(analyse, "⚠️" if resolu else "❌")
        if not serveurs:
            return []
        mode = t(self.langue, "dns_manuel" if config["fixe4"] or config["fixe6"] else "dns_auto")
        return [t(self.langue, "dns_actuels_ok", carte=config["carte"], mode=mode)] + serveurs

    def dns_restore(self):
        """Remet les DNS tels qu'ils étaient avant le premier changement."""
        rates, oubliees, resolu = 0, 0, False
        try:
            reglages = serveurs_dns.sauvegardes()
        except originaux.Abimes:
            self.dns_restaurable = False
            return False, t(self.langue, "dns_abime")
        for guid, reglage in reglages.items():
            if serveurs_dns.carte_retiree(guid):  # plus rien à y remettre, et rien n'échoue
                serveurs_dns.oublier(guid)
                oubliees += 1
                continue
            try:
                adresses = reglage["fixe4"] + reglage["fixe6"]
                regle, resolu = self._regler_dns(guid, adresses, True)
            except (ValueError, KeyError, TypeError):
                regle = False
            if regle:
                serveurs_dns.oublier(guid)
            else:
                rates += 1
        self.dns_restaurable = bool(rates)
        retirees = ["🔵 " + t(self.langue, "dns_carte_retiree")] if oubliees else []
        if rates:
            return False, "\n".join([self._echec_dns("dns_restaurer_ko")] + retirees
                                    + self._dns_en_place(resolu))
        if oubliees and oubliees == len(reglages):  # aucun réglage n'a été touché
            self.partiel, self.etat = True, (gravite.INFO, oubliees)  # ni réussite ni échec
            return True, t(self.langue, "dns_carte_retiree")
        return True, "\n".join([t(self.langue, "dns_restaures")] + retirees
                               + self._dns_en_place(resolu))

    def _lecteurs(self):
        """Plusieurs lectures à la fois sur SSD ; une seule sur disque mécanique."""
        code, sortie = self._powershell(
            "$n = [string](Get-Partition -DriveLetter C).DiskNumber\n"
            "(Get-PhysicalDisk | Where-Object DeviceId -eq $n).MediaType")
        return 8 if code == 0 and sortie.strip() == "SSD" else 1

    def analyze_space(self, racine="C:\\"):
        """Lecture seule : ne supprime rien."""
        lecteurs = self._lecteurs()
        utilise = shutil.disk_usage(racine).used or 1
        resultat = parcours.parcourir(
            racine, lecteurs, supprimable, self.arret,
            lambda octets: self.progress(min(int(100 * octets / utilise), 99)))
        if resultat is None:
            self.partiel = self.annule = True  # affiché ⚠️
            return False, t(self.langue, "analyse_annulee")
        dossiers, fichiers, candidats, (refus, erreurs, exemples, en_ligne) = resultat
        self.gros_fichiers = candidats
        lignes = [t(self.langue, "space_resume")]
        disque = shutil.disk_usage(racine)
        lignes.append(t(self.langue, "espace", libre=round(disque.free / 1024 ** 3),
                        total=round(disque.total / 1024 ** 3),
                        pct=round(100 * disque.free / disque.total)))
        for titre, liste, n in (("gros_dossiers", dossiers[0], 6),
                                ("sous_dossiers", dossiers[1], 10),
                                ("gros_fichiers", fichiers, 10)):
            lignes.append("▸ " + t(self.langue, titre))
            lignes += [f"{i:>2}.  {taille_lisible(o, self.langue):>10}   {p}"
                       for i, (o, p) in enumerate(heapq.nlargest(n, liste), 1)]
        if refus:
            lignes.append("🔵 " + t(self.langue, "space_refus", n=refus))
        if en_ligne:
            lignes.append("🔵 " + t(self.langue, "space_en_ligne", n=en_ligne))
        if erreurs:
            self.partiel = True
            lignes.append("🟠 " + t(self.langue, "space_partiel", n=erreurs))
            lignes += ["    " + chemin for chemin in exemples]
        lignes.append(t(self.langue, "lectures", n=lecteurs))
        return True, "\n".join(lignes)

    def delete_files(self):
        # annonces : fichiers que l'utilisateur accepte de voir disparaître aussi en ligne
        chemins, corbeille, proposes, annonces = self.selection
        faits, erreurs = set(), []
        bilan = {"corbeille": [], "direct": [], "garde": [], "inconnu": []}  # tailles
        for i, chemin in enumerate(chemins, 1):
            if self.arret():
                break
            try:
                with parcours.fichiers_en_ligne_visibles():
                    infos = os.lstat(chemin)
                # revérifié au dernier moment : fichier ordinaire, non protégé, présent ici
                if (not supprimable(chemin) or not stat.S_ISREG(infos.st_mode)
                        or parcours.est_lien(infos)
                        or getattr(infos, "st_file_attributes", 0) & parcours.EN_LIGNE
                        or parcours.copies_en_ligne([chemin]) - set(annonces)):
                    raise OSError("protégé")
                if corbeille:
                    issue = vers_corbeille(chemin)
                else:
                    suppression.effacer(chemin)
                    issue = "direct"
                bilan[issue].append(infos.st_size)
                if issue != "garde":
                    faits.add(chemin)
                # le détail seulement si ce n'est pas ce qui était demandé
                detail = "" if issue == "corbeille" or not corbeille else (
                    "\n" + t(self.langue, "suppr_" + issue))
                self.log(("🔵 " if issue == "garde" else "✅ ") + chemin + detail)
            except OSError as erreur:
                erreurs.append((chemin, erreur))
                self.log(f"❌ {chemin}")
            self.progress(int(100 * i / len(chemins)))
        self.gros_fichiers = [f for f in proposes if f[1] not in faits]
        gardes = len(bilan["garde"])
        restants = len(chemins) - len(faits) - len(erreurs) - gardes
        # arrêt avant la fin : jamais présenté comme une réussite complète
        self.partiel = bool(restants or (faits and erreurs))
        if gardes == len(chemins):  # tout conservé : ni réussite ni échec
            self.partiel, self.etat = True, (gravite.INFO, gardes)

        def phrase(cle, tailles):
            return t(self.langue, cle, n=len(tailles),
                     taille=taille_lisible(sum(tailles), self.langue))

        if corbeille:
            autres = [phrase(cle, bilan[issue]) for issue, cle in (
                ("direct", "suppr_directs"), ("inconnu", "suppr_inconnus"),
                ("garde", "suppr_gardes")) if bilan[issue]]
            lignes = ([phrase("corbeille_ok", bilan["corbeille"])] if bilan["corbeille"] else []
                      ) + autres
        else:
            lignes = [phrase("suppr_ok", bilan["direct"])] if faits else []
        lignes = lignes or [t(self.langue, "suppr_aucun")]
        en_ligne = len(faits & set(annonces))
        if en_ligne:
            cle = "suppr_retrouver_un" if en_ligne == 1 else "suppr_retrouver"
            lignes.append("🔵 " + t(self.langue, cle, n=en_ligne))
        lignes += self._echecs_fichiers(erreurs)
        if restants:
            lignes.append(t(self.langue, "suppr_arret", n=restants))
        return not erreurs and not restants, "\n".join(lignes)

    def _echecs_fichiers(self, echecs):
        """Fichiers non supprimés : cause reconnue à son code, une ligne de Windows au plus,
        un conseil. Leurs noms sont déjà dans le journal."""
        if not echecs:
            return []
        refus = [e for _, e in echecs if journal_erreurs.cause(e) == "refus"]
        autres = [e for _, e in echecs if e not in refus]
        lignes = [f"❌ {t(self.langue, cle, n=len(liste))}" for cle, liste in (
            ("echec_refus", refus), ("echec_autre", autres)) if liste]
        # sans code, le texte vient de l'application, pas de Windows
        message = next((e.strerror for e in autres if e.errno and e.strerror), "")
        if message:
            lignes.append(t(self.langue, "message_windows", texte=phrase_utile(message)))
        self.rapport = journal_erreurs.rapport(t(self.langue, "titre_delete"), echecs)
        return lignes + ["💡 " + t(self.langue, "conseil_fichier"), t(self.langue, "rapport")]

    def _winget(self, *options):
        code, sortie = self._executer(
            ["winget", "upgrade", *options, "--accept-source-agreements"],
            "utf-8", limite=20000, avancee=False)
        # retire les animations de progression de winget
        lignes = [l for l in sortie.splitlines()
                  if len(l) > 1 and "█" not in l and "▒" not in l]
        return code, lignes

    def _noms_inconnus(self, lignes_connues):
        """Logiciels que winget ne liste qu'avec --include-unknown : ceux dont la
        version est indéterminée. Liste vide si on ne peut pas le savoir."""
        try:
            _, lignes = self._winget("--include-unknown")
        except OSError:
            return []
        connus = {p[1] for p in lire_tableau_winget(lignes_connues)}
        # premier tableau seulement : un second liste les paquets à cibler un par un
        return [nom for nom, ident, *_ in lire_tableau_winget(separer_tableaux(lignes)[0])
                if ident not in connus]

    def check_updates(self):
        try:
            code, lignes = self._winget()
        except FileNotFoundError:
            return False, t(self.langue, "winget_absent")
        inconnues = versions_inconnues(lignes)
        note = [t(self.langue, "maj_inconnues", n=inconnues)] if inconnues else []
        noms = self._noms_inconnus(lignes) if inconnues else []
        if noms:  # une seule ligne, et pas plus de six noms
            note.append("   " + ", ".join(noms[:6]) + (", …" if len(noms) > 6 else ""))
        self.maj_disponibles = any(l.startswith("----------") for l in lignes)
        texte = "\n".join(lignes)
        # la ligne sur les versions inconnues est déjà expliquée par la note
        conclusion = phrase_utile("\n".join(l for l in lignes if "--include-unknown" not in l))
        if not self.maj_disponibles and code != 0:
            return False, self._echec(t(self.langue, "maj_echec"), texte,
                                      f"winget upgrade (code {code & 0xFFFFFFFF:#010x})",
                                      "conseil_internet", conclusion)
        self.rapport = "===== winget upgrade =====\n" + texte
        if not self.maj_disponibles:
            # le message de winget reste visible : rien n'est conclu sans lui
            return True, "\n".join([t(self.langue, "maj_non")] + note
                                   + ([conclusion] if conclusion else []))
        paquets = self.paquets = self._lire_mises_a_jour(lignes)
        if not paquets:  # format inattendu : la réponse complète est dans le rapport
            return True, "\n".join([t(self.langue, "maj_illisible"), t(self.langue, "rapport")])
        resume = [t(self.langue, "maj_nombre", n=len(paquets))]
        # les flèches s'alignent sur la version installée la plus longue
        colonne = max(len(ancienne) for _, _, ancienne, _ in paquets)
        for nom, _, ancienne, nouvelle in paquets:
            nom = nom_affiche(nom, ancienne)
            if len(nom) > 46:  # la coupure doit se voir
                nom = nom[:45] + "…"
            resume.append(f"•  {nom:<46}  {ancienne:<{colonne}}  →  {nouvelle}")
        return True, "\n".join(resume + note + [t(self.langue, "rapport")])

    def _lire_mises_a_jour(self, lignes):
        """Tous les logiciels proposés ; retient ceux que winget n'inclut pas d'office."""
        premier, suite = separer_tableaux(lignes)
        paquets, a_part = lire_tableau_winget(premier), lire_tableau_winget(suite)
        self.a_cibler = {p[1] for p in a_part} - {p[1] for p in paquets}
        return paquets + [p for p in a_part if p[1] in self.a_cibler]

    def update_all(self):
        """Un logiciel à la fois : avancement visible et arrêt possible entre deux."""
        try:
            code, lignes = self._winget()
        except FileNotFoundError:
            return False, t(self.langue, "winget_absent")
        traits = [i for i, l in enumerate(lignes) if l.startswith("----------")]
        tous = self._lire_mises_a_jour(lignes)
        if self.selection is not None:
            paquets = [p for p in tous if p[1] in self.selection]
        else:  # sans choix explicite, seulement ce que winget met à jour de lui-même
            paquets = [p for p in tous if p[1] not in self.a_cibler]
        self.paquets = tous
        if not tous and traits:  # un tableau est là, mais il n'a pas pu être lu
            self.partiel = True
            self.rapport = "===== winget upgrade =====\n" + "\n".join(lignes)
            return False, "\n".join([t(self.langue, "maj_illisible"), t(self.langue, "rapport")])
        if not paquets:
            self.maj_disponibles = bool(tous)
            if tous:  # des mises à jour existent, mais aucune n'est à installer
                self.partiel = True
                return False, t(self.langue, "maj_sans_selection", n=len(tous))
            if code == 0:
                return True, t(self.langue, "maj_non")
            return False, self._echec(t(self.langue, "maj_echec"), "\n".join(lignes),
                                      f"winget upgrade (code {code & 0xFFFFFFFF:#010x})",
                                      "conseil_internet")

        avancer, total = self.progress, len(paquets)
        reussis, echecs, journal, faits = 0, [], [], set()
        a_redemarrer, identifiants_echecs = [], {}
        surveillance = None
        if self.suivi:
            self._suivre("debut", total)
            surveillance = suivi_maj.Surveillance(self.suivi)
            surveillance.demarrer()
        try:
            for i, (nom, ident, ancienne, nouvelle) in enumerate(paquets):
                if self.arret():
                    break
                nom = nom_affiche(nom, ancienne)
                self.log(t(self.langue, "maj_paquet", i=i + 1, n=total, nom=nom,
                           a=ancienne, b=nouvelle))
                if surveillance:
                    surveillance.nouveau()
                self._suivre("paquet", i, nom)
                if ident.endswith("…"):  # identifiant tronqué par winget : ne pas deviner
                    echecs.append(nom)
                    self.log("⚠️ " + t(self.langue, "maj_tronque", nom=nom))
                    self._suivre("fin", i, False)
                    avancer(int((i + 1) * 100 / total))  # la barre compte aussi ce paquet
                    continue
                # plusieurs logiciels : la barre montre la part terminée. Un seul : elle
                # s'anime (-1) faute de mesure, au lieu de rester à 0 %
                def suivre(p, i=i):
                    if p >= 0:
                        avancer(int((i + p / 100) * 100 / total))
                    elif total == 1:
                        avancer(-1)

                self.progress = suivre
                avancer(-1 if total == 1 else int(i * 100 / total))
                self.suivi_octets = True
                debut = time.monotonic()
                try:
                    code, sortie = self._winget("--id", ident, "--exact", "--silent",
                                                "--accept-package-agreements",
                                                "--disable-interactivity")
                finally:  # même après une erreur, la barre retrouve son rappel d'origine
                    self.progress, self.suivi_octets = avancer, False
                avancer(int((i + 1) * 100 / total))
                duree = "{}:{:02d}".format(*divmod(int(time.monotonic() - debut), 60))
                journal.append(f"===== {nom} (code {code & 0xFFFFFFFF:#010x}) =====\n" + "\n".join(sortie))
                resultat = code & 0xFFFFFFFF
                self._suivre("fin", i, code == 0 or resultat in DEJA_INSTALLE
                             or resultat in REDEMARRAGE_APRES)
                if code == 0 or resultat in DEJA_INSTALLE:
                    reussis += 1
                    faits.add(ident)
                    self.log(f"✅ {nom}  ({duree})")
                elif resultat in REDEMARRAGE_APRES:
                    reussis += 1
                    faits.add(ident)
                    a_redemarrer.append(nom)
                    self.log(f"✅ {nom}  ({duree})\n💡 " + t(self.langue, "redemarrage"))
                else:
                    echecs.append(nom)
                    identifiants_echecs[ident] = nom
                    raison = sortie[-1] if sortie else f"code {code & 0xFFFFFFFF:#010x}"
                    texte = "\n".join(sortie)
                    cle_code = CONSEILS_CODES.get(resultat)
                    cle = cle_code or next((c for motif, c in CONSEILS
                                            if re.search(motif, texte, re.IGNORECASE)), None)
                    # le texte de winget reste dans le journal enregistré
                    detail = "💡 " + t(self.langue, cle) if cle else raison
                    self.log(f"❌ {nom}  ({duree})\n{detail}")
        finally:
            if surveillance:
                surveillance.arreter()
            self._suivre("termine")

        self.rapport = "\n".join(journal)
        probables = self._disparus(identifiants_echecs)
        restants = total - reussis - len(echecs)
        self.paquets = [p for p in tous if p[1] not in faits]
        self.maj_disponibles = bool(self.paquets)
        resume = [t(self.langue, "maj_bilan", ok=reussis, ko=len(echecs), r=restants)]
        resume += ["❌ " + nom for nom in echecs]
        resume += ["💡 " + t(self.langue, "maj_verifier", nom=nom) for nom in probables]
        if a_redemarrer:
            resume.append("🔵 " + t(self.langue, "redemarrage") + " " + ", ".join(a_redemarrer))
        # arrêt avant la fin : jamais présenté comme une réussite complète
        self.partiel = bool(restants or (echecs and reussis))
        return not echecs and not restants, "\n".join(resume)

    def _suivre(self, *evenement):
        if self.suivi:
            self.suivi(evenement)

    def _disparus(self, echecs):
        """Logiciels signalés en échec que winget ne propose pourtant plus."""
        if not echecs or self.arret():
            return []
        code, lignes = self._winget()
        restants = lire_tableau_winget(lignes)
        if code != 0 or not restants:  # vérification non concluante
            return []
        presents = {p[1] for p in restants}
        return [nom for ident, nom in echecs.items() if ident not in presents]

    def run_dism(self):
        """Analyse l'image Windows et ne la répare que si nécessaire."""
        verdicts, journal = {}, []
        for etape in ("CheckHealth", "ScanHealth", "RestoreHealth"):
            if etape == "RestoreHealth":
                if verdicts["ScanHealth"] == "sain" and verdicts["CheckHealth"] != "abime":
                    break
                abime = "abime" in verdicts.values()
                self.log("💡 " + t(self.langue, "dism_reparation" if abime else "dism_precaution"))
            self.progress(0)
            # réponse en anglais pour les analyses, afin de lire leur verdict partout
            anglais = [] if etape == "RestoreHealth" else ["/English"]
            code, sortie = self._executer(
                ["dism", *anglais, "/Online", "/Cleanup-Image", f"/{etape}"])
            journal.append(f"===== DISM /{etape} (code {code & 0xFFFFFFFF:#x}) =====\n{sortie}")
            self.rapport = "\n".join(journal)
            if code not in (0, 3010):  # 3010 = réussi, redémarrage requis
                return False, self._echec_dism(etape, code, sortie)
            verdicts[etape] = etat_magasin(sortie)
            self.log("✅ " + t(self.langue, "dism_etape", etape=etape))
        if "RestoreHealth" not in verdicts:
            message = t(self.langue, "dism_sain")
        elif "abime" in (verdicts["CheckHealth"], verdicts["ScanHealth"]):
            message = "🔵 " + t(self.langue, "dism_repare")
        else:
            message = t(self.langue, "dism_fini")
        if code == 3010:
            message += "\n🔵 " + t(self.langue, "redemarrage")
        return True, message

    def _echec_dism(self, etape, code, sortie):
        """Explication lisible d'un échec, puis le code à rechercher."""
        code &= 0xFFFFFFFF
        lignes = [t(self.langue, "dism_echec", etape=etape)]
        if code in ERREURS_DISM:
            lignes.append("💡 " + t(self.langue, ERREURS_DISM[code]))
        else:
            lignes += [t(self.langue, "dism_inconnue") + " " + message_dism(sortie),
                       "💡 " + t(self.langue, "conseil_reessayer")]
        affiche = f"0x{code:08X}" if code > 0xFFFF else str(code)
        lignes += [t(self.langue, "dism_code", code=affiche), t(self.langue, "rapport")]
        return "\n".join(lignes)

    def clean_components(self):
        """Nettoie WinSxS ; /ResetBase seulement si l'utilisateur l'a explicitement coché."""
        commande = ["dism", "/Online", "/Cleanup-Image", "/StartComponentCleanup"]
        if (self.selection or {}).get("resetbase") is True:
            commande.append("/ResetBase")
        disque = os.environ.get("SystemDrive", "C:") + os.sep
        avant = shutil.disk_usage(disque).free
        self.progress(0)
        code, sortie = self._executer(commande)
        if code not in (0, 3010):
            self.rapport = f"===== DISM /StartComponentCleanup =====\n{sortie}"
            return False, self._echec_dism("StartComponentCleanup", code, sortie)
        gain = max(0, shutil.disk_usage(disque).free - avant)
        suite = t(self.langue, "redemarrage") + "\n" if code == 3010 else ""
        resume = t(self.langue, "winsxs_gain", taille=taille_lisible(gain, self.langue))
        return True, suite + resume

    def run_sfc(self):
        journal = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                               "Logs", "CBS", "CBS.log")
        debut, identite = taille_fichier(journal), identite_fichier(journal)
        # sfc écrit en UTF-16 quand sa sortie est redirigée
        code, sortie = self._executer(["sfc", "/scannow"], "utf-16-le")
        cle = classer_sfc(*lire_depuis(journal, debut, identite))
        message = next((c for motif, c in MESSAGES_SFC
                        if re.search(motif, sortie, re.IGNORECASE)), None)
        cle = concilier_sfc(cle, message)
        if cle == "sfc_ok" and code != 0:  # sain d'après le texte, mais sfc signale une erreur
            cle = "sfc_inconnu"
        self.partiel = cle == "sfc_inconnu"  # affiché ⚠️, jamais « tout va bien »
        ok = cle in ("sfc_ok", "sfc_repare")
        self.rapport = f"===== SFC (code {code}) =====\n{sortie}"
        if ok:
            return ok, t(self.langue, cle)
        lignes = [t(self.langue, cle)]
        if cle == "sfc_inconnu":  # rien à expliquer : la conclusion de SFC reste visible
            if phrase_utile(sortie):
                lignes.append(t(self.langue, "message_windows", texte=phrase_utile(sortie)))
            lignes.append("💡 " + t(self.langue, "conseil_reessayer"))
        if code != 0:
            lignes.append(t(self.langue, "dism_code", code=code & 0xFFFFFFFF))
        lignes.append(t(self.langue, "rapport"))
        return ok, "\n".join(lignes)

    # ---------- contrôles de la maintenance mensuelle, qui ne réparent rien ----------

    def check_dism(self):
        """Les deux analyses de DISM, sans /RestoreHealth."""
        verdicts, journal = [], []
        for etape in ("CheckHealth", "ScanHealth"):
            code, sortie = self._executer(
                ["dism", "/English", "/Online", "/Cleanup-Image", f"/{etape}"])
            journal.append(f"===== DISM /{etape} (code {code & 0xFFFFFFFF:#x}) =====\n{sortie}")
            self.rapport = "\n".join(journal)
            if code not in (0, 3010):
                return False, self._echec_dism(etape, code, sortie)
            verdicts.append(etat_magasin(sortie))
        if "abime" in verdicts:
            self.a_reparer = self.partiel = True
            return False, t(self.langue, "dism_abime")
        if verdicts[-1] != "sain":  # jamais « tout va bien » sans l'avoir lu
            self.partiel = True
            return False, "\n".join([t(self.langue, "sfc_inconnu").removeprefix("⚠️ "),
                                     "💡 " + t(self.langue, "conseil_reessayer")])
        return True, t(self.langue, "dism_sain")

    def check_sfc(self):
        """sfc /verifyonly : vérifie les fichiers système, sans les réparer."""
        journal = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                               "Logs", "CBS", "CBS.log")
        debut, identite = taille_fichier(journal), identite_fichier(journal)
        code, sortie = self._executer(["sfc", "/verifyonly"], "utf-16-le")
        self.rapport = f"===== SFC /verifyonly (code {code}) =====\n{sortie}"
        cle = classer_controle_sfc(*lire_depuis(journal, debut, identite))
        message = next((c for motif, c in MESSAGES_CONTROLE_SFC
                        if re.search(motif, sortie, re.IGNORECASE)), None)
        # un problème signalé par le journal ou par le message l'emporte
        cle = next((c for c in (cle, message) if c not in (None, "sfc_ok")), cle or message)
        if cle == "sfc_ok" and code == 0:
            return True, t(self.langue, cle)
        self.partiel = True
        if cle == "sfc_abime":
            self.a_reparer = True
            return False, t(self.langue, cle)
        if cle in (None, "sfc_ok"):
            lignes = [t(self.langue, "sfc_inconnu").removeprefix("⚠️ ")]
            if phrase_utile(sortie):
                lignes.append(t(self.langue, "message_windows", texte=phrase_utile(sortie)))
            lignes.append("💡 " + t(self.langue, "conseil_reessayer"))
        else:
            lignes = [t(self.langue, cle)]
        return False, "\n".join(lignes + [t(self.langue, "dism_code", code=code & 0xFFFFFFFF)])

    activer_protection = False  # accepté par l'utilisateur avant le lancement

    def create_restore_point(self):
        # numéro du dernier point avant et après : Windows peut ne rien créer sans échouer
        activation = ("Enable-ComputerRestore -Drive ($env:SystemDrive + '\\'); "
                      if self.activer_protection else "")
        # en cas d'échec : l'identifiant de l'erreur, son message sur une ligne, puis les
        # services désactivés dont dépend la restauration (cliché instantané)
        script = ("$ErrorActionPreference='Stop'; "
                  "function N { try { [string](@(Get-ComputerRestorePoint) | "
                  "Select-Object -Last 1).SequenceNumber } catch { '?' } }; "
                  "try { " + activation +
                  "$a = N; Checkpoint-Computer -Description 'Maintenance Windows' "
                  "-RestorePointType MODIFY_SETTINGS -WarningAction SilentlyContinue; "
                  '"POINT|$a|$(N)" } catch { $e = $_; '
                  '"ERREUR|$(($e.FullyQualifiedErrorId -split \',\')[0])|'
                  '$($e.Exception.Message -replace \'\\s+\', \' \')"; '
                  "Get-Service VSS,swprv -ErrorAction SilentlyContinue | "
                  "Where-Object { $_.StartType -eq 'Disabled' } | "
                  'ForEach-Object { "SERVICE|$($_.DisplayName)" }; $e; exit 1 }')
        code, sortie = self._powershell(script, delai=None)
        if code != 0:
            return False, self._echec_point(code, sortie)
        numeros = re.search(r"^POINT\|([^|\n]*)\|([^|\n]*)$", sortie, re.MULTILINE)
        if not numeros or "?" in numeros.groups():  # liste illisible : rien n'est affirmé
            return True, t(self.langue, "point_ok")
        avant, apres = numeros.groups()
        if apres and apres != avant:
            return True, t(self.langue, "point_cree")
        if not apres:  # rien de créé et aucun point dans la liste : un vrai échec
            return False, (t(self.langue, "point_aucun") + "\n💡 "
                           + t(self.langue, "point_aucun_conseil"))
        self.partiel = True
        return False, t(self.langue, "point_existant")

    def _echec_point(self, code, sortie):
        """Cause reconnue à l'identifiant de l'erreur, jamais au texte de Windows."""
        titre, outil = t(self.langue, "point_non", code=code), f"Checkpoint-Computer (code {code})"
        erreur = re.search(r"^ERREUR\|([^|\n]*)\|(.*)$", sortie, re.MULTILINE)
        if not erreur or erreur.group(1) not in POINT_DESACTIVE:
            return self._echec(titre + "\n" + t(self.langue, "point_inconnu"), sortie, outil,
                               detail=phrase_utile(erreur.group(2)) if erreur else None)
        # le même identifiant couvre un service arrêté et la protection désactivée
        services = re.findall(r"^SERVICE\|(.+)$", sortie, re.MULTILINE)
        if services:
            cause = t(self.langue, "point_service", nom=", ".join(services))
            conseil = "point_service_conseil"
        elif protection_desactivee() and not self.activer_protection:
            cause, conseil = t(self.langue, "point_protection"), "point_protection_conseil"
        else:
            cause, conseil = t(self.langue, "point_desactive"), "point_desactive_conseil"
        return self._echec(titre + "\n" + cause, sortie, outil, conseil, detail="")


# clé : méthode, dans l'ordre de la maintenance
OPERATIONS = {
    "restore": "create_restore_point",
    "disks": "check_disks",
    "events": "windows_errors",
    "drivers": "device_problems",
    "clean": "clean_temp",
    "bin": "empty_bin",
    "dns": "flush_dns",
    "chkdsk": "run_chkdsk",
    "dism": "run_dism",
    "sfc": "run_sfc",
}

# outils lancés à la demande, hors maintenance
OUTILS = {
    "winsxs": "clean_components",
    "info": "system_info",
    "perf": "performance_test",
    "net": "network_test",
    "battery": "battery_health",
    "memory": "memory_test",
    "space": "analyze_space",
    "updates": "check_updates",
    "dnstool": "dns_list",
}


if __name__ == "__main__":
    if sys.platform != "win32" or not est_admin():
        sys.exit("À lancer sous Windows, dans un terminal administrateur.")
    core = CoreMaintenance()
    for cle, methode in OPERATIONS.items():
        if cle == "bin":  # demande une confirmation : interface seulement
            continue
        print(f"\n=== {t('fr', 'op_' + cle)} ===")
        print(getattr(core, methode)()[1])
