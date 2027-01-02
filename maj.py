"""Recherche d'une version plus récente sur GitHub. Rien n'est téléchargé ni installé."""
import json
import re
import sys
import threading
import webbrowser
from urllib.request import Request, urlopen

from PyQt5.QtCore import QObject, pyqtSignal

import erreurs
import systeme
from version import VERSION

DEPOT = "k1rOuX/k1rOuX-Maintenance-Tool"
PAGE = f"https://github.com/{DEPOT}"
PAGE_TELECHARGEMENT = f"{PAGE}/releases/latest"
PAGE_MEMTEST = "https://www.memtest.org/"
REGLAGES_PROXY = "ms-settings:network-proxy"  # page des Réglages de Windows, sans accès au réseau
# deux pages de Sécurité Windows : réglages de la protection, et exclusions
SECURITE_WINDOWS = "windowsdefender://threatsettings/"
EXCLUSIONS_WINDOWS = "windowsdefender://exclusions/"
API = f"https://api.github.com/repos/{DEPOT}/releases/latest"


def nombres(version):
    """« v1.23 » -> (1, 23, 0, 0), ou None si ce n'est pas un numéro de version."""
    m = re.fullmatch(r"v?(\d{1,6}(?:\.\d{1,6}){0,3})", str(version).strip())
    if not m:
        return None
    parties = [int(x) for x in m.group(1).split(".")]
    return tuple(parties + [0] * (4 - len(parties)))


def derniere_version():
    """Numéro de la dernière version publiée ; OSError ou ValueError en cas d'échec."""
    requete = Request(API, headers={"Accept": "application/vnd.github+json",
                                    "User-Agent": f"k1rOuX-Maintenance-Tool/{VERSION}"})
    with urlopen(requete, timeout=8) as reponse:
        donnees = json.loads(reponse.read(1_000_000))
    etiquette = donnees.get("tag_name") if isinstance(donnees, dict) else None
    if not nombres(etiquette):
        raise ValueError("réponse inattendue")
    return etiquette.strip().lstrip("v")


def plus_recente(version):
    return nombres(version) > nombres(VERSION)


def ouvrir(adresse):
    """Ouvre une des adresses fixes ci-dessus. Par l'Explorateur sous Windows :
    le navigateur n'hérite pas des droits administrateur."""
    try:
        if sys.platform == "win32":
            systeme.explorer(adresse)
        else:
            webbrowser.open(adresse)
    except OSError as e:
        erreurs.noter(f"Ouverture de {adresse} : {e!r}")


class Verification(QObject):
    """Interroge GitHub en arrière-plan ; émet le numéro trouvé, ou "" en cas d'échec."""
    resultat = pyqtSignal(str)

    def lancer(self):
        # fil « démon » : il ne retarde jamais la fermeture de l'application
        threading.Thread(target=self._chercher, daemon=True).start()

    def _chercher(self):
        try:
            version = derniere_version()
        except Exception as e:  # pas de réseau, quota GitHub, réponse illisible
            erreurs.noter(f"Recherche de version : {e!r}")
            version = ""
        try:
            self.resultat.emit(version)
        except RuntimeError:  # la fenêtre a été fermée entre-temps
            pass
