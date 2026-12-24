"""Tests sans interface : python -m unittest discover -s tests"""
import json
import os
import struct
import sys
import unittest
from string import Formatter
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import codes_arret
import core
import extras
import langues
import maj
import orphelins
import reglages
import smart


class Versions(unittest.TestCase):
    def test_comparaison(self):
        self.assertGreater(maj.nombres("v1.24"), maj.nombres("1.9"))
        self.assertIsNone(maj.nombres("1.2; calc"))


class Winget(unittest.TestCase):
    def test_tableau(self):
        lignes = ["Nom        Id          Version  Disponible Source",
                  "-" * 48,
                  "7-Zip      7zip.7zip   23.01    24.00      winget"]
        self.assertEqual(core.lire_tableau_winget(lignes),
                         [("7-Zip", "7zip.7zip", "23.01", "24.00")])


class Protections(unittest.TestCase):
    def test_fichiers_systeme_jamais_supprimables(self):
        for chemin in (r"C:\Windows\System32\a.dll", r"C:\pagefile.sys",
                       r"C:\Program Files\app\a.exe"):
            self.assertFalse(core.supprimable(chemin), chemin)
        self.assertTrue(core.supprimable(r"D:\Videos\film.mkv"))

    def test_orphelins_prudents(self):
        with mock.patch.object(orphelins, "disque_fixe", return_value=True), \
                mock.patch.object(orphelins, "existe", return_value=False):
            self.assertIsNone(orphelins.introuvable(r"\\serveur\partage\a.exe"))
            self.assertIsNotNone(orphelins.introuvable(r'"D:\Jeux\a.exe" -x'))


class Disques(unittest.TestCase):
    def test_journal_nvme(self):
        page = bytearray(512)
        page[112] = 12   # démarrages
        page[144] = 3    # arrêts brutaux
        reponse = bytearray(48)
        struct.pack_into("<II", reponse, 24, 40, 512)
        valeurs = smart.decoder_nvme(bytes(reponse) + bytes(page))
        self.assertEqual((valeurs["demarrages"], valeurs["brutaux"]), (12, 3))


class CodesArret(unittest.TestCase):
    def test_lecture(self):
        self.assertEqual(codes_arret.extraire(1001, "0x00000116 (0x1, 0x2)"), 0x116)
        self.assertEqual(codes_arret.extraire(41, "292"), 0x124)
        self.assertIsNone(codes_arret.extraire(41, "0"))
        self.assertIsNone(codes_arret.extraire(1001, "autre chose"))


class Composants(unittest.TestCase):
    def commande(self, selection):
        coeur = core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None, langue="fr")
        coeur.selection = selection
        with mock.patch.object(coeur, "_executer", return_value=(0, "")) as executer, \
                mock.patch.object(core.shutil, "disk_usage", return_value=mock.Mock(free=0)):
            self.assertTrue(coeur.clean_components()[0])
        return executer.call_args[0][0]

    def test_resetbase_seulement_sur_demande(self):
        for selection in (None, {}, {"resetbase": False}, {"resetbase": "non"}):
            self.assertNotIn("/ResetBase", self.commande(selection))
        self.assertIn("/ResetBase", self.commande({"resetbase": True}))


class Reglages(unittest.TestCase):
    regles = reglages.regles(["clair", "cx"], ["dns"], ["grp_diag"])

    def fichier(self, valeurs):
        return json.dumps({"application": reglages.APPLICATION, "reglages": valeurs})

    def test_valeurs_inconnues_ou_invalides_ignorees(self):
        texte = self.fichier({"theme": "cx", "langue": "en", "maj_auto": "oui",
                              "taille_journal": "999", "perso/fond": "red; }", "etape/dns": "non"})
        self.assertEqual(reglages.lire(texte, self.regles), {"theme": "cx", "etape/dns": "non"})

    def test_autre_fichier_refuse(self):
        for texte in ("[]", "{}", "pas du json", self.fichier({}),
                      '{"application": "autre", "reglages": {"theme": "cx"}}'):
            with self.assertRaises(ValueError, msg=texte):
                reglages.lire(texte, self.regles)


class Lisezmoi(unittest.TestCase):
    def test_liens(self):
        self.assertEqual(extras.adresse_lien("../../releases/latest"), maj.PAGE_TELECHARGEMENT)
        self.assertEqual(extras.adresse_lien("LICENSE"), maj.PAGE + "/blob/main/LICENSE")
        for lien in ("file:///C:/Windows/notepad.exe", "http://exemple.com", "ms-settings:x"):
            self.assertIsNone(extras.adresse_lien(lien), lien)

    def test_captures_retirees(self):
        texte = "#### Screenshots\n\n![a](captures/a.png)\n\n![b](captures/b.png)\n\n#### Download\n"
        self.assertEqual(extras.sans_captures(texte), "#### Download\n")


class Traductions(unittest.TestCase):
    def test_nouveaux_textes_dans_toutes_les_langues(self):
        def champs(texte):
            return {c for _, c, _, _ in Formatter().parse(texte) if c}

        cles = ["op_winsxs", "aide_winsxs", "avis_winsxs", "resetbase", "avis_resetbase",
                "confirmer_resetbase", "winsxs_gain", "exporter", "importer",
                "export_ok", "import_confirmer", "import_ok", "import_erreur",
                "grav_2", "grav_3"]
        cles += [codes_arret.decrire(c)[1] for c in list(codes_arret.CODES) + [0xFFFF]]
        for cle in cles:
            attendus = champs(langues.TEXTES[cle][0])
            for code, textes in langues.AUTRES.items():
                self.assertIn(cle, textes, code)
                self.assertEqual(champs(textes[cle]), attendus, f"{cle} {code}")


if __name__ == "__main__":
    unittest.main()
