"""Emojis sans liseré dans les captures. Sert sur la machine de GitHub, jamais dans le .exe.

Un emoji de Windows est fait de couches de couleur. Qt 5.15 lit la première avant d'avoir demandé
à Windows de s'y placer : sa couleur n'est pas définie, et un liseré vert, bleu, rouge, noir ou
blanc apparaît au hasard autour de l'emoji (corrigé seulement dans Qt 6.9). La demande qui manque
est faite ici, dans la mémoire de ce processus : aucun fichier de Qt ni de Windows ne change."""
import sys
import uuid

FABRIQUE = uuid.UUID("0439fc60-ca44-4994-8dee-3a9af7b732ec")  # IDWriteFactory2
TRADUIRE, AVANCER = 28, 3  # rang de TranslateColorGlyphRun, et de MoveNext dans son résultat
ESSAI = "🧹📊📦🔄⚡📡🔀🌐🚨💻🔍🧩✅🔵🚀📄"
DESSINS = 8  # de chaque emoji
GARDES = []  # ce que Windows appelle encore après corriger()
CORRIGES = []  # une valeur par emoji que Qt a lu avec la demande en plus


def corriger():
    """À appeler avant de dessiner. Ne fait rien ailleurs que sous Windows."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import POINTER, byref, c_float, c_int, c_long, c_uint32, c_void_p, cast, sizeof

    def methodes(objet):
        return cast(objet, POINTER(POINTER(c_void_p))).contents

    fabrique = c_void_p()  # Windows rend la même à Qt : elle est partagée dans le processus
    erreur = ctypes.WinDLL("dwrite").DWriteCreateFactory(0, FABRIQUE.bytes_le, byref(fabrique))
    if erreur:
        raise OSError(f"DWriteCreateFactory : {erreur & 0xFFFFFFFF:#x}")
    modele = ctypes.WINFUNCTYPE(c_long, c_void_p, c_float, c_float, c_void_p, c_void_p, c_int,
                                c_void_p, c_uint32, POINTER(c_void_p))
    avancer = ctypes.WINFUNCTYPE(c_long, c_void_p, POINTER(c_int))
    origine = modele(methodes(fabrique)[TRADUIRE])

    @modele
    def traduire(*arguments):
        resultat, couches = origine(*arguments), arguments[-1]
        if resultat == 0:
            avancer(methodes(couches[0])[AVANCER])(couches[0], byref(c_int()))
            CORRIGES.append(True)
        return resultat

    case = c_void_p(cast(methodes(fabrique), c_void_p).value + TRADUIRE * sizeof(c_void_p))
    proteger, avant = ctypes.WinDLL("kernel32", use_last_error=True).VirtualProtect, c_uint32()
    if not proteger(case, ctypes.c_size_t(sizeof(c_void_p)), 4, byref(avant)):  # 4 : modifiable
        raise ctypes.WinError(ctypes.get_last_error())
    cast(case, POINTER(c_void_p))[0] = cast(traduire, c_void_p).value
    proteger(case, ctypes.c_size_t(sizeof(c_void_p)), avant, byref(avant))
    GARDES.extend((fabrique, origine, traduire))


def liseres(taille):
    """Emojis d'ESSAI absents, dessinés sans la correction, ou dont l'aspect change d'un dessin à
    l'autre. Comparer ne suffit pas : le même liseré peut revenir à chaque dessin.
    Chaque dessin a sa couleur de texte, presque noire : sinon Qt réutilise le premier.
    taille : en pixels, à ne pas reprendre d'un essai à l'autre pour la même raison."""
    from PIL import ImageChops
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QColor, QFont, QImage, QPainter
    import cadre
    police, cote, trouves = QFont("Segoe UI Emoji"), taille * 2, []
    police.setPixelSize(taille)
    for emoji in ESSAI:
        vues, avant = [], len(CORRIGES)
        for i in range(DESSINS):
            image = QImage(cote, cote, QImage.Format_RGB32)
            image.fill(QColor("#808080"))
            peintre = QPainter(image)
            peintre.setFont(police)
            peintre.setPen(QColor(0, 0, i + 1))
            peintre.drawText(image.rect(), Qt.AlignCenter, emoji)
            peintre.end()
            vues.append(cadre.vers_pillow(image).convert("RGB"))
        ecarts = [max(haut for _, haut in ImageChops.difference(vues[0], vue).getextrema())
                  for vue in vues[1:]]
        absent = all(bas == haut for bas, haut in vues[0].getextrema())
        oublie = sys.platform == "win32" and len(CORRIGES) == avant
        if absent or oublie or max(ecarts) > DESSINS:  # au-delà de la couleur du texte elle-même
            trouves.append(emoji)
    return trouves
