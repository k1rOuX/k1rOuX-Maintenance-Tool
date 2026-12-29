"""Données factices des captures : un PC inventé, avec les réponses que Windows donnerait.

L'application met elle-même ces réponses en forme : les captures suivent donc son code,
dans toutes les langues. Aucune de ces valeurs ne vient d'un vrai PC."""
from datetime import datetime, timedelta

# aujourd'hui, à une heure fixe : seule la date change d'une fois à l'autre
MAINTENANT = datetime.now().replace(hour=10, minute=24, second=37, microsecond=0)
HIER = MAINTENANT - timedelta(days=1)

# barre de titre des captures : gris foncé (format 0x00BBGGRR, comme dans Windows)
ACCENT = 0x3C3E40
ESPACE_TOTAL, ESPACE_LIBRE = 930 * 1024 ** 3, 412.6 * 1024 ** 3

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


def tableau_winget():
    def ligne(*champs):
        return "".join(f"{champ:<{largeur}}" for champ, largeur in zip(champs, (26, 24, 10, 12, 6)))

    return "\n".join([ligne("Nom", "ID", "Version", "Disponible", "Source"), "-" * 78]
                     + [ligne(*champs, "winget") for *champs, _ in LOGICIELS])


REPONSES = (  # ce que contient la commande, réponse de Windows, durée en secondes
    ("Get-PhysicalDisk", DISQUES, 2.4),
    ("Get-WinEvent", ERREURS, 1.3),
    ("Win32_PnPEntity", PILOTES, 1.1),
    ("winget", tableau_winget(), 3.2))


def repondre(commande):
    """(réponse, durée) ; une commande imprévue arrête tout plutôt que d'être lancée."""
    texte = " ".join(commande)
    for repere, reponse, duree in REPONSES:
        if repere in texte:
            return reponse, duree
    raise RuntimeError(f"Aucune donnée factice pour : {texte[:200]}")
