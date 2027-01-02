"""Sécurité du PC dans « Informations système », et exclusions de Microsoft Defender."""
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtGui import QFont
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QDialog, QWidget

import core
import erreurs
import langues
import main
import maj
import menage  # détruit les fenêtres après chaque test
import securite

application = QApplication.instance() or QApplication([])
LANGUES = ("fr", "en", *langues.AUTRES)
TEMP = r"C:\Users\Camille\AppData\Local\Temp"
SAIN = ("exclusion|lu|\nboot|True\ntpm|True True\ntpmversion|2.0\ndisque|1 1 C:\nnoyau|1,2/1,2\n"
        "defender|True\nproduit|397568|{D68DDC3A-831F-4fae-9E44-DA132C1ACF46}|Windows Defender\nproduit|lu\n")
AUTRE = "produit|266240|{8A1F4D2C-0000-0000-0000-000000000000}|Exemple Antivirus\nproduit|lu\n"
LUES = ([("Path", r"C:\Jeux\Mods", "dossier", True), ("Path", TEMP, "dossier", True),
         ("Path", r"D:\Projets", "chemin", False), ("Process", "ModOrganizer.exe", "programme", None),
         ("Extension", "exe", "extension", None)], False)


def texte(valeur):
    return valeur.replace("\u00a0", " ")


def remplacer(**lignes):
    """La réponse d'un PC sain, avec d'autres valeurs ; None retire la ligne."""
    sortie = SAIN
    for cle, valeur in lignes.items():
        sortie = re.sub(rf"(?m)^{cle}\|.*\n", "", sortie)
        sortie += f"{cle}|{valeur}\n" if valeur is not None else ""
    return sortie


class Exclusions(unittest.TestCase):
    def verifier(self, genre, attendu, *valeurs):
        for valeur in valeurs:
            self.assertEqual(securite.motif(genre, valeur), attendu, valeur)

    def test_dossiers_temporaires(self):
        self.verifier("Path", "temp", TEMP, TEMP + "\\", TEMP + r"\x\a.exe", r"%TEMP%\x", r"C:\Temp\*",
                      r"%LocalAppData%\Temp", r"C:\Windows\Temp", r"\\?\C:\Windows\Temp", "c:/temp",
                      r"C:\Users\*\AppData\Local\Temp\*")
        self.verifier("Process", "temp", TEMP + r"\installe.exe")

    def test_disque_entier_ou_dossier_important(self):
        self.verifier("Path", "large", "C:", "C:\\", r"D:\*", r"C:\*.*", "*", "%SystemDrive%", r"C:\Users",
                      r"C:\Users\Camille", r"%UserProfile%\Downloads", r"C:\ProgramData", r"%AppData%",
                      r"C:\Program Files (x86)", r"%windir%\System32", r"C:\Windows\\",
                      r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\StartUp")

    def test_types_et_outils(self):
        self.verifier("Extension", "type", "exe", ".EXE", "*.dll", "ps1", "*")
        self.verifier("Process", "outil", "powershell.exe", r"C:\Windows\System32\cmd.exe", "MSHTA.EXE")
        self.verifier("Path", "outil", r"C:\Windows\System32\wscript.exe")

    def test_exclusions_courantes_sans_alerte(self):
        """Un jeu, un gestionnaire de mods ou un outil de développement en ajoute souvent."""
        self.verifier("Path", "", r"C:\Jeux\Mods\ModOrganizer", r"C:\Program Files\Exemple", r"D:\Steam",
                      r"C:\Users\Camille\source\repos", r"C:\Templates", r"C:\Jeux\Temp\cache",
                      r"%windir%\SoftwareDistribution\Datastore\*\tmp.edb", r"\\serveur\partage")
        self.verifier("Process", "", "ModOrganizer.exe", r"C:\Jeux\jeu.exe")
        self.verifier("Extension", "", "vhdx", ".log")
        self.verifier("IpAddress", "", "192.168.1.5")

    def test_lecture(self):
        def lire(*lignes):
            return securite.exclusions({"exclusion": list(lignes)})

        self.assertEqual(lire("lu|"), ([], False))
        self.assertIsNone(lire())  # Defender n'a pas répondu : jamais « aucune »
        self.assertIsNone(lire(r"Path|C:\a"))
        self.assertEqual(lire(r"Path|C:\a|b", r"Path|C:\a|b", "Process|a.exe", "lu|"),
                         ([("Path", r"C:\a|b"), ("Process", "a.exe")], False))
        self.assertEqual(lire("Path|N/A: Administrators are not allowed to view exclusions", "lu|"),
                         ([], True))

    def test_chemin_encore_present(self):
        cas = {"dossier": mock.Mock(st_mode=0o040755), "fichier": mock.Mock(st_mode=0o100644)}
        for sorte, trouve in cas.items():
            with mock.patch.object(securite.os, "lstat", return_value=trouve), \
                    mock.patch.object(securite.sys, "platform", "linux"):
                self.assertEqual(securite.etat_du_chemin(r"C:\a"), (sorte, True))
        for erreur, present in ((FileNotFoundError(), False), (PermissionError(), None)):
            with mock.patch.object(securite.os, "lstat", side_effect=erreur), \
                    mock.patch.object(securite.sys, "platform", "linux"):
                self.assertEqual(securite.etat_du_chemin(r"C:\a"), ("chemin", present))

    def test_aucun_autre_ordinateur_interroge(self):
        with mock.patch.object(securite.os, "lstat") as disque:
            for chemin in (r"\\serveur\partage", r"\\?\UNC\serveur\x", "//serveur/x", r"C:\a\*.tmp",
                           r"%temp%\a", "ModOrganizer.exe"):
                self.assertIsNone(securite.etat_du_chemin(chemin)[1], chemin)
            noyau = mock.Mock()
            noyau.kernel32.GetDriveTypeW.return_value = 4  # lecteur réseau
            with mock.patch.object(securite.sys, "platform", "win32"), \
                    mock.patch.object(securite.ctypes, "windll", noyau, create=True):
                self.assertEqual(securite.etat_du_chemin("Z:\\a\\"), ("dossier", None))
        disque.assert_not_called()


class Journal(unittest.TestCase):
    def examiner(self, sortie, langue="fr"):
        coeur = core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None, langue=langue)
        with mock.patch.object(coeur, "_executer", side_effect=lambda commande, *_, **__: (
                0, sortie if "Get-MpPreference" in commande[-1] else "os|Windows\n")):
            succes, message = coeur.system_info()
        self.assertTrue(succes)
        lignes = texte(message).split("\n")
        return coeur, lignes, lignes[lignes.index("▸ " + langues.t(langue, "si_securite")) + 1:]

    def test_tout_va_bien(self):
        coeur, lignes, details = self.examiner(SAIN)
        self.assertEqual((coeur.partiel, coeur.securite), (False, ()))
        self.assertEqual(lignes[0], "▸ Système")
        self.assertEqual(details, [
            "✅ Secure Boot           : activé",
            "✅ TPM                   : prêt (version 2.0)",
            "✅ Chiffrement du disque : C: chiffré (BitLocker)",
            "💡 Disque chiffré : gardez votre clé de récupération ailleurs que sur ce PC. Windows peut "
            "la demander après un changement dans le BIOS.",
            "✅ Isolation du noyau    : intégrité de la mémoire activée",
            "✅ Antivirus             : Microsoft Defender, protection en temps réel active",
            "✅ Exclusions Defender   : aucune"])

    def test_points_a_connaitre(self):
        """De simples informations : le résultat reste bon."""
        coeur, lignes, details = self.examiner(remplacer(
            boot="False", tpm="False False", disque="0 0 C:", noyau="0/0"))
        self.assertEqual((coeur.partiel, coeur.securite, lignes[0]), (False, (), "▸ Système"))
        self.assertEqual([l[0] for l in details], list("🔵💡🔵💡🔵💡🔵💡✅✅"))

    def test_rien_n_est_suppose(self):
        """Une valeur que Windows ne donne pas s'affiche « — », jamais « désactivé » ni « aucune »."""
        for sortie in ("", "n'importe quoi\nboot|\ntpm|\ndisque|\nnoyau|\ndefender|\n"):
            coeur, lignes, details = self.examiner(sortie)
            self.assertEqual((coeur.partiel, coeur.securite, len(details)), (False, (), 6))
            for ligne in details:
                self.assertRegex(ligne, r"^  \w.{22}: —$")

    def test_lecture_trop_longue(self):
        """La version de Windows et le matériel s'affichent quand même."""
        coeur = core.CoreMaintenance(langue="fr")
        with mock.patch.object(coeur, "_powershell", side_effect=erreurs.SansReponse(5)), \
                mock.patch.object(coeur, "_executer", return_value=(0, "os|Windows")), \
                mock.patch.object(erreurs, "noter"):
            succes, message = coeur.system_info()
        self.assertTrue(succes)
        self.assertIn(": Windows", message)

    def test_chiffrement(self):
        for valeur, attendu in (("0 1 C:", "C: chiffré, mais la protection est suspendue"),
                                ("0 2 C:", "C: chiffré en partie"), ("0  C:", "C: non protégé par BitLocker"),
                                ("2 1 C:", "—")):
            details = self.examiner(remplacer(disque=valeur))[2]
            self.assertRegex("\n".join(details), rf"Chiffrement du disque +: {re.escape(attendu)}\n")

    def test_isolation_demandee_mais_pas_en_service(self):
        details = self.examiner(remplacer(noyau="/2"))[2]
        debut = "🔵 Isolation du noyau    : intégrité de la mémoire "
        self.assertIn(debut + "activée, mais pas encore en service", details)
        self.assertIn(debut + "désactivée", self.examiner(remplacer(noyau="12/12"))[2])

    def test_autre_antivirus(self):
        """Les exclusions de Defender ne comptent pas quand il ne protège pas le PC."""
        sortie = remplacer(defender="False", exclusion=None, produit=None) + AUTRE
        for suite in ("", f"exclusion|Path|{TEMP}\nexclusion|lu|\n"):
            coeur, _, details = self.examiner(sortie + suite)
            self.assertEqual((coeur.partiel, coeur.securite), (False, ()))
            self.assertIn("✅ Antivirus             : Exemple Antivirus, actif d'après Windows", details)
            self.assertIn("🔵 Exclusions Defender   : sans effet, Microsoft Defender n'est pas l'antivirus actif",
                          details)

    def test_aucun_antivirus(self):
        expire = AUTRE.replace("266240", "274432")  # 0x3000 : expiré
        for sortie, attendu in (
                (remplacer(defender="False"), "aucun actif, protection de Microsoft Defender désactivée"),
                (remplacer(defender=None, produit=None) + expire, "aucun actif d'après Windows")):
            coeur, lignes, details = self.examiner(sortie)
            self.assertEqual((coeur.partiel, coeur.securite), (True, ("antivirus",)))
            self.assertEqual(lignes[0], "1 point de sécurité est à vérifier")
            self.assertIn("🟠 Antivirus             : " + attendu, details)

    def test_nom_d_antivirus_piege(self):
        """Écrit par un autre programme : il ne peut ni ajouter une ligne, ni se lire à l'envers."""
        sortie = remplacer(defender="False", produit=None) + AUTRE.replace("Exemple", "\u202eA|<b>")
        self.assertIn("✅ Antivirus             : \ufffdA|<b> Antivirus, actif d'après Windows",
                      self.examiner(sortie)[2])

    def test_exclusions(self):
        for valeurs, fin, points, partiel in (
                ([r"Path|C:\Jeux"], "🔵 Exclusions Defender   : 1", ("exclusions",), False),
                ([r"Path|C:\Jeux", "Path|" + TEMP], "🟠 Exclusions Defender   : 2, dont 1 à vérifier",
                 ("exclusions",), True),
                (["Path|N/A: Administrators are not allowed to view exclusions"],
                 "🟠 Exclusions Defender   : cachées par un réglage", ("exclusions",), True)):
            sortie = "".join(f"exclusion|{v}\n" for v in valeurs) + SAIN
            coeur, _, details = self.examiner(sortie)
            self.assertEqual((coeur.partiel, coeur.securite), (partiel, points))
            self.assertEqual(details[-2], fin)
            self.assertTrue(details[-1].startswith("💡"))
            # le journal peut être partagé : aucun chemin, qui contient souvent un nom de compte
            self.assertNotRegex("".join(details), r"Camille|Jeux")

    def test_deux_points(self):
        sortie = f"exclusion|Path|{TEMP}\n" + remplacer(defender="False")
        coeur, lignes, _ = self.examiner(sortie)
        self.assertEqual(coeur.securite, ("antivirus", "exclusions"))
        self.assertEqual(lignes[0], "2 points de sécurité sont à vérifier")

    def test_toutes_les_langues(self):
        """Les deux-points restent alignés, et un conseil n'est pas pris pour une valeur."""
        cas = [SAIN, f"exclusion|Path|{TEMP}\n" + remplacer(
            boot="absent", tpm="True False", disque="0 1 C:", noyau="/2", defender="False")]
        cas += [remplacer(boot="False", disque=f"0 {n} C:", noyau="0/0", tpm="False False")
                for n in (0, 2, "")]
        cas.append("exclusion|Path|N/A: x\n" + SAIN)
        cas.append(remplacer(defender="False", produit=None) + AUTRE)
        for langue in LANGUES:
            for sortie in cas:
                _, _, details = self.examiner(sortie, langue)
                self.assertNotIn("{", "".join(details), langue)
                for ligne in details:
                    self.assertEqual(bool(main.LIBELLE.match(ligne)), not ligne.startswith("💡"),
                                     (langue, ligne))

    def test_script(self):
        """Lecture seule, et les exclusions d'abord : une sortie trop longue perd son début."""
        for script in (securite.SCRIPT, securite.EXCLUSIONS):
            self.assertNotRegex(script, r"(?i)\b(Set|Add|Remove|Enable|Disable|New|Clear|Start|Stop)-")
        self.assertLess(securite.SCRIPT.index("MpPreference"), securite.SCRIPT.index("SecureBoot"))


class Fenetre(unittest.TestCase):
    def ouvrir(self, lues=LUES, langue="fr"):
        parent = QWidget()
        self.addCleanup(parent.deleteLater)
        with mock.patch.object(securite.Lecture, "start"):
            dialogue = securite.FenetreExclusions(parent, langue)
        dialogue.remplir(lues)
        return dialogue

    def lignes(self, dialogue):
        return [[texte(dialogue.arbre.topLevelItem(i).text(c)) for c in range(3)]
                for i in range(dialogue.arbre.topLevelItemCount())]

    def test_a_verifier_d_abord(self):
        dialogue = self.ouvrir()
        self.assertEqual(self.lignes(dialogue), [
            ["⚠️ " + TEMP, "Dossier", "Oui"], ["⚠️ exe", "Type de fichier", "—"],
            [r"C:\Jeux\Mods", "Dossier", "Oui"], [r"D:\Projets", "Fichier ou dossier", "Non"],
            ["ModOrganizer.exe", "Programme", "—"]])
        avis = dialogue.consigne.text().split("\n")
        self.assertEqual(len(avis), 2)
        self.assertTrue(texte(avis[0]).startswith("⚠️ Un dossier temporaire est exclu"))
        self.assertEqual(dialogue.consigne.objectName(), "consigne")
        self.assertIn(dialogue.boutons["sec_ouvrir_exclusions"].text(), dialogue.info.text())

    def test_sans_alerte(self):
        for lues, vide, alerte in ((([LUES[0][0]], False), False, ""), (([], False), True, ""),
                                   (([], True), False, "cache les exclusions"),
                                   (None, False, "n'a pas donné la liste")):
            dialogue = self.ouvrir(lues)
            self.assertEqual("aucune exclusion" in dialogue.info.text(), vide)
            self.assertEqual(dialogue.consigne.isHidden(), not alerte)
            self.assertIn(alerte, dialogue.consigne.text())

    def test_tres_longue_liste(self):
        lues = [("Path", rf"D:\a{i}", "dossier", True) for i in range(3000)] + [LUES[0][1]]
        dialogue = self.ouvrir((lues, False))
        self.assertEqual(dialogue.arbre.topLevelItemCount(), securite.MONTREES)
        self.assertIn("Temp", self.lignes(dialogue)[0][0])
        self.assertIn("1 000 premières lignes sur 3 001", texte(dialogue.info.text()))

    def test_texte_d_un_autre_programme(self):
        dialogue = self.ouvrir(([("Path", "D:\\<b>\u202exe", "chemin", None)], False))
        self.assertEqual(self.lignes(dialogue)[0][0], "D:\\<b>\ufffdxe")
        self.assertNotIn("<b>", dialogue.arbre.topLevelItem(0).toolTip(0))

    def test_entree_ferme_sans_rien_ouvrir(self):
        dialogue = self.ouvrir()
        with mock.patch.object(maj, "ouvrir") as page:
            dialogue.show()
            QTest.keyClick(dialogue, Qt.Key_Return)
            self.assertFalse(dialogue.isVisible())
            page.assert_not_called()
            dialogue.boutons["sec_ouvrir_exclusions"].click()
        page.assert_called_once_with("windowsdefender://exclusions/")

    def test_boutons_et_taille_dans_toutes_les_langues(self):
        tout = LUES[0] + [("Path", "C:\\", "dossier", True), ("Process", "cmd.exe", "programme", None)]
        for langue in LANGUES:
            dialogue = self.ouvrir((tout, True), langue)
            self.assertEqual(len(dialogue.consigne.text().split("\n")), 5)
            dialogue.setLayoutDirection(Qt.LeftToRight)
            dialogue.show()
            ouvrir, actualiser, fermer = dialogue.boutons.values()
            self.assertEqual(ouvrir.width(), ouvrir.sizeHint().width())
            self.assertLess(ouvrir.x(), 20)
            self.assertGreater(actualiser.x() - ouvrir.geometry().right(), 50, langue)
            self.assertTrue(fermer.isDefault())
            self.assertEqual(dialogue.height(), 460, langue)
            dialogue.close()

    def test_lecture_dans_un_fil(self):
        parent = QWidget()
        self.addCleanup(parent.deleteLater)
        for reponse, lignes in (((0, "exclusion|Extension|exe\nexclusion|lu|"), 1), (OSError(), 0)):
            with mock.patch.object(core.CoreMaintenance, "_executer", side_effect=[reponse]), \
                    mock.patch.object(erreurs, "noter"):
                dialogue = securite.FenetreExclusions(parent, "fr")
                self.assertFalse(dialogue.boutons["actualiser"].isEnabled())
                dialogue.lecture.wait()
                application.processEvents()
            self.assertEqual(dialogue.arbre.topLevelItemCount(), lignes)
            self.assertTrue(dialogue.boutons["actualiser"].isEnabled())
            dialogue.reject()


class BoutonsSousLeJournal(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        reglages = QSettings(os.path.join(dossier.name, "r.ini"), QSettings.IniFormat)
        reglages.setValue("langue", "fr")
        for remplacement in (mock.patch.object(main, "preferences", lambda: reglages),
                             mock.patch.object(main.mensuelle, "planifiee", return_value=False)):
            remplacement.start()
            self.addCleanup(remplacement.stop)
        self.fenetre = main.MainWindow()
        self.addCleanup(self.fenetre.deleteLater)
        self.addCleanup(self.fenetre.verification.wait)
        self.fenetre.action_notif.setChecked(False)
        self.boutons = self.fenetre.bouton_antivirus, self.fenetre.bouton_exclusions

    def finir(self, points, cle="info"):
        self.fenetre.worker = main.Worker([cle], "fr")
        self.fenetre.worker.securite = points
        self.fenetre.debut, self.fenetre.lus = main.time.monotonic(), None
        self.fenetre.afficher_bilan([])
        if self.fenetre.verifier_securite.isHidden():
            return []
        return [b.objectName() for b in self.boutons if not b.isHidden()]

    def test_seulement_s_il_y_a_quelque_chose_a_voir(self):
        self.assertTrue(self.fenetre.verifier_securite.isHidden())
        self.assertEqual(self.finir(()), [])
        self.assertEqual(self.finir(("antivirus", "exclusions")), ["principal", ""])
        self.assertEqual(self.finir(None, "disks"), ["principal", ""])  # autre opération
        self.assertEqual(self.finir(("exclusions",)), ["principal"])
        self.assertTrue(self.boutons[0].isHidden())
        self.assertEqual(self.finir(()), [])  # corrigé depuis
        self.assertTrue(self.fenetre.verifier_reglages.isHidden())  # ceux du réseau n'y sont pas mêlés

    def test_transmis_seul_ou_avec_d_autres_lectures(self):
        def etape(coeur):
            coeur.securite = ("exclusions",)
            return True, ""

        with mock.patch.object(core.CoreMaintenance, "system_info", etape), \
                mock.patch.object(core.CoreMaintenance, "network_test", lambda _: (True, "")):
            for cles in (["info"], ["info", "net"]):
                travail = main.Worker(cles, "fr")
                travail.run()
                self.assertEqual(travail.securite, ("exclusions",), cles)

    def test_ouverture(self):
        with mock.patch.object(maj, "ouvrir") as page:
            self.boutons[0].click()
        page.assert_called_once_with("windowsdefender://threatsettings/")
        with mock.patch.object(securite.Lecture, "start"), \
                mock.patch.object(QDialog, "exec_") as ouverte:
            self.boutons[1].click()
        ouverte.assert_called_once_with()

    def test_les_deux_boutons_tiennent_dans_toutes_les_langues(self):
        police = application.font()
        self.addCleanup(application.setFont, police)
        application.setFont(QFont(police.family(), 8))  # la taille de Windows
        for langue in LANGUES:
            self.fenetre.langue = langue
            self.fenetre.traduire()
            self.fenetre.montrer_securite(("antivirus", "exclusions"))
            self.assertLess(self.fenetre.verifier_securite.minimumSizeHint().width(), 680, langue)


if __name__ == "__main__":
    unittest.main()
