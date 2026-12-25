"""Tests des suppressions, sur des dossiers temporaires et un registre simulé."""
import hashlib
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core
import orphelins

ANCIEN = time.time() - 3 * 86400


def creer(*parties, ancien=False):
    chemin = os.path.join(*parties)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w") as f:
        f.write("contenu")
    if ancien:
        os.utime(chemin, (ANCIEN, ANCIEN))
    return chemin


def lier(cible, lien):
    """Jonction sous Windows, lien symbolique ailleurs."""
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(cible, lien)
    else:
        os.symlink(cible, lien)


class Base(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.dossier = os.path.realpath(temporaire.name)
        self.coeur = core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None,
                                          langue="fr")


class GrosFichiers(Base):
    def test_seuls_les_fichiers_choisis(self):
        choisi = creer(self.dossier, "choisi.bin")
        autre = creer(self.dossier, "autre.bin")
        self.coeur.selection = ([choisi], False, [(7, choisi), (7, autre)])
        self.assertTrue(self.coeur.delete_files()[0])
        self.assertFalse(os.path.exists(choisi))
        self.assertTrue(os.path.exists(autre))

    def test_corbeille_sans_suppression_definitive(self):
        fichier = creer(self.dossier, "a.bin")
        self.coeur.selection = ([fichier], True, [(7, fichier)])
        with mock.patch.object(core, "vers_corbeille") as corbeille, \
                mock.patch.object(core.os, "remove") as suppression:
            self.coeur.delete_files()
        corbeille.assert_called_once_with(fichier)
        suppression.assert_not_called()

    def test_fichier_protege_conserve(self):
        fichier = creer(self.dossier, "a.bin")
        self.coeur.selection = ([fichier], False, [(7, fichier)])
        with mock.patch.object(core, "supprimable", return_value=False):
            self.assertFalse(self.coeur.delete_files()[0])
        self.assertTrue(os.path.exists(fichier))


class Nettoyage(Base):
    def test_recents_et_fichiers_hors_dossier_epargnes(self):
        temp = os.path.join(self.dossier, "temp")
        ancien = creer(temp, "ancien.tmp", ancien=True)
        recent = creer(temp, "recent.tmp")
        dehors = creer(self.dossier, "documents", "important.txt", ancien=True)
        lier(os.path.dirname(dehors), os.path.join(temp, "raccourci"))
        compte = {"supprimes": 0, "ignores": 0, "octets": 0}
        self.coeur._vider(temp, time.time() - 86400, compte)
        self.assertFalse(os.path.exists(ancien))
        self.assertTrue(os.path.exists(recent))
        self.assertTrue(os.path.exists(dehors))
        self.assertEqual(compte["supprimes"], 1)

    def test_categorie_non_cochee_intacte(self):
        coche = creer(self.dossier, "temp", "a.tmp", ancien=True)
        non_coche = creer(self.dossier, "edge", "b.tmp", ancien=True)
        dossiers = {"temp": ([os.path.dirname(coche)], 24),
                    "edge": ([os.path.dirname(non_coche)], 0)}
        self.coeur.selection = ["temp"]
        with mock.patch.object(self.coeur, "_dossiers_nettoyage", return_value=dossiers), \
                mock.patch.object(self.coeur, "_blocage", return_value=""):
            self.coeur.purge_caches()
        self.assertFalse(os.path.exists(coche))
        self.assertTrue(os.path.exists(non_coche))


class Services(Base):
    def test_service_non_relance_signale(self):
        def commande(*args):
            if args[:2] == ("sc", "query"):
                etat = "STOPPED" if arretes else "RUNNING"
                return 0, etat
            if args[:2] == ("net", "stop"):
                arretes.append(args[2])
                return 0, ""
            return 2, ""  # « net start » refusé

        arretes = []
        self.coeur.partiel = False
        self.coeur.selection = ["wu"]
        with mock.patch.object(self.coeur, "_dossiers_nettoyage", return_value={"wu": ([], 0)}), \
                mock.patch.object(self.coeur, "_blocage", return_value=""), \
                mock.patch.object(self.coeur, "_service", side_effect=commande):
            message = self.coeur.purge_caches()[1]
        self.assertTrue(self.coeur.partiel)
        self.assertIn("wuauserv", message)


def entree(nom):
    return {"ruche": "HKCU", "chemin": "Test\\Run", "valeur": nom, "nom": nom}


class Registre(Base):
    def test_seule_l_entree_choisie(self):
        with mock.patch.object(orphelins, "detecter", return_value=[entree("a"), entree("b")]), \
                mock.patch.object(orphelins, "sauvegarder", return_value="s.reg"), \
                mock.patch.object(orphelins, "cle"), \
                mock.patch.object(orphelins, "winreg", create=True) as registre:
            faites = orphelins.supprimer([entree("b")])[0]
        self.assertEqual([e["nom"] for e in faites], ["b"])
        self.assertEqual(registre.DeleteValue.call_count, 1)

    def test_rien_sans_sauvegarde(self):
        with mock.patch.object(orphelins, "detecter", return_value=[entree("a")]), \
                mock.patch.object(orphelins, "sauvegarder", side_effect=OSError), \
                mock.patch.object(orphelins, "winreg", create=True) as registre:
            with self.assertRaises(OSError):
                orphelins.supprimer([entree("a")])
        registre.DeleteValue.assert_not_called()

    def test_sauvegarde_modifiee_refusee(self):
        octets = b"[]"
        with open(os.path.join(self.dossier, "s.json"), "wb") as f:
            f.write(octets + b" ")  # modifiée après coup
        empreintes = {"s": hashlib.sha256(octets).hexdigest()}
        with mock.patch.object(orphelins, "DOSSIER", self.dossier), \
                mock.patch.object(orphelins, "valeurs", return_value=empreintes), \
                mock.patch.object(orphelins, "ecrire") as ecriture:
            with self.assertRaises(ValueError):
                orphelins.restaurer("s")
        ecriture.assert_not_called()


if __name__ == "__main__":
    unittest.main()
