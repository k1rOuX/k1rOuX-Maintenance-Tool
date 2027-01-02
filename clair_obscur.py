"""Thème « Clair-obscur », en hommage au jeu Clair Obscur: Expedition 33 : ses clins d'œil.

Ils n'existent qu'avec ce thème, toujours à côté de l'information utile, jamais à sa place. Aucun
dans une erreur, un avertissement, une confirmation, le rapport ou le journal enregistré."""
import math
import random
import time
from html import escape

from PyQt5.QtCore import QEvent, QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QRegion
from PyQt5.QtWidgets import QProgressBar, QWidget

from langues import t

NOM = "clairobscur"
ETEINT = "#6b5a36"  # case impossible à cocher : plus effacée que les contours dorés
LOGO = {"roue": ("#f0d48c", "#b98a3c", "#7a1a29"), "contour": "#2a1216", "disque": "#120d10",
        "reflet": "#cbbd9a", "k": "#f0ead9", "un": "#d9b25f"}  # de l'or au bordeaux
SANS_ITALIQUE = {"zh", "ja", "ar", "ko"}  # l'italique n'existe pas dans ces écritures


def style(langue, couleur):
    """Style d'un clin d'œil : plus discret que l'information qui l'accompagne."""
    return f"color:{couleur};" + ("" if langue in SANS_ITALIQUE else " font-style:italic;")


def bulle(langue, cle, couleur, aide=""):
    """Info-bulle : l'explication utile, puis le clin d'œil en dessous."""
    clin = f'<span style="{style(langue, couleur)}">{escape(t(langue, "clin_" + cle))}</span>'
    # pre : comme les autres info-bulles, aucune ligne n'est coupée
    return f'<p style="white-space:pre;">{escape(aide)}{"<br>" if aide else ""}{clin}</p>'


class Barre(QProgressBar):
    """Barre de progression. Avec ce thème, son texte compte à rebours (« Reste 73 % ») ; la
    barre elle-même se remplit toujours de la même façon."""

    def __init__(self):
        super().__init__()
        self.langue = None  # celle du compte à rebours, None avec les autres thèmes

    def compter(self, langue):
        self.langue = langue
        self.update()

    def text(self):
        texte = super().text()  # vide quand la durée est inconnue
        if not self.langue or not texte:
            return texte
        return t(self.langue, "clin_reste", n=self.maximum() - self.value())


class Petales(QWidget):
    """Une envolée de pétales par-dessus la fenêtre, qui laisse passer la souris et le doigt."""
    COULEURS = "#c22b41", "#a3243a", "#d8465a", "#e4c67a"
    NOMBRE, QUELQUES = 70, 30  # en fin de maintenance, puis au clic sur un logo
    DUREE = 7  # secondes, au plus
    CADENCE = 33  # millisecondes entre deux images

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setStyleSheet("background:transparent;")
        self.petales, self.debut, self.ecoule = [], 0, 0
        self.minuterie = QTimer(self)
        self.minuterie.timeout.connect(self.avancer)
        parent.installEventFilter(self)
        self.hide()

    def eventFilter(self, objet, evenement):
        if evenement.type() == QEvent.Resize:
            self.setGeometry(self.parent().rect())
        return False

    def envoler(self, nombre=NOMBRE):
        zone = self.parent().rect()
        self.setGeometry(zone)
        self.petales = [{
            "x": random.uniform(0, 0.9) * zone.width(), "y": zone.height() + random.uniform(10, 120),
            "vx": random.uniform(15, 75), "vy": random.uniform(0.18, 0.42) * zone.height() + 40,
            "angle": random.uniform(0, 360), "tour": random.uniform(-120, 120),
            "taille": random.uniform(6, 13), "phase": random.uniform(0, 6),
            "couleur": QColor(self.COULEURS[i % len(self.COULEURS)])} for i in range(nombre)]
        self.debut, self.ecoule = time.monotonic(), 0
        self.show()
        self.raise_()
        self.minuterie.start(self.CADENCE)

    def arreter(self):
        self.minuterie.stop()
        self.petales = []
        self.hide()

    def place(self, petale, ecoule):
        """Où il est après ce temps : un PC lent saute des images, sans allonger l'envolée."""
        phase = petale["phase"] + 1.8 * ecoule
        return QPointF(petale["x"] + petale["vx"] * ecoule + 18 * math.sin(phase),
                       petale["y"] - petale["vy"] * ecoule)

    def occupe(self, ecoule):
        """Zone à redessiner : seulement autour des pétales, pas toute la fenêtre."""
        region = QRegion()
        for petale in self.petales:
            centre, rayon = self.place(petale, ecoule), petale["taille"] + 3
            region += QRectF(centre.x() - rayon, centre.y() - rayon,
                             2 * rayon, 2 * rayon).toAlignedRect()
        return region

    def avancer(self):
        ecoule = time.monotonic() - self.debut
        avant = self.occupe(self.ecoule)
        self.petales = [p for p in self.petales if self.place(p, ecoule).y() > -20]
        if not self.petales or ecoule > self.DUREE:
            self.arreter()
            return
        self.ecoule = ecoule
        self.update(avant + self.occupe(ecoule))

    def paintEvent(self, _):
        peintre = QPainter(self)
        peintre.setRenderHint(QPainter.Antialiasing)
        peintre.setPen(Qt.NoPen)
        for petale in self.petales:
            centre, s = self.place(petale, self.ecoule), petale["taille"]
            # de plus en plus transparent en haut de la fenêtre, puis à la fin de l'envolée
            peintre.setOpacity(max(0, min(0.95, centre.y() / (self.height() * 0.35),
                                          self.DUREE - self.ecoule)))
            peintre.save()
            peintre.translate(centre)
            peintre.rotate(petale["angle"] + petale["tour"] * self.ecoule)
            peintre.scale(1, 0.55 + 0.3 * math.sin(petale["phase"] + 3 * self.ecoule))
            forme = QPainterPath(QPointF(0, -s))
            forme.cubicTo(s * 1.1, -s * 0.7, s * 0.8, s * 0.7, 0, s)
            forme.cubicTo(-s * 0.8, s * 0.7, -s * 1.1, -s * 0.7, 0, -s)
            peintre.fillPath(forme, petale["couleur"])
            peintre.restore()
