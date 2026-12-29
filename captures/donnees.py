"""Données factices des captures : un PC inventé, avec les réponses que Windows donnerait.

L'application met elle-même ces réponses en forme : les captures suivent donc son code,
dans toutes les langues. Aucune de ces valeurs ne vient d'un vrai PC."""
import json
from datetime import datetime, timedelta

from version import VERSION

# aujourd'hui, à une heure fixe : seule la date change d'une fois à l'autre
MAINTENANT = datetime.now().replace(hour=10, minute=24, second=37, microsecond=0)
HIER = MAINTENANT - timedelta(days=1)

# barre de titre des captures : gris foncé (format 0x00BBGGRR, comme dans Windows)
ACCENT = 0x3C3E40
ESPACE_TOTAL, ESPACE_LIBRE = 930 * 1024 ** 3, 412.6 * 1024 ** 3

# écrans imités à chaque échelle, en pixels ; 250 % : une tablette Surface
ECRANS = {1: (1920, 1080), 1.5: (1920, 1080), 2: (3840, 2160), 2.5: (2736, 1824)}
BARRE_DES_TACHES = 48

REGLAGES = {
    "maintenance": HIER.replace(hour=21, minute=12).isoformat(),
    "maj_auto": "non",
    "dernier/restore": f"{HIER:%d/%m} 21:04 ✅",
    "dernier/clean": f"{HIER:%d/%m} 21:06 ✅",
    "dernier/space": f"{HIER:%d/%m} 21:15 ✅",
}

DISQUES = """WD_BLACK SN850X 1TB|SSD|932|Healthy|41|3|4210|0|512
Samsung SSD 870 EVO 2TB|SSD|1863|Healthy|31|2|9874|1|512"""
SANTE = {  # lecture directe de chaque disque, par numéro
    "0": {"temp": 41, "heures": 4210, "usure": 3, "ecrit": 28.4e12,
          "demarrages": 812, "brutaux": 9, "media": 0},
    "1": {"temp": 31, "heures": 9874, "usure": 2, "ecrit": 12.7e12,
          "demarrages": 1406, "brutaux": 17, "realloues": 0, "instables": 0}}
ERREURS = f"""D|0|WD_BLACK SN850X 1TB
D|1|Samsung SSD 870 EVO 2TB
DISQUES
disk|11|{MAINTENANT - timedelta(days=3, hours=16):%Y-%m-%d %H:%M}|2|3
fin"""
PILOTES = "fin"

LOGICIELS = (  # nom, identifiant, version, nouvelle version, octets à télécharger
    ("7-Zip 24.09 (x64)", "7zip.7zip", "24.09", "25.01", 1_640_000),
    ("Audacity 3.7.1", "Audacity.Audacity", "3.7.1", "3.7.5", 15_900_000),
    ("Notepad++ (64-bit x64)", "Notepad++.Notepad++", "8.8.1", "8.8.5", 6_900_000),
    ("VLC media player", "VideoLAN.VLC", "3.0.20", "3.0.21", 44_800_000))
TAILLES = {identifiant: octets for _, identifiant, _, _, octets in LOGICIELS}
EXCLUS = "Audacity.Audacity"  # décoché, comme si l'utilisateur l'avait choisi
EXCLUS_ANIMATION = EXCLUS + "|VideoLAN.VLC"  # deux logiciels seulement, pour aller plus vite


def tableau_winget():
    def ligne(*champs):
        return "".join(f"{champ:<{largeur}}" for champ, largeur in zip(champs, (26, 24, 10, 12, 6)))

    return "\n".join([ligne("Nom", "ID", "Version", "Disponible", "Source"), "-" * 78]
                     + [ligne(*champs, "winget") for *champs, _ in LOGICIELS])


def telechargement(identifiant):
    """Ce que Windows signale pendant l'installation d'un logiciel, une fois par seconde."""
    total, debit = TAILLES[identifiant], 9_400_000
    yield "telechargement", 0, total, 0
    for recu in [*range(debit // 10, total, debit), total]:
        yield "telechargement", recu, total, debit
    yield from [("installation",)] * 3


# ---------- DNS ----------

DNS_EN_PLACE = ("1.1.1.2", "1.0.0.2", "2606:4700:4700::1112", "2606:4700:4700::1002")
DNS_BOX = "192.168.1.1"
CARTE_RESEAU = "cfg|" + json.dumps({
    "guid": "{00000000-0000-0000-0000-000000000000}", "indice": 7, "carte": "Ethernet",
    "v4": DNS_EN_PLACE[:2], "v6": DNS_EN_PLACE[2:], "fixe4": ",".join(DNS_EN_PLACE[:2]),
    "fixe6": ",".join(DNS_EN_PLACE[2:]), "dhcp4": DNS_BOX, "vpn": False, "domaine": False})


def tester_dns(adresses):
    """Tous répondent, à peu près aussi vite : aucun service n'est mis en avant."""
    return {a: 2 if a == DNS_BOX else 9 + sum(a.encode()) % 6 for a in adresses}


# ---------- fenêtres ----------

NETTOYAGE = [  # catégorie, octets, raison qui empêche de la vider
    ("temp", 1_997_000_000, ""), ("wu", 671_000_000, ""), ("edge", 327_000_000, ""),
    ("chrome", 1_288_000_000, "bloque_navigateur"), ("firefox", 0, "")]
DUREE_MESURE = 1.8  # secondes

DOSSIER = r"C:\Users\Camille"


def programme(genre, nom, editeur, fichier, actif=True):
    return {"type": genre, "nom": nom, "editeur": editeur, "fichier": fichier, "actif": actif,
            "microsoft": "Microsoft" in editeur, "id": nom}


DEMARRAGE = [
    programme("approuve", "Discord", "Discord Inc.",
              DOSSIER + r"\AppData\Local\Discord\Update.exe --processStart Discord.exe", False),
    programme("approuve", "OneDrive", "Microsoft Corporation",
              r'"C:\Program Files\Microsoft OneDrive\OneDrive.exe" /background'),
    programme("approuve", "RtkAudUService", "Realtek Semiconductor",
              r'"C:\Windows\System32\RtkAudUService64.exe" -background'),
    programme("approuve", "SecurityHealth", "Microsoft Corporation",
              r"%windir%\system32\SecurityHealthSystray.exe"),
    programme("approuve", "Steam", "Valve Corporation",
              r'"C:\Program Files (x86)\Steam\steam.exe" -silent'),
    programme("store", "SpotifyAB.SpotifyMusic", "Spotify AB", "Spotify", False),
    programme("tache", "Adobe Acrobat Update Task", "Adobe Inc.",
              r"C:\Program Files (x86)\Common Files\Adobe\ARM\1.0\AdobeARM.exe"),
    programme("tache", "Launch Adobe CCXProcess", "Adobe Inc.",
              r"C:\Program Files\Adobe\Adobe Creative Cloud Experience\CCXProcess.exe"),
    programme("service", "AdobeARMservice", "Adobe Inc.",
              r'"C:\Program Files (x86)\Common Files\Adobe\ARM\1.0\armsvc.exe"'),
    programme("service", "NVDisplay.ContainerLocalSystem", "NVIDIA Corporation",
              r'"C:\Program Files\NVIDIA Corporation\Display.NvContainer\NVDisplay.Container.exe" -s'),
    programme("service", "WSearch", "Microsoft Corporation",
              r"C:\Windows\system32\SearchIndexer.exe /Embedding"),
    programme("lecture", "Userinit", "Microsoft Corporation", r"C:\Windows\system32\userinit.exe")]

DECOCHE = "Steam"  # le programme que l'on décoche dans les images des README

MATERIEL = {"cpu": "AMD Ryzen 7 7800X3D 8-Core Processor", "ram": 32,
            "disque": "WD_BLACK SN850X 1TB"}
VITESSES = (  # jours écoulés, cpu, ram, gros fichiers, petits fichiers, espace libre, température
    (318, 1398, 41200, 5210, 1790), (282, 1421, 41650, 5160, 1822), (240, 1405, 41480, 5245, 1801),
    (192, 1377, 40900, 4980, 1765, 48, 49), (149, 1412, 41700, 4790, 1742, 39, 53),
    (102, 1390, 41350, 4520, 1690, 30, 51), (65, 1418, 41800, 4260, 1655, 21, 54),
    (38, 1409, 41250, 3980, 1580, 12, 56), (0, 1402, 41500, 3690, 1540, 7, 61))


def mesures(mesure):
    """Un disque qui se remplit et ralentit ; les trois premières viennent de Windows."""
    liste = []
    for jours, cpu, ram, seq, alea, *suite in VITESSES:
        date = (MAINTENANT - timedelta(days=jours, minutes=-(jours * 7 % 600))).timestamp()
        details = dict(zip(("libre", "temp"), suite), limite=84, usure=3, mode="normal")
        liste.append(mesure(date, {"cpu": cpu, "ram": ram, "seq": seq, "alea": alea}, MATERIEL,
                            *(["app"] if suite else []), **(details if suite else {})))
    return liste


FICHIER_ERREURS = DOSSIER + r"\AppData\Local\k1rOuX\erreurs.log"
JOURNAL_ERREURS = f"""[{HIER:%Y-%m-%d} 21:15:08] v{VERSION}
space :
Traceback (most recent call last):
  File "main.py", line 620, in executer
    succes, message = getattr(core, METHODES[cle])()
  File "core.py", line 1187, in disk_space
    entrees = list(os.scandir(dossier))
PermissionError: [WinError 5] Accès refusé: 'D:\\\\Sauvegardes\\\\Photos 2019'

[{MAINTENANT:%Y-%m-%d} 09:47:31] v{VERSION}
Programmes au démarrage, tache : OSError('PowerShell : timeout (60 s)')
"""


REPONSES = (  # ce que contient la commande, réponse de Windows, durée en secondes
    ("--id", "", 0),  # durée comptée par telechargement()
    ("Get-NetIPConfiguration", CARTE_RESEAU, 0.8),
    ("Get-PhysicalDisk", DISQUES, 2.4),
    ("Get-WinEvent", ERREURS, 1.3),
    ("Win32_PnPEntity", PILOTES, 1.1),
    ("winget", tableau_winget(), 3.25))


def repondre(commande):
    """(réponse, durée) ; une commande imprévue arrête tout plutôt que d'être lancée."""
    texte = " ".join(commande)
    for repere, reponse, duree in REPONSES:
        if repere in texte:
            return reponse, duree
    raise RuntimeError(f"Aucune donnée factice pour : {texte[:200]}")
