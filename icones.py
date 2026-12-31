"""Icônes du panneau de gauche : celles de Windows, et celles que l'application dessine."""
from PyQt5.QtCore import QBuffer, QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt5.QtWidgets import QLabel

ICONES = {
    "clean": "🧹", "bin": "🗑", "space": "📊", "winsxs": "📦",
    "updates": "🔄", "startup": "⚡",
    "net": "📡", "dnstool": "🔀", "dns": "🌐",
    "events": "🚨", "battery": "🔋", "info": "💻",
    "chkdsk": "🔍", "dism": "🧩", "sfc": "🛡"}


def disque(peintre):
    """Disque dur ouvert : boîtier, plateau et bras de lecture. Windows n'a pas cette icône,
    seulement des disques audio ou vidéo. Coordonnées sur un carré de 20."""
    peintre.setPen(Qt.NoPen)
    peintre.setBrush(QColor("#5f6f8c"))
    peintre.drawRoundedRect(QRectF(3, 1, 14, 18), 2.2, 2.2)
    for rayon, couleur in ((5.6, "#eef2f8"), (3.4, "#c3cddd"), (1.6, "#5f6f8c")):
        peintre.setBrush(QColor(couleur))
        peintre.drawEllipse(QPointF(10, 7.8), rayon, rayon)
    peintre.setPen(QPen(QColor("#ffb02e"), 1.8, Qt.SolidLine, Qt.RoundCap))
    peintre.drawLine(QPointF(14.2, 16), QPointF(11.6, 10.2))
    peintre.setPen(Qt.NoPen)
    peintre.setBrush(QColor("#ffb02e"))
    peintre.drawEllipse(QPointF(14.2, 16), 1.7, 1.7)
    peintre.setBrush(QColor("#2fd08a"))
    peintre.drawEllipse(QPointF(5.8, 16.4), 1.1, 1.1)


def bouee(peintre):
    """Bouée : l'emoji 🛟 est trop récent pour Windows 10. Coordonnées sur un carré de 20."""
    anneau = QRectF(4, 4, 12, 12)
    peintre.setBrush(Qt.NoBrush)
    for couleur, debut in (("#c9d2e2", 0), ("#f8312f", 1)):
        peintre.setPen(QPen(QColor(couleur), 5, Qt.SolidLine, Qt.FlatCap))
        for quart in range(4):
            if debut:
                peintre.drawArc(anneau, (quart * 90 + 20) * 16, 50 * 16)
            else:
                peintre.drawArc(anneau, (quart * 90 - 21) * 16, 42 * 16)


def puce(peintre):
    """Puce électronique : les pilotes font fonctionner les composants du PC."""
    peintre.setPen(QPen(QColor("#8fa0bd"), 1.4, Qt.SolidLine, Qt.RoundCap))
    for place in (6.5, 10, 13.5):
        peintre.drawLine(QPointF(place, 1.8), QPointF(place, 18.2))
        peintre.drawLine(QPointF(1.8, place), QPointF(18.2, place))
    peintre.setPen(Qt.NoPen)
    peintre.setBrush(QColor("#3b82e0"))
    peintre.drawRoundedRect(QRectF(4, 4, 12, 12), 2, 2)
    peintre.setBrush(QColor("#d6e6ff"))
    peintre.drawRoundedRect(QRectF(7, 7, 6, 6), 1, 1)


def barrette(peintre):
    """Barrette de mémoire vive, avec ses puces et ses contacts dorés."""
    peintre.setPen(Qt.NoPen)
    peintre.setBrush(QColor("#2fa36b"))
    peintre.drawRoundedRect(QRectF(1, 4.5, 18, 9), 1.4, 1.4)
    peintre.setBrush(QColor("#d9f5e6"))
    for x in (3, 7.8, 12.6):
        peintre.drawRoundedRect(QRectF(x, 6.5, 3.6, 4.6), 0.6, 0.6)
    peintre.setBrush(QColor("#ffb02e"))
    for x in (2.2, 4.9, 7.6, 11, 13.7, 16.4):
        peintre.drawRect(QRectF(x, 13.5, 1.6, 2.6))


def jauge(peintre):
    """Compteur : le drapeau à damier se brouille en petit. Ni orange ni rouge, réservés
    dans l'application aux problèmes."""
    cadran = QRectF(2.8, 4, 14.4, 14.4)
    for debut, etendue, couleur in (
            (140, 80, "#6fb1f5"), (52, 80, "#3b82e0"), (-40, 84, "#2fc084")):
        peintre.setPen(QPen(QColor(couleur), 3.4, Qt.SolidLine, Qt.FlatCap))
        peintre.drawArc(cadran, debut * 16, etendue * 16)
    peintre.setPen(QPen(QColor("#7f90b3"), 2, Qt.SolidLine, Qt.RoundCap))
    peintre.drawLine(QPointF(10, 11.6), QPointF(13, 7.6))
    peintre.setPen(Qt.NoPen)
    peintre.setBrush(QColor("#7f90b3"))
    peintre.drawEllipse(QPointF(10, 11.6), 2, 2)


def lien_rompu(peintre):
    """Lien rompu : l'entrée désigne un programme qui n'existe plus."""
    peintre.save()
    peintre.translate(10, 10)
    peintre.rotate(-45)
    peintre.setBrush(Qt.NoBrush)
    peintre.setPen(QPen(QColor("#8195bd"), 2.2, Qt.SolidLine, Qt.RoundCap))
    for sens in (1, -1):
        maillon = QPainterPath(QPointF(sens * 4.2, -3))
        maillon.lineTo(sens * 6, -3)
        maillon.arcTo(QRectF(sens * 6 - 3, -3, 6, 6), 90, -180 * sens)
        maillon.lineTo(sens * 4.2, 3)
        peintre.drawPath(maillon)
    peintre.restore()
    peintre.setPen(QPen(QColor("#ff9f2e"), 1.7, Qt.SolidLine, Qt.RoundCap))
    for x1, y1, x2, y2 in ((7.2, 7.2, 5.4, 3.4), (7.2, 7.2, 3.4, 5.4),
                           (12.8, 12.8, 14.6, 16.6), (12.8, 12.8, 16.6, 14.6)):
        peintre.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def nuage(peintre):
    """Nuage : celui de Windows est presque blanc, invisible sur un fond clair."""
    forme = QPainterPath()
    for x, y, rayon in ((5.6, 11.6, 3.6), (10.6, 8.6, 5), (14.8, 11.8, 3.4)):
        rond = QPainterPath()
        rond.addEllipse(QPointF(x, y), rayon, rayon)
        forme = forme.united(rond)
    base = QPainterPath()
    base.addRect(QRectF(5.6, 10, 9.2, 5.2))
    peintre.setPen(Qt.NoPen)
    peintre.setBrush(QColor("#3b8ee8"))
    peintre.drawPath(forme.united(base))


def image(dessin=None, cote=64):
    """Dessin de l'application en image ; sans dessin, image vide de la même taille."""
    pixels = QPixmap(cote, cote)
    pixels.fill(Qt.transparent)
    if dessin:
        peintre = QPainter(pixels)
        peintre.setRenderHint(QPainter.Antialiasing)
        peintre.scale(cote / 20, cote / 20)
        dessin(peintre)
        peintre.end()
    return pixels


def repere(dessin=None):
    """Pour une ligne de liste, sans se teinter quand elle est sélectionnée."""
    icone, pixels = QIcon(), image(dessin)
    for mode in (QIcon.Normal, QIcon.Selected):
        icone.addPixmap(pixels, mode)
    return icone


def balise(dessin=None, cote=14):
    """Le même repère, à placer dans un texte."""
    tampon = QBuffer()
    tampon.open(QBuffer.WriteOnly)
    image(dessin).save(tampon, "PNG")
    donnees = bytes(tampon.data().toBase64()).decode()
    return f'<img src="data:image/png;base64,{donnees}" width="{cote}" height="{cote}" style="vertical-align:middle">'


DESSINS = {"disks": disque, "restore": bouee, "drivers": puce, "memory": barrette, "perf": jauge,
           "orphans": lien_rompu}


class Icone(QLabel):
    """Emoji de Windows ou dessin de l'application, à la même taille et sans se griser."""

    COTE = 20

    def __init__(self):
        super().__init__()
        self.setObjectName("icone")
        self.setFixedWidth(24)
        self.setAlignment(Qt.AlignCenter)
        self.dessin = None

    def definir(self, cle):
        self.dessin = DESSINS.get(cle)
        self.setText(ICONES.get(cle, ""))

    def paintEvent(self, evenement):
        if self.dessin is None:
            super().paintEvent(evenement)
            return
        peintre = QPainter(self)
        peintre.setRenderHint(QPainter.Antialiasing)
        peintre.translate((self.width() - self.COTE) / 2, (self.height() - self.COTE) / 2)
        self.dessin(peintre)
