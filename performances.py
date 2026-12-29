"""Mesure des performances avec WinSAT, l'outil intégré à Windows (logique sans interface).

On lit le fichier XML qu'il produit : contrairement au texte affiché, il ne dépend pas
de la langue de Windows. La note graphique est ignorée : depuis Windows 8.1, WinSAT
n'effectue plus cette mesure et inscrit des valeurs fixes."""
import ctypes
import glob
import os
import re
import sys
import threading
from xml.etree import ElementTree

NOTE_MAX = 9.9
NOTES = {"cpu": "CpuScore", "ram": "MemoryScore", "disque": "DiskScore"}
# débits en Mo/s : plus précis que les notes, plafonnées à 9,9
DEBITS = {"cpu": "Metrics/CPUMetrics/CompressionMetric",
          "ram": "Metrics/MemoryMetrics/Bandwidth",
          "seq": "Metrics/DiskMetrics/AvgThroughput[@kind='Sequential Read']",
          "alea": "Metrics/DiskMetrics/AvgThroughput[@kind='Random Read']"}
# annonce d'une étape : dans le journal de WinSAT, ou à l'écran (options entre apostrophes)
ETAPE = re.compile(r"> Run Assessment ([^\r\n]+)|^>[^\r\n]*'([^'\r\n]*)'[ \t]*\r?$", re.MULTILINE)
REPERES = {"mem": "ram", "-seq": "seq", "-ran": "alea", "-aname": "graphique",
           "-input": "video", "-encode": "video",
           **dict.fromkeys(("-encryption", "-compression", "-encryption2", "-compression2"), "cpu")}
# les quatre mesures gardées, avec leur part habituelle de la durée, en %
PARTS = {"cpu": 60, "ram": 6, "seq": 14, "alea": 14}
SEUIL = 20  # en %, au-delà des écarts habituels d'une mesure à l'autre (environ 10 %)


def etapes(texte, precedente=""):
    """[(élément mesuré ou "", options)] des étapes que WinSAT a annoncées dans ce texte.
    Seules les options sont lues : elles ne changent pas avec la langue de Windows,
    contrairement à la phrase qui les entoure.
    À l'écran : « > … : … '-seq -read -n 0' » ; dans winsat.log : « > Run Assessment disk -seq… »."""
    annonces = []
    for journal_, ecran in ETAPE.findall(texte):
        options = (journal_ or ecran).lower().split()
        cle = next((REPERES[option] for option in options if option in REPERES), "")
        # à l'écran, rien ne distingue la mémoire de l'inventaire du début, sinon sa place
        if not options and precedente in ("cpu", "ram"):
            cle = "ram"
        annonces.append((cle, " ".join(o for o in options if o.startswith("-"))))
        precedente = cle
    return annonces


def avancement(vues):
    """Pourcentage atteint, d'après les étapes commencées : {élément: options déjà vues}."""
    commencees = [cle for cle in vues if cle in PARTS]
    if not commencees:
        return 0
    total = 6 + sum(PARTS[cle] for cle in commencees[:-1])  # 6 : carte graphique et vidéo
    if commencees[-1] == "cpu":  # huit essais de dix secondes environ
        total += PARTS["cpu"] * min(len(vues["cpu"]) - 1, 7) // 8
    return total


def dossier():
    return os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                        "Performance", "WinSAT", "DataStore")


def journal():
    """Journal que WinSAT écrit au fil de la mesure, dans le même texte pour toutes les langues."""
    return os.path.join(os.path.dirname(dossier()), "winsat.log")


def lire(chemin):
    """(notes, débits, matériel) d'un résultat ; None s'il est illisible ou incomplet."""
    try:
        racine = ElementTree.parse(chemin).getroot()
        notes = {c: float(racine.findtext("WinSPR/" + nom)) for c, nom in NOTES.items()}
        debits = {c: float(racine.findtext(voie)) for c, voie in DEBITS.items()}
    except (OSError, ElementTree.ParseError, TypeError, ValueError, LookupError):
        return None
    if min(*notes.values(), *debits.values()) <= 0:
        return None
    return notes, debits, materiel(racine)


def materiel(racine):
    """Matériel mesuré, inscrit par WinSAT dans le même fichier ; None s'il n'y est pas."""
    def texte(voie):
        return " ".join((racine.findtext("SystemConfig/" + voie) or "").split()) or None

    memoire = texte("Memory/TotalPhysical/Bytes") or ""
    return {"cpu": texte("Processor/Instance/ProcessorName"),
            # en Go entiers : la part réservée par Windows change un peu d'un jour à l'autre
            "ram": round(int(memoire) / 1024 ** 3) or None if memoire.isdigit() else None,
            "disque": texte("Disk/SystemDisk/Model")}


def resultats(repertoire):
    """[(date, chemin)] des résultats gardés par Windows, du plus récent au plus ancien."""
    motif = os.path.join(glob.escape(repertoire), "*Formal.Assessment*.WinSAT.xml")
    dates = []
    for chemin in glob.glob(motif):
        try:
            dates.append((os.path.getmtime(chemin), chemin))
        except OSError:
            pass
    return sorted(dates, reverse=True)


def derniere(repertoire):
    """(date, chemin, notes, débits, matériel) de la mesure complète la plus récente, sinon None."""
    for date, chemin in resultats(repertoire):
        resultat = lire(chemin)
        if resultat:
            return (date, chemin, *resultat)
    return None


def baisses(avant, apres):
    """{mesure: recul en %} pour les débits en nette baisse."""
    return {c: round(100 - 100 * apres[c] / avant[c]) for c in DEBITS
            if c in avant and c in apres and apres[c] < avant[c] * (100 - SEUIL) / 100}


# ---------- mode d'alimentation ----------

# modes que Windows annonce lui-même (EFFECTIVE_POWER_MODE, depuis Windows 10 1809)
MODES = {0: "economie", 1: "economie", 2: "normal", 3: "elevees", 4: "elevees"}


def mode_alimentation():
    """« economie », « normal », « elevees », ou None si Windows ne le dit pas."""
    if sys.platform != "win32":
        return None
    recus, recu = [], threading.Event()

    @ctypes.WINFUNCTYPE(None, ctypes.c_int, ctypes.c_void_p)
    def noter(mode, _):
        recus.append(mode)
        recu.set()

    abonnement = ctypes.c_void_p()
    try:
        powrprof = ctypes.WinDLL("powrprof")
        abonner = powrprof.PowerRegisterForEffectivePowerModeNotifications
        desabonner = powrprof.PowerUnregisterFromEffectivePowerModeNotifications
    except (OSError, AttributeError):  # version de Windows plus ancienne
        return None
    abonner.argtypes = [ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p,
                        ctypes.POINTER(ctypes.c_void_p)]
    desabonner.argtypes = [ctypes.c_void_p]
    if abonner(1, noter, None, ctypes.byref(abonnement)) != 0:
        return None
    recu.wait(2)  # Windows répond aussitôt, sur un autre fil
    desabonner(abonnement)
    return MODES.get(recus[-1]) if recus else None
