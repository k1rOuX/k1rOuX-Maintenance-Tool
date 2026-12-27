"""Mesure des performances avec WinSAT, l'outil intégré à Windows (logique sans interface).

On lit le fichier XML qu'il produit : contrairement au texte affiché, il ne dépend pas
de la langue de Windows. La note graphique est ignorée : depuis Windows 8.1, WinSAT
n'effectue plus cette mesure et inscrit des valeurs fixes."""
import glob
import os
from xml.etree import ElementTree

NOTE_MAX = 9.9
NOTES = {"cpu": "CpuScore", "ram": "MemoryScore", "disque": "DiskScore"}
# débits en Mo/s : plus précis que les notes, plafonnées à 9,9
DEBITS = {"cpu": "Metrics/CPUMetrics/CompressionMetric",
          "ram": "Metrics/MemoryMetrics/Bandwidth",
          "seq": "Metrics/DiskMetrics/AvgThroughput[@kind='Sequential Read']",
          "alea": "Metrics/DiskMetrics/AvgThroughput[@kind='Random Read']"}
SEUIL = 20  # en %, au-delà des écarts habituels d'une mesure à l'autre (environ 10 %)


def dossier():
    return os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                        "Performance", "WinSAT", "DataStore")


def lire(chemin):
    """(notes, débits) d'un résultat ; None s'il est illisible ou incomplet."""
    try:
        racine = ElementTree.parse(chemin).getroot()
        notes = {c: float(racine.findtext("WinSPR/" + nom)) for c, nom in NOTES.items()}
        debits = {c: float(racine.findtext(voie)) for c, voie in DEBITS.items()}
    except (OSError, ElementTree.ParseError, TypeError, ValueError, LookupError):
        return None
    if min(*notes.values(), *debits.values()) <= 0:
        return None
    return notes, debits


def derniere(repertoire):
    """(date, notes, débits) de la mesure complète lisible la plus récente, sinon None."""
    motif = os.path.join(glob.escape(repertoire), "*Formal.Assessment*.WinSAT.xml")
    dates = []
    for chemin in glob.glob(motif):
        try:
            dates.append((os.path.getmtime(chemin), chemin))
        except OSError:
            pass
    for date, chemin in sorted(dates, reverse=True):
        resultat = lire(chemin)
        if resultat:
            return (date, *resultat)
    return None


def baisses(avant, apres):
    """[(mesure, recul en %)] pour les débits en nette baisse."""
    return [(c, round(100 - 100 * apres[c] / avant[c])) for c in DEBITS
            if apres[c] < avant[c] * (100 - SEUIL) / 100]
