"""Tests de l'affichage : échelle de Windows, petits écrans, listes à cocher au doigt."""
import math
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from PyQt5.QtCore import QEvent, QPoint, QSettings, Qt
from PyQt5.QtGui import QHelpEvent, QTextCursor
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import (
    QApplication, QDialog, QListWidget, QListWidgetItem, QScrollArea, QStyleOptionViewItem, QWidget)

import affichage
import core
import demarrage
import langues
import main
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
        return (self.ouvrir(demarrage.FenetreDemarrage(self.parent, "fr"), [programme], []),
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
        # abrégé à l'écran seulement : la question et la suppression gardent le chemin entier
        self.assertEqual(choisis[0], [chemins[1]])
        self.assertIn(chemins[1], question.call_args.args[2])


class JournalLisible(unittest.TestCase):
    """Analyse « Espace disque » : un long chemin s'étalait sur trois lignes mal alignées."""
    FICHIERS = [(7 * 1024 ** 3, r"C:\pagefile.sys")] + [
        (rang * 1024 ** 3, CheminsLisibles.DOSSIER + f"\\{lieu}\\bin.zip")
        for rang, lieu in ((3, "nurburgring"), (2, "rio"), (1, "spa"))]
    DOSSIERS = [(9 * 1024 ** 3, r"C:\Program Files (x86)\Microsoft Visual Studio")]
    NON_LU = CheminsLisibles.DOSSIER + r"\illisible.bin"

    def analyser(self, langue):
        coeur = core.CoreMaintenance(log=lambda texte: None, langue=langue)
        resultat = ([self.DOSSIERS, self.DOSSIERS], self.FICHIERS, [], (0, 1, [self.NON_LU]))
        with mock.patch.object(coeur, "_lecteurs", return_value=8), \
                mock.patch.object(core, "parcourir", return_value=resultat), \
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


if __name__ == "__main__":
    unittest.main()
