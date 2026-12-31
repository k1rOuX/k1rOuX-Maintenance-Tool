"""Confirmations Oui / Non. Les boutons prennent les textes de l'application : Qt
n'en a pas pour toutes les langues, et ses raccourcis coupent les lettres arabes."""
from html import escape

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QCheckBox, QLabel, QMessageBox, QSizePolicy

import affichage
import icones
from langues import t

LARGEUR = 440  # place d'un chemin, moins sur un petit écran
AFFICHES = 15  # chemins montrés dans une confirmation


def oui_non(parent, titre, texte, langue, defaut_oui=False, icone=QMessageBox.Question,
            detail="", avis="", chemins=(), en_ligne=(), accord="", oui="oui", non="non"):
    """True si l'utilisateur répond oui. « Non » est proposé sauf demande contraire,
    et toujours retenu si la fenêtre est fermée avec Échap.
    oui, non : clés des textes des boutons. Avec un détail, le texte devient un titre.
    avis : avertissement mis en valeur sous le texte, comme dans les fenêtres de choix.
    chemins : fichiers concernés, un par ligne, raccourcis au milieu et entiers au survol.
    en_ligne : ceux qui disparaîtront aussi en ligne ; en premier, signalés par un nuage.
    accord : case à cocher, sans laquelle « oui » reste impossible."""
    chemins = sorted(chemins, key=lambda c: c not in en_ligne)
    boite = QMessageBox(icone, titre, texte, QMessageBox.Yes | QMessageBox.No, parent)
    place = min(LARGEUR, affichage.place(parent)[0] - 160)  # sans l'icône ni les marges
    if accord:  # avant l'avis : ajouter une case remet les marges de Qt à son texte
        case = QCheckBox(boite)  # sans parent, Python la détruirait avant la fenêtre : plantage
        boite.setCheckBox(case)
        boite.ensurePolished()  # la fenêtre d'abord : Windows peut lui donner sa propre police
        case.ensurePolished()
        case.setText(affichage.replier(accord, place, case.font()))
        case.toggled.connect(boite.button(QMessageBox.Yes).setEnabled)
        boite.button(QMessageBox.Yes).setEnabled(False)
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
        boite.ensurePolished()  # la fenêtre d'abord, comme pour la case
        zone.ensurePolished()
        mesures = zone.fontMetrics()
        marge = 22 if en_ligne else 0  # le nuage
        courts = [mesures.elidedText(affichage.abreger(c, place, mesures.horizontalAdvance),
                                     Qt.ElideMiddle, place) for c in chemins[:AFFICHES]]
        # sans cela, Qt couperait un chemin après « C: »
        zone.setMinimumWidth(max(map(mesures.horizontalAdvance, courts)) + 4 + marge)
        suite = ["…"] if len(chemins) > AFFICHES else []
        if en_ligne:
            reperes = [icones.balise(icones.nuage if c in en_ligne else None) for c in chemins]
            lignes = [f"{r}&nbsp; {escape(c)}" for r, c in zip(reperes, courts)] + suite
            boite.setText(f"<div>{escape(texte)}</div><div>&nbsp;</div>"
                          + "".join(f"<div style='white-space:nowrap'>{l}</div>" for l in lignes))
        else:
            boite.setText("\n".join([texte, "", *courts, *suite]))
        zone.setToolTip("\n".join([*chemins[:AFFICHES], *suite]))
    boite.button(QMessageBox.Yes).setText(t(langue, oui))
    boite.button(QMessageBox.No).setText(t(langue, non))
    boite.setDefaultButton(QMessageBox.Yes if defaut_oui else QMessageBox.No)
    boite.setEscapeButton(QMessageBox.No)
    return boite.exec_() == QMessageBox.Yes
