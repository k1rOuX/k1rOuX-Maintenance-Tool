"""Suivi des mises à jour : état de chaque logiciel et mesure du téléchargement
(logique sans interface).

winget ne donne aucune progression quand sa sortie est lue par un programme. Ses
téléchargements passent en revanche par l'Optimisation de livraison de Windows,
qui indique la taille et la quantité reçue. C'est un confort : si la mesure
échoue, la mise à jour continue et la barre affiche seulement « en cours »."""
import os
import subprocess
import threading
import time
from collections import deque

from langues import t
import systeme

ATTENTE, COURS, REUSSI, ECHEC = range(4)
FENETRE = 4  # secondes prises en compte pour la vitesse

# une ligne par seconde : « identifiant|reçu|total », ou « - » sans téléchargement ;
# la boucle s'arrête d'elle-même si l'application disparaît
SCRIPT = r"""while (Get-Process -Id PARENT -ErrorAction SilentlyContinue) {
$j = $null
try { $j = Get-DeliveryOptimizationStatus -WarningAction SilentlyContinue -ErrorAction Stop |
Where-Object { $_.PredefinedCallerApplication -eq 'Windows Package Manager' -and $_.Status -eq 'Downloading' } |
Select-Object -First 1 } catch {}
if ($j) { '{0}|{1}|{2}' -f $j.FileId,$j.TotalBytesDownloaded,$j.FileSize } else { '-' }
Start-Sleep -Milliseconds 1000 }"""


class Mesure:
    """Transforme les lignes du script en événements."""

    def __init__(self):
        self.identifiant = None
        self.points = deque()  # (instant, octets reçus)

    def lire(self, ligne, instant):
        parties = ligne.strip().split("|")
        if len(parties) != 3 or not (parties[1].isdigit() and parties[2].isdigit()):
            if ligne.strip() == "-" and self.identifiant:  # le fichier est arrivé
                self.identifiant = None
                return ("installation",)
            return None
        identifiant, recu, total = parties[0], int(parties[1]), int(parties[2])
        if identifiant != self.identifiant:  # autre fichier : dépendance, etc.
            self.identifiant = identifiant
            self.points.clear()
        self.points.append((instant, recu))
        while instant - self.points[0][0] > FENETRE:
            self.points.popleft()
        duree = instant - self.points[0][0]
        debit = (recu - self.points[0][1]) / duree if duree > 0 else 0
        return ("telechargement", recu, total, max(debit, 0))


class Surveillance:
    """Lit les téléchargements de winget pendant les mises à jour."""

    def __init__(self, signaler):
        self.signaler = signaler
        self.mesure = Mesure()
        self.processus = None

    def nouveau(self):
        """Logiciel suivant : rien n'est repris du précédent."""
        self.mesure = Mesure()

    def demarrer(self):
        try:
            self.processus = subprocess.Popen(
                systeme.commande(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                                  SCRIPT.replace("PARENT", str(os.getpid()))]),
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError:
            return
        threading.Thread(target=self._lire, args=(self.processus,), daemon=True).start()

    def _lire(self, processus):
        with processus.stdout:
            for ligne in processus.stdout:
                evenement = self.mesure.lire(ligne.decode("ascii", "replace"), time.monotonic())
                if evenement and self.processus is processus:
                    self.signaler(evenement)

    def arreter(self):
        processus, self.processus = self.processus, None
        if processus:
            try:
                processus.kill()
            except OSError:
                pass


class EtatMaj:
    """Ce que montrent la barre segmentée et la ligne d'état."""

    def __init__(self, total):
        self.cases = [ATTENTE] * total
        self.rang, self.nom = 0, ""
        self.phase, self.recu, self.taille, self.debit = "cours", 0, 0, 0

    def appliquer(self, evenement):
        genre, *valeurs = evenement
        if genre == "paquet":
            self.rang, self.nom = valeurs
            self.cases[self.rang] = COURS
            self.phase, self.recu, self.taille, self.debit = "cours", 0, 0, 0
        elif genre == "fin":
            rang, reussi = valeurs
            self.cases[rang] = REUSSI if reussi else ECHEC
            self.nom = ""
        elif genre == "termine":
            self.nom = ""
        elif self.nom and genre == "telechargement":
            self.phase = "telechargement"
            self.recu, self.taille, self.debit = valeurs
        elif self.nom and genre == "installation":
            self.phase = "installation"

    @property
    def fraction(self):
        """Part téléchargée du fichier en cours, ou None si inconnue."""
        if self.phase == "telechargement" and self.taille:
            return min(self.recu / self.taille, 1)
        return None

    def texte(self, langue, taille_lisible):
        """« 3 / 13 · Nom · téléchargement : … »"""
        if self.phase == "installation":
            detail = t(langue, "suivi_installation")
        elif self.phase == "telechargement" and not self.recu:
            detail = t(langue, "suivi_preparation", total=taille_lisible(self.taille, langue))
        elif self.phase == "telechargement":
            detail = t(langue, "suivi_telechargement",
                       recu=taille_lisible(self.recu, langue),
                       total=taille_lisible(self.taille, langue),
                       pct=int(100 * self.fraction))
            if self.debit:
                detail += f" · {taille_lisible(self.debit, langue)}/s"
        else:
            detail = t(langue, "suivi_cours")
        return f"{self.rang + 1} / {len(self.cases)} · {self.nom} · {detail}"
