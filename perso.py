"""Thème personnalisé : mémorisation des couleurs et fenêtre de réglage."""
import re

from PyQt5.QtCore import QPoint, Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout,
    QLabel, QPushButton, QVBoxLayout,
)

from langues import t

INTERFACE = ("fond", "zone", "texte", "discret", "bord", "accent", "barre")
JOURNAL = ("titre", "ok", "erreur", "alerte")
CHAMPS = INTERFACE + JOURNAL


def luminance(couleur):
    valeurs = [int(couleur[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, v, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in valeurs]
    return 0.2126 * r + 0.7152 * v + 0.0722 * b


def contraste(a, b):
    """De 1 (identiques) à 21 (noir sur blanc)."""
    clair, sombre = sorted((luminance(a), luminance(b)), reverse=True)
    return (clair + 0.05) / (sombre + 0.05)


def couleur_info(fond):
    """Bleu des informations, le même sens quel que soit l'accent du thème."""
    bleus = ("#64b5f6", "#0d47a1")  # pour fond sombre, pour fond clair
    meilleur = max(bleus, key=lambda c: contraste(c, fond))
    if contraste(meilleur, fond) >= 3:
        return meilleur
    # fond personnalisé moyen ou bleu : nuances extrêmes
    return max(("#e3f2fd", "#06245c"), key=lambda c: contraste(c, fond))


def melange(couleur, fond, part=0.45):
    """La couleur atténuée vers le fond : part de la couleur d'origine conservée."""
    return "#" + "".join(
        f"{round(int(couleur[i:i + 2], 16) * part + int(fond[i:i + 2], 16) * (1 - part)):02x}"
        for i in (1, 3, 5))


TEINTE = 0.1  # fond des consignes : plus forte, elle gêne la lecture dans le thème « Sépia »


def style_consigne(alerte, fond):
    """Avertissement ⚠️ d'une fenêtre : couleur des alertes, sur fond teinté."""
    return (f"QLabel#consigne {{ color:{alerte}; background:{melange(alerte, fond, TEINTE)};"
            f" border:1px solid {melange(alerte, fond)}; border-radius:6px; padding:6px 8px; }}")


def texte_sur(fond):
    """Blanc, sauf sur une couleur trop claire pour qu'il reste lisible."""
    return "#ffffff" if contraste(fond, "#ffffff") >= 3 else "#000000"


def couleurs_de(theme, themes, journaux):
    return {**dict(zip(INTERFACE, themes[theme])), **journaux[theme]}


def installer(couleurs, themes, journaux):
    themes["perso"] = tuple(couleurs[c] for c in INTERFACE)
    journaux["perso"] = {c: couleurs[c] for c in JOURNAL}


def charger(preferences, themes, journaux):
    """Couleurs enregistrées ; à défaut, celles du thème sombre."""
    couleurs = couleurs_de("sombre", themes, journaux)
    for champ in CHAMPS:
        valeur = str(preferences.value(f"perso/{champ}", ""))
        if re.fullmatch(r"#[0-9a-fA-F]{6}", valeur):
            couleurs[champ] = valeur
    installer(couleurs, themes, journaux)


def enregistrer(preferences, couleurs):
    for champ in CHAMPS:
        preferences.setValue(f"perso/{champ}", couleurs[champ])


class DialogueCouleurs(QDialog):
    def __init__(self, parent, langue, depart, themes, journaux):
        super().__init__(parent)
        self.langue, self.themes, self.journaux = langue, themes, journaux
        self.couleurs = couleurs_de(depart, themes, journaux)
        self.setWindowTitle(t(langue, "perso_titre"))
        # couleurs fixes, héritées par le sélecteur : lisible quel que soit le thème
        self.setStyleSheet(
            "QWidget { background:#f3f4f6; color:#1f2328; }"
            "QPushButton, QComboBox { background:#ffffff; border:1px solid #9aa0a8;"
            " border-radius:5px; padding:5px 10px; }"
            # touche Entrée : signalée comme ailleurs, avec l'accent du thème « Clair »
            "QPushButton:default { background:#1976d2; color:#ffffff; border-color:#1976d2; }"
            "QPushButton:disabled { background:#ffffff; color:#9aa0a8; border-color:#9aa0a8; }"
            + style_consigne(journaux["clair"]["alerte"], "#f3f4f6"))
        principal = QVBoxLayout(self)

        ligne = QHBoxLayout()
        ligne.addWidget(QLabel(t(langue, "perso_base")))
        self.base = QComboBox()
        self.base.addItem("—", None)
        for nom in themes:
            if nom != "perso":
                self.base.addItem(t(langue, nom), nom)
        self.base.activated.connect(self.partir_de)
        ligne.addWidget(self.base, 1)
        principal.addLayout(ligne)

        colonnes = QHBoxLayout()
        self.pastilles = {}
        for titre, champs in (("perso_interface", INTERFACE), ("perso_journal", JOURNAL)):
            grille = QGridLayout()
            grille.addWidget(QLabel(f"<b>{t(langue, titre)}</b>"), 0, 0, 1, 2)
            for i, champ in enumerate(champs, 1):
                grille.addWidget(QLabel(t(langue, "c_" + champ)), i, 0)
                pastille = self.pastilles[champ] = QPushButton()
                pastille.setMinimumWidth(90)
                pastille.setAutoDefault(False)
                pastille.clicked.connect(lambda _, c=champ: self.choisir(c))
                grille.addWidget(pastille, i, 1)
            grille.setRowStretch(len(champs) + 1, 1)
            colonnes.addLayout(grille)

        apercu = QVBoxLayout()
        apercu.addWidget(QLabel(f"<b>{t(langue, 'perso_apercu')}</b>"))
        self.cadre = QLabel()
        self.cadre.setTextFormat(Qt.RichText)
        self.cadre.setMinimumWidth(280)
        self.cadre.setAlignment(Qt.AlignTop)
        apercu.addWidget(self.cadre, 1)
        colonnes.addLayout(apercu, 1)
        principal.addLayout(colonnes)

        self.avis = QLabel()
        self.avis.setObjectName("consigne")
        place = self.avis.sizePolicy()
        place.setRetainSizeWhenHidden(True)  # la fenêtre ne bouge pas quand il apparaît
        self.avis.setSizePolicy(place)
        self.avis.setWordWrap(True)
        principal.addWidget(self.avis)
        boutons = QDialogButtonBox()
        self.valider = boutons.addButton(t(langue, "perso_appliquer"),
                                         QDialogButtonBox.AcceptRole)
        boutons.addButton(t(langue, "annuler"), QDialogButtonBox.RejectRole)
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        principal.addWidget(boutons)
        self.actualiser()

    def partir_de(self, index):
        theme = self.base.itemData(index)
        if theme:
            self.couleurs = couleurs_de(theme, self.themes, self.journaux)
            self.actualiser()

    def choisir(self, champ):
        """L'aperçu suit la couleur pendant qu'on la choisit ; Annuler la rétablit."""
        avant, base = self.couleurs[champ], self.base.currentIndex()
        # version Qt du sélecteur : elle suit le thème et la langue de l'appli
        selecteur = QColorDialog(QColor(avant), self)
        selecteur.setOption(QColorDialog.DontUseNativeDialog)
        selecteur.setWindowTitle(t(self.langue, "c_" + champ))

        def essayer(couleur):
            if couleur.isValid():
                self.couleurs[champ] = couleur.name()
                self.actualiser()

        selecteur.currentColorChanged.connect(essayer)
        self.degager(selecteur)
        if selecteur.exec_() == QDialog.Accepted:
            essayer(selecteur.selectedColor())
            if self.couleurs[champ] != avant:
                self.base.setCurrentIndex(0)
        else:
            self.couleurs[champ] = avant
            self.base.setCurrentIndex(base)
            self.actualiser()

    def degager(self, selecteur):
        """Place le sélecteur à gauche de l'aperçu pour ne pas le masquer."""
        selecteur.adjustSize()
        apercu = self.cadre.mapToGlobal(QPoint(0, 0))
        ecran = QApplication.screenAt(apercu) or QApplication.primaryScreen()
        zone = ecran.availableGeometry()
        x = max(zone.left(), apercu.x() - selecteur.sizeHint().width() - 20)
        y = max(zone.top(), min(apercu.y(), zone.bottom() - selecteur.sizeHint().height() - 40))
        selecteur.move(x, y)

    def actualiser(self):
        c = self.couleurs
        for champ, pastille in self.pastilles.items():
            pastille.setText(c[champ])
            pastille.setStyleSheet(
                f"background:{c[champ]}; color:{texte_sur(c[champ])};"
                " border:1px solid #9aa0a8; border-radius:5px; padding:5px 10px;")

        def bloc(fond, texte, contenu):
            return (f'<table width="100%" cellpadding="6" bgcolor="{fond}">'
                    f'<tr><td><font color="{texte}">{contenu}</font></td></tr></table>')

        journal = "<br>".join(
            f'<font color="{c[r]}">{t(self.langue, "c_" + r)}</font>' for r in JOURNAL)
        self.cadre.setStyleSheet(
            f"background:{c['fond']}; border:2px solid {c['bord']}; padding:8px;")
        self.cadre.setText(
            bloc(c["accent"], texte_sur(c["accent"]), f"<b>{t(self.langue, 'complet')}</b>")
            + "<br>"
            + bloc(c["zone"], c["texte"],
                   f"{t(self.langue, 'op_disks')}<br>"
                   f'<font color="{c["discret"]}">24/12 09:00</font>')
            + "<br>" + bloc(c["zone"], c["texte"], f"{journal}<br>{t(self.langue, 'pret')}")
            + "<br>" + bloc(c["barre"], texte_sur(c["barre"]), "75 %"))

        principal = min(contraste(c["texte"], c["fond"]), contraste(c["texte"], c["zone"]))
        faibles = [champ for champ in ("texte", "discret") + JOURNAL
                   if min(contraste(c[champ], c["zone"]),
                          contraste(c[champ], c["fond"]) if champ == "texte" else 21) < 3]
        noms = ", ".join(t(self.langue, "c_" + champ) for champ in faibles)
        self.avis.setText(t(self.langue, "perso_contraste", noms=noms) if faibles else "")
        self.avis.setVisible(bool(faibles))
        # un texte principal illisible empêcherait de revenir en arrière par le menu
        self.valider.setEnabled(principal >= 2)
