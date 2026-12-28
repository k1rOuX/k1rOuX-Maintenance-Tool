"""Confirmations Oui / Non. Les boutons prennent les textes de l'application : Qt
n'en a pas pour toutes les langues, et ses raccourcis coupent les lettres arabes."""
from PyQt5.QtWidgets import QMessageBox

from langues import t


def oui_non(parent, titre, texte, langue, defaut_oui=False, icone=QMessageBox.Question,
            detail="", oui="oui", non="non"):
    """True si l'utilisateur répond oui. « Non » est proposé sauf demande contraire,
    et toujours retenu si la fenêtre est fermée avec Échap.
    oui, non : clés des textes des boutons. Avec un détail, le texte devient un titre."""
    boite = QMessageBox(icone, titre, texte, QMessageBox.Yes | QMessageBox.No, parent)
    if detail:
        boite.setText(f"<b>{texte}</b>")
        boite.setInformativeText(detail)
    boite.button(QMessageBox.Yes).setText(t(langue, oui))
    boite.button(QMessageBox.No).setText(t(langue, non))
    boite.setDefaultButton(QMessageBox.Yes if defaut_oui else QMessageBox.No)
    boite.setEscapeButton(QMessageBox.No)
    return boite.exec_() == QMessageBox.Yes
