"""Fichier « hosts » et proxy : lecture, tri des sites, résultat dans le journal, fenêtre et boutons."""
import os
import sys
import tempfile
import unittest
from unittest import mock

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QDialog, QWidget

import core
import langues
import main
import menage  # détruit les fenêtres après chaque test
import redirections

application = QApplication.instance() or QApplication([])
LANGUES = ("fr", "en", *langues.AUTRES)
SUSPECT = [("bloque", "pub.example", "0.0.0.0"), ("redirige", "www.ma-banque.example", "203.0.113.24"),
           ("securite", "www.avast.com", "127.0.0.1"), ("local", "localhost", "127.0.0.1")]


def texte(valeur):
    return valeur.replace("\u00a0", " ")


class FichierHosts(unittest.TestCase):
    def genres(self, contenu):
        return {site: genre for genre, site, _ in redirections.analyser_hosts(contenu)}

    def test_fichier_d_origine_et_docker(self):
        self.assertEqual(redirections.analyser_hosts(
            b"# Copyright (c) 1993-2009 Microsoft Corp.\r\n#\t127.0.0.1       localhost\r\n"), [])
        genres = self.genres(b"127.0.0.1 localhost\n::1 localhost\n192.168.1.20 host.docker.internal\n"
                             b"127.0.0.1 kubernetes.docker.internal\n192.168.1.5 nas\n"
                             b"255.255.255.255 broadcasthost\n0.0.0.0 0.0.0.0\n")
        self.assertEqual(set(genres.values()), {"local"})
        self.assertNotIn("0.0.0.0", genres)

    def test_site_redirige_ou_bloque(self):
        genres = self.genres(b"203.0.113.24 www.Banque.example. autre.example # note\n"
                             b"0.0.0.0 pub.example\n::1 pub6.example\n192.168.1.9 site.example\n"
                             b"203.0.113.24 localhost\n")
        self.assertEqual(genres, {
            "www.banque.example": "redirige", "autre.example": "redirige", "pub.example": "bloque",
            "pub6.example": "bloque", "site.example": "redirige", "localhost": "redirige"})

    def test_antivirus_et_windows_update(self):
        for site in ("www.avast.com", "kaspersky.com", "update.eset.com", "liveupdate.symantec.com",
                     "downloads.sophos.com", "windowsupdate.com", "fe2.update.microsoft.com",
                     "wdcp.microsoft.com"):
            self.assertEqual(self.genres(f"127.0.0.1 {site}".encode())[site], "securite", site)
        # bloquées par les listes anti-publicité courantes : rien d'inquiétant
        for site in ("stats.avast.com", "analytics.ff.avast.com", "metrics.bitdefender.com",
                     "telemetry.malwarebytes.com", "om.symantec.com", "pswindowsupdate.com",
                     "get-avast.com", "vortex.data.microsoft.com"):
            self.assertEqual(self.genres(f"0.0.0.0 {site}".encode())[site], "bloque", site)

    def test_ecritures_detournees(self):
        """Windows comprend ces formes : elles ne doivent pas cacher une redirection."""
        for adresse in (b"0xCB007118", b"3405803800", b"0313.0.0161.030", b"::ffff:203.0.113.24"):
            self.assertEqual(redirections.analyser_hosts(adresse + b"\tsite.example"),
                             [("redirige", "site.example", "203.0.113.24")], adresse)
        ligne = "203.0.113.24 site.example\r\n"
        for contenu in (ligne.encode("utf-8-sig"), ligne.encode("utf-16"),
                        b"\r\n" * 5000 + b" " * 5000 + ligne.encode()):
            self.assertEqual(len(redirections.analyser_hosts(contenu)), 1)

    def test_lignes_sans_effet(self):
        for contenu in (b"", b"203.0.113.24", b"texte site.example", b"203.0.113.24 # site.example",
                        b"203.0.113.24 " + b"a" * 300 + b".example", b"\xff\xfe\x00\xd8 \x80"):
            self.assertEqual(redirections.analyser_hosts(contenu), [], contenu[:30])

    def test_un_site_compte_une_fois(self):
        entrees = redirections.analyser_hosts(b"203.0.113.24 a.example a.example\n2001:db8::1 a.example")
        self.assertEqual(len(entrees), 2)
        self.assertEqual(redirections.compter(entrees, "redirige"), 1)

    def lire(self, contenu=None, maximum=1000):
        with tempfile.TemporaryDirectory() as dossier, \
                mock.patch.object(redirections, "dossier_hosts", return_value=dossier), \
                mock.patch.object(redirections.erreurs, "noter"), \
                mock.patch.object(redirections, "TAILLE_MAX", maximum):
            if contenu is not None:
                with open(os.path.join(dossier, "hosts"), "wb") as f:
                    f.write(contenu)
            return redirections.lire_hosts()

    def test_fichier_absent_trop_gros_ou_refuse(self):
        self.assertEqual(self.lire(), ([], True))  # Windows s'en passe
        entrees, complet = self.lire(b"203.0.113.24 a.example\n" + b"#" * 50, maximum=40)
        self.assertEqual((len(entrees), complet), (1, False))
        with mock.patch("builtins.open", side_effect=PermissionError):
            self.assertEqual(self.lire(), ([], False))

    def test_emplacement_demande_a_windows(self):
        with mock.patch.object(redirections.systeme, "dossier_systeme", return_value="SYS"), \
                mock.patch.dict(os.environ, {"SystemRoot": "AILLEURS"}):
            self.assertEqual(redirections.dossier_hosts(), os.path.join("SYS", "drivers", "etc"))


class Proxy(unittest.TestCase):
    def test_serveurs(self):
        for reglage, attendu in (
                ("127.0.0.1:8080", [("127.0.0.1", "8080")]),
                ("http=127.0.0.1:8080;https=127.0.0.1:8080", [("127.0.0.1", "8080")]),
                ("http=a:1;socks=[::1]:9", [("a", "1"), ("[::1]", "9")]),
                ("http://proxy.example:80/", [("proxy.example", "80")]),
                ("proxy.example", [("proxy.example", "")]), (";", [])):
            self.assertEqual(redirections.serveurs_proxy(reglage), attendu, reglage)

    def test_aucun_secret_dans_le_journal(self):
        self.assertEqual(redirections.serveurs_proxy("jo:secret@p.example:3"), [("p.example", "3")])
        for adresse, attendu in (("http://jo:secret@wpad.example/p.pac?cle=secret", "wpad.example"),
                                 ("file://C:/Users/Jo/p.pac", "p.pac"),
                                 (r"C:\Users\Jo\p.pac", "p.pac"), ("http://[abime", "[abime")):
            self.assertEqual(redirections.origine_script(adresse), attendu)

    def test_texte_piege(self):
        """Un autre programme a écrit ce réglage : il ne peut pas imiter une ligne du journal."""
        with mock.patch.object(redirections, "lire_hosts", return_value=([], True)), \
                mock.patch.object(redirections, "lire_proxy",
                                  return_value=("a\n✅\u202e" + "x" * 500, "http://b\n✅/")):
            lignes, _ = redirections.examiner("fr")
        self.assertFalse(any("\n" in l or "\u202e" in l or len(l) > 200 for l in lignes), lignes)
        self.assertEqual(sum(l.startswith("✅") for l in lignes), 1)  # le fichier « hosts »

    @unittest.skipUnless(sys.platform == "win32", "réglage de Windows")
    def test_vraie_lecture(self):
        with mock.patch.object(redirections.erreurs, "noter") as note:
            lu = redirections.lire_proxy()
        note.assert_not_called()
        self.assertEqual([type(v) for v in lu], [str, str])

    @unittest.skipUnless(sys.platform == "win32", "réglage de Windows")
    def test_vrai_fichier_hosts(self):
        self.assertTrue(os.path.isdir(redirections.dossier_hosts()))
        self.assertTrue(redirections.lire_hosts()[1])


class ResultatDuDiagnostic(unittest.TestCase):
    def diagnostiquer(self, entrees=(), proxy=("", ""), complet=True, langue="fr", dns=1, internet=4):
        coeur = core.CoreMaintenance(log=lambda _: None, langue=langue)
        sortie = f"gw|192.168.1.1|4|3\nnet|1.1.1.1|{internet}|12\ndns|www.microsoft.com|{dns}|20"
        coeur._executer = lambda *_, **__: (0, sortie)
        with mock.patch.object(redirections, "lire_hosts", return_value=(list(entrees), complet)), \
                mock.patch.object(redirections, "lire_proxy", return_value=proxy):
            succes, message = coeur.network_test()
        return coeur, succes, texte(message).split("\n")

    def test_tout_va_bien(self):
        coeur, succes, lignes = self.diagnostiquer()
        self.assertEqual((succes, coeur.partiel, coeur.a_voir), (True, False, ()))
        self.assertEqual(lignes[0], "Connexion fonctionnelle")
        self.assertEqual(lignes[-2:], ["✅ Fichier « hosts » : aucun site redirigé", "✅ Proxy : aucun"])

    def test_anti_publicite_simple_information(self):
        entrees = [("bloque", f"pub{i}.example", "0.0.0.0") for i in range(1200)]
        coeur, succes, lignes = self.diagnostiquer(entrees)
        self.assertEqual((succes, coeur.partiel, coeur.a_voir), (True, False, ()))
        self.assertIn("🔵 Fichier « hosts » : 1 200 sites bloqués, souvent par un logiciel "
                      "anti-publicité", lignes)
        self.assertNotIn("💡", "".join(lignes))

    def test_deux_reglages_a_verifier(self):
        coeur, succes, lignes = self.diagnostiquer(SUSPECT, ("http=127.0.0.1:8080", ""))
        self.assertEqual((succes, coeur.partiel, coeur.a_voir), (True, True, ("hosts", "proxy")))
        self.assertEqual(lignes[0], "Connexion fonctionnelle, mais 2 réglages sont à vérifier")
        for attendue in ("🟠 Fichier « hosts » : 1 site redirigé vers une autre adresse",
                         "🟠 Fichier « hosts » : 1 site d'antivirus ou de Windows Update bloqué",
                         "🔵 Fichier « hosts » : 1 site bloqué, souvent par un logiciel anti-publicité",
                         "🟠 Proxy : activé (127.0.0.1, port 8080)", "▸ Ce que cela veut dire"):
            self.assertIn(attendue, lignes)
        # aucun nom de site : le journal peut être partagé
        self.assertNotIn("banque", "".join(lignes))

    def test_un_seul_reglage(self):
        for cas, attendu in (({"entrees": SUSPECT[1:2]}, ("hosts",)),
                             ({"entrees": SUSPECT[2:3]}, ("hosts",)),
                             ({"complet": False}, ("hosts",)),
                             ({"proxy": ("", "http://wpad.example/p.pac")}, ("proxy",))):
            coeur, _, lignes = self.diagnostiquer(**cas)
            self.assertEqual(coeur.a_voir, attendu)
            self.assertEqual(lignes[0], "Connexion fonctionnelle, mais 1 réglage est à vérifier")
            self.assertTrue(lignes[-1].startswith("💡"))
        self.assertIn("🟠 Proxy : réglé par un script automatique (wpad.example)", lignes)

    def test_reglage_du_proxy_illisible(self):
        """Ni « aucun », ce qui serait supposé, ni un problème."""
        coeur, _, lignes = self.diagnostiquer(proxy=None)
        self.assertEqual((coeur.partiel, coeur.a_voir), (False, ()))
        self.assertEqual(lignes[-1], "🔵 Proxy : Windows n'a pas donné ce réglage")

    def test_une_panne_reste_une_panne(self):
        coeur, succes, lignes = self.diagnostiquer(SUSPECT, dns=0, internet=0)
        self.assertEqual((succes, coeur.partiel, coeur.a_voir), (False, False, ("hosts",)))
        self.assertTrue(lignes[0].startswith("La box répond, mais pas Internet"))

    def test_toutes_les_langues(self):
        for langue in LANGUES:
            _, _, lignes = self.diagnostiquer(SUSPECT * 2, ("a:1", "http://b/"), langue=langue)
            self.assertEqual(len(lignes), 14, langue)
            self.assertNotIn("{", "".join(lignes), langue)


class Fenetre(unittest.TestCase):
    def ouvrir(self, entrees=(), complet=True, langue="fr"):
        parent = QWidget()
        self.addCleanup(parent.deleteLater)
        with mock.patch.object(redirections.Lecture, "start"):
            dialogue = redirections.FenetreHosts(parent, langue)
        dialogue.remplir(list(entrees), complet)
        return dialogue

    def lignes(self, dialogue):
        return [[texte(dialogue.arbre.topLevelItem(i).text(c)) for c in range(3)]
                for i in range(dialogue.arbre.topLevelItemCount())]

    def test_les_plus_importants_d_abord(self):
        dialogue = self.ouvrir(SUSPECT)
        self.assertEqual(self.lignes(dialogue), [
            ["⚠️ www.ma-banque.example", "203.0.113.24", "Redirigé vers une autre adresse"],
            ["⚠️ www.avast.com", "127.0.0.1", "Bloqué : antivirus ou Windows Update"],
            ["localhost", "127.0.0.1", "Nom interne à ce PC ou à votre réseau"],
            ["pub.example", "0.0.0.0", "Bloqué : le site ne s'ouvre pas"]])
        avis = dialogue.consigne.text().split("\n")
        self.assertEqual([a[:2] for a in avis], ["⚠️", "⚠️"])
        self.assertFalse(dialogue.consigne.isHidden())
        self.assertEqual(dialogue.consigne.objectName(), "consigne")

    def test_sans_alerte(self):
        for entrees, vide in ((SUSPECT[:1], False), ((), True)):
            dialogue = self.ouvrir(entrees)
            self.assertTrue(dialogue.consigne.isHidden())
            self.assertEqual("Il est vide" in dialogue.info.text(), vide)
        dialogue = self.ouvrir(complet=False)
        self.assertNotIn("Il est vide", dialogue.info.text())
        self.assertIn("pas pu être lu", dialogue.consigne.text())

    def test_tres_longue_liste(self):
        entrees = [("bloque", f"pub{i}.example", "0.0.0.0") for i in range(3000)] + SUSPECT[1:2]
        dialogue = self.ouvrir(entrees)
        self.assertEqual(dialogue.arbre.topLevelItemCount(), redirections.MONTRES)
        self.assertIn("banque", self.lignes(dialogue)[0][0])
        self.assertIn("1 000 premières lignes sur 3 001", texte(dialogue.info.text()))

    def test_entree_ferme_sans_rien_ouvrir(self):
        dialogue = self.ouvrir(SUSPECT)
        with mock.patch.object(redirections, "montrer_dans_explorateur") as dossier:
            dialogue.show()
            QTest.keyClick(dialogue, Qt.Key_Return)
            self.assertFalse(dialogue.isVisible())
            dossier.assert_not_called()
            dialogue.boutons["ouvrir_dossier"].click()
        dossier.assert_called_once_with(os.path.join(redirections.dossier_hosts(), "hosts"))

    def test_boutons_et_taille_dans_toutes_les_langues(self):
        for langue in LANGUES:
            dialogue = self.ouvrir(SUSPECT, langue=langue)
            dialogue.setLayoutDirection(Qt.LeftToRight)
            dialogue.show()
            dossier, actualiser, fermer = dialogue.boutons.values()
            self.assertEqual(dossier.width(), dossier.sizeHint().width())
            self.assertLess(dossier.x(), 20)
            self.assertGreater(actualiser.x() - dossier.geometry().right(), 50, langue)
            self.assertTrue(fermer.isDefault())
            self.assertEqual(dialogue.height(), 460, langue)
            dialogue.close()

    def test_lecture_dans_un_fil(self):
        parent = QWidget()
        self.addCleanup(parent.deleteLater)
        with mock.patch.object(redirections, "lire_hosts", return_value=(SUSPECT, True)):
            dialogue = redirections.FenetreHosts(parent, "fr")
            self.assertFalse(dialogue.boutons["actualiser"].isEnabled())
            dialogue.lecture.wait()
            application.processEvents()
        self.assertEqual(dialogue.arbre.topLevelItemCount(), len(SUSPECT))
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
        self.boutons = self.fenetre.bouton_hosts, self.fenetre.bouton_proxy

    def finir(self, a_voir, cle="net"):
        self.fenetre.worker = main.Worker([cle], "fr")
        self.fenetre.worker.a_voir = a_voir
        self.fenetre.debut, self.fenetre.lus = main.time.monotonic(), None
        self.fenetre.afficher_bilan([])
        if self.fenetre.verifier_reglages.isHidden():
            return []
        return [b.objectName() for b in self.boutons if not b.isHidden()]

    def test_seulement_s_il_y_a_quelque_chose_a_verifier(self):
        self.assertTrue(self.fenetre.verifier_reglages.isHidden())
        self.assertEqual(self.finir(()), [])
        self.assertEqual(self.finir(("hosts", "proxy")), ["principal", ""])
        self.assertEqual(self.finir(None, "disks"), ["principal", ""])  # autre opération
        self.assertEqual(self.finir(("proxy",)), ["principal"])
        self.assertTrue(self.boutons[0].isHidden())
        self.assertEqual(self.finir(()), [])  # corrigé depuis

    def test_transmis_par_le_diagnostic(self):
        """Lancé seul, ou avec d'autres lectures pour le rapport."""
        def etape(coeur):
            coeur.reseau, coeur.a_voir = "", ("proxy",)
            return True, ""

        with mock.patch.object(core.CoreMaintenance, "network_test", etape), \
                mock.patch.object(core.CoreMaintenance, "system_info", lambda _: (True, "")):
            for cles in (["net"], ["info", "net"]):
                travail = main.Worker(cles, "fr")
                travail.run()
                self.assertEqual(travail.a_voir, ("proxy",), cles)

    def test_rien_ne_s_ouvre_sans_accord(self):
        for accord in (False, True):
            with mock.patch.object(main, "oui_non", return_value=accord) as question, \
                    mock.patch.object(main.maj, "ouvrir") as page:
                self.boutons[1].click()
            self.assertIn("ne change rien elle-même", question.call_args[1]["detail"])
            self.assertEqual(question.call_args[1]["non"], "annuler")
            self.assertEqual(page.call_count, accord)
        page.assert_called_once_with("ms-settings:network-proxy")

    def test_fenetre_du_fichier(self):
        with mock.patch.object(redirections.Lecture, "start"), \
                mock.patch.object(QDialog, "exec_") as ouverte:
            self.boutons[0].click()
        ouverte.assert_called_once_with()

    def test_les_deux_boutons_tiennent_dans_toutes_les_langues(self):
        for langue in LANGUES:
            self.fenetre.langue = langue
            self.fenetre.traduire()
            self.fenetre.montrer_a_voir(("hosts", "proxy"))
            self.assertLess(self.fenetre.verifier_reglages.minimumSizeHint().width(), 680, langue)


if __name__ == "__main__":
    unittest.main()
