"""Cadre de Windows 11 autour d'une fenêtre, assemblage des images et animation (GIF)."""
import re
from types import SimpleNamespace

from PIL import Image, ImageChops, ImageDraw, ImageFilter
from PyQt5.QtCore import QPoint, QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPen
from PyQt5.QtWidgets import QApplication, QMainWindow

# mesures relevées sur des captures d'un vrai PC, à 100 %
HAUTEUR_TITRE, RAYON, BOUTON = 30, 8, 46
BORDURE = (117, 117, 117, 102)
OMBRE = SimpleNamespace(flou=16, decalage=12, opacite=0.384)
OMBRE_MENU = (0.43, 0.32, 0.17, 0.07, 0.01)  # du bord vers l'extérieur, un pixel chacune
SYMBOLES = re.compile("([\u2190-\u2bff\U0001f000-\U0001faff]+)")


# ---------- une fenêtre ----------

def vers_pillow(image):
    image = image.convertToFormat(QImage.Format_RGBA8888)
    octets = image.constBits().asstring(image.sizeInBytes())
    return Image.frombytes("RGBA", (image.width(), image.height()), octets)


def contenu(fenetre):
    """Image de la fenêtre, sans barre de titre. Fond opaque : les textes gardent le même
    lissage (ClearType) qu'à l'écran."""
    echelle = fenetre.devicePixelRatioF()
    image = QImage(round(fenetre.width() * echelle), round(fenetre.height() * echelle),
                   QImage.Format_RGB32)
    image.setDevicePixelRatio(echelle)
    # Sens de lecture donné au peintre : sans lui, les titres des groupes sont à gauche en arabe
    peintre = QPainter(image)
    peintre.setLayoutDirection(fenetre.layoutDirection())
    fenetre.render(peintre, QPoint())
    peintre.end()
    return image


def texte_du_titre(texte, couleur, largeur, echelle):
    """Le titre, en gris lissé sur fond transparent, comme Windows l'écrit : tracé en blanc sur
    noir, il sert ensuite de masque."""
    taille = round(largeur * echelle), round(HAUTEUR_TITRE * echelle)
    masque = QImage(*taille, QImage.Format_RGB32)
    masque.setDevicePixelRatio(echelle)
    masque.fill(Qt.black)
    peintre = QPainter(masque)
    peintre.setPen(Qt.white)
    x = 30.0
    for i, morceau in enumerate(SYMBOLES.split(texte.replace("\ufe0f", ""))):
        police = QFont("Segoe UI Symbol" if i % 2 else "Segoe UI")  # Windows : sans couleurs
        police.setPixelSize(12)
        peintre.setFont(police)
        peintre.drawText(QPointF(x, 19), morceau)
        x += QFontMetricsF(police).horizontalAdvance(morceau)
    peintre.end()
    image = QImage(*taille, QImage.Format_RGB32)
    image.fill(couleur)
    image.setAlphaChannel(masque.convertToFormat(QImage.Format_Grayscale8))
    image.setDevicePixelRatio(echelle)
    return image


def barre_de_titre(fenetre, accent, active, reduire):
    """Fond, icône, titre et boutons. reduire : montre aussi « Réduire » et « Agrandir ».
    Elle est la même en arabe : Qt ne l'inverse pas."""
    echelle, largeur = fenetre.devicePixelRatioF(), fenetre.width()
    image = QImage(round(largeur * echelle), round(HAUTEUR_TITRE * echelle), QImage.Format_RGB32)
    image.setDevicePixelRatio(echelle)
    image.fill(QColor(accent & 0xFF, accent >> 8 & 0xFF, accent >> 16))
    peintre = QPainter(image)
    couleur = QColor("#ffffff" if active else "#aaaaaa")
    QApplication.windowIcon().paint(peintre, 8, 6, 16, 16)
    titre = texte_du_titre(fenetre.windowTitle(), couleur, largeur, echelle)
    peintre.drawImage(QPointF(0, 0), titre)
    trait = max(1, round(echelle)) / echelle
    peintre.setRenderHint(QPainter.Antialiasing)
    centre = largeur - BOUTON / 2
    peintre.setPen(QPen(couleur, 1.2 * trait, Qt.SolidLine, Qt.FlatCap))
    for pente in (4.9, -4.9):  # croix de fermeture
        peintre.drawLine(QPointF(centre - 4.9, 14 - pente), QPointF(centre + 4.9, 14 + pente))
    if reduire:
        peintre.setPen(QPen(couleur, trait))
        gauche = centre - BOUTON - 5
        cadre = QRectF(gauche, 9, 10, 10).adjusted(trait / 2, trait / 2, -trait / 2, -trait / 2)
        peintre.drawRoundedRect(cadre, 1, 1)
        peintre.setRenderHint(QPainter.Antialiasing, False)
        peintre.fillRect(QRectF(gauche - BOUTON + 1, 14, 10, trait), couleur)
    peintre.end()
    return vers_pillow(image)


def arrondi(taille, rayon):
    """Masque aux coins arrondis, dessiné quatre fois plus grand pour être lisse."""
    grand = Image.new("L", (taille[0] * 4, taille[1] * 4))
    ImageDraw.Draw(grand).rounded_rectangle(
        (0, 0, grand.width - 1, grand.height - 1), rayon * 4, fill=255)
    return grand.resize(taille, Image.Resampling.BOX)


def encadrer(fenetre, accent, active=True):
    """La fenêtre comme Windows 11 la montre, sur fond transparent."""
    titre = barre_de_titre(fenetre, accent, active, isinstance(fenetre, QMainWindow))
    dedans = vers_pillow(contenu(fenetre))
    image = Image.new("RGBA", (dedans.width, titre.height + dedans.height))
    image.paste(titre, (0, 0))
    image.paste(dedans, (0, titre.height))
    image.putalpha(arrondi(image.size, round(RAYON * fenetre.devicePixelRatioF())))
    return image


# ---------- plusieurs fenêtres ----------

def ombrer(dessous, ombre):
    """ombre : masque de la taille de l'image, de 0 (rien) à 255 (noir)."""
    noir = Image.new("RGBA", dessous.size)
    noir.putalpha(ombre)
    return Image.alpha_composite(dessous, noir)


def superposer(dessous, dessus, place, echelle=1):
    """Pose une fenêtre sur une autre, avec sa bordure et son ombre."""
    x, y = (round(v * echelle) for v in place)
    bord = round(echelle)
    contour = (dessus.width + 2 * bord, dessus.height + 2 * bord)
    forme = arrondi(contour, round(RAYON * echelle))
    ombre = Image.new("L", dessous.size)
    ombre.paste(forme, (x, y + round(OMBRE.decalage * echelle)))
    ombre = ombre.filter(ImageFilter.GaussianBlur(OMBRE.flou * echelle))
    ensemble = ombrer(dessous, ombre.point(lambda v: round(v * OMBRE.opacite)))
    calque = Image.new("RGBA", dessous.size)
    lisere = Image.new("RGBA", contour, BORDURE)
    lisere.putalpha(ImageChops.multiply(forme, lisere.getchannel("A")))
    calque.paste(lisere, (x, y))
    ensemble = Image.alpha_composite(ensemble, calque)
    calque = Image.new("RGBA", dessous.size)
    calque.paste(dessus, (x + bord, y + bord))
    ensemble = Image.alpha_composite(ensemble, calque)
    ensemble.putalpha(dessous.getchannel("A"))  # l'ombre ne déborde pas des coins
    return ensemble


def poser_menu(dessous, menu, place):
    """Pose un menu, avec sa petite ombre à droite et en bas (à 100 % seulement)."""
    x, y = place
    ombre = Image.new("L", dessous.size)
    trace = ImageDraw.Draw(ombre)
    for ecart, opacite in reversed(list(enumerate(OMBRE_MENU))):
        trace.rectangle((x + 5, y + 5, x + menu.width + ecart, y + menu.height + ecart),
                        fill=round(255 * opacite))
    ensemble = ombrer(dessous, ombre)
    ensemble.paste(menu, place)
    return ensemble


# ---------- animation ----------

def ecrire_gif(scenes, chemin):
    """scenes : liste de ([(image, durée en ms)…], dégradés). Un GIF ne garde que 256 couleurs :
    une palette par scène, et des pixels mélangés seulement s'il y a des dégradés à rendre."""
    planches, durees = [], []
    for images, degrades in scenes:
        premiere, derniere = images[0][0], images[-1][0]
        modele = Image.new("RGB", (premiere.width, 2 * premiere.height))
        modele.paste(premiere, (0, 0))
        modele.paste(derniere, (0, premiere.height))
        palette = modele.quantize(255, Image.Quantize.FASTOCTREE)
        melange = Image.Dither.FLOYDSTEINBERG if degrades else Image.Dither.NONE
        for image, duree in images:
            planches.append(image.convert("RGB").quantize(palette=palette, dither=melange))
            durees.append(duree)
    planches[0].save(chemin, save_all=True, append_images=planches[1:], duration=durees,
                     loop=0, optimize=True)
