"""Tests des fenêtres de choix : la touche Entrée ne doit jamais lancer une action."""
import os
import sys
import tempfile
import unittest
from unittest import mock

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QDialogButtonBox, QPushButton, QRadioButton, QWidget

import main
import serveurs_dns

application = QApplication.instance() or QApplication([])


class Fenetre(QWidget):
    """Ce que les fenêtres de choix lisent dans la fenêtre principale."""
    langue = "fr"
    a_cibler = frozenset()
    paquets = [("7-Zip", "7zip.7zip", "23.01", "24.00")]
    dns = {"carte": "Ethernet", "manuel": False, "panne": False, "actuel": "auto",
           "actuels": ["192.0.2.1"], "inactif6": False, "ipv6": False,
           "auto": {"ms": 9, "possible": True},
           "choix": [{"id": f.id, "nom": f.nom, "categorie": f.categorie, "ms": 9,
                      "avantage": f.avantage, "inconvenient": f.inconvenient,
                      "adresses": list(f.v4)} for f in serveurs_dns.fournisseurs("FR")]}

    def confirmer(self, *_):
        return True


class ToucheEntree(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        reglages = QSettings(os.path.join(dossier.name, "r.ini"), QSettings.IniFormat)
        self.fenetre = Fenetre()
        self.par_defaut = []
        for remplacement in (
                mock.patch.object(main.QDialog, "exec_", lambda dialogue: self.ouvrir(dialogue)),
                mock.patch.object(main, "preferences", lambda: reglages),
                mock.patch.object(main, "redemarrage_en_attente", return_value=False),
                mock.patch.object(main, "oui_non", return_value=True),
                mock.patch.object(main.tailles.Recherche, "lancer")):  # ni winget ni réseau
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def preparer(self, dialogue):
        pass

    def ouvrir(self, dialogue):
        """Remplace exec_ : affiche la fenêtre, appuie sur la touche, rend la réponse."""
        dialogue.show()
        application.processEvents()
        self.preparer(dialogue)
        self.par_defaut.append([b.text() for b in dialogue.findChildren(QPushButton)
                                if b.isDefault()])
        QTest.keyClick(dialogue.focusWidget() or dialogue, self.touche)
        self.assertFalse(dialogue.isVisible(), "la touche n'a pas été prise en compte")
        return dialogue.result()

    def verifier(self, choisir):
        for self.touche in (Qt.Key_Return, Qt.Key_Enter):
            self.assertIsNone(choisir(self.fenetre))
        self.assertEqual(self.par_defaut, [["Annuler"]] * 2)

    def test_composants_windows(self):
        self.verifier(main.MainWindow.choisir_composants)

    def test_mises_a_jour(self):
        self.verifier(main.MainWindow.choisir_mises_a_jour)

    def test_memoire(self):
        self.verifier(main.MainWindow.choisir_duree_memoire)

    def test_dns(self):
        # un serveur choisi, sinon « Appliquer » est grisé et l'essai ne prouve rien
        self.preparer = lambda dialogue: next(
            b for b in dialogue.findChildren(QRadioButton) if b.isEnabled()).click()
        self.verifier(main.MainWindow.choisir_dns)

    def test_le_bouton_de_validation_fonctionne_toujours(self):
        def valider(dialogue):
            dialogue.show()
            boutons = dialogue.findChild(QDialogButtonBox)
            next(b for b in boutons.buttons()
                 if boutons.buttonRole(b) == QDialogButtonBox.AcceptRole).click()
            return dialogue.result()

        with mock.patch.object(main.QDialog, "exec_", valider):
            self.assertEqual(main.MainWindow.choisir_mises_a_jour(self.fenetre), {"7zip.7zip"})
            self.assertEqual(main.MainWindow.choisir_composants(self.fenetre),
                             {"resetbase": False})


if __name__ == "__main__":
    unittest.main()
