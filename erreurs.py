"""Journal d'erreurs automatique (le .exe n'a pas de console)."""
import errno
import os
import re
import sys
import threading
import traceback
from datetime import datetime

from langues import t
from version import VERSION

DOSSIER = os.path.join(os.environ.get("LOCALAPPDATA", "."), "k1rOuX")
FICHIER = os.path.join(DOSSIER, "erreurs.log")


REFUS = {5, 0x80070005}  # accès refusé
ABSENTS = {2, 3, 1060, 0x80070002, 0x80070003}  # fichier, dossier ou service introuvable


class EchecWindows(OSError):
    """Échec d'un outil de Windows : code reconnaissable (ou None) et réponse complète."""

    def __init__(self, message, code=None, sortie=""):
        super().__init__(message)
        self.code, self.sortie = code, sortie


class SansReponse(Exception):
    """Une lecture n'a rien rendu dans le délai prévu : elle a été arrêtée."""

    def __init__(self, minutes):
        super().__init__(f"aucune réponse après {minutes} min")
        self.minutes = minutes


class SauvegardeImpossible(Exception):
    """L'état d'origine n'a pas pu être enregistré : rien n'a été modifié."""


def noter(texte):
    """N'échoue jamais : consigner une erreur ne doit pas en provoquer une autre."""
    try:
        os.makedirs(DOSSIER, exist_ok=True)
        if os.path.exists(FICHIER) and os.path.getsize(FICHIER) > 500_000:
            os.replace(FICHIER, FICHIER + ".ancien")
        with open(FICHIER, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] v{VERSION}\n{texte}\n")
    except OSError:
        pass


def journaux():
    """Fichiers du journal d'erreurs présents, le plus récent d'abord."""
    return [f for f in (FICHIER, FICHIER + ".ancien") if os.path.exists(f)]


def effacer():
    """Supprime le journal d'erreurs ; OSError si Windows refuse. Le plus récent, celui qui
    est affiché, part en dernier : après un refus, il est encore là."""
    for chemin in reversed(journaux()):
        os.remove(chemin)


def phrase_utile(sortie, longueur=200):
    """Une seule ligne tirée de la réponse d'un outil, quelle que soit la langue de Windows.
    PowerShell écrit son message, sa position, puis des lignes « + » ; les autres outils
    terminent par leur conclusion."""
    lignes = [l.strip() for l in sortie.splitlines() if l.strip()]
    signe = next((i for i, l in enumerate(lignes) if l.startswith("+ ")), None)
    if signe:
        message = lignes[:max(signe - 1, 1)]
        donnees = [i for i, l in enumerate(message) if "|" in l]  # lignes de nos scripts
        message = message[donnees[-1] + 1:] if donnees else message
        texte = re.sub(r"^[A-Za-z]+-[A-Za-z]+ : ", "", " ".join(message))
    else:
        texte = lignes[-1] if lignes else ""
    return texte if len(texte) <= longueur else texte[:longueur - 1].rstrip() + "…"


def cause(erreur):
    """« refus », « absent » ou "" (inconnue), d'après le code et jamais d'après le texte."""
    code = getattr(erreur, "code", None) or getattr(erreur, "winerror", None)
    if code in REFUS or isinstance(erreur, PermissionError):
        return "refus"
    if code in ABSENTS or isinstance(erreur, FileNotFoundError):
        return "absent"
    return ""


def message_windows(langue, erreur):
    return t(langue, "message_windows", texte=phrase_utile(str(erreur)))


def suite(langue, erreur):
    """Lignes qui suivent l'annonce d'un échec : détail de Windows s'il existe, et conseil."""
    if isinstance(erreur, SansReponse):
        lignes = [t(langue, "lecture_delai", n=erreur.minutes)]
    elif isinstance(erreur, OSError):  # sinon le texte vient de Python, pas de Windows
        lignes = [message_windows(langue, erreur)]
    else:
        lignes = []
    plein = getattr(erreur, "errno", None) == errno.ENOSPC
    return lignes + ["💡 " + t(langue, "conseil_disque" if plein else "conseil_reessayer")]


def expliquer(langue, echecs, conseil_refus, limite=None):
    """Lignes à afficher pour [(nom, erreur)] : cause reconnue à son code, conseil simple,
    au plus une ligne de détail de Windows. limite : nombre de noms par cause."""
    groupes = {"refus": [], "absent": [], "": []}
    for nom, erreur in echecs:
        groupes[cause(erreur)].append((nom, erreur))
    lignes = []
    for nature, membres in groupes.items():
        if not membres:
            continue
        if nature == "absent":
            lignes += ["❌ " + t(langue, "demarrage_absent", nom=nom) for nom, _ in membres[:limite]]
        else:
            lignes.append(f"❌ {t(langue, 'echec_' + (nature or 'autre'), n=len(membres))}")
            lignes += [f"   • {nom}" for nom, _ in membres[:limite]]
        if limite and len(membres) > limite:
            lignes.append("   …")
    if groupes[""]:
        reponses = [e for _, e in groupes[""] if isinstance(e, OSError)]  # venues de Windows
        lignes += [message_windows(langue, e) for e in reponses[:1]]
        lignes.append("💡 " + t(langue, "conseil_reessayer"))
    if groupes["refus"]:
        lignes.append("💡 " + t(langue, conseil_refus))
    return lignes


def rapport(titre, echecs):
    """Détail technique complet, réservé au journal enregistré."""
    return "\n\n".join([titre] + [f"{nom} : {erreur!r}\n{getattr(erreur, 'sortie', '')}".strip()
                                 for nom, erreur in echecs])


def installer():
    """Capte les erreurs non gérées, y compris dans les threads Python."""
    def capter(type_, valeur, trace):
        noter("".join(traceback.format_exception(type_, valeur, trace)))

    sys.excepthook = capter
    threading.excepthook = lambda a: capter(a.exc_type, a.exc_value, a.exc_traceback)
