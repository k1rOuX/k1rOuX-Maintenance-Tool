"""Tests des fenêtres de choix et de confirmation : la touche Entrée ne lance jamais une action."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QDialogButtonBox, QMessageBox, QPushButton, QRadioButton, QTextEdit, QWidget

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


class Coeur:
    """Remplace CoreMaintenance : note les étapes lancées, sans toucher au PC."""
    partiel, etat, rapport = False, None, ""
    categories = erreurs_disque = reseau = dns = dns_restaurable = None
    maj_disponibles = gros_fichiers = None
    paquets, a_cibler = [], set()

    def __init__(self, point):
        self.point, self.faites = point, []

    def __getattr__(self, nom):
        if nom not in main.METHODES.values():
            raise AttributeError(nom)

        def etape():
            self.faites.append(nom)
            if nom != "create_restore_point":
                return True, ""
            if isinstance(self.point, Exception):
                raise self.point
            self.partiel = self.point is None  # Windows garde un point récent
            return bool(self.point), ""
        return etape


class SansPointDeRestauration(unittest.TestCase):
    """Point de restauration en échec : la maintenance complète demande avant de continuer."""
    CLES = ["restore", "disks", "clean", "dism"]

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        reglages = QSettings(os.path.join(dossier.name, "r.ini"), QSettings.IniFormat)
        for remplacement in (mock.patch.object(main, "preferences", lambda: reglages),
                             mock.patch.object(main.erreurs, "noter"),
                             mock.patch.object(main.Worker, "bloquer_veille")):
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def lancer(self, point, reponse=False, cles=None, arret=False):
        """Rend les étapes faites, les questions posées et le journal."""
        coeur, questions, journal = Coeur(point), [], []
        self.travail = main.Worker(cles or self.CLES, "fr")

        def repondre(restantes):
            # la maintenance est bien suspendue pendant la question
            self.assertEqual(coeur.faites, ["create_restore_point"])
            questions.append(restantes)
            self.travail.repondre(reponse)

        self.travail.sans_point.connect(repondre)
        self.travail.log.connect(journal.append)
        with mock.patch.object(main, "CoreMaintenance", return_value=coeur), \
                mock.patch.object(self.travail, "isInterruptionRequested",
                                  side_effect=lambda: arret and bool(coeur.faites)):
            self.travail.run()
        return coeur.faites, questions, "\n".join(journal)

    def test_annuler_arrete_avant_les_autres_etapes(self):
        for echec in (False, OSError("délai dépassé")):
            faites, questions, journal = self.lancer(echec)
            self.assertEqual(faites, ["create_restore_point"])
            self.assertEqual(questions, [["disks", "clean", "dism"]])
            self.assertIn("Maintenance annulée", journal)
            self.assertTrue(self.travail.abandon)

    def test_continuer_fait_toutes_les_etapes(self):
        faites, questions, journal = self.lancer(False, reponse=True)
        self.assertEqual(len(faites), len(self.CLES))
        self.assertEqual(len(questions), 1)
        self.assertIn("Poursuite sans point", journal)
        self.assertFalse(self.travail.abandon)

    def test_aucune_question_inutile(self):
        for cas in ({"point": True}, {"point": None},  # créé, ou point récent gardé
                    {"point": False, "cles": ["restore"]},
                    {"point": False, "cles": ["restore", "disks"]},  # lecture seule
                    {"point": False, "arret": True}):
            self.assertEqual(self.lancer(**cas)[1], [], cas)

    def test_attend_la_reponse_de_la_fenetre(self):
        """Avec un vrai fil d'exécution, comme dans l'application."""
        coeur, questions = Coeur(False), []
        travail = main.Worker(self.CLES, "fr")
        travail.sans_point.connect(questions.append)
        with mock.patch.object(main, "CoreMaintenance", return_value=coeur):
            travail.start()
            try:
                limite = time.monotonic() + 10
                while not questions and time.monotonic() < limite:
                    application.processEvents()
                self.assertFalse(travail.wait(200), "la maintenance n'a pas attendu")
                self.assertEqual(coeur.faites, ["create_restore_point"])
            finally:
                travail.repondre(True)
                self.assertTrue(travail.wait(10000))
        self.assertEqual(len(coeur.faites), len(self.CLES))

    def demander(self, agir):
        """Ouvre la vraie fenêtre, agit dessus et rend la réponse transmise."""
        fenetre = Fenetre()
        fenetre.debut = time.monotonic()
        for nom in ("minuterie", "statut", "worker", "action_notif", "signaler"):
            setattr(fenetre, nom, mock.Mock())
        self.fenetre = fenetre

        def ouvrir(boite):
            boite.show()
            application.processEvents()
            self.textes = boite.text(), boite.informativeText()
            self.par_defaut = [b.text() for b in boite.buttons() if b.isDefault()]
            agir(boite)
            self.assertFalse(boite.isVisible())
            return boite.result()

        with mock.patch.object(QMessageBox, "exec_", ouvrir):
            main.MainWindow.demander_sans_point(fenetre, ["clean", "dism"])
        fenetre.worker.repondre.assert_called_once()
        return fenetre.worker.repondre.call_args[0][0]

    def test_annuler_par_defaut(self):
        for touche in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Escape):
            self.assertIs(self.demander(
                lambda b: QTest.keyClick(b.focusWidget() or b, touche)), False)
            self.assertEqual(self.par_defaut, ["Annuler"])
        self.assertIs(self.demander(lambda b: b.close()), False)
        self.assertIn("n'a pas pu être créé", self.textes[0])
        self.assertIn("•  DISM", self.textes[1])

    def test_etapes_alignees_a_droite_en_arabe(self):
        with mock.patch.object(Fenetre, "langue", "ar"):
            self.demander(lambda b: b.close())
        self.assertIn("\u200f•  DISM", self.textes[1])

    def test_continuer_sans_point(self):
        self.assertIs(self.demander(lambda b: next(
            x for x in b.buttons() if x.text() == "Continuer sans point").click()), True)

    def test_une_erreur_ne_bloque_pas_la_maintenance(self):
        with mock.patch.object(main, "oui_non", side_effect=RuntimeError), \
                self.assertRaises(RuntimeError):
            self.demander(None)
        self.fenetre.worker.repondre.assert_called_once_with(False)

    def test_notification_en_arriere_plan(self):
        for active, visible, attendues in ((None, True, 1), (None, False, 0),
                                           (object(), True, 0)):
            fenetre = mock.Mock(langue="fr", debut=0)
            fenetre.action_notif.isChecked.return_value = visible
            with mock.patch.object(main.QApplication, "activeWindow", return_value=active), \
                    mock.patch.object(main.QApplication, "alert"), \
                    mock.patch.object(main, "oui_non", return_value=False):
                main.MainWindow.demander_sans_point(fenetre, ["clean"])
            self.assertEqual(fenetre.signaler.call_count, attendues)



class Journal(unittest.TestCase):
    def forme(self, texte):
        fenetre = mock.Mock(journal=QTextEdit())
        fenetre.journal.setPlainText(texte)
        bloc = fenetre.journal.document().firstBlock()
        main.MainWindow.aligner(fenetre, bloc, 0)
        largeur = fenetre.journal.fontMetrics().horizontalAdvance
        return bloc.blockFormat().leftMargin(), -bloc.blockFormat().textIndent(), largeur

    def test_ligne_longue_alignee_sous_son_debut(self):
        retrait = "\u00a0" * 6
        for debut in (retrait, retrait + "💡 ", retrait + "    ", retrait + "⚠️ "):
            marge, suite, largeur = self.forme(debut + "Un conseil assez long.")
            self.assertEqual((marge, suite), (largeur(debut),) * 2, debut)
        # la valeur garde la priorité, l'arabe et les titres ne changent pas
        libelle = retrait + f"{'Mémoire':<18}: "
        marge, _, largeur = self.forme(libelle + "16 Go")
        self.assertEqual(marge, largeur(libelle))
        self.assertEqual(self.forme(retrait + "نص")[:2], (0, 0))
        self.assertEqual(self.forme("[12:00:00] ❌ SFC")[:2], (0, 0))

    def test_etape_interrompue_expliquee(self):
        travail = main.Worker(["dns"], "fr")
        texte = travail.expliquer(FileNotFoundError(2, "Fichier introuvable"))
        self.assertIn("Fichier introuvable", texte)
        self.assertIn("💡", texte)
        self.assertNotIn("division", travail.expliquer(ZeroDivisionError("division by zero")))


if __name__ == "__main__":
    unittest.main()
