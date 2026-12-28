"""Affichage : échelle de Windows, taille des fenêtres et listes à cocher."""
from PyQt5.QtCore import QEvent, Qt
from PyQt5.QtGui import QGuiApplication, QPixmap
from PyQt5.QtWidgets import QApplication, QListWidget, QStyledItemDelegate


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


class ListeACocher(QListWidget):
    def __init__(self):
        super().__init__()
        self.setItemDelegate(LigneACocher(self))
