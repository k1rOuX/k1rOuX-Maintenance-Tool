"""Tests des fenêtres de choix et de confirmation : la touche Entrée ne lance jamais une action."""
import gc
import os
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime
from unittest import mock

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtCore import pyqtSignal, QObject, QPoint, QRect, QSettings, Qt
from PyQt5.QtGui import (
    QColor, QFont, QFontInfo, QFontMetrics, QImage, QPainter, QPalette, QTextCursor,
    QTextDocument)
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QListWidget, QMessageBox,
    QPushButton, QRadioButton, QTextEdit, QWidget)

import affichage
import clair_obscur
import courbes
import demarrage
import erreurs
import extras
import historique
import icones
import langues
import main
import menage  # détruit les fenêtres après chaque test
import notification
import originaux
import orphelins
import perso
import questions
import serveurs_dns

application = QApplication.instance() or QApplication([])
COULEURS = {"texte": "#eeeeee", "discret": "#999999", "bord": "#444444", "zone": "#2b2b2b",
            "info": "#64b5f6", "alerte": "#ffb74d", "ok": "#81c784"}


def garder_apparence(test):
    """À appeler avant de changer de thème : tout est rétabli après le test."""
    test.addCleanup(application.setStyleSheet, application.styleSheet())
    test.addCleanup(application.setPalette, application.palette())
    # Python détruirait une fenêtre d'un test précédent pendant que Qt les parcourt toutes
    test.addCleanup(gc.collect)
    gc.collect()


class Menage(unittest.TestCase):
    def test_fenetres_detruites_apres_chaque_test(self):
        # Gardées, elles ralentissaient tous les tests suivants (12 minutes sur GitHub)
        detruites = []

        class Essai(unittest.TestCase):
            def runTest(self):
                fenetre = QWidget()
                fenetre.destroyed.connect(lambda: detruites.append(1))
                self.addCleanup(fenetre.deleteLater)

        resultat = unittest.TestResult()
        Essai().run(resultat)
        self.assertTrue(resultat.wasSuccessful())
        self.assertEqual(detruites, [1])


class Fenetre(QWidget):
    """Ce que les fenêtres de choix lisent dans la fenêtre principale."""
    langue = "fr"
    a_cibler = frozenset()
    paquets = [("7-Zip", "7zip.7zip", "23.01", "24.00")]
    dns = {"carte": "Ethernet", "manuel": False, "panne": False, "actuel": "auto",
           "actuels": ["192.0.2.1"], "inactif6": False, "ipv6": False, "abime": False,
           "garde": False, "retours": ["auto"],
           "auto": {"ms": 9, "possible": True},
           "choix": [{"id": f.id, "marque": f.marque, "genre": f.genre,
                      "categorie": f.categorie, "ms": 9, "bloque": f.bloque,
                      "avantage": f.avantage, "inconvenient": f.inconvenient,
                      "adresses": list(f.v4)} for f in serveurs_dns.fournisseurs("FR")]}

    fichiers = [(5, r"D:\film.mkv")]
    categories = [("temp", 5, "")]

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

    def choisir_la_duree(self, geste):
        """Fait le geste dans la fenêtre, puis « Lancer le test » : rend les minutes."""
        def ouvrir(dialogue):
            dialogue.show()
            geste(dialogue.findChild(main.Minutes), dialogue.findChildren(QRadioButton))
            self.assertTrue(dialogue.isVisible())
            next(b for b in dialogue.findChildren(QPushButton)
                 if b.text() == "Lancer le test").click()
            return dialogue.result()
        with mock.patch.object(self, "ouvrir", ouvrir):
            return main.MainWindow.choisir_duree_memoire(self.fenetre)

    def test_memoire_duree_au_choix(self):
        def taper(texte, touche=None):
            def geste(duree, cases):
                cases[3].click()  # le nombre est prêt à être remplacé
                QTest.keyClicks(duree, texte)
                if touche:  # valide le nombre, sans fermer la fenêtre
                    QTest.keyClick(duree, touche)
            return geste

        for geste, attendu in (
                (lambda duree, cases: None, 5), (lambda duree, cases: cases[2].click(), 30),
                (lambda duree, cases: cases[3].click(), 60),
                (taper("90"), 90), (taper("90", Qt.Key_Return), 90), (taper("7", Qt.Key_Enter), 7),
                (taper("720"), 720), (taper("999"), 99), (taper("0"), 60), (taper("abc"), 60),
                # les boutons choisissent aussi cette durée
                (lambda duree, cases: duree.boutons[1].click(), 65),
                (lambda duree, cases: duree.boutons[0].click(), 55),
                (lambda duree, cases: (duree.setValue(63), duree.boutons[0].click()), 60),
                (lambda duree, cases: (duree.setValue(1), duree.boutons[1].click()), 5),
                (lambda duree, cases: (duree.setValue(3), duree.boutons[0].click()), 1),
                (lambda duree, cases: (duree.setValue(718), duree.boutons[1].click()), 720)):
            self.assertEqual(self.choisir_la_duree(geste), attendu)

    def test_dns(self):
        # un serveur choisi, sinon « Appliquer » est grisé et l'essai ne prouve rien
        self.preparer = lambda dialogue: next(
            b for b in dialogue.findChildren(QRadioButton) if b.isEnabled()).click()
        self.verifier(main.MainWindow.choisir_dns)

    def test_suppressions(self):
        # une case cochée, sinon le bouton est grisé et l'essai ne prouve rien
        self.preparer = lambda dialogue: dialogue.findChild(
            QListWidget).item(0).setCheckState(Qt.Checked)
        self.verifier(main.MainWindow.choisir_fichiers)
        self.par_defaut.clear()
        self.verifier(main.MainWindow.choisir_nettoyage)

    def fermer_avec_entree(self, dialogue):
        """« Fermer » est coloré ; Entrée ferme la fenêtre, quel que soit l'élément actif."""
        self.touche = Qt.Key_Return
        self.assertEqual(self.ouvrir(dialogue), QDialog.Rejected)
        self.assertEqual(self.par_defaut.pop(), ["Fermer"])
        dialogue.deleteLater()

    def test_entrees_orphelines(self):
        element = {"type": "demarrage", "ruche": "HKCU", "chemin": "Run", "valeur": "a",
                   "nom": "a", "fichier": "a.exe"}
        with mock.patch.object(orphelins.Analyse, "start"), \
                mock.patch.object(orphelins, "prochaine_sauvegarde", return_value=("s", [element])), \
                mock.patch.object(orphelins, "oui_non", return_value=True), \
                mock.patch.object(orphelins, "supprimer") as suppression, \
                mock.patch.object(orphelins, "restaurer") as restauration:
            for actif in range(5):
                dialogue = orphelins.FenetreOrphelins(self.fenetre, "fr")
                dialogue.remplir([element], "")
                dialogue.lignes[0][0].setCheckState(0, Qt.Checked)
                self.assertTrue(all(b.isEnabled() for b in dialogue.boutons))
                self.preparer = lambda d: (d.boutons + [d.arbre])[actif].setFocus()
                self.fermer_avec_entree(dialogue)
        suppression.assert_not_called()
        restauration.assert_not_called()

    def test_programmes_au_demarrage(self):
        element = {"id": "a", "type": "approuve", "nom": "a", "editeur": "", "fichier": "a.exe",
                   "actif": True, "microsoft": False}
        with mock.patch.object(demarrage.Analyse, "start"), \
                mock.patch.object(demarrage, "oui_non", return_value=True), \
                mock.patch.object(demarrage, "FenetreDetails") as details, \
                mock.patch.object(demarrage.QMessageBox, "information"), \
                mock.patch.object(demarrage, "appliquer") as application_, \
                mock.patch.object(demarrage, "annuler") as annulation:
            for actif in range(7):
                dialogue = demarrage.FenetreDemarrage(self.fenetre, "fr", COULEURS)
                dialogue.remplir([element], [])
                ligne = dialogue.lignes[0][0]
                ligne.setCheckState(0, Qt.Unchecked)
                dialogue.arbre.setCurrentItem(ligne)
                cibles = dialogue.boutons + [dialogue.bouton_details, dialogue.arbre,
                                             dialogue.masquer]
                self.assertTrue(all(c.isEnabled() for c in cibles))
                self.preparer = lambda _: cibles[actif].setFocus()
                self.fermer_avec_entree(dialogue)
        for action in (details, application_, annulation):
            action.assert_not_called()

    def test_details_d_un_programme_au_demarrage(self):
        element = {"nom": "a", "type": "approuve", "editeur": "", "fichier": "a.exe", "commande": "a.exe"}
        element["actif"] = True
        lu = {"editeur": "", "taille": 3, "fichier": r"C:\a.exe", "commande": "a.exe"}
        with mock.patch.object(demarrage.maj, "ouvrir") as adresse, \
                mock.patch.object(demarrage.Empreinte, "start"):
            for resultat in (None, (lu, r"C:\a.exe")):  # pendant et après la recherche
                self.fermer_avec_entree(demarrage.FenetreDetails(
                    self.fenetre, "fr", element, mock.Mock(resultat=resultat), COULEURS))
        adresse.assert_not_called()

    def test_restauration_des_entrees_orphelines(self):
        """La question nomme les entrées ; le message dit s'il en reste de plus anciennes."""
        a, b = ({"type": "demarrage", "ruche": "HKCU", "chemin": "Run", "valeur": n, "nom": n}
                for n in ("Alpha", "Beta"))
        for suivante, reste in ((("ancienne", [a]), True), (("modifiée", []), False),
                                (None, False)):
            annonces, questions = [], []
            with mock.patch.object(orphelins.Analyse, "start"), \
                    mock.patch.object(orphelins, "prochaine_sauvegarde",
                                      side_effect=[("récente", [b]), suivante]), \
                    mock.patch.object(orphelins, "oui_non", side_effect=lambda *x:
                                      questions.append(x[2]) or True), \
                    mock.patch.object(orphelins, "restaurer", return_value=[b]) as restauration:
                dialogue = orphelins.FenetreOrphelins(self.fenetre, "fr")
                dialogue.annoncer = lambda *x: annonces.extend(x)
                dialogue.defaire()
            restauration.assert_called_once_with("récente")
            self.assertIn("récente", questions[0])
            self.assertIn("Beta", questions[0])
            for texte in annonces:  # journal et fenêtre
                self.assertEqual("peuvent encore être restaurées" in texte, reste)
            dialogue.deleteLater()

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

    def test_mettre_a_jour_grise_quand_rien_n_est_coche(self):
        etats = []

        def essayer(dialogue):
            dialogue.show()
            bouton = next(b for b in dialogue.findChildren(QPushButton) if b.text() == "Mettre à jour")
            case = dialogue.findChild(QListWidget).item(0)
            for etat in (Qt.Checked, Qt.Unchecked, Qt.Checked, Qt.Unchecked):
                case.setCheckState(etat)
                etats.append(bouton.isEnabled())
            bouton.click()  # grisé : sans effet
            dialogue.close()
            return dialogue.result()

        with mock.patch.object(main.QDialog, "exec_", essayer):
            self.assertIsNone(main.MainWindow.choisir_mises_a_jour(self.fenetre))
            with mock.patch.object(self.fenetre, "a_cibler", {"7zip.7zip"}, create=True):
                self.preparer = lambda d: etats.append(next(
                    b for b in d.findChildren(QPushButton) if b.text() == "Mettre à jour").isEnabled())
                self.touche = Qt.Key_Return
                with mock.patch.object(main.QDialog, "exec_", lambda d: self.ouvrir(d)):
                    main.MainWindow.choisir_mises_a_jour(self.fenetre)
        self.assertEqual(etats, [True, False, True, False, False])  # rien de coché à l'ouverture

    def test_navigateur_ouvert_signale_avant_le_nettoyage(self):
        """Sa ligne est grisée : la fenêtre dit d'emblée quoi faire, dans toutes les langues."""
        categories = [("temp", 5, ""), ("edge", 5, "bloque_navigateur"),
                      ("chrome", 5, "bloque_navigateur"), ("firefox", 0, "bloque_navigateur"),
                      ("wu", 5, "bloque_reboot")]  # Firefox : ouvert, mais rien à vider
        self.touche = Qt.Key_Return
        for langue in ["fr", "en", *langues.AUTRES]:
            with self.subTest(langue), mock.patch.object(self.fenetre, "langue", langue), \
                    mock.patch.object(self.fenetre, "categories", categories):
                textes = []
                self.preparer = lambda d: textes.extend(e.text() for e in d.findChildren(QLabel))
                main.MainWindow.choisir_nettoyage(self.fenetre)
                consignes = [texte for texte in textes if texte.startswith("⚠️")]
                noms = "Microsoft Edge", "Google Chrome"
                self.assertEqual(consignes, ["\n".join(
                    "⚠️ " + langues.t(langue, "fermer_navigateur", nom=nom) for nom in noms)])
                for nom, ligne in zip(noms, consignes[0].split("\n")):
                    self.assertIn(nom, ligne)
        with mock.patch.object(self.fenetre, "categories", [("chrome", 5, "")]):
            textes = []
            main.MainWindow.choisir_nettoyage(self.fenetre)
            self.assertFalse(any(texte.startswith("⚠️") for texte in textes))

    def test_avertissements_mis_en_valeur(self):
        self.touche = Qt.Key_Return
        for ouvrir, reglage in ((main.MainWindow.choisir_nettoyage,
                                 {"categories": [("chrome", 5, "bloque_navigateur")]}),
                                (main.MainWindow.choisir_dns,
                                 {"dns": {**self.fenetre.dns, "abime": True}}),
                                (main.MainWindow.choisir_composants, {"langue": "fr"})):
            noms = []
            self.preparer = lambda d: noms.extend(e.objectName() for e in d.findChildren(QLabel)
                                                  if e.text().startswith("⚠️"))
            with self.subTest(ouvrir.__name__), \
                    mock.patch.multiple(self.fenetre, create=True, **reglage):
                ouvrir(self.fenetre)
                self.assertEqual(noms, ["consigne"])

    def test_consigne_lisible_dans_tous_les_themes(self):
        def clarte(couleur):
            r, v, b = (c / 3294.6 if c <= 10 else ((c / 255 + 0.055) / 1.055) ** 2.4
                       for c in main.QColor(couleur).getRgb()[:3])
            return 0.2126 * r + 0.7152 * v + 0.0722 * b

        for theme, (fond, *_) in main.THEMES.items():
            alerte = main.COULEURS_JOURNAL[theme]["alerte"]
            clair, sombre = sorted((clarte(alerte), clarte(perso.melange(alerte, fond, perso.TEINTE))),
                                   reverse=True)
            with self.subTest(theme):
                self.assertGreaterEqual((clair + 0.05) / (sombre + 0.05), 4.5)

    def test_reglage_dns_garde_annonce(self):
        """La promesse « seront enregistrés » était fausse dès le deuxième changement."""
        self.touche = Qt.Key_Return
        for garde, retours, dans_la_fenetre, dans_la_question in (
                (False, ["auto"], "dns_garde_actuels", "dns_garde_actuels"),
                (True, ["auto"], "dns_garde_origine", "dns_garde_origine"),
                (True, ["google"], "dns_garde_origine", "dns_est_origine")):
            textes = []

            def choisir(dialogue):
                textes.extend(z.text() for z in dialogue.findChildren(QLabel))
                next(b for b in dialogue.findChildren(QRadioButton)
                     if b.text().startswith("Google")).click()
                return QDialog.Accepted

            with mock.patch.dict(self.fenetre.dns, garde=garde, retours=retours), \
                    mock.patch.object(main.QDialog, "exec_", choisir), \
                    mock.patch.object(main, "oui_non", return_value=True) as question:
                self.assertEqual(main.MainWindow.choisir_dns(self.fenetre)["id"], "google")
            lignes = question.call_args.args[2].splitlines()
            for cle in ("dns_garde_actuels", "dns_garde_origine", "dns_est_origine"):
                texte = langues.t("fr", cle)
                self.assertEqual(texte in textes, cle == dans_la_fenetre, cle)
                self.assertEqual(texte in lignes, cle == dans_la_question, cle)

    def test_serveur_qui_ne_repond_pas_grise_en_entier(self):
        """Ce qu'il bloque restait en blanc, comme s'il pouvait être choisi."""
        garder_apparence(self)
        choix = [dict(c, ms=None if c["id"] == "quad9" else 9) for c in self.fenetre.dns["choix"]]
        vus = {}

        def regarder(dialogue):
            dialogue.setAttribute(Qt.WA_DontShowOnScreen)
            dialogue.show()
            for case in dialogue.findChildren(QRadioButton):
                bloc = case.parentWidget().layout()
                rang = bloc.indexOf(case)
                for zone in (bloc.itemAt(rang + 1).widget(), bloc.itemAt(rang + 2).widget()):
                    vus.setdefault(case.text().split(" (")[0], []).append(
                        (zone.isEnabled(), affiche(zone, main.THEMES[theme][2])))
            return QDialog.Rejected

        def affiche(zone, couleur):
            """Le texte a-t-il des points de cette couleur ?"""
            image = zone.grab().toImage()
            return any(image.pixelColor(x, y).name() == couleur.lower()
                       for x in range(image.width()) for y in range(image.height()))

        for theme in ("cx", "clair"):
            main.appliquer_theme(theme)
            vus.clear()
            with mock.patch.dict(self.fenetre.dns, choix=choix), \
                    mock.patch.object(main.QDialog, "exec_", regarder):
                self.assertIsNone(main.MainWindow.choisir_dns(self.fenetre))
            self.assertEqual(vus["Quad9"], [(False, False)] * 2, theme)
            self.assertEqual(vus["CleanBrowsing"][0], (True, True), theme)

    def test_raison_d_un_serveur_muet_lisible(self):
        """Quad9 était grisé en France, sans explication."""
        raison = langues.t("fr", "dns_quad9_france")
        for ms, cle in ((None, "dns_quad9_france"), (9, None)):
            choix = [dict(c, ms=ms, raison=cle) if c["id"] == "quad9" else c
                     for c in self.fenetre.dns["choix"]]
            vus = []

            def regarder(dialogue):
                case = next(b for b in dialogue.findChildren(QRadioButton)
                            if b.text().startswith("Quad9"))
                bloc = case.parentWidget().layout()
                suivant = bloc.itemAt(bloc.indexOf(case) + 1).widget()
                vus.append((case.isEnabled(), suivant.text() == raison, suivant.isEnabled()))
                vus.append(sum(z.text() == raison for z in dialogue.findChildren(QLabel)))
                return QDialog.Rejected

            with self.subTest(ms=ms), mock.patch.dict(self.fenetre.dns, choix=choix), \
                    mock.patch.object(main.QDialog, "exec_", regarder):
                main.MainWindow.choisir_dns(self.fenetre)
                self.assertEqual(vus, [(False, True, True), 1] if cle else [(True, False, True), 0])

    def test_ce_que_bloque_un_dns_est_dit_avant_de_choisir(self):
        """L'onglet « Anti-publicités » taisait la protection contre les sites malveillants."""
        self.touche = Qt.Key_Return
        attendu = ("Bloque\u00a0: sites malveillants, faux sites (hameçonnage), serveurs qui pilotent "
                   "des PC infectés, publicités, pisteurs")
        textes, onglets = [], []

        def choisir(dialogue):
            textes.extend(z.text() for z in dialogue.findChildren(QLabel))
            onglets.extend(b.text() for b in dialogue.findChildren(main.QPushButton)
                           if b.objectName() == "categorie")
            next(b for b in dialogue.findChildren(QRadioButton)
                 if b.text().startswith("DNS4EU (anti-malveillants + anti-publicités)  —")).click()
            return QDialog.Accepted

        with mock.patch.object(main.QDialog, "exec_", choisir), \
                mock.patch.object(main, "oui_non", return_value=True) as question:
            self.assertEqual(main.MainWindow.choisir_dns(self.fenetre)["id"], "dns4eu_pub")
        self.assertEqual(onglets, ["Sans filtre", "Anti-malveillants",
                                   "Anti-malveillants + anti-publicités", "Famille"])
        self.assertIn(attendu, textes)
        self.assertIn("Ne bloque rien, pas même les sites dangereux", textes)
        lignes = question.call_args.args[2].splitlines()
        self.assertIn("DNS4EU (anti-malveillants + anti-publicités)", lignes[0])
        self.assertEqual(lignes[1], attendu)

    def test_defilement_des_dns_selon_l_onglet_ouvert(self):
        """La barre de défilement suivait l'onglet le plus long, même quand tout tenait."""
        vus = {}

        def regarder(dialogue):
            dialogue.setAttribute(Qt.WA_DontShowOnScreen)
            dialogue.show()
            zone = dialogue.findChild(main.QScrollArea)
            for bouton in dialogue.findChildren(main.QPushButton):
                if bouton.objectName() != "categorie":
                    continue
                bouton.click()
                for _ in range(5):
                    QApplication.processEvents()
                visibles = [c for c in zone.findChildren(QRadioButton) if c.isVisible()]
                # hauteur des textes de l'onglet, comparée à la place disponible
                page = visibles[0].parentWidget()
                besoin = page.layout().totalHeightForWidth(zone.viewport().width())
                vus[bouton.text()] = (len(visibles), max(0, besoin - zone.viewport().height()),
                                      zone.verticalScrollBar().maximum())
            return QDialog.Rejected

        with mock.patch.object(main.QDialog, "exec_", regarder):
            main.MainWindow.choisir_dns(self.fenetre)
        self.assertEqual(len(vus), 4)
        for onglet, (nombre, depasse, defile) in vus.items():
            attendu = sum(langues.t("fr", "dns_cat_" + c["categorie"]).lower() == onglet.lower()
                          for c in self.fenetre.dns["choix"])
            self.assertEqual((nombre, defile), (attendu, depasse), onglet)

    def test_fenetre_des_dns_tient_dans_un_petit_ecran(self):
        self.touche, hauteurs = Qt.Key_Return, []
        self.preparer = lambda d: hauteurs.append(
            (d.minimumSizeHint().height(), d.findChild(main.QScrollArea).minimumHeight()))
        for place in (1000, 480):
            with mock.patch.object(main.affichage, "place", lambda *_, h=place: (900, h)):
                main.MainWindow.choisir_dns(self.fenetre)
        (grande, liste), (petite, liste_reduite) = hauteurs
        self.assertEqual(liste, 420)
        self.assertLess(liste_reduite, 420)
        self.assertGreater(grande, 480)
        self.assertLessEqual(petite, 480)

    def test_dns_d_origine_abimes_signales(self):
        for abime in (False, True):
            with mock.patch.dict(self.fenetre.dns, abime=abime):
                textes = []
                self.preparer = lambda d: textes.extend(e.text() for e in d.findChildren(QLabel))
                self.touche = Qt.Key_Return
                main.MainWindow.choisir_dns(self.fenetre)
            self.assertEqual("⚠️ " + langues.t("fr", "dns_abime") in textes, abime)


class Coeur:
    """Remplace CoreMaintenance : note les étapes lancées, sans toucher au PC."""
    partiel, annule, etat, rapport = False, False, None, ""
    categories = erreurs_disque = reseau = a_voir = dns = None
    dns_restaurable = erreur_memoire = securite = None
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
        self.assertIn("•  Vérifier l'image Windows (DISM)", self.textes[1])

    def test_etapes_alignees_a_droite_en_arabe(self):
        with mock.patch.object(Fenetre, "langue", "ar"):
            self.demander(lambda b: b.close())
        self.assertRegex(self.textes[1], "\u200f•  .*\\(DISM\\)")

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



class FausseZone:
    """Les appels à Windows, notés au lieu d'être faits."""

    def __init__(self, refus=()):
        self.refus, self.appels, self.fenetres, self.icones = refus, [], {}, 0
        self.logos = []  # (action, champs, image, bulle)

    def ouvrir(self, recevoir):
        numero = len(self.appels) + 1
        self.fenetres[numero] = recevoir
        return numero

    def fermer(self, fenetre):
        del self.fenetres[fenetre]

    def charger(self, chemin):
        self.icones += 1
        return 5 if os.path.isfile(chemin) else None

    def cote(self):
        return 16

    def convertir(self, image):
        self.icones += 1
        return 100 + self.icones

    def liberer(self, icone):
        self.icones -= 1

    def demander(self, action, d):
        self.logos.append((action, d.champs, d.icone, d.bulle))
        etat = "cachée" if d.etat and d.masque else "visible"
        texte = d.titre + "|" + d.texte if d.champs & notification.CHAMP_TEXTE else ""
        self.appels.append((action, etat, texte))
        return (action, etat) not in self.refus

    def montrees(self):
        return [(etat, texte) for action, etat, texte in self.appels if action == notification.MODIFIER]

    def signal(self, evenement):
        for recevoir in list(self.fenetres.values()):
            recevoir(evenement)
        application.processEvents()


def vraie_zone():
    """Celle de l'application, jamais une deuxième : Windows garde la fonction de la première pour
    toutes ses fenêtres, et Python plante dès que cette fonction n'existe plus."""
    return notification.zone()


class Notifications(unittest.TestCase):
    """Une icône apparaissait près de l'horloge à chaque notification, pendant 15 secondes."""

    def ouvrir(self, *refus):
        self.zone = FausseZone(refus)
        remplacement = mock.patch.object(notification, "zone", return_value=self.zone)
        remplacement.start()
        self.addCleanup(remplacement.stop)
        self.vus = []
        n = notification.Notification(main.chemin_ressource("icone.ico"))
        n.cliquee.connect(lambda: self.vus.append("clic"))
        n.finie.connect(lambda: self.vus.append("fin"))
        return n

    def assertRienNeReste(self, n):
        self.assertEqual((self.zone.fenetres, self.zone.icones, n.donnees), ({}, 0, None))
        self.assertEqual(self.zone.appels[-1][0], notification.RETIRER)
        self.assertFalse(n.attente.isActive() or n.duree.isActive())

    def test_icone_toujours_cachee(self):
        for evenement, attendu in ((0x405, ["fin", "clic"]), (0x404, ["fin"]), (0x403, ["fin"])):
            n = self.ouvrir()
            n.montrer("Titre", "Texte")
            self.zone.signal(notification.AFFICHEE)
            n.secourir()  # délai passé : la notification est bien là, rien à refaire
            self.assertEqual(self.vus, [])
            self.zone.signal(evenement)
            self.zone.signal(evenement)  # Windows répond parfois deux fois
            self.assertEqual(self.vus, attendu)
            self.assertEqual({etat for _, etat, _ in self.zone.appels}, {"cachée"})
            self.assertEqual(self.zone.montrees(), [("cachée", "Titre|Texte")])
            self.assertRienNeReste(n)

    def test_double_reponse_dans_le_meme_instant(self):
        n = self.ouvrir()
        n.montrer("Titre", "Texte")
        recevoir, = self.zone.fenetres.values()
        recevoir(0x404)
        recevoir(0x404)
        application.processEvents()
        self.assertEqual(self.vus, ["fin"])

    def test_notification_jamais_perdue(self):
        """Une version de Windows peut refuser l'icône cachée, ou l'accepter sans rien montrer."""
        for refus in ((notification.AJOUTER, "cachée"), (notification.MODIFIER, "cachée"), None):
            with self.subTest(refus):
                n = self.ouvrir(*filter(None, [refus]))
                n.montrer("Titre", "Texte")
                if refus is None:
                    self.assertTrue(n.attente.isActive())
                    n.attente.timeout.emit()
                self.assertEqual(self.zone.montrees()[-1], ("visible", "Titre|Texte"))
                self.assertEqual((len(self.zone.fenetres), self.zone.icones), (1, 1))
                self.assertFalse(n.attente.isActive())
                self.assertTrue(n.duree.isActive())
                self.zone.signal(0x400)  # clic sur l'icône elle-même
                self.assertEqual(self.vus, ["fin", "clic"])
                self.assertRienNeReste(n)

    def test_tout_refuse(self):
        """La maintenance mensuelle attend la fin pour se fermer : elle vient toujours."""
        n = self.ouvrir(*[(notification.AJOUTER, etat) for etat in ("cachée", "visible")])
        n.montrer("Titre", "Texte")
        self.assertEqual((self.zone.fenetres, self.zone.icones), ({}, 0))
        self.assertTrue(n.duree.isActive())
        n.duree.timeout.emit()
        self.assertEqual(self.vus, ["fin"])

    def test_la_suivante_remplace_la_precedente(self):
        n = self.ouvrir()
        n.montrer("Un", "")
        ancienne, = self.zone.fenetres.values()
        ancienne(0x404)  # réponse encore en route
        n.montrer("Deux", "")
        application.processEvents()
        self.assertEqual((self.vus, len(self.zone.fenetres), self.zone.icones), ([], 1, 1))
        n.retirer()
        self.assertRienNeReste(n)
        nombre = len(self.zone.appels)
        n.retirer()
        self.assertEqual(len(self.zone.appels), nombre)

    def test_textes_trop_longs(self):
        """Windows limite les textes ; un emoji n'est jamais coupé en deux."""
        n = self.ouvrir()
        n.montrer("a" * 300, "é" * 254 + "🚀" + "b")
        self.assertEqual(self.zone.montrees(), [("cachée", "a" * 63 + "|" + "é" * 254)])
        self.assertEqual(notification.couper("🚀🚀", 4), "🚀🚀")
        n.retirer()

    def test_clic_ramene_la_fenetre(self):
        fenetre = main.MainWindow()
        self.addCleanup(fenetre.deleteLater)
        self.ouvrir()
        with mock.patch.object(fenetre, "activateWindow") as activer:
            fenetre.signaler("Titre", "Texte")
            self.zone.signal(notification.AFFICHEE)
            activer.assert_not_called()
            self.zone.signal(0x405)
            activer.assert_called_once()
        fenetre.signaler("Titre", "Texte")
        fenetre.close()
        self.assertRienNeReste(fenetre.notification)

    def test_sans_windows(self):
        n = notification.Notification("absente.ico")
        with mock.patch.object(notification, "zone", return_value=None):
            n.montrer("Titre", "Texte")
            self.assertTrue(n.duree.isActive())
            n.retirer()

    @unittest.skipUnless(sys.platform == "win32", "fenêtre et messages de Windows")
    def test_vraies_reponses_de_windows(self):
        """Seule la notification elle-même est imitée."""
        import ctypes
        self.vus = []
        n = notification.Notification(main.chemin_ressource("icone.ico"))
        self.addCleanup(n.retirer)
        n.cliquee.connect(lambda: self.vus.append("clic"))
        vraie = vraie_zone()
        with mock.patch.object(notification, "zone", return_value=vraie), \
                mock.patch.object(vraie, "demander", return_value=True):
            n.montrer("Titre", "Texte")
            fenetre = n.donnees.fenetre
            self.assertTrue(n.donnees.icone)
            self.assertEqual(n.donnees.taille, 976)
            for evenement in (notification.AFFICHEE, 0x405):
                ctypes.windll.user32.PostMessageW(
                    ctypes.c_void_p(fenetre), notification.RAPPEL, ctypes.c_void_p(0),
                    ctypes.c_void_p(1 << 16 | evenement))
            limite = time.monotonic() + 5
            while not self.vus and time.monotonic() < limite:
                application.processEvents()
            self.assertEqual(self.vus, ["clic"])
            self.assertFalse(ctypes.windll.user32.IsWindow(ctypes.c_void_p(fenetre)))


class Logo(unittest.TestCase):
    """Le logo animé près de l'horloge, pendant la maintenance mensuelle."""

    def ouvrir(self):
        self.zone = FausseZone()
        remplacement = mock.patch.object(notification, "zone", return_value=self.zone)
        remplacement.start()
        self.addCleanup(remplacement.stop)
        logo = notification.LogoAnime()
        self.addCleanup(logo.retirer)
        return logo

    def test_du_debut_a_la_fin(self):
        logo = self.ouvrir()
        logo.montrer("Étape 1")
        for _ in range(notification.IMAGES):
            logo.rotation.timeout.emit()
        logo.montrer("É" * 200)
        ajout, *rotation, bulle = self.zone.logos
        self.assertEqual((ajout[0], ajout[3]), (notification.AJOUTER, "Étape 1"))
        # cinq images différentes, puis la première de nouveau ; la bulle n'est pas renvoyée
        self.assertEqual([image for _, _, image, _ in rotation], [102, 103, 104, 105, 101])
        self.assertEqual({(a, c) for a, c, _, _ in rotation},
                         {(notification.MODIFIER, notification.CHAMP_ICONE)})
        self.assertEqual((bulle[0], bulle[3]), (notification.MODIFIER, "É" * 127))
        self.assertEqual({etat for _, etat, _ in self.zone.appels}, {"visible"})
        self.zone.signal(0x202)  # un clic n'y fait rien
        self.assertTrue(logo.rotation.isActive())
        logo.retirer()
        self.assertEqual(self.zone.logos[-1][0], notification.RETIRER)
        self.assertEqual((self.zone.fenetres, self.zone.icones), ({}, 0))
        self.assertFalse(logo.rotation.isActive())
        nombre = len(self.zone.logos)
        logo.retirer()
        self.assertEqual(len(self.zone.logos), nombre)

    def test_barre_des_taches_absente_puis_de_retour(self):
        """L'Explorateur redémarre : l'icône revient, sans la redemander quinze fois par seconde."""
        logo = self.ouvrir()
        with mock.patch.object(notification.time, "monotonic", return_value=100) as heure:
            logo.montrer("Étape 1")
            self.zone.refus = [(a, "visible") for a in (notification.AJOUTER, notification.MODIFIER)]
            for _ in range(20):
                logo.tourner()
            self.assertEqual([a for a, *_ in self.zone.logos],
                             [notification.AJOUTER, notification.MODIFIER])
            heure.return_value += notification.REPRISE
            for _ in range(20):
                logo.tourner()
            self.assertEqual([a for a, *_ in self.zone.logos[2:]], [notification.AJOUTER])
            self.zone.refus = ()
            heure.return_value += notification.REPRISE
            logo.tourner()
            self.assertEqual((self.zone.logos[-1][0], self.zone.logos[-1][3]),
                             (notification.AJOUTER, "Étape 1"))
            logo.tourner()
            self.assertEqual(self.zone.logos[-1][0], notification.MODIFIER)

    def test_sans_windows(self):
        logo = notification.LogoAnime()
        with mock.patch.object(notification, "zone", return_value=None):
            logo.montrer("Étape 1")
            self.assertFalse(logo.rotation.isActive())
            logo.retirer()

    def test_dessin(self):
        """À toutes les échelles : la roue tourne, le « k1 » reste net et ne bouge pas."""
        pas = 360 / icones.DENTS / notification.IMAGES
        for cote in (16, 20, 24, 28, 32, 40, 48):
            images = [icones.petit_logo(cote, n * pas) for n in range(notification.IMAGES + 1)]
            self.assertEqual(images[0].width(), cote)
            self.assertEqual(images[0], images[-1], "la boucle saute")
            for avant, apres in zip(images, images[1:]):
                self.assertNotEqual(avant, apres, cote)
            centre = QRect(round(cote * .32), round(cote * .32), cote // 3, cote // 3)
            milieux = [i.copy(centre) for i in images]
            self.assertTrue(all(milieu == milieux[0] for milieu in milieux), cote)
            couleurs = {images[0].pixelColor(x, y).name() for x in range(cote) for y in range(cote)}
            self.assertLessEqual({icones.BLANC, icones.VERT}, couleurs, cote)

    def test_meme_vitesse_que_dans_la_fenetre(self):
        roue = main.Roue()
        roue.tourner()
        fenetre = roue.angle / 30  # degrés par milliseconde
        logo = 360 / icones.DENTS / notification.IMAGES / notification.RYTHME
        self.assertAlmostEqual(logo / fenetre, 1, delta=.05)

    def test_format_de_windows(self):
        image = icones.petit_logo(20, 0)
        donnees = notification.format_icone(image)
        self.assertEqual(len(donnees), 40 + 20 * 20 * 4 + 20 * 4)
        bleu, vert, rouge, opacite = donnees[40 + 4 * (9 * 20 + 1):][:4]  # 10e ligne depuis le bas
        self.assertEqual(image.pixelColor(1, 10).getRgb(), (rouge, vert, bleu, opacite))

    @unittest.skipUnless(sys.platform == "win32", "icônes de Windows")
    def test_vraies_icones_de_windows(self):
        """Seul l'ajout à la barre des tâches est imité."""
        vraie = vraie_zone()
        logo = notification.LogoAnime()
        with mock.patch.object(notification, "zone", return_value=vraie), \
                mock.patch.object(vraie, "demander", return_value=True):
            logo.montrer("Étape 1")
            self.assertEqual(len(set(filter(None, logo.images))), notification.IMAGES)
            logo.retirer()


class BoutonParDefaut(unittest.TestCase):
    """Le bouton coloré est toujours celui que la touche Entrée déclenche."""

    def fond(self, bouton):
        """Couleur réellement dessinée près du bord gauche, hors du texte."""
        application.processEvents()
        return bouton.grab().toImage().pixelColor(6, bouton.height() // 2).name()

    def fenetre(self):
        dialogue = QDialog()
        disposition = QHBoxLayout(dialogue)
        boutons = [QPushButton(texte) for texte in ("Oui", "Non")]
        for bouton in boutons:
            disposition.addWidget(bouton)
        boutons[1].setDefault(True)
        boutons[1].setFocus()
        dialogue.show()
        self.addCleanup(dialogue.deleteLater)
        return dialogue, boutons

    def test_couleur_du_theme(self):
        garder_apparence(self)
        with mock.patch.object(main, "enregistrer_image", return_value=""):
            for theme, couleurs in main.THEMES.items():
                main.appliquer_theme(theme)
                dialogue, (oui, non) = self.fenetre()
                accent = couleurs[5].lower()
                self.assertEqual(self.fond(non), accent, theme)
                self.assertNotEqual(self.fond(oui), accent, theme)
                taille = oui.size()
                dialogue.activateWindow()
                oui.setFocus()  # touche Tab : la couleur suit
                self.assertEqual(oui.isDefault(), self.fond(oui) == accent, theme)
                self.assertEqual(oui.size(), taille)
                non.setEnabled(False)
                non.setDefault(True)
                self.assertNotEqual(self.fond(non), accent, theme)

    def test_fenetre_des_couleurs(self):
        dialogue = main.perso.DialogueCouleurs(None, "fr", "cx", main.THEMES,
                                               main.COULEURS_JOURNAL)
        dialogue.show()
        self.addCleanup(dialogue.deleteLater)
        self.assertTrue(dialogue.valider.isDefault())
        self.assertEqual(self.fond(dialogue.valider), "#1976d2")
        # avertissement mis en valeur comme partout ; la fenêtre ne change pas de taille
        self.assertEqual(dialogue.avis.objectName(), "consigne")
        self.assertTrue(dialogue.avis.isHidden())
        dialogue.couleurs["discret"] = dialogue.couleurs["zone"]
        application.processEvents()
        taille = dialogue.size()
        dialogue.actualiser()
        application.processEvents()
        self.assertFalse(dialogue.avis.isHidden())
        self.assertIn("⚠️", dialogue.avis.text())
        # cette fenêtre a ses propres couleurs fixes, celles du thème « Clair »
        alerte = QColor(main.COULEURS_JOURNAL["clair"]["alerte"])
        self.assertEqual(dialogue.avis.palette().color(QPalette.WindowText), alerte)
        self.assertLess(abs(dialogue.height() - taille.height()), 5)


class RangementDesBoutons(unittest.TestCase):
    """Actions à gauche, « Actualiser » et « Fermer » à droite, dans toutes ces fenêtres."""

    def verifier(self, dialogue, gauche, droite):
        dialogue.show()
        self.addCleanup(dialogue.deleteLater)
        application.processEvents()
        langue = dialogue.langue
        boutons = sorted(dialogue.findChildren(QPushButton), key=lambda b: b.x(),
                         reverse=dialogue.layoutDirection() == Qt.RightToLeft)
        self.assertEqual([b.text() for b in boutons],
                         [langues.t(langue, c) for c in gauche + droite])
        # chaque bouton garde la largeur de son texte : l'espace libre est entre les deux groupes
        for bouton in boutons:
            self.assertEqual(bouton.width(), bouton.sizeHint().width(), bouton.text())
        espaces = [b.x() - a.geometry().right() for a, b in zip(boutons, boutons[1:])]
        self.assertEqual(espaces.index(max(espaces)), len(gauche) - 1)
        # la touche Tab suit l'ordre affiché
        suivant, parcours = boutons[0], []
        while len(parcours) < len(boutons):
            if suivant in boutons:
                parcours.append(suivant)
            suivant = suivant.nextInFocusChain()
        self.assertEqual(parcours, boutons)

    def test_toutes_les_langues(self):
        parent = Fenetre()
        self.addCleanup(parent.deleteLater)
        element = {"nom": "a", "type": "approuve", "editeur": "", "fichier": "a.exe",
                   "actif": True}
        with mock.patch.object(demarrage.Analyse, "start"), \
                mock.patch.object(orphelins.Analyse, "start"):
            for langue in ["fr", "en", *langues.AUTRES]:
                with self.subTest(langue):
                    self.verifier(demarrage.FenetreDemarrage(parent, langue, COULEURS),
                                  ["appliquer", "defaire", "details"], ["actualiser", "fermer"])
                    self.verifier(demarrage.FenetreDetails(parent, langue, element,
                                                           mock.Mock(resultat=None), COULEURS),
                                  ["ouvrir_dossier", "chercher_web", "voir_virustotal"],
                                  ["fermer"])
                    self.verifier(orphelins.FenetreOrphelins(parent, langue),
                                  ["orph_supprimer", "orph_restaurer"], ["actualiser", "fermer"])


class DetailsAffiches(unittest.TestCase):
    """« Détails » d'un programme au démarrage : ce que la fenêtre montre, copie et envoie."""
    ELEMENT = {"nom": "Outil", "type": "approuve", "editeur": "", "fichier": "a.exe",
               "actif": True, "ruche": "HKCU", "sous": "Run"}

    def setUp(self):
        self.parent = Fenetre()
        self.addCleanup(self.parent.deleteLater)
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        rapport = mock.patch.object(demarrage.erreurs, "noter")
        rapport.start()
        self.addCleanup(rapport.stop)
        self.fichier = os.path.join(dossier.name, "outil.exe")
        with open(self.fichier, "wb") as f:
            f.write(b"abc")

    def ouvrir(self, langue="fr", element=None, fichier=None, **infos):
        chemin = self.fichier if fichier is None else fichier
        lues = {"editeur": "", "commande": chemin, "fichier": chemin, "taille": 3, **infos}
        fenetre = demarrage.FenetreDetails(self.parent, langue, element or self.ELEMENT,
                                           mock.Mock(resultat=(lues, chemin)), COULEURS)
        self.addCleanup(fenetre.deleteLater)
        self.addCleanup(fenetre.empreinte.wait, 15000)
        return fenetre

    def attendre(self, condition):
        limite = time.monotonic() + 15
        while not condition() and time.monotonic() < limite:
            application.processEvents()
            time.sleep(0.005)
        self.assertTrue(condition())

    EMPREINTE = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"  # de « abc »

    def derniere_ligne(self, fenetre):
        return fenetre.zone.toPlainText().strip().split("\n")[-1]

    def test_empreinte_puis_virustotal_au_clic(self):
        """Calculée sur le PC. Rien n'est ouvert avant le clic, et l'adresse ne contient qu'elle :
        ni le nom, ni le chemin."""
        with mock.patch.object(demarrage.maj, "ouvrir") as ouvrir:
            fenetre = self.ouvrir()
            self.assertEqual(self.derniere_ligne(fenetre), "Calcul en cours…")
            self.assertFalse(fenetre.bouton_avis.isEnabled())
            self.assertIn("jamais le fichier lui-même", fenetre.bouton_avis.toolTip())
            self.attendre(fenetre.bouton_avis.isEnabled)
            self.assertEqual(self.derniere_ligne(fenetre), self.EMPREINTE)
            ouvrir.assert_not_called()
            fenetre.bouton_avis.click()
        ouvrir.assert_called_once_with(
            f"https://www.virustotal.com/gui/file/{self.EMPREINTE}/detection")

    def test_virustotal_seulement_pour_le_vrai_programme(self):
        """La bonne note de cmd.exe ne dit rien du programme qu'il lance."""
        fenetre = self.ouvrir(relais=True)
        self.attendre(lambda: self.derniere_ligne(fenetre) == self.EMPREINTE)
        self.assertFalse(fenetre.bouton_avis.isEnabled())
        self.assertIn("est un outil de Windows", fenetre.bouton_avis.toolTip())

    def test_ni_empreinte_ni_avis_sans_fichier(self):
        """Dossier d'une application du Store, ou fichier introuvable."""
        for fichier in (os.path.dirname(self.fichier), ""):
            lecture = mock.Mock(resultat=({"editeur": "", "fichier": fichier}, fichier))
            fenetre = demarrage.FenetreDetails(self.parent, "fr", self.ELEMENT, lecture, COULEURS)
            self.addCleanup(fenetre.deleteLater)
            self.assertIsNone(fenetre.empreinte)
            self.assertFalse(fenetre.bouton_avis.isEnabled())
            self.assertNotIn("Empreinte", fenetre.zone.toPlainText())

    def test_fichier_illisible(self):
        os.remove(self.fichier)  # disparu entre-temps
        with mock.patch.object(demarrage.erreurs, "noter") as rapport:
            fenetre = self.ouvrir()
            self.attendre(lambda: rapport.called)
        self.assertEqual(self.derniere_ligne(fenetre), "—")
        self.assertFalse(fenetre.bouton_avis.isEnabled())
        self.assertIn("n'a pas pu être lu", fenetre.bouton_avis.toolTip())

    def test_empreinte_sans_deranger_la_lecture(self):
        """Elle arrive après le reste : ni le défilement ni le texte sélectionné ne bougent."""
        self.addCleanup(main.orienter, "fr")
        for langue in ("fr", "ar"):
            main.orienter(langue)
            with mock.patch.object(demarrage.Empreinte, "start"):
                fenetre = self.ouvrir(langue)
            fenetre.resize(480, 200)
            fenetre.show()
            application.processEvents()
            barre = fenetre.zone.verticalScrollBar()
            barre.setValue(40)
            curseur = fenetre.zone.textCursor()
            curseur.select(QTextCursor.LineUnderCursor)
            fenetre.zone.setTextCursor(curseur)
            choix, place = curseur.selectedText(), barre.value()
            avant = demarrage.CACHES.sub("", fenetre.zone.toPlainText())
            self.assertTrue(choix)
            fenetre.empreinte.run()
            application.processEvents()
            self.assertEqual((fenetre.zone.textCursor().selectedText(), barre.value()),
                             (choix, place))
            # une seule case a changé, la bonne aussi en arabe
            self.assertEqual(demarrage.CACHES.sub("", fenetre.zone.toPlainText()),
                             avant.replace(langues.t(langue, "calcul_en_cours"), self.EMPREINTE))
            fenetre.reject()

    def test_fermeture_pendant_le_calcul(self):
        """La fenêtre se ferme tout de suite, et le calcul d'un gros fichier s'arrête."""
        class SansFin:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def read(self, _):
                time.sleep(0.002)
                return b"x"

        with mock.patch("builtins.open", return_value=SansFin()):
            fenetre = self.ouvrir()
            fenetre.show()
            self.attendre(fenetre.empreinte.isRunning)
            application.processEvents()
            self.assertTrue(fenetre.isVisible())  # la fenêtre répond pendant ce temps
            fenetre.reject()
            self.assertFalse(fenetre.isVisible())
            self.attendre(fenetre.empreinte.isFinished)
            application.processEvents()
        self.assertFalse(fenetre.bouton_avis.isEnabled())

    def test_aucun_calcul_apres_la_fermeture(self):
        """Fermée avant la fin de la recherche : la réponse qui arrive ensuite ne lance rien."""
        lecture = mock.Mock(resultat=None)
        fenetre = demarrage.FenetreDetails(self.parent, "fr", self.ELEMENT, lecture, COULEURS)
        self.addCleanup(fenetre.deleteLater)
        fenetre.reject()
        lecture.resultat = {"editeur": "", "fichier": self.fichier, "taille": 3}, self.fichier
        fenetre.completer()
        self.assertIsNone(fenetre.empreinte)

    def test_une_seule_empreinte(self):
        """La fin de la recherche peut être annoncée deux fois : un seul calcul."""
        fenetre = self.ouvrir()
        premiere = fenetre.empreinte
        fenetre.completer()
        self.assertIs(fenetre.empreinte, premiere)

    def test_texte_d_un_programme_jamais_interprete(self):
        """Ni mise en forme, ni ligne en plus, ni nom écrit à l'envers."""
        piege = "<b>Sûr</b><img src='x'>\n✅ Signature : valide"
        fenetre = self.ouvrir(element={**self.ELEMENT, "nom": "A\u202egpj.exe"},
                              description=piege, logiciel=piege, editeur=piege)
        texte = fenetre.zone.toPlainText()
        self.assertEqual(texte.count("<b>Sûr</b><img src='x'> ✅ Signature"), 3)
        self.assertNotIn("\u202e", texte + fenetre.windowTitle())

    def test_chemin_copie_utilisable(self):
        """Nos caractères invisibles, qui coupent un long chemin, ne partent pas à la copie."""
        fenetre = self.ouvrir(fichier=r"C:\Program Files\Outil\outil.exe")
        self.assertIn(demarrage.COUPURE, fenetre.zone.toPlainText())
        fenetre.zone.selectAll()
        copie = fenetre.zone.createMimeDataFromSelection()
        self.assertIn(r"C:\Program Files\Outil\outil.exe", copie.text())
        self.assertFalse(copie.hasHtml())

    def test_etat_d_un_service_relu(self):
        """« En ce moment » est relu à chaque ouverture ; le reste ne l'est qu'une fois."""
        service = {"id": "S", "type": "service", "nom": "S", "editeur": "", "fichier": "a.exe",
                   "actif": True, "microsoft": False}
        with mock.patch.object(demarrage.Analyse, "start"), \
                mock.patch.object(demarrage, "FenetreDetails"), \
                mock.patch.object(demarrage.Lecture, "isFinished", return_value=True), \
                mock.patch.object(demarrage.Lecture, "start") as lecture:
            for element, lectures in ((service, 2), ({**self.ELEMENT, **service,
                                                      "type": "approuve"}, 1)):
                lecture.reset_mock()
                dialogue = demarrage.FenetreDemarrage(self.parent, "fr", COULEURS)
                self.addCleanup(dialogue.deleteLater)
                dialogue.remplir([element], [])
                dialogue.arbre.setCurrentItem(dialogue.lignes[0][0])
                dialogue.voir_details()
                dialogue.voir_details()
                self.assertEqual(lecture.call_count, lectures, element["type"])

    def test_avertissements_en_haut(self):
        """Même ligne ⚠️ que dans les autres fenêtres ; rien à signaler : pas de ligne vide."""
        for infos, alerte in (({"signature": ("A", "Valid")}, False), ({}, False),
                              ({"signature": ("", "NotSigned")}, False),
                              ({"signature": ("A", "HashMismatch")}, True)):
            fenetre = self.ouvrir(**infos)
            self.assertEqual(fenetre.consigne.objectName(), "consigne")
            self.assertEqual(not fenetre.consigne.isHidden(), alerte, infos)
            self.assertEqual(fenetre.consigne.text().startswith("⚠️"), alerte)

    def test_colonnes_en_arabe(self):
        """Le titre d'une ligne est du côté où commence la lecture."""
        self.addCleanup(main.orienter, "fr")
        for langue, titre in (("fr", 0), ("ar", 1)):
            main.orienter(langue)
            fenetre = self.ouvrir(langue)
            tables = [c for c in fenetre.zone.document().rootFrame().childFrames()]
            self.assertEqual(len(tables), 2)
            for table in tables:
                case = table.cellAt(0, titre).firstCursorPosition().block().text()
                self.assertIn(case, [langues.t(langue, c) for c in ("det_etat", "det_source")])

    def test_boutons_visibles_partout(self):
        """Dans les 12 langues, les quatre boutons tiennent dans la largeur prévue."""
        for langue in ["fr", "en", *langues.AUTRES]:
            fenetre = self.ouvrir(langue)
            self.assertLessEqual(fenetre.minimumSizeHint().width(), 720, langue)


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
        for debut in (retrait, retrait + "💡 ", retrait + "    ", retrait + "⚠️ ",
                      "[12:00:00] ", "[12:00:00] 🔵 "):
            marge, suite, largeur = self.forme(debut + "Un conseil assez long.")
            self.assertEqual((marge, suite), (largeur(debut),) * 2, debut)
        # la valeur garde la priorité, l'arabe et les titres ne changent pas
        libelle = retrait + f"{'Mémoire':<18}: "
        marge, _, largeur = self.forme(libelle + "16 Go")
        self.assertEqual(marge, largeur(libelle))
        self.assertEqual(self.forme(retrait + "نص")[:2], (0, 0))
        self.assertEqual(self.forme("━━━━  SFC  ━━━━")[:2], (0, 0))

    def test_etape_interrompue_expliquee(self):
        travail = main.Worker(["dns"], "fr")
        texte = travail.expliquer(FileNotFoundError(2, "Fichier introuvable"))
        self.assertIn("Fichier introuvable", texte)
        self.assertIn("💡", texte)
        self.assertNotIn("division", travail.expliquer(ZeroDivisionError("division by zero")))



    def test_une_seule_couleur_pour_les_avertissements(self):
        fenetre = mock.Mock(langue="fr")
        for signe, attendu in (("⚠️", "alerte"), ("❌", "erreur")):
            fenetre.ecrire.reset_mock()
            main.MainWindow.ajouter_log(fenetre, f"{signe} titre\n{signe} détail")
            self.assertEqual([a.args[1] for a in fenetre.ecrire.call_args_list], [attendu] * 2)

    def test_reussites_en_gras_sur_le_resultat_seulement(self):
        fenetre = main.MainWindow.__new__(main.MainWindow)
        fenetre.langue, fenetre.ecrire = "fr", mock.Mock()
        for ecrire, titre in ((fenetre.ajouter_log, "ok"), (fenetre.ajouter_avancee, "conseil_ok")):
            fenetre.ecrire.reset_mock()
            ecrire("✅ titre\n✅ détail\n❌ détail\n⚠️ détail")
            self.assertEqual([a.args[1] for a in fenetre.ecrire.call_args_list],
                             [titre, "conseil_ok", "erreur", "alerte"])

    def test_vert_avec_et_sans_gras(self):
        journal = QTextEdit()
        journal.abreger_chemin = mock.Mock()
        with mock.patch.object(main, "preferences",
                               return_value=mock.Mock(value=lambda cle, defaut=None: defaut)):
            for ligne in (("✅ titre", "ok"), ("✅ détail", "conseil_ok")):
                main.MainWindow.afficher(mock.Mock(journal=journal), *ligne, False)
        titre, detail = (journal.document().findBlockByNumber(i).begin().fragment().charFormat()
                         for i in (0, 1))
        self.assertGreater(titre.fontWeight(), detail.fontWeight())
        self.assertEqual(titre.foreground().color(), detail.foreground().color())

    def test_avancement_distingue_du_resultat(self):
        def operer(core):
            core.log("✅ étape")
            return True, "fini"
        for cles in (["dism"], ["disks", "events"]):  # l'une après l'autre, puis en parallèle
            travail, resultats, etapes = main.Worker(cles, "fr"), [], []
            travail.log.connect(resultats.append)
            travail.avancee.connect(etapes.append)
            with mock.patch.multiple(main.CoreMaintenance, run_dism=operer, check_disks=operer,
                                     windows_errors=operer), \
                    mock.patch.object(main, "preferences"), \
                    mock.patch.object(travail, "bloquer_veille"):
                travail.run()
            self.assertEqual(etapes, ["✅ étape"] * len(cles))
            self.assertEqual(len(resultats), len(cles))


class FenetreEtJournal(QWidget):
    """Fenêtre principale réduite à son journal."""
    def __init__(self):
        super().__init__()
        self.journal, self.rapports = [], []
        self.ajouter_titre = self.ajouter_log = self.journal.append


class EchecsExpliques(unittest.TestCase):
    """« Programmes au démarrage » et « Entrées orphelines » : clair pour tous, sans jargon."""
    def setUp(self):
        self.parent, self.affiches = FenetreEtJournal(), []
        self.addCleanup(self.parent.deleteLater)
        for remplacement in (
                mock.patch.object(demarrage.Analyse, "start"),
                # le changement se fait aussitôt, sans fil séparé
                mock.patch.object(demarrage.Modification, "start", demarrage.Modification.run),
                mock.patch.object(orphelins.Analyse, "start"),
                mock.patch.object(orphelins, "prochaine_sauvegarde", return_value=("s", [])),
                mock.patch.object(erreurs, "noter"),
                mock.patch.object(demarrage, "oui_non", return_value=True),
                mock.patch.object(orphelins, "oui_non", return_value=True),
                mock.patch.object(QMessageBox, "information",
                                  side_effect=lambda _, __, texte: self.affiches.append(texte))):
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def demarrer(self, *noms, langue="fr"):
        dialogue = demarrage.FenetreDemarrage(self.parent, langue, COULEURS)
        dialogue.remplir([{"id": n, "type": "tache", "nom": n, "editeur": "", "fichier": "",
                           "actif": True, "microsoft": False} for n in noms], [])
        for ligne, _ in dialogue.lignes:
            ligne.setCheckState(0, Qt.Unchecked)
        return dialogue

    def test_liste(self):
        """Éditeur inconnu : « — ». Un nom ou une commande ne passe jamais pour notre texte."""
        dialogue = demarrage.FenetreDemarrage(self.parent, "fr", COULEURS)
        self.addCleanup(dialogue.deleteLater)
        commun = {"type": "tache", "actif": True}
        dialogue.remplir([{"id": "1", "nom": "A\n\u202eB", "editeur": "", "microsoft": False,
                           "fichier": "<b>a.exe</b>\n&lt;", **commun},
                          {"id": "2", "nom": "C", "editeur": "M", "microsoft": True, "fichier": "",
                           **commun}], [])
        inconnu, cache = (ligne for ligne, _ in dialogue.lignes)
        self.assertEqual([inconnu.text(i) for i in (0, 1, 3)], ["A \ufffdB", "—", "<b>a.exe</b> &lt;"])
        self.assertFalse(Qt.mightBeRichText(inconnu.toolTip(3)))
        self.assertEqual(demarrage.CACHES.sub("", inconnu.toolTip(3)), "<b>a.exe</b> &lt;")
        self.assertEqual((cache.text(1), cache.text(3)), ("M", "—"))
        self.assertEqual((inconnu.isHidden(), cache.isHidden()), (False, True))
        dialogue.masquer.setChecked(False)
        self.assertFalse(cache.isHidden())

    def test_commande_de_gauche_a_droite_en_arabe(self):
        """Sinon, le guillemet du début passe à la fin."""
        dialogue, commande = self.demarrer(langue="ar"), '"C:\\a.exe" -b'
        dialogue.remplir([{"id": "1", "nom": "A", "type": "tache", "actif": True, "editeur": "B Inc.",
                           "microsoft": False, "fichier": commande}], [])
        (ligne, _), = dialogue.lignes
        for texte, attendu in ((ligne.text(1), "B Inc."), (ligne.text(3), commande),
                               (ligne.toolTip(3), commande)):
            self.assertEqual(texte, langues.lisible("ar", attendu))

    def test_changement_refuse(self):
        refus = erreurs.EchecWindows("Accès refusé.", 0x80070005, "sortie complète")
        for echecs, titre in (([("A", refus)], "⚠️ Changements non faits\u00a0: 1 sur 2"),
                              ([("A", refus), ("B", refus)], "❌ Changements non faits\u00a0: 2 sur 2")):
            self.parent.journal.clear()
            with mock.patch.object(demarrage, "appliquer", return_value=(2, echecs)):
                self.demarrer("A", "B").valider()
            texte = self.affiches.pop()
            self.assertTrue(texte.startswith(titre), texte)
            self.assertEqual(self.parent.journal, ["Programmes au démarrage", texte])
            self.assertIn("💡 " + langues.t("fr", "refus_demarrage"), texte)
            self.assertNotIn("sortie complète", texte)
            self.assertIn("sortie complète", self.parent.rapports.pop())

    def test_tout_a_fonctionne(self):
        with mock.patch.object(demarrage, "appliquer", return_value=(1, [])):
            self.demarrer("A").valider()
        self.assertEqual(self.affiches, [langues.t("fr", "fait")])
        self.assertEqual(self.parent.journal, [])

    def test_enregistrement_impossible(self):
        impossible = erreurs.SauvegardeImpossible()
        impossible.__cause__ = OSError(erreurs.errno.ENOSPC, "x")
        with mock.patch.object(demarrage, "appliquer", side_effect=impossible):
            self.demarrer("A").valider()
        self.assertIn("aucun changement n'a été fait", self.affiches[0])
        self.assertIn("libérez de la place", self.affiches[0])

    def test_annulation_impossible(self):
        for erreur, attendu in ((originaux.Abimes("x"), "demarrage_abime"),
                                (OSError("x"), "operation_non")):
            with mock.patch.object(demarrage, "annuler", side_effect=erreur):
                self.demarrer("A").defaire()
            self.assertIn(langues.t("fr", attendu), self.affiches.pop())

    def test_liste_incomplete_ou_illisible(self):
        for langue in ["fr", "en", *langues.AUTRES]:
            dialogue = self.demarrer("A", langue=langue)
            for manques, presents, absents in (
                    ([], ["aide_fenetre"], ["erreurs", "demarrage_abime", "liste_echec"]),
                    (["tache", "service"], ["aide_fenetre", "erreurs", "src_tache", "src_service",
                                            "conseil_reessayer"], ["demarrage_abime"]),
                    (["memoire"], ["aide_fenetre", "demarrage_abime"], ["erreurs"]),
                    (["tout"], ["liste_echec", "conseil_reessayer"], ["aide_fenetre", "erreurs"])):
                dialogue.remplir([], manques)
                texte = dialogue.info.text() + "\n" + dialogue.consigne.text()
                # mis en valeur comme partout, et rien d'affiché sans avertissement
                self.assertEqual(dialogue.consigne.objectName(), "consigne")
                self.assertEqual(dialogue.consigne.isHidden(), manques in ([], ["tout"]))
                self.assertNotIn("⚠️ " + langues.t(langue, "erreurs"), dialogue.info.text())
                for cle in presents:
                    self.assertIn(langues.t(langue, cle), texte, manques)
                for cle in absents:
                    self.assertNotIn(langues.t(langue, cle), texte, manques)
                # rien à annuler si les réglages d'origine sont perdus
                self.assertEqual(dialogue.boutons[1].isEnabled(), "memoire" not in manques)

    def supprimer(self, resultat):
        a = {"type": "demarrage", "ruche": "HKCU", "chemin": "Run", "valeur": "Alpha",
             "nom": "Alpha", "fichier": "a.exe"}
        dialogue = orphelins.FenetreOrphelins(self.parent, "fr")
        dialogue.remplir([a], "")
        dialogue.lignes[0][0].setCheckState(0, Qt.Checked)
        self.parent.journal.clear()
        with mock.patch.object(orphelins, "supprimer", side_effect=[resultat]):
            dialogue.valider()
        return self.affiches.pop(), self.parent.journal[1]

    def test_suppressions(self):
        a, b = ({"type": "demarrage", "nom": n} for n in ("Alpha", "Beta"))
        refus = ("Beta", PermissionError(13, "Accès refusé"))
        laissees = langues.t("fr", "orph_laissees", n=1)
        for resultat, titre, presents in (
                (([a], "s.reg", [], []), "✅ 1 entrée(s) supprimée(s).", ["💾"]),
                (([a], "s.reg", [refus], []), "⚠️ 1 entrée(s) supprimée(s).",
                 ["Refusé par Windows\u00a0: 1", "Beta", "💡 Vous pouvez laisser ces entrées", "💾"]),
                (([], "s.reg", [refus], []), "❌ Aucune entrée n'a été supprimée.", ["Beta"]),
                (([], "", [], [b]), "🔵 Aucune entrée n'a été supprimée.", [laissees, "Beta"]),
                (([a], "s.reg", [], [b]), "✅ 1 entrée(s) supprimée(s).", [laissees, "Beta"])):
            for texte in self.supprimer(resultat):
                self.assertTrue(texte.startswith(titre), texte)
                for present in presents:
                    self.assertIn(present, texte)
                self.assertNotIn("0 entrée", texte)
                self.assertNotIn("Errno", texte)

    def test_sauvegarde_impossible(self):
        impossible = erreurs.SauvegardeImpossible()
        impossible.__cause__ = OSError("disque absent")
        texte, _ = self.supprimer(impossible)
        self.assertIn("rien n'a été supprimé", texte)
        self.assertIn("Message de Windows\u00a0: disque absent", texte)
        self.assertIn("💡", texte)

    # à l'écran : une seule ligne, un caractère visible à la place de l'inversion
    PIEGE, MONTRE = "<b>A</b>\n✅ Tout va bien\u202e", "<b>A</b> ✅ Tout va bien\ufffd"

    def test_noms_pieges_des_entrees_orphelines(self):
        """Un nom écrit par un autre programme n'imite pas nos messages ; l'action garde le vrai."""
        e = {"type": "demarrage", "ruche": "HKCU", "chemin": "Run", "valeur": self.PIEGE,
             "nom": self.PIEGE, "fichier": "C:\\<i>x</i>\u202e.exe"}
        sans_nom = {**e, "valeur": "", "nom": "", "fichier": ""}
        dialogue = orphelins.FenetreOrphelins(self.parent, "fr")
        self.addCleanup(dialogue.deleteLater)
        dialogue.remplir([dict(e), sans_nom], "")
        (ligne, element), (vide, _) = dialogue.lignes
        self.assertEqual((ligne.text(0), ligne.text(2)), (self.MONTRE, "C:\\<i>x</i>\ufffd.exe"))
        self.assertEqual((vide.text(0), vide.text(2)), ("—", langues.t("fr", "orph_vide")))
        for colonne in (0, 2, 3):
            self.assertFalse(Qt.mightBeRichText(ligne.toolTip(colonne)), colonne)
        ligne.setCheckState(0, Qt.Checked)
        refus = PermissionError(13, "Accès refusé")
        for resultat in (([e], "s.reg", [], []), ([], "s.reg", [(self.PIEGE, refus)], []),
                         ([], "", [], [e])):
            self.parent.journal.clear()
            with mock.patch.object(orphelins, "supprimer", return_value=resultat) as supprimer, \
                    mock.patch.object(dialogue, "analyser"):
                dialogue.valider()
            self.assertEqual(supprimer.call_args[0][0], [e])
            question = orphelins.oui_non.call_args[0][2]
            journal = self.parent.journal[1]
            for texte in (question, journal, self.affiches.pop(), *self.parent.rapports):
                self.assertNotIn("\n✅ Tout va bien", texte)
                self.assertNotIn("\u202e", texte)
            self.assertIn(self.MONTRE, question)
            self.assertIn(self.MONTRE, journal)
        self.assertEqual(len(self.parent.rapports), 1)
        with mock.patch.object(orphelins, "prochaine_sauvegarde", return_value=("s", [e])), \
                mock.patch.object(orphelins, "restaurer", return_value=[e]) as restaurer:
            dialogue.defaire()
        restaurer.assert_called_once_with("s")
        self.assertIn("\n\n" + self.MONTRE, orphelins.oui_non.call_args[0][2])
        self.assertIn("• " + self.MONTRE, self.parent.journal[-1])

    def test_noms_pieges_des_programmes_au_demarrage(self):
        dialogue = self.demarrer(self.PIEGE)
        with mock.patch.object(demarrage, "appliquer", return_value=(
                1, [(self.PIEGE, PermissionError(13, "Accès refusé"))])) as appliquer:
            dialogue.valider()
        self.assertEqual(appliquer.call_args[0][0][0][0]["nom"], self.PIEGE)
        for texte in (demarrage.oui_non.call_args[0][2], self.parent.journal[1], self.affiches.pop(),
                      self.parent.rapports.pop()):
            self.assertIn(self.MONTRE, texte)

    def test_chemins_de_gauche_a_droite_en_arabe(self):
        """Dans « Entrées orphelines » aussi, un chemin et un nom gardent leur ponctuation."""
        dialogue = orphelins.FenetreOrphelins(self.parent, "ar")
        self.addCleanup(dialogue.deleteLater)
        e = {"type": "demarrage", "ruche": "HKCU", "chemin": "Run", "valeur": "A Inc.",
             "nom": "A Inc.", "fichier": "C:\\a.exe"}
        dialogue.remplir([e], "")
        ligne = dialogue.lignes[0][0]
        for texte, attendu in ((ligne.text(0), "A Inc."), (ligne.text(2), "C:\\a.exe"),
                               (ligne.text(3), "HKCU\\Run"), (ligne.toolTip(2), "C:\\a.exe")):
            self.assertEqual(texte, langues.lisible("ar", attendu))
        dialogue.confirmer("?", [e])
        self.assertTrue(orphelins.oui_non.call_args[0][2].endswith(langues.lisible("ar", "A Inc.")))

    def test_restauration_en_echec(self):
        dialogue = orphelins.FenetreOrphelins(self.parent, "fr")
        for erreur, attendu in ((orphelins.SauvegardeModifiee("s"), "orph_modifiee"),
                                (PermissionError(13, "Accès refusé"), "orph_restaurer_ko")):
            with mock.patch.object(orphelins, "restaurer", side_effect=erreur):
                dialogue.defaire()
            self.assertIn(langues.t("fr", attendu), self.affiches.pop())

    def test_recherche_en_echec(self):
        dialogue = orphelins.FenetreOrphelins(self.parent, "fr")
        dialogue.remplir([], "KeyError('x')")
        self.assertIn(langues.t("fr", "liste_echec"), dialogue.etat.text())
        self.assertNotIn("KeyError", dialogue.etat.text())


class ModificationEnCours(unittest.TestCase):
    """« Programmes au démarrage » ne se fige pas, et ne se ferme pas au milieu d'un changement."""
    def ouvrir(self):
        self.parent = FenetreEtJournal()
        self.addCleanup(self.parent.deleteLater)
        depart = mock.patch.object(demarrage.Analyse, "start")
        depart.start()
        self.addCleanup(depart.stop)
        dialogue = demarrage.FenetreDemarrage(self.parent, "fr", COULEURS)
        self.addCleanup(dialogue.deleteLater)
        dialogue.setAttribute(Qt.WA_DontShowOnScreen)
        dialogue.remplir([{"id": "A", "type": "tache", "nom": "A", "editeur": "", "fichier": "",
                           "actif": True, "microsoft": False}], [])
        dialogue.show()
        return dialogue

    def attendre(self, condition):
        limite = time.monotonic() + 15
        while not condition() and time.monotonic() < limite:
            application.processEvents()
            time.sleep(0.005)
        self.assertTrue(condition())

    def test_fenetre_ouverte_jusqu_a_la_fin(self):
        dialogue, feu = self.ouvrir(), threading.Event()
        self.addCleanup(feu.set)
        with mock.patch.object(QMessageBox, "information") as annonce:
            dialogue.terminer(lambda: feu.wait(15) and (1, []))
            self.assertIn("En cours", dialogue.info.text())
            self.assertFalse(any(b.isEnabled() for b in dialogue.boutons))
            self.assertFalse(dialogue.arbre.isEnabled())
            dialogue.close()
            dialogue.reject()  # Échap
            self.assertTrue(dialogue.isVisible())
            annonce.assert_not_called()
            feu.set()
            self.attendre(lambda: annonce.called)
        self.assertTrue(dialogue.arbre.isEnabled())
        dialogue.close()
        self.assertFalse(dialogue.isVisible())

    def test_fermeture_sans_attendre_une_lecture(self):
        dialogue, feu = self.ouvrir(), threading.Event()
        self.addCleanup(feu.set)
        lecture = demarrage.Modification(lambda: feu.wait(15), ())
        dialogue.lectures.append(lecture)
        lecture.start()
        debut = time.monotonic()
        dialogue.close()
        self.assertLess(time.monotonic() - debut, 5)
        self.assertFalse(dialogue.isVisible())
        self.assertIn(lecture, affichage.FILS)  # gardée : Qt planterait si elle était détruite
        feu.set()
        self.assertTrue(lecture.wait(15000))
        affichage.laisser_finir()
        self.assertNotIn(lecture, affichage.FILS)


class SuppressionDeFichiers(unittest.TestCase):
    def test_annulation_dite_dans_le_journal(self):
        fenetre = mock.Mock(langue="fr", worker=None)
        fenetre.choisir_fichiers.return_value = None
        with mock.patch.object(main, "Worker") as travail:
            main.MainWindow.lancer(fenetre, ["delete"])
        travail.assert_not_called()
        fenetre.ajouter_titre.assert_called_once_with("Suppression de fichiers")
        fenetre.ajouter_log.assert_called_once_with("🔵 Aucun fichier supprimé.")

    def test_meme_titre_partout(self):
        self.assertEqual(main.Worker(["delete"], "fr").titre("delete"), "Suppression de fichiers")

    def test_boutons_qui_disent_ce_qu_ils_font(self):
        vus = []

        def repondre(boite):
            vus.append({b.text(): b is boite.defaultButton() for b in boite.buttons()})
            return QMessageBox.No

        def choisir(dialogue):
            dialogue.show()
            dialogue.findChild(QListWidget).item(0).setCheckState(Qt.Checked)
            for case in dialogue.findChildren(QCheckBox):
                case.setChecked(corbeille)
            return QDialog.Accepted

        parent = Fenetre()
        self.addCleanup(parent.deleteLater)
        parent.fichiers = [(7, os.path.join(tempfile.gettempdir(), "a.iso"))]
        for corbeille in (True, False):
            with mock.patch.object(main.QDialog, "exec_", choisir), \
                    mock.patch.object(QMessageBox, "exec_", repondre):
                self.assertIsNone(main.MainWindow.choisir_fichiers(parent))
        self.assertEqual(vus, [{"Envoyer à la corbeille": False, "Annuler": True},
                               {"Supprimer définitivement": False, "Annuler": True}])


    def test_chemins_de_la_confirmation(self):
        """Un long chemin était coupé après « C: » : raccourci au milieu, entier au survol."""
        long = "C:\\Users\\Exemple\\Bureau" + "\\un dossier au nom assez long" * 5 + "\\film.mkv"
        nom = "C:\\" + "n" * 200 + ".mkv"  # un nom de fichier plus long que la place

        def montrer(boite):
            boite.show()
            application.processEvents()
            zone = boite.findChild(QLabel, "qt_msgbox_label")
            lignes = zone.text().splitlines()
            for ligne in lignes:
                self.assertLessEqual(zone.fontMetrics().horizontalAdvance(ligne),
                                     zone.contentsRect().width(), ligne)
            vus.append((lignes, zone.toolTip().splitlines()))
            return QMessageBox.No

        # Windows peut donner aux questions une police plus grande que celle de l'application
        habituelle = application.font("QMessageBox")
        self.addCleanup(application.setFont, habituelle, "QMessageBox")
        plus_grande = application.font()
        plus_grande.setPointSizeF(plus_grande.pointSizeF() * 1.3)
        for langue, police in (("fr", habituelle), ("ar", habituelle), ("fr", plus_grande)):
            application.setFont(police, "QMessageBox")
            for chemins, affiches in (([long, nom, "C:\\a.iso"], 3), ([long] * 20, 15)):
                vus = []
                with mock.patch.object(QMessageBox, "exec_", montrer):
                    questions.oui_non(None, "", "Supprimer ?", langue, chemins=chemins)
                lignes, survol = vus[0]
                suite = ["…"] if len(chemins) > affiches else []
                self.assertEqual(survol, chemins[:affiches] + suite)
                self.assertEqual(lignes[:2], ["Supprimer ?", ""])
                self.assertEqual(len(lignes), 2 + affiches + len(suite))
                self.assertTrue(lignes[2].startswith("C:\\"), lignes[2])
                self.assertTrue(lignes[2].endswith("\\film.mkv"), lignes[2])
                self.assertIn("\\…\\", lignes[2])
                self.assertEqual("C:\\a.iso" in lignes, affiches == 3)

    def choisir_deux(self, en_ligne, langue="fr", cocher=False, mesurer=None):
        """Coche les deux fichiers ; rend la fenêtre de choix, la question et le résultat."""
        local, nuage = r"C:\Users\Exemple\Videos\a.mkv", r"C:\Users\Exemple\OneDrive\b & c.zip"
        vus = {}

        def choisir(dialogue):
            dialogue.show()
            liste = dialogue.findChild(QListWidget)
            vus["icones"] = [liste.item(i).icon().pixmap(16).toImage() for i in range(2)]
            vus["liste"] = [z.text() for z in dialogue.findChildren(QLabel) if z.objectName() == "consigne"]
            for i in range(2):
                liste.item(i).setCheckState(Qt.Checked)
            dialogue.hide()
            return QDialog.Accepted

        def repondre(boite):
            boite.show()
            supprimer = boite.button(QMessageBox.Yes)
            vus.update(boite=boite, avant=supprimer.isEnabled(), case=boite.checkBox(),
                       texte=boite.findChild(QLabel, "qt_msgbox_label"),
                       consigne=boite.findChild(QLabel, "consigne"))
            if vus["case"] and cocher:
                vus["case"].click()
            vus["apres"] = supprimer.isEnabled()
            if mesurer:
                QApplication.processEvents()
                mesurer(**vus)
            boite.hide()
            return QMessageBox.Yes if vus["apres"] else QMessageBox.No

        parent = Fenetre()
        self.addCleanup(parent.deleteLater)
        parent.langue, parent.fichiers = langue, [(9, local), (7, nuage)]
        with mock.patch.object(main.QDialog, "exec_", choisir), \
                mock.patch.object(main.parcours, "copies_en_ligne",
                                  return_value={nuage} if en_ligne else set()), \
                mock.patch.object(QMessageBox, "exec_", repondre):
            vus["resultat"] = main.MainWindow.choisir_fichiers(parent)
        return vus, local, nuage

    def test_fichier_en_ligne_jamais_supprime_sans_accord(self):
        vus, local, nuage = self.choisir_deux(True)
        self.assertEqual((vus["avant"], vus["apres"], vus["resultat"]), (False, False, None))
        self.assertFalse(vus["case"].isChecked())
        self.assertIs(vus["boite"].defaultButton(), vus["boite"].button(QMessageBox.No))
        self.assertEqual(vus["case"].text().replace("\n", " "), langues.t("fr", "suppr_accord_un"))
        self.assertEqual(vus["consigne"].text(), "⚠️ " + langues.t("fr", "suppr_en_ligne_un"))
        vus = self.choisir_deux(True, cocher=True)[0]
        self.assertEqual((vus["avant"], vus["apres"]), (False, True))
        self.assertEqual(vus["resultat"][0], [local, nuage])
        self.assertEqual(vus["resultat"][3], {nuage})

    def test_nuage_devant_les_seuls_fichiers_en_ligne(self):
        vus, local, nuage = self.choisir_deux(True)
        vide, dessin = vus["icones"]
        self.assertEqual({vide.pixelColor(x, y).alpha() for x in range(16) for y in range(16)}, {0})
        self.assertGreater(dessin.pixelColor(8, 9).alpha(), 200)
        self.assertEqual(vus["liste"], [f"⚠️ {langues.t('fr', 'suppr_nuage')}\n"
                                        f"{langues.t('fr', 'suppr_liberer')}"])
        # dans la question, en premier : la liste des chemins est limitée
        document = QTextDocument()
        document.setHtml(vus["texte"].text())
        lignes = document.toPlainText().splitlines()[2:]
        self.assertEqual([l.lstrip("\ufffc ") for l in lignes], [nuage, local])
        self.assertEqual(vus["texte"].toolTip().splitlines(), [nuage, local])

    def test_rien_de_plus_sans_fichier_en_ligne(self):
        vus, local, nuage = self.choisir_deux(False)
        self.assertEqual((vus["liste"], vus["case"], vus["consigne"]), ([], None, None))
        self.assertTrue(all(image.isNull() for image in vus["icones"]))
        self.assertEqual(vus["texte"].text().splitlines()[2:], [local, nuage])
        self.assertEqual(vus["resultat"][3], set())

    def test_question_tient_dans_toutes_les_langues(self):
        """La case ne passe pas seule à la ligne, et elle remettait les marges de l'avis."""
        def mesurer(boite, case, consigne, **_):
            self.assertGreaterEqual(consigne.contentsRect().left(), 8, langue)
            largeurs = map(case.fontMetrics().horizontalAdvance, case.text().split("\n"))
            self.assertLessEqual(max(largeurs), questions.LARGEUR, langue)
            self.assertGreaterEqual(case.width(), case.sizeHint().width(), langue)
            self.assertGreaterEqual(case.height(), case.sizeHint().height(), langue)
            self.assertLess(boite.width(), questions.LARGEUR + 200, langue)

        application = QApplication.instance()
        habituelle = application.font("QMessageBox")
        self.addCleanup(application.setFont, habituelle, "QMessageBox")
        garder_apparence(self)
        main.appliquer_theme("cx")
        plus_grande = application.font()
        plus_grande.setPointSizeF(plus_grande.pointSizeF() * 1.3)
        for langue in ("fr", "en", *langues.AUTRES):
            for police in (habituelle, plus_grande):
                application.setFont(police, "QMessageBox")
                self.choisir_deux(True, langue, mesurer=mesurer)


class AProposRefermee(unittest.TestCase):
    def test_reponse_tardive_ignoree(self):
        """La recherche de mise à jour finit après la fermeture : aucune fenêtre ne surgit."""
        class Verification(QObject):
            resultat = pyqtSignal(str)

            def __init__(self, parent):
                super().__init__(parent)
                recherches.append(self)

        recherches, parent = [], QWidget()
        self.addCleanup(parent.deleteLater)
        for ouverte in (True, False):
            with mock.patch.object(extras.maj, "Verification", Verification), \
                    mock.patch.object(extras.QDialog, "exec_", lambda d: d.setVisible(ouverte)), \
                    mock.patch.object(QMessageBox, "warning") as avis:
                extras.a_propos(parent, "fr", main.chemin_ressource)
                recherches[-1].resultat.emit("")
            self.assertEqual(avis.called, ouverte)


class LisibiliteDesThemes(unittest.TestCase):
    def test_textes_lisibles(self):
        """4,5 : contraste conseillé pour un texte de taille ordinaire."""
        for nom, (fond, zone, texte, discret, _, _, barre) in main.THEMES.items():
            for a, b in ((texte, barre), (texte, zone), (discret, fond), (discret, zone)):
                self.assertGreaterEqual(perso.contraste(a, b), 4.5, (nom, a, b))

    def test_roue_des_reglages(self):
        """Dessinée, dans la couleur du thème : Windows entourait parfois l'emoji d'un liseré."""
        bouton = main.BoutonReglages()
        self.addCleanup(bouton.deleteLater)
        self.assertEqual(bouton.text(), "")
        self.addCleanup(QApplication.instance().setStyleSheet, "")
        for theme in main.THEMES:
            main.appliquer_theme(theme)
            image = bouton.grab().toImage()
            centre, dent = image.rect().center(), image.rect().center() + QPoint(5, 0)
            self.assertEqual(image.pixelColor(dent).name(), main.THEMES[theme][3], theme)
            self.assertEqual(image.pixelColor(centre).name(), main.THEMES[theme][1], theme)

    def test_journal_lisible(self):
        for nom, couleurs in main.COULEURS_JOURNAL.items():
            for role, couleur in couleurs.items():
                self.assertGreaterEqual(perso.contraste(couleur, main.THEMES[nom][1]), 4.5,
                                        (nom, role))


class DateDeMaintenance(unittest.TestCase):
    def test_une_etape_lancee_seule_ne_compte_pas(self):
        """Vider la corbeille faisait croire à une maintenance, et repoussait le rappel."""
        for cle, succes in (("dns", True), ("clean", True), ("bin", True), ("clean", None),
                            ("clean", False), ("sfc", True), ("info", True)):
            reglages = {}
            faux = mock.Mock(setValue=reglages.__setitem__)
            travail = main.Worker([cle], "fr")
            coeur = mock.Mock(etat=None, rapport="", annule=False)
            with mock.patch.object(main, "preferences", lambda: faux):
                travail.conclure(cle, "x", coeur, succes, "", [])
            self.assertNotIn("maintenance", reglages, (cle, succes))
            self.assertIn("dernier/" + main.tableau.TUILES.get(cle, cle), reglages)


class TestDeMemoireDansLaFenetre(unittest.TestCase):
    """Essai en cours sous le journal, puis deux façons de confirmer une erreur."""

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        reglages = QSettings(os.path.join(dossier.name, "r.ini"), QSettings.IniFormat)
        reglages.setValue("notifications", "non")
        reglages.setValue("langue", "fr")
        for remplacement in (mock.patch.object(main, "preferences", lambda: reglages),
                             mock.patch.object(main.mensuelle, "planifiee", return_value=False)):
            remplacement.start()
            self.addCleanup(remplacement.stop)
        self.fenetre = main.MainWindow()
        self.addCleanup(self.fenetre.deleteLater)
        self.addCleanup(self.fenetre.verification.wait)
        self.fenetre.action_notif.setChecked(False)

    def finir(self, erreur, cle="memory"):
        self.fenetre.worker = main.Worker([cle], "fr")
        self.fenetre.worker.erreur_memoire = erreur
        self.fenetre.debut, self.fenetre.lus = main.time.monotonic(), None
        self.fenetre.afficher_bilan([])
        return not self.fenetre.confirmer_memoire.isHidden()

    def test_boutons_seulement_apres_une_erreur(self):
        self.assertTrue(self.fenetre.confirmer_memoire.isHidden())
        self.assertFalse(self.finir(False))
        self.assertTrue(self.finir(True))
        self.assertTrue(self.finir(None, "disks"))  # une autre opération n'y change rien
        self.assertFalse(self.finir(False))  # corrigée depuis

    def test_etape_en_cours(self):
        self.fenetre.worker = main.Worker(["memory"], "fr")
        self.fenetre.etat_maj, self.fenetre.lus = None, None
        self.fenetre.etape_nom, self.fenetre.etape_debut = "Test", main.time.monotonic()
        for erreurs, fin in ((0, "Aucune erreur trouvée"), (3, "3 zone(s) en erreur")):
            self.fenetre.suivre_memoire(2, "hasard", erreurs)
            texte = self.fenetre.statut.text().replace("\u00a0", " ")
            self.assertTrue(texte.endswith(
                f"•  Cycle 2\n{fin}  •  Étape 3 sur 5 : données aléatoires"), texte)

    def test_deux_lignes_dans_toutes_les_langues(self):
        """Une ligne coupée ferait descendre le résultat, qui doit rester à la même place."""
        police = QFont("Tahoma", 10)  # celle de cette ligne sous Windows
        if QFontInfo(police).family() != "Tahoma":
            self.skipTest("police de l'application absente")
        mesures, fenetre = QFontMetrics(police), self.fenetre
        fenetre.worker = main.Worker(["memory"], "fr")
        fenetre.lus = None
        for langue in ("fr", "en", *langues.AUTRES):
            fenetre.langue = fenetre.worker.langue = langue
            fenetre.etape_nom = fenetre.worker.titre("memory")
            fenetre.etape_debut = main.time.monotonic() - 1799
            for essai in main.TESTS:
                fenetre.suivre_memoire(188, essai, 18)
                lignes = fenetre.statut.text().split("\n")
                self.assertEqual(len(lignes), 2)
                for ligne in lignes:  # place à la taille d'ouverture : 510 pixels au moins
                    self.assertLess(mesures.horizontalAdvance(ligne), 510, (langue, ligne))

    def test_rien_ne_s_ouvre_sans_accord(self):
        for accord in (False, True):
            with mock.patch.object(main, "oui_non", return_value=accord) as question, \
                    mock.patch.object(main.maj, "ouvrir") as page, \
                    mock.patch.object(main.subprocess, "Popen") as outil:
                self.fenetre.site_memtest.click()
                self.fenetre.diagnostic_memoire.click()
            self.assertEqual(question.call_count, 2)
            self.assertIn("BitLocker", question.call_args_list[0][1]["detail"])
            self.assertEqual((page.call_count, outil.call_count), (accord, accord))
        page.assert_called_once_with("https://www.memtest.org/")
        outil.assert_called_once_with([main.systeme.outil("mdsched")])

    def test_outil_de_windows_introuvable(self):
        with mock.patch.object(main, "oui_non", return_value=True), \
                mock.patch.object(main.erreurs, "noter"), \
                mock.patch.object(main.subprocess, "Popen", side_effect=OSError):
            self.fenetre.diagnostic_memoire.click()
        self.assertIn("menu Démarrer", self.fenetre.journal.toPlainText())

    def test_les_deux_boutons_tiennent_dans_toutes_les_langues(self):
        for langue in ("fr", "en", *langues.AUTRES):
            self.fenetre.langue = langue
            self.fenetre.traduire()
            self.fenetre.confirmer_memoire.show()
            voulue = self.fenetre.confirmer_memoire.minimumSizeHint().width()
            self.assertLess(voulue, 680, langue)  # largeur du journal, fenêtre habituelle


class DateApresUnArret(unittest.TestCase):
    def test_la_date_du_dernier_resultat_reste(self):
        for cle in ("perf", "space", "memory"):
            for annule in (True, False):
                reglages = {}
                travail = main.Worker([cle], "fr")
                with mock.patch.object(main, "preferences",
                                       lambda: mock.Mock(setValue=reglages.__setitem__)):
                    travail.conclure(cle, "x", mock.Mock(etat=None, rapport="", annule=annule),
                                     None, "", [])
                self.assertEqual("dernier/" + cle in reglages, not annule, cle)


class DateDuDiagnosticReseau(unittest.TestCase):
    def test_seulement_apres_le_diagnostic_et_ses_reparations(self):
        for cle, outil, attendu in (("net", False, True), ("netfix", False, True),
                                    ("netreset", False, True), ("dnschange", False, True),
                                    ("dnschange", True, False), ("dnstool", False, False),
                                    ("dnsrestore", False, False), ("dnsrestore", True, False)):
            for succes in (True, None, False):
                reglages = {}
                travail = main.Worker([cle], "fr")
                travail.depuis_outil = outil
                with mock.patch.object(main, "preferences",
                                       lambda: mock.Mock(setValue=reglages.__setitem__)):
                    travail.conclure(cle, "x", mock.Mock(etat=None, rapport="", annule=False),
                                     succes, "", [])
                self.assertEqual(list(reglages), ["dernier/net"] if attendu else [], (cle, outil))


class FermeturePendantUneLecture(unittest.TestCase):
    """Windows ne répond pas : la fenêtre se ferme quand même, mais jamais pendant un changement."""
    def fermer(self, cles):
        fenetre, evenement = mock.Mock(langue="fr", en_reparation=False), mock.Mock()
        fenetre.worker = mock.Mock(cles=cles, **{"isRunning.return_value": True})
        with mock.patch.object(main.QMessageBox, "warning") as avis, \
                mock.patch.object(main, "preferences"):
            main.MainWindow.closeEvent(fenetre, evenement)
        accepte = evenement.accept.called
        self.assertEqual(evenement.ignore.called, not accepte)
        self.assertEqual(avis.called, not accepte)
        self.assertEqual(fenetre.worker.abandonner.called, accepte)
        return accepte

    def test_lectures_seulement(self):
        for cles in (["disks"], ["disks", "events", "drivers"], ["space"], ["updates"], ["net"]):
            self.assertTrue(self.fermer(cles), cles)
        for cle in set(main.METHODES) - main.FERMABLES:
            self.assertFalse(self.fermer([cle]), cle)
            self.assertFalse(self.fermer(["disks", cle]), cle)
        for cle in ("dism", "sfc", "clean", "upgrade", "dnschange", "dnsrestore", "restore", "delete"):
            self.assertNotIn(cle, main.FERMABLES)

    def test_fermeture_forcee_en_dernier_recours(self):
        for finie, forcee in ((True, False), (False, True)):
            travail = mock.Mock(**{"wait.return_value": finie})
            with mock.patch.object(main.os, "_exit", side_effect=SystemExit) as sortie:
                self.assertRaises(SystemExit, main.quitter, 0, travail)
            self.assertEqual(sortie.called, forcee)
        self.assertRaises(SystemExit, main.quitter, 0, None)

    def test_lecture_abandonnee(self):
        """Avec un vrai programme sans fin et un vrai fil d'exécution, seul puis en groupe."""
        attente = [sys.executable, "-c", "import time; print('debut', flush=True); time.sleep(60)"]
        for cles in (["disks"], ["disks", "events"]):
            travail, recus = main.Worker(cles, "fr"), []
            travail.log.connect(recus.append)
            travail.bilan.connect(recus.append)
            lancer = lambda coeur, *_, **__: coeur._executer(attente, "utf-8")
            with mock.patch.multiple(main.CoreMaintenance, check_disks=lancer, windows_errors=lancer), \
                    mock.patch.object(main.systeme,
                                      "commande", lambda c: c), \
                    mock.patch.object(main, "preferences") as reglages, \
                    mock.patch.object(main.erreurs, "noter") as notes:
                travail.start()
                limite = time.monotonic() + 20
                while (sum(len(c.processus) for c in travail.cores) < len(cles)
                       and time.monotonic() < limite):
                    time.sleep(0.02)
                travail.abandonner()
                self.assertTrue(travail.wait(15000), "la fermeture est bloquée")
                application.processEvents()
            self.assertEqual(recus, [])
            notes.assert_not_called()
            reglages.assert_not_called()  # une lecture interrompue n'est pas un résultat


class PointDecoche(unittest.TestCase):
    """Le réglage est retenu d'une fois sur l'autre : un rappel, sans nouvelle question."""
    RAPPEL = "Point de restauration désactivé dans les options"

    def lancer(self, decochees=(), cles=main.OPERATIONS, refus=(), attente=False, lus=(),
               age=60, icone="✅", corbeille=(2, 2048)):
        """Rend les questions posées et le journal écrit avant la première étape."""
        questions, journal = [], []
        maintenant = time.time()
        fenetre = mock.Mock(langue="fr", worker=None, actions_etapes={
            c: mock.Mock(**{"isChecked.return_value": c in cles and c not in decochees})
            for c in main.OPERATIONS})
        fenetre.windowTitle.return_value = ""
        fenetre.resultats = {c: ("", icone) for c in lus}
        fenetre.lu_a = {c: maintenant - age for c in lus}
        fenetre.deja_lu = lambda cle: main.MainWindow.deja_lu(fenetre, cle)
        fenetre.ajouter_titre, fenetre.ajouter_log = journal.append, journal.append
        fenetre.confirmer = lambda *a, **v: main.MainWindow.confirmer(fenetre, *a, **v)
        fenetre.lancer = lambda *a, **k: main.MainWindow.lancer(fenetre, *a, **k)

        def repondre(_, __, texte, *___):
            questions.append(texte)
            return not any(mot in texte for mot in refus)

        with mock.patch.object(main, "oui_non", side_effect=repondre), \
                mock.patch.object(main, "Worker") as worker, \
                mock.patch.object(main, "lire_corbeille", return_value=corbeille), \
                mock.patch.object(main, "protection_desactivee", return_value=False), \
                mock.patch.object(main, "redemarrage_en_attente", return_value=attente):
            main.MainWindow.maintenance_complete(fenetre)
        self.lancee = worker.called
        self.etapes = worker.call_args[0][0] if worker.called else []
        return questions, "\n".join(journal)

    def test_rappel_sans_question_de_plus(self):
        habituelles, journal = self.lancer()
        self.assertNotIn(self.RAPPEL, journal + "".join(habituelles))
        questions, journal = self.lancer(decochees=["restore"])
        self.assertEqual(len(questions), len(habituelles))
        self.assertIn("🔵 " + self.RAPPEL, questions[0])
        self.assertTrue(questions[0].endswith(habituelles[0]))
        self.assertEqual(journal.count(self.RAPPEL), 1)
        self.assertTrue(self.lancee)

    def test_avec_un_redemarrage_en_attente(self):
        texte = self.lancer(decochees=["restore"], attente=True)[0][0]
        self.assertIn(self.RAPPEL, texte)
        self.assertIn("redémarrage", texte)

    def test_rappel_dans_le_journal_sans_dism_ni_sfc(self):
        questions, journal = self.lancer(cles=["clean"])
        self.assertEqual(questions, [])
        self.assertIn(self.RAPPEL, journal)

    def test_aucun_rappel_inutile(self):
        for cas in ({"cles": ["disks"]}, {"cles": []},  # lecture seule, ou rien à faire
                    {"cles": ["bin"], "refus": ["corbeille"]},
                    {"decochees": ["restore"], "refus": ["DISM"]}):  # maintenance annulée
            self.assertNotIn(self.RAPPEL, self.lancer(**cas)[1], cas)

    def test_jamais_sans_reponse(self):
        """Rien à faire : le journal le dit, et indique où cocher les étapes."""
        for cas, conseil in (({"cles": []}, True),
                             ({"cles": ["bin"], "refus": ["corbeille"]}, False)):
            journal = self.lancer(**cas)[1]
            self.assertFalse(self.lancee)
            self.assertIn("🔵 Aucune opération exécutée.", journal)
            self.assertEqual("⚙ → Étapes" in journal, conseil)

    def test_disques_deja_lus(self):
        self.lancer(cles=["disks", "clean"], lus=["disks"])
        self.assertEqual(self.etapes, ["clean"])
        self.lancer(cles=["disks"], lus=["disks"])  # seule étape cochée : relue
        self.assertEqual(self.etapes, ["disks"])

    def test_lecture_en_echec_ou_ancienne_refaite(self):
        """Sautée, elle laisserait croire que tout a été vérifié."""
        for options, relue in (({"age": 3500}, False), ({"age": 3700}, True),
                               ({"age": -500}, True),  # horloge reculée entre-temps
                               ({"icone": "⚠️"}, False), ({"icone": "❌"}, True)):
            self.lancer(cles=["disks", "clean"], lus=["disks"], **options)
            self.assertEqual("disks" in self.etapes, relue, options)

    def test_erreurs_et_pilotes_deja_lus(self):
        """Sautés comme les disques, mais pas une étape qui modifie le PC, même déjà faite."""
        lectures = ["disks", "events", "drivers"]
        self.lancer(lus=lectures + ["clean"])
        self.assertEqual(self.etapes, [c for c in main.OPERATIONS if c not in lectures])
        self.lancer(cles=lectures, lus=["disks"])  # jamais lus : ils le sont maintenant
        self.assertEqual(self.etapes, ["events", "drivers"])
        self.lancer(cles=lectures, lus=lectures)  # rien d'autre à faire : relus
        self.assertEqual(self.etapes, lectures)

    def test_question_de_la_corbeille(self):
        """Elle ne disait ni la taille, ni que tous les disques sont concernés."""
        generale = "Supprimer définitivement le contenu de la corbeille, sur tous les disques\u00a0?"
        for contenu, attendu in (
                ((1240, int(3.2 * 1024 ** 3)),
                 "Supprimer définitivement les 1\u00a0240 éléments de la corbeille (3,20\u00a0Go), "
                 "sur tous les disques\u00a0?"),
                ((1, 200), "Supprimer définitivement le seul élément de la corbeille (1\u00a0Ko)\u00a0?"),
                ((1, 5 * 1024 ** 2),
                 "Supprimer définitivement le seul élément de la corbeille (5,0\u00a0Mo)\u00a0?"),
                ((0, 0), generale), (None, generale)):  # vide, ou illisible
            self.assertEqual(self.lancer(cles=["bin"], corbeille=contenu)[0], [attendu])

    def test_corbeille_trop_longue_a_lire(self):
        """La fenêtre ne reste pas figée : la question est posée sans chiffre."""
        attente = threading.Event()
        self.addCleanup(attente.set)
        with mock.patch.object(main, "lire_corbeille", attente.wait):
            self.assertEqual(main.question_corbeille("fr", 0.05), ("confirmer_bin", {}))

    def test_textes_qui_previennent(self):
        """Textes jugés trompeurs le 30 décembre 2026 : ce qu'ils doivent dire."""
        for cle, attendu in (("aide_restore", "Ne sauvegarde pas vos documents."),
                             ("mens_texte", "supprime les fichiers temporaires de plus de 24 h"),
                             ("mens_texte_2", "Elle ne demande rien"),
                             ("mens_texte_2", "DISM et SFC contrôlent sans réparer"),
                             ("confirmer_repair", "Le PC sera inutilisable pendant ce temps"),
                             ("aide_dns", "Ne touche ni à l'historique ni aux mots de passe."),
                             ("aide_fenetre", "Rien n'est désinstallé"),
                             ("aide_events", "Ne modifie rien sur le PC."),
                             ("aide_drivers", "Ne modifie rien sur le PC."),
                             ("aide_battery", "Ne modifie rien sur le PC.")):
            self.assertIn(attendu, langues.t("fr", cle), cle)
        for langue in ("fr", "en", *langues.AUTRES):
            self.assertNotIn("chkdsk", langues.t(langue, "op_repair").lower(), langue)

    def test_refus_hors_maintenance(self):
        """Bouton « Vider la corbeille », puis « Non » : rien à expliquer."""
        fenetre = mock.Mock(langue="fr", worker=None)
        fenetre.confirmer.return_value = False
        main.MainWindow.lancer(fenetre, ["bin"])
        fenetre.ajouter_log.assert_not_called()


class VraieFenetre(unittest.TestCase):
    """Ouvre la vraie fenêtre principale, avec des réglages vides."""

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.reglages = QSettings(os.path.join(dossier.name, "r.ini"), QSettings.IniFormat)
        self.addCleanup(main.orienter, "fr")
        garder_apparence(self)
        for remplacement in (
                mock.patch.object(main, "preferences", lambda: self.reglages),
                mock.patch.object(main, "enregistrer_image", return_value=""),
                mock.patch.object(main, "redemarrage_en_attente", return_value=False),
                mock.patch.object(main.VerifPlanification, "start")):
            remplacement.start()
            self.addCleanup(remplacement.stop)
        main.appliquer_theme("cx")

    def ouvrir(self, langue="fr"):
        """Vraie fenêtre principale, tous les groupes ouverts, dans la langue voulue."""
        self.reglages.setValue("langue", langue)
        main.orienter(langue)
        fenetre = main.MainWindow()
        self.addCleanup(fenetre.deleteLater)
        fenetre.setAttribute(Qt.WA_DontShowOnScreen)
        fenetre.show()
        for groupe in fenetre.groupes:
            fenetre.replier(groupe)
        application.processEvents()
        return fenetre


class PanneauDeGauche(VraieFenetre):
    """Cinq groupes, une icône par bouton, et des textes qui tiennent dans la colonne."""

    def test_aucune_fonction_oubliee_ni_en_double(self):
        rangees = [cle for _, cles in main.GROUPES for cle in cles] + ["restore"]
        self.assertEqual(len(rangees), len(set(rangees)))
        attendues = {"clean", "bin", "space", "winsxs", "updates", "startup", "orphans", "net",
                     "dnstool", "dns", "disks", "events", "drivers", "perf", "memory", "info",
                     "chkdsk", "dism", "sfc", "restore"}
        self.assertEqual(set(rangees) - {"battery"}, attendues)
        # chaque bouton a une icône, et une seule
        self.assertEqual(set(icones.ICONES) | set(icones.DESSINS), attendues | {"battery"})
        self.assertFalse(set(icones.ICONES) & set(icones.DESSINS))

    def test_groupes_fermes_a_l_ouverture_meme_avec_d_anciens_reglages(self):
        self.reglages.setValue("replie/grp_outils", "non")  # groupe disparu en v1.43
        self.reglages.setValue("replie/grp_diag", "non")
        fenetre = main.MainWindow()
        self.addCleanup(fenetre.deleteLater)
        self.assertEqual({c for c, tuile in fenetre.tuiles.items() if not tuile.isHidden()},
                         {"restore"})

    def test_boutons_confortables_et_deuxieme_ligne_jamais_vide(self):
        for cle, tuile in self.ouvrir().tuiles.items():
            with self.subTest(cle):
                self.assertGreaterEqual(tuile.height(), 40)  # taille conseillée pour le doigt
                self.assertTrue(tuile.date.text() and tuile.date.isVisibleTo(tuile))

    def test_textes_entiers_dans_les_12_langues(self):
        police = QFont("Tahoma", 8)  # celle de l'application sous Windows
        if QFontInfo(police).family() != "Tahoma":
            self.skipTest("police Tahoma absente")
        ancienne = application.font()
        self.addCleanup(application.setFont, ancienne)
        application.setFont(police)
        for langue in main.LANGUES:
            for cle, tuile in self.ouvrir(langue).tuiles.items():
                for texte in (tuile.nom, tuile.date):
                    with self.subTest(langue=langue, cle=cle, texte=texte.text()):
                        self.assertLessEqual(texte.sizeHint().width(), texte.width())

    def test_compteur_des_etapes(self):
        """Sous « Lancer la maintenance » : il suit les cases, d'où qu'elles soient changées."""
        self.reglages.setValue("etape/sfc", "non")
        fenetre, total = self.ouvrir(), len(main.OPERATIONS)
        compte = fenetre.choix_etapes.compte
        self.assertIn(f"{total - 1} étapes sur {total}", compte.text())
        fenetre.actions_etapes["sfc"].setChecked(True)
        self.assertIn(f"{total} étapes sur {total}", compte.text())
        for cle in main.OPERATIONS:  # réglages importés d'un fichier
            self.reglages.setValue(f"etape/{cle}", "oui" if cle == "clean" else "non")
        fenetre.appliquer_reglages()
        self.assertIn(f"1 étape sur {total}", compte.text())
        fenetre.actions_etapes["clean"].setChecked(False)
        self.assertIn("Aucune étape cochée", compte.text())

    def test_ligne_des_etapes(self):
        """La même liste que dans ⚙, sous le doigt, et rien à changer pendant une opération."""
        fenetre = self.ouvrir()
        ligne = fenetre.choix_etapes
        self.assertIs(ligne.menu(), fenetre.menu_etapes)
        self.assertIn(fenetre.menu_etapes.menuAction(), fenetre.reglages.menu().actions())
        self.assertGreaterEqual(ligne.height(), 40)
        fenetre.activer(False)
        self.assertFalse(ligne.isEnabled())
        fenetre.activer(True)
        self.assertTrue(ligne.isEnabled())

    def test_lancer_la_maintenance_et_reglages(self):
        """Même hauteur, assez grands pour le doigt, avec des icônes de la taille du panneau."""
        fenetre = self.ouvrir()
        bouton, reglages = fenetre.boutons[0], fenetre.reglages
        self.assertEqual(bouton.nom.text(), "Lancer la maintenance")
        self.assertEqual(bouton.accessibleName(), bouton.nom.text())
        self.assertGreaterEqual(bouton.height(), 40)
        self.assertEqual((bouton.y(), bouton.height()), (reglages.y(), reglages.height()))
        self.assertEqual(bouton.icone.font().pointSize(),
                         fenetre.tuiles["clean"].icone.font().pointSize())
        # la roue est dessinée, pas écrite : sa largeur se mesure sur l'image du bouton
        image = reglages.grab().toImage()
        couleur = reglages.palette().color(QPalette.ButtonText)
        colonnes = [x for x in range(image.width()) if any(
            image.pixelColor(x, y) == couleur for y in range(image.height()))]
        largeur = (colonnes[-1] - colonnes[0] + 1) / image.devicePixelRatio()
        self.assertGreaterEqual(largeur, main.icones.Icone.COTE * 0.7)
        self.assertLessEqual(largeur, main.icones.Icone.COTE)

    def test_ligne_des_etapes_entiere_dans_les_12_langues(self):
        police = QFont("Tahoma", 8)
        if QFontInfo(police).family() != "Tahoma":
            self.skipTest("police Tahoma absente")
        self.addCleanup(application.setFont, application.font())
        application.setFont(police)
        for langue in main.LANGUES:
            fenetre = self.ouvrir(langue)
            bouton, ligne = fenetre.boutons[0], fenetre.choix_etapes
            with self.subTest(langue=langue, bouton=bouton.nom.text()):
                self.assertLessEqual(bouton.layout().sizeHint().width(), bouton.width())
            for cochees in (0, 1, 10):
                ligne.definir(langue, cochees, 10)
                with self.subTest(langue=langue, cochees=cochees):
                    self.assertLessEqual(ligne.layout().sizeHint().width(), ligne.width())

    def test_date_alignee_sous_le_nom_en_arabe(self):
        for langue, cote in (("fr", Qt.AlignLeft), ("ar", Qt.AlignRight)):
            tuile = self.ouvrir(langue).tuiles["clean"]
            tuile.definir("clean", tuile.nom.text(), "28/12 23:11 ✅")
            for texte in (tuile.nom, tuile.date):
                self.assertEqual(texte.alignment(), Qt.AlignAbsolute | Qt.AlignVCenter | cote)

    def test_icones_dessinees_visibles_et_jamais_grisees(self):
        for cle in icones.DESSINS:
            with self.subTest(cle):
                icone = icones.Icone()
                icone.definir(cle)
                icone.resize(24, 36)
                vide = icones.Icone()
                vide.resize(24, 36)
                self.assertEqual(icone.text(), "")
                active = icone.grab().toImage()
                self.assertNotEqual(active, vide.grab().toImage())
                icone.setEnabled(False)  # pendant une opération
                self.assertEqual(icone.grab().toImage(), active)

    def test_icones_dessinees_lisibles_sur_tous_les_themes(self):
        for theme, couleurs in main.THEMES.items():
            fond = QColor(couleurs[1])
            for cle, dessin in icones.DESSINS.items():
                with self.subTest(theme=theme, cle=cle):
                    image = QImage(80, 80, QImage.Format_RGB32)
                    image.fill(fond)
                    peintre = QPainter(image)
                    peintre.scale(4, 4)
                    dessin(peintre)
                    peintre.end()
                    points = [image.pixelColor(x, y).name() for x in range(80) for y in range(80)]
                    dessines = [c for c in points if c != fond.name()]
                    lisibles = sum(main.perso.contraste(c, fond.name()) >= 1.9 for c in dessines)
                    self.assertGreater(lisibles, 0.5 * len(dessines))

    def test_aucune_seconde_sautee(self):
        fenetre, horloge = self.ouvrir(), [100.0]
        attentes, affichees = [], []
        with mock.patch.object(main.time, "monotonic", lambda: horloge[0]), \
                mock.patch.object(fenetre.minuterie, "start", attentes.append):
            fenetre.demarrer_chrono("X")
            for n in range(120):  # chaque réveil arrive un peu en retard, parfois beaucoup
                horloge[0] += attentes[-1] / 1000 + (0.6 if n % 10 == 0 else 0.015)
                fenetre.battre()
                affichees.append(int(fenetre.statut.text().split("(")[1][3:5])
                                 + 60 * int(fenetre.statut.text().split("(")[1][:2]))
        self.assertEqual(affichees, list(range(1, 121)))

    def test_mesure_en_cours(self):
        """À droite de la durée : l'étape, puis la température du disque."""
        for langue in main.LANGUES:
            fenetre = self.ouvrir(langue)
            fenetre.etape_nom, fenetre.etape_debut = "X", time.monotonic()
            fenetre.suivre_mesure("ram", 2, 47)
            texte = fenetre.statut.text()
            for attendu in (langues.t(langue, "perf_e_ram").replace(" ", "\u00a0"), "47\u00a0°C"):
                self.assertIn(attendu, texte)
            self.assertEqual(texte.count("•"), 2)
            fenetre.suivre_mesure("", 0, None)  # rien de reconnu : rien d'inventé
            self.assertNotIn("•", fenetre.statut.text())


class FinDeMaintenance(VraieFenetre):
    """L'étape en cours, puis une phrase en bas de la fenêtre et un bilan dans le journal."""
    CHOIX = ("restore", "disks", "clean", "dns")

    def maintenance(self, choix=CHOIX, lus=(), echecs=(), arret=None, langue="fr", alerte=False):
        """Vraie maintenance, sans toucher au PC. arret : étape pendant laquelle on l'arrête."""
        fenetre = self.ouvrir(langue)
        for cle, action in fenetre.actions_etapes.items():
            action.setChecked(cle in choix)
        fenetre.action_notif.setChecked(alerte)
        for cle, valeurs in dict(lus).items():
            fenetre.noter_resultat(cle, *valeurs)
        coeur, self.statuts = Coeur("restore" not in echecs), []
        coeur.__dict__.update({main.METHODES[c]: lambda: (False, "Raté") for c in echecs
                               if c != "restore"})
        suivre = fenetre.suivre_etape

        def noter(nom):
            suivre(nom)
            self.statuts.append(fenetre.statut.text())
            if arret and nom == langues.t(langue, "op_" + arret):
                fenetre.demander_arret()

        fenetre.suivre_etape = noter
        # une étape attend que la fenêtre ait affiché la précédente
        executer = main.Worker.executer

        def attendre(travail, cle, coeur_):
            limite = time.monotonic() + 5
            while len(self.statuts) < travail.cles.index(cle) + 1 and time.monotonic() < limite:
                time.sleep(0.005)
            return executer(travail, cle, coeur_)

        with mock.patch.object(main, "CoreMaintenance", return_value=coeur), \
                mock.patch.object(main, "protection_desactivee", return_value=False), \
                mock.patch.object(main, "oui_non", return_value=False), \
                mock.patch.object(main.Worker, "executer", attendre), \
                mock.patch.object(QMessageBox, "information") as self.fenetre_bilan, \
                mock.patch.object(fenetre, "signaler") as self.notification:
            fenetre.maintenance_complete()
            limite = time.monotonic() + 15
            while not fenetre.boutons[0].isEnabled() and time.monotonic() < limite:
                application.processEvents()
        self.assertTrue(fenetre.boutons[0].isEnabled())
        self.journal = fenetre.journal.texte_entier().split("BILAN")[-1]
        return fenetre

    def test_etape_en_cours(self):
        """Les étapes sautées ne comptent pas."""
        self.maintenance(lus={"disks": ("Santé des disques", "✅", "")})
        self.assertEqual([s.split("  (")[0] for s in self.statuts],
                         ["Étape 1 sur 3 en cours\u00a0: Point de restauration",
                          "Étape 2 sur 3 en cours\u00a0: Nettoyage temporaire",
                          "Étape 3 sur 3 en cours\u00a0: Vider le cache DNS"])
        self.maintenance(choix=["clean"])  # une seule étape : rien à compter
        self.assertTrue(self.statuts[0].startswith("En cours\u00a0: Nettoyage temporaire"))

    def test_aucun_probleme(self):
        fenetre = self.maintenance(lus={"disks": ("Santé des disques", "✅", "")})
        self.assertRegex(fenetre.fin_maintenance.text(),
                         r"^✅ Maintenance terminée\u00a0: aucun problème \(\d+,\d s\)$")
        self.assertTrue(fenetre.fin_maintenance.isVisibleTo(fenetre))
        self.assertFalse(fenetre.progression.isVisibleTo(fenetre))
        for texte in ("✅ Maintenance terminée : aucun problème", "Étapes faites : 3 sur 3",
                      "Déjà lus depuis l'ouverture : Santé des disques", "Durée totale"):
            self.assertIn(texte, self.journal)
        self.fenetre_bilan.assert_not_called()

    def test_date_de_la_derniere_maintenance(self):
        """Elle ne change qu'après une maintenance menée à son terme."""
        for cas, attendu in (({}, True), ({"echecs": ["dns"]}, True),
                             ({"choix": ["clean", "dns"], "echecs": ["clean"]}, False),
                             ({"choix": ["dns"]}, False), ({"choix": ["disks", "dns"]}, False),
                             ({"choix": ["clean", "chkdsk"], "arret": "clean"}, False),
                             ({"echecs": ["restore"]}, False)):
            self.reglages.remove("maintenance")
            fenetre = self.maintenance(**cas)
            self.assertEqual(self.reglages.contains("maintenance"), attendu, cas)
            self.assertEqual("maintenance : —" in fenetre.bandeau.text().replace("\u00a0", " ")
                             .replace("&nbsp;", " "), not attendu, cas)

    def test_points_a_voir(self):
        """Un problème lu à l'ouverture compte aussi : il est toujours là."""
        fenetre = self.maintenance(lus={"disks": ("Santé des disques", "⚠️", "")},
                                   echecs=["clean"])
        self.assertIn("⚠️ Maintenance terminée\u00a0: 2 points à voir", fenetre.fin_maintenance.text())
        self.assertIn("⚠️ Santé des disques", self.journal)
        self.assertIn("❌ Nettoyage temporaire", self.journal)
        self.assertNotIn("Vider le cache DNS", self.journal)
        self.assertNotIn("aucun problème", self.journal)
        self.maintenance(echecs=["dns"])
        self.assertIn("1 point à voir", self.journal)

    def test_arret_demande(self):
        fenetre = self.maintenance(choix=["clean", "dns", "chkdsk"], arret="clean")
        self.assertIn("🔵 Maintenance arrêtée à votre demande", fenetre.fin_maintenance.text())
        self.assertIn("Étapes faites : 1 sur 3", self.journal)
        self.assertNotIn("terminée", self.journal)
        # demandé pendant la dernière étape : tout a été fait
        self.maintenance(choix=["clean", "dns"], arret="dns")
        self.assertIn("Maintenance terminée : aucun problème", self.journal)

    def test_annulee_faute_de_point_de_restauration(self):
        fenetre = self.maintenance(echecs=["restore"], alerte=True)
        self.assertIn("Maintenance arrêtée à votre demande", fenetre.fin_maintenance.text())
        self.assertIn("❌ Point de restauration", self.journal)
        self.assertIn("Étapes faites : 1 sur 4", self.journal)

    def test_la_phrase_reste_jusqu_a_l_action_suivante(self):
        fenetre = self.maintenance()
        fenetre.langue = "en"
        fenetre.traduire()
        self.assertIn("Maintenance finished: no problem", fenetre.fin_maintenance.text())
        with mock.patch.object(main, "Worker"), mock.patch.object(fenetre, "activer"):
            fenetre.lancer(["disks"])
        self.assertFalse(fenetre.fin_maintenance.isVisibleTo(fenetre))
        fenetre.traduire()  # l'ancienne phrase ne revient pas
        self.assertFalse(fenetre.fin_maintenance.isVisibleTo(fenetre))
        fenetre.worker = None
        fenetre = self.maintenance()
        with mock.patch.object(fenetre, "confirmer", return_value=True):
            fenetre.effacer_journal()
        self.assertFalse(fenetre.fin_maintenance.isVisibleTo(fenetre))

    def test_rien_apres_une_operation_seule(self):
        """Hors maintenance, le résultat est déjà dans le journal."""
        fenetre = self.ouvrir()
        fenetre.worker, fenetre.debut = mock.Mock(cles=["clean"], erreurs=None, maj=None,
                                                  dns_restaurable=None, reseau=None, a_voir=None,
                                                  erreur_memoire=None, securite=None, fichiers=None,
                                                  abandon=False), time.monotonic()
        fenetre.afficher_bilan([("Nettoyage temporaire", True, "✅")])
        self.assertFalse(fenetre.fin_maintenance.isVisibleTo(fenetre))
        self.assertNotIn("BILAN", fenetre.journal.texte_entier())

    def test_alerte_de_fin(self):
        with mock.patch.object(main, "LONGUES", {"clean"}):
            self.maintenance(alerte=True)
        texte = self.fenetre_bilan.call_args[0][2]
        self.assertTrue(texte.startswith("✅ Maintenance terminée\u00a0: aucun problème\n\n✅ Point"))
        self.assertEqual(self.notification.call_args[0][1], texte)


class ClairObscur(FinDeMaintenance):
    """Les clins d'œil du thème « Clair-obscur » : avec lui seul, et jamais là où il faut être clair."""
    for _nom in [n for n in dir(FinDeMaintenance) if n.startswith("test_")]:
        locals()[_nom] = None  # déjà lancés par FinDeMaintenance
    del _nom

    def ouvrir(self, langue="fr", theme=clair_obscur.NOM):
        self.reglages.setValue("theme", theme)
        main.appliquer_theme(theme)
        return super().ouvrir(langue)

    def test_ce_theme_seulement(self):
        fenetre = self.ouvrir()
        fenetre.accueillir()
        fenetre.ajouter_log("✅ Fait")
        fenetre.avancement(27)
        clins = [langues.t("fr", cle) for cle in langues.TEXTES if cle.startswith("clin_")
                 and cle != "clin_reste"]
        for theme in [*main.THEMES, clair_obscur.NOM]:
            if theme != "perso":  # ouvrirait la fenêtre des couleurs
                fenetre.regler("theme", theme)
            else:
                self.reglages.setValue("theme", theme)
                fenetre.appliquer_reglages()
            actif = theme == clair_obscur.NOM
            vu = fenetre.journal.toPlainText() + "".join(
                e.toolTip().replace("&#x27;", "'") for e in fenetre.findChildren(QWidget))
            self.assertEqual(any(clin in vu for clin in clins), actif, theme)
            self.assertEqual(fenetre.barre.text(), "Reste 73\u00a0%" if actif else "27%", theme)
            self.assertEqual("Demain viendra." in fenetre.journal.toPlainText(), actif, theme)
            self.assertIn("✅ Fait", fenetre.journal.toPlainText())

    def test_info_bulles(self):
        """L'explication utile reste entière, au-dessus du clin d'œil, dans toutes les langues."""
        fenetre = self.ouvrir()
        for langue in ("fr", "en", *langues.AUTRES):
            fenetre.regler("langue", langue)
            for cle, element in {**fenetre.tuiles, "complet": fenetre.boutons[0],
                                 "compteur": fenetre.compteur}.items():
                document = QTextDocument()
                document.setHtml(element.toolTip())
                self.assertEqual(
                    document.toPlainText().split("\n"),
                    [langues.t(langue, debut + cle).replace("\u00a0", " ")
                     for debut in ("aide_", "clin_")], (langue, cle))

    def test_tous_les_boutons_du_panneau_en_ont_une(self):
        """« Programmes au démarrage » n'en avait pas, dans aucun thème."""
        fenetre = self.ouvrir(theme="cx")
        for cle, tuile in fenetre.tuiles.items():
            self.assertEqual(tuile.toolTip(), langues.t("fr", "aide_" + cle), cle)

    def test_absents_du_journal_enregistre(self):
        fenetre = self.ouvrir()
        for texte, role in (("Début", "clin"), ("Un", ""), ("Milieu", "clin"), ("Deux", "ok"),
                            ("Fin", "clin")):
            fenetre.ecrire(texte, role)
        self.assertEqual(fenetre.journal.toPlainText(), "Début\nUn\nMilieu\nDeux\nFin")
        self.assertEqual(fenetre.journal.texte_entier(), "Un\nDeux")

    def test_effacer_un_journal_sans_resultat(self):
        """Seul le clin d'œil s'y trouve, peut-être invisible : rien à confirmer."""
        fenetre = self.ouvrir(theme="cx")
        fenetre.accueillir()
        with mock.patch.object(fenetre, "confirmer", return_value=False) as question:
            fenetre.effacer_journal()
            question.assert_not_called()
            fenetre.ajouter_log("✅ Fait")
            fenetre.effacer_journal()
            question.assert_called_once()

    def test_compte_a_rebours(self):
        """Le texte seulement : la barre se remplit comme avec les autres thèmes."""
        fenetre = self.ouvrir()
        for valeur, texte in ((0, "Reste 100\u00a0%"), (27, "Reste 73\u00a0%"),
                              (100, "Reste 0\u00a0%"), (-1, "")):
            fenetre.avancement(valeur)
            self.assertEqual(fenetre.barre.text(), texte)
            if valeur >= 0:
                self.assertEqual(fenetre.barre.value(), valeur)
        fenetre.avancement(27)
        for langue in ("en", *langues.AUTRES):
            fenetre.regler("langue", langue)
            self.assertIn("73", fenetre.barre.text(), langue)

    def test_compteur_d_etapes(self):
        vus, montrer = [], main.MainWindow.montrer_compteur

        def noter(fenetre):
            montrer(fenetre)
            if fenetre.compteur.isVisibleTo(fenetre.progression):
                vus.append(fenetre.compteur.text())

        with mock.patch.object(main.MainWindow, "montrer_compteur", noter):
            fenetre = self.maintenance()
            self.assertEqual(list(dict.fromkeys(vus)), ["4", "3", "2", "1"])
            # des lectures lancées ensuite n'ont pas d'étapes : l'ancien nombre ne reste pas
            with mock.patch.object(main, "Worker"), mock.patch.object(fenetre, "activer"):
                fenetre.lancer(["disks", "events"])
            self.assertFalse(fenetre.compteur.isVisibleTo(fenetre.progression))
            fenetre.worker = None
            vus.clear()
            self.maintenance(choix=["clean"])  # une seule étape : rien à compter
        self.assertEqual(vus, [])

    def test_chiffres_du_compteur(self):
        """Chaque chiffre est dessiné, différent des autres, dans l'or du thème, et tient entier."""
        compteur, images = self.ouvrir().compteur, []
        for nombre in range(10):
            compteur.setText(str(nombre))
            compteur.resize(compteur.sizeHint())
            image = compteur.grab().toImage()
            largeur, hauteur, fond = image.width(), image.height(), image.pixelColor(0, 0)
            bord = [(x, y) for x in range(largeur) for y in (0, hauteur - 1)]
            bord += [(x, y) for y in range(hauteur) for x in (0, largeur - 1)]
            self.assertTrue(all(image.pixelColor(x, y) == fond for x, y in bord), nombre)
            self.assertIn(main.COULEURS_JOURNAL[clair_obscur.NOM]["titre"],
                          {image.pixelColor(x, y).name() for x in range(largeur)
                           for y in range(hauteur)}, nombre)
            self.assertNotIn(image, images, nombre)
            images.append(image)
        simple = compteur.sizeHint().width()
        compteur.setText("10")
        self.assertGreater(compteur.sizeHint().width(), simple)

    def test_fin_de_maintenance(self):
        """Une phrase et des pétales seulement quand tout s'est bien passé."""
        for cas, reussie in (({}, True), ({"echecs": ["dns"]}, False),
                             ({"lus": {"disks": ("Santé des disques", "⚠️", "")}}, False),
                             ({"choix": ["clean", "chkdsk"], "arret": "clean"}, False)):
            fenetre = self.maintenance(**cas)
            self.assertEqual("Nous continuons." in fenetre.journal.toPlainText(), reussie, cas)
            self.assertNotIn("Nous continuons.", fenetre.journal.texte_entier())
            self.assertEqual(fenetre.a_feter, reussie, cas)

    def test_petales(self):
        fenetre = self.ouvrir()
        petales = fenetre.petales
        with mock.patch.object(fenetre, "isActiveWindow", return_value=True) as active, \
                mock.patch.object(main.systeme, "animations", return_value=True) as animations:
            fenetre.feter()
            self.assertFalse(petales.isVisibleTo(fenetre))  # rien à fêter
            fenetre.a_feter, active.return_value = True, False
            fenetre.feter()
            self.assertFalse(petales.isVisibleTo(fenetre))  # pas encore vue : elle attend
            active.return_value = True
            fenetre.worker = mock.Mock()
            fenetre.feter()
            self.assertFalse(petales.isVisibleTo(fenetre))  # une opération est en cours
            fenetre.worker = None
            fenetre.feter()
            self.assertTrue(petales.isVisibleTo(fenetre))
            self.assertTrue(petales.testAttribute(Qt.WA_TransparentForMouseEvents))
            self.assertFalse(fenetre.a_feter)  # une seule fois
            petales.debut -= petales.DUREE + 1
            petales.avancer()
            self.assertFalse(petales.isVisibleTo(fenetre) or petales.minuterie.isActive())
            petales.envoler()
            with mock.patch.object(main, "Worker"), mock.patch.object(fenetre, "activer"):
                fenetre.lancer(["disks"])  # jamais pendant une opération
            self.assertFalse(petales.isVisibleTo(fenetre) or petales.minuterie.isActive())
            fenetre.worker = None
            fenetre.a_feter, animations.return_value = True, False
            fenetre.feter()
            self.assertFalse(petales.isVisibleTo(fenetre))

    def test_effets_d_animation_de_windows(self):
        """Désactivés ou illisibles : aucun pétale."""
        for lu, reglage, attendu in ((1, 1, True), (1, 0, False), (0, 1, False)):
            def lire(_action, _taille, actif, _options):
                actif._obj.value = reglage
                return lu
            fenetres = mock.Mock()
            fenetres.user32.SystemParametersInfoW = lire
            with mock.patch.object(main.systeme.sys, "platform", "win32"), \
                    mock.patch.object(main.systeme.ctypes, "windll", fenetres, create=True):
                self.assertEqual(main.systeme.animations(), attendu, (lu, reglage))

    def test_logo(self):
        fenetre = self.ouvrir()
        with mock.patch.object(main.QToolTip, "showText") as bulle:
            for attendu in ("Wheeee", "Whooo", "Wheeee"):
                QTest.mouseClick(fenetre.roue, Qt.LeftButton)
                self.assertIn(attendu, bulle.call_args[0][1])
                self.assertTrue(fenetre.petales.minuterie.isActive())
            fenetre.regler("theme", "cx")
            bulle.reset_mock()
            QTest.mouseClick(fenetre.roue, Qt.LeftButton)
            bulle.assert_not_called()
            self.assertFalse(fenetre.petales.minuterie.isActive())

    def test_case_impossible_a_cocher(self):
        """Plus effacée que les autres : les contours dorés de ce thème attiraient l'œil dessus."""
        _, zone, _, discret, bord, _, _ = main.THEMES[clair_obscur.NOM]
        for couleur in (discret, bord):
            self.assertLess(perso.contraste(clair_obscur.ETEINT, zone),
                            perso.contraste(couleur, zone))

    def a_propos(self, fenetre, pendant):
        """Ouvre « À propos » et y fait ceci ; rend ses textes."""
        textes = []

        def ouverte(dialogue):
            dialogue.show()
            textes.extend(label.text() for label in dialogue.findChildren(QLabel))
            pendant(dialogue)
            dialogue.reject()

        with mock.patch.object(extras.maj, "Verification"), \
                mock.patch.object(extras.QDialog, "exec_", ouverte):
            fenetre.ouvrir_a_propos()
        return "\n".join(textes)

    def test_a_propos(self):
        """Une dédicace et la mention « non officiel », avec ce thème seulement."""
        fenetre = self.ouvrir()
        for theme in (clair_obscur.NOM, "cx"):
            fenetre.regler("theme", theme)
            for langue in ("fr", "en", *langues.AUTRES):
                fenetre.regler("langue", langue)
                textes = self.a_propos(fenetre, lambda _: None)
                for ajout in (langues.t(langue, "clin_complet"), langues.t(langue, "hommage"),
                              "Clair Obscur: Expedition 33"):
                    self.assertEqual(ajout in textes, theme == clair_obscur.NOM, (langue, theme))
                self.assertIn("GNU GPL v3", textes)

    def test_dialogue_cache_de_a_propos(self):
        """Chaque clic sur le logo fait avancer le dialogue, sans changer la taille de la fenêtre."""
        for langue in ("fr", "de", "ar"):
            fenetre, petales = self.ouvrir(langue), []

            def cliquer(dialogue):
                logo = next(x for x in dialogue.findChildren(QLabel) if x.pixmap())
                taille = dialogue.sizeHint()
                for vus, caches in ((("alicia",), ("complet", "maelle")),
                                    (("maelle",), ("complet", "alicia")),
                                    (("complet",), ("alicia", "maelle"))):
                    QTest.mouseClick(logo, Qt.LeftButton)
                    textes = [x.text() for x in dialogue.findChildren(QLabel)]
                    for cle in vus + caches:
                        self.assertEqual(langues.t(langue, "clin_" + cle) in textes, cle in vus)
                    self.assertEqual([n for n in ("Alicia", "Maelle") if n in textes],
                                     [cle.capitalize() for cle in vus if cle != "complet"])
                    self.assertEqual(dialogue.sizeHint(), taille, langue)
                petales.extend(dialogue.findChildren(clair_obscur.Petales))
                self.assertTrue(petales[0].minuterie.isActive())

            # demandés par un clic : même sans les animations de Windows
            with mock.patch.object(main.systeme, "animations", return_value=False):
                self.a_propos(fenetre, cliquer)
            self.assertFalse(petales[0].minuterie.isActive())  # arrêtés à la fermeture

    def test_logo_aux_couleurs_du_theme(self):
        """Avec ce thème seulement, dans la fenêtre et dans « À propos »."""
        def presentes(image, couleurs):
            image = image.toImage()
            vues = {image.pixelColor(x, y).name() for x in range(image.width())
                    for y in range(image.height())}
            return {couleurs["k"], couleurs["un"]} <= vues

        fenetre = self.ouvrir()
        for theme, siennes in ((clair_obscur.NOM, clair_obscur.LOGO), ("cx", main.Roue.COULEURS)):
            fenetre.regler("theme", theme)
            images = [fenetre.roue.grab()]
            self.a_propos(fenetre, lambda dialogue: images.append(
                next(x.pixmap() for x in dialogue.findChildren(QLabel) if x.pixmap())))
            self.assertTrue(presentes(images[0], siennes), theme)
            for image in images:
                self.assertEqual(presentes(image, clair_obscur.LOGO), theme == clair_obscur.NOM)

    def test_logo_de_a_propos_dans_un_autre_theme(self):
        def cliquer(dialogue):
            QTest.mouseClick(next(x for x in dialogue.findChildren(QLabel) if x.pixmap()),
                             Qt.LeftButton)
            self.assertEqual(dialogue.findChildren(clair_obscur.Petales), [])
        self.assertNotIn("Alicia", self.a_propos(self.ouvrir(theme="cx"), cliquer))


class JournalDErreurs(unittest.TestCase):
    """« À propos » → « Journal d'erreurs » : « Effacer » ne supprime rien sans un Oui."""
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.fichier = os.path.join(dossier.name, "erreurs.log")
        self.ancien = self.fichier + ".ancien"
        for remplacement in (mock.patch.object(erreurs, "FICHIER", self.fichier),
                             mock.patch.object(erreurs, "DOSSIER", dossier.name)):
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def remplir(self):
        for chemin, texte in ((self.fichier, "récente"), (self.ancien, "ancienne")):
            with open(chemin, "w", encoding="utf-8") as f:
                f.write(texte)

    def ouvrir(self, action, langue="fr", reponse=True):
        """Ouvre la fenêtre, puis lance action(dialogue, zone, effacer, fermer, dossier)."""
        self.questions, vus = [], []

        def executer(dialogue):
            dialogue.show()
            application.processEvents()
            boutons = {b.text(): b for b in dialogue.findChildren(QPushButton)}
            vus.append(action(dialogue, dialogue.findChild(QTextEdit),
                              *(boutons[langues.t(langue, c)] for c in ("effacer", "fermer", "ouvrir_dossier"))))
            dialogue.hide()

        def repondre(*arguments, **options):
            self.questions.append((arguments, options))
            return reponse
        parent = QWidget()
        self.addCleanup(parent.deleteLater)
        with mock.patch.object(extras.QDialog, "exec_", executer), \
                mock.patch.object(extras, "oui_non", repondre):
            extras.montrer_erreurs(parent, langue)
        return vus[0]

    def test_oui_supprime_les_deux_fichiers(self):
        self.remplir()

        def action(dialogue, zone, effacer, fermer, dossier):
            self.assertEqual(zone.toPlainText(), "récente")
            effacer.click()
            return zone.toPlainText(), effacer.isEnabled()
        self.assertEqual(self.ouvrir(action), (langues.t("fr", "aucune_erreur"), False))
        self.assertEqual(erreurs.journaux(), [])
        self.assertNotIn("defaut_oui", self.questions[0][1])  # « Non » par défaut

    def test_non_garde_tout(self):
        self.remplir()

        def action(dialogue, zone, effacer, fermer, dossier):
            effacer.click()
            return zone.toPlainText(), effacer.isEnabled()
        self.assertEqual(self.ouvrir(action, reponse=False), ("récente", True))
        self.assertEqual(erreurs.journaux(), [self.fichier, self.ancien])

    def test_rien_a_effacer(self):
        self.assertFalse(self.ouvrir(lambda d, zone, effacer, fermer, dossier: effacer.isEnabled()))

    def test_refus_de_windows_explique(self):
        self.remplir()

        def action(dialogue, zone, effacer, fermer, dossier):
            with mock.patch.object(erreurs.os, "remove", side_effect=PermissionError(13, "Refus")), \
                    mock.patch.object(extras.QMessageBox, "warning") as avis:
                effacer.click()
            return avis.call_args.args[2], zone.toPlainText(), effacer.isEnabled()
        message, texte, actif = self.ouvrir(action)
        self.assertIn(langues.t("fr", "operation_non"), message)
        self.assertIn("💡", message)
        self.assertEqual((texte, actif), ("récente", True))

    def test_entree_ferme_sans_rien_effacer(self):
        self.remplir()

        def action(dialogue, zone, effacer, fermer, dossier):
            self.assertLess(effacer.x(), dossier.x())
            self.assertLess(dossier.x(), fermer.x())
            self.assertEqual(fermer.objectName(), "principal")
            zone.setFocus()
            QTest.keyClick(zone, Qt.Key_Return)
            return dialogue.isVisible()
        self.assertFalse(self.ouvrir(action))
        self.assertEqual((self.questions, len(erreurs.journaux())), ([], 2))

    def test_dossier_ouvert_sur_le_fichier(self):
        def cible():
            with mock.patch.object(demarrage.subprocess, "Popen") as lancer, \
                    mock.patch.object(demarrage.systeme, "outil", lambda nom: f"C:/Windows/{nom}.exe"):
                self.assertTrue(self.ouvrir(lambda *a: (a[4].isEnabled(), a[4].click())[0]))
            return lancer.call_args.args[0]
        explorateur = '"C:/Windows/explorer.exe" '
        # rien d'enregistré : le dossier seul, et le bouton reste actif
        self.assertEqual(cible(), f'{explorateur}"{erreurs.DOSSIER}"')
        self.remplir()
        self.assertEqual(cible(), f'{explorateur}/select,"{self.fichier}"')
        self.assertEqual(self.questions, [])

    def test_dossier_absent(self):
        with mock.patch.object(erreurs, "DOSSIER", self.fichier + " absent"):
            self.assertFalse(self.ouvrir(lambda *a: a[4].isEnabled()))

    def test_boutons_entiers_dans_les_12_langues(self):
        for langue in ("fr", "en", *langues.AUTRES):
            for bouton in self.ouvrir(lambda *a: a[2:], langue):
                self.assertGreaterEqual(bouton.width(), bouton.sizeHint().width(), langue)

    def test_readme_avec_fermer_seulement(self):
        parent = QWidget()
        self.addCleanup(parent.deleteLater)
        dialogue, zone, actions = extras.fenetre_texte(parent, "fr", "README", "texte")
        dialogue.show()
        self.assertEqual(actions, [])
        self.assertEqual([b.text() for b in dialogue.findChildren(QPushButton)],
                         [langues.t("fr", "fermer")])
        zone.setFocus()
        QTest.keyClick(zone, Qt.Key_Return)
        self.assertFalse(dialogue.isVisible())


class HistoriqueDesPerformances(unittest.TestCase):
    """« Mesure des performances » : courbes, courbe agrandie et liste."""
    MATERIEL = {"cpu": "Processeur A", "ram": 32, "disque": "Disque A"}

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier = dossier.name
        for objet, nom, valeur in (
                (historique, "FICHIER", os.path.join(self.dossier, "k1", "historique.json")),
                (historique.performances, "dossier", lambda: self.dossier)):
            remplacement = mock.patch.object(objet, nom, valeur)
            remplacement.start()
            self.addCleanup(remplacement.stop)
        self.addCleanup(main.orienter, "fr")

    def ajouter(self, jour, heure=12, **valeurs):
        debits = {"cpu": 1400, "ram": 41000, "seq": 5000, "alea": 1800}
        details = {c: v for c, v in valeurs.items() if c not in debits}
        debits.update({c: v for c, v in valeurs.items() if c in debits})
        date = datetime(2026, 6, 1, heure).timestamp() + jour * 86400
        historique.ajouter(os.path.join(self.dossier, f"{jour}_{heure}.xml"),
                           historique.mesure(date, debits, self.MATERIEL, "app", **details))

    def remplir(self):
        for jour in (0, 40, 80):
            self.ajouter(jour)
        for jour in (120, 160):
            self.ajouter(jour, seq=3600, libre=7, temp=52, limite=84, usure=3, mode="normal")

    def ouvrir(self, langue="fr"):
        main.orienter(langue)
        parent = QWidget()
        self.addCleanup(parent.deleteLater)
        dialogue = courbes.FenetreHistorique(parent, langue, COULEURS)
        dialogue.setAttribute(Qt.WA_DontShowOnScreen)
        dialogue.show()
        application.processEvents()
        return dialogue

    def visibles(self, dialogue):
        return [c for c, b in dialogue.boutons.items() if b.isVisible()]

    def test_entree_ferme_sans_rien_lancer(self):
        for remplie in (False, True):
            if remplie:
                self.remplir()
            for touche in (Qt.Key_Return, Qt.Key_Enter):
                dialogue = self.ouvrir()
                self.assertEqual([b.text() for b in dialogue.findChildren(QPushButton)
                                  if b.isDefault()], ["Fermer"])
                QTest.keyClick(dialogue.focusWidget() or dialogue, touche)
                self.assertEqual((dialogue.isVisible(), dialogue.result()),
                                 (False, QDialog.Rejected))

    def test_nouvelle_mesure(self):
        dialogue = self.ouvrir()
        self.assertEqual(self.visibles(dialogue), ["nouvelle", "fermer"])  # rien à lister
        dialogue.boutons["nouvelle"].click()
        self.assertEqual(dialogue.result(), QDialog.Accepted)

    def test_courbe_agrandie_au_clic_et_au_clavier(self):
        self.remplir()
        dialogue = self.ouvrir()
        cartes = [c for c in dialogue.findChildren(courbes.Carte) if c.cliquable]
        self.assertEqual(len(cartes), 4)
        QTest.keyClick(cartes[2], Qt.Key_Space)
        self.assertEqual((dialogue.pages.currentIndex(), dialogue.cle), (1, "seq"))
        self.assertEqual(self.visibles(dialogue), ["voir_courbes", "fermer"])
        self.assertEqual(dialogue.titre_mesure.text(), "Mesure du 08/11/2026")
        self.assertEqual(dialogue.champs["ecart"][1].text(), "−28\u00a0%")
        self.assertEqual(dialogue.champs["temp"][1].text(), "52\u00a0°C")
        self.assertFalse(dialogue.navigation[1].isEnabled())
        for _ in range(4):
            dialogue.navigation[0].click()
        self.assertFalse(dialogue.navigation[0].isEnabled())
        self.assertEqual(dialogue.titre_mesure.text(), "Mesure du 01/06/2026")
        self.assertEqual(dialogue.champs["temp"][1].text(), "—")
        # la température ne concerne que le disque
        dialogue.boutons["voir_courbes"].click()
        QTest.mouseClick(cartes[0], Qt.LeftButton)
        self.assertEqual(dialogue.cle, "cpu")
        self.assertFalse(dialogue.champs["temp"][1].isVisible())

    def test_memes_dates_l_une_sous_l_autre(self):
        self.remplir()
        dialogue = self.ouvrir()
        dialogue.agrandir("seq")
        application.processEvents()
        places = {tuple(round(c.x(i)) for i in range(len(c.points))) for c in
                  (dialogue.grande, *(b for _, b in dialogue.bandes.values()))}
        self.assertEqual(len(places), 1)

    def test_mesures_rapprochees_sans_chevauchement(self):
        for jour in (0, 33, 34, 35):  # rien pendant un mois, puis trois jours de suite
            self.ajouter(jour)
        dialogue = self.ouvrir()
        dialogue.agrandir("seq")
        application.processEvents()
        for courbe in (dialogue.cartes["seq"][2], dialogue.grande):
            x = [courbe.x(i) for i in range(4)]
            large = courbe.fontMetrics().horizontalAdvance("06/07")
            self.assertGreater(min(b - a for a, b in zip(x, x[1:])), large)
            self.assertGreater(x[1] - x[0], 2 * (x[2] - x[1]))  # le mois vide se voit
            self.assertEqual([texte for _, texte in courbe.reperes()],
                             ["06/07", "05/07", "04/07", "01/06"])
        self.assertIn("5\u00a0000 Mo/s", dialogue.reference[1].text())

    def plan(self, dialogue):
        """(période écrite, nombre de points montrés, mesure choisie) de la courbe agrandie."""
        montres = dialogue.grande.visibles()
        self.assertIn(dialogue.rang, montres)  # la mesure choisie se voit toujours
        for _, bande in dialogue.bandes.values():
            self.assertEqual((bande.points, bande.vue),
                             (dialogue.grande.points, dialogue.grande.vue))
        return dialogue.dates_du_plan.text(), len(montres), dialogue.titre_mesure.text()

    def test_paliers_reguliers(self):
        """Un appui agrandit toujours autant, quels que soient les écarts entre les mesures."""
        for jour in (0, 3, 4, 40, 41, 42, 43, 90, 120, 121, 160, 200):
            self.ajouter(jour, libre=50, temp=45, limite=84)
        for langue in ("fr", "ar"):
            for rang in (11, 5, 0):
                dialogue = self.ouvrir(langue)
                dialogue.agrandir("seq")
                dialogue.choisir(rang)
                moins, plus = dialogue.zoom
                courbe, debut = dialogue.grande, dialogue.dates_du_plan.text()
                self.assertEqual((moins.isEnabled(), plus.isEnabled()), (False, True))
                ecarts, choisie = [abs(courbe.x(11) - courbe.x(0))], courbe.x(rang)
                while plus.isEnabled():
                    plus.click()
                    self.plan(dialogue)
                    ecarts.append(abs(courbe.x(11) - courbe.x(0)))
                    self.assertAlmostEqual(courbe.x(rang), choisie)  # elle ne bouge pas
                paliers = [b / a for a, b in zip(ecarts, ecarts[1:])]
                self.assertGreater(len(paliers), 3)
                self.assertLess(max(paliers), 1.3)
                self.assertAlmostEqual(max(paliers), min(paliers))
                while moins.isEnabled():
                    moins.click()
                self.assertAlmostEqual(abs(courbe.x(11) - courbe.x(0)), ecarts[0])
                self.assertEqual(dialogue.dates_du_plan.text(), debut)

    def test_periode_de_la_courbe_agrandie(self):
        for jour in range(0, 90, 9):
            self.ajouter(jour, libre=50, temp=40 + jour % 7, limite=84)
        dialogue = self.ouvrir()
        dialogue.agrandir("seq")
        moins, plus = dialogue.zoom
        self.assertEqual(self.plan(dialogue),
                         ("01/06/2026 – 21/08/2026", 10, "Mesure du 21/08/2026"))
        echelle, periodes = dialogue.grande.maximum, []
        while plus.isEnabled():  # les plus récentes : la dernière est choisie
            plus.click()
            periodes.append(self.plan(dialogue))
        self.assertEqual([p[0] for p in periodes], [
            f"{date}/2026 – 21/08/2026" for date in ("17/06", "30/06", "10/07", "18/07", "25/07")])
        self.assertEqual(periodes[-1][1], 4)
        self.assertEqual(dialogue.grande.maximum, echelle)
        for _ in range(5):  # la période suit la mesure choisie
            dialogue.navigation[0].click()
            montre = self.plan(dialogue)
        self.assertEqual(montre[2], "Mesure du 07/07/2026")
        # un clic choisit bien le point visé
        rang = dialogue.grande.visibles()[-1]
        self.assertNotEqual(rang, dialogue.rang)
        QTest.mouseClick(dialogue.grande, Qt.LeftButton, Qt.NoModifier, QPoint(
            round(dialogue.grande.x(rang)), 30))
        self.assertEqual(dialogue.rang, rang)
        while moins.isEnabled():
            moins.click()
        self.assertEqual(self.plan(dialogue)[:2], ("01/06/2026 – 21/08/2026", 10))

    def test_fleches_du_clavier(self):
        """Le bouton « Fermer », qui a le clavier à l'ouverture, prenait les flèches pour lui."""
        self.remplir()
        for langue, vers_le_passe in (("fr", Qt.Key_Left), ("ar", Qt.Key_Right)):
            dialogue = self.ouvrir(langue)
            dialogue.agrandir("seq")
            for bouton in (dialogue.boutons["fermer"], dialogue.navigation[0], dialogue.zoom[1]):
                dialogue.choisir(4)
                QTest.keyClick(bouton, vers_le_passe)
                self.assertEqual(dialogue.rang, 3)
            QTest.mouseClick(dialogue.zoom[1], Qt.LeftButton)  # ne prend pas le clavier
            self.assertIsNot(dialogue.focusWidget(), dialogue.zoom[1])

    def test_peu_de_mesures_sans_reglage(self):
        """− et + à partir de cinq points, et la case si un jour a plusieurs mesures."""
        def reglages():
            dialogue = self.ouvrir()
            dialogue.agrandir("cpu")
            return [e.isVisible() for e in (*dialogue.zoom, dialogue.dates_du_plan, dialogue.chaque)]

        for jour in range(4):
            self.ajouter(jour)
        self.assertEqual(reglages(), [False, False, False, False])
        self.ajouter(3, heure=15)
        self.assertEqual(reglages(), [False, False, False, True])
        self.ajouter(4)
        self.assertEqual(reglages(), [True, True, True, True])

    def test_chaque_mesure_sans_changer_la_conclusion(self):
        for jour in range(3):
            self.ajouter(jour)
        self.ajouter(60, heure=9, seq=3000)  # une seule mesure basse, le jour reste bon
        self.ajouter(60, heure=10, seq=4900)
        self.ajouter(60, heure=11, seq=4950)
        self.ajouter(90, heure=9, seq=5000, mode="economie")  # pas comparée
        self.ajouter(90, heure=10, seq=3600)
        self.ajouter(90, heure=11, seq=3700)
        dialogue = self.ouvrir()

        def textes():
            return [dialogue.conclusion.itemAt(i).widget().text()
                    for i in range(dialogue.conclusion.count())] + [dialogue.reference[1].text()]

        dialogue.agrandir("seq")
        self.assertFalse(dialogue.chaque.isChecked())  # médiane par défaut
        self.assertEqual(len(dialogue.grande.points), 5)
        self.assertEqual(dialogue.grande.basses, [False] * 4 + [True])
        self.assertIn("🟠", textes()[0])
        avant, reference = textes(), dialogue.grande.periodes[0][2]
        dialogue.chaque.click()
        self.assertEqual(textes(), avant)
        self.assertEqual(dialogue.grande.valeurs,
                         [5000] * 3 + [3000, 4900, 4950, 5000, 3600, 3700])
        self.assertEqual(dialogue.grande.periodes, [(0, 9, reference)])
        # en orange, les mêmes jours qu'avec la médiane
        self.assertEqual(dialogue.grande.basses, [False] * 6 + [True] * 3)
        self.assertEqual([p.a_part for p in dialogue.grande.points], [i == 6 for i in range(9)])
        self.assertEqual(dialogue.titre_mesure.text(), "Mesure du 30/08/2026 11:00")
        self.assertEqual(dialogue.champs["vitesse"][1].text(), "3\u00a0700 Mo/s")
        self.assertEqual(dialogue.champs["ecart"][1].text(), "−26\u00a0%")
        for _ in range(2):
            dialogue.navigation[0].click()
        self.assertEqual(dialogue.champs["ecart"][1].text(), "Non comparée")
        for _ in range(3):
            dialogue.navigation[0].click()
        self.assertEqual(dialogue.titre_mesure.text(), "Mesure du 31/07/2026 09:00")
        self.assertEqual(dialogue.champs["ecart"][1].text(), "−40\u00a0%")
        dialogue.chaque.click()  # même jour choisi
        self.assertEqual(dialogue.titre_mesure.text(), "Mesure du 31/07/2026")
        self.assertEqual(textes(), avant)
        self.assertFalse(self.ouvrir().chaque.isChecked())  # et de nouveau à l'ouverture

    def test_meme_periode_en_montrant_chaque_mesure(self):
        for jour in range(0, 100, 10):
            for heure in (9, 10, 11):
                self.ajouter(jour, heure=heure)
        dialogue = self.ouvrir()
        dialogue.agrandir("cpu")
        for _ in range(3):
            dialogue.zoom[1].click()

        def debut():
            return datetime.strptime(self.plan(dialogue)[0][:10], "%d/%m/%Y")

        avant = debut()
        dialogue.chaque.click()
        self.assertLess(abs((debut() - avant).days), 10)
        self.assertEqual(self.plan(dialogue)[2], "Mesure du 30/08/2026 11:00")
        textes = [texte for _, texte in dialogue.grande.reperes()]
        self.assertGreater(len(textes), 3)
        self.assertEqual(len(set(textes)), len(textes))  # une date par jour
        dialogue.chaque.click()
        self.assertLess(abs((debut() - avant).days), 10)
        self.assertEqual(self.plan(dialogue)[2], "Mesure du 30/08/2026")

    def test_heures_si_tout_date_du_meme_jour(self):
        for jour, heures in ((0, (9,)), (50, range(8, 20))):
            for heure in heures:
                self.ajouter(jour, heure=heure)
        dialogue = self.ouvrir()
        dialogue.agrandir("cpu")
        self.assertFalse(dialogue.zoom[1].isVisible())  # deux jours
        dialogue.chaque.click()
        self.assertIn("01/06", [texte for _, texte in dialogue.grande.reperes()])
        while dialogue.zoom[1].isEnabled():
            dialogue.zoom[1].click()
        self.assertEqual(dialogue.dates_du_plan.text(), "21/07/2026")
        self.assertEqual(dialogue.grande.reperes()[0][1], "19:00")

    def test_places_selon_le_temps(self):
        jour = 86400
        self.assertEqual(courbes.repartir([5], 300, 40), [150])
        self.assertEqual(courbes.repartir([0, jour, 3 * jour], 300, 40), [0, 100, 300])
        self.assertEqual(courbes.repartir([0, 33 * jour, 34 * jour, 35 * jour], 300, 40),
                         [0, 220, 260, 300])
        self.assertEqual(courbes.repartir([7, 7, 7], 300, 40), [0, 150, 300])
        # nombreuses, avec un long vide : il reste visible
        x = courbes.repartir([n * jour + (200 * jour if n > 30 else 0) for n in range(61)], 300, 40)
        self.assertAlmostEqual(x[-1], 300)
        self.assertGreater(x[31] - x[30], 100)
        self.assertGreater(min(b - a for a, b in zip(x, x[1:])), 2.9)

    def test_dates_lisibles_avec_beaucoup_de_mesures(self):
        for jour in range(0, 900, 9):
            self.ajouter(jour)
        for langue in ("fr", "ar"):
            courbe = self.ouvrir(langue).cartes["seq"][2]
            reperes = courbe.reperes()
            large = courbe.fontMetrics().horizontalAdvance(reperes[0][1])
            self.assertEqual(reperes[0][0], courbe.x(99))
            self.assertGreaterEqual(len(reperes), 3)
            self.assertGreater(min(abs(a[0] - b[0]) for a, b in zip(reperes, reperes[1:])), large)

    def test_sens_de_lecture_en_arabe(self):
        self.remplir()
        for langue, croissant in (("fr", True), ("ar", False)):
            courbe = self.ouvrir(langue).cartes["seq"][2]
            x = [courbe.x(i) for i in range(len(courbe.points))]
            self.assertEqual(x, sorted(x, reverse=not croissant))

    def test_liste_complete_et_lignes_assez_hautes(self):
        self.remplir()
        garder_apparence(self)
        main.appliquer_theme("cx")
        dialogue = self.ouvrir()
        dialogue.boutons["voir_liste"].click()
        application.processEvents()
        self.assertEqual(self.visibles(dialogue),
                         ["voir_courbes", "enregistrer", "effacer", "fermer"])
        liste = dialogue.liste
        self.assertEqual(liste.topLevelItemCount(), 5)
        self.assertEqual(liste.topLevelItem(4).text(5), "—")
        self.assertGreater(liste.visualItemRect(liste.topLevelItem(0)).height(),
                           liste.fontMetrics().height() + 8)

    def test_enregistrer_la_liste(self):
        self.remplir()
        chemin = os.path.join(self.dossier, "liste.csv")
        dialogue = self.ouvrir()
        with mock.patch.object(courbes.QFileDialog, "getSaveFileName", return_value=(chemin, "")), \
                mock.patch.object(courbes.QMessageBox, "information"):
            dialogue.enregistrer()
        with open(chemin, encoding="utf-8-sig") as f:
            lignes = f.read().splitlines()
        self.assertEqual(len(lignes), 6)
        self.assertNotIn(os.path.basename(os.path.expanduser("~")), "".join(lignes))

    def test_effacer_demande_d_abord(self):
        self.remplir()
        for reponse, reste in ((False, 5), (True, 0)):
            dialogue = self.ouvrir()
            dialogue.aller(2)
            with mock.patch.object(courbes, "oui_non", return_value=reponse) as question:
                dialogue.boutons["effacer"].click()
            self.assertEqual(question.call_count, 1)
            self.assertFalse(question.call_args.kwargs.get("defaut_oui"))  # « Non » par défaut
            self.assertEqual(len(historique.charger()), reste)

    def test_textes_entiers_dans_les_12_langues(self):
        self.remplir()
        self.ajouter(160, heure=15)  # la case « Montrer chaque mesure » se voit
        for langue in main.LANGUES:
            dialogue = self.ouvrir(langue)
            for page in range(3):
                if page == 1:
                    dialogue.agrandir("seq")
                    dialogue.chaque.click()
                else:
                    dialogue.aller(page)
                application.processEvents()
                for b in dialogue.findChildren(QPushButton):
                    if b.isVisible():
                        self.assertGreaterEqual(b.width(), b.sizeHint().width(), (langue, b.text()))
                        zone = b.rect().translated(b.mapTo(dialogue, b.rect().topLeft()))
                        self.assertTrue(dialogue.rect().contains(zone), (langue, b.text()))
                for texte in (*dialogue.findChildren(QLabel), dialogue.chaque):
                    if texte.isVisible() and texte.text() and (
                            texte is dialogue.chaque or not texte.wordWrap()):
                        self.assertGreaterEqual(texte.width(), texte.sizeHint().width(),
                                                (langue, texte.text()))

    def test_bouton_de_la_fenetre_principale(self):
        class Principale:
            langue = "fr"

            def lancer(self, cles):
                self.lancees.append(cles)

        for reponse, attendu in ((QDialog.Rejected, []), (QDialog.Accepted, [["perf"]])):
            principale = Principale()
            principale.lancees = []
            with mock.patch.object(main, "FenetreHistorique") as fenetre:
                fenetre.return_value.exec_.return_value = reponse
                main.MainWindow.ouvrir_historique(principale)
            self.assertEqual(principale.lancees, attendu)


if __name__ == "__main__":
    unittest.main()
