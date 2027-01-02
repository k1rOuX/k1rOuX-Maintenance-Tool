"""Affichage : échelle de Windows, taille des fenêtres, listes à cocher, menus et journal."""
import re

from PyQt5 import sip
from PyQt5.QtCore import QEvent, QMimeData, QObject, QRect, QSize, Qt
from PyQt5.QtGui import (
    QFont, QFontDatabase, QGuiApplication, QIcon, QMouseEvent, QPainter, QPixmap, QTextCharFormat,
    QTextCursor, QTextDocument, QTextDocumentFragment, QTextFormat, QTextLayout, QTextOption)
from PyQt5.QtWidgets import (
    QAbstractItemView, QApplication, QHBoxLayout, QListWidget, QMenu, QScroller,
    QScrollerProperties, QStyle, QStyledItemDelegate, QStyleOptionMenuItem, QTextEdit, QToolTip,
    QWidget)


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


# Pour les caractères absents de la police, Qt 5 suit une liste figée d'anciennes polices de
# Windows (MS UI Gothic, Gulim, SimSun), dessinées point par point : celles-ci passent avant.
# Un Windows japonais, chinois ou coréen peut donner leur nom dans sa langue.
POLICES_ASIE = {"ja": ("Yu Gothic UI", "Meiryo UI", "Yu Gothic", "游ゴシック"),
                "zh": ("Microsoft YaHei UI", "Microsoft YaHei", "微软雅黑"),
                "ko": ("Malgun Gothic", "맑은 고딕")}
# sur ces Windows, l'application entière part de l'une de ces anciennes polices
ANCIENNES = {"MS UI Gothic", "MS PGothic", "SimSun", "宋体", "Gulim", "굴림", "PMingLiU", "新細明體"}
# symboles et emojis : les mêmes que dans les autres langues
SYMBOLES = ("Arial", "Segoe UI Emoji")
# éléments que Windows affiche dans une autre police que le reste de l'application
POLICES_A_PART = ("QMenu", "QMenuBar", "QMenuItem", "QMessageBox", "QTipLabel", "QStatusBar",
                  "QAbstractItemView", "QListView", "QHeaderView", "QPushButton", "QLabel")


def completer_police(police, langue):
    """La même police, complétée pour le japonais, le chinois ou le coréen. Inchangée dans
    les autres langues, ou si Windows n'a aucune des polices prévues."""
    police, connues, familles = QFont(police), set(QFontDatabase().families()), []
    if connues.intersection(POLICES_ASIE.get(langue, ())):
        base = "Tahoma" if police.family() in ANCIENNES else police.family()
        # celles de la langue d'abord, puis les autres : noms du menu « Langue », fichiers…
        listes = [SYMBOLES, POLICES_ASIE[langue]]
        listes += [noms for autre, noms in POLICES_ASIE.items() if autre != langue]
        familles = [base] + [nom for noms in listes for nom in noms if nom in connues]
    police.setFamilies(familles)
    return police


def choisir_polices(langue):
    """Polices de toute l'application, à la bonne langue."""
    base = QApplication.font()
    a_part = {classe: QApplication.font(classe) for classe in POLICES_A_PART}
    if completer_police(base, langue) == base:
        return
    QApplication.setFont(completer_police(base, langue))  # oublie les polices à part
    for classe, police in a_part.items():
        if police != base:
            QApplication.setFont(completer_police(police, langue), classe)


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


def reserver(dialogue, zone, voulue):
    """Hauteur minimale d'une zone qui défile : « voulue », ou moins si la fenêtre ne tient
    plus dans l'écran (petit écran, textes agrandis par l'échelle de Windows)."""
    zone.setMinimumHeight(voulue)
    dialogue.ensurePolished()
    disposition = dialogue.layout()
    largeur = max(dialogue.sizeHint().width(), dialogue.minimumWidth())
    besoin = (disposition.totalHeightForWidth(largeur) if disposition.hasHeightForWidth()
              else dialogue.sizeHint().height())
    reste = besoin - max(voulue, zone.sizeHint().height())
    libre = place(dialogue.parentWidget())[1] - reste
    zone.setMinimumHeight(max(120, min(voulue, libre)))


class Doigt(QObject):
    """Écran tactile : glisser le doigt fait défiler et ne clique sur rien.

    Windows double chaque geste du doigt par des événements de souris. Dans une zone qui défile,
    l'appui est donc retenu jusqu'à ce que le doigt se lève : il n'est transmis que si le doigt
    n'a ni bougé, ni fait défiler, ni arrêté un défilement en cours. La vraie souris n'est pas
    concernée."""
    APPUIS = QEvent.MouseButtonPress, QEvent.MouseButtonDblClick
    SOURIS = APPUIS + (QEvent.MouseMove, QEvent.MouseButtonRelease)
    DU_DOIGT = Qt.MouseEventSynthesizedBySystem, Qt.MouseEventSynthesizedByQt
    ECART = 10  # pixels, à l'échelle de Windows : au-delà, le doigt a glissé
    DEPART = 0.003  # mètres parcourus avant que le contenu suive le doigt

    def __init__(self, application):
        super().__init__(application)
        self.glisse = False
        self.appui = None  # l'élément touché et l'événement retenu
        application.installEventFilter(self)

    def suivre(self, zone):
        vue = zone.viewport()
        if isinstance(zone, QAbstractItemView):  # sinon la liste saute de ligne en ligne
            zone.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
            zone.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        QScroller.grabGesture(vue, QScroller.TouchGesture)
        moteur = QScroller.scroller(vue)
        reglages = moteur.scrollerProperties()
        for sens in (QScrollerProperties.VerticalOvershootPolicy,
                     QScrollerProperties.HorizontalOvershootPolicy):
            reglages.setScrollMetric(sens, QScrollerProperties.OvershootAlwaysOff)
        reglages.setScrollMetric(QScrollerProperties.DragStartDistance, self.DEPART)
        moteur.setScrollerProperties(reglages)
        moteur.stateChanged.connect(self.changer)
        vue.setProperty("au_doigt", True)

    def changer(self, etat):
        if etat in (QScroller.Dragging, QScroller.Scrolling):
            self.glisse = True

    def eventFilter(self, objet, evenement):
        genre = evenement.type()
        if genre == QEvent.TouchBegin and not objet.isWidgetType():  # la fenêtre, avant la zone
            # un doigt posé pendant le défilement ne fait que l'arrêter
            self.glisse = bool(QScroller.activeScrollers())
        elif genre == QEvent.Hide and objet.property("au_doigt"):  # fenêtre refermée
            QScroller.scroller(objet).stop()
        if (genre not in self.SOURIS or evenement.source() not in self.DU_DOIGT
                or not self.dans_une_zone(objet)):
            return False
        if genre in self.APPUIS:
            self.appui = objet, self.copie(evenement)
            return True
        if self.appui is None:
            return False
        cible, appui = self.appui
        if (evenement.globalPos() - appui.globalPos()).manhattanLength() > self.ECART:
            self.glisse = True
        if genre == QEvent.MouseButtonRelease:
            self.appui = None
            if not self.glisse:
                # levé là où il s'est posé : entre deux lignes, un léger écart n'annule pas l'appui
                for etape in (appui, self.copie(appui, evenement)):
                    if not sip.isdeleted(cible):
                        QApplication.sendEvent(cible, etape)
        return True

    @staticmethod
    def dans_une_zone(objet):
        while objet is not None and objet.isWidgetType():
            if objet.property("au_doigt"):
                return True
            objet = objet.parent()
        return False

    @staticmethod
    def copie(place, e=None):
        """Même événement, d'une autre origine : il ne sera pas retenu une seconde fois."""
        e = e or place
        return QMouseEvent(e.type(), place.localPos(), place.windowPos(), place.screenPos(),
                           e.button(), e.buttons(), e.modifiers(),
                           Qt.MouseEventSynthesizedByApplication)


def defiler_au_doigt(zone):
    """À appeler pour chaque zone qui défile : liste, texte ou panneau."""
    application = QApplication.instance()
    (application.findChild(Doigt) or Doigt(application)).suivre(zone)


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


def replier(texte, largeur, police):
    """Texte coupé en lignes : une case à cocher ne le fait pas elle-même. Qt trouve les
    coupures, aussi dans les langues sans espaces."""
    mise, lignes = QTextLayout(texte, police), []
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
    mise.setTextOption(option)
    mise.beginLayout()
    while (ligne := mise.createLine()).isValid():
        ligne.setLineWidth(largeur)
        lignes.append(texte[ligne.textStart():ligne.textStart() + ligne.textLength()].strip())
    mise.endLayout()
    return "\n".join(lignes)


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


FILS = set()  # lectures encore en cours dont la fenêtre est déjà fermée


def laisser_finir(*fils):
    """La fenêtre se ferme sans attendre ses lectures : elles se terminent seules. Elles sont
    gardées jusque-là, car Qt plante si un fil actif est détruit."""
    FILS.difference_update([fil for fil in FILS if fil.isFinished()])
    FILS.update(fil for fil in fils if fil.isRunning())


class ListeACocher(QListWidget):
    def __init__(self, chemins=False):
        super().__init__()
        self.setItemDelegate((LigneChemin if chemins else LigneACocher)(self))
        defiler_au_doigt(self)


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
    CLIN = QTextFormat.UserProperty + 2  # clin d'œil d'un thème, absent du journal enregistré

    def __init__(self):
        super().__init__()
        self.coin, self.a_gauche = None, False
        defiler_au_doigt(self)

    def garnir_coin(self, boutons):
        """Boutons dans le coin du bas, sur une bande réservée : ils ne cachent aucun texte."""
        self.coin = QWidget(self)
        self.coin.setObjectName("bande")
        ligne = QHBoxLayout(self.coin)
        ligne.setContentsMargins(4, 4, 4, 4)
        ligne.setSpacing(2)
        for bouton in boutons:
            ligne.addWidget(bouton)
        self.placer_coin()

    def placer_coin(self, a_gauche=None):
        """À droite, ou à gauche en arabe, où le texte commence à droite."""
        if self.coin is None:
            return
        self.a_gauche = self.a_gauche if a_gauche is None else a_gauche
        self.coin.adjustSize()
        self.setViewportMargins(0, 0, 0, self.coin.height())
        zone = self.viewport().geometry()
        x = zone.left() if self.a_gauche else zone.right() + 1 - self.coin.width()
        self.coin.move(x, zone.bottom() + 1)

    def resizeEvent(self, evenement):
        super().resizeEvent(evenement)
        self.placer_coin()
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

    def marquer_clin(self, bloc):
        forme, curseur = QTextCharFormat(), QTextCursor(bloc)
        forme.setProperty(self.CLIN, True)
        curseur.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
        curseur.mergeCharFormat(forme)

    def texte_entier(self):
        """Ce que « Enregistrer le journal » écrit : tout, sauf les clins d'œil d'un thème."""
        copie = self.entier(QTextDocumentFragment(self.document()))
        bloc = copie.lastBlock()
        while bloc.isValid():
            precedent, morceaux = bloc.previous(), bloc.begin()
            if not morceaux.atEnd() and morceaux.fragment().charFormat().hasProperty(self.CLIN):
                curseur = QTextCursor(bloc)
                curseur.select(QTextCursor.BlockUnderCursor)  # avec le retour qui le précède
                curseur.removeSelectedText()
                if not precedent.isValid():  # première ligne : celui qui la suit
                    curseur.deleteChar()
            bloc = precedent
        return copie.toPlainText()

    def createMimeDataFromSelection(self):
        copie = self.entier(self.textCursor().selection())
        donnees = QMimeData()
        donnees.setText(copie.toPlainText())
        donnees.setHtml(copie.toHtml())
        return donnees
