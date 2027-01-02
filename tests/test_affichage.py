"""Tests de l'affichage : échelle de Windows, petits écrans, listes à cocher, défilement au doigt."""
import ctypes
import glob
import math
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))

import PyQt5
from PyQt5 import sip
from PyQt5.QtCore import QEvent, QPoint, QPointF, QRect, QSettings, Qt
from PyQt5.QtGui import (
    QFont, QHelpEvent, QMouseEvent, QTextCursor, QTouchDevice, QWheelEvent)
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import (
    QApplication, QDialog, QListWidget, QListWidgetItem, QPushButton, QScrollArea, QScroller,
    QStyleOptionViewItem, QVBoxLayout, QWidget)

import affichage
import core
import demarrage
import langues
import main
import menage  # détruit les fenêtres après chaque test
import orphelins

application = QApplication.instance() or QApplication([])


class Echelle(unittest.TestCase):
    """À 250 %, seuls les textes grandissaient : ils sortaient de la colonne et des boutons."""

    def essayer(self, pourcent):
        # un processus à part : l'échelle se règle avant de créer QApplication
        code = ("import affichage; affichage.suivre_echelle();"
                "from PyQt5.QtWidgets import QApplication; a = QApplication([]);"
                "image = affichage.image_nette(24, 16);"
                "print(affichage.echelle(), round(a.primaryScreen().logicalDotsPerInch()),"
                " image.width(), image.devicePixelRatio())")
        resultat = subprocess.run(
            [sys.executable, "-c", code], cwd=RACINE, capture_output=True, text=True, timeout=60,
            env={**os.environ, "QT_QPA_PLATFORM": "offscreen",
                 "QT_FONT_DPI": str(96 * pourcent // 100)})
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        return [float(valeur) for valeur in resultat.stdout.split()]

    def test_tout_grandit_avec_les_textes(self):
        for pourcent in (100, 125, 150, 250):
            with self.subTest(pourcent):
                echelle = pourcent / 100
                # échelle exacte, textes à leur taille normale, dessins à la bonne finesse
                self.assertEqual(self.essayer(pourcent), [echelle, 96, 24 * echelle, echelle])

    def test_reglee_avant_de_creer_l_application(self):
        class Arret(Exception):
            pass

        ordre = mock.Mock()
        ordre.application.side_effect = Arret
        with mock.patch.object(main.affichage, "suivre_echelle", ordre.echelle), \
                mock.patch.object(main, "QApplication", ordre.application), \
                mock.patch.object(main.erreurs, "installer"), \
                mock.patch.object(main, "est_admin", return_value=True), \
                mock.patch.object(sys, "argv", ["main.py"]), \
                self.assertRaises(Arret):
            main.main()
        self.assertEqual([appel[0] for appel in ordre.mock_calls], ["echelle", "application"])

    def test_reglages_d_origine_proteges_avant_la_fenetre(self):
        class Arret(Exception):
            pass

        ordre = mock.Mock()
        ordre.fenetre.side_effect = Arret
        noyau = mock.Mock(**{"CreateMutexW.return_value": 1})
        with mock.patch.object(main.sys, "platform", "win32"), \
                mock.patch.object(main.ctypes, "windll", mock.MagicMock(), create=True), \
                mock.patch.object(main.ctypes, "WinDLL", return_value=noyau, create=True), \
                mock.patch.object(main.ctypes, "get_last_error", return_value=0, create=True), \
                mock.patch.object(main.demarrage, "proteger", ordre.demarrage), \
                mock.patch.object(main.serveurs_dns, "proteger", ordre.dns), \
                mock.patch.object(main, "MainWindow", ordre.fenetre), \
                mock.patch.object(main, "QApplication"), mock.patch.object(main, "QIcon"), \
                mock.patch.object(main, "TitresColores"), mock.patch.object(main, "appliquer_theme"), \
                mock.patch.object(main, "orienter"), mock.patch.object(main.perso, "charger"), \
                mock.patch.object(main, "langue_initiale", return_value="fr"), \
                mock.patch.object(main, "preferences"), \
                mock.patch.object(main.affichage, "suivre_echelle"), \
                mock.patch.object(main.erreurs, "installer"), \
                mock.patch.object(main.systeme, "fiabiliser_environnement"), \
                mock.patch.object(main, "est_admin", return_value=True), \
                mock.patch.object(sys, "argv", ["main.py"]), \
                self.assertRaises(Arret):
            main.main()
        self.assertEqual([appel[0] for appel in ordre.mock_calls], ["demarrage", "dns", "fenetre"])

    def test_options_recues_jamais_transmises_a_qt(self):
        """« -platformpluginpath » ferait charger le code d'un autre programme par Qt."""
        class Arret(Exception):
            pass
        for option in ([], ["--auto"]):
            recues = ["main.py", *option, "-platformpluginpath", r"D:\faux"]
            with mock.patch.object(main, "QApplication", side_effect=Arret) as qt, \
                    mock.patch.object(main.affichage, "suivre_echelle"), \
                    mock.patch.object(main.erreurs, "installer"), \
                    mock.patch.object(main.systeme, "fiabiliser_environnement"), \
                    mock.patch.object(main, "est_admin", return_value=True), \
                    mock.patch.object(sys, "argv", recues), self.assertRaises(Arret):
                main.main()
            qt.assert_called_once_with(["main.py"])


class PetitEcran(unittest.TestCase):
    """Les boutons du bas restent visibles, même sur un petit écran très agrandi."""

    def taille(self, place):
        dialogue = QDialog()
        self.addCleanup(dialogue.deleteLater)
        with mock.patch.object(affichage, "place", return_value=place):
            affichage.dimensionner(dialogue, 1000, 600)
        return dialogue.width(), dialogue.height()

    def test_taille_des_fenetres(self):
        self.assertEqual(self.taille((1900, 980)), (1000, 600))
        self.assertEqual(self.taille((940, 442)), (940, 442))

    def test_place_sans_la_barre_des_taches(self):
        zone = application.primaryScreen().availableGeometry()
        fenetre = QWidget()
        self.addCleanup(fenetre.deleteLater)
        for parent in (None, fenetre):
            largeur, hauteur = affichage.place(parent)
            self.assertLess(largeur, zone.width())
            self.assertLess(hauteur, zone.height())


class FenetrePrincipale(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.reglages = QSettings(os.path.join(dossier.name, "r.ini"), QSettings.IniFormat)
        for remplacement in (mock.patch.object(main, "preferences", lambda: self.reglages),
                             mock.patch.object(main.VerifPlanification, "start")):
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def ouvrir(self):
        fenetre = main.MainWindow()
        self.addCleanup(fenetre.deleteLater)
        return fenetre

    def test_la_colonne_ne_glisse_pas(self):
        fenetre = self.ouvrir()
        fenetre.titres["grp_nettoyage"].setText("M" * 80)  # bien plus large que la colonne
        fenetre.show()
        application.processEvents()
        zone = fenetre.findChild(QScrollArea)
        self.assertLessEqual(zone.widget().width(), zone.viewport().width())
        zone.horizontalScrollBar().setValue(50)
        self.assertEqual(zone.widget().x(), 0)

    def test_taille_memorisee(self):
        """Reprise seulement si l'échelle de Windows est la même qu'à la fermeture."""
        self.assertFalse(self.ouvrir().taille_retrouvee)
        fenetre = self.ouvrir()
        fenetre.close()
        self.assertEqual(float(self.reglages.value("geometrie_echelle")), affichage.echelle())
        self.assertTrue(self.ouvrir().taille_retrouvee)
        self.reglages.setValue("geometrie_echelle", affichage.echelle() + 0.5)
        self.assertFalse(self.ouvrir().taille_retrouvee)
        # avant la v1.43, l'échelle n'était pas notée : la taille était en pixels de l'écran
        self.reglages.remove("geometrie_echelle")
        with mock.patch.object(affichage, "echelle", return_value=1.25):
            self.assertFalse(self.ouvrir().taille_retrouvee)
        with mock.patch.object(affichage, "echelle", return_value=1.0):
            self.assertTrue(self.ouvrir().taille_retrouvee)


class TailleDuJournal(unittest.TestCase):
    """A− et A+, dans un coin du journal : la même taille que Ctrl + molette."""
    setUp, ouvrir = FenetrePrincipale.setUp, FenetrePrincipale.ouvrir

    def montrer(self, langue="fr", lignes=200):
        self.reglages.setValue("langue", langue)
        self.addCleanup(application.setStyleSheet, application.styleSheet())
        self.addCleanup(main.orienter, "fr")
        main.orienter(langue)
        fenetre = self.ouvrir()
        fenetre.setAttribute(Qt.WA_DontShowOnScreen)
        fenetre.show()
        fenetre.journal.setPlainText("\n".join(f"ligne {n}" for n in range(lignes)))
        application.processEvents()
        return fenetre

    def taille(self, fenetre):
        gardee = int(self.reglages.value("taille_journal", 10))
        self.assertEqual(fenetre.journal.font().pointSize(), gardee)
        return gardee

    def test_taille_gardee_et_limites(self):
        fenetre = self.montrer(lignes=1)
        moins, plus = fenetre.zoom
        self.assertEqual(self.taille(fenetre), 10)  # au premier lancement
        plus.click()
        self.assertEqual(self.taille(fenetre), 11)
        self.assertEqual(self.taille(self.ouvrir()), 11)  # au lancement suivant
        self.assertFalse(plus.focusPolicy() & Qt.ClickFocus)  # Ctrl+C marche encore après un clic
        for bouton, autre, limite in ((plus, moins, 24), (moins, plus, 8)):
            for _ in range(20):
                bouton.click()
            self.assertEqual(self.taille(fenetre), limite)
            self.assertEqual((bouton.isEnabled(), autre.isEnabled()), (False, True))
        self.reglages.setValue("taille_journal", 24)  # réglages importés
        fenetre.appliquer_reglages()
        self.assertEqual((moins.isEnabled(), plus.isEnabled()), (True, False))

    def test_molette(self):
        fenetre = self.montrer()
        journal, barre = fenetre.journal, fenetre.journal.verticalScrollBar()

        def tourner(zone, touche):
            centre = zone.rect().center()
            evenement = QWheelEvent(
                QPointF(centre), QPointF(zone.mapToGlobal(centre)), QPoint(), QPoint(0, -120),
                Qt.NoButton, touche, Qt.NoScrollPhase, False)
            QApplication.sendEvent(zone, evenement)
            return evenement.isAccepted()

        # refusée par les boutons, la molette passe à la bande qui les porte
        self.assertFalse(tourner(fenetre.zoom[0], Qt.NoModifier))
        for zone in (journal.viewport(), journal.coin):
            with self.subTest(zone.objectName()):
                barre.setValue(0)
                avant = self.taille(fenetre)
                tourner(zone, Qt.NoModifier)
                self.assertGreater(barre.value(), 0)
                self.assertEqual(self.taille(fenetre), avant)
                fenetre.zoom[1].click()
                tourner(zone, Qt.ControlModifier)
                self.assertEqual(self.taille(fenetre), avant)

    def test_rien_n_est_cache(self):
        for langue in ("fr", "ar"):
            for lignes in (1, 200):  # sans, puis avec la barre de défilement
                with self.subTest(langue, lignes=lignes):
                    fenetre = self.montrer(langue, lignes)
                    for taille in (fenetre.minimumSize(), fenetre.minimumSize() * 1.3):
                        fenetre.resize(taille)
                        application.processEvents()
                        journal = fenetre.journal
                        coin, texte = journal.coin.geometry(), journal.viewport().geometry()
                        barre = journal.verticalScrollBar()
                        self.assertEqual(barre.isVisible(), lignes == 200)
                        self.assertFalse(coin.intersects(texte))
                        if barre.isVisible():
                            self.assertFalse(coin.intersects(QRect(
                                barre.mapTo(journal, QPoint()), barre.size())))
                        self.assertTrue(journal.rect().contains(coin))
                        # en bas à droite ; à gauche en arabe, où le texte commence à droite
                        self.assertEqual(coin.top(), texte.bottom() + 1)
                        if langue == "ar":
                            self.assertEqual(coin.left(), texte.left())
                        else:
                            self.assertEqual(coin.right(), texte.right())
                    barre.setValue(barre.maximum())
                    journal.moveCursor(QTextCursor.End)
                    self.assertTrue(journal.viewport().rect().contains(journal.cursorRect()))


class FenetresAColonnes(unittest.TestCase):
    """Mêmes lignes que dans les listes à cocher, mais seule la case coche : le clic sur le
    texte sélectionne la ligne, pour « Détails »."""

    def setUp(self):
        self.addCleanup(application.setStyleSheet, application.styleSheet())
        self.addCleanup(application.setPalette, application.palette())
        for remplacement in (mock.patch.object(main, "enregistrer_image", return_value=""),
                             mock.patch.object(demarrage.Analyse, "start"),
                             mock.patch.object(orphelins.Analyse, "start"),
                             mock.patch.object(orphelins, "prochaine_sauvegarde",
                                               return_value=None)):
            remplacement.start()
            self.addCleanup(remplacement.stop)
        main.appliquer_theme("cx")
        self.parent = QWidget()
        self.addCleanup(self.parent.deleteLater)

    def ouvrir(self, fenetre, elements, message):
        fenetre.remplir(elements, message)
        fenetre.show()
        self.addCleanup(fenetre.deleteLater)
        application.processEvents()
        return fenetre

    def fenetres(self):
        programme = {"id": "a", "nom": "Exemple", "type": "approuve", "editeur": "Éditeur",
                     "fichier": "a.exe", "actif": True, "microsoft": False}
        entree = {"type": "demarrage", "ruche": "HKCU", "chemin": "Run", "valeur": "a",
                  "nom": "Exemple", "fichier": "a.exe"}
        return (self.ouvrir(demarrage.FenetreDemarrage(
                    self.parent, "fr", main.couleurs_fenetre()), [programme], []),
                self.ouvrir(orphelins.FenetreOrphelins(self.parent, "fr"), [entree], ""))

    def test_meme_hauteur_de_ligne_partout(self):
        liste = affichage.ListeACocher()
        self.addCleanup(liste.deleteLater)
        QListWidgetItem("Exemple", liste).setCheckState(Qt.Unchecked)
        liste.show()
        application.processEvents()
        attendue = liste.visualItemRect(liste.item(0)).height()
        for fenetre in self.fenetres():
            hauteur = fenetre.arbre.visualItemRect(fenetre.arbre.topLevelItem(0)).height()
            self.assertEqual(hauteur, attendue, fenetre.windowTitle())

    def test_case_visible_sur_la_ligne_selectionnee(self):
        """La case cochée a la couleur de la ligne : sans contour, elle disparaît."""
        liste = affichage.ListeACocher()
        self.addCleanup(liste.deleteLater)
        QListWidgetItem("Exemple", liste).setCheckState(Qt.Checked)
        liste.show()
        vues = [(liste, liste.item(0))] + [(f.arbre, f.arbre.topLevelItem(0))
                                          for f in self.fenetres()]
        for theme, couleurs in main.THEMES.items():
            main.appliquer_theme(theme)
            contour = main.perso.texte_sur(couleurs[5])
            for vue, ligne in vues:
                if vue is not liste:
                    ligne.setCheckState(0, Qt.Checked)
                vue.setCurrentItem(ligne)
                application.processEvents()
                zone = vue.visualItemRect(ligne)
                image = vue.viewport().grab(zone).toImage()
                # la colonne de points la plus à gauche du contour, coins arrondis exclus
                cote = max(sum(image.pixelColor(x, y).name() == contour
                               for y in range(image.height())) for x in range(24))
                self.assertGreaterEqual(cote, 8, (theme, vue))

    def test_seule_la_case_coche(self):
        for fenetre in self.fenetres():
            arbre, ligne = fenetre.arbre, fenetre.arbre.topLevelItem(0)
            avant, y = ligne.checkState(0), arbre.visualItemRect(ligne).center().y()
            for colonne in range(arbre.columnCount()):
                arbre.clearSelection()
                x = arbre.columnViewportPosition(colonne) + 60
                QTest.mouseClick(arbre.viewport(), Qt.LeftButton, pos=QPoint(x, y))
                self.assertEqual(ligne.checkState(0), avant)
                self.assertTrue(ligne.isSelected())
            QTest.mouseClick(arbre.viewport(), Qt.LeftButton, pos=QPoint(10, y))
            self.assertNotEqual(ligne.checkState(0), avant)


class CheminsLisibles(unittest.TestCase):
    """« Suppression de fichiers » : le nom et les derniers dossiers restent visibles."""
    DOSSIER = r"C:\Users\Exemple\Downloads\Jeu_1.0.0.44_x64__8wekyb3d8bbwe\Mount\media\tracks"

    def test_dossiers_retires_au_milieu(self):
        chemin = self.DOSSIER + r"\prague\bin.zip"
        self.assertEqual(affichage.abreger(chemin, len(chemin), len), chemin)
        self.assertEqual(affichage.abreger(chemin, 50, len),
                         r"C:\Users\Exemple\…\media\tracks\prague\bin.zip")
        self.assertEqual(affichage.abreger(chemin, 23, len), r"C:\…\prague\bin.zip")
        for largeur in range(len("bin.zip"), len(chemin)):
            court = affichage.abreger(chemin, largeur, len)
            self.assertLessEqual(len(court), largeur)
            self.assertTrue(court.endswith("bin.zip"), court)
            self.assertLessEqual(court.count("…"), 1)

    def test_chemins_courts_ou_inhabituels(self):
        for chemin in (r"D:\film.mkv", "film.mkv", r"\\serveur\partage\film.mkv", ""):
            for largeur in (0, 5, 12, 200):
                court = affichage.abreger(chemin, largeur, len)
                self.assertTrue(court.endswith(chemin.split("\\")[-1]), (chemin, largeur, court))

    def test_dans_la_fenetre(self):
        chemins = [self.DOSSIER + f"\\{lieu}\\bin.zip" for lieu in ("prague", "sebring")]

        def ouvrir(dialogue):
            liste = dialogue.findChild(QListWidget)
            for largeur in (420, 560, 900):
                dialogue.resize(largeur, 300)
                dialogue.show()
                application.processEvents()
                self.assertEqual(liste.horizontalScrollBar().maximum(), 0)
                for rang, chemin in enumerate(chemins):
                    option = QStyleOptionViewItem()
                    option.initFrom(liste)
                    option.widget = liste
                    option.rect = liste.visualItemRect(liste.item(rang))
                    liste.itemDelegate().initStyleOption(option, liste.model().index(rang, 0))
                    self.assertTrue(option.text.endswith("\\".join(chemin.split("\\")[-2:])),
                                    option.text)
                    self.assertLess(option.fontMetrics.horizontalAdvance(option.text),
                                    option.rect.width())
                    self.assertEqual(liste.item(rang).toolTip(), chemin)
            liste.item(1).setCheckState(Qt.Checked)
            return QDialog.Accepted

        fenetre = QWidget()
        fenetre.langue, fenetre.fichiers = "fr", [(5, chemin) for chemin in chemins]
        self.addCleanup(fenetre.deleteLater)
        with mock.patch.object(main.QDialog, "exec_", ouvrir), \
                mock.patch.object(main, "oui_non", return_value=True) as question:
            choisis = main.MainWindow.choisir_fichiers(fenetre)
        # abrégé à l'écran seulement : la question et la suppression reçoivent le chemin entier
        self.assertEqual(choisis[0], [chemins[1]])
        self.assertEqual(question.call_args.kwargs["chemins"], [chemins[1]])


class JournalLisible(unittest.TestCase):
    """Analyse « Espace disque » : un long chemin s'étalait sur trois lignes mal alignées."""
    FICHIERS = [(7 * 1024 ** 3, r"C:\pagefile.sys")] + [
        (rang * 1024 ** 3, CheminsLisibles.DOSSIER + f"\\{lieu}\\bin.zip")
        for rang, lieu in ((3, "nurburgring"), (2, "rio"), (1, "spa"))]
    DOSSIERS = [(9 * 1024 ** 3, r"C:\Program Files (x86)\Microsoft Visual Studio")]
    NON_LU = CheminsLisibles.DOSSIER + r"\illisible.bin"

    def analyser(self, langue):
        coeur = core.CoreMaintenance(log=lambda texte: None, langue=langue)
        resultat = ([self.DOSSIERS, self.DOSSIERS], self.FICHIERS, [], (0, 1, [self.NON_LU], 0))
        with mock.patch.object(coeur, "_lecteurs", return_value=8), \
                mock.patch.object(core.parcours, "parcourir", return_value=resultat), \
                mock.patch.object(core.shutil, "disk_usage",
                                  return_value=mock.Mock(used=1, free=1, total=2)):
            return coeur.analyze_space()[1]

    def elargir(self, journal, part):
        """Largeur en proportion du chemin le plus long : chaque PC a sa police."""
        ligne = "\u00a0" * 6 + " 1.     3,00 Go   " + self.FICHIERS[1][1]
        journal.resize(round(part * journal.fontMetrics().horizontalAdvance(ligne)), 400)
        application.processEvents()

    def ouvrir(self, langue="fr"):
        """Le journal, à part, rempli comme dans la fenêtre principale."""
        journal = affichage.Journal()
        self.addCleanup(journal.deleteLater)
        self.elargir(journal, 0.8)
        journal.show()
        fenetre = mock.Mock(journal=journal, langue=langue, lignes=[])
        for nom in ("ecrire", "afficher", "aligner", "realigner", "redessiner"):
            setattr(fenetre, nom, getattr(main.MainWindow, nom).__get__(fenetre))
        reglages = mock.Mock(value=lambda cle, defaut=None: defaut)
        remplacement = mock.patch.object(main, "preferences", return_value=reglages)
        remplacement.start()
        self.addCleanup(remplacement.stop)
        main.MainWindow.ajouter_log(fenetre, "✅ Espace disque\n" + self.analyser(langue))
        application.processEvents()
        return fenetre

    def lignes(self, journal):
        """Les lignes affichées qui se terminent par un chemin, dans l'ordre."""
        bloc, trouvees = journal.document().begin(), []
        while bloc.isValid():
            if ":\\" in bloc.text():
                trouvees.append(bloc)
            bloc = bloc.next()
        return trouvees

    def test_une_ligne_par_element_dans_toutes_les_langues(self):
        chemins = [c for _, c in self.DOSSIERS * 2 + self.FICHIERS] + [self.NON_LU]
        for langue in ["fr", "en", *langues.AUTRES]:
            journal = self.ouvrir(langue).journal
            for largeur in (0.8, 0.6, 1.3):  # rétrécie, puis assez large pour tout montrer
                self.elargir(journal, largeur)
                lignes = self.lignes(journal)
                self.assertEqual(len(lignes), len(chemins))
                for bloc, chemin in zip(lignes, chemins):
                    with self.subTest(langue=langue, largeur=largeur, chemin=chemin):
                        self.assertEqual(bloc.layout().lineCount(), 1, bloc.text())
                        self.assertTrue(bloc.text().endswith(chemin.rpartition("\\")[2]))
                        self.assertEqual(bloc.text().endswith(chemin), "…" not in bloc.text())
                self.assertEqual("…" in lignes[-1].text(), largeur < 1)

    def test_chemin_entier_retrouve(self):
        fenetre = self.ouvrir()
        journal, chemin = fenetre.journal, self.FICHIERS[2][1]
        bloc = self.lignes(journal)[4]
        self.assertIn("…", bloc.text())
        # info-bulle : attachée au chemin, elle disparaît dès que la souris le quitte
        curseur = QTextCursor(bloc)
        curseur.movePosition(QTextCursor.EndOfBlock)
        curseur.movePosition(QTextCursor.PreviousCharacter, QTextCursor.MoveAnchor, 3)
        point = journal.cursorRect(curseur).center()
        dessous = point + QPoint(0, journal.fontMetrics().lineSpacing())
        a_droite = QPoint(journal.viewport().width() - 2, point.y())
        with mock.patch.object(affichage, "QToolTip") as bulle:
            for endroit in (point, a_droite):
                application.sendEvent(journal.viewport(), QHelpEvent(
                    QEvent.ToolTip, endroit, journal.viewport().mapToGlobal(endroit)))
        _, texte, _, zone = bulle.showText.call_args.args
        self.assertEqual(texte, chemin)
        self.assertEqual([zone.contains(p) for p in (point, point - QPoint(40, 0), dessous,
                                                     a_droite)], [True, True, False, False])
        self.assertEqual((bulle.showText.call_count, bulle.hideText.call_count), (1, 1))
        # copie d'une seule ligne, puis d'une partie sans les points de suspension
        curseur.setPosition(bloc.position())
        curseur.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
        journal.setTextCursor(curseur)
        donnees = journal.createMimeDataFromSelection()
        self.assertTrue(donnees.text().endswith("Go   " + chemin), donnees.text())
        self.assertIn("rio\\bin.zip", donnees.html())
        curseur.setPosition(curseur.position() - len("bin.zip"), QTextCursor.MoveAnchor)
        curseur.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
        journal.setTextCursor(curseur)
        self.assertEqual(journal.createMimeDataFromSelection().text(), "bin.zip")
        # journal enregistré : le même qu'avant, sans rien d'abrégé
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        fichier = os.path.join(dossier.name, "log.txt")
        fenetre.rapports = []
        with mock.patch.object(main.QFileDialog, "getSaveFileName", return_value=(fichier, "")):
            main.MainWindow.enregistrer_journal(fenetre)
        with open(fichier, encoding="utf-8-sig") as ouvert:
            self.assertEqual(ouvert.read(), "\n".join(
                texte for texte, *_ in fenetre.lignes).replace("\u00a0", " "))

    def test_texte_agrandi_ou_theme_change(self):
        fenetre = self.ouvrir()
        journal = fenetre.journal
        police = journal.font()
        police.setPointSize(police.pointSize() + 2)
        journal.setFont(police)
        fenetre.realigner()
        application.processEvents()
        plus_court = [bloc.text() for bloc in self.lignes(journal)]
        self.assertEqual({bloc.layout().lineCount() for bloc in self.lignes(journal)}, {1})
        fenetre.redessiner()
        self.assertEqual([bloc.text() for bloc in self.lignes(journal)], plus_court)
        # trop étroit pour une ligne : la suite s'aligne sous le chemin, le nom reste entier
        self.elargir(journal, 0.25)
        bloc = self.lignes(journal)[3]
        self.assertTrue(bloc.text().endswith("C:\\…\\bin.zip"), bloc.text())
        debut = affichage.AVANT_CHEMIN.match(bloc.text()).group()
        self.assertEqual(bloc.blockFormat().leftMargin(),
                         journal.fontMetrics().horizontalAdvance(debut))


class MenuReglages(unittest.TestCase):
    """Rien ne montrait qu'une étape décochée pouvait se cocher, ni la langue choisie."""

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        reglages = QSettings(os.path.join(dossier.name, "r.ini"), QSettings.IniFormat)
        reglages.setValue("langue", "de")
        reglages.setValue("etape/sfc", "non")
        self.addCleanup(application.setStyleSheet, application.styleSheet())
        self.addCleanup(application.setPalette, application.palette())
        for remplacement in (mock.patch.object(main, "preferences", lambda: reglages),
                             mock.patch.object(main.VerifPlanification, "start"),
                             mock.patch.dict(os.environ, LOCALAPPDATA=dossier.name)):
            remplacement.start()
            self.addCleanup(remplacement.stop)
        self.fenetre = main.MainWindow()
        self.addCleanup(self.fenetre.deleteLater)
        self.fenetre.traduire()

    def points(self, menu, action, couleur, designee=None):
        """Points de cette couleur, au lissage près, à l'endroit de la case ou du rond."""
        voulue = main.QColor(couleur).getRgb()
        menu.ensurePolished()
        menu.resize(menu.sizeHint())
        menu.setActiveAction(designee)
        image = menu.grab(menu.actionGeometry(action)).toImage()
        return sum(max(abs(a - b) for a, b in zip(image.pixelColor(x, y).getRgb(), voulue)) < 50
                   for x in range(round(26 * image.devicePixelRatio()))
                   for y in range(image.height()))

    def test_cases_et_ronds_dans_tous_les_themes(self):
        etapes, langue = self.fenetre.menu_etapes, self.fenetre.sous_menus["langue"]
        cochee, decochee = (self.fenetre.actions_etapes[c] for c in ("dism", "sfc"))
        allemand, francais = (next(a for a in langue.actions() if a.text() == nom)
                              for nom in ("Deutsch", "Français"))
        for theme, (_, _, _, discret, _, accent, _) in main.THEMES.items():
            main.appliquer_theme(theme)
            inverse = main.perso.texte_sur(accent)
            for menu, choisie, autre in ((etapes, cochee, decochee), (langue, allemand, francais)):
                with self.subTest(theme=theme, menu=menu.title()):
                    self.assertGreater(self.points(menu, choisie, accent), 10)
                    self.assertGreater(self.points(menu, autre, discret), 10)
                    # sur la ligne désignée, qui a la couleur de la case cochée
                    for action in (choisie, autre):
                        self.assertGreater(
                            self.points(menu, action, inverse, designee=action), 10)

    def test_rond_lisse(self):
        """Celui de Qt, trop fin, paraissait pixelisé : son contour pâlissait par endroits."""
        main.appliquer_theme("cx")
        _, zone, _, discret, *_ = main.THEMES["cx"]
        for menu in (self.fenetre.sous_menus["theme"], self.fenetre.sous_menus["langue"]):
            menu.ensurePolished()
            menu.resize(menu.sizeHint())
            action = next(a for a in menu.actions() if not a.isChecked())
            ligne = menu.actionGeometry(action)
            image = menu.grab(ligne).toImage()
            echelle = image.devicePixelRatio()
            vert, fond = main.QColor(discret).green(), main.QColor(zone).green()
            traits = []
            for angle in range(0, 360, 10):
                x, y = math.cos(math.radians(angle)), math.sin(math.radians(angle))
                traits.append(max(
                    (image.pixelColor(int((16 + x * rayon / 10) * echelle),
                                      int((ligne.height() / 2 + y * rayon / 10) * echelle)).green()
                     - fond) / (vert - fond) for rayon in range(60, 86)))
            self.assertGreater(min(traits), 0.6, menu.title())

    def test_un_appui_coche_sans_fermer(self):
        etapes, action = self.fenetre.menu_etapes, self.fenetre.actions_etapes["sfc"]
        etapes.popup(QPoint(0, 0))
        self.addCleanup(etapes.hide)
        for attendu in (True, False):
            QTest.mouseClick(etapes, Qt.LeftButton, pos=etapes.actionGeometry(action).center())
            self.assertEqual(action.isChecked(), attendu)
            self.assertTrue(etapes.isVisible())


class ListeACocher(unittest.TestCase):
    """Un appui sur le texte coche la ligne, au doigt comme à la souris."""

    def setUp(self):
        self.liste = affichage.ListeACocher()
        self.addCleanup(self.liste.deleteLater)
        for _ in range(3):
            ligne = QListWidgetItem("Cache de Mozilla Firefox", self.liste)
            ligne.setFlags(ligne.flags() | Qt.ItemIsUserCheckable)
            ligne.setCheckState(Qt.Unchecked)
        self.grisee = self.liste.item(1)
        self.grisee.setFlags(self.grisee.flags() & ~Qt.ItemIsEnabled)
        self.liste.resize(400, 200)
        self.liste.show()
        application.processEvents()

    def zone(self, rang):
        return self.liste.visualItemRect(self.liste.item(rang))

    def appuyer(self, rang, x, bouton=Qt.LeftButton):
        zone = self.zone(rang)
        QTest.mouseClick(self.liste.viewport(), bouton,
                         pos=QPoint(zone.left() + x, zone.center().y()))
        return self.liste.item(rang).checkState() == Qt.Checked

    def test_texte_ou_case(self):
        for x in (150, 8):  # sur le texte, puis sur la case : une seule bascule à chaque appui
            self.assertTrue(self.appuyer(0, x))
            self.assertFalse(self.appuyer(0, x))

    def test_rien_d_autre_ne_coche(self):
        self.assertFalse(self.appuyer(0, 150, Qt.RightButton))
        self.assertFalse(self.appuyer(1, 150))  # ligne grisée
        self.assertFalse(self.appuyer(1, 8))
        # doigt posé sur une ligne et levé sur une autre
        QTest.mousePress(self.liste.viewport(), Qt.LeftButton, pos=self.zone(0).center())
        QTest.mouseRelease(self.liste.viewport(), Qt.LeftButton, pos=self.zone(2).center())
        self.assertEqual({self.liste.item(i).checkState() for i in range(3)}, {Qt.Unchecked})

    def test_barre_d_espace(self):
        self.liste.setCurrentRow(0)
        QTest.keyClick(self.liste, Qt.Key_Space)
        self.assertEqual(self.liste.item(0).checkState(), Qt.Checked)

    def test_ligne_impossible_a_cocher_est_grisee(self):
        """La flèche du clavier la saute : sans différence visible, elle semble bloquée."""
        self.addCleanup(application.setStyleSheet, application.styleSheet())
        self.addCleanup(application.setPalette, application.palette())
        def image():
            application.processEvents()
            return self.liste.viewport().grab(self.zone(1)).toImage()

        actif = self.grisee.flags() | Qt.ItemIsEnabled
        with mock.patch.object(main, "enregistrer_image", return_value=""):
            for theme in main.THEMES:
                main.appliquer_theme(theme)
                self.grisee.setFlags(actif & ~Qt.ItemIsEnabled)
                impossible = image()
                self.grisee.setFlags(actif)
                self.assertNotEqual(impossible, image(), theme)


def ecran_tactile():
    """Écran tactile simulé, déclaré à Qt comme le fait Windows."""
    ecran = QTouchDevice()
    ecran.setType(QTouchDevice.TouchScreen)
    # MouseEmulation : c'est Windows, et non Qt, qui ajoute les événements de souris
    ecran.setCapabilities(QTouchDevice.Position | QTouchDevice.MouseEmulation)
    if sys.platform == "win32":
        gui = "Qt5Gui.dll"
        nom = "?registerTouchDevice@QWindowSystemInterface@@SAXPEBVQTouchDevice@@@Z"
    else:
        dossier = os.path.dirname(PyQt5.__file__)
        gui = glob.glob(os.path.join(dossier, "Qt*", "lib", "libQt5Gui.so.5"))[0]
        nom = "_ZN22QWindowSystemInterface19registerTouchDeviceEPK12QTouchDevice"
    getattr(ctypes.CDLL(gui), nom)(ctypes.c_void_p(sip.unwrapinstance(ecran)))
    return ecran


class DefilementAuDoigt(unittest.TestCase):
    """Glisser le doigt fait défiler, et ne coche rien ni ne clique sur rien."""
    # Windows envoie ses événements de souris avec ceux du doigt, avant, ou quand il s'est levé
    ORDRES = "apres", "avant", "a_la_fin"

    @classmethod
    def setUpClass(cls):
        cls.ecran = ecran_tactile()

    def ouvrir(self, zone):
        if getattr(self, "fenetre", None):
            self.fenetre.close()
        fenetre = QWidget()
        self.addCleanup(fenetre.close)
        disposition = QVBoxLayout(fenetre)
        disposition.addWidget(zone)
        fenetre.resize(400, 400)
        fenetre.show()
        QTest.qWaitForWindowExposed(fenetre)
        QTest.qWait(20)
        self.fenetre, self.vue, self.barre = fenetre, zone.viewport(), zone.verticalScrollBar()
        return zone

    def liste(self):
        liste = affichage.ListeACocher()
        for rang in range(60):
            ligne = QListWidgetItem(f"fichier {rang}", liste)
            ligne.setFlags(ligne.flags() | Qt.ItemIsUserCheckable)
            ligne.setCheckState(Qt.Unchecked)
        return self.ouvrir(liste)

    def coches(self, liste):
        return [rang for rang in range(liste.count()) if liste.item(rang).checkState()]

    def souris(self, genre, point, origine=Qt.MouseEventSynthesizedBySystem):
        ici, bouton = self.vue.mapTo(self.fenetre, point), Qt.LeftButton
        QApplication.sendEvent(self.fenetre.windowHandle(), QMouseEvent(
            genre, QPointF(ici), QPointF(ici), QPointF(self.vue.mapToGlobal(point)),
            Qt.NoButton if genre == QEvent.MouseMove else bouton,
            Qt.NoButton if genre == QEvent.MouseButtonRelease else bouton, Qt.NoModifier, origine))

    def geste(self, points, ordre="apres"):
        """Le doigt se pose, passe par ces points de la zone, puis se lève."""
        genres = [QEvent.MouseButtonPress] + [QEvent.MouseMove] * (len(points) - 1)
        etapes = list(zip(genres, points)) + [(QEvent.MouseButtonRelease, points[-1])]
        for genre, point in etapes:
            if ordre == "avant":
                self.souris(genre, point)
            doigt = QTest.touchEvent(self.fenetre, self.ecran)
            {QEvent.MouseButtonPress: doigt.press, QEvent.MouseMove: doigt.move,
             QEvent.MouseButtonRelease: doigt.release}[genre](0, point, self.vue)
            doigt.commit()
            if ordre == "apres":
                self.souris(genre, point)
            QTest.qWait(8)
        if ordre == "a_la_fin":  # comme Windows après un appui court
            self.souris(QEvent.MouseButtonPress, points[-1])
            self.souris(QEvent.MouseButtonRelease, points[-1])

    def glisser(self, ordre="apres"):
        depart = min(300, self.vue.height() - 10)
        self.geste([QPoint(60, depart - 12 * pas) for pas in range(16)], ordre)

    def test_glisser_fait_defiler_sans_rien_cocher(self):
        for ordre in self.ORDRES:
            with self.subTest(ordre):
                liste = self.liste()
                self.glisser(ordre)
                self.assertGreater(self.barre.value(), 50)
                self.assertEqual((self.coches(liste), liste.selectedItems()), ([], []))

    def test_un_appui_coche_une_seule_fois(self):
        for ordre in self.ORDRES:
            with self.subTest(ordre):
                liste = self.liste()
                self.glisser(ordre)
                QScroller.scroller(self.vue).stop()
                rang = liste.row(liste.itemAt(QPoint(60, 100)))
                zone = liste.visualItemRect(liste.item(rang))
                # le doigt bouge toujours un peu, ici jusqu'à la ligne du dessous
                point = QPoint(60, zone.center().y() if ordre == "a_la_fin" else zone.bottom() - 1)
                self.geste([point, point + QPoint(2, 3)], ordre)
                self.assertEqual(self.coches(liste), [rang])

    def test_arreter_le_defilement_ne_coche_rien(self):
        for ordre in self.ORDRES:
            with self.subTest(ordre):
                liste = self.liste()
                self.glisser(ordre)
                self.assertEqual(QScroller.scroller(self.vue).state(), QScroller.Scrolling)
                self.geste([QPoint(60, 100)], ordre)
                self.assertEqual(self.coches(liste), [])

    def test_glisser_sans_rien_a_faire_defiler(self):
        for points in ([QPoint(60, 60 - 3 * pas) for pas in range(16)],  # vers le haut
                       [QPoint(60 + 6 * pas, 20) for pas in range(16)]):  # de côté
            liste = self.liste()
            while liste.count() > 3:
                liste.takeItem(3)
            self.geste(points)
            self.assertEqual((self.coches(liste), liste.selectedItems()), ([], []))
            self.geste([QPoint(60, 10)])  # et la liste répond toujours
            self.assertEqual(self.coches(liste), [0])

    def test_fenetre_refermee_pendant_le_defilement(self):
        self.liste()
        self.glisser()
        liste = self.liste()  # ferme la précédente
        self.geste([QPoint(60, 10)])
        self.assertEqual(self.coches(liste), [0])

    def test_boutons_du_panneau(self):
        for ordre in self.ORDRES:
            with self.subTest(ordre):
                clics, contenu, zone = [], QWidget(), QScrollArea()
                colonne = QVBoxLayout(contenu)
                for rang in range(20):
                    bouton = QPushButton(str(rang))
                    bouton.setMinimumHeight(40)
                    bouton.clicked.connect(lambda _, r=rang: clics.append(r))
                    colonne.addWidget(bouton)
                zone.setWidgetResizable(True)
                zone.setWidget(contenu)
                affichage.defiler_au_doigt(zone)
                self.ouvrir(zone)
                self.glisser(ordre)
                self.assertGreater(self.barre.value(), 50)
                self.assertEqual(clics, [])
                self.assertFalse(any(b.isDown() for b in contenu.findChildren(QPushButton)))
                QScroller.scroller(self.vue).stop()
                bouton = next(b for b in contenu.findChildren(QPushButton)
                              if b.mapTo(self.vue, QPoint()).y() > 50)
                self.geste([bouton.mapTo(self.vue, bouton.rect().center())], ordre)
                self.assertEqual(clics, [int(bouton.text())])

    def test_texte_defile_sans_se_selectionner(self):
        for ordre in self.ORDRES:
            with self.subTest(ordre):
                texte = affichage.Journal()
                texte.setPlainText("\n".join(f"ligne {n}" for n in range(200)))
                self.ouvrir(texte)
                self.glisser(ordre)
                self.assertGreater(self.barre.value(), 50)
                self.assertFalse(texte.textCursor().hasSelection())

    def test_boutons_du_journal(self):
        for ordre in self.ORDRES:
            with self.subTest(ordre):
                clics, texte, bouton = [], affichage.Journal(), QPushButton("A+")
                bouton.setMinimumSize(40, 34)
                bouton.clicked.connect(lambda: clics.append(1))
                texte.garnir_coin([bouton])
                texte.setPlainText("\n".join(f"ligne {n}" for n in range(200)))
                self.ouvrir(texte)
                self.glisser(ordre)  # dans le texte
                self.assertGreater(self.barre.value(), 50)
                self.assertEqual(clics, [])
                self.vue = texte.coin
                centre = bouton.geometry().center()
                self.geste([centre], ordre)
                self.assertEqual(clics, [1])
                # parti du bouton, le doigt remonte dans le texte
                self.geste([centre - QPoint(0, 12 * pas) for pas in range(16)], ordre)
                self.assertEqual(clics, [1])

    def test_la_souris_ne_change_pas(self):
        liste = self.liste()
        vraie = Qt.MouseEventNotSynthesized
        # l'appui est pris en compte tout de suite, et glisser ne fait pas défiler
        self.souris(QEvent.MouseButtonPress, QPoint(60, 100), vraie)
        self.assertEqual(len(liste.selectedItems()), 1)
        self.souris(QEvent.MouseMove, QPoint(60, 60), vraie)
        self.souris(QEvent.MouseButtonRelease, QPoint(60, 60), vraie)
        self.assertEqual(self.barre.value(), 0)
        texte = affichage.Journal()
        texte.setPlainText("\n".join(f"ligne {n}" for n in range(200)))
        self.ouvrir(texte)
        self.souris(QEvent.MouseButtonPress, QPoint(5, 20), vraie)
        self.souris(QEvent.MouseMove, QPoint(60, 100), vraie)
        self.souris(QEvent.MouseButtonRelease, QPoint(60, 100), vraie)
        self.assertTrue(texte.textCursor().hasSelection())

    def test_toutes_les_zones_qui_defilent(self):
        creation = re.compile(r"(\S+) = (?:Texte|QScrollArea|Q\w*TextEdit|QTextBrowser"
                              r"|Q(?:List|Tree|Table)(?:View|Widget))\(")
        zones = 0
        for chemin in glob.glob(os.path.join(RACINE, "*.py")):
            with open(chemin, encoding="utf-8") as fichier:
                code = fichier.read()
            for nom in creation.findall(code):
                zones += 1
                with self.subTest(os.path.basename(chemin), zone=nom):
                    self.assertGreaterEqual(code.count(f"defiler_au_doigt({nom})"),
                                            code.count(f"{nom} = Q") + code.count(f"{nom} = Texte("))
        self.assertEqual(zones, 8)  # sans les listes à cocher et le journal, déjà prévus


class FenetreParLangue(unittest.TestCase):
    """La vraie fenêtre principale, dans la langue voulue."""

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.reglages = QSettings(os.path.join(dossier.name, "r.ini"), QSettings.IniFormat)
        self.addCleanup(main.orienter, "fr")
        self.addCleanup(application.setStyleSheet, application.styleSheet())
        self.addCleanup(application.setPalette, application.palette())
        for remplacement in (mock.patch.object(main, "preferences", lambda: self.reglages),
                             mock.patch.object(main, "redemarrage_en_attente", return_value=False),
                             mock.patch.object(main.VerifPlanification, "start"),
                             mock.patch.dict(os.environ, LOCALAPPDATA=dossier.name)):
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def ouvrir(self, langue):
        self.reglages.setValue("langue", langue)
        main.orienter(langue)
        fenetre = main.MainWindow()
        self.addCleanup(fenetre.deleteLater)
        return fenetre


class SensArabe(FenetreParLangue):
    """En arabe, tout se lit de droite à gauche, sauf les chemins, les noms et les mesures."""

    def lignes(self, fenetre):
        """[(texte, écrite de droite à gauche)] du journal."""
        document = fenetre.journal.document()
        blocs = [document.findBlockByNumber(i) for i in range(document.blockCount())]
        return [(bloc.text(), bloc.textDirection() == Qt.RightToLeft) for bloc in blocs]

    def test_espace_libre_du_cote_du_titre(self):
        for langue, cote in (("fr", Qt.AlignLeft), ("ar", Qt.AlignRight)):
            for cle, case in self.ouvrir(langue).pastilles.items():
                case.definir("Titre", "412.60 GB (44 %)", "#ffffff")
                for texte in (case.titre, case.valeur):
                    with self.subTest(langue=langue, case=cle):
                        self.assertEqual(texte.alignment(),
                                         Qt.AlignAbsolute | Qt.AlignVCenter | cote)

    def test_fleche_d_un_groupe_ferme_vers_le_texte(self):
        for langue, fermee in (("fr", "▸"), ("ar", "◂")):
            fenetre = self.ouvrir(langue)
            for groupe, titre in fenetre.titres.items():
                with self.subTest(langue=langue, groupe=groupe):
                    self.assertTrue(titre.text().startswith(fermee))
                    fenetre.replier(groupe)
                    self.assertTrue(titre.text().startswith("▾"))
                    fenetre.replier(groupe)
                    self.assertTrue(titre.text().startswith(fermee))

    def test_ligne_du_journal_qui_commence_par_un_nom_de_disque(self):
        fenetre = self.ouvrir("ar")
        disque = langues.t("ar", "disque", icone="✅", nom="WD_BLACK 1TB", type="SSD", go=932,
                           etat=langues.t("ar", "Healthy"))
        chemin = "C:\\Users\\محمد\\ملف.txt"
        fenetre.ajouter_log("\n".join(["✅ WD", disque, "      ↳ " + chemin, "ipconfig /flushdns",
                                       "•  7-Zip (x64)        24.09  →  25.01", chemin]))
        lignes = self.lignes(fenetre)
        self.assertEqual([droite for _, droite in lignes],
                         [False, True, False, False, True, False])
        self.assertIn("\u202a932 GB\u202c", lignes[1][0])
        self.assertTrue(lignes[2][0].endswith("↳ " + chemin))  # chemin et flèche inchangés
        self.assertIn("\u202a7-Zip (x64)\u202c", lignes[4][0])
        self.assertIn("←", lignes[4][0])
        fenetre.realigner()  # taille du texte changée : chaque ligne garde son sens
        self.assertEqual(self.lignes(fenetre), lignes)

    def test_autres_langues_inchangees(self):
        fenetre = self.ouvrir("fr")
        fenetre.ajouter_log("✅ Disques\n✅ WD • SSD, 932 Go • 41 °C\n▸ Titre\n•  7-Zip  1  →  2")
        self.assertEqual([texte.lstrip("\u00a0") for texte, _ in self.lignes(fenetre)][1:],
                         ["✅ WD • SSD, 932 Go • 41 °C", "▸ Titre", "•  7-Zip  1  →  2"])
        self.assertFalse(any(droite for _, droite in self.lignes(fenetre)))

    def test_mesures_dans_le_bon_ordre(self):
        for mesure in ("41 °C", "3 %", "44%", "28.4 TB", "932 GB", "1024 KB", "85.3 MB/s", "12 ms"):
            with self.subTest(mesure):
                self.assertEqual(langues.ligne_arabe(f"الحرارة: {mesure}"),
                                 f"الحرارة: \u202a{mesure}\u202c")
        # chaque élément d'une liste à sa place, et un chemin sans changement
        self.assertEqual(langues.ligne_arabe("↳ قرص • WD، 9 C:\\a • 41 °C"),
                         "↲ قرص \u200f•\u200f WD\u200f،\u200f 9 C:\\a • 41 °C")
        self.assertEqual(core.taille_lisible(3 * 1024 ** 2, "ar"), "\u202a3.0 MB\u202c")


class PolicesAsiatiques(FenetreParLangue):
    """Qt remplaçait les caractères japonais, chinois et coréens par d'anciennes polices."""

    WINDOWS = ["Arial", "Consolas", "MS UI Gothic", "SimSun", "Segoe UI", "Segoe UI Emoji",
               "Tahoma", "Yu Gothic UI", "Microsoft YaHei UI", "Malgun Gothic"]

    def installer(self, polices):
        remplacement = mock.patch.object(affichage, "QFontDatabase", return_value=mock.Mock(
            families=lambda: polices))
        remplacement.start()
        self.addCleanup(remplacement.stop)

    def test_police_de_la_langue_avant_les_anciennes(self):
        self.installer(self.WINDOWS)
        for langue, premiere in (("ja", "Yu Gothic UI"), ("zh", "Microsoft YaHei UI"),
                                 ("ko", "Malgun Gothic")):
            with self.subTest(langue):
                familles = affichage.completer_police(QFont("Segoe UI", 9), langue).families()
                self.assertEqual(familles[:4], ["Segoe UI", "Arial", "Segoe UI Emoji", premiere])
                self.assertEqual(len(familles), 6)  # les deux autres langues ensuite
                # Windows japonais ou chinois : l'ancienne police n'est plus la première
                for ancienne in ("MS UI Gothic", "SimSun"):
                    familles = affichage.completer_police(QFont(ancienne, 9), langue).families()
                    self.assertEqual(familles[0], "Tahoma")
                    self.assertNotIn(ancienne, familles)

    def test_autres_langues_et_polices_absentes_inchangees(self):
        police = QFont("Consolas", 10)
        for polices in (self.WINDOWS, ["Arial", "Consolas", "MS UI Gothic"]):
            self.installer(polices)
            for langue in main.LANGUES:
                if polices is self.WINDOWS and langue in affichage.POLICES_ASIE:
                    continue
                with self.subTest(langue=langue, polices=len(polices)):
                    self.assertEqual(affichage.completer_police(police, langue), police)

    def test_changement_de_langue_sans_redemarrer(self):
        self.installer(self.WINDOWS)
        menus = QFont("Segoe UI", 9)  # Windows donne sa propre police aux menus
        origine = application.font()
        ancienne = QApplication.font("QMenu")
        self.addCleanup(QApplication.setFont, ancienne, "QMenu")
        QApplication.setFont(menus, "QMenu")
        fenetre = self.ouvrir("fr")
        journal = fenetre.journal.font()
        for langue, premiere in (("ja", "Yu Gothic UI"), ("ko", "Malgun Gothic"), ("fr", None)):
            fenetre.regler("langue", langue)
            with self.subTest(langue):
                for police, base in ((application.font(), origine), (fenetre.journal.font(), journal),
                                     (QApplication.font("QMenu"), menus)):
                    self.assertEqual(police.pointSize(), base.pointSize())
                    if premiere:
                        self.assertEqual(police.families()[0], base.family())
                        self.assertEqual(police.families()[3], premiere)
                    else:
                        self.assertEqual(police, base)

    def test_noms_du_menu_langue_nets_dans_toutes_les_langues(self):
        self.installer(self.WINDOWS)
        menu = self.ouvrir("fr").sous_menus["langue"]
        polices = {action.text(): action.font().families() for action in menu.actions()}
        for nom, premiere in (("日本語", "Yu Gothic UI"), ("中文", "Microsoft YaHei UI"),
                              ("한국어", "Malgun Gothic")):
            self.assertEqual(polices.pop(nom)[3], premiere)
        self.assertFalse(any(polices.values()))


if __name__ == "__main__":
    unittest.main()
