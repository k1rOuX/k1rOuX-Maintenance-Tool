"""Affichage : échelle de Windows, taille des fenêtres et listes à cocher."""
from PyQt5.QtCore import QEvent, QSize, Qt
from PyQt5.QtGui import QGuiApplication, QPixmap
from PyQt5.QtWidgets import QApplication, QListWidget, QStyle, QStyledItemDelegate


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
