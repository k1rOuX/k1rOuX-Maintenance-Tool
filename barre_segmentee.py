"""Barre des mises à jour : une case par logiciel."""
import math

from PyQt5.QtCore import QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QWidget

from suivi_maj import ATTENTE, COURS, ECHEC, REUSSI

VIOLET = "#9c7cf4"  # installation


class BarreSegments(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(16)
        self.etat, self.couleurs, self.pas = None, {}, 0
        self.minuterie = QTimer(self)
        self.minuterie.timeout.connect(self.animer)

    def montrer(self, etat, couleurs):
        """couleurs : rôles ok, erreur, info et attente."""
        self.etat, self.couleurs = etat, couleurs
        self.update()

    def showEvent(self, evenement):
        self.minuterie.start(60)
        super().showEvent(evenement)

    def hideEvent(self, evenement):
        self.minuterie.stop()
        super().hideEvent(evenement)

    def animer(self):
        self.pas += 1
        self.update()

    def paintEvent(self, _):
        if not self.etat:
            return
        peintre = QPainter(self)
        peintre.setRenderHint(QPainter.Antialiasing)
        n = len(self.etat.cases)
        ecart = 3 if n <= 40 else 1
        largeur = (self.width() - ecart * (n - 1)) / n
        for i, case in enumerate(self.etat.cases):
            zone = QRectF(i * (largeur + ecart), 1, largeur, self.height() - 2)
            forme = QPainterPath()
            forme.addRoundedRect(zone, 3, 3)
            fond = {ATTENTE: "attente", COURS: "attente",
                    REUSSI: "ok", ECHEC: "erreur"}[case]
            peintre.fillPath(forme, QColor(self.couleurs[fond]))
            if case == COURS:
                self.peindre_cours(peintre, forme, zone)

    def peindre_cours(self, peintre, forme, zone):
        if self.etat.phase == "installation":  # pulsation
            couleur = QColor(VIOLET)
            couleur.setAlphaF(0.65 + 0.35 * math.sin(self.pas / 6))
            peintre.fillPath(forme, couleur)
            return
        # rayures défilantes ; la case se remplit quand la part reçue est connue
        fraction = self.etat.fraction
        rempli = QRectF(zone)
        if fraction is not None:
            rempli.setWidth(max(zone.width() * fraction, 3))
        peintre.save()
        peintre.setClipPath(forme)
        peintre.setClipRect(rempli, Qt.IntersectClip)
        couleur = QColor(self.couleurs["info"])
        peintre.fillRect(rempli, couleur)
        peintre.setPen(QPen(couleur.darker(150), 5))
        x = rempli.left() - zone.height() + self.pas % 12
        while x < rempli.right() + zone.height():
            peintre.drawLine(int(x), int(zone.bottom()) + 2,
                             int(x + zone.height()), int(zone.top()) - 2)
            x += 12
        peintre.restore()
