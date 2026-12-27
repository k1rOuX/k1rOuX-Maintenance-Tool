"""Taille des téléchargements proposés par winget, qui ne la donne pas : on lit
l'adresse de l'installateur, puis on demande sa taille au serveur de l'éditeur.
Rien n'est téléchargé."""
import re
import subprocess
import threading
from collections import deque
from urllib.request import Request, urlopen

from PyQt5.QtCore import QObject, pyqtSignal

import erreurs
import systeme
from core import taille_lisible
from langues import t
from version import VERSION

_connues = {}  # (identifiant, version) -> octets, pour la durée de la session


def adresse_installateur(sortie):
    """Adresse lue dans « winget show », quelle que soit la langue : dernière ligne
    indentée avec une adresse avant l'empreinte SHA256. None s'il n'y en a pas."""
    adresse = None
    for ligne in sortie.splitlines():
        if not ligne.startswith(" "):
            continue
        trouvee = re.search(r"https?://\S+", ligne)
        if trouvee:
            adresse = trouvee.group(0)
        elif re.search(r"\b[0-9a-fA-F]{64}\s*$", ligne):
            return adresse
    return None


def taille_distante(adresse):
    """Taille annoncée par le serveur, ou None (absente, ou page web à la place)."""
    requete = Request(adresse, method="HEAD",
                      headers={"User-Agent": f"k1rOuX-Maintenance-Tool/{VERSION}"})
    with urlopen(requete, timeout=10) as reponse:
        if "text/html" in (reponse.headers.get("Content-Type") or "").lower():
            return None
        longueur = (reponse.headers.get("Content-Length") or "").strip()
    return int(longueur) if longueur.isdigit() and int(longueur) > 0 else None


def chercher(identifiant, version):
    """Octets à télécharger pour ce logiciel, ou None si on ne peut pas le savoir."""
    if (identifiant, version) in _connues:
        return _connues[identifiant, version]
    try:
        sortie = subprocess.run(
            [systeme.outil("winget"), "show", "--id", identifiant, "--exact", "--version", version,
             "--accept-source-agreements", "--disable-interactivity"],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
            encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        adresse = adresse_installateur(sortie)
        octets = taille_distante(adresse) if adresse else None
    except Exception as e:  # winget muet, pas de réseau, serveur récalcitrant
        erreurs.noter(f"Taille de {identifiant} : {e!r}")
        return None
    if octets:
        _connues[identifiant, version] = octets
    return octets


def resume(octets_coches, langue):
    """Ligne du total. Pour chaque logiciel coché : ses octets, "" si la recherche
    est en cours, None si la taille est inconnue."""
    total = sum(o for o in octets_coches if o)
    texte = t(langue, "poids_total", taille=taille_lisible(total, langue))
    if "" in octets_coches:
        return f"{texte}  {t(langue, 'poids_calcul')}"
    inconnues = octets_coches.count(None)
    if inconnues:
        texte += f"  {t(langue, 'poids_non_compris', n=inconnues)}"
    return texte


class Recherche(QObject):
    """Cherche les tailles en arrière-plan ; émet (identifiant, octets ou None)."""
    trouvee = pyqtSignal(str, object)  # object : une taille peut dépasser 32 bits

    def __init__(self):
        super().__init__()
        self.arret = threading.Event()

    def lancer(self, paquets):
        """paquets : liste de (identifiant, version proposée)."""
        # trois fils « démons » : fermer l'application n'attend pas les recherches en
        # cours (un ThreadPoolExecutor, lui, les attend avant de laisser Python quitter)
        attente = deque(paquets)
        for _ in range(min(3, len(attente))):
            threading.Thread(target=self._chercher, args=(attente,), daemon=True).start()

    def _chercher(self, attente):
        while not self.arret.is_set():
            try:
                paquet = attente.popleft()
            except IndexError:  # plus rien à chercher
                return
            self._un(*paquet)

    def _un(self, identifiant, version):
        if self.arret.is_set():  # fenêtre fermée : inutile de continuer
            return
        octets = chercher(identifiant, version)
        # un second essai, après une courte pause : un serveur peut rater une réponse
        if octets is None and not self.arret.wait(2):
            octets = chercher(identifiant, version)
        try:
            if not self.arret.is_set():
                self.trouvee.emit(identifiant, octets)
        except RuntimeError:  # la fenêtre a été fermée entre-temps
            pass
