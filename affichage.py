"""Affichage : échelle de Windows, taille des fenêtres, listes à cocher, menus et journal."""
import re

from PyQt5.QtCore import QEvent, QMimeData, QRect, QSize, Qt
from PyQt5.QtGui import (
    QGuiApplication, QIcon, QPainter, QPixmap, QTextCharFormat, QTextCursor, QTextDocument,
    QTextDocumentFragment, QTextFormat)
from PyQt5.QtWidgets import (
    QApplication, QListWidget, QMenu, QStyle, QStyledItemDelegate, QStyleOptionMenuItem, QTextEdit,
    QToolTip)


def suivre_echelle():
    """Colonnes, cases et boutons grandissent avec les textes, selon l'échelle réglée dans
    Windows (125 %, 150 %, 250 %…). À appeler avant de créer QApplication."""
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    # l'échelle exacte : arrondie, 150 % deviendrait 200 %
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)


def echelle():
    """Échelle de Windows sur l'écran principal : 1.0 pour 100 %, 2.5 pour 250 %."""
    return QApplication.primaryScreen().devicePixelRatio()


def image_nette(largeur, hauteur):
    """Image vide aux dimensions voulues, assez fine pour rester nette une fois agrandie."""
    image = QPixmap(round(largeur * echelle()), round(hauteur * echelle()))
    image.setDevicePixelRatio(echelle())
    return image


def place(parent=None):
    """(largeur, hauteur) disponibles pour une fenêtre, sans sa barre de titre ni ses bords :
    écran de la fenêtre parente, sinon écran principal, barre des tâches déduite."""
    ecran = parent and QApplication.screenAt(parent.window().geometry().center())
    zone = (ecran or QApplication.primaryScreen()).availableGeometry()
    return zone.width() - 20, zone.height() - 50


def dimensionner(fenetre, largeur, hauteur):
    """Taille voulue, réduite si l'écran est trop petit : les boutons du bas restent visibles."""
    disponible = place(fenetre.parentWidget())
    fenetre.resize(min(largeur, disponible[0]), min(hauteur, disponible[1]))


class LigneACocher(QStyledItemDelegate):
    """Un appui n'importe où sur la ligne coche ou décoche, pas seulement sur la case."""

    def editorEvent(self, evenement, modele, option, index):
        actif = Qt.ItemIsEnabled | Qt.ItemIsUserCheckable
        if (evenement.type() != QEvent.MouseButtonRelease
                or evenement.button() != Qt.LeftButton
                or index.flags() & actif != actif):
            return super().editorEvent(evenement, modele, option, index)
        coche = index.data(Qt.CheckStateRole) == Qt.Checked
        return modele.setData(index, Qt.Unchecked if coche else Qt.Checked, Qt.CheckStateRole)


def abreger(chemin, largeur, mesurer):
    """Chemin raccourci par des dossiers entiers retirés au milieu : « C:\\Users\\…\\prague\\bin.zip ».
    Le nom du fichier et ses derniers dossiers passent en premier : ce sont eux qu'on reconnaît."""
    if mesurer(chemin) <= largeur:
        return chemin
    morceaux = chemin.split("\\")
    debut, fin, court = 1, 1, ""  # nombre de morceaux gardés de chaque côté

    def essayer(debut, fin):
        return "\\".join(morceaux[:debut] + ["…"] + morceaux[-fin:])

    if debut + fin < len(morceaux) and mesurer(essayer(debut, fin)) <= largeur:
        court = essayer(debut, fin)
    bloques = set()
    while court and len(bloques) < 2:
        for cote, ajout in (("fin", (0, 1)), ("debut", (1, 0))):
            suite = debut + ajout[0], fin + ajout[1]
            if (cote not in bloques and sum(suite) < len(morceaux)
                    and mesurer(essayer(*suite)) <= largeur):
                (debut, fin), court = suite, essayer(*suite)
            else:
                bloques.add(cote)
    return court or morceaux[-1]


class LigneChemin(LigneACocher):
    """Ligne terminée par un chemin (Qt.UserRole), abrégé selon la largeur de la fenêtre."""

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        chemin = index.data(Qt.UserRole)
        if option.rect.width() <= 0 or not option.text.endswith(chemin):
            return
        style = option.widget.style() if option.widget else QApplication.style()
        zone = style.subElementRect(QStyle.SE_ItemViewItemText, option, option.widget)
        # la marge que Qt laisse de chaque côté du texte, et un peu plus : les largeurs
        # mesurées sont arrondies
        marge = style.pixelMetric(QStyle.PM_FocusFrameHMargin, option, option.widget) + 2
        mesurer = option.fontMetrics.horizontalAdvance
        avant = option.text[:-len(chemin)]
        option.text = avant + abreger(chemin, zone.width() - 2 * marge - mesurer(avant), mesurer)
        option.textElideMode = Qt.ElideMiddle  # nom de fichier plus long que la fenêtre

    def sizeHint(self, option, index):
        return QSize(0, super().sizeHint(option, index).height())  # la largeur de la liste


class ListeACocher(QListWidget):
    def __init__(self, chemins=False):
        super().__init__()
        self.setItemDelegate((LigneChemin if chemins else LigneACocher)(self))


def cale():
    """Image vide, de la largeur d'une case : dans un menu, le texte d'une option sans case
    s'aligne sur celui des autres."""
    image = QPixmap(13, 13)
    image.fill(Qt.transparent)
    return QIcon(image)


class MenuImages(QMenu):
    """Un seul choix possible, une image par option : Qt n'y dessine pas le rond, on l'ajoute."""

    def paintEvent(self, evenement):
        super().paintEvent(evenement)
        pinceau = QPainter(self)
        for action in self.actions():
            option = QStyleOptionMenuItem()
            self.initStyleOption(option, action)
            ligne = self.actionGeometry(action)
            rond = QRect(ligne.x() + 8, ligne.y() + (ligne.height() - 16) // 2, 16, 16)
            option.rect = QStyle.visualRect(self.layoutDirection(), ligne, rond)
            self.style().drawPrimitive(QStyle.PE_IndicatorMenuCheckMark, option, pinceau, self)


# début d'une ligne de l'analyse du disque : « 12.    2,17 Go   » ou retrait, puis un chemin
AVANT_CHEMIN = re.compile(r"\u00a0{6}(?:\s*\d+\.\s+\S+ \S+\s{3}|\s{4})(?=[A-Za-z]:\\)")


class Journal(QTextEdit):
    """Les chemins des listes y tiennent sur une ligne, abrégés selon la largeur.
    Le chemin entier reste dans l'info-bulle, la copie et le journal enregistré."""
    OMIS = QTextFormat.UserProperty + 1  # sur le « … » : la partie du chemin qu'il remplace

    def resizeEvent(self, evenement):
        super().resizeEvent(evenement)
        if evenement.size().width() != evenement.oldSize().width():
            self.abreger_chemins()

    def viewportEvent(self, evenement):
        if evenement.type() != QEvent.ToolTip:
            return super().viewportEvent(evenement)
        curseur = self.cursorForPosition(evenement.pos())
        curseur.movePosition(QTextCursor.EndOfBlock)
        chemin, zone = curseur.charFormat().toolTip(), QRect()
        if chemin:
            fin = self.cursorRect(curseur)
            curseur.setPosition(curseur.block().position()
                                + AVANT_CHEMIN.match(curseur.block().text()).end())
            zone = self.cursorRect(curseur).united(fin)
            if fin.top() > zone.top():  # chemin sur plusieurs lignes
                zone.setRight(self.viewport().width())
        if zone.contains(evenement.pos()):
            # la zone : l'info-bulle disparaît dès que la souris quitte le chemin
            QToolTip.showText(evenement.globalPos(), chemin, self.viewport(), zone)
        else:
            QToolTip.hideText()
        return True

    def abreger_chemins(self):
        bloc = self.document().begin()
        while bloc.isValid():
            self.abreger_chemin(bloc)
            bloc = bloc.next()

    def abreger_chemin(self, bloc):
        debut = AVANT_CHEMIN.match(bloc.text())
        if not debut:
            return
        curseur = QTextCursor(bloc)
        curseur.setPosition(bloc.position() + debut.end())
        curseur.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
        affiche, forme = curseur.selectedText(), curseur.charFormat()
        chemin = forme.toolTip() or affiche
        mesurer = self.fontMetrics().horizontalAdvance
        largeur = (self.viewport().width() - 2 * self.document().documentMargin()
                   - mesurer(debut.group()) - 2)
        court = abreger(chemin, largeur, mesurer)
        if court == chemin.rpartition("\\")[2]:  # trop étroit : ici, la suite passe à la ligne
            court = "\\".join([chemin[:2], "…", court]) if chemin.count("\\") > 1 else chemin
        if court == affiche:
            return
        avant, coupe, apres = court.partition("\\…\\") if court != chemin else (chemin, "", "")
        forme.setToolTip(chemin if coupe else "")
        curseur.beginEditBlock()
        curseur.insertText(avant + coupe[:1], forme)
        if coupe:
            points = QTextCharFormat(forme)
            points.setProperty(self.OMIS, chemin[len(avant) + 1:len(chemin) - len(apres) - 1])
            curseur.insertText("…", points)
            curseur.insertText("\\" + apres, forme)
        curseur.endEditBlock()

    def entier(self, selection):
        """Document à part, où chaque « … » a retrouvé la partie du chemin qu'il remplace."""
        copie = QTextDocument()
        QTextCursor(copie).insertFragment(selection)
        points, bloc = [], copie.begin()
        while bloc.isValid():
            morceaux = bloc.begin()
            while not morceaux.atEnd():
                morceau = morceaux.fragment()
                if morceau.charFormat().hasProperty(self.OMIS):
                    points.append((morceau.position(), morceau.charFormat()))
                morceaux += 1
            bloc = bloc.next()
        for position, forme in reversed(points):  # par la fin : les positions restent justes
            curseur = QTextCursor(copie)
            curseur.setPosition(position)
            curseur.movePosition(QTextCursor.NextCharacter, QTextCursor.KeepAnchor)
            curseur.insertText(forme.property(self.OMIS))
        return copie

    def texte_entier(self):
        return self.entier(QTextDocumentFragment(self.document())).toPlainText()

    def createMimeDataFromSelection(self):
        copie = self.entier(self.textCursor().selection())
        donnees = QMimeData()
        donnees.setText(copie.toPlainText())
        donnees.setHtml(copie.toHtml())
        return donnees
