"""Fenêtre « Historique des performances » : quatre courbes, l'une d'elles agrandie, ou la liste."""
import csv
import math
from datetime import datetime, timedelta

from PyQt5.QtCore import QEvent, QPointF, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import (
    QAbstractButton, QAction, QActionGroup, QCheckBox, QDialog, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QMenu, QMessageBox, QPushButton, QStackedWidget, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget)

import affichage
import erreurs
import historique
import perso
from historique import SERIES, debit, pourcent
from langues import VIRGULE, entier, lisible, t
from questions import oui_non

PLAN_MINI = 4  # points que garde à peu près la courbe agrandie, au plus près
PAS = 1.25  # agrandissement à chaque appui sur « + »
PERIODES = (("tout", None), ("an", 365), ("trimestre", 91))  # en jours
MARGE = 20  # de part et d'autre de la courbe : la moitié d'une date
SOUS_LA_COURBE = 20  # place des dates


def graduation(valeur):
    """Nombre rond, égal ou un peu supérieur : le haut de l'axe."""
    if valeur <= 0:
        return 1
    ordre = 10 ** math.floor(math.log10(valeur))
    return next(k * ordre for k in (1, 1.5, 2, 3, 4, 5, 6, 8, 10) if k * ordre >= valeur)


def repartir(moments, largeur, mini):
    """Abscisses de 0 à largeur, espacées selon le temps écoulé. Des mesures rapprochées, après
    des semaines sans aucune, gardent au moins « mini » entre elles pour ne pas se chevaucher ;
    moins si elles sont nombreuses, pour que les longues périodes vides se voient encore."""
    if len(moments) < 2:
        return [largeur / 2] * len(moments)
    durees = [max(0, b - a) for a, b in zip(moments, moments[1:])]
    mini = min(mini, 0.6 * largeur / len(durees))
    serres = set()
    while True:
        reste = sum(d for i, d in enumerate(durees) if i not in serres)
        echelle = (largeur - mini * len(serres)) / reste if reste else 0
        nouveaux = {i for i, d in enumerate(durees) if i not in serres and d * echelle < mini}
        if not nouveaux:
            break
        serres |= nouveaux
    if len(serres) == len(durees):  # toutes au même moment
        mini = largeur / len(durees)
    abscisses = [0]
    for i, d in enumerate(durees):
        abscisses.append(abscisses[-1] + (mini if i in serres else d * echelle))
    return abscisses


def degres(langue, valeur):
    return lisible(langue, f"{valeur}\u00a0°C")


def memoire(langue, go):
    return lisible(langue, f"{go}\u00a0{'Go' if langue == 'fr' else 'GB'}")


def etiquette(texte="", style="", nom="", renvoi=False):
    label = QLabel(texte)
    label.setTextFormat(Qt.PlainText)  # noms de matériel : jamais lus comme du HTML
    label.setObjectName(nom)
    label.setStyleSheet(style)
    label.setWordWrap(renvoi)
    return label


class Courbe(QWidget):
    """Des valeurs au fil du temps, à partir de zéro. En arabe, le temps va vers la gauche."""
    choisi = pyqtSignal(int)

    def __init__(self, langue, couleurs, hauteur, graduations=2, dates=True, discrete=False):
        super().__init__()
        self.langue, self.couleurs = langue, couleurs
        self.graduations, self.dates, self.discrete = graduations, dates, discrete
        self.points, self.valeurs, self.selection = [], [], None
        self.placees = None, []
        self.vue = 0, 1  # partie montrée de toute la durée : début et largeur
        self.alignees = [self]  # courbes affichées l'une sous l'autre, aux mêmes dates
        self.setMinimumHeight(hauteur)

    def montrer(self, points, valeurs, ecrire, periodes=(), basses=(), maximum=None, limite=None):
        """valeurs : une par point, None si elle est inconnue. periodes : (début, fin, référence).
        limite : trait en pointillés."""
        self.points, self.valeurs, self.ecrire = points, valeurs, ecrire
        self.placees = None, []
        self.periodes, self.basses, self.limite = periodes, basses, limite
        connues = [v for v in [*valeurs, limite, *(r for _, _, r in periodes)] if v]
        self.maximum = max(maximum or 0, graduation(max(connues, default=1) * 1.08)
                           if not maximum or max(connues, default=0) > maximum else 0)
        self.update()

    def choisir(self, rang):
        self.selection = rang
        self.update()

    def montrer_partie(self, debut, largeur):
        self.vue = debut, largeur
        self.update()

    # ---------- places ----------

    def largeur_des_valeurs(self):
        return max(self.fontMetrics().horizontalAdvance(self.ecrire(self.maximum * k))
                   for k in (0.5, 1)) if self.points else 0

    def cadre(self):
        gauche = 14 + max(courbe.largeur_des_valeurs() for courbe in self.alignees)
        bas = SOUS_LA_COURBE if self.dates else 6
        return QRectF(gauche, 8, max(10, self.width() - gauche - 12), max(10, self.height() - 8 - bas))

    def places(self):
        """Place de chaque point dans toute la durée, de 0 à 1."""
        large = max(1, self.cadre().width() - 2 * MARGE)
        if self.placees[0] != large:
            self.placees = large, [x / large for x in repartir(
                [p.date.timestamp() for p in self.points], large, self.largeur_date() + 14)]
        return self.placees[1]

    def abscisses(self):
        """Celles de tous les points, y compris hors de la partie montrée."""
        cadre, (debut, largeur) = self.cadre(), self.vue
        large = max(1, cadre.width() - 2 * MARGE)
        return [self.sens(cadre.left() + MARGE + large * (place - debut) / largeur)
                for place in self.places()]

    def x(self, rang):
        return self.abscisses()[rang]

    def visibles(self):
        """Rangs des points qui tombent dans le cadre."""
        cadre = self.cadre()
        gauche, droite = sorted((self.sens(cadre.left()), self.sens(cadre.right())))
        return [i for i, x in enumerate(self.abscisses()) if gauche <= x <= droite]

    def moment(self, place):
        """Date qui correspond à une place, entre deux points."""
        places, dates = self.places(), [p.date for p in self.points]
        for a, b, debut, fin in zip(places, places[1:], dates, dates[1:]):
            if place <= b:
                return debut + (fin - debut) * max(0, (place - a) / max(b - a, 1e-9))
        return dates[-1]

    def place_du(self, moment):
        """L'inverse : la place d'une date."""
        places, dates = self.places(), [p.date for p in self.points]
        for a, b, debut, fin in zip(places, places[1:], dates, dates[1:]):
            if moment <= fin:
                return a + (b - a) * (max(0, (moment - debut) / (fin - debut)) if fin > debut else 0)
        return places[-1]

    def ecart_mini(self):
        """Distance entre les deux points les plus proches."""
        x = self.abscisses()
        return min((abs(b - a) for a, b in zip(x, x[1:])), default=self.width())

    def y(self, valeur):
        cadre = self.cadre()
        return cadre.bottom() - valeur / self.maximum * cadre.height()

    def sens(self, x):
        return self.width() - x if self.layoutDirection() == Qt.RightToLeft else x

    def zone(self, x, y, largeur, hauteur):
        """Rectangle, retourné en arabe."""
        if self.layoutDirection() == Qt.RightToLeft:
            x = self.width() - x - largeur
        return QRectF(x, y, largeur, hauteur)

    def mousePressEvent(self, evenement):
        connus = [i for i, v in enumerate(self.valeurs) if v is not None]
        if connus and self.selection is not None:
            x = self.abscisses()
            self.choisi.emit(min(connus, key=lambda i: abs(x[i] - evenement.x())))
        else:  # quatre courbes : toute la carte réagit
            super().mousePressEvent(evenement)

    # ---------- dates ----------

    def dates_courtes(self, montres=None):
        """L'année n'est écrite que si elle change ; l'heure, si tous les points montrés datent du
        même jour."""
        montres = montres or range(len(self.points))
        if len(montres) > 1 and len({self.points[i].date.date() for i in montres}) == 1:
            return [lisible(self.langue, p.date.strftime("%H:%M")) for p in self.points]
        format_ = "%d/%m" if len({p.date.year for p in self.points}) == 1 else "%d/%m/%y"
        return [lisible(self.langue, p.date.strftime(format_)) for p in self.points]

    def largeur_date(self):
        return max(map(self.fontMetrics().horizontalAdvance, self.dates_courtes()), default=0)

    def reperes(self):
        """[(x, texte)] : la date de chaque point, sauf celles qui en toucheraient une autre.
        La dernière y est toujours."""
        montres, x = self.visibles(), self.abscisses()
        gardes, place, textes = [], self.largeur_date() + 10, self.dates_courtes(montres)
        for i in reversed(montres):
            if not gardes or (abs(x[i] - gardes[-1][0]) >= place and textes[i] != gardes[-1][1]):
                gardes.append((x[i], textes[i]))
        return gardes

    # ---------- dessin ----------

    def paintEvent(self, _):
        if not self.points:
            return
        peintre = QPainter(self)
        peintre.setRenderHint(QPainter.Antialiasing)
        cadre, bas_du_texte = self.cadre(), Qt.AlignVCenter | Qt.TextDontClip
        discret, grille = (QColor(self.couleurs[c]) for c in ("discret", "grille"))
        # petit écran : moins de graduations, pour que leurs valeurs ne se touchent pas
        nombre = self.graduations if cadre.height() >= 18 * self.graduations else 2
        for n in range(nombre + 1):
            valeur = self.maximum * n / nombre
            hauteur = round(self.y(valeur)) + 0.5
            peintre.setPen(QPen(grille, 1))
            peintre.drawLine(QPointF(self.sens(cadre.left()), hauteur),
                             QPointF(self.sens(cadre.right()), hauteur))
            peintre.setPen(discret)
            fin = Qt.AlignLeft if self.layoutDirection() == Qt.RightToLeft else Qt.AlignRight
            peintre.drawText(self.zone(0, hauteur - 8, cadre.left() - 7, 16),
                             fin | Qt.AlignAbsolute | bas_du_texte, self.ecrire(valeur))
        if self.dates:
            for x, texte in self.reperes():
                largeur = self.fontMetrics().horizontalAdvance(texte) + 2
                x = min(max(x, largeur / 2), self.width() - largeur / 2)
                peintre.drawText(QRectF(x - largeur / 2, cadre.bottom() + 4, largeur, 15),
                                 Qt.AlignCenter | Qt.TextDontClip, texte)
        # ce qui dépasse de la période montrée s'arrête au bord
        peintre.setClipRect(QRectF(self.sens(cadre.left()), 0, self.sens(cadre.right())
                                   - self.sens(cadre.left()), self.height()).normalized())
        self.dessiner_references(peintre, cadre, discret)
        if self.selection is not None:
            x = self.x(self.selection)
            peintre.setPen(QPen(discret, 1))
            peintre.drawLine(QPointF(x, cadre.top()), QPointF(x, cadre.bottom()))
        self.dessiner_valeurs(peintre)

    def dessiner_references(self, peintre, cadre, discret):
        pointilles = QPen(discret, 1.5)
        pointilles.setDashPattern([4, 3])
        traits = [(0, len(self.points), self.limite)] if self.limite else self.periodes
        for debut, fin, valeur in traits:
            gauche = self.sens(cadre.left())
            if debut:  # matériel remplacé : trait plein entre les deux époques
                gauche = (self.x(debut - 1) + self.x(debut)) / 2
                peintre.setPen(QPen(discret, 1))
                peintre.drawLine(QPointF(gauche, cadre.top()), QPointF(gauche, cadre.bottom()))
            if not valeur:
                continue
            derniere = fin == len(self.points)
            droite = (self.sens(cadre.right()) if derniere else
                      (self.x(fin - 1) + self.x(fin)) / 2)
            peintre.setPen(pointilles)
            peintre.drawLine(QPointF(gauche, self.y(valeur)), QPointF(droite, self.y(valeur)))

    def dessiner_valeurs(self, peintre):
        trait = QColor(self.couleurs["discret" if self.discrete else "info"])
        cadre, x = self.cadre(), self.abscisses()
        y = [None if v is None else cadre.bottom() - v / self.maximum * cadre.height()
             for v in self.valeurs]
        bornes = [(debut, fin) for debut, fin, _ in self.periodes] or [(0, len(self.points))]
        for debut, fin in bornes:
            suite = [QPointF(x[i], y[i]) for i in range(debut, fin) if y[i] is not None]
            peintre.setPen(QPen(trait, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            peintre.drawPolyline(QPolygonF(suite))
        rayon = 3.6 if self.graduations == 2 else 4.5
        # points nombreux : plus petits, le trait reste visible
        rayon = max(1.5, min(rayon, self.ecart_mini() / 4))
        for i, (point, valeur) in enumerate(zip(self.points, self.valeurs)):
            if valeur is None:
                continue
            couleur = (QColor(self.couleurs["discret"]) if point.a_part
                       else QColor(self.couleurs["alerte"]) if self.basses and self.basses[i]
                       else trait)
            r = rayon + 2 * (i == self.selection)
            centre = QPointF(x[i], y[i])
            peintre.setPen(Qt.NoPen)
            peintre.setBrush(QColor(self.couleurs["zone"]))
            bord = min(2, r / 2)
            peintre.drawEllipse(centre, r + bord, r + bord)
            dessiner_point(peintre, centre, r, couleur, point.windows)


def dessiner_point(peintre, centre, rayon, couleur, vide):
    """Plein : mesure faite avec l'application. Vide : retrouvée dans Windows."""
    if vide:
        peintre.setPen(QPen(couleur, 1.7))
        peintre.setBrush(Qt.NoBrush)
        rayon -= 0.8
    else:
        peintre.setPen(Qt.NoPen)
        peintre.setBrush(couleur)
    peintre.drawEllipse(centre, rayon, rayon)


class Carte(QFrame):
    """Cadre arrondi ; cliquable quand il contient l'une des quatre courbes."""
    ouverte = pyqtSignal()

    def __init__(self, disposition, cliquable=False):
        super().__init__()
        self.setObjectName("carte")
        self.setLayout(disposition)
        disposition.setContentsMargins(12, 8, 8, 6)
        disposition.setSpacing(2)
        self.cliquable = cliquable
        if cliquable:
            self.setCursor(Qt.PointingHandCursor)
            self.setFocusPolicy(Qt.TabFocus)

    def designer(self, oui):
        if self.cliquable:
            self.setProperty("survol", oui)
            self.style().unpolish(self)
            self.style().polish(self)

    def enterEvent(self, evenement):
        self.designer(True)
        super().enterEvent(evenement)

    def leaveEvent(self, evenement):
        self.designer(self.hasFocus())
        super().leaveEvent(evenement)

    def focusInEvent(self, evenement):
        self.designer(True)
        super().focusInEvent(evenement)

    def focusOutEvent(self, evenement):
        self.designer(False)
        super().focusOutEvent(evenement)

    def mousePressEvent(self, evenement):
        if self.cliquable and evenement.button() == Qt.LeftButton:
            self.ouverte.emit()

    def keyPressEvent(self, evenement):
        if self.cliquable and evenement.key() == Qt.Key_Space:
            self.ouverte.emit()
        else:
            super().keyPressEvent(evenement)  # Entrée reste au bouton « Fermer »


class FenetreHistorique(QDialog):
    """« Nouvelle mesure » accepte la fenêtre ; la mesure est lancée par la fenêtre principale."""

    def __init__(self, parent, langue, couleurs):
        super().__init__(parent)
        self.langue = langue
        self.couleurs = {**couleurs, "grille": perso.melange(couleurs["bord"], couleurs["zone"], 0.55)}
        self.cle, self.rang, self.jours = "seq", 0, None
        self.vus = []  # points de la courbe agrandie
        self.palier, self.debut_vu = 0, 0  # appuis sur « + », et début de la partie montrée
        self.setWindowTitle(self.dire("titre"))
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        affichage.dimensionner(self, 940, 640)
        disposition = QVBoxLayout(self)
        disposition.setSpacing(8)
        haut = QHBoxLayout()
        self.conclusion = QVBoxLayout()
        self.conclusion.setSpacing(3)
        haut.addLayout(self.conclusion, 1)
        self.periode = QPushButton()
        self.periode.setAutoDefault(False)
        haut.addWidget(self.periode, 0, Qt.AlignTop)
        disposition.addLayout(haut)
        self.pages = QStackedWidget()
        for page in (self.page_courbes(), self.page_detail(), self.page_liste()):
            self.pages.addWidget(page)
        disposition.addWidget(self.pages, 1)
        disposition.addStretch()  # garde les textes en haut quand il n'y a rien à tracer
        disposition.addLayout(self.rangee_du_bas())
        for bouton in self.findChildren(QAbstractButton):
            bouton.installEventFilter(self)  # sinon les flèches y passent d'un bouton à l'autre
        self.charger()

    def dire(self, cle, **valeurs):
        return t(self.langue, "hist_" + cle, **valeurs)

    # ---------- construction ----------

    def page_courbes(self):
        page, self.cartes = QWidget(), {}
        disposition, grille = QVBoxLayout(page), QGridLayout()
        disposition.setContentsMargins(0, 0, 0, 0)
        grille.setSpacing(8)
        for i, cle in enumerate(SERIES):
            contenu, entete = QVBoxLayout(), QGridLayout()
            entete.setHorizontalSpacing(8)
            entete.setVerticalSpacing(1)
            entete.setColumnStretch(0, 1)
            valeur, etat = etiquette(style="font-weight:bold; font-size:10pt;"), etiquette()
            entete.addWidget(etiquette(self.nom(cle), "font-weight:bold;"), 0, 0)
            entete.addWidget(valeur, 0, 1, Qt.AlignRight)
            # sur deux lignes si la langue est longue, plutôt que coupé
            entete.addWidget(etiquette(self.dire("d_" + cle), nom="discret", renvoi=True), 1, 0)
            entete.addWidget(etat, 1, 1, Qt.AlignRight | Qt.AlignTop)
            courbe = Courbe(self.langue, self.couleurs, 70)
            contenu.addLayout(entete)
            contenu.addWidget(courbe, 1)
            carte = Carte(contenu, cliquable=True)
            carte.setToolTip(self.dire("agrandir"))
            carte.setAccessibleName(self.nom(cle))
            carte.ouverte.connect(lambda c=cle: self.agrandir(c))
            grille.addWidget(carte, i // 2, i % 2)
            grille.setColumnStretch(i % 2, 1)
            self.cartes[cle] = valeur, etat, courbe
        disposition.addLayout(grille, 1)
        disposition.addLayout(self.legende())
        return page

    def legende(self):
        ligne, self.legendes = QHBoxLayout(), {}
        ligne.setSpacing(6)
        for genre, cle in (("plein", "app"), ("vide", "windows"), ("trait", "legende")):
            signe, texte = QLabel(), etiquette(self.dire(cle), nom="discret")
            signe.setPixmap(self.signe(genre))
            ligne.addWidget(signe)
            ligne.addWidget(texte)
            ligne.addSpacing(14)
            self.legendes[genre] = signe, texte
        ligne.addStretch()
        return ligne

    def signe(self, genre):
        """Image de la légende : point plein, point vide ou trait de la référence."""
        largeur = 26 if genre == "trait" else 12
        image = affichage.image_nette(largeur, 12)
        image.fill(Qt.transparent)
        peintre = QPainter(image)
        peintre.setRenderHint(QPainter.Antialiasing)
        if genre == "trait":
            pointilles = QPen(QColor(self.couleurs["discret"]), 1.5)
            pointilles.setDashPattern([4, 3])
            peintre.setPen(pointilles)
            peintre.drawLine(QPointF(0, 6), QPointF(largeur, 6))
        else:
            dessiner_point(peintre, QPointF(6, 6), 4, QColor(self.couleurs["info"]),
                           genre == "vide")
        peintre.end()
        return image

    def page_detail(self):
        page = QWidget()
        disposition, contenu = QHBoxLayout(page), QVBoxLayout()
        disposition.setContentsMargins(0, 0, 0, 0)
        disposition.setSpacing(8)
        self.titre_detail = etiquette(style="font-weight:bold; font-size:10pt;")
        self.sous_titre = etiquette(nom="discret", renvoi=True)
        self.grande = Courbe(self.langue, self.couleurs, 70, graduations=4)
        # la référence est écrite ici : près des points, elle les gênerait
        entete, self.reference = QHBoxLayout(), (QLabel(), etiquette(nom="discret"))
        self.reference[0].setPixmap(self.signe("trait"))
        entete.setSpacing(6)
        entete.addWidget(self.titre_detail, 1)
        for element in self.reference:
            entete.addWidget(element)
        contenu.addLayout(entete)
        contenu.addWidget(self.sous_titre)
        contenu.addWidget(self.grande, 1)
        gras = "font-weight:bold; padding-top:4px;"
        self.bandes = {}
        for cle, hauteur in (("libre", 58), ("temp", 74)):
            titre = etiquette(self.dire(cle), gras, renvoi=True)
            bande = Courbe(self.langue, self.couleurs, hauteur, dates=cle == "temp", discrete=True)
            bande.setFixedHeight(hauteur)
            contenu.addWidget(titre)
            contenu.addWidget(bande)
            self.bandes[cle] = titre, bande
        self.empilees = [self.grande, *(b for _, b in self.bandes.values())]
        for courbe in self.empilees:
            courbe.alignees = self.empilees
            courbe.choisi.connect(self.choisir)
        contenu.addWidget(self.bande_du_plan())
        disposition.addWidget(Carte(contenu), 1)
        disposition.addWidget(self.panneau())
        return page

    def bande_du_plan(self):
        """Sous la courbe : chaque mesure ou la médiane du jour, et la période montrée."""
        bande = QWidget()
        bande.setObjectName("bande")
        ligne = QHBoxLayout(bande)
        ligne.setContentsMargins(0, 4, 0, 0)
        ligne.setSpacing(4)
        self.chaque = QCheckBox(self.dire("chaque"))
        self.chaque.setToolTip(self.dire("chaque_note"))
        self.chaque.toggled.connect(self.basculer)
        self.dates_du_plan = etiquette(nom="discret")
        self.zoom = QPushButton("−"), QPushButton("+")
        for bouton, cle, sens in zip(self.zoom, ("plan_large", "plan_serre"), (-1, 1)):
            bouton.setObjectName("zoom")
            bouton.setAutoDefault(False)
            bouton.setFocusPolicy(Qt.TabFocus)  # un clic laisse les flèches changer de mesure
            bouton.setToolTip(self.dire(cle))
            bouton.setAccessibleName(self.dire(cle))
            bouton.setAutoRepeat(True)  # rester appuyé continue
            bouton.clicked.connect(lambda _, s=sens: self.zoomer(s))
        ligne.addWidget(self.chaque)
        ligne.addStretch()
        ligne.addWidget(self.dates_du_plan)
        ligne.addSpacing(6)
        for bouton in self.zoom:
            ligne.addWidget(bouton)
        return bande

    def panneau(self):
        """À droite de la courbe agrandie : la mesure choisie."""
        contenu, grille = QVBoxLayout(), QGridLayout()
        self.titre_mesure = etiquette(style="font-weight:bold; font-size:10pt;", renvoi=True)
        self.origine = etiquette(nom="discret", renvoi=True)
        contenu.addWidget(self.titre_mesure)
        contenu.addWidget(self.origine)
        contenu.addSpacing(8)
        grille.setVerticalSpacing(8)
        grille.setHorizontalSpacing(10)
        grille.setColumnStretch(0, 1)
        self.champs = {}
        for i, cle in enumerate(("vitesse", "ecart", "libre", "temp", "usure", "mode", "modele")):
            nom = etiquette(self.dire("c_" + cle), f"color:{self.couleurs['discret']};", renvoi=True)
            valeur = etiquette(renvoi=cle == "modele")
            if cle == "modele":  # un nom de matériel peut être long : sur sa propre ligne
                grille.addWidget(nom, i, 0, 1, 2)
                grille.addWidget(valeur, i + 1, 0, 1, 2)
            else:
                grille.addWidget(nom, i, 0, Qt.AlignTop)
                grille.addWidget(valeur, i, 1, Qt.AlignTop | Qt.AlignRight)
            self.champs[cle] = nom, valeur
        contenu.addLayout(grille)
        contenu.addStretch()
        navigation = QHBoxLayout()
        self.navigation = []
        for cle, pas in (("precedente", -1), ("suivante", 1)):
            bouton = QPushButton(self.dire(cle))
            bouton.setAutoDefault(False)
            bouton.clicked.connect(lambda _, n=pas: self.choisir(self.rang + n))
            navigation.addWidget(bouton, 1)
            self.navigation.append(bouton)
        contenu.addLayout(navigation)
        carte = Carte(contenu)
        contenu.setContentsMargins(12, 8, 12, 10)
        carte.setFixedWidth(270)
        return carte

    def page_liste(self):
        page = QWidget()
        disposition = QVBoxLayout(page)
        disposition.setContentsMargins(0, 0, 0, 0)
        self.liste = QTreeWidget()
        self.liste.setRootIsDecorated(False)
        affichage.defiler_au_doigt(self.liste)
        self.liste.setHeaderLabels(self.dire("colonnes").split("|"))
        for colonne in range(1, 8):
            self.liste.headerItem().setTextAlignment(colonne, Qt.AlignRight | Qt.AlignVCenter)
        disposition.addWidget(self.liste)
        disposition.addWidget(etiquette(self.dire("note"), nom="discret", renvoi=True))
        return page

    def rangee_du_bas(self):
        """Actions à gauche, « Fermer » à droite ; seuls les boutons utiles à la page se voient."""
        ligne, self.boutons = QHBoxLayout(), {}
        for cle, action in (("nouvelle", self.accept), ("voir_liste", lambda: self.aller(2)),
                            ("voir_courbes", lambda: self.aller(0)),
                            ("enregistrer", self.enregistrer), ("effacer", self.effacer),
                            ("fermer", self.reject)):
            if cle == "fermer":
                ligne.addStretch()
            bouton = QPushButton(t(self.langue, cle) if cle == "fermer" else self.dire(cle))
            bouton.setAutoDefault(False)
            bouton.clicked.connect(lambda _, a=action: a())
            ligne.addWidget(bouton)
            self.boutons[cle] = bouton
        self.boutons["fermer"].setObjectName("principal")
        self.boutons["fermer"].setDefault(True)  # Entrée ferme la fenêtre, sans rien lancer
        return ligne

    # ---------- contenu ----------

    def nom(self, cle):
        return self.dire(cle) if cle in ("seq", "alea") else t(self.langue, "perf_" + cle)

    def charger(self):
        self.analyse = historique.Analyse(historique.charger())
        role, titre, suite = historique.conclusion(self.langue, self.analyse)
        while self.conclusion.count():
            self.conclusion.takeAt(0).widget().deleteLater()
        couleur = self.couleurs.get("texte" if role == "info" else role, self.couleurs["texte"])
        self.conclusion.addWidget(etiquette(
            titre, f"font-weight:bold; font-size:10pt; color:{couleur};", renvoi=True))
        for ligne in suite:
            self.conclusion.addWidget(etiquette(ligne, renvoi=True))
        self.preparer_periodes()
        self.choisir_periode(None)
        self.remplir_liste()
        self.aller(0)

    def preparer_periodes(self):
        points = self.analyse.points
        duree = (points[-1].date - points[0].date).days if points else 0
        menu, groupe = QMenu(self), QActionGroup(self)
        for cle, jours in PERIODES:
            if jours is None or jours < duree:
                action = QAction(self.dire("p_" + cle), menu, checkable=True)
                action.setChecked(jours is None)
                action.triggered.connect(lambda _, j=jours: self.choisir_periode(j))
                groupe.addAction(action)
                menu.addAction(action)
        self.periode.setMenu(menu)
        self.choix_periode = len(menu.actions()) > 1

    def choisir_periode(self, jours):
        """Les courbes seulement : la référence est toujours calculée sur tout l'historique."""
        self.jours, points = jours, self.analyse.points
        self.periode.setText(self.dire("p_" + next(c for c, j in PERIODES if j == jours)) + "  ▾")
        limite = points[-1].date - timedelta(days=jours) if points and jours else None
        self.debut = next((i for i, p in enumerate(points) if not limite or p.date >= limite), 0)
        self.points = points[self.debut:]
        self.remplir_courbes()
        if self.points:
            self.agrandir(self.cle, ouvrir=False)

    def detailler(self):
        """Points de la courbe agrandie : un par jour, ou un par mesure. Dans les deux cas, la
        référence et les jours signalés en orange sont ceux des valeurs médianes."""
        cle, serie = self.cle, self.analyse.series[self.cle]
        if not self.chaque.isChecked():
            self.vus = self.points
            self.contenu = {**self.visibles(cle), "ecarts": serie.ecarts[self.debut:]}
            return
        self.vus, bornes = [], [0]
        for jour in self.points:
            for i, m in enumerate(jour.mesures):
                self.vus.append(historique.Point([m], self.analyse.retenues,
                                                 set() if i else jour.changes))
            bornes.append(len(self.vus))
        basses = [basse for jour, basse in zip(self.points, serie.basses[self.debut:])
                  for _ in jour.mesures]
        periodes, ecarts = [], [None] * len(self.vus)
        for debut, fin, reference in self.visibles(cle)["periodes"]:
            periodes.append((bornes[debut], bornes[fin], reference))
            for i in range(bornes[debut], bornes[fin]):
                if reference and not self.vus[i].a_part:
                    ecarts[i] = round(100 * self.vus[i].valeurs[cle] / reference - 100)
        self.contenu = {"valeurs": [p.valeurs[cle] for p in self.vus], "periodes": periodes,
                        "basses": basses, "ecarts": ecarts}

    def basculer(self):
        """Une valeur par jour, ou chaque mesure : même jour choisi, même période à peu près."""
        jour, milieu = self.vus[self.rang].date.date(), self.debut_vu + self.largeur_vue() / 2
        milieu, largeur = self.grande.moment(milieu), self.largeur_vue()
        self.detailler()
        self.rang = max(i for i, p in enumerate(self.vus) if p.date.date() == jour)
        self.tracer()
        pas, paliers = self.paliers()
        self.palier = min(paliers, round(-math.log(largeur) / math.log(pas))) if paliers else 0
        self.cadrer(self.grande.place_du(milieu) - self.largeur_vue() / 2)
        self.choisir(self.rang)

    def paliers(self):
        """(agrandissement à chaque appui, nombre d'appuis) : toujours le même agrandissement,
        jusqu'à ne garder qu'environ PLAN_MINI points."""
        maximum = (len(self.vus) - 1) / (PLAN_MINI - 1)
        if maximum <= 1:
            return PAS, 0
        nombre = max(1, round(math.log(maximum) / math.log(PAS)))
        return maximum ** (1 / nombre), nombre

    def largeur_vue(self):
        """Partie montrée de toute la durée, de 0 à 1."""
        return self.paliers()[0] ** -self.palier

    def zoomer(self, sens):
        """La mesure choisie reste à sa place, le reste s'écarte ou se resserre autour d'elle."""
        place, avant = self.grande.places()[self.rang], self.largeur_vue()
        self.palier = max(0, min(self.palier + sens, self.paliers()[1]))
        self.cadrer(place - (place - self.debut_vu) * self.largeur_vue() / avant)

    def cadrer(self, debut):
        largeur = self.largeur_vue()
        self.debut_vu = max(0, min(debut, 1 - largeur))
        for courbe in self.empilees:
            courbe.montrer_partie(self.debut_vu, largeur)
        dates = dict.fromkeys(historique.date(self.langue, self.grande.moment(place))
                              for place in (self.debut_vu, self.debut_vu + largeur))
        # en arabe, la première date à droite, comme sur la courbe
        self.dates_du_plan.setText(("\u200f – \u200f" if self.langue == "ar" else " – ").join(dates))
        nombre = self.paliers()[1]
        for element in (self.dates_du_plan, *self.zoom):
            element.setVisible(nombre > 0)
        for bouton, possible in zip(self.zoom, (self.palier > 0, self.palier < nombre)):
            bouton.setEnabled(possible)

    def visibles(self, cle):
        """Valeurs, périodes et mesures basses de la série, limitées aux points montrés."""
        serie, debut = self.analyse.series[cle], self.debut
        periodes = [(max(0, d - debut), f - debut, r) for d, f, r in serie.periodes if f > debut]
        return {"valeurs": [p.valeurs[cle] for p in self.points], "periodes": periodes,
                "basses": serie.basses[debut:]}

    def remplir_courbes(self):
        for cle, (valeur, etat, courbe) in self.cartes.items():
            if not self.points:
                continue
            serie, dernier = self.analyse.series[cle], self.points[-1]
            valeur.setText(debit(self.langue, dernier.valeurs[cle]))
            texte, alerte = self.etat(serie, dernier.a_part)
            etat.setText(texte)
            etat.setStyleSheet(f"font-size:8pt; color:{self.couleurs['alerte']}; font-weight:bold;"
                               if alerte else f"font-size:8pt; color:{self.couleurs['discret']};")
            courbe.montrer(self.points, ecrire=lambda v: entier(self.langue, v),
                           **self.visibles(cle))
        for genre, utile in (
                ("plein", any(not p.windows for p in self.points)),
                ("vide", any(p.windows for p in self.points)),
                ("trait", any(s.reference for s in self.analyse.series.values()))):
            for element in self.legendes[genre]:
                element.setVisible(utile)

    def etat(self, serie, a_part):
        if a_part:
            return "🔵 " + self.dire("a_part"), False
        if serie.etat is None:
            return self.dire("en_cours"), False
        icone = {"baisse": "🟠", "a_confirmer": "🔵", "stable": "✅"}[serie.etat]
        texte = (self.dire("stable") if abs(serie.ecart) <= 5 else
                 self.dire("reference_ecart", p=pourcent(self.langue, serie.ecart, signe=True)))
        return f"{icone} {texte}", serie.etat == "baisse"

    def agrandir(self, cle, ouvrir=True):
        """Une seule courbe, avec les informations de la mesure choisie."""
        self.cle = cle
        serie, unite = self.analyse.series[cle], t(self.langue, "perf_debit", v="").strip()
        self.titre_detail.setText(self.nom(cle))
        self.sous_titre.setText(f"{self.dire('d_' + cle)} ({unite})")
        for element in self.reference:
            element.setVisible(bool(serie.reference))
        if serie.reference:
            self.reference[1].setText(self.dire("reference", v=debit(self.langue, serie.reference)))
        for nom, champ in self.champs.items():
            for element in champ:
                element.setVisible(cle in ("seq", "alea") or nom not in ("libre", "temp", "usure"))
        self.chaque.setVisible(any(len(p.mesures) > 1 for p in self.analyse.points))
        self.detailler()
        self.rang, self.palier = len(self.vus) - 1, 0
        self.tracer()
        self.cadrer(0)
        self.choisir(self.rang)
        if ouvrir:
            self.aller(1)

    def tracer(self):
        """La courbe agrandie, et celles du disque."""
        self.grande.montrer(self.vus, self.contenu["valeurs"], lambda v: entier(self.langue, v),
                            self.contenu["periodes"], self.contenu["basses"])
        limites = [m["limite"] for p in self.points for m in p.mesures if m.get("limite")]
        for nom, (titre, bande) in self.bandes.items():
            valeurs = [p.detail(nom) for p in self.vus]
            utile = self.cle in ("seq", "alea") and any(v is not None for v in valeurs)
            titre.setVisible(utile)
            bande.setVisible(utile)
            limite = limites[-1] if nom == "temp" and limites else None
            if limite:
                titre.setText(self.dire("temp_limite", temp=degres(self.langue, limite)))
            bande.montrer(self.vus, valeurs, (lambda v: degres(self.langue, round(v)))
                          if nom == "temp" else (lambda v: pourcent(self.langue, round(v))),
                          maximum=100, limite=limite)

    def choisir(self, rang):
        """Mesure de la courbe agrandie ; la période montrée la suit si elle en sort."""
        if not 0 <= rang < len(self.vus):
            return
        self.rang, point = rang, self.vus[rang]
        for courbe in self.empilees:
            courbe.choisir(rang)
        place, largeur = self.grande.places()[rang], self.largeur_vue()
        if place < self.debut_vu:
            self.cadrer(place - largeur / 10)
        elif place > self.debut_vu + largeur:
            self.cadrer(place - largeur * 9 / 10)
        for bouton, possible in zip(self.navigation, (rang > 0, rang < len(self.vus) - 1)):
            bouton.setEnabled(possible)
        self.titre_mesure.setText(self.dire("mesure_du", date=historique.date(
            self.langue, point.date, heure=self.chaque.isChecked())))
        origine = self.dire("windows" if point.windows else "app")
        if len(point.comptees) > 1:
            origine += "\n" + self.dire("du_jour", n=len(point.comptees))
        self.origine.setText(origine)
        libre, temp, usure, mode = (point.detail(c) for c in ("libre", "temp", "usure", "mode"))
        composant = {"cpu": "cpu", "ram": "ram"}.get(self.cle, "disque")
        modele = point.materiel(composant)
        if modele and composant == "ram":
            modele = memoire(self.langue, modele)
        ecart = self.contenu["ecarts"][rang]
        ecart = "—" if ecart is None else pourcent(self.langue, ecart, signe=True)
        orange, bleu = self.couleurs["alerte"], self.couleurs["info"]
        self.champs["modele"][0].setText(t(self.langue, historique.NOMS_MATERIEL[composant]))
        for cle, texte, couleur in (
                ("vitesse", debit(self.langue, point.valeurs[self.cle]), ""),
                ("ecart", self.dire("a_part") if point.a_part else ecart,
                 bleu if point.a_part else orange if self.contenu["basses"][rang] else ""),
                ("libre", "—" if libre is None else pourcent(self.langue, libre),
                 orange if libre is not None and historique.niveau_espace(libre) else ""),
                ("temp", "—" if temp is None else degres(self.langue, temp), ""),
                ("usure", "—" if usure is None else pourcent(self.langue, usure), ""),
                ("mode", self.dire("m_" + mode) if mode else "—",
                 bleu if mode == "economie" else ""),
                ("modele", lisible(self.langue, modele) if modele else "—", "")):
            valeur = self.champs[cle][1]
            valeur.setText(texte)
            valeur.setStyleSheet("font-weight:bold;" + (f"color:{couleur};" if couleur else ""))

    def lignes(self):
        """[(mesure, vitesses en dessous de leur référence)], la plus récente d'abord."""
        basses = {}
        for cle, serie in self.analyse.series.items():
            for debut, fin, reference in serie.periodes:
                for point in self.analyse.points[debut:fin]:
                    for m in point.mesures:
                        if reference and not point.a_part and serie._basse(m[cle], reference):
                            basses.setdefault(id(m), set()).add(cle)
        return [(m, basses.get(id(m), set())) for m in reversed(self.analyse.mesures)]

    def remplir_liste(self):
        self.liste.clear()
        self.liste.ensurePolished()  # sinon la hauteur des lignes ignore la feuille de style
        for m, basses in self.lignes():
            libre, temp, usure, mode = (m.get(c) for c in ("libre", "temp", "usure", "mode"))
            ligne = QTreeWidgetItem([
                historique.date(self.langue, historique.quand(m), heure=True),
                *(debit(self.langue, m[c]) for c in SERIES),
                "—" if libre is None else pourcent(self.langue, libre),
                "—" if temp is None else degres(self.langue, temp),
                "—" if usure is None else pourcent(self.langue, usure),
                self.dire("m_" + mode) if mode else "—",
                self.dire("s_" + m["source"])])
            for colonne in range(1, 8):
                ligne.setTextAlignment(colonne, Qt.AlignRight | Qt.AlignVCenter)
            for cle in basses:
                ligne.setForeground(1 + SERIES.index(cle), QColor(self.couleurs["alerte"]))
            self.liste.addTopLevelItem(ligne)
        for colonne in range(self.liste.columnCount()):
            self.liste.resizeColumnToContents(colonne)

    def aller(self, page):
        self.pages.setCurrentIndex(page)
        rempli = bool(self.analyse.mesures)
        self.pages.setVisible(rempli)
        self.layout().setStretch(2, not rempli)
        self.periode.setVisible(self.choix_periode and page != 2)
        for cle, visible in (("nouvelle", page == 0), ("voir_liste", page == 0 and rempli),
                             ("voir_courbes", page != 0), ("enregistrer", page == 2),
                             ("effacer", page == 2)):
            self.boutons[cle].setVisible(visible)

    def fleches(self, evenement):
        """Flèches gauche et droite : mesure précédente ou suivante, dans le sens de l'écran."""
        pas = {Qt.Key_Left: -1, Qt.Key_Right: 1}.get(evenement.key())
        if not pas or self.pages.currentIndex() != 1:
            return False
        self.choisir(self.rang + (-pas if self.layoutDirection() == Qt.RightToLeft else pas))
        return True

    def eventFilter(self, objet, evenement):
        return evenement.type() == QEvent.KeyPress and self.fleches(evenement)

    def keyPressEvent(self, evenement):
        if not self.fleches(evenement):
            super().keyPressEvent(evenement)

    # ---------- actions ----------

    def enregistrer(self):
        nom = f"performances_{datetime.now():%Y-%m-%d}.csv"
        chemin, _ = QFileDialog.getSaveFileName(self, "", nom, "CSV (*.csv)")
        if not chemin:
            return
        try:
            with open(chemin, "w", encoding="utf-8-sig", newline="") as fichier:
                # séparateur attendu par les tableurs de chaque pays
                ecrivain = csv.writer(fichier, delimiter=";" if self.langue in VIRGULE else ",")
                unite = t(self.langue, "perf_debit", v="").strip()
                ecrivain.writerow(f"{titre} ({unite})" if 1 <= i <= len(SERIES) else titre
                                  for i, titre in enumerate(self.dire("colonnes").split("|")))
                for m, _ in self.lignes():
                    ecrivain.writerow([
                        f"{historique.quand(m):%Y-%m-%d %H:%M}", *(round(m[c]) for c in SERIES),
                        *("" if m.get(c) is None else m[c] for c in ("libre", "temp", "usure")),
                        self.dire("m_" + m["mode"]) if m.get("mode") else "",
                        self.dire("s_" + m["source"])])
        except OSError as e:
            QMessageBox.warning(self, self.windowTitle(), t(self.langue, "erreur_fichier", e=e))

    def effacer(self):
        if not oui_non(self, self.windowTitle(), self.dire("confirmer"), self.langue,
                       detail=self.dire("confirmer_detail")):
            return
        try:
            historique.effacer()
        except OSError as e:
            erreurs.noter(f"Effacement de l'historique : {e!r}")
            QMessageBox.warning(self, self.windowTitle(), "\n".join(
                [t(self.langue, "operation_non")] + erreurs.suite(self.langue, e)))
        self.charger()
