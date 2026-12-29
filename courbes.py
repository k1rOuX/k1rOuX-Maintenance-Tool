"""Fenêtre « Historique des performances » : quatre courbes, l'une d'elles agrandie, ou la liste."""
import csv
import math
from datetime import datetime, timedelta

from PyQt5.QtCore import QLocale, QPointF, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import (
    QAction, QActionGroup, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu,
    QMessageBox, QPushButton, QStackedWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import affichage
import erreurs
import historique
import perso
from historique import SERIES, debit, pourcent
from langues import VIRGULE, entier, lisible, t
from questions import oui_non

PERIODES = (("tout", None), ("an", 365), ("trimestre", 91))  # en jours
MOIS_ANNEE = {"ja": "{a}年{m}月", "zh": "{a}年{m}月", "ko": "{a}년 {m}월"}
SOUS_LA_COURBE = 20  # place des dates


def graduation(valeur):
    """Nombre rond, égal ou un peu supérieur : le haut de l'axe."""
    if valeur <= 0:
        return 1
    ordre = 10 ** math.floor(math.log10(valeur))
    return next(k * ordre for k in (1, 1.5, 2, 3, 4, 5, 6, 8, 10) if k * ordre >= valeur)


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
        self.alignees = [self]  # courbes affichées l'une sous l'autre, aux mêmes dates
        self.setMinimumHeight(hauteur)

    def montrer(self, points, valeurs, ecrire, periodes=(), basses=(), maximum=None, limite=None,
                note=""):
        """valeurs : une par point, None si elle est inconnue. periodes : (début, fin, référence).
        limite : trait en pointillés. note : écrite au-dessus de la dernière référence."""
        self.points, self.valeurs, self.ecrire = points, valeurs, ecrire
        self.periodes, self.basses, self.limite, self.note = periodes, basses, limite, note
        connues = [v for v in [*valeurs, limite, *(r for _, _, r in periodes)] if v]
        self.maximum = max(maximum or 0, graduation(max(connues, default=1) * 1.08)
                           if not maximum or max(connues, default=0) > maximum else 0)
        self.update()

    def choisir(self, rang):
        self.selection = rang
        self.update()

    # ---------- places ----------

    def largeur_des_valeurs(self):
        return max(self.fontMetrics().horizontalAdvance(self.ecrire(self.maximum * k))
                   for k in (0.5, 1)) if self.points else 0

    def cadre(self):
        gauche = 14 + max(courbe.largeur_des_valeurs() for courbe in self.alignees)
        bas = SOUS_LA_COURBE if self.dates else 6
        return QRectF(gauche, 8, max(10, self.width() - gauche - 12), max(10, self.height() - 8 - bas))

    def x(self, moment):
        cadre = self.cadre()
        debut, fin = self.points[0].date.timestamp(), self.points[-1].date.timestamp()
        part = (moment.timestamp() - debut) / (fin - debut) if fin > debut else 0.5
        return self.sens(cadre.left() + 8 + part * (cadre.width() - 16))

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
            self.choisi.emit(min(connus, key=lambda i: abs(self.x(self.points[i].date)
                                                           - evenement.x())))
        else:  # quatre courbes : toute la carte réagit
            super().mousePressEvent(evenement)

    # ---------- dates ----------

    def nom_du_mois(self, annee, mois, entier_):
        if entier_ and self.langue in MOIS_ANNEE:
            return MOIS_ANNEE[self.langue].format(a=annee, m=mois)
        nom = QLocale(self.langue).standaloneMonthName(mois, QLocale.ShortFormat)
        return f"{nom} {annee}" if entier_ else nom

    def reperes(self):
        """[(x, texte)] : jours ou mois à intervalles réguliers, sans se toucher."""
        debut, fin = self.points[0].date, self.points[-1].date
        if (fin - debut).days <= 62:
            premier = debut.replace(hour=12, minute=0, second=0)
            jours = [premier + timedelta(days=n) for n in range((fin - debut).days + 2)]
            dates, pas = [j for j in jours if j.date() <= fin.date()], (1, 2, 7, 14, 28, 62)

            def nommer(_, moment):
                return lisible(self.langue, f"{moment:%d/%m}")
        else:
            dates, annee, mois = [], debut.year, debut.month
            while datetime(annee, mois, 1) <= fin:
                if datetime(annee, mois, 1) >= debut:
                    dates.append(datetime(annee, mois, 1))
                annee, mois = (annee + 1, 1) if mois == 12 else (annee, mois + 1)
            pas = (1, 2, 3, 6, 12, 24, 60, 120)

            def nommer(rang, moment):
                return self.nom_du_mois(moment.year, moment.month, not rang or moment.month == 1)
        largeur = self.fontMetrics().horizontalAdvance
        for ecart in pas:
            choix = [(self.x(d), nommer(i, d)) for i, d in enumerate(dates[::ecart])]
            if all(abs(b[0] - a[0]) > (largeur(a[1]) + largeur(b[1])) / 2 + 12
                   for a, b in zip(choix, choix[1:])):
                break
        return choix

    # ---------- dessin ----------

    def paintEvent(self, _):
        if not self.points:
            return
        peintre = QPainter(self)
        peintre.setRenderHint(QPainter.Antialiasing)
        cadre, bas_du_texte = self.cadre(), Qt.AlignVCenter | Qt.TextDontClip
        discret, grille = (QColor(self.couleurs[c]) for c in ("discret", "grille"))
        for n in range(self.graduations + 1):
            valeur = self.maximum * n / self.graduations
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
        self.dessiner_references(peintre, cadre, discret)
        if self.selection is not None:
            x = self.x(self.points[self.selection].date)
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
                gauche = (self.x(self.points[debut - 1].date) + self.x(self.points[debut].date)) / 2
                peintre.setPen(QPen(discret, 1))
                peintre.drawLine(QPointF(gauche, cadre.top()), QPointF(gauche, cadre.bottom()))
            if not valeur:
                continue
            derniere = fin == len(self.points)
            droite = (self.sens(cadre.right()) if derniere else
                      (self.x(self.points[fin - 1].date) + self.x(self.points[fin].date)) / 2)
            peintre.setPen(pointilles)
            peintre.drawLine(QPointF(gauche, self.y(valeur)), QPointF(droite, self.y(valeur)))
            if derniere and self.note:
                peintre.setPen(discret)
                largeur = self.fontMetrics().horizontalAdvance(self.note) + 4
                cote = Qt.AlignLeft if self.layoutDirection() == Qt.RightToLeft else Qt.AlignRight
                # sous le trait, ou au-dessus si la courbe y passe
                places = [self.zone(cadre.right() - largeur - 14, self.y(valeur) + ecart, largeur, 16)
                          for ecart in (12, -26)]
                libres = [z for z in places if z.top() >= 0 and not self.traverse(z, debut)]
                peintre.drawText((libres or places)[0], cote | Qt.AlignAbsolute | Qt.AlignVCenter
                                 | Qt.TextDontClip, self.note)

    def traverse(self, zone, debut):
        """La courbe passe-t-elle dans cette zone ? Seulement les mesures à partir de debut."""
        large = zone.adjusted(-4, -4, 4, 4)
        suite = [QPointF(self.x(p.date), self.y(v))
                 for p, v in list(zip(self.points, self.valeurs))[debut:] if v is not None]
        return any(large.contains(a + (b - a) * n / 40)
                   for a, b in zip(suite, suite[1:]) for n in range(41))

    def dessiner_valeurs(self, peintre):
        trait = QColor(self.couleurs["discret" if self.discrete else "info"])
        bornes = [(debut, fin) for debut, fin, _ in self.periodes] or [(0, len(self.points))]
        for debut, fin in bornes:
            suite = [QPointF(self.x(self.points[i].date), self.y(self.valeurs[i]))
                     for i in range(debut, fin) if self.valeurs[i] is not None]
            peintre.setPen(QPen(trait, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            peintre.drawPolyline(QPolygonF(suite))
        rayon = 3.6 if self.graduations == 2 else 4.5
        for i, (point, valeur) in enumerate(zip(self.points, self.valeurs)):
            if valeur is None:
                continue
            couleur = (QColor(self.couleurs["discret"]) if point.a_part
                       else QColor(self.couleurs["alerte"]) if self.basses and self.basses[i]
                       else trait)
            r = rayon + 2 * (i == self.selection)
            centre = QPointF(self.x(point.date), self.y(valeur))
            peintre.setPen(Qt.NoPen)
            peintre.setBrush(QColor(self.couleurs["zone"]))
            peintre.drawEllipse(centre, r + 2, r + 2)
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
            signe, texte = QLabel(), etiquette(self.dire(cle), nom="discret")
            signe.setPixmap(image)
            ligne.addWidget(signe)
            ligne.addWidget(texte)
            ligne.addSpacing(14)
            self.legendes[genre] = signe, texte
        ligne.addStretch()
        return ligne

    def page_detail(self):
        page = QWidget()
        disposition, contenu = QHBoxLayout(page), QVBoxLayout()
        disposition.setContentsMargins(0, 0, 0, 0)
        disposition.setSpacing(8)
        self.titre_detail = etiquette(style="font-weight:bold; font-size:10pt;")
        self.sous_titre = etiquette(nom="discret", renvoi=True)
        self.grande = Courbe(self.langue, self.couleurs, 110, graduations=4)
        contenu.addWidget(self.titre_detail)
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
        courbes = [self.grande, *(b for _, b in self.bandes.values())]
        for courbe in courbes:
            courbe.alignees = courbes
            courbe.choisi.connect(self.choisir)
        disposition.addWidget(Carte(contenu), 1)
        disposition.addWidget(self.panneau())
        return page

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
        reference = (self.dire("reference", v=debit(self.langue, serie.reference))
                     if serie.reference else "")
        self.grande.montrer(self.points, ecrire=lambda v: entier(self.langue, v), note=reference,
                            **self.visibles(cle))
        limites = [m["limite"] for p in self.points for m in p.mesures if m.get("limite")]
        for nom, (titre, bande) in self.bandes.items():
            valeurs = [p.detail(nom) for p in self.points]
            utile = cle in ("seq", "alea") and any(v is not None for v in valeurs)
            titre.setVisible(utile)
            bande.setVisible(utile)
            limite = limites[-1] if nom == "temp" and limites else None
            if limite:
                titre.setText(self.dire("temp_limite", temp=degres(self.langue, limite)))
            bande.montrer(self.points, valeurs, (lambda v: degres(self.langue, round(v)))
                          if nom == "temp" else (lambda v: pourcent(self.langue, round(v))),
                          maximum=100, limite=limite)
        for nom, champ in self.champs.items():
            for element in champ:
                element.setVisible(cle in ("seq", "alea") or nom not in ("libre", "temp", "usure"))
        self.choisir(len(self.points) - 1)
        if ouvrir:
            self.aller(1)

    def choisir(self, rang):
        """Point du graphique, compté à partir du premier montré."""
        if not 0 <= rang < len(self.points):
            return
        self.rang, point = rang, self.points[rang]
        for courbe in (self.grande, *(b for _, b in self.bandes.values())):
            courbe.choisir(rang)
        for bouton, possible in zip(self.navigation, (rang > 0, rang < len(self.points) - 1)):
            bouton.setEnabled(possible)
        self.titre_mesure.setText(self.dire("mesure_du", date=historique.date(self.langue, point.date)))
        origine = self.dire("windows" if point.windows else "app")
        if len(point.comptees) > 1:
            origine += "\n" + self.dire("du_jour", n=len(point.comptees))
        self.origine.setText(origine)
        serie, i = self.analyse.series[self.cle], self.debut + rang
        libre, temp, usure, mode = (point.detail(c) for c in ("libre", "temp", "usure", "mode"))
        composant = {"cpu": "cpu", "ram": "ram"}.get(self.cle, "disque")
        modele = point.materiel(composant)
        if modele and composant == "ram":
            modele = memoire(self.langue, modele)
        ecart = ("—" if serie.ecarts[i] is None
                 else pourcent(self.langue, serie.ecarts[i], signe=True))
        orange, bleu = self.couleurs["alerte"], self.couleurs["info"]
        self.champs["modele"][0].setText(t(self.langue, historique.NOMS_MATERIEL[composant]))
        for cle, texte, couleur in (
                ("vitesse", debit(self.langue, point.valeurs[self.cle]), ""),
                ("ecart", self.dire("a_part") if point.a_part else ecart,
                 bleu if point.a_part else orange if serie.basses[i] else ""),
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

    def keyPressEvent(self, evenement):
        """Flèches gauche et droite : mesure précédente ou suivante, dans le sens de l'écran."""
        pas = {Qt.Key_Left: -1, Qt.Key_Right: 1}.get(evenement.key())
        if pas and self.pages.currentIndex() == 1:
            self.choisir(self.rang + (-pas if self.layoutDirection() == Qt.RightToLeft else pas))
        else:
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
