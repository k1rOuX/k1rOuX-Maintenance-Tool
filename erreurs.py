"""Journal d'erreurs automatique (le .exe n'a pas de console)."""
import os
import sys
import threading
import traceback
from datetime import datetime

from version import VERSION

DOSSIER = os.path.join(os.environ.get("LOCALAPPDATA", "."), "k1rOuX")
FICHIER = os.path.join(DOSSIER, "erreurs.log")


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


def installer():
    """Capte les erreurs non gérées, y compris dans les threads Python."""
    def capter(type_, valeur, trace):
        noter("".join(traceback.format_exception(type_, valeur, trace)))

    sys.excepthook = capter
    threading.excepthook = lambda a: capter(a.exc_type, a.exc_value, a.exc_traceback)
