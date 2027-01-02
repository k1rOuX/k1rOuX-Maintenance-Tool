"""
WINDOWS MAINTENANCE - Interface PyQt5
Auteur : k1rOuX
"""
import ctypes
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from html import escape
from ctypes import wintypes
from datetime import datetime

from PyQt5.QtCore import QLocale, QPoint, QObject, QRect, QSize, Qt, QEvent, QSettings, QPointF, QThread, QTimer, pyqtSignal, QLibraryInfo, QTranslator
from PyQt5.QtGui import QBrush, QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QPolygonF, QTextCursor, QTextFormat, QValidator
from PyQt5.QtWidgets import (
    QAction, QActionGroup, QApplication, QFileDialog, QHBoxLayout, QMenu, QLabel, QMainWindow, QMessageBox, QScrollArea, QDialog, QDialogButtonBox, QCheckBox, QRadioButton, QButtonGroup, QSpinBox, QGridLayout, QListWidget, QListWidgetItem,
    QPushButton, QToolTip, QVBoxLayout, QWidget,
)

try:  # progression dans la barre des tâches, absente de certaines installations
    from PyQt5.QtWinExtras import QWinTaskbarButton
except ImportError:
    QWinTaskbarButton = None

from core import (OPERATIONS, OUTILS, CoreMaintenance, est_admin, batterie_presente, nom_affiche,
                  taille_lisible, protection_desactivee, lire_corbeille)
import affichage
import clair_obscur
import erreurs
import extras
import icones
import reglages
import parcours
import perso
import serveurs_dns
import systeme
from diagnostic import NAVIGATEURS, redemarrage_en_attente
import tableau
import suivi_maj
import tailles
from barre_segmentee import BarreSegments
from courbes import FenetreHistorique
import demarrage
from demarrage import FenetreDemarrage
from orphelins import FenetreOrphelins
import maj
import mensuelle
import redirections
import securite
from notification import LogoAnime, Notification
from memoire import TESTS
from performances import PARTS
from version import VERSION
from langues import ARABE, entier, ligne_arabe, lisible, nombre, t
from questions import oui_non

THEMES = {  # fond, surfaces, texte, texte discret, bordures, accent, barre
    "clair": ("#f3f4f6", "#ffffff", "#1f2328", "#68707d", "#d0d4da", "#1976D2", "#43a047"),
    "sombre": ("#1e1e1e", "#2b2b2b", "#e6e6e6", "#9a9a9a", "#444444", "#1976D2", "#2a732e"),
    "laiton": ("#1f1912", "#2c231a", "#eadfc8", "#b3a284", "#6b5434", "#8a5a1e", "#7a5a24"),
    "phosphore": ("#07100a", "#0d1a11", "#c8f7d4", "#7fb891", "#1f4a2c", "#1b7f3b", "#1b6e35"),
    "ocean": ("#0f1c2b", "#16283c", "#dceaf7", "#93acc4", "#2c4a68", "#0b7285", "#0b6374"),
    "violet": ("#1c1a29", "#272438", "#ebe7f7", "#aaa3c4", "#474064", "#6d4bc3", "#5b3fa6"),
    "sepia": ("#efe6d5", "#faf4e8", "#3b2f22", "#75634d", "#cdbb9c", "#8b4513", "#d9a866"),
    "cx": ("#111428", "#1c1f3b", "#eef0ff", "#a3a9d0", "#453a7a", "#7b2cb5", "#6a179f"),
    clair_obscur.NOM: ("#0d0f14", "#171a21", "#f0ead9", "#a8a391", "#9a7733", "#5f1c28", "#7a1a29"),
}
# entrée « Personnalisé », remplacée au démarrage par les couleurs enregistrées
THEMES["perso"] = THEMES["sombre"]
GROUPES = (("grp_nettoyage", ("clean", "bin", "space", "winsxs")),
           ("grp_logiciels", ("updates", "startup", "orphans")),
           ("grp_reseau", ("net", "dnstool", "dns")),
           ("grp_diag", ("disks", "events", "drivers", "perf", "memory")
            # la tuile n'existe que sur un PC qui a une batterie
            + (("battery",) if batterie_presente() else ()) + ("info",)),
           ("grp_reparation", ("chkdsk", "dism", "sfc")))


class Roue(QWidget):
    """Logo de l'application : la roue dentée tourne, le « k1 » reste fixe.
    Animée seulement lorsqu'elle est visible. Coordonnées sur un carré de 496."""
    touche = pyqtSignal()

    TAILLE = 32
    CENTRE = (248, 244)
    DENTS = 16
    K = ((122, 148), (166, 148), (166, 265), (216, 208), (271, 208), (208, 274),
         (276, 340), (221, 340), (178, 293), (166, 307), (166, 340), (122, 340))
    UN = ((298, 185), (346, 148), (373, 148), (373, 340), (329, 340), (329, 204),
          (298, 227))
    COULEURS = {"roue": ("#86e4ea", "#8f9be0", "#7b3fb5"), "contour": "#241b3d",
                "disque": "#111428", "reflet": "#c4c4cc", "k": "#ffffff", "un": "#7fffe8"}

    def __init__(self):
        super().__init__()
        self.couleurs = self.COULEURS
        self.setFixedSize(self.TAILLE, self.TAILLE)
        self.angle = 0
        self.rotation = QTimer(self)
        self.rotation.timeout.connect(self.tourner)

    def tourner(self):
        self.angle = (self.angle + 4) % 360
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.pos()):
            self.touche.emit()

    def showEvent(self, event):
        self.rotation.start(30)
        super().showEvent(event)

    def hideEvent(self, event):
        self.rotation.stop()
        super().hideEvent(event)

    @classmethod
    def contour(cls, angle):
        """Points de la roue dentée, tournée de l'angle donné (en degrés)."""
        x, y = cls.CENTRE
        points = []
        for dent in range(cls.DENTS):
            axe = angle - 81.6 + dent * 360 / cls.DENTS
            for ecart, rayon in ((-9.5, 205), (-5.5, 238), (5.5, 238), (9.5, 205)):
                a = math.radians(axe + ecart)
                points.append((x + rayon * math.cos(a), y + rayon * math.sin(a)))
        return points

    def paintEvent(self, event):
        peintre = QPainter(self)
        peintre.scale(self.TAILLE / 496, self.TAILLE / 496)
        self.dessiner(peintre, self.angle, self.couleurs)

    @classmethod
    def dessiner(cls, peintre, angle, couleurs):
        def polygone(points):
            return QPolygonF([QPointF(*p) for p in points])

        peintre.setRenderHint(QPainter.Antialiasing)
        # le dégradé reste fixe : seules les dents tournent
        degrade = QLinearGradient(80, 80, 420, 420)
        for position, couleur in zip((0, 0.5, 1), couleurs["roue"]):
            degrade.setColorAt(position, QColor(couleur))
        peintre.setPen(QPen(QColor(couleurs["contour"]), 8))
        peintre.setBrush(QBrush(degrade))
        peintre.drawPolygon(polygone(cls.contour(angle)))
        centre = QPointF(*cls.CENTRE)
        peintre.setPen(Qt.NoPen)
        for rayon, couleur in ((157, couleurs["contour"]), (142, couleurs["disque"])):
            peintre.setBrush(QColor(couleur))
            peintre.drawEllipse(centre, rayon, rayon)
        reflet = QPainterPath(QPointF(186, 129))
        reflet.quadTo(QPointF(248, 97), QPointF(309, 129))
        peintre.setBrush(Qt.NoBrush)
        peintre.setPen(QPen(QColor(couleurs["reflet"]), 11, Qt.SolidLine, Qt.RoundCap))
        peintre.drawPath(reflet)
        peintre.setPen(Qt.NoPen)
        for couleur, points in ((couleurs["k"], cls.K), (couleurs["un"], cls.UN)):
            peintre.setBrush(QColor(couleur))
            peintre.drawPolygon(polygone(points))

    @classmethod
    def grand(cls, cote, couleurs):
        """Le logo entier dans d'autres couleurs, avec les points qui suivent la roue."""
        image = affichage.image_nette(cote, cote)
        image.fill(Qt.transparent)
        peintre = QPainter(image)
        peintre.setRenderHint(QPainter.Antialiasing)
        peintre.scale(cote / 512, cote / 512)
        suite = QPainterPath(QPointF(372, 396))
        suite.quadTo(QPointF(462, 412), QPointF(478, 500))
        for couleur, largeur in ((couleurs["contour"], 23), (couleurs["roue"][1], 15)):
            points = QPen(QColor(couleur), largeur, Qt.CustomDashLine, Qt.RoundCap)
            points.setDashPattern([6 / largeur, 24 / largeur])
            peintre.strokePath(suite, points)
        cls.dessiner(peintre, 0, couleurs)
        peintre.end()
        return image


def question_corbeille(langue, delai=2):
    """(clé, valeurs) de la question avant de vider la corbeille : nombre d'éléments et taille.
    Vide, illisible ou trop longue à lire : la question reste posée, sans chiffre."""
    lu = []

    def lire():
        try:
            lu.append(lire_corbeille())
        except (OSError, AttributeError):
            pass

    lecture = threading.Thread(target=lire, daemon=True)
    lecture.start()
    lecture.join(delai)
    nombre_elements, octets = lu[0] if lu and lu[0] else (0, 0)
    if not nombre_elements:
        return "confirmer_bin", {}
    # espace insécable : « 3,20 » et « Go » restent sur la même ligne
    taille = lisible(langue, taille_lisible(octets, langue).replace(" ", "\u00a0"))
    if nombre_elements == 1:
        return "confirmer_bin_un", {"taille": taille}
    return "confirmer_bin_n", {"n": entier(langue, nombre_elements), "taille": taille}


def aligner_textes(*textes):
    """Tous du même côté : Qt place une date ou une taille d'après ses chiffres ou ses lettres
    et, en arabe, elle partirait à l'opposé du nom."""
    cote = Qt.AlignRight if QApplication.layoutDirection() == Qt.RightToLeft else Qt.AlignLeft
    for texte in textes:
        texte.setAlignment(Qt.AlignAbsolute | Qt.AlignVCenter | cote)


class Tuile(QPushButton):
    """Bouton : icône, puis nom et, en petit, dernière exécution ou courte description."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(42)  # au moins 40 : confortable au doigt
        disposition = QHBoxLayout(self)
        disposition.setContentsMargins(10, 3, 10, 3)
        disposition.setSpacing(8)
        self.icone, self.nom, self.date = icones.Icone(), QLabel(), QLabel()
        self.date.setObjectName("discret")
        textes = QVBoxLayout()
        textes.setSpacing(0)
        disposition.addWidget(self.icone)
        disposition.addLayout(textes, 1)
        for label in (self.nom, self.date):
            textes.addWidget(label)
        for label in (self.icone, self.nom, self.date):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)

    def definir(self, cle, nom, date=""):
        self.icone.definir(cle)
        self.nom.setText(nom)
        self.date.setText(date)
        self.date.setVisible(bool(date))
        aligner_textes(self.nom, self.date)


class BoutonReglages(QPushButton):
    """Bouton ⚙, dont la roue est dessinée dans la couleur du thème."""
    def __init__(self):
        super().__init__()
        self.setObjectName("reglages")
        self.setFixedSize(48, BoutonMaintenance.HAUTEUR)

    def paintEvent(self, event):
        super().paintEvent(event)
        peintre = QPainter(self)
        peintre.setRenderHint(QPainter.Antialiasing)
        peintre.translate((self.width() - 20) / 2, (self.height() - 20) / 2)
        icones.engrenage(peintre, self.palette().color(QPalette.ButtonText))


class BoutonMaintenance(QPushButton):
    """« Lancer la maintenance » : l'icône a la taille de celles du panneau, pas celle du texte."""
    HAUTEUR = 40  # confortable au doigt ; la même pour ⚙, à côté

    def __init__(self):
        super().__init__()
        self.setObjectName("principal")
        self.setFixedHeight(self.HAUTEUR)
        self.icone, self.nom = QLabel("🚀"), QLabel()
        self.icone.setObjectName("icone")
        disposition = QHBoxLayout(self)
        disposition.setContentsMargins(6, 0, 6, 0)
        disposition.setSpacing(8)
        disposition.addStretch()
        for label in (self.icone, self.nom):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
            disposition.addWidget(label)
        disposition.addStretch()

    def definir(self, nom):
        self.nom.setText(nom)
        self.setAccessibleName(nom)  # lu par le Narrateur, comme le texte d'un bouton ordinaire


class ChoixEtapes(QPushButton):
    """Ligne sous « Lancer la maintenance » : nombre d'étapes cochées, et leur liste au clic."""

    def __init__(self, menu):
        super().__init__()
        self.setObjectName("etapes")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(40)  # confortable au doigt, malgré un texte d'une seule ligne
        self.compte, self.choisir = QLabel(), QLabel()
        self.compte.setObjectName("discret")
        self.choisir.setObjectName("lien")
        disposition = QHBoxLayout(self)
        disposition.setContentsMargins(0, 0, 0, 4)  # plus près du bouton que de la suite
        disposition.setSpacing(6)
        disposition.addStretch()
        for label in (self.compte, self.choisir):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
            disposition.addWidget(label)
        disposition.addStretch()
        self.setMenu(menu)

    def definir(self, langue, cochees, total):
        cle = {0: "etapes_zero", 1: "etapes_une"}.get(cochees, "etapes_compte")
        self.compte.setText(t(langue, cle, n=cochees, total=total) + "  •")
        self.choisir.setText(t(langue, "etapes_choisir") + " ▾")
        self.setToolTip(t(langue, "etapes"))

    def souligner(self, actif):
        police = self.choisir.font()
        police.setUnderline(actif)
        self.choisir.setFont(police)

    def enterEvent(self, event):
        self.souligner(self.isEnabled())
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.souligner(False)
        super().leaveEvent(event)


class Nombre(QSpinBox):
    """Nombre tapé, ou réglé avec les boutons − et +, faciles à toucher du doigt."""
    PAS = 1

    def __init__(self, valeur, maximum, minimum=1):
        super().__init__()
        self.setRange(minimum, maximum)
        self.setValue(valeur)
        self.setLocale(QLocale.c())  # mêmes chiffres que dans le reste de l'application
        self.setFocusPolicy(Qt.StrongFocus)
        self.setButtonSymbols(QSpinBox.NoButtons)
        self.setAlignment(Qt.AlignCenter)
        self.boutons = [QPushButton(signe) for signe in "−+"]
        for bouton, pas in zip(self.boutons, (self.stepDown, self.stepUp)):
            bouton.setAutoDefault(False)  # la touche Entrée reste au bouton coloré
            bouton.setAutoRepeat(True)
            bouton.setFixedWidth(30)
            bouton.setStyleSheet("padding:4px 0;")
            bouton.clicked.connect(pas)

    def stepBy(self, pas):
        """De PAS en PAS, en passant par ses multiples."""
        avant = self.value()
        self.setValue(((avant // self.PAS + pas) if pas > 0 else -(-avant // self.PAS) + pas)
                      * self.PAS)

    def keyPressEvent(self, evenement):
        # Entrée valide le nombre, sans déclencher aussi le bouton coloré (« Annuler »)
        if evenement.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.interpretText()
            self.selectAll()
        else:
            super().keyPressEvent(evenement)

    def wheelEvent(self, evenement):
        if self.hasFocus():  # sinon la molette changerait la valeur sans qu'on le voie
            super().wheelEvent(evenement)
        else:
            evenement.ignore()


class Minutes(Nombre):
    PAS = 5


class Heure(Nombre):
    """Heure de la journée, en minutes depuis minuit ; « 20 », « 20:30 », « 20h30 » ou « 2030 »."""
    PAS = 30
    SAISIE = re.compile(r"(\d{1,2})(?:[:hH. ]?([0-5]\d))?")

    def __init__(self, valeur):
        super().__init__(valeur, 24 * 60 - 1, 0)

    def stepBy(self, pas):
        """Après 23:30 vient 00:00, et l'inverse."""
        avant = self.value()
        rang = (avant // self.PAS + pas) if pas > 0 else -(-avant // self.PAS) + pas
        self.setValue(rang * self.PAS % (24 * 60))

    def textFromValue(self, valeur):
        return "{:02}:{:02}".format(*divmod(valeur, 60))

    def lue(self, texte):
        """Minutes depuis minuit, ou None si ce n'est pas une heure."""
        trouve = self.SAISIE.fullmatch(texte.strip())
        if not trouve or int(trouve[1]) > 23:
            return None
        return int(trouve[1]) * 60 + int(trouve[2] or 0)

    def valueFromText(self, texte):
        lue = self.lue(texte)
        return self.value() if lue is None else lue

    def validate(self, texte, position):
        if self.lue(texte) is not None:
            return QValidator.Acceptable, texte, position
        possible = re.fullmatch(r"\s*\d{0,2}[:hH. ]?\d{0,2}\s*", texte)
        return QValidator.Intermediate if possible else QValidator.Invalid, texte, position

    def fixup(self, _):
        return self.textFromValue(self.value())  # saisie incomplète : l'heure d'avant revient


class Pastille(QPushButton):
    """Case du tableau de bord : titre et état, cliquable pour (re)lancer l'analyse."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(52)
        self.setCursor(Qt.PointingHandCursor)
        disposition = QHBoxLayout(self)
        disposition.setContentsMargins(10, 4, 8, 4)
        self.point = QLabel("●")
        self.titre, self.valeur = QLabel(), QLabel()
        self.valeur.setObjectName("discret")
        textes = QVBoxLayout()
        textes.setSpacing(0)
        for label in (self.titre, self.valeur):
            label.setWordWrap(True)
            textes.addWidget(label)
        disposition.addWidget(self.point)
        disposition.addLayout(textes, 1)
        for label in (self.point, self.titre, self.valeur):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)

    def definir(self, titre, valeur, couleur):
        self.titre.setText(titre)
        self.valeur.setText(valeur)
        aligner_textes(self.titre, self.valeur)
        self.point.setStyleSheet(f"color:{couleur}; font-size:15pt;")
        self.setStyleSheet(f"QPushButton {{ border:2px solid {couleur}; }}")


# « libellé aligné : valeur » (Informations système, mesure des performances), un symbole devant ou non
LIBELLE = re.compile(r"^\s*(?=\S)(?:.{18}|.{23}|[✅🔵🟠] .{22}): ")
# retrait ou heure, puis symbole, d'une ligne du journal : la suite d'une ligne longue s'y aligne
RETRAIT = re.compile(r"^(?:\u00a0{6}\s*|\[\d\d:\d\d:\d\d\] )(?:[▸⬆💡✅⚠❌🔴🟠🔵•↳]\ufe0f?\s+)?")


COULEURS_JOURNAL = {
    theme: dict(zip(("titre", "ok", "erreur", "alerte"), couleurs))
    for theme, couleurs in {
        "clair": ("#0d47a1", "#2e7d32", "#b71c1c", "#8a4b00"),
        "sombre": ("#64b5f6", "#81c784", "#ef9a9a", "#ffb74d"),
        "laiton": ("#e0b15a", "#a9c77d", "#f09a86", "#f2c14e"),
        "phosphore": ("#4dff88", "#8ee6a4", "#ff9d8a", "#e6e36a"),
        "ocean": ("#5fd0e6", "#86d9a8", "#ff9f9f", "#ffc46b"),
        "violet": ("#bd9bff", "#8fdca0", "#ff9ab0", "#ffc97a"),
        "sepia": ("#7a3b10", "#3f6b1f", "#9e2a1e", "#855300"),
        "cx": ("#5cc4ee", "#8fe6a8", "#ff9ab0", "#ffc97a"),
        clair_obscur.NOM: ("#d9b25f", "#8fce9b", "#ff8f8f", "#f0b45a"),
    }.items()
}


COULEURS_JOURNAL["perso"] = COULEURS_JOURNAL["sombre"]


def palette_journal(theme):
    """Couleurs du thème, plus le bleu réservé aux informations."""
    fond = THEMES.get(theme, THEMES["clair"])[1]
    return {**COULEURS_JOURNAL.get(theme, COULEURS_JOURNAL["clair"]),
            "info": perso.couleur_info(fond)}


def couleurs_fenetre():
    """Toutes les couleurs du thème, pour une fenêtre qui dessine ou écrit en couleur."""
    theme = preferences().value("theme", "clair")
    return {**dict(zip(perso.INTERFACE, THEMES.get(theme, THEMES["clair"]))), **palette_journal(theme)}


def chemin_ressource(nom):
    # _MEIPASS : dossier temporaire de l'exécutable PyInstaller
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nom)


TOUTES = {**OPERATIONS, **OUTILS}
LECTURES = {"info", "disks", "net", "events", "drivers", "battery"}  # sans modification : lancées ensemble
VALIDITE = 3600  # secondes : au-delà, la maintenance relit les disques, erreurs et pilotes
FERMABLES = LECTURES | {"space", "preview", "updates", "dnstool"}  # la fenêtre peut se fermer pendant
LONGUES = {"dism", "sfc", "upgrade", "winsxs", "memory"}  # alerte de fin, comme tout ce qui dépasse 60 s
MAINTENANCE = {"clean", "purge", "bin", "dns", "chkdsk", "dism", "sfc", "winsxs"}
DUREE_MAX = 720  # minutes, pour le test de la mémoire : une nuit
ARRET_IMMEDIAT = (["space"], ["preview"], ["memory"], ["perf"])  # sans attendre la fin
CRITIQUES = {"dism", "sfc", "winsxs"}  # à ne jamais interrompre
SANS_VEILLE = CRITIQUES | {"upgrade", "memory", "perf"}  # la mise en veille couperait l'opération
METHODES = {**TOUTES, "repair": "planifier_chkdsk", "upgrade": "update_all", "delete": "delete_files",
            "preview": "measure_cleanup", "purge": "purge_caches",
            "netfix": "network_fix", "netreset": "network_reset",
            "dnschange": "dns_apply", "dnsrestore": "dns_restore"}


def preferences():
    return QSettings("k1rOuX", "MaintenanceTool")


def clins_d_oeil():
    """Vrai avec le thème « Clair-obscur », le seul qui en a."""
    return preferences().value("theme", "clair") == clair_obscur.NOM


# code : (nom dans sa langue, bandes du drapeau)
LANGUES = {
    "fr": ("Français", ("#0055A4", "#ffffff", "#EF4135")),
    "en": ("English", ("#012169",)),
    "de": ("Deutsch", ("#000000", "#DD0000", "#FFCE00")),
    "ru": ("Русский", ("#ffffff", "#0039A6", "#D52B1E")),
    "zh": ("中文", ("#DE2910",)),
    "ja": ("日本語", ("#ffffff",)),
    "ar": ("العربية", ("#006C35",)),
    "es": ("Español", ("#AA151B", "#F1BF00", "#AA151B")),
    "pt": ("Português", ("#009739",)),
    "it": ("Italiano", ("#009246", "#ffffff", "#CE2B37")),
    "pl": ("Polski", ("#ffffff", "#DC143C")),
    "ko": ("한국어", ("#ffffff",)),
}


def drapeau(code):
    """Dessiné ici : Windows n'affiche pas les drapeaux emoji."""
    bandes = LANGUES[code][1]
    image = affichage.image_nette(24, 16)
    image.fill(QColor(bandes[0]))
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    if len(bandes) == 3:
        for i, couleur in enumerate(bandes):
            if code in ("fr", "it"):  # bandes verticales
                p.fillRect(i * 8, 0, 8, 16, QColor(couleur))
            else:
                p.fillRect(0, i * 16 // 3, 24, 6, QColor(couleur))
    elif code == "pl":
        p.fillRect(0, 8, 24, 8, QColor(bandes[1]))
    elif code == "pt":  # Brésil : losange jaune et disque bleu
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FEDD00"))
        p.drawPolygon(QPoint(2, 8), QPoint(12, 1), QPoint(22, 8), QPoint(12, 15))
        p.setBrush(QColor("#012169"))
        p.drawEllipse(9, 5, 6, 6)
    elif code == "ko":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#CD2E3A"))
        p.drawPie(7, 3, 10, 10, 0, 180 * 16)
        p.setBrush(QColor("#0047A0"))
        p.drawPie(7, 3, 10, 10, 180 * 16, 180 * 16)
    elif code == "en":
        for couleur, epais in (("#ffffff", 4), ("#C8102E", 2)):
            p.setPen(QPen(QColor(couleur), epais))
            p.drawLine(0, 0, 24, 16)
            p.drawLine(0, 16, 24, 0)
        for couleur, marge in (("#ffffff", 3), ("#C8102E", 2)):
            p.fillRect(12 - marge, 0, 2 * marge, 16, QColor(couleur))
            p.fillRect(0, 8 - marge, 24, 2 * marge, QColor(couleur))
    elif code == "ja":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#BC002D"))
        p.drawEllipse(7, 3, 10, 10)
    elif code == "zh":  # une grande étoile et quatre petites, en haut à gauche
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFDE00"))
        for x, y, rayon in ((5, 5, 3.6), (10, 2, 1.3), (12, 4.3, 1.3),
                            (12, 7.2, 1.3), (10, 9.5, 1.3)):
            angles = [math.radians(36 * i - 90) for i in range(10)]
            p.drawPolygon(*[QPointF(x + math.cos(a) * rayon * (0.42 if i % 2 else 1),
                                    y + math.sin(a) * rayon * (0.42 if i % 2 else 1))
                            for i, a in enumerate(angles)])
    else:
        p.setPen(QColor("#ffffff"))
        p.drawText(QRect(0, 0, 24, 16), Qt.AlignCenter, "ع")
    p.end()
    return QIcon(image)


def langue_initiale():
    """Au premier démarrage : langue d'affichage du système, sinon anglais."""
    reglages = preferences()
    if not reglages.contains("langue"):
        systeme = (QLocale.system().uiLanguages() or ["en"])[0][:2].lower()
        reglages.setValue("langue", systeme if systeme in LANGUES else "en")
    return reglages.value("langue")


# fichiers de traduction de Qt quand leur nom ne suit pas le code de la langue
TRADUCTIONS_QT = {"zh": ("qtbase_zh_CN", "qt_zh_CN"),
                  "pt": ("qtbase_pt_BR", "qtbase_pt_PT", "qtbase_pt", "qt_pt_BR", "qt_pt_PT", "qt_pt")}


def traduire_qt(langue):
    """Fenêtres et boutons fournis par Qt (sélecteur de couleurs, Oui / Non…).
    Sans traduction disponible pour la langue, Qt les affiche en anglais."""
    app = QApplication.instance()
    if getattr(app, "traducteur", None):
        app.removeTranslator(app.traducteur)
        app.traducteur = None
    dossier = QLibraryInfo.location(QLibraryInfo.TranslationsPath)
    traducteur = QTranslator(app)
    for nom in TRADUCTIONS_QT.get(langue, (f"qtbase_{langue}", f"qt_{langue}")):
        if traducteur.load(nom, dossier):
            app.installTranslator(traducteur)
            app.traducteur = traducteur
            return


def orienter(langue):
    traduire_qt(langue)
    affichage.choisir_polices(langue)
    QApplication.instance().setLayoutDirection(
        Qt.RightToLeft if langue == "ar" else Qt.LeftToRight)


def enregistrer_image(nom, image):
    """Une feuille de style exige une image dans un fichier."""
    dossier = os.path.join(os.environ.get("LOCALAPPDATA", "."), "k1rOuX")
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, nom)
    image.save(chemin)
    return chemin.replace("\\", "/")  # url() attend des barres obliques


def image_coche(accent):
    """Dessine la coche blanche."""
    image = affichage.image_nette(14, 14)
    image.fill(QColor(accent))
    pinceau = QPainter(image)
    pinceau.setRenderHint(QPainter.Antialiasing)
    pinceau.setPen(QPen(QColor(perso.texte_sur(accent)), 2))
    pinceau.drawLine(3, 7, 6, 10)
    pinceau.drawLine(6, 10, 11, 3)
    pinceau.end()
    return enregistrer_image(f"coche_{accent[1:]}.png", image)


def image_rond(contour, fond, epaisseur=1.4):
    """Dessine le rond d'un choix unique : celui de Qt, trop fin, paraît pixelisé."""
    image = affichage.image_nette(16, 16)
    image.fill(Qt.transparent)
    pinceau = QPainter(image)
    pinceau.setRenderHint(QPainter.Antialiasing)
    pinceau.setPen(QPen(QColor(contour), epaisseur))
    pinceau.setBrush(QColor(fond))
    pinceau.drawEllipse(QPointF(8, 8), 7.8 - epaisseur / 2, 7.8 - epaisseur / 2)
    pinceau.end()
    genre = "plein" if epaisseur > 2 else "vide"
    return enregistrer_image(f"rond_{genre}_{contour[1:]}_{fond[1:]}.png", image)


def theme_windows():
    """Thème du premier lancement : « cx » si les applications Windows sont en sombre."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows"
                            r"\CurrentVersion\Themes\Personalize") as cle:
            return "clair" if winreg.QueryValueEx(cle, "AppsUseLightTheme")[0] else "cx"
    except (ImportError, OSError):
        return "clair"


def couleur_annonce(theme, fond):
    """Couleur de l'annonce de nouvelle version, choisie pour trancher avec le thème."""
    if theme == "laiton":  # l'ambre et le rouge se fondent dans les tons dorés
        return "#38bdf8"
    return max(("#ffb300", "#c62828"), key=lambda couleur: perso.contraste(couleur, fond))


TAILLES = 8, 24  # la plus petite et la plus grande taille du texte du journal


def appliquer_theme(theme):
    fond, zone, texte, discret, bord, accent, barre = THEMES.get(theme, THEMES["clair"])
    eteint = clair_obscur.ETEINT if theme == clair_obscur.NOM else bord
    annonce = couleur_annonce(theme, fond)
    alerte = COULEURS_JOURNAL.get(theme, COULEURS_JOURNAL["clair"])["alerte"]
    # liens des textes (README) : lisibles sur le fond de chaque thème
    palette = QApplication.instance().palette()
    palette.setColor(QPalette.Link, QColor(
        COULEURS_JOURNAL.get(theme, COULEURS_JOURNAL["clair"])["titre"]))
    QApplication.instance().setPalette(palette)
    QApplication.instance().setStyleSheet(
        f"QWidget {{ background:{fond}; color:{texte}; }}"
        "QLabel { background:transparent; }"
        f"QLabel#titreJournal {{ color:{discret}; font-weight:bold; }}"
        f"QLabel#discret {{ color:{discret}; font-size:8pt; }}"
        f"QLabel#lien {{ color:{COULEURS_JOURNAL.get(theme, COULEURS_JOURNAL['clair'])['titre']};"
        " font-size:8pt; }"
        "QLabel#icone { font-size:12pt; }"
        "QLabel#statut { font-size:10pt; }"  # à la mesure du logo animé
        f"QLabel#compteur {{ color:{COULEURS_JOURNAL.get(theme, COULEURS_JOURNAL['clair'])['titre']}; }}"
        "QLabel#bandeau { padding:0 14px; }"
        # ce qu'il faut faire avant de continuer : couleur des alertes du thème, sur fond teinté
        + perso.style_consigne(alerte, fond) +
        # une courbe et ses chiffres, dans l'historique des performances
        f"QFrame#carte {{ background:{zone}; border:1px solid {bord}; border-radius:6px; }}"
        f"QFrame#carte[survol=true] {{ border-color:{accent}; }}"
        "QFrame#carte QWidget { background:transparent; }"
        f"QFrame#carte QPushButton {{ background:{fond}; }}"
        f"QTextEdit, QProgressBar, QMenu, QTreeWidget, QListWidget, QHeaderView::section, QToolTip"
        f" {{ background:{zone}; color:{texte}; border:1px solid {bord}; }}"
        "QProgressBar { text-align:center; }"
        f"QProgressBar::chunk {{ background:{barre}; }}"
        # menus : une case par option, un rond quand un seul choix est possible
        "QMenu { padding:3px 0; }"
        "QMenu::item { padding:5px 28px 5px 14px; min-height:16px; }"
        "MenuImages::item { padding-left:36px; }"  # la place du rond, avant l'image
        "MenuImages::icon { left:30px; }"
        f"QMenu::item:disabled {{ color:{discret}; }}"
        f"QMenu::item:selected {{ background:{accent}; color:{perso.texte_sur(accent)}; }}"
        f"QMenu::indicator {{ left:8px; width:14px; height:14px; border:1px solid {discret};"
        f" border-radius:3px; background:{fond}; }}"
        f"QMenu::indicator:disabled {{ border-color:{eteint}; }}"
        "QMenu::indicator:non-exclusive:checked"
        f' {{ border-color:{accent}; image:url("{image_coche(accent)}"); }}'
        # sur la ligne désignée, de la même couleur que la case cochée
        "QMenu::indicator:selected, QMenu::indicator:non-exclusive:checked:selected"
        f" {{ border-color:{perso.texte_sur(accent)}; }}"
        "QMenu::indicator:exclusive, QRadioButton::indicator"
        " { width:16px; height:16px; border:none; background:transparent;"
        f' image:url("{image_rond(discret, fond)}"); }}'
        "QMenu::indicator:exclusive:selected"
        f' {{ image:url("{image_rond(perso.texte_sur(accent), fond)}"); }}'
        f'QRadioButton::indicator:disabled {{ image:url("{image_rond(eteint, fond)}"); }}'
        "QMenu::indicator:exclusive:checked, QRadioButton::indicator:checked"
        f' {{ image:url("{image_rond(accent, perso.texte_sur(accent), 4.4)}"); }}'
        "QMenu::indicator:exclusive:checked:selected"
        f' {{ image:url("{image_rond(perso.texte_sur(accent), accent, 4.4)}"); }}'
        f"QPushButton {{ background:{zone}; border:1px solid {bord};"
        " border-radius:6px; padding:7px 14px; }"
        f"QPushButton:hover {{ border-color:{accent}; }}"
        f"QPushButton:disabled, QPushButton QLabel:disabled, QLabel#lien:disabled"
        f" {{ color:{discret}; }}"
        f"QPushButton#principal {{ background:{accent}; color:{perso.texte_sur(accent)};"
        " border:none; }"
        f"QPushButton#principal:hover {{ background:{QColor(accent).darker(115).name()}; }}"
        f"QPushButton#principal QLabel {{ color:{perso.texte_sur(accent)}; }}"
        f"QPushButton#principal QLabel:disabled"
        f" {{ color:{perso.texte_sur(perso.melange(accent, fond))}; }}"
        # bouton déclenché par la touche Entrée : même couleur, bordure gardée pour que la
        # taille ne change pas quand la touche Tab en désigne un autre
        f"QPushButton:default {{ background:{accent}; color:{perso.texte_sur(accent)};"
        f" border-color:{accent}; }}"
        f"QPushButton:default:hover {{ background:{QColor(accent).darker(115).name()}; }}"
        # grisé dans la couleur du thème, sans teinte étrangère
        f"QPushButton#principal:disabled, QPushButton:default:disabled"
        f" {{ background:{perso.melange(accent, fond)};"
        f" color:{perso.texte_sur(perso.melange(accent, fond))}; }}"
        f"QPushButton#nouveaute {{ background:{annonce}; color:{perso.texte_sur(annonce)};"
        " border:none; font-weight:bold; padding:10px; }"
        f"QPushButton#nouveaute:hover {{ background:{QColor(annonce).darker(112).name()}; }}"
        "QPushButton::menu-indicator { image:none; width:0; }"
        f"QPushButton#categorie:checked {{ background:{accent}; color:{perso.texte_sur(accent)};"
        f" border-color:{accent}; }}"
        f"QRadioButton:disabled, QLabel:disabled {{ color:{discret}; }}"
        f"QSpinBox {{ background:{zone}; border:1px solid {bord}; border-radius:6px;"
        f" padding:2px 8px; selection-background-color:{accent};"
        f" selection-color:{perso.texte_sur(accent)}; }}"
        f"QSpinBox:focus {{ border-color:{accent}; }}"
        f"QPushButton#groupe {{ background:transparent; border:none; color:{discret};"
        " font-weight:bold; text-align:left; padding:8px 0 2px 0; }"
        f"QPushButton#groupe:hover {{ color:{texte}; }}"
        f"QPushButton#reglages {{ color:{discret}; }}"  # la roue dessinée
        "QWidget#bande { background:transparent; }"
        "QPushButton#zoom { padding:0; min-width:38px; min-height:32px; font-size:10pt; }"
        "QPushButton#etapes { background:transparent; border:none; padding:0; }"
        "QListWidget::indicator, QTreeWidget::indicator, QCheckBox::indicator"
        f" {{ width:14px; height:14px; border:1px solid {discret};"
        f" border-radius:3px; background:{fond}; }}"
        "QListWidget::indicator:checked, QTreeWidget::indicator:checked,"
        " QCheckBox::indicator:checked"
        f' {{ border-color:{accent}; image:url("{image_coche(accent)}"); }}'
        # sur la ligne sélectionnée, de la même couleur que la case cochée
        "QListWidget::indicator:selected, QTreeWidget::indicator:selected"
        f" {{ border-color:{perso.texte_sur(accent)}; }}"
        # lignes assez hautes pour le doigt, les mêmes dans toutes les fenêtres
        "QListWidget::item, QTreeWidget::item { padding:6px 2px; }"
        "QHeaderView::section { padding:3px 4px; }"  # titres alignés sur leur colonne
        # un élément qu'on ne peut pas cocher se voit : la flèche du clavier le saute
        f"QListWidget::item:disabled {{ color:{discret}; }}"
        f"QListWidget::indicator:disabled {{ border-color:{eteint}; }}"
        "QTreeWidget::item:selected, QListWidget::item:selected"
        f" {{ background:{accent}; color:{perso.texte_sur(accent)}; }}"
        # barres de défilement fines, aux couleurs du thème
        "QScrollBar:vertical { background:transparent; width:10px; margin:0; }"
        "QScrollBar:horizontal { background:transparent; height:10px; margin:0; }"
        f"QScrollBar::handle {{ background:{bord}; border-radius:4px; margin:1px; }}"
        f"QScrollBar::handle:hover {{ background:{accent}; }}"
        "QScrollBar::handle:vertical { min-height:28px; }"
        "QScrollBar::handle:horizontal { min-width:28px; }"
        "QScrollBar::add-line, QScrollBar::sub-line { width:0; height:0; border:none; }"
        "QScrollBar::add-page, QScrollBar::sub-page { background:transparent; }")



def couleur_accent():
    """Couleur d'accentuation de Windows (format 0x00BBGGRR), ou None."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\DWM") as cle:
            return winreg.QueryValueEx(cle, "AccentColor")[0] & 0xFFFFFF
    except (ImportError, OSError):
        return None


def colorer_barre_titre(fenetre):
    """Applique la couleur d'accentuation à la barre de titre (Windows 11)."""
    accent = couleur_accent()
    if sys.platform != "win32" or accent is None:
        return
    r, v, b = accent & 0xFF, accent >> 8 & 0xFF, accent >> 16
    clair = 0.299 * r + 0.587 * v + 0.114 * b > 150
    fond = accent
    # la couleur reste en permanence ; seul le titre s'estompe si inactive
    if fenetre.isActiveWindow():
        texte = 0x000000 if clair else 0xFFFFFF
    else:
        texte = 0x555555 if clair else 0xAAAAAA
    hwnd = wintypes.HWND(int(fenetre.winId()))
    for attribut, couleur in ((35, fond), (36, texte)):  # fond, texte du titre
        valeur = wintypes.DWORD(couleur)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, attribut, ctypes.byref(valeur), ctypes.sizeof(valeur))


class TitresColores(QObject):
    """Colore la barre de titre de la fenêtre principale et des dialogues."""

    def eventFilter(self, objet, event):
        if (event.type() in (QEvent.Show, QEvent.ActivationChange)
                and isinstance(objet, (QMainWindow, QDialog))):
            colorer_barre_titre(objet)
        return False


class Worker(QThread):
    """Exécute les opérations hors du thread graphique."""
    log = pyqtSignal(str)
    avancee = pyqtSignal(str)  # ligne écrite pendant une opération, avant son résultat
    progress = pyqtSignal(int)
    etape = pyqtSignal(str)
    attente = pyqtSignal(str)
    bilan = pyqtSignal(list)
    rapport = pyqtSignal(str)
    critique = pyqtSignal(bool)
    detail = pyqtSignal(str, str, str, str)
    pastille = pyqtSignal(str, object)
    maj_etat = pyqtSignal(object)
    sans_point = pyqtSignal(list)
    suivi_mesure = pyqtSignal(str, int, object)
    suivi_memoire = pyqtSignal(int, str, int)

    def __init__(self, cles, langue, selection=None):
        super().__init__()
        self.langue = langue
        self.cles = cles
        self.erreurs = None
        self.reseau = None
        self.a_voir = None
        self.securite = None
        self.dns = None
        self.dns_restaurable = None
        self.depuis_outil = False  # DNS changés depuis Outils : la tuile réseau n'en dit rien
        self.maj = None
        self.selection, self.paquets = selection, []
        self.a_cibler = set()
        self.activer_protection = False
        self.fichiers = None
        self.categories = None
        self.erreur_memoire = None  # vrai ou faux après un test de la mémoire
        self.continuer, self.repondu = False, threading.Event()
        self.abandon = False  # arrêt choisi faute de point de restauration
        self.cores = []  # pour arrêter leurs commandes si la fenêtre se ferme
        self.ferme = False

    @staticmethod
    def bloquer_veille(actif):
        # ES_CONTINUOUS, plus ES_SYSTEM_REQUIRED tant que la réparation tourne
        if sys.platform == "win32":
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if actif else 0x80000000)

    def abandonner(self):
        """La fenêtre se ferme pendant une lecture : rien n'est plus affiché ni enregistré."""
        self.ferme = True
        self.blockSignals(True)
        self.requestInterruption()
        for core in self.cores:
            core.abandonner()

    def executer(self, cle, core):
        """Lance une opération et mesure sa durée. N'émet aucun signal."""
        debut = time.monotonic()
        core.etat, core.annule = None, False
        try:
            succes, message = getattr(core, METHODES[cle])()
        except Exception as e:  # une étape en échec ne bloque pas les autres
            succes, message = False, self.expliquer(e)
            if not self.ferme:
                erreurs.noter(f"{cle} :\n{traceback.format_exc()}")
        if core.partiel:
            succes, core.partiel = None, False  # ni réussite ni échec complet
        duree = t(self.langue, "duree", s=nombre(self.langue, time.monotonic() - debut))
        return succes, f"{message}\n{duree}"

    def expliquer(self, erreur):
        """Message d'une étape interrompue ; le détail technique est dans erreurs.log."""
        return "\n".join([t(self.langue, "operation_non")] + erreurs.suite(self.langue, erreur))

    def conclure(self, cle, libelle, core, succes, message, resultats):
        if self.ferme:
            return
        icone = tableau.icone(succes, core.etat)
        self.log.emit(f"{icone} {libelle}\n{message}")
        resultats.append((libelle, succes, icone))
        self.detail.emit(cle, libelle, icone, message)
        if cle in tableau.CASES:  # None en cas d'échec : la case redevient grise
            self.pastille.emit(cle, core.etat)
        if core.rapport:
            self.rapport.emit(core.rapport)
            core.rapport = ""
        date = f"{datetime.now():%d/%m %H:%M}"
        hors_diag = self.depuis_outil and cle == "dnschange"
        # un aperçu ne nettoie rien ; l'outil DNS n'a pas de date ; remettre les anciens
        # DNS n'est pas un diagnostic du réseau, même après un changement qu'il a proposé ;
        # après un arrêt demandé, la date du dernier résultat reste
        if (cle not in ("preview", "dnstool", "dnsrestore") and not hors_diag
                and not core.annule):
            nom_date = tableau.TUILES.get(cle, cle)
            preferences().setValue(f"dernier/{nom_date}", f"{date} {icone}")

    def titre(self, cle):
        if cle in ("upgrade", "dnstool", "delete"):
            return t(self.langue, "titre_" + cle)
        return t(self.langue, "op_" + cle)

    def ensemble(self, resultats):
        """Lectures indépendantes en parallèle, affichées ensuite dans l'ordre."""
        # chronomètre et statut seulement, sans titre dans le journal
        self.attente.emit(t(self.langue, "lectures_paralleles"))
        self.progress.emit(0)
        journaux = {cle: [] for cle in self.cles}
        cores = {cle: CoreMaintenance(log=journaux[cle].append, langue=self.langue)
                 for cle in self.cles}
        self.cores = list(cores.values())
        with ThreadPoolExecutor(max_workers=len(self.cles)) as groupe:
            taches = {cle: groupe.submit(self.executer, cle, cores[cle]) for cle in self.cles}
            for i, _ in enumerate(as_completed(taches.values()), 1):
                self.progress.emit(int(100 * i / len(taches)))
        for cle in self.cles:
            libelle = self.titre(cle)
            self.etape.emit(libelle)
            for ligne in journaux[cle]:
                self.avancee.emit(ligne)
            self.conclure(cle, libelle, cores[cle], *taches[cle].result(), resultats)
            if cores[cle].reseau is not None:
                self.reseau = cores[cle].reseau
                self.a_voir = cores[cle].a_voir
                self.dns = cores[cle].dns
                self.dns_restaurable = cores[cle].dns_restaurable
            if cores[cle].securite is not None:
                self.securite = cores[cle].securite

    def repondre(self, continuer):
        """Appelée par la fenêtre : libère la maintenance, suspendue par sa question."""
        self.continuer = continuer
        self.repondu.set()

    def poursuivre(self, restantes):
        """Point de restauration en échec : attend la réponse avant toute autre étape."""
        self.sans_point.emit(restantes)
        self.repondu.wait()
        self.abandon = not self.continuer
        self.log.emit("🔵 " + t(self.langue, "sans_point_suite" if self.continuer
                               else "sans_point_annule"))
        return self.continuer

    def run(self):
        resultats = []
        if len(self.cles) > 1 and LECTURES.issuperset(self.cles):
            self.ensemble(resultats)
            self.bilan.emit(resultats)
            return
        core = CoreMaintenance(log=self.avancee.emit, progress=self.progress.emit,
                               langue=self.langue)
        self.cores = [core]
        core.arret = self.isInterruptionRequested
        core.selection = self.selection
        core.activer_protection = self.activer_protection
        core.suivi = self.maj_etat.emit
        core.suivi_mesure = self.suivi_mesure.emit
        core.suivi_memoire = self.suivi_memoire.emit
        for rang, cle in enumerate(self.cles, 1):
            if self.isInterruptionRequested():
                break
            libelle = self.titre(cle)
            self.etape.emit(libelle)
            self.progress.emit(0)
            if cle in CRITIQUES:
                self.critique.emit(True)
            if cle in SANS_VEILLE:
                self.bloquer_veille(True)
            try:
                succes, message = self.executer(cle, core)
            finally:
                if cle in SANS_VEILLE:
                    self.bloquer_veille(False)
                if cle in CRITIQUES:
                    self.critique.emit(False)
            self.conclure(cle, libelle, core, succes, message, resultats)
            if core.categories is not None:
                self.categories = core.categories
            self.erreurs = core.erreurs_disque
            self.erreur_memoire = core.erreur_memoire
            if core.reseau is not None:
                self.reseau = core.reseau
                self.a_voir = core.a_voir
                self.dns = core.dns
            self.securite = core.securite
            if cle == "dnstool":
                self.dns = core.dns
            if core.dns_restaurable is not None:
                self.dns_restaurable = core.dns_restaurable
            self.maj = core.maj_disponibles
            self.paquets, self.a_cibler = core.paquets, core.a_cibler
            if core.gros_fichiers is not None:
                self.fichiers = core.gros_fichiers
            if succes:
                self.progress.emit(100)
            # None : Windows garde un point récent, rien à demander
            if (cle == "restore" and succes is False and MAINTENANCE & set(self.cles[rang:])
                    and not self.isInterruptionRequested()
                    and not self.poursuivre(self.cles[rang:])):
                break
        self.bilan.emit(resultats)


class VerifPlanification(QThread):
    """Interroge le Planificateur de tâches sans retarder l'affichage."""
    resultat = pyqtSignal(object, list)  # mensuelle.Tache ou None, et ce que le journal en dira

    def __init__(self, langue):
        super().__init__()  # sans parent : elle peut finir après la fenêtre
        self.langue = langue

    def run(self):
        try:
            self.resultat.emit(*mensuelle.verifier(self.langue, preferences()))
        except OSError as e:
            erreurs.noter(f"Lecture de la tâche planifiée : {e!r}")
            self.resultat.emit(INCONNUE, [])


# la tâche existe, mais Windows n'a pas rendu ses réglages
INCONNUE = mensuelle.Tache(mensuelle.JOUR, mensuelle.HEURE, "", None, True, False, "", None)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.worker = None
        self.resultats, self.lu_a = {}, {}  # résultats de cette session, et leur heure
        self.rapport_demande = False
        self.en_reparation = False
        self.lignes = []
        self.rapports = []
        self.paquets, self.a_cibler = [], set()
        self.fichiers = []
        self.categories = []
        self.etats = {}  # résultats de cette session seulement
        self.setWindowTitle(f"k1rOuX Maintenance Tool v{VERSION}")
        ecran = QApplication.primaryScreen().availableGeometry()
        # jamais plus grande que l'écran, même petit ou très agrandi
        largeur, hauteur = affichage.place()
        self.setMinimumSize(min(1000, largeur), min(500, hauteur))
        # à la première ouverture : taille choisie par l'auteur, au centre de l'écran
        self.taille_depart = (min(1000, int(ecran.width() * 0.9)),
                              min(640, int(ecran.height() * 0.9)))
        self.resize(*self.taille_depart)
        self.move(ecran.x() + (ecran.width() - self.width()) // 2,
                  ecran.y() + (ecran.height() - self.height()) // 2)
        geometrie = preferences().value("geometrie")
        # mémorisée avec une autre échelle de Windows, la taille ne convient plus
        # (avant la v1.43, elle l'était toujours en pixels de l'écran : échelle 1)
        self.taille_retrouvee = bool(
            geometrie and float(preferences().value("geometrie_echelle", 1)) == affichage.echelle()
            and self.restoreGeometry(geometrie))
        self.langue = preferences().value("langue", "fr")

        central = QWidget()
        self.setCentralWidget(central)
        racine = QHBoxLayout(central)
        racine.setContentsMargins(10, 10, 10, 10)
        racine.setSpacing(10)

        # panneau latéral
        panneau = QWidget()
        panneau.setFixedWidth(280)
        colonne = QVBoxLayout(panneau)
        colonne.setContentsMargins(0, 0, 0, 0)
        colonne.setSpacing(6)
        haut = QHBoxLayout()
        complet = BoutonMaintenance()
        complet.clicked.connect(self.maintenance_complete)
        haut.addWidget(complet, 1)
        self.reglages = BoutonReglages()
        haut.addWidget(self.reglages)
        # sans espace autour de la ligne des étapes : elle l'occupe, pour le doigt
        debut = QVBoxLayout()
        debut.setSpacing(0)
        haut.setSpacing(colonne.spacing())
        debut.addLayout(haut)
        self.menu_etapes = QMenu(self)
        self.choix_etapes = ChoixEtapes(self.menu_etapes)
        debut.addWidget(self.choix_etapes)
        colonne.addLayout(debut)

        contenu = QWidget()
        # jamais plus large que la colonne : sinon le contenu glisse vers la gauche dès
        # qu'une opération démarre, et le début des textes disparaît
        contenu.setMinimumWidth(1)
        liste = QVBoxLayout(contenu)
        liste.setContentsMargins(0, 0, 4, 0)
        liste.setSpacing(4)
        self.boutons, self.tuiles, self.titres = [complet, self.choix_etapes], {}, {}
        self.groupes = {}
        # hors de la liste : toujours visible, c'est le premier geste conseillé
        point = self.tuiles["restore"] = Tuile()
        point.clicked.connect(lambda: self.lancer(["restore"]))
        debut.addWidget(point)
        self.boutons.append(point)
        for groupe, cles in GROUPES:
            titre = self.titres[groupe] = QPushButton()
            titre.setObjectName("groupe")
            titre.setCursor(Qt.PointingHandCursor)
            titre.clicked.connect(lambda _, g=groupe: self.replier(g))
            self.groupes[groupe] = cles
            liste.addWidget(titre)
            for cle in cles:
                tuile = self.tuiles[cle] = Tuile()
                if cle == "startup":
                    tuile.clicked.connect(
                        lambda: FenetreDemarrage(self, self.langue, couleurs_fenetre()).exec_())
                elif cle == "orphans":
                    tuile.clicked.connect(
                        lambda: FenetreOrphelins(self, self.langue).exec_())
                elif cle == "perf":
                    tuile.clicked.connect(self.ouvrir_historique)
                else:
                    tuile.clicked.connect(lambda _, c=cle: self.lancer(
                        ["preview" if c == "clean" else c]))
                liste.addWidget(tuile)
                self.boutons.append(tuile)
        liste.addStretch()
        # les sections sont refermées à chaque ouverture de l'application
        for groupe, cles in GROUPES:
            preferences().setValue(f"replie/{groupe}", "oui")
            for cle in cles:
                self.tuiles[cle].setVisible(False)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setFrameShape(QScrollArea.NoFrame)
        defilement.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        defilement.setWidget(contenu)
        affichage.defiler_au_doigt(defilement)
        colonne.addWidget(defilement)
        racine.addWidget(panneau)

        # zone principale
        principal = QVBoxLayout()
        racine.addLayout(principal, 1)
        self.bandeau = QLabel()
        self.bandeau.setObjectName("bandeau")
        self.bandeau.setTextFormat(Qt.RichText)
        self.bandeau.setWordWrap(True)
        entete = QHBoxLayout()
        self.titre_journal = QLabel()
        self.titre_journal.setObjectName("titreJournal")
        entete.addWidget(self.titre_journal)
        entete.addWidget(self.bandeau, 1)  # sur la ligne du titre
        self.effacer = QPushButton()
        self.effacer.clicked.connect(self.effacer_journal)
        entete.addWidget(self.effacer)
        self.bouton_rapport = QPushButton()
        self.bouton_rapport.clicked.connect(self.demander_rapport)
        entete.addWidget(self.bouton_rapport)
        self.enregistrer = QPushButton()
        self.enregistrer.clicked.connect(self.enregistrer_journal)
        entete.addWidget(self.enregistrer)
        principal.addLayout(entete)
        rangee = QHBoxLayout()
        self.pastilles = {}
        for cle in tableau.CASES:
            case = self.pastilles[cle] = Pastille()
            case.clicked.connect(lambda _, c=cle: self.lancer([c]))
            rangee.addWidget(case, 1)
        principal.insertLayout(0, rangee)  # au-dessus du journal
        self.journal = affichage.Journal()
        self.journal.setReadOnly(True)
        self.journal.setLayoutDirection(Qt.LeftToRight)  # chemins et commandes
        self.journal.setFont(QFont("Consolas", 11))
        self.zoom = QPushButton("A−\u200e"), QPushButton("A+\u200e")  # même sens en arabe
        for bouton, cran in zip(self.zoom, (-1, 1)):
            bouton.setObjectName("zoom")
            bouton.setFocusPolicy(Qt.TabFocus)  # un clic laisse le clavier au journal
            bouton.clicked.connect(lambda _, c=cran: self.zoomer(c))
        self.journal.garnir_coin(self.zoom)
        principal.addWidget(self.journal, 1)

        self.reparer, self.maj = QPushButton(), QPushButton()
        for bouton, cle in ((self.reparer, "repair"), (self.maj, "upgrade")):
            bouton.setObjectName("principal")
            bouton.clicked.connect(lambda _, c=cle: self.lancer([c]))
            bouton.hide()
            principal.addWidget(bouton)
        # conseillé par la maintenance mensuelle, qui contrôle sans réparer
        self.reparer_windows = QPushButton()
        self.reparer_windows.setObjectName("principal")
        self.reparer_windows.clicked.connect(lambda: self.lancer(["restore", "dism", "sfc"]))
        self.reparer_windows.hide()
        principal.addWidget(self.reparer_windows)
        self.suite_reseau = ""  # "netfix" puis "netreset", après un diagnostic en échec
        self.bouton_reseau = QPushButton()
        self.bouton_reseau.setObjectName("principal")
        self.bouton_reseau.clicked.connect(lambda: self.lancer([self.suite_reseau]))
        self.bouton_reseau.hide()
        principal.addWidget(self.bouton_reseau)
        # deux boutons côte à côte : réglages à vérifier après un diagnostic réseau, puis deux
        # façons de confirmer une erreur de mémoire
        self.bouton_hosts, self.bouton_proxy = QPushButton(), QPushButton()
        self.bouton_hosts.clicked.connect(self.ouvrir_hosts)
        self.bouton_proxy.clicked.connect(self.ouvrir_proxy)
        self.verifier_reglages = self.cote_a_cote(self.bouton_hosts, self.bouton_proxy)
        principal.addWidget(self.verifier_reglages)
        # de même après « Informations système »
        self.bouton_antivirus, self.bouton_exclusions = QPushButton(), QPushButton()
        self.bouton_antivirus.clicked.connect(lambda: maj.ouvrir(maj.SECURITE_WINDOWS))
        self.bouton_exclusions.clicked.connect(self.ouvrir_exclusions)
        self.verifier_securite = self.cote_a_cote(self.bouton_antivirus, self.bouton_exclusions)
        principal.addWidget(self.verifier_securite)
        self.site_memtest, self.diagnostic_memoire = QPushButton(), QPushButton()
        self.site_memtest.setObjectName("principal")
        self.site_memtest.clicked.connect(self.ouvrir_memtest)
        self.diagnostic_memoire.clicked.connect(self.ouvrir_diagnostic_memoire)
        self.confirmer_memoire = self.cote_a_cote(self.site_memtest, self.diagnostic_memoire)
        principal.addWidget(self.confirmer_memoire)
        self.dns = None  # propositions du dernier diagnostic
        self.restaurer_dns = QPushButton()
        self.restaurer_dns.clicked.connect(lambda: self.lancer(["dnsrestore"]))
        self.restaurer_dns.hide()
        principal.addWidget(self.restaurer_dns)

        self.nettoyer = QPushButton()
        self.nettoyer.setObjectName("principal")
        self.nettoyer.clicked.connect(lambda: self.lancer(["delete"]))
        self.nettoyer.hide()
        principal.addWidget(self.nettoyer)

        # visible seulement si GitHub propose une version plus récente
        self.version_disponible = ""
        self.maj_appli = QPushButton()
        self.maj_appli.setObjectName("nouveaute")
        self.maj_appli.clicked.connect(lambda: maj.ouvrir(maj.PAGE_TELECHARGEMENT))
        self.maj_appli.hide()
        principal.insertWidget(0, self.maj_appli)  # tout en haut

        # visible uniquement pendant une opération
        self.progression = QWidget()
        suivi = QVBoxLayout(self.progression)
        suivi.setContentsMargins(0, 0, 0, 0)
        ligne = QHBoxLayout()
        self.roue, self.saluts = Roue(), 0
        self.roue.touche.connect(self.saluer)
        ligne.addWidget(self.roue)
        self.statut = QLabel()
        self.statut.setObjectName("statut")
        self.statut.setWordWrap(True)  # un long nom n'élargit pas la fenêtre
        ligne.addWidget(self.statut, 1)
        self.compteur = clair_obscur.Compteur()  # étapes restantes, avec le thème « Clair-obscur »
        self.compteur.setObjectName("compteur")
        self.compteur.hide()
        ligne.addWidget(self.compteur)
        self.annuler = QPushButton()
        self.annuler.clicked.connect(self.demander_arret)
        ligne.addWidget(self.annuler)
        suivi.addLayout(ligne)
        self.barre = clair_obscur.Barre()
        suivi.addWidget(self.barre)
        self.segments = BarreSegments()  # à la place de la barre pendant les mises à jour
        self.segments.hide()
        suivi.addWidget(self.segments)
        self.etat_maj, self.mesure, self.dessous = None, (), ""
        self.progression.hide()
        principal.addWidget(self.progression)
        # à la même place, une fois la maintenance terminée et jusqu'à l'action suivante
        self.lus, self.rang, self.fin = None, 0, None
        self.fin_maintenance = QLabel()
        self.fin_maintenance.setObjectName("statut")
        self.fin_maintenance.setWordWrap(True)
        self.fin_maintenance.hide()
        principal.addWidget(self.fin_maintenance)
        self.petales, self.a_feter = clair_obscur.Petales(self), False

        self.minuterie = QTimer(self)
        self.minuterie.setSingleShot(True)
        self.minuterie.setTimerType(Qt.PreciseTimer)
        self.minuterie.timeout.connect(self.battre)
        self.notification = Notification(chemin_ressource("icone.ico"), self)
        self.notification.cliquee.connect(self.revenir)
        self.taches = self.bouton_taches = None
        self.creer_menu()
        taille = int(preferences().value("taille_journal", 10))
        self.journal.setFont(QFont("Consolas", max(TAILLES[0], min(taille, TAILLES[1]))))
        self.griser_zoom()
        for zone in (self.journal.viewport(), self.journal.coin):
            zone.installEventFilter(self)  # Ctrl + molette
        self.traduire()

    @staticmethod
    def cote_a_cote(*boutons):
        """Rangée de boutons de même largeur, cachée au départ."""
        rangee = QWidget()
        disposition = QHBoxLayout(rangee)
        disposition.setContentsMargins(0, 0, 0, 0)
        for bouton in boutons:
            disposition.addWidget(bouton, 1)
        rangee.hide()
        return rangee

    def signaler(self, titre, texte):
        self.notification.montrer(titre, texte)

    def revenir(self, *_):
        """Ramène la fenêtre au premier plan, sans changer sa taille."""
        self.setWindowState((self.windowState() & ~Qt.WindowMinimized) | Qt.WindowActive)
        self.show()
        self.raise_()
        self.activateWindow()

    def creer_menu(self):
        menu = QMenu(self)
        self.sous_menus = {}
        choix = {
            "langue": [(c, nom) for c, (nom, _) in LANGUES.items()],
            "theme": [(nom, None) for nom in THEMES],
        }
        self.actions_theme = {}
        menu.addMenu(self.menu_etapes)  # la même liste que sous « Lancer la maintenance »
        self.menu_etapes.installEventFilter(self)
        self.actions_etapes = {}
        for cle in OPERATIONS:
            action = self.menu_etapes.addAction("")
            action.setCheckable(True)
            action.setChecked(preferences().value(f"etape/{cle}", "oui") == "oui")
            action.toggled.connect(lambda actif, c=cle: preferences().setValue(
                f"etape/{c}", "oui" if actif else "non"))
            action.toggled.connect(self.compter_etapes)
            self.actions_etapes[cle] = action
        for reglage, options in choix.items():
            sous_menu = (affichage.MenuImages if reglage == "langue" else QMenu)(menu)
            self.sous_menus[reglage] = sous_menu
            menu.addMenu(sous_menu)
            groupe = QActionGroup(self)
            actuel = preferences().value(reglage, options[0][0])
            for valeur, nom in options:
                action = QAction(nom or "", groupe, checkable=True)
                action.setChecked(valeur == actuel)
                action.triggered.connect(
                    lambda _, r=reglage, v=valeur: self.regler(r, v))
                if reglage == "langue":
                    action.setIcon(drapeau(valeur))
                    if valeur in affichage.POLICES_ASIE:  # nom net dans toutes les langues
                        action.setFont(affichage.completer_police(sous_menu.font(), valeur))
                sous_menu.addAction(action)
                if reglage == "theme":
                    self.actions_theme[valeur] = action
        self.action_notif = menu.addAction("")
        self.action_notif.setCheckable(True)
        self.action_notif.setChecked(preferences().value("notifications", "oui") == "oui")
        self.action_notif.toggled.connect(
            lambda actif: preferences().setValue("notifications", "oui" if actif else "non"))
        self.action_demarrage = menu.addAction("")
        self.action_demarrage.setCheckable(True)
        self.action_demarrage.setChecked(preferences().value("analyse_demarrage", "oui") == "oui")
        self.action_demarrage.toggled.connect(
            lambda actif: preferences().setValue("analyse_demarrage", "oui" if actif else "non"))
        self.action_maj = menu.addAction("")
        self.action_maj.setCheckable(True)
        self.action_maj.setChecked(preferences().value("maj_auto", "non") == "oui")
        self.action_maj.toggled.connect(self.regler_maj)
        self.action_planif = menu.addAction("")
        self.action_planif.setCheckable(True)
        self.action_planif.setEnabled(False)  # le temps de connaître l'état réel
        self.tache_mensuelle = None
        self.verification = VerifPlanification(self.langue)
        self.verification.resultat.connect(self.montrer_planification)
        self.verification.start()
        self.action_planif.triggered.connect(self.regler_mensuelle)
        self.action_exporter = menu.addAction("")
        self.action_exporter.triggered.connect(self.exporter_reglages)
        self.action_importer = menu.addAction("")
        self.action_importer.triggered.connect(self.importer_reglages)
        self.action_apropos = menu.addAction("")
        self.action_apropos.triggered.connect(self.ouvrir_a_propos)
        for action in menu.actions():
            if not action.isCheckable():
                action.setIcon(affichage.cale())
        self.reglages.setMenu(menu)

    def regles_reglages(self):
        return reglages.regles(THEMES, OPERATIONS, [g for g, _ in GROUPES])

    def exporter_reglages(self):
        chemin, _ = QFileDialog.getSaveFileName(
            self, t(self.langue, "exporter"), "settings_k1rOuX.json", "JSON (*.json)")
        if not chemin:
            return
        try:
            with open(chemin, "w", encoding="utf-8") as fichier:
                fichier.write(reglages.exporter(preferences(), self.regles_reglages()))
        except OSError as e:
            QMessageBox.warning(self, "", t(self.langue, "erreur_fichier", e=e))
        else:
            self.ajouter_log("✅ " + t(self.langue, "export_ok", chemin=chemin))

    def importer_reglages(self):
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, t(self.langue, "occupe_titre"), t(self.langue, "occupe"))
            return
        chemin, _ = QFileDialog.getOpenFileName(
            self, t(self.langue, "importer"), "", "JSON (*.json)")
        if not chemin:
            return
        try:
            with open(chemin, encoding="utf-8-sig") as fichier:
                valeurs = reglages.lire(fichier.read(100_000), self.regles_reglages())
        except (OSError, ValueError, RecursionError):
            QMessageBox.warning(self, "", t(self.langue, "import_erreur"))
            return
        if not self.confirmer("import_confirmer"):
            return
        for cle, valeur in valeurs.items():
            preferences().setValue(cle, valeur)
        self.appliquer_reglages()
        self.ajouter_log("✅ " + t(self.langue, "import_ok", n=len(valeurs)))

    def appliquer_reglages(self):
        """Reflète les réglages enregistrés, sans redémarrer l'application."""
        lu = preferences().value
        for cle, action in self.actions_etapes.items():
            action.setChecked(lu(f"etape/{cle}", "oui") == "oui")
        self.action_notif.setChecked(lu("notifications", "oui") == "oui")
        self.action_demarrage.setChecked(lu("analyse_demarrage", "oui") == "oui")
        for groupe, cles in GROUPES:
            for cle in cles:
                self.tuiles[cle].setVisible(lu(f"replie/{groupe}", "non") != "oui")
        police = self.journal.font()
        police.setPointSize(max(TAILLES[0], min(int(lu("taille_journal", 10)), TAILLES[1])))
        self.journal.setFont(police)
        self.griser_zoom()
        perso.charger(preferences(), THEMES, COULEURS_JOURNAL)
        theme = lu("theme", "clair")
        self.actions_theme[theme].setChecked(True)
        appliquer_theme(theme)
        self.redessiner()
        self.actualiser_bandeau()
        self.traduire()

    def regler_maj(self, actif):
        preferences().setValue("maj_auto", "oui" if actif else "non")
        if actif:
            self.chercher_version()

    def demander_maj(self):
        """Rien n'est envoyé sur le réseau sans l'accord donné ici ou dans le menu."""
        if not preferences().contains("maj_auto"):
            accord = self.confirmer("maj_question")
            preferences().setValue("maj_auto", "oui" if accord else "non")
            self.action_maj.setChecked(accord)  # lance la recherche si accepté
        elif self.action_maj.isChecked():
            self.chercher_version()

    def chercher_version(self):
        self.verif_maj = maj.Verification(self)
        self.verif_maj.resultat.connect(self.annoncer_version)
        self.verif_maj.lancer()

    def annoncer_version(self, version):
        if not version or not maj.plus_recente(version):
            return  # hors ligne ou à jour : on ne dérange pas
        self.version_disponible = version
        texte = t(self.langue, "maj_dispo", v=version)
        self.maj_appli.setText("⬇  " + texte)
        self.maj_appli.show()
        self.signaler("k1rOuX Maintenance Tool", texte)
        # fenêtre d'annonce une seule fois par version, sans en recouvrir une autre
        if preferences().value("maj_vue", "") == version or QApplication.activeModalWidget():
            return
        preferences().setValue("maj_vue", version)
        if oui_non(self, self.windowTitle(), t(self.langue, "maj_ouvrir", v=version),
                   self.langue, defaut_oui=True):
            maj.ouvrir(maj.PAGE_TELECHARGEMENT)

    def regler(self, reglage, valeur):
        if reglage == "theme" and valeur == "perso" and not self.personnaliser():
            return
        preferences().setValue(reglage, valeur)
        if reglage == "theme":
            appliquer_theme(valeur)
            self.petales.arreter()
            self.redessiner()
            self.actualiser_bandeau()
            self.poser_bulles()
        else:
            self.langue = valeur
            orienter(valeur)
            self.traduire()

    def personnaliser(self):
        """Ouvre le réglage des couleurs ; False si l'utilisateur annule."""
        actuel = preferences().value("theme", "clair")
        if actuel not in THEMES:
            actuel = "clair"
        perso.charger(preferences(), THEMES, COULEURS_JOURNAL)
        # on repart des couleurs personnelles si elles existent, sinon du thème affiché
        depart = "perso" if preferences().value("perso/fond") else actuel
        dialogue = perso.DialogueCouleurs(self, self.langue, depart, THEMES, COULEURS_JOURNAL)
        if dialogue.exec_() != QDialog.Accepted:
            self.actions_theme[actuel].setChecked(True)  # le menu reprend l'ancien choix
            return False
        perso.enregistrer(preferences(), dialogue.couleurs)
        perso.installer(dialogue.couleurs, THEMES, COULEURS_JOURNAL)
        return True

    def traduire(self):
        police = affichage.completer_police(self.journal.font(), self.langue)
        if police != self.journal.font():
            self.journal.setFont(police)
            self.realigner()
        self.boutons[0].definir(t(self.langue, "complet"))
        for cle, tuile in self.tuiles.items():
            nom = t(self.langue, "op_" + cle)
            if cle in ("startup", "orphans", "dnstool"):  # fenêtres à part, sans date
                tuile.definir(cle, nom, t(self.langue, "desc_" + cle))
            else:
                tuile.definir(cle, nom, preferences().value(f"dernier/{cle}", "—"))
        self.poser_bulles()
        for groupe in self.titres:
            self.titrer(groupe)
        self.titre_journal.setText(t(self.langue, "journal").upper())
        self.reparer.setText(t(self.langue, "op_repair"))
        self.reparer_windows.setText(t(self.langue, "reparer_windows"))
        self.reparer_windows.setToolTip(t(self.langue, "aide_reparer_windows"))
        self.restaurer_dns.setText(t(self.langue, "op_dnsrestore"))
        self.bouton_hosts.setText(t(self.langue, "hosts_voir"))
        self.bouton_proxy.setText(t(self.langue, "proxy_reglages"))
        self.bouton_antivirus.setText("🛡 " + t(self.langue, "sec_ouvrir"))
        self.bouton_exclusions.setText("🛡 " + t(self.langue, "sec_voir"))
        self.site_memtest.setText(t(self.langue, "mem_site"))
        self.diagnostic_memoire.setText(t(self.langue, "mem_windows"))
        if self.suite_reseau:
            self.bouton_reseau.setText(t(self.langue, "op_" + self.suite_reseau))
        self.maj.setText(t(self.langue, "op_upgrade"))
        self.nettoyer.setText(t(self.langue, "op_delete"))
        self.menu_etapes.setTitle(t(self.langue, "etapes"))
        for cle, action in self.actions_etapes.items():
            action.setText(t(self.langue, "op_" + cle))
        self.compter_etapes()
        self.enregistrer.setText(t(self.langue, "enregistrer"))
        self.effacer.setText(t(self.langue, "effacer"))
        self.journal.placer_coin(a_gauche=self.langue == "ar")
        for bouton, cle in zip(self.zoom, ("journal_moins", "journal_plus")):
            bouton.setToolTip(t(self.langue, cle))
            bouton.setAccessibleName(t(self.langue, cle))
        self.actualiser_bandeau()
        self.bouton_rapport.setText(t(self.langue, "rapport_html"))
        self.action_demarrage.setText(t(self.langue, "analyse_demarrage"))
        self.action_maj.setText(t(self.langue, "maj_auto"))
        self.maj_appli.setText("⬇  " + t(self.langue, "maj_dispo", v=self.version_disponible))
        self.nommer_mensuelle()
        self.action_apropos.setText(t(self.langue, "apropos"))
        self.action_exporter.setText(t(self.langue, "exporter"))
        self.action_importer.setText(t(self.langue, "importer"))
        self.annuler.setText(t(self.langue, "arret"))
        self.reglages.setToolTip(t(self.langue, "reglages"))
        self.reglages.setAccessibleName(t(self.langue, "reglages"))  # pour un lecteur d'écran
        for reglage, sous_menu in self.sous_menus.items():
            sous_menu.setTitle(t(self.langue, reglage))
        self.action_notif.setText(t(self.langue, "notifications"))
        for valeur, action in self.actions_theme.items():
            action.setText(t(self.langue, valeur))
        if not (self.worker and self.worker.isRunning()):
            self.statut.setText(t(self.langue, "pret"))
        if self.fin:
            self.fin_maintenance.setText(tableau.phrase_fin(self.langue, *self.fin))

    def poser_bulles(self):
        """Info-bulles du panneau, et ce que le thème « Clair-obscur » ajoute dans la fenêtre."""
        clins = clins_d_oeil()
        discret = THEMES[clair_obscur.NOM][3]
        for cle, tuile in self.tuiles.items():
            aide = t(self.langue, "aide_" + cle)
            tuile.setToolTip(clair_obscur.bulle(self.langue, cle, discret, aide) if clins else aide)
        for cle, element in (("complet", self.boutons[0]), ("compteur", self.compteur)):
            element.setToolTip(clair_obscur.bulle(
                self.langue, cle, discret, t(self.langue, "aide_" + cle)) if clins else "")
        self.roue.setCursor(Qt.PointingHandCursor if clins else Qt.ArrowCursor)
        self.roue.couleurs = clair_obscur.LOGO if clins else Roue.COULEURS
        self.roue.update()
        self.barre.compter(self.langue if clins else None)
        self.montrer_compteur()

    def saluer(self):
        """Clic sur le logo animé : un clin d'œil du thème « Clair-obscur ». Les pétales demandés
        ainsi s'envolent même si les animations de Windows sont désactivées."""
        if clins_d_oeil():
            if not self.petales.minuterie.isActive():
                self.petales.envoler(self.petales.QUELQUES)
            self.saluts += 1
            QToolTip.showText(
                self.roue.mapToGlobal(QPoint(0, -60)),
                clair_obscur.bulle(self.langue, "logo_1" if self.saluts % 2 else "logo_2",
                                   THEMES[clair_obscur.NOM][3]), self.roue)

    def accueillir(self):
        self.ecrire(t(self.langue, "clin_accueil"), "clin")

    def feter(self):
        """L'envolée de pétales attend d'être vue : fenêtre au premier plan, bilan refermé."""
        if (self.a_feter and self.isActiveWindow() and not QApplication.activeModalWidget()
                and not (self.worker and self.worker.isRunning())):
            self.a_feter = False
            if clins_d_oeil() and systeme.animations():
                self.petales.envoler()

    def ouvrir_a_propos(self):
        """Avec le thème « Clair-obscur » : une dédicace, et ce qui se cache derrière le logo."""
        extras.a_propos(self, self.langue, chemin_ressource, *(
            (COULEURS_JOURNAL[clair_obscur.NOM]["titre"], Roue.grand(128, clair_obscur.LOGO))
            if clins_d_oeil() else ()))

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.ActivationChange and self.a_feter:
            QTimer.singleShot(300, self.feter)

    def compter_etapes(self, *_):
        cochees = sum(action.isChecked() for action in self.actions_etapes.values())
        self.choix_etapes.definir(self.langue, cochees, len(self.actions_etapes))

    def eventFilter(self, objet, event):
        if objet is self.journal.coin and event.type() == QEvent.Wheel:
            # la molette agit aussi au-dessus de A− et A+
            return QApplication.sendEvent(self.journal.viewport(), event)
        if (objet is self.journal.viewport() and event.type() == QEvent.Wheel
                and event.modifiers() & Qt.ControlModifier):
            cran = event.angleDelta().y()
            if cran:
                self.zoomer(1 if cran > 0 else -1)
            return True
        # coche la case sans laisser le clic refermer le menu
        if objet is self.menu_etapes and event.type() == QEvent.MouseButtonRelease:
            action = objet.actionAt(event.pos())
            if action:
                action.trigger()
                return True
        return super().eventFilter(objet, event)

    def zoomer(self, cran):
        """Taille du texte du journal, gardée pour le prochain lancement."""
        police = self.journal.font()
        taille = max(TAILLES[0], min(police.pointSize() + cran, TAILLES[1]))
        police.setPointSize(taille)
        self.journal.setFont(police)
        self.realigner()
        preferences().setValue("taille_journal", taille)
        self.griser_zoom()

    def griser_zoom(self):
        for bouton, limite in zip(self.zoom, TAILLES):
            bouton.setEnabled(self.journal.font().pointSize() != limite)

    def actualiser_bandeau(self):
        """Pastilles, dernière maintenance et redémarrage en attente."""
        self.actualiser_pastilles()
        theme = preferences().value("theme", "clair")
        alerte = COULEURS_JOURNAL.get(theme, COULEURS_JOURNAL["clair"])["alerte"]

        def morceau(texte, attention):
            texte = escape(texte).replace(" ", "&nbsp;")  # retour à la ligne entre deux infos
            return f'<span style="color:{alerte}; font-weight:bold;">{texte}</span>' \
                if attention else texte

        parties = []
        try:
            derniere = datetime.fromisoformat(str(preferences().value("maintenance", "")))
            quand, ancienne = f"{derniere:%d/%m/%Y}", (datetime.now() - derniere).days > 30
        except ValueError:
            quand, ancienne = "—", False
        parties.append(morceau(t(self.langue, "band_maintenance", quand=quand), ancienne))
        if redemarrage_en_attente():
            parties.append(morceau(t(self.langue, "band_reboot"), True))
        self.bandeau.setText("&nbsp;&nbsp;&nbsp;• &nbsp;&nbsp;".join(parties))

    def noter_etat(self, cle, etat):
        self.etats[cle] = etat
        self.actualiser_pastilles()

    def actualiser_pastilles(self):
        theme = preferences().value("theme", "clair")
        couleurs = palette_journal(theme)
        gris = THEMES.get(theme, THEMES["clair"])[3]
        for cle, case in self.pastilles.items():
            etat = self.etats.get(cle)
            texte = tableau.valeur(self.langue, etat)
            if cle == "space":  # lecture instantanée, sans analyse
                try:
                    disque = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + os.sep)
                    pct = 100 * disque.free / disque.total
                    etat = (tableau.niveau_espace(pct), 0)
                    texte = f"{taille_lisible(disque.free, self.langue)} ({round(pct)} %)"
                except OSError:
                    etat, texte = None, "—"
            role = tableau.role_couleur(etat)
            case.definir(t(self.langue, tableau.TITRES[cle]), texte,
                         couleurs[role] if role else gris)
            aide = [t(self.langue, "past_aide")]
            if cle == "events":
                aide.append(t(self.langue, "past_periode"))
            aide.append(str(preferences().value(f"dernier/{cle}", "—")))
            case.setToolTip("\n".join(aide))

    def replier(self, groupe):
        replie = preferences().value(f"replie/{groupe}", "non") != "oui"
        preferences().setValue(f"replie/{groupe}", "oui" if replie else "non")
        for cle in self.groupes[groupe]:
            self.tuiles[cle].setVisible(not replie)
        self.titrer(groupe)

    def titrer(self, groupe):
        """Titre d'un groupe : la flèche va vers le texte s'il est fermé, vers le bas sinon."""
        ferme = preferences().value(f"replie/{groupe}", "non") == "oui"
        fleche = ("◂" if self.langue == "ar" else "▸") if ferme else "▾"
        self.titres[groupe].setText(f"{fleche}  {t(self.langue, groupe).upper()}")

    def effacer_journal(self):
        if (all(role == "clin" for _, role, _ in self.lignes)
                or not self.confirmer("confirmer_effacer")):
            return
        self.lignes.clear()
        self.rapports.clear()
        self.resultats.clear()
        self.journal.clear()
        self.fin = None
        self.fin_maintenance.hide()

    def showEvent(self, event):
        super().showEvent(event)
        if QWinTaskbarButton and self.taches is None:
            self.bouton_taches = QWinTaskbarButton(self)
            self.bouton_taches.setWindow(self.windowHandle())
            self.taches = self.bouton_taches.progress()
            self.barre.valueChanged.connect(self.taches.setValue)

    def redessiner(self):
        self.journal.clear()
        for ligne in self.lignes:
            self.afficher(*ligne)
        self.defiler()

    def ecrire(self, texte, role="", retrait=False):
        # on garde le rôle de chaque ligne pour la recolorer au changement de thème
        self.lignes.append((texte, role, retrait))
        self.afficher(texte, role, retrait)
        self.defiler()

    def defiler(self):
        """Garde la dernière ligne du journal visible."""
        barre = self.journal.verticalScrollBar()
        barre.setValue(barre.maximum())

    def afficher(self, texte, role, retrait):
        theme = preferences().value("theme", "clair")
        palette = palette_journal(theme)
        clin = role == "clin"  # du thème « Clair-obscur » : gardé, mais invisible avec les autres
        if clin and theme != clair_obscur.NOM:
            return
        # « conseil_x » : la couleur de x, sans le gras
        style = (clair_obscur.style(self.langue, THEMES[theme][3]) if clin
                 else f"color:{palette[role.replace('conseil_', '')]};" if role else "")
        if role in ("titre", "info", "ok", "erreur"):
            style += " font-weight:bold;"
        if retrait:
            style += " margin-left:24px;"
        if texte.startswith("\n"):
            texte = texte[1:]
            if not self.journal.document().isEmpty():
                self.journal.append("<div>&nbsp;</div>")
        # un chemin ou une commande garde son sens, le reste se lit de droite à gauche
        debut, chemin, _ = texte.partition(":\\")
        liste = not chemin and debut.lstrip().startswith("•")
        arabe = self.langue == "ar" and bool(liste or ARABE.search(debut))
        if arabe:
            texte = ligne_arabe(texte)
        # escape : la sortie des commandes ne doit pas être lue comme du HTML
        self.journal.append(
            f'<div style="white-space:pre-wrap; {style}">{escape(texte)}</div>')
        if clin:
            self.journal.marquer_clin(self.journal.document().lastBlock())
        # marge et sens fixés à chaque ligne : sinon la suivante hériterait de la précédente
        self.aligner(self.journal.document().lastBlock(), 24 if retrait else 0, arabe)
        self.journal.abreger_chemin(self.journal.document().lastBlock())

    def aligner(self, bloc, marge=None, arabe=False):
        """Une ligne trop longue reprend sous la valeur (« libellé : valeur »), sinon
        sous le début de son texte."""
        texte, forme = bloc.text(), bloc.blockFormat()
        if marge is None:  # ligne déjà écrite : elle garde son sens
            arabe = forme.layoutDirection() == Qt.RightToLeft
        debut = None if arabe or ARABE.search(texte) else (
            LIBELLE.match(texte) or affichage.AVANT_CHEMIN.match(texte) or RETRAIT.match(texte))
        if not debut and marge is None:
            return
        largeur = self.journal.fontMetrics().horizontalAdvance(debut.group()) if debut else 0
        forme.setLeftMargin(largeur or marge or 0)
        forme.setTextIndent(-largeur)
        if arabe:
            forme.setLayoutDirection(Qt.RightToLeft)
        else:  # d'après le premier mot de la ligne
            forme.clearProperty(QTextFormat.LayoutDirection)
        QTextCursor(bloc).setBlockFormat(forme)

    def realigner(self):
        """Après un changement de taille du texte, les marges suivent."""
        bloc = self.journal.document().begin()
        while bloc.isValid():
            self.aligner(bloc)
            bloc = bloc.next()
        self.journal.abreger_chemins()

    def ajouter_titre(self, nom):
        self.ecrire(f"\n━━━━  {nom.upper()}  ━━━━", "titre")

    def ajouter_avancee(self, message):
        self.ajouter_log(message, resultat=False)

    def ajouter_log(self, message, resultat=True):
        """Une réussite est en gras sur le résultat d'une opération seulement : ses lignes
        de détail et d'avancement restent vertes, sans gras."""
        heure = f"[{datetime.now():%H:%M:%S}] "
        premiere, _, details = message.partition("\n")
        role = ""
        if premiere.startswith("✅"):
            role = "ok" if resultat else "conseil_ok"
        elif premiere.startswith("❌"):
            role = "erreur"
        elif premiere.startswith("⚠️"):
            role = "alerte"
        elif premiere.startswith("🔵"):
            role = "info"  # le bleu de la tuile
        self.ecrire(heure + premiere, role)
        for ligne in details.strip().splitlines():
            conseil = tableau.role_conseil(self.langue, ligne)
            if conseil:
                role = conseil
            elif ligne.startswith(("▸", "⬆")):
                role = "titre"
            elif ligne.startswith("💡"):
                role = "alerte"
            elif ligne.startswith("✅"):
                role = "conseil_ok"
            elif ligne.startswith(("❌", "🔴")):
                role = "erreur"
            elif ligne.startswith(("⚠️", "🟠")):  # même couleur qu'un titre en ⚠️
                role = "alerte"
            else:
                role = ""
            # espaces insécables : le retrait reste visible dans le journal
            self.ecrire("\u00a0" * 6 + ligne, role)

    def noter_resultat(self, cle, *valeurs):
        self.resultats[cle], self.lu_a[cle] = valeurs, time.time()

    def deja_lu(self, cle):
        """Une lecture en échec, ou de plus d'une heure, est refaite par la maintenance."""
        return (cle in LECTURES and cle in self.resultats and self.resultats[cle][1] != "❌"
                and 0 <= time.time() - self.lu_a.get(cle, 0) < VALIDITE)

    def maintenance_complete(self):
        cochees = [c for c, a in self.actions_etapes.items() if a.isChecked()]
        # sans autre étape cochée, les lectures récentes sont refaites à la demande
        cles = [c for c in cochees if not self.deja_lu(c)] or cochees
        self.lancer(cles, sans_point=not self.actions_etapes["restore"].isChecked(),
                    lus=[c for c in cochees if c not in cles])

    def lancer(self, cles, outil=False, sans_point=False, lus=None):
        """sans_point : maintenance dont le point de restauration est décoché.
        lus : étapes d'une maintenance déjà lues, donc sautées ; None hors maintenance."""
        if self.worker and self.worker.isRunning():
            return
        # Windows refuse deux DISM à la fois ; la maintenance mensuelle contrôle aussi le disque
        if {"chkdsk", "repair", "dism", "sfc", "winsxs"} & set(cles) and mensuelle.ouvert(
                mensuelle.VERROU_AUTO):
            QMessageBox.information(self, self.windowTitle(), t(self.langue, "mens_en_fond"))
            return
        demandees = cles
        if {"dism", "sfc"} & set(cles):
            avis = ["🔵 " + t(self.langue, "point_decoche")] if sans_point else []
            if redemarrage_en_attente():
                avis.append(t(self.langue, "reboot_attente"))
            if not self.confirmer("confirmer_reparation", *avis):
                return
        if "bin" in cles:
            question, valeurs = question_corbeille(self.langue)
            if not self.confirmer(question, **valeurs):
                cles = [c for c in cles if c != "bin"]
        if "repair" in cles and not self.confirmer("confirmer_repair"):
            return
        for cle, question in (("netfix", "confirmer_netfix"), ("netreset", "confirmer_netreset"),
                              ("dnsrestore", "confirmer_dns_restaurer")):
            if cle in cles and not self.confirmer(question):
                return
        selection = None
        if "dnschange" in cles:
            selection = self.choisir_dns()
            if not selection:
                return
        if "memory" in cles:
            selection = self.choisir_duree_memoire()
            if not selection:
                return
        if "upgrade" in cles:
            selection = self.choisir_mises_a_jour()
            if not selection:
                return
        if "delete" in cles:
            selection = self.choisir_fichiers()
            if not selection:  # dit clairement : « Non » pourrait faire croire à une suppression
                self.ajouter_titre(t(self.langue, "titre_delete"))
                self.ajouter_log("🔵 " + t(self.langue, "suppr_aucun"))
                return
        if "purge" in cles:
            selection = self.choisir_nettoyage()
            if not selection:
                return
        if "winsxs" in cles:
            selection = self.choisir_composants()
            if not selection:
                return
        activer = "restore" in cles and protection_desactivee()
        if activer and not self.confirmer("activer_protection"):
            # la détection peut se tromper : le point est tenté quand même, sans rien activer
            activer = False
        if not cles:
            if sans_point:  # maintenance : un clic a toujours une réponse
                self.ajouter_titre(t(self.langue, "etapes"))
                conseil = "" if demandees else f"\n💡 ⚙ → {t(self.langue, 'etapes')}"
                self.ajouter_log(f"🔵 {t(self.langue, 'aucune')}{conseil}")
            return
        if sans_point and MAINTENANCE & set(cles):  # réglage retenu, donc facile à oublier
            self.ajouter_titre(t(self.langue, "op_restore"))
            self.ajouter_log("🔵 " + t(self.langue, "point_decoche"))
        self.debut = time.monotonic()
        self.lus, self.rang, self.fin = lus, 0, None
        self.fin_maintenance.hide()
        self.a_feter = False
        self.montrer_compteur()  # celui d'une maintenance précédente disparaît
        self.petales.arreter()
        self.worker = Worker(cles, self.langue, selection)
        self.worker.activer_protection = activer
        self.worker.depuis_outil = outil
        self.worker.log.connect(self.ajouter_log)
        self.worker.avancee.connect(self.ajouter_avancee)
        self.worker.pastille.connect(self.noter_etat)
        self.worker.detail.connect(self.noter_resultat)
        self.annuler.setText(t(self.langue, "perf_arreter" if cles == ["perf"]
                               else "mem_arreter" if cles == ["memory"]
                               else "annuler_analyse" if cles in ARRET_IMMEDIAT else "arret"))
        self.worker.critique.connect(self.proteger)
        self.worker.rapport.connect(self.rapports.append)
        self.worker.etape.connect(self.ajouter_titre)
        self.worker.progress.connect(self.avancement)
        self.worker.maj_etat.connect(self.suivre_maj)
        self.worker.sans_point.connect(self.demander_sans_point)
        self.worker.suivi_mesure.connect(self.suivre_mesure)
        self.worker.suivi_memoire.connect(self.suivre_memoire)
        self.etat_maj, self.mesure, self.dessous = None, (), ""
        self.segments.hide()
        self.barre.show()
        self.worker.etape.connect(self.suivre_etape)
        self.worker.attente.connect(self.demarrer_chrono)
        self.worker.bilan.connect(self.afficher_bilan)
        self.worker.finished.connect(lambda: self.activer(True))
        self.activer(False)
        # des lectures lancées ensemble ne peuvent pas être arrêtées entre deux
        self.annuler.setVisible(not (len(cles) > 1 and LECTURES.issuperset(cles)
                                     or cles[0] in ("dnstool", "dnschange", "dnsrestore")))
        self.worker.start()

    def confirmer(self, cle, *avis, **valeurs):
        texte = "\n\n".join((*avis, t(self.langue, cle, **valeurs)))
        return oui_non(self, self.windowTitle(), texte, self.langue)

    def demander_sans_point(self, restantes):
        """La maintenance attend : une réponse est toujours rendue, « Annuler » par défaut."""
        continuer, debut = False, time.monotonic()
        try:
            self.minuterie.stop()
            self.statut.setText(t(self.langue, "sans_point_attente"))
            if QApplication.activeWindow() is None:  # application en arrière-plan
                QApplication.alert(self)
                if self.action_notif.isChecked():
                    self.signaler(t(self.langue, "sans_point_titre"),
                                  t(self.langue, "sans_point_attente"))
            # en arabe, une marque invisible aligne aussi à droite « DISM » ou « SFC »
            puce = "\u200f•  " if self.langue == "ar" else "•  "
            etapes = "\n".join(puce + t(self.langue, "op_" + cle) for cle in restantes)
            continuer = oui_non(
                self, self.windowTitle(), t(self.langue, "sans_point_titre"), self.langue,
                detail="\n\n".join((t(self.langue, "sans_point_detail"),
                                    t(self.langue, "sans_point_etapes") + "\n" + etapes,
                                    t(self.langue, "sans_point_note"))),
                oui="sans_point_continuer", non="annuler")
        finally:
            self.debut += time.monotonic() - debut  # l'attente ne compte pas dans la durée
            self.worker.repondre(continuer)

    def choisir_duree_memoire(self):
        """Durée du test de mémoire en minutes, ou None si annulé."""
        dialogue = QDialog(self)
        dialogue.setWindowTitle(t(self.langue, "op_memory"))
        dialogue.setMinimumWidth(480)
        disposition = QVBoxLayout(dialogue)
        for texte in (t(self.langue, "confirmer_memoire"), t(self.langue, "mem_duree")):
            avis = QLabel(texte)
            avis.setWordWrap(True)
            disposition.addWidget(avis)
        choix = [(minutes, QRadioButton(t(self.langue, f"mem_duree_{minutes}", n=minutes)))
                 for minutes in (5, 15, 30)]
        for _, case in choix:
            disposition.addWidget(case)
        choix[0][1].setChecked(True)
        libre, duree = QRadioButton(t(self.langue, "mem_duree_libre")), Minutes(60, DUREE_MAX)
        ligne = QHBoxLayout()
        moins, plus = duree.boutons
        for element in (libre, moins, duree, plus, QLabel(t(self.langue, "mem_duree_unite", n=DUREE_MAX))):
            ligne.addWidget(element)
        ligne.addStretch()
        disposition.addLayout(ligne)
        libre.clicked.connect(lambda: (duree.setFocus(), duree.selectAll()))
        duree.lineEdit().textEdited.connect(lambda: libre.setChecked(True))
        duree.valueChanged.connect(lambda: libre.setChecked(True))
        boutons = QDialogButtonBox()
        boutons.addButton(t(self.langue, "mem_lancer"), QDialogButtonBox.AcceptRole)
        annuler = boutons.addButton(t(self.langue, "annuler"), QDialogButtonBox.RejectRole)
        boutons.accepted.connect(dialogue.accept)
        boutons.rejected.connect(dialogue.reject)
        disposition.addWidget(boutons)
        annuler.setDefault(True)  # une fois dans la fenêtre : sinon Qt choisit l'autre bouton
        if dialogue.exec_() != QDialog.Accepted:
            return None
        return next((minutes for minutes, case in choix if case.isChecked()), duree.value())

    def choisir_dns(self):
        """Fenêtre de choix des DNS : {"id", "ipv6"}, ou None si annulé.
        Rien n'est présélectionné ; les serveurs muets sont grisés."""
        donnees = self.dns
        if not donnees:
            return None
        dialogue = QDialog(self)
        dialogue.setWindowTitle(t(self.langue, "op_dnschange"))
        dialogue.setMinimumWidth(540)
        disposition = QVBoxLayout(dialogue)
        mode = t(self.langue, "dns_manuel" if donnees["manuel"] else "dns_auto")
        entete = "dns_actuels" if donnees["panne"] else "dns_actuels_ok"
        avis = QLabel(t(self.langue, entete, carte=donnees["carte"], mode=mode)
                      + "\n" + "\n".join(lisible(self.langue, a) for a in donnees["actuels"]))
        avis.setWordWrap(True)
        disposition.addWidget(avis)
        groupe, cases = QButtonGroup(dialogue), {}

        def ajouter(ou, identifiant, nom, temps, possible, blocage, details, raison=None):
            etat = (lisible(self.langue, f"{temps} ms") if temps is not None
                    else "—" if possible else t(self.langue, "dns_muet"))
            if identifiant == donnees["actuel"]:
                etat += "  •  " + t(self.langue, "dns_actuel")
            case = QRadioButton(f"{nom}  —  {etat}")
            case.setEnabled(possible)
            ou.addWidget(case)
            textes = [(blocage, False, possible), ("\n".join(details), True, possible)]
            if raison:  # pourquoi il est grisé : seul texte à rester lisible
                textes.insert(0, (t(self.langue, raison), False, True))
            # ce qui est bloqué se lit en premier, le reste est plus discret
            for texte, discret, actif in textes:
                ligne = QLabel(texte)
                ligne.setObjectName("discret" if discret else "")
                ligne.setWordWrap(True)
                marge = (0, 24) if self.layoutDirection() == Qt.RightToLeft else (24, 0)
                ligne.setContentsMargins(marge[0], 0, marge[1], 6 if discret else 0)
                ligne.setEnabled(actif)  # impossible à choisir : tout son texte est grisé
                ou.addWidget(ligne)
            groupe.addButton(case)
            cases[case] = (identifiant, nom, blocage)

        auto = donnees["auto"]
        ajouter(disposition, "auto", t(self.langue, "dns_automatique"), auto["ms"],
                auto["possible"], t(self.langue, "dns_bloque_box"),
                [t(self.langue, "dns_automatique_desc")])
        onglets, boutons_onglets = QHBoxLayout(), QButtonGroup(dialogue)
        # une seule page visible : la zone qui défile prend sa hauteur, pas celle de la plus longue
        pages = QWidget()
        pile = QVBoxLayout(pages)
        pile.setContentsMargins(0, 0, 0, 0)
        # la fenêtre s'ouvre sur l'onglet du réglage en place
        ouvert = next((c["categorie"] for c in donnees["choix"]
                       if c["id"] == donnees["actuel"]), serveurs_dns.CATEGORIES[0])
        for categorie in serveurs_dns.CATEGORIES:
            titre = t(self.langue, "dns_cat_" + categorie)
            bouton = QPushButton(titre[0].upper() + titre[1:])
            bouton.setObjectName("categorie")
            bouton.setCheckable(True)
            bouton.setAutoDefault(False)
            bouton.setChecked(categorie == ouvert)
            boutons_onglets.addButton(bouton)
            onglets.addWidget(bouton)
            page = QWidget()
            page.setVisible(categorie == ouvert)
            bouton.toggled.connect(page.setVisible)
            liste = QVBoxLayout(page)
            liste.setContentsMargins(0, 0, 0, 0)
            for c in donnees["choix"]:
                if c["categorie"] == categorie:
                    v4 = next(a for a in c["adresses"] if ":" not in a)
                    v6 = next((a for a in c["adresses"] if ":" in a), "")
                    ajouter(liste, c["id"],
                            serveurs_dns.nom_complet(self.langue, c["marque"], c["genre"]),
                            c["ms"], c["ms"] is not None,
                            serveurs_dns.blocage(self.langue, c["bloque"]),
                            [f"{signe} {t(self.langue, cle)}" for signe, cle in
                             (("+", c["avantage"]), ("−", c["inconvenient"])) if cle]
                            + ["   ".join(lisible(self.langue, a) for a in (v4, v6) if a)],
                            c.get("raison"))
            liste.addStretch()
            pile.addWidget(page)
        disposition.addLayout(onglets)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setFrameShape(QScrollArea.NoFrame)
        defilement.setWidget(pages)
        affichage.defiler_au_doigt(defilement)
        disposition.addWidget(defilement)
        if donnees["abime"]:
            alerte = QLabel("⚠️ " + t(self.langue, "dns_abime"))
            alerte.setObjectName("consigne")
            alerte.setWordWrap(True)
            disposition.addWidget(alerte)
        notes = ["dns_v6_inactif"] if donnees["inactif6"] else []
        # ce que « Restaurer mes DNS » remettra : l'original, pas toujours le réglage en place
        garde = "dns_garde_origine" if donnees["garde"] else "dns_garde_actuels"
        for cle in notes + ["dns_annonce", "dns_blocage", garde]:
            note = QLabel(t(self.langue, cle))
            note.setObjectName("discret")
            note.setWordWrap(True)
            disposition.addWidget(note)
        boutons = QDialogButtonBox()
        appliquer = boutons.addButton(t(self.langue, "perso_appliquer"),
                                      QDialogButtonBox.AcceptRole)
        appliquer.setEnabled(False)
        annuler = boutons.addButton(t(self.langue, "annuler"), QDialogButtonBox.RejectRole)
        groupe.buttonClicked.connect(lambda _: appliquer.setEnabled(True))
        boutons.accepted.connect(dialogue.accept)
        boutons.rejected.connect(dialogue.reject)
        disposition.addWidget(boutons)
        annuler.setDefault(True)  # une fois dans la fenêtre : sinon Qt choisit l'autre bouton
        affichage.reserver(dialogue, defilement, 420)
        if dialogue.exec_() != QDialog.Accepted or groupe.checkedButton() is None:
            return None
        identifiant, nom, blocage = cases[groupe.checkedButton()]
        adresses = serveurs_dns.adresses_de(identifiant, donnees["ipv6"])
        question = t(self.langue, "dns_confirmer", nom=nom, carte=donnees["carte"]
                     ) + f"\n{blocage}\n\n" + t(
            self.langue, "dns_est_origine" if identifiant in donnees["retours"] else garde)
        if adresses:
            question += "\n\n" + "\n".join(lisible(self.langue, a) for a in adresses)
        if not oui_non(self, self.windowTitle(), question, self.langue):
            return None
        return {"id": identifiant, "ipv6": donnees["ipv6"]}

    def choisir_composants(self):
        """Options du nettoyage WinSxS, ou None si annulé."""
        dialogue = QDialog(self)
        dialogue.setWindowTitle(t(self.langue, "op_winsxs"))
        dialogue.setMinimumWidth(520)
        disposition = QVBoxLayout(dialogue)
        textes = [t(self.langue, "avis_winsxs")]
        if redemarrage_en_attente():
            textes.insert(0, t(self.langue, "reboot_attente"))
        avis = QLabel("\n\n".join(textes))
        avis.setWordWrap(True)
        disposition.addWidget(avis)
        case = QCheckBox(t(self.langue, "resetbase"))  # décochée par défaut
        disposition.addWidget(case)
        alerte = QLabel("⚠️ " + t(self.langue, "avis_resetbase"))
        alerte.setObjectName("consigne")
        alerte.setWordWrap(True)
        disposition.addWidget(alerte)
        boutons = QDialogButtonBox()
        boutons.addButton(t(self.langue, "nettoyer"), QDialogButtonBox.AcceptRole)
        annuler = boutons.addButton(t(self.langue, "annuler"), QDialogButtonBox.RejectRole)
        boutons.accepted.connect(dialogue.accept)
        boutons.rejected.connect(dialogue.reject)
        disposition.addWidget(boutons)
        annuler.setDefault(True)  # une fois dans la fenêtre : sinon Qt choisit l'autre bouton
        if dialogue.exec_() != QDialog.Accepted:
            return None
        if case.isChecked() and not self.confirmer("confirmer_resetbase"):
            return None
        return {"resetbase": case.isChecked()}

    def choisir_mises_a_jour(self):
        """Retourne les identifiants cochés, ou None si annulé."""
        dialogue = QDialog(self)
        dialogue.setWindowTitle(t(self.langue, "op_upgrade"))
        affichage.dimensionner(dialogue, 780, 550)
        disposition = QVBoxLayout(dialogue)
        avis = QLabel(t(self.langue, "confirmer_upgrade"))
        avis.setWordWrap(True)
        disposition.addWidget(avis)
        liste = affichage.ListeACocher()
        exclus = set(str(preferences().value("maj_exclues", "")).split("|"))
        for nom, ident, ancienne, nouvelle in self.paquets:
            nom = nom_affiche(nom, ancienne)
            texte = f"{nom}    {ancienne}  →  {nouvelle}"
            if self.langue == "ar":
                texte = ligne_arabe(texte)
            if ident in self.a_cibler:  # à cocher soi-même
                texte += f"    ({t(self.langue, 'maj_ciblage')})"
            item = QListWidgetItem(texte, liste)
            item.setData(Qt.UserRole, ident)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked if ident in exclus | set(self.a_cibler)
                               else Qt.Checked)
        disposition.addWidget(liste)
        items = [liste.item(i) for i in range(liste.count())]
        # tailles : la fenêtre s'ouvre aussitôt, elles arrivent au fur et à mesure
        libelles = [item.text() for item in items]
        octets_par_ident = {}
        total = QLabel()
        total.setWordWrap(True)
        disposition.addWidget(total)
        boutons = QDialogButtonBox()
        valider = boutons.addButton(t(self.langue, "mettre_a_jour"), QDialogButtonBox.AcceptRole)
        annuler = boutons.addButton(t(self.langue, "annuler"), QDialogButtonBox.RejectRole)

        def afficher_total():
            coches = [i.data(Qt.UserRole) for i in items if i.checkState() == Qt.Checked]
            total.setText(tailles.resume(
                [octets_par_ident.get(c, "") for c in coches], self.langue))
            valider.setEnabled(bool(coches))

        def recevoir(ident, octets):
            if recherche.arret.is_set():  # réponse arrivée après la fermeture
                return
            octets_par_ident[ident] = octets
            for item, libelle in zip(items, libelles):
                if item.data(Qt.UserRole) == ident:
                    item.setText(f"{libelle}    ·    " + (
                        taille_lisible(octets, self.langue) if octets
                        else t(self.langue, "poids_inconnu")))
            afficher_total()

        liste.itemChanged.connect(lambda _: afficher_total())
        afficher_total()
        recherche = tailles.Recherche()
        recherche.trouvee.connect(recevoir)
        recherche.lancer([(ident, nouvelle) for _, ident, _, nouvelle in self.paquets])
        ligne = QHBoxLayout()
        for cle, etat in (("tout_cocher", Qt.Checked), ("tout_decocher", Qt.Unchecked)):
            bouton = QPushButton(t(self.langue, cle))
            bouton.clicked.connect(
                lambda _, e=etat: [i.setCheckState(e) for i in items])
            ligne.addWidget(bouton)
        ligne.addStretch()
        boutons.accepted.connect(dialogue.accept)
        boutons.rejected.connect(dialogue.reject)
        ligne.addWidget(boutons)
        disposition.addLayout(ligne)
        annuler.setDefault(True)  # une fois dans la fenêtre : sinon Qt choisit l'autre bouton
        reponse = dialogue.exec_()
        recherche.arret.set()
        if reponse != QDialog.Accepted:
            return None
        coches = {i.data(Qt.UserRole) for i in items if i.checkState() == Qt.Checked}
        # mémorise les exclusions, y compris celles de logiciels absents cette fois
        # ceux à cocher soi-même ne sont pas « exclus » : ils sont décochés de toute façon
        vus = {i.data(Qt.UserRole) for i in items} - set(self.a_cibler)
        exclus = (exclus - coches) | (vus - coches)
        preferences().setValue("maj_exclues", "|".join(sorted(exclus - {""})))
        return coches

    def choisir_fichiers(self):
        """Retourne (chemins, corbeille, proposés, en ligne), ou None sans confirmation."""
        dialogue = QDialog(self)
        dialogue.setWindowTitle(t(self.langue, "titre_delete"))
        affichage.dimensionner(dialogue, 950, 600)
        disposition = QVBoxLayout(dialogue)
        avis = QLabel(t(self.langue, "avis_suppr"))
        avis.setWordWrap(True)
        disposition.addWidget(avis)
        en_ligne = parcours.copies_en_ligne([c for _, c in self.fichiers])
        liste = affichage.ListeACocher(chemins=True)
        if en_ligne:
            consigne = QLabel(f"⚠️ {t(self.langue, 'suppr_nuage')}\n{t(self.langue, 'suppr_liberer')}")
            consigne.setObjectName("consigne")
            consigne.setWordWrap(True)
            disposition.addWidget(consigne)
            liste.setIconSize(QSize(16, 16))
            nuage, vide = icones.repere(icones.nuage), icones.repere()
        for octets, chemin in self.fichiers:
            item = QListWidgetItem(
                f"{taille_lisible(octets, self.langue):>10}    {chemin}", liste)
            item.setData(Qt.UserRole, chemin)
            item.setData(Qt.UserRole + 1, str(octets))  # texte : dépasse 32 bits
            item.setToolTip(chemin)
            if en_ligne:
                item.setIcon(nuage if chemin in en_ligne else vide)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
        disposition.addWidget(liste)
        total = QLabel()
        disposition.addWidget(total)
        corbeille = QCheckBox(t(self.langue, "par_corbeille"))
        corbeille.setChecked(True)
        disposition.addWidget(corbeille)
        boutons = QDialogButtonBox()
        valider = boutons.addButton(t(self.langue, "supprimer"), QDialogButtonBox.AcceptRole)
        annuler = boutons.addButton(t(self.langue, "annuler"), QDialogButtonBox.RejectRole)
        boutons.accepted.connect(dialogue.accept)
        boutons.rejected.connect(dialogue.reject)
        disposition.addWidget(boutons)
        annuler.setDefault(True)  # une fois dans la fenêtre : sinon Qt choisit l'autre bouton

        def coches():
            return [liste.item(i) for i in range(liste.count())
                    if liste.item(i).checkState() == Qt.Checked]

        def taille():
            return taille_lisible(sum(int(i.data(Qt.UserRole + 1)) for i in coches()),
                                  self.langue)

        def actualiser(*_):
            total.setText(t(self.langue, "selection", n=len(coches()), taille=taille()))
            valider.setEnabled(bool(coches()))

        liste.itemChanged.connect(actualiser)
        actualiser()
        if dialogue.exec_() != QDialog.Accepted or not coches():
            return None
        chemins = [i.data(Qt.UserRole) for i in coches()]
        question = t(self.langue, "confirmer_corbeille" if corbeille.isChecked()
                     else "confirmer_suppr", n=len(chemins), taille=taille())
        # relu : la fenêtre a pu rester ouverte longtemps
        en_ligne = en_ligne.intersection(chemins) | parcours.copies_en_ligne(chemins)
        n, un = len(en_ligne), "_un" if len(en_ligne) == 1 else ""
        if not oui_non(self, self.windowTitle(), question, self.langue,
                       icone=QMessageBox.Warning, chemins=chemins, non="annuler",
                       avis=t(self.langue, "suppr_en_ligne" + un, n=n) if n else "",
                       accord=t(self.langue, "suppr_accord" + un, n=n) if n else "",
                       en_ligne=en_ligne,
                       oui="bouton_corbeille" if corbeille.isChecked() else "bouton_definitif"):
            return None
        return chemins, corbeille.isChecked(), self.fichiers, en_ligne

    def choisir_nettoyage(self):
        """Retourne les catégories cochées et confirmées, ou None."""
        dialogue = QDialog(self)
        dialogue.setWindowTitle(t(self.langue, "op_purge"))
        affichage.dimensionner(dialogue, 700, 420)
        disposition = QVBoxLayout(dialogue)
        # une ligne grisée ne réagit pas : dire d'emblée quoi faire
        consignes = ["⚠️ " + t(self.langue, "fermer_navigateur", nom=NAVIGATEURS[cle][1])
                     for cle, octets, blocage in self.categories
                     if octets and blocage == "bloque_navigateur"]
        avis = QLabel(t(self.langue, "avis_nettoyage"))
        avis.setWordWrap(True)
        disposition.addWidget(avis)
        if consignes:
            consigne = QLabel("\n".join(consignes))
            consigne.setObjectName("consigne")
            consigne.setWordWrap(True)
            disposition.addWidget(consigne)
        liste = affichage.ListeACocher()
        for cle, octets, blocage in self.categories:
            texte = f"{t(self.langue, 'cat_' + cle)}    {taille_lisible(octets, self.langue)}"
            if blocage:
                texte += f"    ({t(self.langue, blocage)})"
            item = QListWidgetItem(texte, liste)
            item.setData(Qt.UserRole, cle)
            item.setData(Qt.UserRole + 1, str(octets))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            if blocage or not octets:
                item.setFlags(item.flags() & ~Qt.ItemIsEnabled)
        disposition.addWidget(liste)
        total = QLabel()
        disposition.addWidget(total)
        boutons = QDialogButtonBox()
        valider = boutons.addButton(t(self.langue, "nettoyer"), QDialogButtonBox.AcceptRole)
        annuler = boutons.addButton(t(self.langue, "annuler"), QDialogButtonBox.RejectRole)
        boutons.accepted.connect(dialogue.accept)
        boutons.rejected.connect(dialogue.reject)
        disposition.addWidget(boutons)
        annuler.setDefault(True)  # une fois dans la fenêtre : sinon Qt choisit l'autre bouton

        def coches():
            return [liste.item(i) for i in range(liste.count())
                    if liste.item(i).checkState() == Qt.Checked]

        def taille():
            return taille_lisible(sum(int(i.data(Qt.UserRole + 1)) for i in coches()),
                                  self.langue)

        def actualiser(*_):
            total.setText(t(self.langue, "selection_cat", n=len(coches()), taille=taille()))
            valider.setEnabled(bool(coches()))

        liste.itemChanged.connect(actualiser)
        actualiser()
        if dialogue.exec_() != QDialog.Accepted or not coches():
            return None
        noms = "\n".join(t(self.langue, "cat_" + i.data(Qt.UserRole)) for i in coches())
        question = t(self.langue, "confirmer_nettoyage", taille=taille())
        if not oui_non(self, self.windowTitle(), question + "\n\n" + noms,
                       self.langue, icone=QMessageBox.Warning):
            return None
        return {i.data(Qt.UserRole) for i in coches()}

    def enregistrer_journal(self):
        nom = f"log_{datetime.now():%Y-%m-%d_%H%M}.txt"
        chemin, _ = QFileDialog.getSaveFileName(self, "", nom, "TXT (*.txt)")
        if not chemin:
            return
        try:
            with open(chemin, "w", encoding="utf-8-sig") as fichier:
                fichier.write("\n\n".join([self.journal.texte_entier()] + self.rapports))
        except OSError as e:
            QMessageBox.warning(self, "", t(self.langue, "erreur_fichier", e=e))

    def suivre_etape(self, nom):
        self.rang += 1
        self.montrer_compteur()
        self.demarrer_chrono(nom)

    def etapes_comptees(self):
        """Maintenance de plusieurs étapes, sauf si elles sont lues toutes ensemble."""
        return (self.lus is not None and len(self.worker.cles) > 1
                and not LECTURES.issuperset(self.worker.cles))

    def montrer_compteur(self):
        """Étapes qui restent, celle en cours comprise."""
        visible = bool(self.rang and clins_d_oeil() and self.etapes_comptees())
        if visible:
            self.compteur.setText(str(len(self.worker.cles) - self.rang + 1))
        self.compteur.setVisible(visible)

    def demarrer_chrono(self, nom):
        self.etape_nom, self.etape_debut = nom, time.monotonic()
        self.battre()

    def battre(self):
        """Affiche le temps écoulé, puis attend le changement de seconde suivant. Répéter
        « 1000 ms » prendrait un peu de retard à chaque fois, et une seconde finirait par manquer."""
        self.actualiser_statut()
        ecoule = int(1000 * (time.monotonic() - self.etape_debut))
        self.minuterie.start(1010 - ecoule % 1000)

    def actualiser_statut(self):
        minutes, secondes = divmod(int(time.monotonic() - self.etape_debut), 60)
        if self.etat_maj and self.etat_maj.nom:
            texte = self.etat_maj.texte(self.langue, taille_lisible)
        elif self.etapes_comptees():
            texte = t(self.langue, "etape_en_cours", n=self.rang, total=len(self.worker.cles),
                      nom=self.etape_nom)
        else:
            texte = t(self.langue, "en_cours", nom=self.etape_nom)
        texte = f"{texte}  ({minutes:02d}:{secondes:02d})"
        # sur deux lignes si la place manque, mais jamais coupé au milieu d'une information
        self.statut.setText("  ".join([texte, *("•\u00a0\u00a0" + m.replace(" ", "\u00a0")
                                               for m in self.mesure)])
                            + (self.dessous and "\n" + self.dessous))

    def suivre_mesure(self, etape, rang, degres):
        """Élément mesuré par WinSAT et température du disque, à droite de la durée."""
        self.mesure = [t(self.langue, "perf_e_" + etape)] if etape else []
        if rang:
            self.mesure = [t(self.langue, "perf_etape", n=rang, total=len(PARTS),
                             nom=self.mesure[0])]
        if degres is not None:
            self.mesure.append("🌡️ " + t(self.langue, "perf_degres", temp=lisible(
                self.langue, f"{degres}\u00a0°C")))
        self.actualiser_statut()

    def suivre_memoire(self, cycle, essai, erreurs):
        """Cycle à droite de la durée. Le résultat ouvre la deuxième ligne, avant l'essai en
        cours, dont le nom change sans cesse de longueur : il reste ainsi à la même place."""
        self.mesure = [t(self.langue, "mem_cycle", n=cycle)]
        self.dessous = "  •  ".join((
            t(self.langue, "mem_zones", n=entier(self.langue, erreurs)) if erreurs
            else t(self.langue, "mem_aucune"),
            t(self.langue, "perf_etape", n=TESTS.index(essai) + 1, total=len(TESTS),
              nom=t(self.langue, "mem_t_" + essai))))
        self.actualiser_statut()

    def conseils(self, avis, *cles):
        """Une phrase, puis une liste : le détail d'une question. avis : début des clés."""
        # en arabe, une marque invisible aligne aussi à droite une ligne en lettres latines
        puce = "\u200f•  " if self.langue == "ar" else "•  "
        return t(self.langue, avis + "rien") + "\n\n" + "\n".join(
            puce + t(self.langue, avis + cle) for cle in cles)

    def ouvrir_memtest(self):
        if oui_non(self, self.windowTitle(), t(self.langue, "confirmer_memtest"), self.langue,
                   detail=self.conseils("avis_memtest_", "cle", "secure", "bitlocker"),
                   oui="mem_ouvrir_site", non="annuler"):
            maj.ouvrir(maj.PAGE_MEMTEST)

    def montrer_a_voir(self, reglages):
        self.montrer_rangee(self.verifier_reglages, reglages,
                            hosts=self.bouton_hosts, proxy=self.bouton_proxy)

    def montrer_securite(self, points):
        self.montrer_rangee(self.verifier_securite, points,
                            antivirus=self.bouton_antivirus, exclusions=self.bouton_exclusions)

    @staticmethod
    def montrer_rangee(rangee, a_verifier, **boutons):
        """Un bouton par élément à vérifier ; le premier est coloré, comme ailleurs."""
        for cle, bouton in boutons.items():
            bouton.setVisible(cle in a_verifier)
            bouton.setObjectName("principal" if a_verifier and cle == a_verifier[0] else "")
            bouton.style().unpolish(bouton)  # le style dépend du nom
            bouton.style().polish(bouton)
        rangee.setVisible(bool(a_verifier))

    def ouvrir_hosts(self):
        redirections.FenetreHosts(self, self.langue).exec_()

    def ouvrir_exclusions(self):
        securite.FenetreExclusions(self, self.langue).exec_()

    def ouvrir_proxy(self):
        if oui_non(self, t(self.langue, "op_net"), t(self.langue, "confirmer_proxy"), self.langue,
                   detail=self.conseils("avis_proxy_", "couper", "remettre"),
                   oui="proxy_ouvrir", non="annuler"):
            maj.ouvrir(maj.REGLAGES_PROXY)

    def ouvrir_diagnostic_memoire(self):
        """L'outil de Windows demande lui-même quand redémarrer."""
        if not oui_non(self, self.windowTitle(), t(self.langue, "confirmer_mdsched"), self.langue,
                       detail=t(self.langue, "avis_mdsched"), oui="mem_ouvrir", non="annuler"):
            return
        try:
            subprocess.Popen([systeme.outil("mdsched")])
        except OSError as e:
            erreurs.noter(f"Diagnostic de mémoire Windows : {e!r}")
            self.ajouter_log("⚠️ " + t(self.langue, "mem_windows_non"))

    def ouvrir_historique(self):
        """« Nouvelle mesure » ferme la fenêtre : le résultat s'affiche dans le journal."""
        if FenetreHistorique(self, self.langue, couleurs_fenetre()).exec_() == QDialog.Accepted:
            self.lancer(["perf"])

    def suivre_maj(self, evenement):
        if evenement[0] == "debut":
            self.etat_maj = suivi_maj.EtatMaj(evenement[1])
            self.barre.hide()
            self.segments.show()
        elif self.etat_maj:
            self.etat_maj.appliquer(evenement)
        theme = preferences().value("theme", "clair")
        couleurs = palette_journal(theme)
        couleurs["attente"] = THEMES.get(theme, THEMES["clair"])[4]
        self.segments.montrer(self.etat_maj, couleurs)
        self.actualiser_statut()

    def demander_rapport(self):
        """Actualise système, disques et réseau, puis enregistre le rapport."""
        self.rapport_demande = True
        self.lancer(["info", "disks", "net"])

    def enregistrer_rapport(self):
        nom = f"report_{datetime.now():%Y-%m-%d_%H%M}.html"
        chemin, _ = QFileDialog.getSaveFileName(self, "", nom, "HTML (*.html)")
        if not chemin:
            return
        try:
            with open(chemin, "w", encoding="utf-8") as fichier:
                fichier.write(extras.rapport_html(self.langue, self.resultats))
        except OSError as e:
            QMessageBox.warning(self, "", t(self.langue, "erreur_fichier", e=e))
        else:
            self.ajouter_log(t(self.langue, "rapport_ok", chemin=chemin))
            if sys.platform == "win32":
                # par l'Explorateur : le navigateur n'hérite pas des droits administrateur
                try:
                    systeme.explorer(os.path.normpath(chemin))
                except OSError as e:
                    erreurs.noter(f"Ouverture du rapport : {e!r}")

    def montrer_planification(self, tache, messages=()):
        self.tache_mensuelle = tache
        self.nommer_mensuelle()
        self.action_planif.setEnabled(True)
        if messages:
            self.dire_mensuelle(list(messages))

    def nommer_mensuelle(self):
        """Dans ⚙ : la prochaine date à côté de l'option."""
        date = self.tache_mensuelle and mensuelle.annoncer_date(self.langue, self.tache_mensuelle)
        self.action_planif.setText(t(self.langue, "planif") + "…" + (
            "\t" + t(self.langue, "mens_menu", quand=date) if date else ""))
        self.action_planif.setChecked(bool(self.tache_mensuelle))

    def dire_mensuelle(self, messages):
        """Dans le journal, mais jamais au milieu du résultat d'une opération."""
        if self.worker and self.worker.isRunning():
            QTimer.singleShot(500, lambda: self.dire_mensuelle(messages))
            return
        self.ajouter_titre(t(self.langue, "planif"))
        for message in messages:
            self.ajouter_log(message)

    def montrer_mensuelle(self):
        """Maintenance mensuelle en cours, interrompue, ou à regarder : dit une seule fois. Le
        bouton d'une réparation conseillée, lui, reste jusqu'à ce qu'elle soit faite."""
        messages = [mensuelle.interrompue(self.langue, preferences())]
        if mensuelle.ouvert(mensuelle.VERROU_AUTO):
            messages.append("🔵 " + t(self.langue, "mens_en_fond"))
        messages.append(str(preferences().value("mensuelle/bilan", "") or ""))
        preferences().remove("mensuelle/bilan")
        self.montrer_reparations()
        if messages[-1]:
            conseil = self.conseil_reparation()
            messages[-1] += "\n💡 " + conseil if conseil else ""
        messages = [m for m in messages if m]
        if messages:
            self.dire_mensuelle(messages)

    def a_reparer(self):
        """Étapes de la maintenance mensuelle dont la réparation est conseillée."""
        lues = str(preferences().value("mensuelle/reparer", "") or "").split(",")
        return [cle for cle in ("chkdsk", "dism", "sfc") if cle in lues]

    def conseil_reparation(self):
        """Quelle réparation lancer, et dans quel ordre."""
        cles = self.a_reparer()
        disque, windows = (t(self.langue, c).lstrip("🛠 ") for c in ("op_repair", "reparer_windows"))
        if cles == ["chkdsk"]:
            return t(self.langue, "mens_conseil_un", nom=disque)
        if "chkdsk" in cles:
            return t(self.langue, "mens_conseil_deux", disque=disque, windows=windows)
        return t(self.langue, "mens_conseil_un", nom=windows) if cles else ""

    def montrer_reparations(self, resultats=()):
        """resultats : [(étape, réussie)] de ce qui vient d'être lancé, et qui règle un problème."""
        cles = self.a_reparer()
        faites = {{"repair": "chkdsk"}.get(cle, cle) for cle, succes in resultats if succes}
        restantes = [cle for cle in cles if cle not in faites]
        if restantes != cles:
            preferences().setValue("mensuelle/reparer", ",".join(restantes))
        if "chkdsk" in restantes:
            self.reparer.show()
        self.reparer_windows.setVisible(bool({"dism", "sfc"} & set(restantes)))

    def regler_mensuelle(self):
        """Activer, modifier ou désactiver : la case de ⚙ montre toujours l'état réel."""
        tache = self.tache_mensuelle
        self.nommer_mensuelle()  # le clic a changé la case
        refus = None
        if not tache and not mensuelle.emplacement_protege():
            refus = "planif_refus"
        elif not tache and mensuelle.autre_compte():
            refus = "mens_compte"
        if refus:
            QMessageBox.information(self, self.windowTitle(), t(self.langue, refus))
            return
        choix = self.choisir_mensuelle(tache)
        if choix is None:
            return
        if choix == ():
            reussi = mensuelle.supprimer()
            if reussi:  # l'activer de nouveau repart de zéro
                for cle in ("mois", "faite", "essais", "en_cours", "ouverte"):
                    preferences().remove("mensuelle/" + cle)
                self.montrer_planification(None)
        else:
            jour, heure = choix
            # une copie ouverte ailleurs que dans « Program Files » garde le .exe de la tâche
            programme = None if mensuelle.emplacement_protege() else (
                tache.programme if tache and tache.complete and tache.version
                and mensuelle.protege(tache.programme) else "")
            if programme == "":
                QMessageBox.information(self, self.windowTitle(), t(self.langue, "planif_refus"))
                return
            nouvelle = mensuelle.enregistrer(self.langue, jour, heure, self.date_mensuelle(
                tache, jour, heure)[0], programme)
            reussi = nouvelle is not None
            if reussi:
                preferences().remove("mensuelle/reglee")  # réglage des versions précédentes
                self.montrer_planification(nouvelle)
        if not reussi:
            QMessageBox.warning(self, self.windowTitle(), t(self.langue, "planif_erreur"))

    def date_mensuelle(self, tache, jour, heure):
        """(prochaine date, celle de ce mois est déjà faite) pour ce jour et cette heure."""
        if tache and tache.prevue and (jour, heure) == (tache.jour, tache.heure):
            return tache.prevue, False  # rien ne change, pas même un rattrapage attendu
        maintenant, fait = datetime.now(), mensuelle.mois_fait(preferences(), tache)
        date = mensuelle.prochaine(jour, heure, maintenant, fait)
        return date, date != mensuelle.prochaine(jour, heure, maintenant)

    def choisir_mensuelle(self, tache):
        """(jour, heure), () pour désactiver, ou None si annulé."""
        dialogue = QDialog(self)
        dialogue.setWindowTitle(t(self.langue, "planif"))
        dialogue.setMinimumWidth(500)
        disposition = QVBoxLayout(dialogue)
        disposition.setSpacing(9)

        def texte(contenu, nom=""):
            etiquette = QLabel(contenu)
            etiquette.setObjectName(nom)
            etiquette.setWordWrap(True)
            disposition.addWidget(etiquette)
            return etiquette

        texte(t(self.langue, "mens_texte"))
        texte(t(self.langue, "mens_texte_2"))
        jour = Nombre(tache.jour if tache else mensuelle.JOUR, mensuelle.JOUR_MAX)
        heure = Heure(tache.heure if tache else mensuelle.HEURE)
        grille = QGridLayout()
        grille.setHorizontalSpacing(6)
        grille.setVerticalSpacing(8)
        for rang, (champ, nom, unite) in enumerate((
                (jour, "mens_jour", t(self.langue, "mens_jour_unite", n=mensuelle.JOUR_MAX)),
                (heure, "mens_heure", t(self.langue, "mens_heure_unite")))):
            champ.setFixedWidth(70)
            moins, plus = champ.boutons
            etiquette = QLabel(t(self.langue, nom))
            etiquette.setBuddy(champ)
            for colonne, element in enumerate((etiquette, moins, champ, plus, QLabel(unite))):
                grille.addWidget(element, rang, colonne)
        grille.setColumnStretch(5, 1)
        disposition.addLayout(grille)
        suite = texte("", "prochaine")
        suite.setTextFormat(Qt.RichText)

        def actualiser():
            date, deja = self.date_mensuelle(tache, jour.value(), heure.value())
            date = (t(self.langue, "mens_bientot") if date <= datetime.now()
                    else mensuelle.quand(self.langue, date))
            suite.setText(f"<b>{escape(t(self.langue, 'mens_prochaine', quand=date))}</b>"
                          + (" " + escape(t(self.langue, "mens_deja")) if deja else ""))

        for champ in (jour, heure):
            champ.valueChanged.connect(actualiser)
        actualiser()
        texte(t(self.langue, "mens_plus_tard"), "discret")
        ligne, boutons = QHBoxLayout(), QDialogButtonBox()
        if tache:
            desactiver = QPushButton(t(self.langue, "mens_desactiver"))
            desactiver.setAutoDefault(False)
            desactiver.clicked.connect(lambda: dialogue.done(2))
            ligne.addWidget(desactiver)
        ligne.addStretch()
        boutons.addButton(t(self.langue, "mens_enregistrer" if tache else "mens_activer"),
                          QDialogButtonBox.AcceptRole)
        annuler = boutons.addButton(t(self.langue, "annuler"), QDialogButtonBox.RejectRole)
        boutons.accepted.connect(dialogue.accept)
        boutons.rejected.connect(dialogue.reject)
        ligne.addWidget(boutons)
        disposition.addLayout(ligne)
        annuler.setDefault(True)  # une fois dans la fenêtre : sinon Qt choisit l'autre bouton
        reponse = dialogue.exec_()
        if reponse == 2:
            return ()
        return (jour.value(), heure.value()) if reponse == QDialog.Accepted else None

    def avancement(self, valeur):
        """Une valeur négative signale une étape de durée inconnue."""
        maximum = 0 if valeur < 0 else 100  # plage 0-0 : barre animée
        if self.barre.maximum() != maximum:
            self.barre.setRange(0, maximum)
            if self.taches:
                self.taches.setRange(0, maximum)
        if valeur >= 0:
            self.barre.setValue(valeur)

    def activer(self, libre):
        self.bouton_rapport.setEnabled(libre)
        self.effacer.setEnabled(libre)
        if self.taches:
            self.taches.setValue(0)
            self.taches.setVisible(not libre)
        self.reparer.setEnabled(libre)
        self.reparer_windows.setEnabled(libre)
        self.bouton_reseau.setEnabled(libre)
        self.verifier_reglages.setEnabled(libre)
        self.verifier_securite.setEnabled(libre)
        self.confirmer_memoire.setEnabled(libre)
        self.restaurer_dns.setEnabled(libre)
        self.maj.setEnabled(libre)
        self.nettoyer.setEnabled(libre)
        if libre:
            if self.a_feter:
                QTimer.singleShot(300, self.feter)
            self.minuterie.stop()
            self.traduire()  # actualise les dates de dernière exécution
        for bouton in self.boutons:
            bouton.setEnabled(libre)
        self.annuler.setEnabled(not libre)
        self.progression.setVisible(not libre)

    def demander_arret(self):
        self.worker.requestInterruption()
        self.annuler.setEnabled(False)
        if self.worker.cles not in ARRET_IMMEDIAT:
            self.ajouter_log(t(self.langue, "arret_demande"))

    def conclure_maintenance(self, resultats):
        """Bilan dans le journal et en bas de la fenêtre. Rend sa première phrase."""
        titres = {c: t(self.langue, "op_" + c) for c in self.lus}
        faites = [(icone, nom) for nom, _, icone in resultats]
        # un problème déjà lu compte aussi, même si l'étape n'a pas été refaite
        points = [(i, n) for i, n in [(self.resultats[c][1], titres[c]) for c in self.lus] + faites
                  if i in ("⚠️", "❌")]
        total = len(self.worker.cles)
        self.fin = len(faites) == total, len(points), time.monotonic() - self.debut
        # menée à son terme, et pas pour une lecture ou le seul cache DNS : une étape lancée
        # à part, ou une maintenance arrêtée, ne repousse pas le rappel des 30 jours
        if self.fin[0] and any(cle in MAINTENANCE - {"dns"} and succes is not False
                               for cle, (_, succes, _) in zip(self.worker.cles, resultats)):
            dater_maintenance()
        self.ajouter_titre(t(self.langue, "bilan"))
        self.ajouter_log(tableau.bilan_maintenance(
            self.langue, points, len(faites), total, titres.values(), self.fin[2]))
        self.a_feter = self.fin[0] and not points
        if self.a_feter:
            self.ecrire("\u00a0" * 6 + t(self.langue, "clin_fin"), "clin")
        self.fin_maintenance.setText(tableau.phrase_fin(self.langue, *self.fin))
        self.fin_maintenance.show()
        return tableau.phrase_fin(self.langue, *self.fin[:2])

    def afficher_bilan(self, resultats):
        self.statut.setText(t(self.langue, "pret"))
        texte = "\n".join(f"{icone} {nom}" for nom, _, icone in resultats)
        if self.lus is not None:
            texte = f"{self.conclure_maintenance(resultats)}\n\n{texte}".strip()
        if self.worker.erreurs is not None:
            self.reparer.setVisible(self.worker.erreurs)
        self.montrer_reparations([
            (cle, succes or (cle == "chkdsk" and self.worker.erreurs is False))
            for cle, (_, succes, _) in zip(self.worker.cles, resultats)])
        if self.worker.dns_restaurable is not None:
            self.restaurer_dns.setVisible(self.worker.dns_restaurable)
        if self.worker.cles == ["dnstool"]:
            if self.worker.dns:  # None avec un VPN ou un réglage illisible
                self.dns = self.worker.dns
                QTimer.singleShot(200, lambda: self.lancer(["dnschange"], outil=True))
            return
        if self.worker.reseau is not None:
            self.suite_reseau = self.worker.reseau
            self.dns = self.worker.dns
            if self.suite_reseau:
                self.bouton_reseau.setText(t(self.langue, "op_" + self.suite_reseau))
            self.bouton_reseau.setVisible(bool(self.suite_reseau))
        if self.worker.a_voir is not None:
            self.montrer_a_voir(self.worker.a_voir)
        if self.worker.securite is not None:
            self.montrer_securite(self.worker.securite)
        if self.worker.erreur_memoire is not None:
            self.confirmer_memoire.setVisible(self.worker.erreur_memoire)
        if self.worker.maj is not None:
            self.maj.setVisible(self.worker.maj)
            self.paquets, self.a_cibler = self.worker.paquets, self.worker.a_cibler
        if self.worker.fichiers is not None:
            self.fichiers = self.worker.fichiers
            self.nettoyer.setVisible(bool(self.fichiers))
        if "repair" in self.worker.cles and all(ok for _, ok, _ in resultats):
            self.reparer.hide()
        if self.worker.cles == ["preview"]:
            if self.worker.categories:  # None si l'analyse a été annulée
                self.categories = self.worker.categories
                QTimer.singleShot(200, lambda: self.lancer(["purge"]))
            return
        if self.rapport_demande:
            self.rapport_demande = False
            # après la fin du thread, pour que l'interface soit réactivée
            QTimer.singleShot(200, self.enregistrer_rapport)
            return
        if self.worker.abandon:
            return  # l'utilisateur vient de choisir l'arrêt
        longue = (LONGUES & set(self.worker.cles)
                  or time.monotonic() - self.debut > 60)
        if not (longue and self.action_notif.isChecked()):
            return  # le journal suffit
        self.signaler(t(self.langue, "bilan"), texte)
        QMessageBox.information(self, t(self.langue, "bilan"),
                                texte or t(self.langue, "aucune"))

    def proteger(self, actif):
        """Signale à Windows qu'il ne faut pas fermer la session maintenant."""
        self.en_reparation = actif
        if sys.platform != "win32":
            return
        hwnd = wintypes.HWND(int(self.winId()))
        if actif:
            ctypes.windll.user32.ShutdownBlockReasonCreate(
                hwnd, ctypes.c_wchar_p(t(self.langue, "occupe_critique")))
        else:
            ctypes.windll.user32.ShutdownBlockReasonDestroy(hwnd)

    def nativeEvent(self, type_, message):
        if sys.platform == "win32" and self.en_reparation and type_ == b"windows_generic_MSG":
            if wintypes.MSG.from_address(int(message)).message == 0x11:  # WM_QUERYENDSESSION
                return True, 0
        return super().nativeEvent(type_, message)

    def closeEvent(self, event):
        occupe = bool(self.worker and self.worker.isRunning())
        if occupe and not FERMABLES.issuperset(self.worker.cles):
            QMessageBox.warning(self, t(self.langue, "occupe_titre"),
                                t(self.langue, "occupe_critique" if self.en_reparation else "occupe"))
            event.ignore()
        else:
            if occupe:  # simple lecture : rien n'est perdu
                self.worker.abandonner()
            preferences().setValue("geometrie", self.saveGeometry())
            preferences().setValue("geometrie_echelle", affichage.echelle())
            affichage.laisser_finir(self.verification)
            self.notification.retirer()  # rien ne reste après la fermeture
            event.accept()


def relancer_en_admin():
    arguments = subprocess.list2cmdline([os.path.abspath(sys.argv[0])] + sys.argv[1:])
    code = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, arguments, None, 1)
    return code > 32


def dater_maintenance():
    """« Dernière maintenance » : après « Lancer la maintenance » ou la maintenance mensuelle."""
    preferences().setValue("maintenance", datetime.now().isoformat())


def noter_icone(cle, icone):
    date = f"{datetime.now():%d/%m %H:%M}"
    preferences().setValue(f"dernier/{cle}", f"{date} {icone}")


class MaintenanceEnFond(QThread):
    """La maintenance mensuelle, pendant que la boucle de Qt s'occupe des notifications."""
    annonce = pyqtSignal(str)
    etape = pyqtSignal(str)
    faite = False

    def run(self):
        reglages = preferences()

        def annoncer(texte, garder=""):
            if garder:  # lu à la prochaine ouverture, notification affichée ou non
                reglages.setValue("mensuelle/bilan", garder)
                reglages.sync()
            self.annonce.emit(texte)

        self.faite = mensuelle.maintenance_auto(reglages.value("langue", "en"), reglages,
                                                noter_icone, annoncer, self.etape.emit)


def maintenance_en_fond():
    """Lancée par le Planificateur de tâches : des notifications et, pendant le travail seulement,
    le logo animé près de l'horloge. Jamais de fenêtre."""
    app = QApplication(sys.argv[:1])
    notification, fil = Notification(chemin_ressource("icone.ico")), MaintenanceEnFond()
    logo = LogoAnime()

    def annoncer(texte):
        if preferences().value("notifications", "oui") == "oui":
            notification.montrer("k1rOuX Maintenance Tool", texte)

    def conclure():
        logo.retirer()
        if fil.faite:
            dater_maintenance()
        if notification.duree.isActive():  # la dernière reste lisible jusqu'au bout
            notification.finie.connect(app.quit)
        else:
            app.quit()

    fil.annonce.connect(annoncer, Qt.QueuedConnection)
    fil.etape.connect(logo.montrer, Qt.QueuedConnection)
    fil.finished.connect(conclure, Qt.QueuedConnection)
    fil.start()
    app.exec_()
    logo.retirer()
    notification.retirer()
    if fil.isRunning():  # Windows s'éteint : des contrôles seulement, rien à terminer
        os._exit(0)


def quitter(code, travail):
    """Une lecture que Windows ne rend pas, même arrêtée, ne retient pas la fermeture."""
    limite = time.monotonic() + 3
    for fil in filter(None, [travail, *affichage.FILS]):
        if not fil.wait(max(0, int(1000 * (limite - time.monotonic())))):
            os._exit(code)
    sys.exit(code)


def main():
    erreurs.installer()
    systeme.fiabiliser_environnement()  # avant Qt et avant tout outil de Windows
    if "--auto" in sys.argv:  # tâche planifiée : ni fenêtre ni demande d'élévation
        maintenance_en_fond()
        return
    if sys.platform == "win32" and not est_admin() and relancer_en_admin():
        return
    affichage.suivre_echelle()  # avant QApplication, sinon sans effet
    # doit exister avant tout widget ; sans les options reçues : « -platformpluginpath » ferait
    # charger par Qt le code d'un autre programme, avec les droits d'administrateur
    app = QApplication(sys.argv[:1])
    app.setAttribute(Qt.AA_DisableWindowContextHelpButton)  # « ? » sans aide derrière
    if sys.platform == "win32":  # icône propre dans la barre des tâches
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("k1rOuX.MaintenanceTool")
    app.setWindowIcon(QIcon(chemin_ressource("icone.ico")))
    app.setStyle("Fusion")
    langue = langue_initiale()
    orienter(langue)
    perso.charger(preferences(), THEMES, COULEURS_JOURNAL)
    if not preferences().contains("theme"):  # premier lancement : suivre Windows
        preferences().setValue("theme", theme_windows())
    appliquer_theme(preferences().value("theme", "clair"))
    if sys.platform != "win32" or not est_admin():
        QMessageBox.critical(None, t(langue, "droits_titre"),
                             t(langue, "droits"))
        return
    noyau = ctypes.WinDLL("kernel32", use_last_error=True)
    verrou = noyau.CreateMutexW(None, False, mensuelle.VERROU)
    # 183 : le verrou existe déjà ; sans verrou (accès refusé), même conclusion
    if not verrou or ctypes.get_last_error() == 183:
        QMessageBox.information(None, "k1rOuX Maintenance Tool", t(langue, "deja"))
        return
    demarrage.proteger()  # avant tout le reste : personne d'autre ne peut plus les choisir
    serveurs_dns.proteger()
    titres = TitresColores(app)
    app.installEventFilter(titres)
    fenetre = MainWindow()
    fenetre.show()
    if not fenetre.taille_retrouvee:  # première ouverture : taille réaffirmée
        fenetre.resize(*fenetre.taille_depart)
    fenetre.accueillir()
    fenetre.montrer_mensuelle()
    QTimer.singleShot(1200, fenetre.demander_maj)
    if fenetre.action_demarrage.isChecked():
        # après le premier affichage, pour ne pas retarder la fenêtre
        QTimer.singleShot(300, lambda: fenetre.lancer(["disks", "events", "drivers"]))
    quitter(app.exec_(), fenetre.worker)


if __name__ == "__main__":
    main()
