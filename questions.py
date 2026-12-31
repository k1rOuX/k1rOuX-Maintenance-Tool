"""Confirmations Oui / Non. Les boutons prennent les textes de l'application : Qt
n'en a pas pour toutes les langues, et ses raccourcis coupent les lettres arabes."""
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QLabel, QMessageBox, QSizePolicy

import affichage
from langues import t

LARGEUR = 440  # place d'un chemin, moins sur un petit écran
AFFICHES = 15  # chemins montrés dans une confirmation


def oui_non(parent, titre, texte, langue, defaut_oui=False, icone=QMessageBox.Question,
            detail="", avis="", chemins=(), oui="oui", non="non"):
    """True si l'utilisateur répond oui. « Non » est proposé sauf demande contraire,
    et toujours retenu si la fenêtre est fermée avec Échap.
    oui, non : clés des textes des boutons. Avec un détail, le texte devient un titre.
    avis : avertissement mis en valeur sous le texte, comme dans les fenêtres de choix.
    chemins : fichiers concernés, un par ligne, raccourcis au milieu et entiers au survol."""
    boite = QMessageBox(icone, titre, texte, QMessageBox.Yes | QMessageBox.No, parent)
    if detail:
        boite.setText(f"<b>{texte}</b>")
        boite.setInformativeText(detail)
    elif avis:
        boite.setInformativeText("⚠️ " + avis)
        consigne = boite.findChild(QLabel, "qt_msgbox_informativelabel")
        consigne.setObjectName("consigne")
        consigne.setContentsMargins(0, 0, 0, 0)  # le style a déjà les siennes
        consigne.setAlignment(consigne.alignment() | Qt.AlignVCenter)
        consigne.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
    if chemins:
        zone = boite.findChild(QLabel, "qt_msgbox_label")
        boite.ensurePolished()  # la fenêtre d'abord : Windows peut lui donner sa propre police
        zone.ensurePolished()
        mesures = zone.fontMetrics()
        place = min(LARGEUR, affichage.place(parent)[0] - 160)  # icône et marges
        courts = [mesures.elidedText(affichage.abreger(c, place, mesures.horizontalAdvance),
                                     Qt.ElideMiddle, place) for c in chemins[:AFFICHES]]
        # sans cela, Qt couperait un chemin après « C: »
        zone.setMinimumWidth(max(map(mesures.horizontalAdvance, courts)) + 4)
        suite = ["…"] if len(chemins) > AFFICHES else []
        boite.setText("\n".join([texte, "", *courts, *suite]))
        zone.setToolTip("\n".join([*chemins[:AFFICHES], *suite]))
    boite.button(QMessageBox.Yes).setText(t(langue, oui))
    boite.button(QMessageBox.No).setText(t(langue, non))
    boite.setDefaultButton(QMessageBox.Yes if defaut_oui else QMessageBox.No)
    boite.setEscapeButton(QMessageBox.No)
    return boite.exec_() == QMessageBox.Yes
