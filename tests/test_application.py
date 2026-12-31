"""Tests sans interface : python -m unittest discover -s tests"""
import ast
import collections
import contextlib
import ctypes
import functools
import importlib.util
import ipaddress
import json
import ntpath
import os
import re
import socket
import stat
import struct
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta
from string import Formatter
from types import SimpleNamespace
from unittest import mock
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import codes_arret
import core
import memoire
import originaux
import serveurs_dns
import systeme
import demarrage
import diagnostic
import erreurs
import gravite
import extras
import historique
import langues
import maj
import orphelins
import parcours
import perso
import reglages
import smart
import suivi_maj
import tailles
import tableau
import traductions
from version import VERSION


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


def table_winget(entete, *lignes):
    return [entete, "-" * len(entete)] + list(lignes)


def colonnes(*valeurs, largeurs):
    return "".join(v.ljust(n) for v, n in zip(valeurs, largeurs)).rstrip()


class TableauxWinget(unittest.TestCase):
    # sortie réelle d'un Windows 11 en français
    FRANCAIS = [
        "Nom                                         ID                    Version  Disponible Source",
        "-" * 92,
        "Miniforge3 26.3.2-3 (Python 3.13.13 64-bit) CondaForge.Miniforge3 26.3.2-3 26.11.0-0  winget",
        "PawnIO                                      namazso.PawnIO        2.0.1.0  2.2.0      winget",
        "Winaero Tweaker                             winaero.tweaker       1.40.0.0 1.65.0.0   winget",
        "3 mises à niveau disponibles.",
        "2 package(s) a(ont) des numéros de version qui ne peuvent pas être déterminés. "
        "Utilisez --include-unknown pour afficher tous les résultats."]

    def test_francais_reel(self):
        paquets = core.lire_tableau_winget(self.FRANCAIS)
        self.assertEqual([p[1] for p in paquets],
                         ["CondaForge.Miniforge3", "namazso.PawnIO", "winaero.tweaker"])
        self.assertEqual(paquets[0][0], "Miniforge3 26.3.2-3 (Python 3.13.13 64-bit)")
        self.assertEqual(core.versions_inconnues(self.FRANCAIS), 2)

    def test_anglais_identifiant_long_et_version_inconnue(self):
        n = (20, 45, 10, 11)
        lignes = table_winget(
            colonnes("Name", "Id", "Version", "Available", "Source", largeurs=n),
            colonnes("My Long App Name", "Publisher.AVeryLongPackageIdentifier.Desk…",
                     "Unknown", "3.0", "winget", largeurs=n),
            "1 upgrades available.")
        self.assertEqual(core.lire_tableau_winget(lignes),
                         [("My Long App Name", "Publisher.AVeryLongPackageIdentifier.Desk…",
                           "Unknown", "3.0")])
        self.assertEqual(core.versions_inconnues(lignes), 0)

    def test_tableau_vide_ou_absent(self):
        self.assertEqual(core.lire_tableau_winget(self.FRANCAIS[:2]), [])
        self.assertEqual(core.lire_tableau_winget(
            ["No installed package found matching input criteria."]), [])

    def _mettre_a_jour(self, code_paquet, apres=None):
        """Simule winget : liste, mise à jour de PawnIO, puis vérification."""
        coeur = core.CoreMaintenance(log=lambda message: None, langue="fr")
        coeur.selection = {"namazso.PawnIO"}
        reponses = [(0, self.FRANCAIS), (code_paquet, ["..."]), (0, apres or self.FRANCAIS)]
        with mock.patch.object(coeur, "_winget", side_effect=reponses):
            return coeur.update_all()

    def test_code_redemarrage_compte_comme_reussi(self):
        for code in (0x8A150109, 3010, -1978334967):  # le même code, signé ou non
            ok, message = self._mettre_a_jour(code)
            self.assertTrue(ok, hex(code & 0xFFFFFFFF))
            self.assertIn("🔵", message)

    def test_echec_disparu_de_la_liste(self):
        sans_pawnio = [l for l in self.FRANCAIS if "PawnIO" not in l]
        ok, message = self._mettre_a_jour(1, sans_pawnio)
        self.assertFalse(ok)
        self.assertIn("à vérifier", message)
        self.assertNotIn("à vérifier", self._mettre_a_jour(1)[1])


def ligne_sr(texte):
    return f"2026-12-24 20:53:39, Info                  CSI    000002a1 [SR] {texte}\n"


class Sfc(unittest.TestCase):
    # fin réelle du journal d'une analyse saine
    SAIN = "".join(map(ligne_sr, (
        "Verifying 66 components", "Beginning Verify and Repair transaction", "Verify complete",
        "Repairing 0 components", "Beginning Verify and Repair transaction", "Repair complete")))

    def test_classement(self):
        repare = ligne_sr('Repairing corrupted file "a.dll" from store')
        perdu = ligne_sr('Cannot repair member file [l:7]"url.dll" of X')
        self.assertEqual(core.classer_sfc(self.SAIN), "sfc_ok")
        self.assertEqual(core.classer_sfc(repare + self.SAIN), "sfc_repare")
        fin = ligne_sr("Repair complete")
        self.assertEqual(core.classer_sfc(ligne_sr("Repairing 2 components") + fin), "sfc_repare")
        self.assertEqual(core.classer_sfc(ligne_sr('Repaired file "a.dll" by copying from backup')),
                         "sfc_repare")
        # réparation engagée, sans confirmation : rien n'est affirmé
        self.assertIsNone(core.classer_sfc(repare))
        self.assertIsNone(core.classer_sfc(ligne_sr("Repairing 2 components")))
        self.assertEqual(core.classer_sfc(repare + perdu), "sfc_non_repare")

    def test_jamais_sain_sans_preuve(self):
        self.assertIsNone(core.classer_sfc(""))
        self.assertIsNone(core.classer_sfc(ligne_sr("Verify complete")))  # interrompu
        self.assertIsNone(core.classer_sfc(self.SAIN, tourne=True))

    def test_lecture_des_seules_lignes_nouvelles(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "CBS.log")
            with open(chemin, "wb") as f:
                f.write(b"ancien\n")
            debut = core.taille_fichier(chemin)
            with open(chemin, "ab") as f:
                f.write(b"nouveau\n")
            self.assertEqual(core.lire_depuis(chemin, debut), ("nouveau\n", False))
            self.assertTrue(core.lire_depuis(chemin, 1000)[1])


class SfcComplet(unittest.TestCase):
    """run_sfc de bout en bout : journal, message et code de retour simulés."""
    AUCUNE = "Windows Resource Protection did not find any integrity violations."
    ECHEC = "Windows Resource Protection could not perform the requested operation."

    def lancer(self, journal="", message="", code=0, tourne=False):
        coeur = core.CoreMaintenance(log=lambda texte: None, langue="fr")
        with mock.patch.object(coeur, "_executer", return_value=(code, message)), \
                mock.patch.object(core, "lire_depuis", return_value=(journal, tourne)):
            ok, texte = coeur.run_sfc()
        return ok, coeur.partiel, texte.splitlines()[0]

    def verifier(self, cle, ok, partiel, **cas):
        self.assertEqual(self.lancer(**cas), (ok, partiel, langues.t("fr", cle)), cas)

    def test_scenarios(self):
        sain = Sfc.SAIN
        self.verifier("sfc_ok", True, False, journal=sain, message=self.AUCUNE)
        self.verifier("sfc_ok", True, False, journal=sain, message="texte en allemand")
        # journal sans entrée exploitable
        self.verifier("sfc_inconnu", False, True, message="texte en allemand")
        self.verifier("sfc_impossible", False, False, message=self.ECHEC, code=1)
        self.verifier("sfc_ok", True, False, message=self.AUCUNE)
        # journal archivé pendant l'analyse
        self.verifier("sfc_inconnu", False, True, journal=sain, tourne=True)
        # code d'erreur ou message contraire : jamais « tout va bien »
        self.verifier("sfc_inconnu", False, True, journal=sain, code=1)
        self.verifier("sfc_inconnu", False, True, message=self.AUCUNE, code=1)
        self.verifier("sfc_impossible", False, False, journal=sain, message=self.ECHEC)

    def test_echec_sans_code_zero(self):
        coeur = core.CoreMaintenance(log=lambda texte: None, langue="fr")
        perdu = ligne_sr('Cannot repair member file "a.dll"')
        with mock.patch.object(coeur, "_executer", return_value=(0, "texte brut")), \
                mock.patch.object(core, "lire_depuis", return_value=(perdu, False)):
            texte = coeur.run_sfc()[1]
        self.assertEqual(texte.splitlines(), [langues.t("fr", "sfc_non_repare"),
                                              langues.t("fr", "rapport")])
        self.assertIn("texte brut", coeur.rapport)

    def test_journal_et_console(self):
        repare = ligne_sr('Repairing corrupted file "a.dll" from store') + ligne_sr("Repair complete")
        perdu = ligne_sr('Cannot repair member file "a.dll"')
        debut = "Windows Resource Protection found corrupt files "
        reussi = debut + "and successfully repaired them."
        rate = debut + "but was unable to fix some of them."
        for journal, message, cle, ok, partiel in (
                (Sfc.SAIN, self.AUCUNE, "sfc_ok", True, False),
                (repare, reussi, "sfc_repare", True, False),
                (Sfc.SAIN, rate, "sfc_non_repare", False, False),
                (repare, self.ECHEC, "sfc_impossible", False, False),
                (perdu, reussi, "sfc_non_repare", False, False),
                (Sfc.SAIN, reussi, "sfc_inconnu", False, True)):
            self.verifier(cle, ok, partiel, journal=journal, message=message)

    def test_sources_contradictoires(self):
        repare = ligne_sr('Repaired file "a.dll" by copying from backup')
        perdu = ligne_sr('Cannot repair member file "a.dll"')
        echec = "Windows Resource Protection found corrupt files but was unable to fix some of them."
        reussi = "Windows Resource Protection found corrupt files and successfully repaired them."
        self.verifier("sfc_non_repare", False, False, journal=repare, message=echec)
        self.verifier("sfc_non_repare", False, False, journal=perdu, message=reussi)
        self.verifier("sfc_inconnu", False, True, journal=repare, message=self.AUCUNE)
        self.verifier("sfc_inconnu", False, True, journal=Sfc.SAIN, message=reussi)


class ArretEtErreurWinget(unittest.TestCase):
    def preparer(self):
        coeur = core.CoreMaintenance(log=lambda texte: None, langue="fr")
        return coeur, TableauxWinget.FRANCAIS

    def test_arret_apres_une_installation(self):
        coeur, liste = self.preparer()
        reponses = iter([(0, liste), (0, ["ok"])])
        arrets = iter([False, True])
        coeur.arret = lambda: next(arrets, True)
        with mock.patch.object(coeur, "_winget", side_effect=lambda *a: next(reponses)):
            ok, message = coeur.update_all()
        self.assertEqual((ok, coeur.partiel, len(coeur.paquets)), (False, True, 2))
        self.assertIn(langues.t("fr", "maj_bilan", ok=1, ko=0, r=2), message)

    def test_arret_avant_le_premier(self):
        coeur, liste = self.preparer()
        coeur.arret = lambda: True
        with mock.patch.object(coeur, "_winget", return_value=(0, liste)) as winget:
            ok, message = coeur.update_all()
        self.assertEqual(winget.call_count, 1)  # la liste seule, aucune installation
        self.assertEqual((ok, coeur.partiel, len(coeur.paquets)), (False, True, 3))
        self.assertIn(langues.t("fr", "maj_bilan", ok=0, ko=0, r=3), message)

    def test_identifiant_tronque(self):
        liste = table_winget("Nom    Id       Version  Disponible",
                             "App    Edit.A…  1.0      2.0")
        avancement = []
        coeur = core.CoreMaintenance(log=lambda texte: None, progress=avancement.append,
                                     langue="fr")
        with mock.patch.object(coeur, "_winget", return_value=(0, liste)) as winget:
            ok, _ = coeur.update_all()
        self.assertFalse(ok)
        self.assertNotIn("--id", [a for appel in winget.call_args_list for a in appel.args])
        self.assertEqual(avancement, [100])

    def test_aucune_selection(self):
        coeur, liste = self.preparer()
        coeur.selection = set()
        with mock.patch.object(coeur, "_winget", return_value=(0, liste)):
            ok, message = coeur.update_all()
        self.assertEqual(message, langues.t("fr", "maj_sans_selection", n=3))
        self.assertEqual((ok, coeur.partiel, coeur.maj_disponibles), (False, True, True))

    def test_progression_restauree_apres_une_erreur(self):
        coeur, liste = self.preparer()
        origine = coeur.progress
        with mock.patch.object(coeur, "_winget", side_effect=[(0, liste), OSError("x")]):
            with self.assertRaises(OSError):
                coeur.update_all()
        self.assertIs(coeur.progress, origine)


class TableauDeBord(unittest.TestCase):
    def test_resultat_de_mise_a_jour_sur_sa_tuile(self):
        self.assertEqual(tableau.TUILES["upgrade"], "updates")

    def test_jamais_vert_sans_analyse(self):
        self.assertIsNone(tableau.role_couleur(None))
        self.assertEqual(tableau.valeur("fr", None), "Non vérifié")

    def test_couleurs_et_seuils(self):
        self.assertEqual(tableau.role_couleur((0, 0)), "ok")
        self.assertEqual(tableau.role_couleur((3, 1)), "erreur")
        self.assertEqual(tableau.valeur("fr", (2, 3)), "3 à vérifier")
        self.assertEqual([tableau.niveau_espace(p) for p in (36, 14, 4)], [0, 2, 3])
        self.assertEqual(tableau.CASES, ("disks", "space", "events", "drivers"))

    def test_information_seule_en_bleu_partout(self):
        etat = (gravite.INFO, 3)
        self.assertEqual(tableau.icone(None, etat), "🔵")
        self.assertEqual(tableau.valeur("fr", etat), "3 pour information")
        self.assertEqual(tableau.icone(None, (gravite.SURVEILLER, 1)), "⚠️")
        self.assertEqual(tableau.icone(None, None), "⚠️")
        self.assertEqual(tableau.icone(False, etat), "❌")
        self.assertEqual(tableau.icone(True, (0, 0)), "✅")

    def test_conseil_colore_selon_son_niveau(self):
        for langue in ("fr", "en", "ja"):
            for cle, role in tableau.CONSEILS.items():
                ligne = "         " + langues.t(langue, cle)
                self.assertEqual(tableau.role_conseil(langue, ligne), "conseil_" + role)
        self.assertEqual(tableau.role_conseil("fr", "      ↳ Disque 2"), "")

    def test_bleu_information_lisible_sur_tous_les_fonds(self):
        self.assertEqual(tableau.role_couleur((gravite.INFO, 3)), "info")
        # surfaces des thèmes, puis des fonds personnalisés difficiles
        for fond in ("#ffffff", "#2b2b2b", "#2c231a", "#0d1a11", "#1976d2", "#808080"):
            couleur = perso.couleur_info(fond)
            self.assertGreaterEqual(perso.contraste(couleur, fond), 3, fond)

    def test_adresse_de_l_installateur(self):
        sortie = ("Trouvé App [A.App]\nPage d'accueil : https://exemple.org\n"
                  "Documentation :\n  Aide : https://exemple.org/aide\n"
                  "Programme d'installation :\n"
                  "  URL du programme : https://exemple.org/app.msi\n"
                  "  SHA256 : " + "a1" * 32 + "\n")
        self.assertEqual(tailles.adresse_installateur(sortie),
                         "https://exemple.org/app.msi")
        # application du Store : pas d'empreinte, donc pas d'installateur à mesurer
        self.assertIsNone(tailles.adresse_installateur(
            "Documentation:\n  Help: https://exemple.org/aide\n"))

    def test_taille_annoncee_par_le_serveur(self):
        for entetes, attendu in (
                ({"Content-Length": "376331000"}, 376331000),
                ({"Content-Length": "5000", "Content-Type": "text/html"}, None),
                ({}, None)):
            reponse = mock.MagicMock()
            reponse.__enter__.return_value.headers = entetes
            with mock.patch.object(tailles, "urlopen", return_value=reponse):
                self.assertEqual(tailles.taille_distante("https://e.org/a.exe"), attendu)

    def test_second_essai_pour_une_taille(self):
        for reponses, essais, attendu in (([None, 500], 2, 500), ([700], 1, 700),
                                          ([None, None], 2, None)):
            recherche = tailles.Recherche()
            recherche.arret = mock.MagicMock()
            recherche.arret.wait.return_value = recherche.arret.is_set.return_value = False
            with mock.patch.object(tailles, "chercher", side_effect=reponses) as appel, \
                    mock.patch.object(recherche, "trouvee", create=True) as signal:
                recherche._un("A.App", "1.0")
            self.assertEqual(appel.call_count, essais)
            signal.emit.assert_called_once_with("A.App", attendu)

    def test_recherche_ne_retient_pas_la_fermeture(self):
        fils, liberer = [], threading.Event()
        recherche = tailles.Recherche()

        def longue(*_):
            fils.append(threading.current_thread())
            liberer.wait(5)

        with mock.patch.object(recherche, "_un", longue):
            recherche.lancer([(i, "1") for i in "ABCD"])
            limite = time.monotonic() + 5
            while len(fils) < 3 and time.monotonic() < limite:
                time.sleep(0.01)
            recherche.arret.set()
            liberer.set()
            for fil in fils:
                fil.join(5)
        self.assertEqual([f.daemon for f in fils], [True] * 3)  # la 4e n'a pas commencé

    def test_noms_des_versions_indeterminees(self):
        def tableau(*paquets):
            modele = "{:<12}{:<12}{:<10}{:<10}"
            return [modele.format("Nom", "ID", "Version", "Disponible"), "-" * 44,
                    *(modele.format(*p) for p in paquets)]

        connu = ("App A", "a.a", "1.0", "2.0")
        outil = core.CoreMaintenance.__new__(core.CoreMaintenance)
        outil._winget = lambda *options: (0, tableau(connu, ("App B", "b.b", "Unknown", "3")))
        self.assertEqual(outil._noms_inconnus(tableau(connu)), ["App B"])

    def test_protection_activee_seulement_sur_accord(self):
        for accord in (False, True):
            outil = core.CoreMaintenance.__new__(core.CoreMaintenance)
            outil.langue, outil.activer_protection = "fr", accord
            commandes = []
            outil._executer = lambda c, *_, **__: commandes.append(c[-1]) or (0, "POINT||1")
            self.assertTrue(outil.create_restore_point()[0])
            self.assertEqual("Enable-ComputerRestore" in commandes[0], accord)

    def test_lecteur_protege(self):
        entree = "\\\\?\\Volume{96909168-4654-11ed}\\:Win11 (C%3A)"
        self.assertTrue(core.lecteur_protege([entree], "C:"))
        self.assertFalse(core.lecteur_protege([entree], "D:"))
        self.assertFalse(core.lecteur_protege([], "C:"))

    def test_point_de_restauration_en_tete(self):
        self.assertEqual(list(core.OPERATIONS)[0], "restore")

    def test_lectures_avant_ce_qui_modifie_le_pc(self):
        """Erreurs et pilotes : lus à chaque maintenance, sans rien changer."""
        self.assertEqual(list(core.OPERATIONS)[1:4], ["disks", "events", "drivers"])
        self.assertFalse(set(core.OPERATIONS) & set(core.OUTILS))

    def test_total_des_tailles(self):
        mo = 1024 ** 2
        self.assertIn("3,0 Mo", tailles.resume([mo, 2 * mo], "fr"))
        self.assertIn(langues.t("fr", "poids_calcul"), tailles.resume([mo, ""], "fr"))
        self.assertIn(langues.t("fr", "poids_non_compris", n=1), tailles.resume([mo, None], "fr"))

    def test_bouton_grise_reste_dans_le_theme(self):
        self.assertEqual(perso.melange("#000000", "#ffffff", 0.5), "#808080")
        self.assertEqual(perso.melange("#7b2cb5", "#7b2cb5"), "#7b2cb5")

    def test_etat_des_pilotes(self):
        coeur = core.CoreMaintenance(log=lambda texte: None, langue="fr")
        for sortie, code, attendu in (("fin", 0, (0, 0)), ("Carte|28\nfin", 0, (2, 1)),
                                      ("Carte|22\nfin", 0, (0, 0)), ("erreur", 1, None)):
            coeur.etat = None
            with mock.patch.object(coeur, "_powershell", return_value=(code, sortie)):
                coeur.device_problems()
            self.assertEqual(coeur.etat, attendu, sortie)


class JournalEpure(unittest.TestCase):
    def test_sfc_sain_sans_texte_brut(self):
        journal = []
        coeur = core.CoreMaintenance(log=journal.append, langue="fr")
        brut = "Début de l'analyse du système."
        with mock.patch.object(coeur, "_executer", return_value=(0, brut)), \
                mock.patch.object(core, "lire_depuis", return_value=(Sfc.SAIN, False)):
            _, message = coeur.run_sfc()
        self.assertEqual(message, langues.t("fr", "sfc_ok"))
        self.assertIn(brut, coeur.rapport)  # conservé dans le journal enregistré

    def test_echec_winget_explique_sans_texte_brut(self):
        journal = []
        coeur = core.CoreMaintenance(log=journal.append, langue="en")
        coeur.selection = {"namazso.PawnIO"}
        brut = "Utilisez la méthode fournie par l’éditeur pour mettre à niveau ce package."
        liste = TableauxWinget.FRANCAIS
        with mock.patch.object(coeur, "_winget",
                               side_effect=[(0, liste), (1, [brut]), (0, liste)]):
            coeur.update_all()
        texte = "\n".join(journal)
        self.assertIn(langues.t("en", "conseil_editeur"), texte)
        self.assertNotIn(brut, texte)
        self.assertIn(brut, coeur.rapport)


class EspaceDisque(unittest.TestCase):
    def analyser(self, langue="fr", en_ligne=0):
        coeur = core.CoreMaintenance(log=lambda texte: None, langue=langue)
        resultat = ([[], []], [], [], (5, 0, [], en_ligne))
        disque = mock.Mock(used=1, free=1, total=2)
        with mock.patch.object(coeur, "_lecteurs", return_value=1), \
                mock.patch.object(core.parcours, "parcourir", return_value=resultat), \
                mock.patch.object(core.shutil, "disk_usage", return_value=disque):
            return (*coeur.analyze_space(), coeur.partiel)

    def test_acces_refuses_sans_fausse_alerte(self):
        ok, message, partiel = self.analyser()
        self.assertEqual((ok, partiel), (True, False))
        self.assertIn(langues.t("fr", "space_refus", n=5), message)
        self.assertNotIn("🟠", message)

    def test_rien_de_supprime_en_vert(self):
        """La ligne qui rassure ressort, et elle seule, dans toutes les langues."""
        for langue in ["fr", "en", *langues.AUTRES]:
            lignes = self.analyser(langue)[1].splitlines()
            self.assertEqual([tableau.role_conseil(langue, ligne) for ligne in lignes],
                             ["conseil_ok"] + [""] * (len(lignes) - 1), langue)


class FichiersEnLigne(unittest.TestCase):
    """OneDrive : Windows marque ses fichiers comme des liens, et certains ne sont pas là."""
    NUAGE = 0x9000601A

    def lire(self, *elements):
        """(nom, dossier, attributs, étiquette) ; rend le relevé et les sous-dossiers lus."""
        entrees = []
        for nom, dossier, attributs, etiquette in elements:
            infos = SimpleNamespace(st_mode=stat.S_IFDIR if dossier else stat.S_IFREG,
                                    st_size=10, st_file_attributes=attributs,
                                    st_reparse_tag=etiquette)
            entrees.append(SimpleNamespace(path=nom, stat=lambda i=infos, **_: i))
        releve = parcours.Releve()
        with mock.patch.object(parcours.os, "scandir", return_value=entrees):
            suivants = parcours.lire_dossier("C", (), releve, lambda chemin: True)
        return releve, [chemin for chemin, _ in suivants]

    def test_comptes_selon_leur_presence(self):
        releve, dossiers = self.lire(
            ("OneDrive", True, 0x410, self.NUAGE),        # à sa place : à parcourir
            ("jonction", True, 0x410, 0xA0000003),        # vrai lien : jamais suivi
            ("virtuel", True, 0x40410, self.NUAGE),
            ("present", False, 0x420, self.NUAGE),
            ("en_ligne", False, 0x401620, self.NUAGE),
            ("ordinaire", False, 0x20, 0),
            ("lien", False, 0x420, 0xA000000C))
        self.assertEqual(dossiers, ["OneDrive"])
        self.assertEqual(sorted(c for _, c in releve.candidats), ["ordinaire", "present"])
        self.assertEqual((releve.octets, releve.en_ligne), (20, 2))

    def test_jamais_supprimes_en_ligne_seulement(self):
        coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
        for attributs, etiquette, accord, supprime in (
                (0x401620, self.NUAGE, True, False), (0x420, 0xA000000C, True, False),
                (0x420, self.NUAGE, True, True), (0x20, 0, False, True),
                (0x420, self.NUAGE, False, False)):  # devenu en ligne depuis la question
            infos = SimpleNamespace(st_mode=stat.S_IFREG, st_size=1, st_reparse_tag=etiquette,
                                    st_file_attributes=attributs)
            coeur.selection = (["D:\\a.bin"], False, [(1, "D:\\a.bin")],
                               {"D:\\a.bin"} if accord else set())

            def lstat(chemin, infos=infos, **_):  # aucun autre fichier n'existe
                if chemin != "D:\\a.bin":
                    raise FileNotFoundError(chemin)
                return infos

            with mock.patch.object(core.os, "lstat", lstat), \
                    mock.patch.object(core.suppression, "effacer") as effacer:
                succes, resume = coeur.delete_files()
            self.assertEqual((succes, effacer.called), (supprime, supprime))
            # où le retrouver : seulement s'il était en ligne et a été supprimé
            self.assertEqual("🔵 " + langues.t("fr", "suppr_retrouver_un") in resume,
                             supprime and accord)

    def test_reconnus_dans_un_dossier_ordinaire(self):
        """Dropbox et Google Drive : Windows ne distingue pas leurs fichiers. OneDrive : dossier
        déclaré à Windows, pour un fichier pas encore marqué."""
        with tempfile.TemporaryDirectory() as base:
            chemins = {}
            for nom in ("Dropbox", "Mon Drive", "OneDrive", "Videos"):
                sous = os.path.join(base, nom, "Films", "2024")
                os.makedirs(sous)
                chemins[nom] = os.path.join(sous, "a.iso")
                open(chemins[nom], "w").close()
            os.mkdir(os.path.join(base, "Dropbox", ".dropbox.cache"))
            os.mkdir(os.path.join(base, "Mon Drive", ".tmp.driveupload"))
            declares = {os.path.normcase(os.path.join(base, "OneDrive"))}
            with mock.patch.object(parcours, "dossiers_declares", return_value=declares):
                vus = parcours.copies_en_ligne(list(chemins.values()))
        self.assertEqual(vus, set(chemins.values()) - {chemins["Videos"]})

    def test_dossiers_declares_a_windows(self):
        cles = {"": ["OneDrive!S-1!Personal", "sans dossier", "Autre!S-2"],
                "OneDrive!S-1!Personal\\UserSyncRoots": [os.path.abspath("OneDrive") + os.sep],
                "Autre!S-2\\UserSyncRoots": ["", "relatif"]}

        class Cle(contextlib.nullcontext):
            pass

        def ouvrir(parent, nom, *_):
            nom = "" if nom == parcours.DECLARES else nom
            if nom not in cles:
                raise FileNotFoundError(nom)
            return Cle(cles[nom])

        faux = mock.Mock(OpenKey=ouvrir, KEY_READ=1, KEY_WOW64_64KEY=2,
                         QueryInfoKey=lambda c: (len(c), len(c), 0),
                         EnumKey=lambda c, i: c[i], EnumValue=lambda c, i: ("S-1", c[i], 1))
        with mock.patch.object(parcours, "winreg", faux):
            self.assertEqual(parcours.dossiers_declares(),
                             {os.path.normcase(os.path.abspath("OneDrive"))})
        faux.OpenKey = mock.Mock(side_effect=OSError)  # aucun service sur ce PC
        with mock.patch.object(parcours, "winreg", faux):
            self.assertEqual(parcours.dossiers_declares(), set())

    def test_nettoyage_les_laisse_en_place(self):
        """Pendant la mesure et le nettoyage, Windows doit montrer ce qui les distingue."""
        visibles = []

        @contextlib.contextmanager
        def montrer():
            visibles.append(1)
            yield
            visibles.pop()

        vus = []
        coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
        coeur.selection = {"temp"}
        dossiers = {"temp": (["T"], 24)}
        with mock.patch.object(parcours, "fichiers_en_ligne_visibles", montrer), \
                mock.patch.object(coeur, "_vider", lambda *_: vus.append(len(visibles))), \
                mock.patch.object(coeur, "_peser", lambda *_: vus.append(len(visibles)) or 0), \
                mock.patch.object(coeur, "_dossiers_nettoyage", return_value=dossiers), \
                mock.patch.object(coeur, "_processus", return_value=""), \
                mock.patch.object(core, "dossiers_temp", return_value=(["T"], [])):
            coeur.clean_temp()
            coeur.measure_cleanup()
            coeur.purge_caches()
        self.assertEqual(vus, [1, 1, 1])

    def test_visibles_puis_remis(self):
        """Le réglage de Windows ne vaut que pendant la lecture."""
        appels = []
        regler = lambda mode: appels.append(mode.value) or 1
        faux = SimpleNamespace(ntdll=SimpleNamespace(
            RtlSetThreadPlaceholderCompatibilityMode=mock.Mock(side_effect=regler)))
        with mock.patch.object(parcours.ctypes, "windll", faux, create=True):
            with parcours.fichiers_en_ligne_visibles():
                self.assertEqual(appels, [2])
        self.assertEqual(appels, [2, 1])

    def test_dits_dans_le_journal(self):
        self.assertIn("🔵 Présents seulement en ligne (OneDrive…), non comptés\u00a0: 3",
                      EspaceDisque().analyser(en_ligne=3)[1])
        self.assertNotIn("OneDrive", EspaceDisque().analyser()[1])


class ElementsNonLus(unittest.TestCase):
    def test_comptage(self):
        releve = parcours.Releve()
        for erreur in (PermissionError(), FileNotFoundError(), OSError("lecture")):
            releve.non_lu("x", erreur)
        self.assertEqual((releve.refus, releve.erreurs, releve.exemples), (1, 1, ["x"]))


class Protections(unittest.TestCase):
    def test_fichiers_systeme_jamais_supprimables(self):
        for chemin in (r"C:\Windows\System32\a.dll", r"C:\pagefile.sys",
                       r"C:\Program Files\app\a.exe",
                       # restes d'une mise à niveau : retour à la version précédente
                       r"C:\Windows.old\WINDOWS\Installer\a.msi", r"C:\Windows.old.000\a.bin",
                       r"C:\$WINDOWS.~BT\Sources\install.esd", r"C:\$WinREAgent\a.wim",
                       r"C:\$Recycle.Bin\S-1-5\a.iso", r"C:\ESD\Windows\sources\install.esd"):
            self.assertFalse(core.supprimable(chemin), chemin)
        for chemin in (r"D:\Videos\film.mkv", r"C:\Windows sauvegarde\film.mkv",
                       r"C:\Videos\Windows.old\film.mkv", r"C:\Videos\$film.mkv"):
            self.assertTrue(core.supprimable(chemin), chemin)

    def test_orphelins_prudents(self):
        with mock.patch.object(orphelins, "disque_fixe", return_value=True), \
                mock.patch.object(orphelins, "existe", return_value=False):
            self.assertIsNone(orphelins.introuvable(r"\\serveur\partage\a.exe", "HKLM"))
            self.assertIsNotNone(orphelins.introuvable(r'"D:\Jeux\a.exe" -x', "HKLM"))


class Disques(unittest.TestCase):
    def test_journal_nvme(self):
        page = bytearray(512)
        page[112] = 12   # démarrages
        page[144] = 3    # arrêts brutaux
        reponse = bytearray(48)
        struct.pack_into("<II", reponse, 24, 40, 512)
        valeurs = smart.decoder_nvme(bytes(reponse) + bytes(page))
        self.assertEqual((valeurs["demarrages"], valeurs["brutaux"]), (12, 3))
        self.assertEqual(valeurs["media"], 0)

    def test_secteurs_sata_affiches_meme_a_zero(self):
        reponse = bytearray(16 + 512)
        reponse[16 + 2] = 5  # attribut « secteurs réalloués », valeur brute nulle
        valeurs = smart.decoder_smart(bytes(reponse), "disque")
        self.assertEqual(valeurs["realloues"], 0)
        self.assertNotIn("instables", valeurs)


class LectureDesCodes(unittest.TestCase):
    def test_lecture(self):
        self.assertEqual(codes_arret.extraire(1001, "0x00000116 (0x1, 0x2)"), 0x116)
        self.assertEqual(codes_arret.extraire(41, "292"), 0x124)
        self.assertIsNone(codes_arret.extraire(41, "0"))
        self.assertIsNone(codes_arret.extraire(1001, "autre chose"))


class Dism(unittest.TestCase):
    SAIN = "No component store corruption detected.\nThe operation completed successfully."
    ABIME = "The component store is repairable.\nThe operation completed successfully."

    def lancer(self, *reponses):
        journal = []
        coeur = core.CoreMaintenance(log=journal.append, progress=lambda *_: None, langue="fr")
        with mock.patch.object(coeur, "_executer", side_effect=list(reponses)) as executer:
            succes, message = coeur.run_dism()
        etapes = [a[0][0][-1] for a in executer.call_args_list]
        return succes, message, etapes, coeur

    def test_image_saine_sans_reparation(self):
        succes, message, etapes, coeur = self.lancer((0, self.SAIN), (0, self.SAIN))
        self.assertTrue(succes)
        self.assertEqual(etapes, ["/CheckHealth", "/ScanHealth"])
        self.assertIn("aucune réparation", message)
        self.assertNotIn("code", message)
        self.assertIn("ScanHealth", coeur.rapport)

    def test_reparation_si_corruption_ou_doute(self):
        for scan, attendu in ((self.ABIME, "réparée"), ("réponse inattendue", "terminées")):
            succes, message, etapes, _ = self.lancer((0, self.SAIN), (0, scan), (0, "ok"))
            self.assertEqual(etapes[-1], "/RestoreHealth")
            self.assertIn(attendu, message)
        self.assertEqual(len(self.lancer((0, self.ABIME), (0, self.SAIN), (0, "ok"))[2]), 3)

    def test_echec_explique(self):
        succes, message, _, coeur = self.lancer(
            (0, self.SAIN), (0, self.ABIME), (0x800F081F - 2 ** 32, "brut"))
        self.assertFalse(succes)
        self.assertIn("introuvables", message)
        self.assertIn("0x800F081F", message)
        self.assertNotIn("brut", message)
        self.assertIn("brut", coeur.rapport)

    def test_erreur_inconnue_garde_le_message_de_dism(self):
        sortie = "Version : 10.0.1.1\nErreur : 87\nParamètre incorrect.\nVoir C:\\dism.log"
        message = self.lancer((87, sortie))[1]
        self.assertIn("Paramètre incorrect.", message)
        self.assertNotIn("10.0.1.1", message)
        self.assertIn("Code\u00a0: 87", message)

    def test_verdict_apres_la_barre(self):
        ligne = "[==========================100.0%==========================] " + self.SAIN
        self.assertEqual(core.etat_magasin(core.BARRE_DISM.sub("", ligne).strip()), "sain")


class Version131(unittest.TestCase):
    def coeur(self):
        return core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None, langue="fr")

    def test_winget_noms_larges(self):
        def ligne(*valeurs):
            return "".join(v + " " * (n - len(core.cases_affichage(v)))
                           for v, n in zip(valeurs, (24, 24, 14, 14, 8))).rstrip()

        attendus = [("7-Zip", "7zip.7zip", "23.01", "24.00"),
                    ("微信", "Tencent.WeChat", "3.9.0", "4.0.0")]
        for entete in (("Nom", "ID", "Version", "Disponible", "Source"),
                       ("名前", "ID", "バージョン", "利用可能", "ソース")):
            lignes = [ligne(*entete), "-" * 84] + [ligne(*p, "winget") for p in attendus]
            self.assertEqual(core.lire_tableau_winget(lignes), attendus, entete)

    def test_reponse_chkdsk(self):
        self.assertEqual(core.reponse_chkdsk(0x040C, 0x040C), b"O\r\nY\r\n")
        self.assertEqual(core.reponse_chkdsk(0x0407, 0x0409), b"J\r\nY\r\nO\r\n")

    # bilans de chkdsk : nombres d'un cas réel publié en allemand, textes des autres
    # langues reconstitués ; seul l'ordre des lignes compte
    BILANS = {
        "de": """
 195318268 KB Speicherplatz auf dem Datenträger insgesamt
  45183904 KB in 114804 Dateien
     54168 KB in 12778 Indizes
{ko:>10} KB in fehlerhaften Sektoren
    350432 KB vom System benutzt
     65536 KB von der Protokolldatei belegt
{libre:>10} KB auf dem Datenträger verfügbar

      4096 Bytes in jeder Zuordnungseinheit
  48829567 Zuordnungseinheiten auf dem Datenträger insgesamt
  24737339 Zuordnungseinheiten auf dem Datenträger verfügbar""",
        "es": """
 195318268 KB de espacio total en disco.
  45183904 KB en 114804 archivos.
     54168 KB en 12778 índices.
{ko:>10} KB en sectores defectuosos.
    350432 KB en uso por el sistema.
     65536 KB ocupados por el archivo de registro.
{libre:>10} KB disponibles en disco.""",
        "ru": """
 195318268 КБ всего на диске.
  45183904 КБ в 114804 файлах.
     54168 КБ в 12778 индексах.
{ko:>10} КБ в поврежденных секторах.
    350432 КБ используется системой.
     65536 КБ занято под файл журнала.
{libre:>10} КБ свободно на диске.""",
        "zh": """
总共有 195318268 KB 磁盘空间。
114804 个文件中有 45183904 KB。
12778 个索引中有 54168 KB。
坏扇区 {ko} KB。
系统正在使用 350432 KB。
日志文件占用了 65536 KB。
磁盘上 {libre} KB 可用。""",
        "sans journal": """
 195318268 Ko d'espace disque total.
  45183904 Ko dans 114804 fichiers.
     54168 Ko dans 12778 index.
{ko:>10} Ko dans des secteurs défectueux.
    350432 Ko utilisés par le système.
{libre:>10} Ko disponibles sur le disque.""",
    }

    def bilan(self, cle, ko):
        avant = """Phase 1 : examen de la structure de base du système de fichiers...
  474368 enregistrements de fichier traités.
La vérification des fichiers est terminée.
 Durée de la phase (vérification) : 5.23 secondes.
  8233 enregistrements volumineux traités.
"""
        return avant + self.BILANS[cle].format(ko=ko, libre=195318268 - 45588504 - ko)

    def test_secteurs_defectueux_dans_toutes_les_langues(self):
        for cle in self.BILANS:
            for ko in (0, 4, 1024, 50780408):
                self.assertEqual(core.secteurs_defectueux(self.bilan(cle, ko)), ko, cle)

    def test_grand_disque_en_mo(self):
        """Cas réel : total et espace libre en Mo, le reste en Ko."""
        texte = """4769272 MB total\n37104 KB in 9 files\n76 KB in 13 indexes
{ko} KB in bad sectors\n215243 KB system\n65536 KB log\n{libre} MB available"""
        for ko, libre in ((0, 4769026), (512, 4769025)):
            self.assertEqual(core.secteurs_defectueux(texte.format(ko=ko, libre=libre)), ko)

    def test_bilan_non_reconnu(self):
        juste = self.bilan("de", 0)
        for texte in ("", "Zugriff verweigert", juste.replace("45183904", "35183904"),
                      juste[:juste.index("350432")]):
            self.assertIsNone(core.secteurs_defectueux(texte))

    def chkdsk(self, code, sortie, langue="fr"):
        coeur = core.CoreMaintenance(log=lambda *_: None, langue=langue)
        coeur._executer = lambda *_, **__: (code, sortie)
        with mock.patch.object(core.shutil, "disk_usage",
                               return_value=mock.Mock(free=1, total=2)):
            succes, message = coeur.run_chkdsk()
        return succes, coeur.partiel, message, coeur

    def test_chkdsk_ne_cache_pas_les_secteurs_defectueux(self):
        succes, partiel, message, coeur = self.chkdsk(0, self.bilan("de", 1024))
        self.assertEqual((succes, partiel), (False, True))  # affiché ⚠️
        self.assertIn("⚠️ Secteurs défectueux\u00a0: 1024 Ko", message)
        self.assertIn("💡 Windows n'utilise plus ces zones", message)
        self.assertIn("«\u00a0Santé des disques\u00a0»", message)
        self.assertFalse(coeur.erreurs_disque)  # chkdsk /r n'y changerait rien

    def test_chkdsk_sain_ou_illisible(self):
        succes, partiel, message, _ = self.chkdsk(0, self.bilan("es", 0))
        self.assertEqual((succes, partiel), (True, False))
        self.assertIn("✅ Secteurs défectueux\u00a0: 0 Ko", message)
        succes, _, message, _ = self.chkdsk(0, "texte inattendu")
        self.assertTrue(succes)
        self.assertIn("🔵 Secteurs défectueux\u00a0: — Ko", message)
        succes, partiel, message, coeur = self.chkdsk(3, "Accès refusé")
        self.assertEqual((succes, partiel, coeur.erreurs_disque), (False, False, True))
        self.assertNotIn("Secteurs", message)

    def test_maintenance_mensuelle_signale_les_secteurs(self):
        coeur = self.chkdsk(0, self.bilan("ru", 8))[3]
        coeur.partiel = False
        coeur.clean_temp = lambda: (True, "propre")
        dates, avis = {}, []
        with tempfile.TemporaryDirectory() as dossier, \
                mock.patch.object(extras, "est_admin", return_value=True), \
                mock.patch.object(extras, "fenetre_ouverte", return_value=False), \
                mock.patch.object(extras, "CoreMaintenance", return_value=coeur), \
                mock.patch.object(extras.erreurs, "DOSSIER", dossier), \
                mock.patch.object(core.shutil, "disk_usage",
                                  return_value=mock.Mock(free=1, total=2)):
            self.assertTrue(extras.maintenance_auto("fr", dates.__setitem__,
                                                    lambda langue, texte: avis.append(texte)))
            with open(os.path.join(dossier, "maintenance_auto.log"), encoding="utf-8") as f:
                journal = f.read()
        self.assertEqual(dates, {"clean": True, "chkdsk": None})
        self.assertIn("✅ propre", journal)
        self.assertIn("⚠️ Secteurs défectueux\u00a0: 8 Ko", journal)
        # annoncé à l'utilisateur, avec la seule étape à regarder
        self.assertEqual(len(avis), 1)
        self.assertTrue(avis[0].startswith("⚠️ Maintenance mensuelle du "), avis)
        self.assertIn("⚠️ " + langues.t("fr", "op_chkdsk"), avis[0])
        self.assertIn("8 Ko", avis[0])
        self.assertNotIn("propre", avis[0])

    def mensuelle(self, ouverte, succes=True):
        coeur, avis = mock.Mock(partiel=False, rapport=""), []
        coeur.clean_temp.return_value = coeur.run_chkdsk.return_value = (succes, "bien")
        with tempfile.TemporaryDirectory() as dossier, \
                mock.patch.object(extras, "est_admin", return_value=True), \
                mock.patch.object(extras, "fenetre_ouverte", return_value=ouverte), \
                mock.patch.object(extras, "CoreMaintenance", return_value=coeur), \
                mock.patch.object(extras.erreurs, "DOSSIER", dossier):
            self.faite = extras.maintenance_auto("fr", lambda *_: None,
                                                 lambda langue, texte: avis.append(texte))
        return coeur, avis

    def test_mensuelle_sans_probleme_reste_discrete(self):
        coeur, avis = self.mensuelle(False)
        coeur.run_chkdsk.assert_called_once()
        self.assertEqual(avis, [])
        self.assertTrue(self.faite)
        self.mensuelle(False, succes=False)  # rien n'a réussi : pas une maintenance
        self.assertFalse(self.faite)

    def test_mensuelle_jamais_pendant_que_la_fenetre_est_ouverte(self):
        coeur, avis = self.mensuelle(True)
        self.assertEqual(coeur.method_calls, [])
        self.assertFalse(self.faite)
        self.assertIn("l'application était ouverte", avis[0])

    @unittest.skipUnless(sys.platform == "win32", "verrou de Windows")
    def test_fenetre_ouverte_reconnue(self):
        noyau = ctypes.WinDLL("kernel32")
        noyau.CreateMutexW.restype = ctypes.c_void_p
        with mock.patch.object(extras, "VERROU", "k1rOuX.essai"):
            self.assertFalse(extras.fenetre_ouverte())
            verrou = noyau.CreateMutexW(None, False, "k1rOuX.essai")
            self.assertTrue(extras.fenetre_ouverte())
            noyau.CloseHandle(ctypes.c_void_p(verrou))
            self.assertFalse(extras.fenetre_ouverte())

    def test_suppression_arretee(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemins = [os.path.join(os.path.realpath(dossier), n) for n in "ab"]
            for chemin in chemins:
                open(chemin, "w").close()
            coeur = self.coeur()
            arrets = iter([False, True])
            coeur.arret = lambda: next(arrets)
            coeur.selection = (chemins, False, [(0, c) for c in chemins], set())
            with mock.patch.object(core, "supprimable", return_value=True):
                succes, message = coeur.delete_files()
        self.assertFalse(succes)
        self.assertTrue(coeur.partiel)
        self.assertIn("non traité", message)

    def test_point_de_restauration(self):
        for sortie, cle, succes in (("POINT|4|5", "point_cree", True),
                                    ("POINT||1", "point_cree", True),
                                    ("POINT|5|5", "point_existant", False),
                                    ("POINT||", "point_aucun", False),
                                    ("POINT|5|", "point_aucun", False),
                                    ("POINT|?|?", "point_ok", True)):
            coeur = self.coeur()
            with mock.patch.object(coeur, "_executer", return_value=(0, sortie)):
                ok, texte = coeur.create_restore_point()
                self.assertEqual((ok, texte.splitlines()[0]), (succes, langues.t("fr", cle)),
                                 sortie)
            # seul un point récent, gardé par Windows, dispense de poser la question
            self.assertEqual(coeur.partiel, cle == "point_existant", sortie)

    def test_winget_absent(self):
        for methode in ("check_updates", "update_all"):
            coeur = self.coeur()
            with mock.patch.object(coeur, "_executer", side_effect=FileNotFoundError):
                self.assertEqual(getattr(coeur, methode)(),
                                 (False, langues.t("fr", "winget_absent")))

    def test_erreurs_passees_distinctes_des_secteurs_instables(self):
        reponse = bytearray(16 + 512)
        reponse[16 + 2] = 187
        reponse[16 + 2 + 5] = 3  # valeur brute
        valeurs = smart.decoder_smart(bytes(reponse), "disque")
        self.assertNotIn("instables", valeurs)
        self.assertEqual(valeurs["signes"], [("signe_erreurs", 3)])


class SecondAvis(unittest.TestCase):
    def test_journal_remplace_par_un_plus_grand(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "CBS.log")
            with open(chemin, "wb") as f:
                f.write(b"ancien\n")
            debut, identite = core.taille_fichier(chemin), core.identite_fichier(chemin)
            # le même journal ne doit jamais passer pour remplacé
            self.assertEqual(core.lire_depuis(chemin, debut, identite), ("", False))
            os.rename(chemin, chemin + ".1")
            with open(chemin, "wb") as f:
                f.write(b"nouveau journal plus long\n")
            self.assertEqual(core.lire_depuis(chemin, debut, identite),
                             ("nouveau journal plus long\n", True))

    def test_nettoyage_garde_la_casse_des_chemins(self):
        coeur = core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None,
                                     langue="fr")
        with tempfile.TemporaryDirectory(prefix="MiXte") as dossier, \
                mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch.object(systeme, "dossier_local", return_value=dossier), \
                mock.patch.object(os.path, "normcase", str.lower), \
                mock.patch.object(coeur, "_vider") as vider:
            os.mkdir(os.path.join(dossier, "Temp"))
            coeur.clean_temp()
        self.assertEqual(vider.call_args[0][0], os.path.join(os.path.realpath(dossier), "Temp"))

    def test_schtasks_trop_lent(self):
        with mock.patch.object(extras.subprocess, "run",
                               side_effect=extras.subprocess.TimeoutExpired("schtasks", 4)):
            self.assertFalse(extras.schtasks("/Query", delai=4))

    def test_tache_mensuelle_sur_batterie(self):
        """Une tâche qui ne ferait pas ce qui est annoncé n'est pas gardée."""
        for reponse, reussi in ((["False|False|True\r\n"], True), (["True|False|True"], False),
                                (OSError("refus"), False)):
            with mock.patch.object(extras, "schtasks", return_value=True) as appel, \
                    mock.patch.object(extras.erreurs, "noter"), \
                    mock.patch.object(extras, "powershell", side_effect=reponse) as script:
                self.assertEqual(extras.planifier(True), reussi)
            self.assertEqual(script.call_args[1], {"TACHE": extras.TACHE})
            self.assertEqual(appel.call_args[0][0], "/Create" if reussi else "/Delete")

    def test_interrogation_du_planificateur_bornee(self):
        with mock.patch.object(extras.sys, "platform", "win32"), \
                mock.patch.object(extras, "schtasks", return_value=False) as appel:
            extras.planifie()
        self.assertLess(appel.call_args[1]["delai"], 5)

    def test_fichier_intact_si_ecriture_interrompue(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "m.json")
            originaux.ecrire(chemin, {"a": 1})
            with mock.patch.object(originaux.json, "dump", side_effect=OSError):
                with self.assertRaises(OSError):
                    originaux.ecrire(chemin, {"b": 2})
            self.assertEqual(originaux.lire(chemin, bool), {"a": 1})
            self.assertEqual(sorted(os.listdir(dossier)), ["m.json", "m_copie.json"])


def souvenir(nom, type_="service", original=True):
    """Ce que l'application retient d'un programme avant de le modifier."""
    return {"element": {"id": nom, "type": type_, "nom": nom, "editeur": "", "fichier": nom,
                        "actif": True, "microsoft": False}, "original": original}


def abimer(chemin, texte="{"):
    with open(chemin, "w", encoding="utf-8") as fichier:
        fichier.write(texte)


def registre_factice(test):
    """{nom : texte} à la place de la partie du registre réservée aux administrateurs."""
    registre = {}
    for nom, remplacant in (("lire_valeur", registre.get), ("ecrire_valeur", registre.__setitem__)):
        remplacement = mock.patch.object(originaux, nom, remplacant)
        remplacement.start()
        test.addCleanup(remplacement.stop)
    return registre


class ReglagesOrigineProteges(unittest.TestCase):
    """L'application les remet en administrateur : dans un fichier du compte, n'importe quel
    programme aurait pu choisir les DNS ou les services « restaurés »."""
    CARTE = "{00000000-0000-0000-0000-000000000001}"

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier = os.path.join(dossier.name, "k1rOuX")
        self.registre = registre_factice(self)
        for remplacement in (mock.patch.dict(os.environ, {"LOCALAPPDATA": dossier.name}),
                             mock.patch.object(demarrage, "MEMOIRE",
                                               os.path.join(self.dossier, "demarrage_original.json")),
                             mock.patch.object(erreurs, "DOSSIER", self.dossier),
                             mock.patch.object(erreurs, "FICHIER",
                                               os.path.join(self.dossier, "erreurs.log"))):
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def reglage(self, adresse):
        return {self.CARTE: {"carte": "Ethernet", "fixe4": [adresse], "fixe6": [], "applique": []}}

    def proteger(self):
        serveurs_dns.proteger()
        demarrage.proteger()

    def test_reglages_d_une_version_precedente_repris(self):
        originaux.ecrire(serveurs_dns.chemin_sauvegarde(), self.reglage("9.9.9.9"))
        originaux.ecrire(demarrage.MEMOIRE, {"s": souvenir("s")})
        fichiers = sorted(os.listdir(self.dossier))
        self.proteger()
        self.assertEqual(sorted(os.listdir(self.dossier)), fichiers)  # rien n'est supprimé
        # un autre programme change ensuite les fichiers, ou les supprime
        originaux.ecrire(serveurs_dns.chemin_sauvegarde(), self.reglage("6.6.6.6"))
        originaux.ecrire(demarrage.MEMOIRE, {"RemoteRegistry": souvenir("RemoteRegistry")})
        for _ in range(2):
            self.proteger()
            self.assertEqual(serveurs_dns.sauvegardes(), self.reglage("9.9.9.9"))
            self.assertEqual(demarrage.lire_memoire(), {"s": souvenir("s")})
            for nom in os.listdir(self.dossier):
                os.remove(os.path.join(self.dossier, nom))

    def test_fichier_ajoute_ensuite_jamais_lu(self):
        """Rien à restaurer au lancement : un fichier posé plus tard ne vient pas de l'appli."""
        self.proteger()
        originaux.ecrire(serveurs_dns.chemin_sauvegarde(), self.reglage("6.6.6.6"))
        originaux.ecrire(demarrage.MEMOIRE, {"RemoteRegistry": souvenir("RemoteRegistry")})
        self.assertEqual((serveurs_dns.sauvegardes(), demarrage.lire_memoire()), ({}, {}))
        self.assertFalse(serveurs_dns.a_restaurer())

    def test_rien_n_est_plus_ecrit_dans_le_compte(self):
        demarrage.ecrire_memoire({"s": souvenir("s")})
        serveurs_dns._ecrire(self.reglage("9.9.9.9"))
        self.assertFalse(os.path.exists(self.dossier))
        self.assertEqual(len(self.registre), 2)

    def test_fichier_abime_au_premier_lancement(self):
        """Dit à l'utilisateur, et un faux fichier ne peut pas prendre sa place ensuite."""
        os.makedirs(self.dossier)
        abimer(serveurs_dns.chemin_sauvegarde())
        self.proteger()
        self.assertTrue(serveurs_dns.abimees())
        originaux.ecrire(serveurs_dns.chemin_sauvegarde(), self.reglage("6.6.6.6"))
        self.assertTrue(serveurs_dns.abimees())
        config = {"guid": self.CARTE, "carte": "Ethernet", "fixe4": ["1.1.1.1"], "fixe6": []}
        self.assertTrue(serveurs_dns.sauvegarder(config))
        self.assertEqual(serveurs_dns.sauvegardes()[self.CARTE]["fixe4"], ["1.1.1.1"])

    def test_valeur_abimee_gardee(self):
        for texte in ReglagesOrigineAbimes.ILLISIBLES[1:]:
            self.registre.clear()
            nom = originaux.nom_protege(demarrage.MEMOIRE)
            self.registre[nom] = texte
            self.assertRaises(originaux.Abimes, demarrage.lire_memoire)
            self.assertEqual(originaux.reprendre_protege(demarrage.MEMOIRE, demarrage._valide), {})
            gardees = [v for n, v in self.registre.items() if n.startswith(nom + "_abime_")]
            self.assertEqual(gardees, [texte])

    def test_refus_de_windows(self):
        refus = mock.Mock(side_effect=PermissionError(13, "refus"))
        with mock.patch.object(originaux, "ecrire_valeur", refus), \
                mock.patch.object(demarrage, "modifier") as modifier:
            self.proteger()  # noté, et l'application s'ouvre quand même
            with self.assertRaises(erreurs.SauvegardeImpossible):
                demarrage.appliquer([(souvenir("s")["element"], False)])
            config = {"guid": self.CARTE, "carte": "E", "fixe4": [], "fixe6": []}
            self.assertFalse(serveurs_dns.sauvegarder(config))
        modifier.assert_not_called()
        with mock.patch.object(originaux, "lire_valeur", refus):  # ni « rien », ni l'ancien fichier
            self.assertTrue(serveurs_dns.abimees())

    def test_compte_demande_a_windows(self):
        """Une variable modifiée ferait croire à un compte sans aucun réglage enregistré."""
        with mock.patch.object(originaux.systeme, "dossier_local", return_value="C:\\Users\\a"):
            avant = originaux.nom_protege(serveurs_dns.chemin_sauvegarde())
            with mock.patch.dict(os.environ, {"LOCALAPPDATA": "D:\\faux"}):
                self.assertEqual(originaux.nom_protege(serveurs_dns.chemin_sauvegarde()), avant)
        with mock.patch.object(originaux.systeme, "dossier_local", return_value="C:\\Users\\b"):
            self.assertNotEqual(originaux.nom_protege(serveurs_dns.chemin_sauvegarde()), avant)

    @unittest.skipUnless(sys.platform == "win32", "registre de Windows")
    def test_vrai_registre(self):
        mock.patch.stopall()
        import winreg
        essai = r"Software\k1rOuX\Essai"
        with mock.patch.object(originaux, "PROTEGES", essai):
            self.assertIsNone(originaux.lire_valeur("c:\\x\\é.json"))
            for texte in ("{}", json.dumps({"é": "x" * 50000})):
                originaux.ecrire_valeur("c:\\x\\é.json", texte)
                self.assertEqual(originaux.lire_valeur("c:\\x\\é.json"), texte)
            self.assertIsNone(originaux.lire_valeur("autre"))
        winreg.DeleteKeyEx(winreg.HKEY_LOCAL_MACHINE, essai, winreg.KEY_WOW64_64KEY, 0)


class ReglagesOrigineAbimes(unittest.TestCase):
    """Un fichier abîmé ne vide pas la liste, ne fait rien perdre et n'est jamais écrasé."""
    ILLISIBLES = ("", "{", "[]", '{"a": 1}', "\0" * 40)

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier = dossier.name
        self.memoire = os.path.join(self.dossier, "m.json")
        self.copie = os.path.join(self.dossier, "m_copie.json")
        registre_factice(self)
        for remplacement in (mock.patch.object(demarrage, "MEMOIRE", self.memoire),
                             mock.patch.object(demarrage, "cle_absente",
                                               lambda _, chemin: chemin.endswith("retire")),
                             mock.patch.object(erreurs, "DOSSIER", self.dossier),
                             mock.patch.object(erreurs, "FICHIER",
                                               os.path.join(self.dossier, "erreurs.log"))):
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def detecter(self):
        lu = json.dumps([{"n": "Actif", "c": "a.exe", "d": False}])
        with mock.patch.object(demarrage, "valeurs", return_value={}), \
                mock.patch.object(demarrage, "sous_cles", return_value=[]), \
                mock.patch.object(demarrage, "powershell",
                                  side_effect=lambda s, **_: lu if "Win32_Service" in s else "[]"), \
                mock.patch.object(os.path, "isdir", return_value=False):
            liste, manques = demarrage.detecter()
        return [e["nom"] for e in liste], manques

    def test_rien_d_enregistre(self):
        self.assertEqual(demarrage.lire_memoire(), {})
        self.assertEqual(self.detecter(), (["Actif"], []))

    def test_la_copie_prend_le_relais(self):
        """Fichiers d'une version précédente, pas encore repris."""
        for abime, autre in ((self.memoire, self.copie), (self.copie, self.memoire)):
            for texte in self.ILLISIBLES:
                originaux.ecrire(self.memoire, {"s": souvenir("s")})
                abimer(abime, texte)
                self.assertEqual(self.detecter(), (["Actif", "s"], []), (abime, texte))
        originaux.ecrire(self.memoire, {"s": souvenir("s")})
        os.remove(self.memoire)
        self.assertEqual(self.detecter(), (["Actif", "s"], []))

    def test_la_liste_reste_affichee(self):
        for texte in self.ILLISIBLES:
            abimer(self.memoire, texte)
            abimer(self.copie, texte)
            self.assertEqual(self.detecter(), (["Actif"], ["memoire"]), texte)

    def test_fichiers_abimes_conserves_au_changement_suivant(self):
        abimer(self.memoire, "abîmé 1")
        abimer(self.copie, "abîmé 2")
        with mock.patch.object(demarrage, "modifier") as modifier:
            total, echecs = demarrage.appliquer([(souvenir("s")["element"], False)])
        self.assertEqual((total, echecs, modifier.call_count), (1, [], 1))
        self.assertEqual(list(demarrage.lire_memoire()), ["s"])
        gardes = [n for n in os.listdir(self.dossier) if "_abime_" in n]
        textes = []
        for nom in gardes:
            with open(os.path.join(self.dossier, nom), encoding="utf-8") as fichier:
                textes.append(fichier.read())
        self.assertEqual(sorted(textes), ["abîmé 1", "abîmé 2"])

    def test_annuler_ne_touche_pas_au_fichier_abime(self):
        abimer(self.memoire)
        with mock.patch.object(demarrage, "modifier") as modifier:
            self.assertRaises(originaux.Abimes, demarrage.annuler)
        modifier.assert_not_called()
        self.assertEqual(os.listdir(self.dossier), ["m.json"])

    def test_rien_n_est_modifie_sans_enregistrement(self):
        for panne in ("ecrire_protege", "reprendre_protege"):
            with mock.patch.object(originaux, panne, side_effect=PermissionError), \
                    mock.patch.object(demarrage, "modifier") as modifier:
                with self.assertRaises(erreurs.SauvegardeImpossible):
                    demarrage.appliquer([(souvenir("s")["element"], False)])
            modifier.assert_not_called()

    def test_logiciel_desinstalle_depuis(self):
        """Ni montré, ni source d'une erreur sans fin à chaque annulation."""
        demarrage.ecrire_memoire({"s": souvenir("s"), "retire": souvenir("retire")})
        self.assertEqual(self.detecter(), (["Actif", "s"], []))
        for type_, code, oublie in (("service", 1060, True), ("tache", 2, True),
                                    ("service", 5, False), ("tache", None, False),
                                    ("service", None, False)):
            demarrage.ecrire_memoire({"a": souvenir("a", type_)})
            panne = erreurs.EchecWindows("x", code)
            with mock.patch.object(demarrage, "modifier", side_effect=panne):
                total, echecs = demarrage.annuler()
            self.assertEqual((total, len(echecs)), (1, 0 if oublie else 1), (type_, code))
            self.assertEqual(demarrage.lire_memoire() == {}, oublie)

    def test_une_entree_illisible_ne_bloque_pas_les_autres(self):
        demarrage.ecrire_memoire({"a": souvenir("a"), "b": souvenir("b")})
        with mock.patch.object(demarrage, "modifier", side_effect=[ValueError("x"), None]):
            total, echecs = demarrage.annuler()
        self.assertEqual((total, [nom for nom, _ in echecs]), (2, ["a"]))
        self.assertEqual(list(demarrage.lire_memoire()), ["a"])  # réessayable


class MasquerMicrosoft(unittest.TestCase):
    """« Masquer les éléments Microsoft », cochée à l'ouverture, ne cache que ce qui est sûrement
    de Microsoft : un programme d'un autre éditeur ne doit jamais disparaître de la liste."""
    S32 = "C:\\Windows\\System32\\"
    MS = "Microsoft Corporation"
    SIGNATURE = "CN=Microsoft Corporation, O=Microsoft Corporation, L=Redmond, S=Washington, C=US"
    ONEDRIVE = r"C:\Users\a\AppData\Local\Microsoft\OneDrive\OneDrive.exe"

    def setUp(self):
        outils = "svchost rundll32 cmd regsvr32 msiexec conhost taskhostw spoolsv userinit".split()
        # éditeur et nom d'origine, inscrits dans chaque fichier
        self.fichiers = {self.S32 + nom + ".exe": (self.MS, nom + ".exe.mui") for nom in outils}
        self.fichiers.update({"C:\\Windows\\explorer.exe": (self.MS, "EXPLORER.EXE.MUI"),
                              self.S32 + "windows.dll": (self.MS, "windows.dll"),
                              self.S32 + "mscoree.dll": (self.MS, "mscoree.dll"),
                              self.ONEDRIVE: (self.MS, "OneDrive.exe"),
                              r"C:\Acme\a.exe": ("Acme", ""), r"C:\Acme\a.dll": ("Acme", ""),
                              r"C:\x\faux.exe": (self.MS, ""), r"C:\x\faux.dll": (self.MS, "")})
        self.registre, self.signatures = {}, {self.ONEDRIVE: ("Valid", self.SIGNATURE)}
        self.verifies, self.raccourci = [], {}

    def powershell(self, script, **variables):
        if "Get-ScheduledTask" in script:
            return json.dumps(self.taches)
        if "Win32_Service" in script:
            return json.dumps(self.services)
        if "CreateShortcut" in script:
            return json.dumps(self.raccourci)
        if "Get-AuthenticodeSignature" in script:
            demandes = variables["F"].split("|")
            self.verifies += demandes
            return json.dumps([{"f": f, "etat": self.signatures[f][0], "sujet": self.signatures[f][1]}
                               for f in demandes if f in self.signatures])
        return "{}"

    def detecter(self, taches=(), services=(), memoire=None):
        """{nom : (éditeur, caché quand la case est cochée)}"""
        def champ(chemin, nom="CompanyName"):
            return self.fichiers.get(chemin, ("", ""))[nom != "CompanyName"]

        def valeurs(ruche, chemin):
            return demarrage.Valeurs(self.registre.get((ruche, chemin), self.registre.get(chemin, {})))

        self.taches = [{"n": f"t{i}", "p": "\\Microsoft\\Windows\\", "c": commande, "g": suite,
                        "m": 1, "a": True, "k": "", **autres}
                       for i, (commande, suite, autres) in enumerate(taches)]
        self.services = [{"n": nom, "c": commande, "d": False} for nom, commande in services]
        with mock.patch.object(demarrage, "powershell", side_effect=self.powershell), \
                mock.patch.object(demarrage, "valeurs", side_effect=valeurs), \
                mock.patch.object(demarrage, "sous_cles",
                                  side_effect=lambda _, c: self.registre.get("cles " + c, [])), \
                mock.patch.object(demarrage, "cle_absente", return_value=False), \
                mock.patch.object(demarrage, "editeur", side_effect=champ), \
                mock.patch.object(demarrage, "lire_memoire", return_value=memoire or {}), \
                mock.patch.object(systeme, "dossier_systeme", return_value=self.S32[:-1]), \
                mock.patch.object(systeme, "dossier_windows", return_value="C:\\Windows"), \
                mock.patch.object(os.path, "isfile", side_effect=self.fichiers.__contains__), \
                mock.patch.object(os.path, "isdir", return_value=False):
            liste, manques = demarrage.detecter()
        self.assertEqual(manques, [])
        return {e["nom"]: (e["editeur"], e["microsoft"]) for e in liste}

    def tache(self, commande, suite="", **autres):
        return self.detecter(taches=[(commande, suite, autres)])["t0"]

    def test_programmes_de_microsoft_caches(self):
        self.fichiers[self.S32.upper() + "TASKHOSTW.EXE"] = (self.MS, "")
        for commande, suite in ((self.S32 + "taskhostw.exe", ""), (self.S32 + "taskhostw.exe", "/turn 5"),
                                ("taskhostw.exe", "SYSTEM"), (self.S32.upper() + "TASKHOSTW.EXE", ""),
                                (self.S32 + "rundll32.exe", "windows.dll,Nettoyer"),
                                ("rundll32.exe", f'/d "{self.S32}windows.dll",#1'),
                                (self.ONEDRIVE, "/background"), (f'"{self.ONEDRIVE}"', "")):
            with self.subTest(commande + " " + suite):
                self.assertEqual(self.tache(commande, suite), (self.MS, True))

    def test_programme_lance_par_un_outil_de_windows(self):
        """Même rangé dans le dossier « Microsoft » des tâches, où tout programme peut se placer."""
        self.fichiers.update({r"C:\x\update.exe": (self.MS, "Cmd.Exe.MUI"),  # copie de cmd.exe
                              "perdu.exe": (self.MS, ""), r"C:\x\rundll32.exe": (self.MS, "")})
        self.signatures.update(dict.fromkeys((r"C:\x\update.exe", "perdu.exe"),
                                             ("Valid", self.SIGNATURE)))
        for commande, suite in (
                (self.S32 + "cmd.exe", "/c start a"), ("cmd.exe", ""), (self.S32 + "regsvr32.exe", "/s a"),
                (self.S32 + "msiexec.exe", "/i http://x/a"), (self.S32 + "conhost.exe", "--headless a"),
                (self.S32 + "rundll32.exe", r"C:\Acme\a.dll,Lancer"),
                (self.S32 + "rundll32.exe", "windows.dll,Lancer a.exe"),
                (self.S32 + "taskhostw.exe", r"-lancer=C:\Acme\a.exe"),
                (self.S32 + "taskhostw.exe", "a.vbs"), (self.ONEDRIVE, r"\\serveur\a"),
                (r"C:\x\update.exe", "/c a"), (r"C:\x\rundll32.exe", "windows.dll,Lancer"),
                (r"C:\Acme\a.exe", ""), ("perdu.exe", ""), ("", "")):
            with self.subTest(commande + " " + suite):
                self.assertFalse(self.tache(commande, suite)[1])
        self.assertEqual(self.tache(self.S32 + "regsvr32.exe", "/s a")[0], "")
        self.assertEqual(self.tache(self.S32 + "rundll32.exe", r"C:\Acme\a.dll,Lancer")[0], "Acme")

    def test_commande_entiere_d_une_tache(self):
        """« regsvr32.exe » seul ne dirait pas quel programme est lancé."""
        for commande, suite, attendu in ((self.S32 + "regsvr32.exe", r"/s C:\Acme\a.dll", None),
                                         (r"C:\Acme\a.exe", "", r"C:\Acme\a.exe")):
            with mock.patch.object(demarrage, "reconnaitre"), mock.patch.object(
                    demarrage, "powershell", return_value=json.dumps(
                        [{"n": "a", "p": "\\", "c": commande, "g": suite, "m": 1, "a": True}])):
                self.assertEqual(demarrage.lire_taches()[0]["fichier"],
                                 attendu or f"{commande} {suite}")

    def test_plusieurs_actions(self):
        """La liste ne montre que la première : la seconde peut lancer n'importe quoi."""
        self.assertEqual(self.tache(self.S32 + "taskhostw.exe", m=2), (self.MS, False))

    def test_editeur_ecrit_dans_le_fichier_sans_preuve(self):
        """N'importe quel programme peut écrire « Microsoft Corporation » dans son fichier."""
        faux = r"C:\x\faux.exe"
        for signature, cache in (
                (None, False), (("NotSigned", ""), False), (("HashMismatch", self.SIGNATURE), False),
                (("Valid", "CN=Acme, O=Acme, C=FR"), False),
                (("Valid", 'CN=Acme, O="x, O=Microsoft Corporation, y", C=FR'), False),
                (("Valid", "CN=Acme, O=Microsoft Corporation Ltd, C=FR"), False),
                (("Valid", "CN=Microsoft Windows Hardware Compatibility Publisher, "
                           "O=Microsoft Corporation, C=US"), False),
                (("Valid", "CN=Microsoft Windows, O=Microsoft Corporation, C=US"), True)):
            with self.subTest(signature):
                self.signatures = {faux: signature} if signature else {}
                self.assertEqual(self.tache(faux), (self.MS, cache))
        self.signatures = {}
        for sous_dossier in (self.S32 + "Tasks\\", "C:\\Windows\\Temp\\", "C:\\Windows \\System32\\",
                             self.S32 + "..\\Temp\\"):  # tout le monde peut écrire dans certains
            self.fichiers[sous_dossier + "a.exe"] = (self.MS, "")
            self.assertEqual(self.tache(sous_dossier + "a.exe"), (self.MS, False), sous_dossier)

    def test_signature_demandee_seulement_quand_elle_compte(self):
        """Chaque vérification prend du temps : pas pour les nombreux programmes de Windows."""
        self.detecter(taches=[(c, "", {}) for c in (self.S32 + "taskhostw.exe", r"C:\Acme\a.exe",
                                                    self.ONEDRIVE, r"C:\x\faux.exe")])
        self.assertEqual(sorted(self.verifies), sorted([self.ONEDRIVE, r"C:\x\faux.exe"]))
        self.verifies.clear()
        self.assertEqual(self.tache(self.S32 + "taskhostw.exe"), (self.MS, True))
        self.assertEqual(self.verifies, [])

    def test_service_heberge_par_svchost(self):
        hote = self.S32 + "svchost.exe -k netsvcs -p"
        services = r"SYSTEM\CurrentControlSet\Services"
        self.registre.update({
            services + r"\Acme\Parameters": {"ServiceDll": r"C:\Acme\a.dll"},
            services + r"\Ancien": {"ServiceDll": r"C:\Acme\a.dll"},
            services + r"\Windows\Parameters": {"ServiceDll": self.S32 + "windows.dll"},
            services + r"\Faux\Parameters": {"ServiceDll": r"C:\x\faux.dll"},
            services + r"\Compte\Parameters": {"ServiceDll": self.S32 + "windows.dll"},
            services + r"\Compte_3f2a1": {"Type": 0xE0},  # propre à un compte : le modèle répond
            services + r"\Copie\Parameters": {"ServiceDll": self.S32 + "windows.dll"},
            services + r"\Copie_3f2a1": {"Type": 0x20},
            services + r"\Outil\Parameters": {"ServiceDll": self.S32 + "windows.dll"}})
        noms = ("Acme", "Ancien", "Windows", "Faux", "Compte_3f2a1", "Copie_3f2a1", "Muet")
        lus = self.detecter(services=[(nom, hote) for nom in noms] + [
            ("Spooler", self.S32 + "spoolsv.exe"), ("Autre", r'"C:\Acme\a.exe" /service'),
            ("Outil", self.S32 + "msiexec.exe /i a")])
        self.assertEqual(lus, {
            "Acme": ("Acme", False), "Ancien": ("Acme", False), "Windows": (self.MS, True),
            "Faux": (self.MS, False), "Compte_3f2a1": (self.MS, True), "Copie_3f2a1": ("", False),
            "Muet": ("", False), "Spooler": (self.MS, True), "Autre": ("Acme", False),
            "Outil": ("", False)})

    def test_noms_du_registre_sans_tenir_compte_des_majuscules(self):
        """Le vrai service EventLog restait affiché : Windows y écrit « ServiceDLL »."""
        services, hote = r"SYSTEM\CurrentControlSet\Services", self.S32 + "svchost.exe -k a -p"
        dll = self.S32 + "wevtsvc.dll"
        self.fichiers[dll] = (self.MS, "")
        self.registre.update({
            services + r"\EventLog\Parameters": {"ServiceDLL": r"%SystemRoot%\System32\wevtsvc.dll"},
            services + r"\Acme\Parameters": {"SERVICEDLL": r"C:\Acme\a.dll"},
            r"Software\Classes\CLSID\{X}": {"AppId": "{A}"},
            r"Software\Classes\AppID\{A}": {"localservice": "EventLog"}})
        with mock.patch.dict(os.environ, {"SystemRoot": r"C:\Windows"}), \
                mock.patch.object(os.path, "expandvars", ntpath.expandvars):
            self.assertEqual(self.detecter(services=[("EventLog", hote), ("Acme", hote)]),
                             {"EventLog": (self.MS, True), "Acme": ("Acme", False)})
            self.assertEqual(self.tache("", k="{X}"), (self.MS, True))
            with mock.patch.object(demarrage, "valeurs", return_value=demarrage.Valeurs(
                    ServiceDLL=dll)), mock.patch.object(systeme, "de_windows", return_value=True):
                self.assertEqual(demarrage.lance(hote, "EventLog"), (dll, ""))  # pour « Détails »

    def test_programme_desactive_sous_un_nom_ecrit_autrement(self):
        """Il paraissait activé, et « Annuler » n'aurait pas remis son réglage d'origine."""
        desactive = bytes([3]) + bytes(11)
        self.registre.update({("HKCU", demarrage.CV + r"\Run"): {"Acme": r"C:\Acme\a.exe"},
                              ("HKCU", demarrage.APPROUVE + "Run"): {"ACME": desactive}})

        def valeurs(ruche, chemin):
            return demarrage.Valeurs(self.registre.get((ruche, chemin), {}))

        with mock.patch.object(demarrage, "valeurs", valeurs), \
                mock.patch.object(demarrage, "lire_taches", return_value=[]), \
                mock.patch.object(demarrage, "lire_services", return_value=[]), \
                mock.patch.object(demarrage, "lire_memoire", return_value={}), \
                mock.patch.object(demarrage, "sous_cles", return_value=[]), \
                mock.patch.object(demarrage, "completer_editeurs"), \
                mock.patch.object(os.path, "isdir", return_value=False):
            (lu,), _ = demarrage.detecter()
            self.assertEqual((lu["nom"], lu["actif"]), ("Acme", False))
            self.assertEqual(demarrage.etat_initial(lu), desactive.hex())

    def test_valeurs_gardent_les_vrais_noms(self):
        lues = demarrage.Valeurs(ServiceDLL=1, Autre=2)
        self.assertEqual((list(lues), lues["servicedll"], lues.get("AUTRE")),
                         (["ServiceDLL", "Autre"], 1, 2))
        self.assertTrue("serviceDll" in lues and "Absent" not in lues)
        self.assertEqual((lues.get("Absent"), lues.get("Absent", 0)), (None, 0))
        self.assertRaises(KeyError, lambda: lues["Absent"])
        self.assertEqual(demarrage.Valeurs(a=1, A=2).get("A"), 2)  # le nom exact d'abord

    @unittest.skipUnless(sys.platform == "win32", "vrai registre de Windows")
    def test_vrai_service_eventlog(self):
        if not demarrage.valeurs("HKLM", demarrage.SERVICES + r"\EventLog\Parameters"):
            self.skipTest("service absent")
        self.assertEqual(demarrage.nom_court(demarrage.bibliotheque_service("EventLog")),
                         "wevtsvc.dll")

    def test_service_desactive_relu(self):
        """Enregistré par une version précédente, qui le croyait de Microsoft."""
        ancien = souvenir("Acme")
        ancien["element"].update(fichier=self.S32 + "svchost.exe -k a", editeur=self.MS, microsoft=True)
        self.registre[r"SYSTEM\CurrentControlSet\Services\Acme\Parameters"] = {
            "ServiceDll": r"C:\Acme\a.dll"}
        self.assertEqual(self.detecter(memoire={"Acme": ancien}), {"Acme": ("Acme", False)})

    def test_composant_appele_par_une_tache(self):
        base, tache = r"Software\Classes\CLSID\{X}", {"k": "{X}"}
        systeme_, compte = ("HKLM", base + r"\InprocServer32"), ("HKCU", base + r"\InprocServer32")
        self.registre[systeme_] = {"": self.S32 + "windows.dll"}
        self.assertEqual(self.tache("", **tache), (self.MS, True))
        self.registre[compte] = {"": r"C:\Acme\a.dll"}  # celui du compte passe avant
        self.assertEqual(self.tache("", **tache), ("Acme", False))
        del self.registre[compte]
        self.registre[systeme_] = {"": self.S32 + "mscoree.dll"}  # .NET : l'outil, pas le programme
        self.assertEqual(self.tache("", **tache), ("", False))
        del self.registre[systeme_]
        self.assertEqual(self.tache("", **tache), ("", False))
        services = r"SYSTEM\CurrentControlSet\Services"
        self.registre.update({("HKLM", base): {"AppID": "{A}"},
                              r"Software\Classes\AppID\{A}": {"LocalService": "S"},
                              services + r"\S": {"ImagePath": self.S32 + "spoolsv.exe"}})
        self.assertEqual(self.tache("", **tache), (self.MS, True))
        self.registre[services + r"\S\Parameters"] = {"ServiceDll": r"C:\Acme\a.dll"}
        self.assertEqual(self.tache("", **tache), ("Acme", False))

    def test_application_du_store(self):
        noms = {"Microsoft.Todos_8wekyb3d8bbwe": True, "MicrosoftWindows.Client_cw5n1h2txyewy": True,
                "Microsoft.Faux_abcdefghjkmnp": False, "Acme_8wekyb3d8bbwf": False}
        self.registre["cles " + demarrage.STORE] = list(noms)
        for paquet in noms:
            self.registre[f"cles {demarrage.STORE}\\{paquet}"] = ["Id"]
            self.registre[f"{demarrage.STORE}\\{paquet}\\Id"] = {"State": 2}
        self.assertEqual({nom: cache for nom, (_, cache) in self.detecter().items()},
                         {paquet.split("_")[0]: cache for paquet, cache in noms.items()})

    def test_ouverture_de_session(self):
        cle = demarrage.WINLOGON
        self.registre[cle] = {"Shell": "explorer.exe", "Userinit": self.S32 + "userinit.exe,"}
        self.assertEqual(self.detecter(), {"Shell": (self.MS, True), "Userinit": (self.MS, True)})
        for shell, userinit in (("explorer.exe a.exe", self.S32 + r"userinit.exe,C:\Acme\a.exe"),
                                ("explorer.exe, a.exe", self.S32 + r"userinit.exe, C:\Acme\a.exe,"),
                                (r"C:\Acme\a.exe", r"C:\Acme\a.exe,")):
            self.registre[cle] = {"Shell": shell, "Userinit": userinit}
            self.assertFalse(any(cache for _, cache in self.detecter().values()), shell)

    def test_raccourci(self):
        lien = r"C:\Demarrage\a.lnk"
        for cible, suite, attendu in ((r"C:\Acme\a.exe", "", ("Acme", False)),
                                      (self.ONEDRIVE, "/background", (self.MS, True)),
                                      (self.S32 + "conhost.exe", "a", ("", False)), ("", "", ("", False))):
            self.raccourci = {"cible": cible, "arguments": suite}
            element = demarrage.element("approuve", "a.lnk", lien, True, sous="StartupFolder")
            with mock.patch.object(demarrage, "element", return_value=element):
                self.registre[demarrage.CV + r"\Run"] = {"a.lnk": lien}
                self.assertEqual(self.detecter(), {"a.lnk": attendu}, cible)

    def test_signature_illisible(self):
        """Dans le doute, l'élément reste affiché."""
        with mock.patch.object(demarrage, "interroger", return_value={}):
            self.assertEqual(self.tache(self.ONEDRIVE), (self.MS, False))

    def test_details_d_accord_avec_la_liste(self):
        """Le même programme, le même éditeur : la bibliothèque, pas svchost.exe ni rundll32.exe."""
        cle_service = r"SYSTEM\CurrentControlSet\Services\Acme\Parameters"
        for type_, commande, attendu in (
                ("service", self.S32 + "svchost.exe -k a", (r"C:\Acme\a.dll", False, "Acme")),
                ("tache", self.S32 + r"rundll32.exe C:\Acme\a.dll,Lancer",
                 (r"C:\Acme\a.dll", False, "Acme")),
                ("tache", self.S32 + "regsvr32.exe /s a", (self.S32 + "regsvr32.exe", True, ""))):
            element = {"type": type_, "nom": "Acme", "chemin": "\\", "fichier": commande, "editeur": ""}
            with mock.patch.object(demarrage, "interroger", return_value={}), \
                    mock.patch.object(demarrage, "valeurs", side_effect=lambda _, chemin: {
                        cle_service: {"ServiceDll": r"C:\Acme\a.dll"}}.get(chemin, {})), \
                    mock.patch.object(demarrage, "fichier_reel", side_effect=lambda f: f), \
                    mock.patch.object(demarrage, "editeur", side_effect=lambda f, champ="": (
                        self.fichiers.get(f, ("",))[0])), \
                    mock.patch.object(systeme, "dossier_systeme", return_value=self.S32[:-1]), \
                    mock.patch.object(systeme, "dossier_windows", return_value="C:\\Windows"), \
                    mock.patch.object(os.path, "isfile", side_effect=self.fichiers.__contains__):
                infos, _ = demarrage.details(element)
            self.assertEqual((infos["fichier"], infos["relais"], infos["editeur"]), attendu)

    @unittest.skipUnless(sys.platform == "win32", "fichiers de Windows")
    def test_vrais_fichiers(self):
        elements = [demarrage.element("tache", "a", commande, True) for commande in (
            "explorer.exe", "rundll32.exe shell32.dll,A", "explorer.exe a", "cmd.exe /c a",
            f'"{sys.executable}"')]
        demarrage.reconnaitre([(e, e["fichier"]) for e in elements])
        self.assertEqual([e["microsoft"] for e in elements], [True, True, False, False, False])

    @unittest.skipUnless(sys.platform == "win32", "signatures de Windows")
    def test_vraies_signatures(self):
        outil = systeme.outil("powershell")
        self.assertEqual(demarrage.signes_microsoft({outil, sys.executable, r"C:\absent.exe"}), {outil})


class DetailsDemarrage(unittest.TestCase):
    def test_tache_sans_commande_montre_le_composant(self):
        element = {"type": "tache", "nom": "KeyPreGenTask", "chemin": "\\Microsoft\\",
                   "fichier": "", "editeur": "", "actif": True}
        with tempfile.TemporaryDirectory() as dossier:
            bibliotheque = os.path.join(dossier, "ngc.dll")
            open(bibliotheque, "w").close()
            with mock.patch.object(demarrage, "interroger", side_effect=[
                    {"description": "Clé", "commande": " ", "classe": "{X}"},
                    {"etat": "Valid", "sujet": "CN=Microsoft Windows, O=Microsoft"}]), \
                    mock.patch.object(demarrage, "composant", return_value=bibliotheque):
                infos, fichier = demarrage.details(element)
            self.assertEqual(fichier, bibliotheque)
        self.assertEqual(infos["signature"], ("Microsoft Windows", "Valid"))
        self.assertEqual(infos["emplacement"], "\\Microsoft\\KeyPreGenTask")
        _, description, essentiel, technique = demarrage.lignes_details("fr", element, infos)
        self.assertEqual(description, "Clé")
        self.assertIn(("det_signature", "ok", "✅ Valide — Microsoft Windows",
                       langues.t("fr", "sig_valide_aide")), essentiel)
        self.assertIn(("det_composant", "", "{X}", ""), technique)

    def test_application_du_store(self):
        element = {"type": "store", "nom": "FACEBOOK.317", "fichier": "StartupID", "editeur": "",
                   "actif": False, "chemin": demarrage.STORE + "\\FACEBOOK.317_abc\\StartupID"}
        lu = {"titre": "ms-resource:AppName", "description": "FACEBOOK.317",
              "editeur": "Meta", "dossier": ""}
        with mock.patch.object(demarrage, "interroger", return_value=lu):
            infos, _ = demarrage.details(element)
        self.assertEqual((infos["description"], infos["editeur"]), ("FACEBOOK.317", "Meta"))
        self.assertEqual(infos["emplacement"], "FACEBOOK.317_abc")

    def test_liste_aussi_complete_que_les_details(self):
        def reponse(script, **_):
            if "Get-ScheduledTask" in script:
                return json.dumps([{"n": "KeyPreGenTask", "p": "\\Microsoft\\", "c": "", "g": "",
                                    "m": 1, "a": True, "k": "{X}"}])
            if "Get-AppxPackage" in script:
                return json.dumps({"FACEBOOK.317_abc": "Meta"})
            return "[]"

        def cles(_, chemin):
            return {demarrage.STORE: ["FACEBOOK.317_abc"],
                    demarrage.STORE + "\\FACEBOOK.317_abc": ["StartupID"]}.get(chemin, [])

        def lecture(_, chemin):
            return {"State": 2} if chemin.endswith("StartupID") else {}

        with mock.patch.object(demarrage, "powershell", side_effect=reponse), \
                mock.patch.object(demarrage, "sous_cles", side_effect=cles), \
                mock.patch.object(demarrage, "valeurs", side_effect=lecture), \
                mock.patch.object(demarrage, "composant", return_value="C:\\x\\ngc.dll"), \
                mock.patch.object(demarrage, "editeur", return_value="Microsoft Corporation"), \
                mock.patch.object(demarrage, "lire_memoire", return_value={}), \
                mock.patch.object(os.path, "isdir", return_value=False):
            liste, erreurs = demarrage.detecter()
        trouves = {e["nom"]: e for e in liste}
        self.assertEqual(erreurs, [])
        self.assertEqual(trouves["KeyPreGenTask"]["fichier"], "C:\\x\\ngc.dll")
        self.assertEqual(trouves["KeyPreGenTask"]["editeur"], "Microsoft Corporation")
        self.assertEqual(trouves["FACEBOOK.317"]["editeur"], "Meta")

    def test_powershell_bloque(self):
        expire = demarrage.subprocess.TimeoutExpired("powershell", 60)
        with mock.patch.object(demarrage.subprocess, "run", side_effect=expire):
            with self.assertRaises(OSError):
                demarrage.powershell("Get-Date")
            self.assertEqual(demarrage.interroger("Get-Date"), {})

    def test_lecture_en_arriere_plan(self):
        element = {"type": "service", "nom": "S", "fichier": "a.exe", "editeur": "E",
                   "actif": True}
        for ligne in demarrage.lignes_details("fr", element, {}, en_cours=True)[2][1:]:
            self.assertIn("Recherche", ligne[2])
        lecture = demarrage.Lecture(element)
        with mock.patch.object(demarrage, "details", return_value=({"x": 1}, "f")):
            lecture.run()
        self.assertEqual(lecture.resultat, ({"x": 1}, "f"))
        with mock.patch.object(demarrage, "details", side_effect=ValueError):
            lecture.run()
        self.assertEqual(lecture.resultat, ({"editeur": "E"}, ""))

    def test_informations_absentes(self):
        element = {"type": "service", "nom": "Inconnu", "fichier": "", "editeur": "",
                   "actif": False}
        with mock.patch.object(demarrage, "interroger", return_value={}), \
                mock.patch.object(demarrage, "valeurs", return_value={}):
            infos, fichier = demarrage.details(element)
        self.assertEqual(fichier, "")
        avis, description, essentiel, technique = demarrage.lignes_details("fr", element, infos)
        self.assertEqual((avis, description), ([], "—"))
        self.assertIn(("det_fichier", "", "Introuvable", ""), technique)
        # la même absence s'écrit partout pareil, sans ligne vide ni valeur inventée
        self.assertEqual({ligne[2] for ligne in essentiel[1:]}, {"—"})
        self.assertIn(("det_droits", "", "—", ""), technique)

    def lignes(self, element=None, **infos):
        """{titre : (couleur, valeur, explication)} de la fenêtre « Détails », en français."""
        element = {"type": "approuve", "nom": "Outil", "fichier": "", "editeur": "", "actif": True,
                   "ruche": "HKCU", "sous": "Run", **(element or {})}
        avis, description, essentiel, technique = demarrage.lignes_details("fr", element, infos)
        return avis, description, {titre: suite for titre, *suite in essentiel + technique}

    def test_signature_expliquee(self):
        """Absente, fausse ou illisible : trois cas différents, jamais confondus."""
        for signature, couleur, debut, alerte in (
                (("Éditeur", "Valid"), "ok", "✅ Valide — Éditeur", False),
                (("", "NotSigned"), "", "🔵 ", False),
                (("Éditeur", "HashMismatch"), "alerte", "⚠️ ", True),
                (("", "HashMismatch"), "alerte", "⚠️ ", True),
                (("Éditeur", "NotTrusted"), "alerte", "⚠️ ", True),
                (("", "UnknownError"), "", "🔵 ", False),
                (("", "inconnu"), "", "🔵 ", False)):
            with self.subTest(signature):
                avis, _, lignes = self.lignes(signature=signature)
                self.assertEqual(lignes["det_signature"][0], couleur)
                self.assertTrue(lignes["det_signature"][1].startswith(debut))
                self.assertEqual(any("⚠️" in a for a in avis), alerte)
                if debut == "🔵 ":  # sans alarmer, avec un conseil
                    self.assertTrue(lignes["det_signature"][2].startswith("💡 "))
        self.assertEqual(self.lignes()[2]["det_signature"], ["", "—", ""])

    def test_programme_lance_par_un_outil_de_windows(self):
        """La bonne signature de cmd.exe ne dit rien du programme écrit dans la commande."""
        systeme32 = r"C:\Windows\System32"
        for fichier, suite, relais in (
                (systeme32 + r"\cmd.exe", r"/c C:\x\a.bat", True),
                (systeme32 + r"\rundll32.exe", r"C:\x\a.dll,Lancer a.exe", True),
                (systeme32 + r"\regsvr32.exe", "/s a.dll", True),
                (systeme32 + r"\inconnu.exe", "/lancer a.exe", True),
                (systeme32 + r"\inconnu.exe", "/discret", False),
                (systeme32 + r"\mscoree.dll", "", True),
                (systeme32 + r"\cmd.exe", "", False),
                (r"C:\x\a.exe", r"--discret C:\x\a.txt", False)):
            with self.subTest(fichier + suite):
                self.assertEqual(demarrage.est_relais(fichier, suite), relais)
        _, description, lignes = self.lignes(
            relais=True, fichier=systeme32 + r"\cmd.exe", signature=("Microsoft Windows", "Valid"),
            produit="Interpréteur de commandes", logiciel="Windows", editeur="")
        couleur, valeur, aide = lignes["det_signature"]
        self.assertEqual((couleur, valeur[0]), ("", "🔵"))
        self.assertIn("cmd.exe", aide)
        self.assertNotIn("det_logiciel", lignes)
        self.assertEqual((description, lignes["det_editeur"][1]), ("—", "—"))

    def test_moment_du_lancement(self):
        def etat(element, **infos):
            return self.lignes(element, **infos)[2]["det_etat"][1]

        texte = functools.partial(langues.t, "fr")
        tache, connexion, demarre = {"type": "tache"}, "MSFT_TaskLogonTrigger", "MSFT_TaskBootTrigger"
        for element, declencheurs, attendu in (
                ({}, (), ["moment_session"]),
                ({"ruche": "HKLM"}, (), ["moment_tous"]),
                ({"type": "lecture", "chemin": r"X\RunOnce"}, (), ["moment_unique"]),
                ({"type": "service"}, (), ["moment_demarrage"]),
                ({"type": "service", "differe": True}, (), ["moment_differe"]),
                (tache, (), []),
                (tache, (connexion,), ["moment_ouverture"]),
                (tache, (demarre,), ["moment_demarrage"]),
                (tache, (connexion, demarre), ["moment_deux"]),
                (tache, (connexion, "MSFT_TaskDailyTrigger"), ["moment_ouverture", "moment_autres"])):
            with self.subTest(element, declencheurs=declencheurs):
                suite = " • ".join(texte(c) for c in attendu)
                self.assertEqual(etat(element, declencheurs=set(declencheurs)),
                                 texte("det_actif") + (f" — {suite}" if suite else ""))
        # un élément désactivé ne se lance pas : rien sur le moment
        self.assertEqual(etat({"actif": False}), texte("det_inactif"))

    def test_droits_reconnus_sans_la_langue(self):
        """« Système » se dit autrement en allemand : son identifiant, lui, ne change pas."""
        for lu, attendu in (({"compte": "Système", "sid": "S-1-5-18", "niveau": "Limited"},
                             "droits_systeme"),
                            ({"compte": "LocalSystem"}, "droits_systeme"),
                            ({"compte": r"NT AUTHORITY\LocalService"}, "droits_limites"),
                            ({"compte": "Réseau", "sid": "S-1-5-20"}, "droits_limites"),
                            ({"compte": "Léa", "niveau": "Highest"}, "droits_max"),
                            ({"compte": "Léa", "niveau": "Limited"}, "droits_compte"),
                            ({"compte": r".\Service"}, r".\Service"), ({}, "")):
            self.assertEqual(demarrage.droits(lu), attendu, lu)

    def test_derniere_execution(self):
        """Windows rend l'année 1999 pour une tâche jamais lancée."""
        self.assertEqual(demarrage.moment_lu("2026-12-30 21:05"), datetime(2026, 12, 30, 21, 5))
        for texte in ("1999-11-30 00:00", "", "30/12/2026"):
            self.assertIsNone(demarrage.moment_lu(texte))
        tache = {"type": "tache"}
        self.assertEqual(self.lignes(tache)[2]["det_derniere"][1], "—")
        self.assertIn("21:05", self.lignes(
            tache, derniere=datetime(2026, 12, 30, 21, 5))[2]["det_derniere"][1])

    def test_description_toujours_affichee(self):
        """« — » ou le texte, y compris quand il répète le nom : jamais de ligne absente."""
        for infos, attendu in (({}, "—"), ({"produit": "Outil"}, "Outil"),
                               ({"produit": "Horloge de bureau"}, "Horloge de bureau"),
                               ({"produit": "a", "description": "Du service"}, "Du service")):
            self.assertEqual(self.lignes(**infos)[1], attendu)

    def test_meme_chemin_ecrit_une_fois(self):
        chemin = r"C:\x\a.exe"
        self.assertNotIn("det_commande", self.lignes(fichier=chemin, commande=f'"{chemin}"')[2])
        self.assertIn("det_commande", self.lignes(fichier=chemin, commande=f'"{chemin}" -q')[2])

    def test_informations_du_fichier(self):
        with tempfile.TemporaryDirectory() as dossier:
            fichier = os.path.join(dossier, "a.exe")
            with open(fichier, "wb") as f:
                f.write(bytes(2048))
            os.utime(fichier, (1_767_225_600,) * 2)
            with mock.patch.object(demarrage, "interroger", return_value={
                    "etat": "NotSigned", "sujet": ""}):
                infos, trouve = demarrage.details({
                    "type": "approuve", "nom": "a", "fichier": f'"{fichier}"', "editeur": "",
                    "actif": True, "ruche": "HKLM", "sous": "Run"})
        self.assertEqual((trouve, infos["taille"]), (fichier, 2048))
        self.assertEqual(infos["date"], datetime.fromtimestamp(1_767_225_600))
        self.assertEqual(infos["signature"], ("", "NotSigned"))
        self.assertFalse(infos["relais"])


class Progression(unittest.TestCase):
    def test_tailles_de_telechargement(self):
        valeurs = []
        coeur = core.CoreMaintenance(log=lambda *_: None, progress=valeurs.append, langue="fr")
        blocs = [b"  1024 KB /  4.00 MB\r", b"  2.00 MB / 4.00 MB\r",
                 b"  4.00 MB / 4.00 MB\r", b""]
        with mock.patch.object(core.subprocess, "Popen") as popen:
            processus = popen.return_value.__enter__.return_value
            processus.stdout.read1.side_effect = list(blocs)
            coeur.suivi_octets = True
            coeur._executer(["winget"], "utf-8")
            self.assertEqual(valeurs, [25, 50, -1])
            del valeurs[:]
            processus.stdout.read1.side_effect = list(blocs)
            coeur.suivi_octets = False  # les autres commandes ne sont pas concernées
            coeur._executer(["autre"], "utf-8")
            self.assertEqual(valeurs, [])


class ProgressionDesMisesAJour(unittest.TestCase):
    def mettre_a_jour(self, *noms):
        valeurs = []
        coeur = core.CoreMaintenance(log=lambda *_: None, progress=valeurs.append, langue="fr")
        tableau = ["Nom        Id          Version  Disponible Source", "-" * 48]
        tableau += [f"{n:<11}{n + '.id':<12}1.0      2.0        winget" for n in noms]
        with mock.patch.object(coeur, "_winget",
                               side_effect=[(0, tableau)] + [(0, [])] * len(noms)):
            coeur.update_all()
        return valeurs

    def test_un_seul_logiciel_barre_animee(self):
        self.assertEqual(self.mettre_a_jour("a"), [-1, 100])

    def test_plusieurs_logiciels_part_terminee(self):
        self.assertEqual(self.mettre_a_jour("a", "b"), [0, 50, 50, 100])


class CodesArret(unittest.TestCase):
    def test_chaque_code_a_une_piste_traduite(self):
        for code in codes_arret.CODES:
            texte, piste = codes_arret.decrire(code)
            self.assertIn(piste, langues.TEXTES, texte)
            self.assertNotEqual(piste, "piste_inconnu", texte)

    def test_codes_ajoutes(self):
        self.assertEqual(codes_arret.decrire(0x13A),
                         ("0x13A KERNEL_MODE_HEAP_CORRUPTION", "piste_pilote"))
        code = codes_arret.extraire(1001, "0xc000021a (0x1, 0x2)")
        self.assertEqual(codes_arret.decrire(code)[0], "0xC000021A WINLOGON_FATAL_ERROR")


class ErreursDeDisque(unittest.TestCase):
    def analyser(self, *lignes):
        faux = SimpleNamespace(langue="fr", partiel=False, etat=None,
                               _powershell=lambda script: (0, "\n".join(lignes + ("fin",))))
        with mock.patch.object(diagnostic, "redemarrage_en_attente", lambda: False):
            _, texte = diagnostic.Diagnostic.windows_errors(faux)
        return faux.etat, texte

    def test_cle_retiree_simple_information(self):
        etat, texte = self.analyser("D|0|SSD A", "DISQUES", "disk|11|2026-12-26 02:02|2|3")
        self.assertEqual(etat, (gravite.INFO, 3))
        self.assertIn("Disque 2, absent actuellement", texte)
        self.assertIn("3 fois", texte)
        self.assertNotIn("💡", texte)

    def test_disque_present(self):
        etat, texte = self.analyser("disk|153|2026-12-25 18:40|1|1", "D|1|SSD B", "DISQUES")
        self.assertEqual(etat, (gravite.SURVEILLER, 1))
        self.assertIn("Disque 1, actuellement SSD B", texte)

    def test_liste_illisible_rien_n_est_dit_absent(self):
        etat, texte = self.analyser("disk|11|2026-12-25 18:40|1|1")
        self.assertEqual(etat[0], gravite.SURVEILLER)
        self.assertNotIn("absent", texte)

    def test_secteur_et_volume_restent_critiques(self):
        etat, texte = self.analyser("disk|7|2026-12-23 21:05|2|1",
                                    "Ntfs|55|2026-12-22 14:30|D:|1", "DISQUES")
        self.assertEqual(etat, (gravite.CRITIQUE, 2))
        self.assertIn("Volume D:", texte)
        self.assertIn("sans attendre", texte)

    def test_milliers_d_erreurs(self):
        """Regroupées par le script, la plus récente en tête : aucune n'est oubliée."""
        etat, texte = self.analyser(
            "Microsoft-Windows-WHEA-Logger|17|2026-12-27 09:15||2400",
            "Microsoft-Windows-WHEA-Logger|18|2026-12-20 08:00||1",
            "disk|7|2026-12-26 02:02|0|300", "D|0|SSD A", "DISQUES")
        self.assertEqual(etat, (gravite.CRITIQUE, 2701))
        self.assertIn("2026-12-27 09:15", texte)
        self.assertIn("2401", texte)
        self.assertIn("300 fois", texte)

    def test_regroupement_dans_le_script(self):
        scripts = []
        faux = SimpleNamespace(langue="fr", _illisible=lambda *_: "",
                               _powershell=lambda script: scripts.append(script) or (1, ""))
        diagnostic.Diagnostic.windows_errors(faux)
        # une ligne par erreur dépasserait la limite et couperait les plus récentes
        self.assertIn("$g[$k].n++", scripts[0])
        self.assertLess(scripts[0].index("} catch"), scripts[0].index("$g.Values"))


class NomsDeTests(unittest.TestCase):
    def test_aucun_groupe_n_en_masque_un_autre(self):
        for fichier in ("test_application.py", "test_fenetres.py", "test_suppressions.py"):
            chemin = os.path.join(os.path.dirname(os.path.abspath(__file__)), fichier)
            with open(chemin, encoding="utf-8") as f:
                noms = [l.split("(")[0] for l in f if l.startswith("class ")]
            self.assertEqual(len(noms), len(set(noms)), fichier)


class SuiviDesMisesAJour(unittest.TestCase):
    def test_debit_phases_et_nouveau_fichier(self):
        mesure = suivi_maj.Mesure()
        self.assertIsNone(mesure.lire("-", 0))
        self.assertEqual(mesure.lire("a|0|1000", 1), ("telechargement", 0, 1000, 0))
        self.assertEqual(mesure.lire("a|400|1000", 3), ("telechargement", 400, 1000, 200))
        self.assertEqual(mesure.lire("b|50|100", 4), ("telechargement", 50, 100, 0))
        self.assertEqual(mesure.lire("-", 5), ("installation",))
        self.assertIsNone(mesure.lire("-", 6))
        self.assertIsNone(mesure.lire("AVERTISSEMENT : rien", 7))

    def test_cases_et_texte(self):
        etat = suivi_maj.EtatMaj(3)
        etat.appliquer(("paquet", 0, "VLC"))
        self.assertIn("1 / 3 · VLC · en cours", etat.texte("fr", core.taille_lisible))
        etat.appliquer(("telechargement", 1048576, 4194304, 1048576))
        texte = etat.texte("fr", core.taille_lisible)
        self.assertIn("1,0 Mo / 4,0 Mo (25\u00a0%) · 1,0 Mo/s", texte)
        self.assertEqual(etat.fraction, 0.25)
        etat.appliquer(("installation",))
        self.assertIsNone(etat.fraction)
        etat.appliquer(("fin", 0, False))
        etat.appliquer(("telechargement", 1, 2, 0))  # mesure arrivée en retard
        self.assertEqual(etat.phase, "installation")
        self.assertEqual(etat.cases, [suivi_maj.ECHEC, suivi_maj.ATTENTE, suivi_maj.ATTENTE])

    def test_evenements_d_une_mise_a_jour(self):
        coeur = core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None,
                                     langue="fr")
        recus = []
        coeur.suivi = recus.append
        tableau_winget = ["Nom    ID     Version Disponible Source", "-" * 40,
                          "VLC    Video  1.0     2.0        winget"]
        with mock.patch.object(coeur, "_winget", side_effect=[(0, tableau_winget), (0, [])]), \
                mock.patch.object(suivi_maj, "Surveillance") as surveillance:
            coeur.update_all()
        self.assertEqual([e[0] for e in recus], ["debut", "paquet", "fin", "termine"])
        surveillance.return_value.arreter.assert_called_once()


class NomsDesLogiciels(unittest.TestCase):
    def test_version_installee_retiree_du_nom(self):
        for nom, version, attendu in (
                ("LibreOffice 26.8.1.1", "26.8.1.1", "LibreOffice"),
                ("Miniforge3 26.3.2-3 (Python 3.13.13 64-bit)", "26.3.2-3",
                 "Miniforge3 (Python 3.13.13 64-bit)"),
                ("Outil (v2.1)", "2.1", "Outil"),
                ("Pilote - 14.42", "14.42", "Pilote"),
                # une autre version, ou un nombre plus long, reste en place
                ("Python 3.13", "3.1", "Python 3.13"),
                ("7-Zip 24.08 (x64)", "23.01", "7-Zip 24.08 (x64)"),
                ("2.0", "2.0", "2.0"),
                ("PawnIO", "Unknown", "PawnIO")):
            self.assertEqual(core.nom_affiche(nom, version), attendu, nom)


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

    def test_galerie_en_tableau_retiree(self):
        texte = ("## Captures d'écran\n\n| Nettoyage | DNS |\n|:---:|:---:|\n"
                 "| ![a](captures/a.png) | ![b](captures/b.png) |\n\n## Téléchargement\n\nTexte\n")
        self.assertEqual(extras.sans_captures(texte), "## Téléchargement\n\nTexte\n")

    def test_badges_a_jour(self):
        """Images fixes du dépôt : à redessiner après un changement de version.py."""
        captures = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "captures")
        description = importlib.util.spec_from_file_location(
            "dessiner_badges", os.path.join(captures, "dessiner_badges.py"))
        script = importlib.util.module_from_spec(description)
        description.loader.exec_module(script)
        for nom, attendu in script.badges(VERSION).items():
            with open(os.path.join(captures, "badges", nom), encoding="utf-8") as f:
                self.assertEqual(f.read(), attendu,
                                 f"{nom} : lancer captures/dessiner_badges.py, puis publier l'image")
        with tempfile.TemporaryDirectory() as dossier:
            self.assertEqual(sorted(script.ecrire(dossier, "1.43.1")), sorted(os.listdir(dossier)))
            with open(os.path.join(dossier, "version.svg"), encoding="utf-8") as f:
                image = f.read()
        self.assertIn(">v1.43.1<", image)
        self.assertIn('width="104"', image)  # plus large que v1.43 (93)

    def test_images_sans_certificat(self):
        """Un certificat d'origine, invisible à l'affichage, avait été ajouté à trois badges."""
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        examinees = 0
        for dossier, sous_dossiers, fichiers in os.walk(racine):
            sous_dossiers[:] = [d for d in sous_dossiers if d in ("captures", "badges")]
            for nom in fichiers:
                if not nom.lower().endswith((".svg", ".png", ".gif", ".ico", ".jpg", ".jpeg")):
                    continue
                examinees += 1
                with open(os.path.join(dossier, nom), "rb") as f:
                    self.assertFalse(b"c2pa." in f.read(), f"{nom} : image à refaire")
        self.assertGreater(examinees, 15)

    def test_badges_retires(self):
        texte = "[![Version](https://x/v.svg)](https://x)\n[Lire](README_FR.md)\n"
        self.assertEqual(extras.sans_captures(texte), "[Lire](README_FR.md)\n")

    def test_readme_du_depot_sans_image_ni_balise(self):
        """Le .exe ne contient pas les images : « À propos » n'en garde que le texte."""
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for nom in ("README_FR.md", "README.md"):
            with open(os.path.join(racine, nom), encoding="utf-8") as f:
                texte = extras.sans_captures(f.read())
            self.assertTrue(texte.lstrip().startswith("# k1rOuX Maintenance Tool\n"), nom)
            self.assertNotIn("![", texte, nom)
            self.assertNotRegex(texte, r"(?m)^\s*</?\w", nom)

    def test_images_des_readme_presentes(self):
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for nom in ("README_FR.md", "README.md"):
            with open(os.path.join(racine, nom), encoding="utf-8") as f:
                images = re.findall(r"!\[[^]]*\]\((captures/[^)]+)\)", f.read())
            self.assertTrue(images, nom)
            for image in images:
                self.assertTrue(os.path.isfile(os.path.join(racine, image)), f"{nom} : {image}")


class Batterie(unittest.TestCase):
    XML = ('<?xml version="1.0" encoding="utf-8"?>'
           '<BatteryReport xmlns="http://schemas.microsoft.com/battery/2012"><Batteries>{}'
           '</Batteries></BatteryReport>')

    def rapport(self, *batteries, code=0):
        coeur = core.CoreMaintenance(langue="fr")
        blocs = "".join(
            f"<Battery><Id>B{i}</Id><DesignCapacity>{o}</DesignCapacity>"
            f"<FullChargeCapacity>{a}</FullChargeCapacity><CycleCount>{c}</CycleCount></Battery>"
            for i, (o, a, c) in enumerate(batteries, 1))

        def faux(commande, **_):
            if code == 0:
                with open(commande[-1], "w", encoding="utf-8") as f:
                    f.write(self.XML.format(blocs))
            return code, "erreur powercfg"

        coeur._executer = faux
        return coeur, coeur.battery_health()

    def test_batterie_saine(self):
        coeur, (succes, texte) = self.rapport((50000, 51000, 12))
        self.assertTrue(succes)
        self.assertIn("100\u00a0%", texte)  # jamais plus de 100 %
        self.assertEqual(coeur.etat, (0, 0))

    def test_usure_graduee(self):
        coeur, (succes, texte) = self.rapport((50000, 35000, 300))
        self.assertFalse(succes)
        self.assertTrue(coeur.partiel)
        self.assertEqual(coeur.etat[0], core.gravite.INFO)
        self.assertIn("70\u00a0%", texte)
        coeur, _ = self.rapport((50000, 20000, 900))
        self.assertEqual(coeur.etat[0], core.gravite.SURVEILLER)

    def test_valeurs_absentes_rien_n_est_suppose(self):
        _, (_, texte) = self.rapport((0, 0, 0))
        self.assertNotIn("✅", texte)
        _, (_, texte) = self.rapport((50000, 45000, 0))
        self.assertIn("non communiqués", texte)

    def test_echec_de_powercfg(self):
        _, (succes, texte) = self.rapport(code=1)
        self.assertFalse(succes)
        self.assertIn("erreur powercfg", texte)


class MesureSimulee(unittest.TestCase):
    """Résultats de WinSAT écrits dans un dossier temporaire."""
    XML = ('<?xml version="1.0" encoding="UTF-16"?><WinSAT><WinSPR><MemoryScore>9.3</MemoryScore>'
           '<CpuScore>9.1</CpuScore><GraphicsScore>9.9</GraphicsScore><DiskScore>8.7</DiskScore>'
           '</WinSPR><Metrics><CPUMetrics><CompressionMetric units="MB/s">{cpu}</CompressionMetric>'
           '</CPUMetrics><MemoryMetrics><Bandwidth units="MB/s">{ram}</Bandwidth></MemoryMetrics>'
           '<DiskMetrics><AvgThroughput kind="Sequential Read">{seq}</AvgThroughput>'
           '<AvgThroughput kind="Random Read">{alea}</AvgThroughput></DiskMetrics></Metrics>'
           '<SystemConfig><Processor><Instance id="0"><ProcessorName>{nom_cpu}</ProcessorName>'
           '</Instance></Processor><Memory><TotalPhysical><Size>32GB</Size><Bytes>34270449664'
           '</Bytes></TotalPhysical></Memory><Disk><Disk id="0"><Model>Autre</Model></Disk>'
           '<SystemDisk id="1"><Model>{nom_disque}</Model></SystemDisk></Disk></SystemConfig></WinSAT>')
    REFERENCE = {"cpu": 1000, "ram": 40000, "seq": 5000, "alea": 1000,
                 "nom_cpu": "Processeur A", "nom_disque": "Disque  A "}
    MATERIEL = {"cpu": "Processeur A", "ram": 32, "disque": "Disque A"}
    JOUR = 86400

    def setUp(self):
        self.temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporaire.cleanup)
        self.dossier = self.temporaire.name
        self.mode, self.alimentation = "normal", False
        for objet, nom, valeur in (
                (historique, "FICHIER", os.path.join(self.dossier, "k1", "historique.json")),
                (core.performances, "dossier", lambda: self.dossier),
                (core.performances, "mode_alimentation", lambda: self.mode),
                (core, "sur_batterie", lambda: self.alimentation),
                (core, "espace_libre", lambda: 44),
                (core.smart, "disque_de", lambda _: None)):
            remplacement = mock.patch.object(objet, nom, valeur)
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def ecrire(self, nom, age=0, **debits):
        chemin = os.path.join(self.dossier, f"{nom} Formal.Assessment (Recent).WinSAT.xml")
        with open(chemin, "w", encoding="utf-16") as f:
            f.write(self.XML.format(**{**self.REFERENCE, **debits}))
        os.utime(chemin, (time.time() - age,) * 2)

    def mesurer(self, code=0, ecrit=True, langue="fr", **debits):
        coeur = core.CoreMaintenance(log=lambda _: None, langue=langue)

        def winsat(commande, **_):
            self.assertEqual(commande, ["winsat", "formal", "-restart", "clean"])
            if ecrit:
                self.ecrire("nouvelle", **debits)
            return code, "ligne de WinSAT"

        coeur._executer = winsat
        return coeur, coeur.performance_test()


class Performances(MesureSimulee):
    def test_premiere_mesure(self):
        coeur, (succes, texte) = self.mesurer()
        self.assertTrue(succes)
        for attendu in ("9,1", "9,3", "8,7", "maximum 9,9", "1\u00a0000 Mo/s", "40\u00a0000 Mo/s",
                        "Première mesure"):
            self.assertIn(attendu, texte)
        self.assertEqual([m["source"] for m in historique.charger()], ["app"])
        self.assertNotIn("9,9   ", texte)  # pas de note graphique

    def test_ecart_habituel_non_signale(self):
        self.ecrire("ancienne", age=3600)
        _, (succes, texte) = self.mesurer(alea=880)
        self.assertTrue(succes)
        self.assertIn("Aucune baisse notable", texte)

    def test_baisse_nette_signalee(self):
        self.ecrire("ancienne", age=3600)
        coeur, (succes, texte) = self.mesurer(alea=500)
        self.assertFalse(succes)
        self.assertTrue(coeur.partiel)
        self.assertEqual(coeur.etat, (gravite.INFO, 1))  # une seule mesure basse : à refaire
        self.assertIn("Lecture aléatoire du disque −50\u00a0%", texte)
        self.assertNotIn("Lecture du disque", texte)
        self.assertIn("relancez la mesure", texte)

    def test_baisse_confirmee_a_la_deuxieme(self):
        for jour in (30, 20, 10):
            self.ecrire(f"jour{jour}", age=jour * self.JOUR, cpu=1000 + jour)
        coeur, (_, texte) = self.mesurer(seq=3000)
        self.assertEqual(coeur.etat, (gravite.INFO, 1))
        self.assertNotIn("🟠", texte)
        self.ecrire("nouvelle", age=self.JOUR, seq=3000)  # la même, faite la veille
        os.remove(historique.FICHIER)
        os.remove(originaux.versions(historique.FICHIER)[1])
        os.rename(os.path.join(self.dossier, "nouvelle Formal.Assessment (Recent).WinSAT.xml"),
                  os.path.join(self.dossier, "hier Formal.Assessment (Recent).WinSAT.xml"))
        coeur, (succes, texte) = self.mesurer(seq=3000)
        self.assertFalse(succes)
        self.assertEqual(coeur.etat, (gravite.SURVEILLER, 1))
        self.assertIn("🟠 En baisse par rapport à la référence\u00a0: Lecture du disque −40\u00a0%", texte)
        # la dernière mesure était déjà basse : rien de nouveau depuis
        self.assertIn("✅ Aucune baisse notable depuis la mesure", texte)
        self.assertIn("«\u00a0Santé des disques\u00a0»", texte)

    def test_mesure_gardee_avec_ses_informations(self):
        self.mesurer()
        mesure, = historique.charger()
        self.assertEqual(mesure["materiel"], self.MATERIEL)
        self.assertEqual((mesure["libre"], mesure["mode"]), (44, "normal"))
        self.assertNotIn("temp", mesure)  # inconnue : jamais inventée

    def test_historique_impossible_a_enregistrer(self):
        lignes = []
        with mock.patch.object(historique.originaux, "ecrire", side_effect=OSError("plein")), \
                mock.patch.object(core, "noter"), mock.patch.object(erreurs, "noter"), \
                mock.patch.object(core.CoreMaintenance, "log", lignes.append, create=True):
            coeur, (succes, texte) = self.mesurer()
        self.assertTrue(succes)  # la mesure est affichée quand même
        self.assertIn("1\u00a0000 Mo/s", texte)

    def test_ancien_resultat_jamais_presente_comme_neuf(self):
        self.ecrire("ancienne", age=3600)
        for options in ({"ecrit": False}, {"code": 1}):
            coeur, (succes, texte) = self.mesurer(**options)
            self.assertFalse(succes, options)
            self.assertIn("n'a pas abouti", texte)
            self.assertIn("ligne de WinSAT", coeur.rapport)

    def test_fichier_incomplet_ignore(self):
        self.ecrire("ancienne", age=3600)
        self.ecrire("abimee", age=60, ram=0)
        _, _, _, debits, materiel = core.performances.derniere(self.dossier)
        self.assertEqual(debits, {c: float(self.REFERENCE[c]) for c in historique.SERIES})
        self.assertEqual(materiel, self.MATERIEL)

    def test_sur_batterie(self):
        coeur = core.CoreMaintenance(langue="fr")
        coeur._executer = lambda *a, **k: self.fail("WinSAT ne doit pas être lancé")
        self.alimentation = True
        succes, texte = coeur.performance_test()
        self.assertFalse(succes)
        self.assertIn("secteur", texte)
        self.assertEqual(historique.charger(), [])

    # ---------- résultats de Windows, effacement, fichier abîmé ----------

    def test_mesures_de_windows_reprises_une_seule_fois(self):
        self.ecrire("a", age=3 * self.JOUR)
        self.ecrire("b", age=2 * self.JOUR, ram=0)  # incomplète
        self.assertEqual([m["source"] for m in historique.charger()], ["windows"])
        self.mesurer()
        self.assertEqual([m["source"] for m in historique.charger()], ["windows", "app"])
        for fichier in os.listdir(self.dossier):  # Windows efface les siennes
            if fichier.endswith(".xml"):
                os.remove(os.path.join(self.dossier, fichier))
        self.assertEqual(len(historique.charger()), 2)

    def test_resultat_recopie_par_windows(self):
        self.ecrire("a", age=30 * self.JOUR, seq=5330.125)
        self.ecrire("b", age=2 * self.JOUR, seq=5330.125)  # vu sur un vrai PC : mêmes décimales
        self.ecrire("c", age=self.JOUR, seq=5330.126)
        mesures = historique.charger()
        self.assertEqual([m["seq"] for m in mesures], [5330.125, 5330.126])
        self.assertGreater(historique.quand(mesures[1]) - historique.quand(mesures[0]),
                           timedelta(days=28))  # la première des deux, la vraie
        self.mesurer(seq=5330.125)  # une mesure faite avec l'application est toujours gardée
        self.assertEqual(len(historique.charger()), 3)

    def test_effacer_ne_fait_pas_revenir_celles_de_windows(self):
        self.ecrire("a", age=3600)
        historique.charger()
        historique.effacer()
        self.assertEqual(historique.charger(), [])
        self.assertTrue(any(f.endswith(".xml") for f in os.listdir(self.dossier)))
        self.mesurer()
        self.assertEqual([m["source"] for m in historique.charger()], ["app"])

    def test_fichier_abime(self):
        self.mesurer()
        copie = originaux.versions(historique.FICHIER)[1]
        for contenu in ("{", '{"a": {"date": "2026-01-01", "cpu": -1}}'):
            with open(historique.FICHIER, "w") as f:
                f.write(contenu)
            self.assertEqual([m["source"] for m in historique.charger()], ["app"])
        for chemin in (historique.FICHIER, copie):
            with open(chemin, "w") as f:
                f.write("{")
        with mock.patch.object(erreurs, "noter"):  # celles de Windows, au moins
            self.assertEqual([m["source"] for m in historique.charger()], ["windows"])


class SuiviDeLaMesure(MesureSimulee):
    """Étape en cours, température du disque et arrêt : WinSAT est remplacé par un programme."""
    CHINOIS = ("> 正在运行: 功能枚举 ''\r\n> 运行时间 00:00:00.00\r\n"
               "> 正在运行: WinSAT Direct3D 评估 '-aname DWM -time 10'\r\n"
               "> 正在运行: CPU 评估 '-encryption -up'\r\n> 正在运行: 内存评估 ''\r\n"
               "> 正在运行: 存储评估 '-seq -read -n 0'\r\n> 正在运行: 存储评估 '-ran -read -n 0'\r\n")
    JOURNAL = ("5706125 (5480) - exe\\main.cpp:1852: > Run Assessment features\r\n"
               "5706171 (5480) - exe\\main.cpp:1852: > Run Assessment dwm -aname DWM -time 10\r\n"
               "5717734 (5480) - exe\\main.cpp:1852: > Run Assessment mfmedia -input C:\\a.wmv\r\n"
               "5720218 (5480) - exe\\main.cpp:1852: > Run Assessment cpu -encryption -up\r\n"
               "5720219 (5480) - exe\\main.cpp:1852: > Run Assessment mem\r\n"
               "5720220 (5480) - exe\\main.cpp:1852: > Run Assessment disk -seq -read -n 0\r\n"
               "5720221 (5480) - exe\\main.cpp:1852: > Run Assessment disk -ran -read -n 0\r\n")

    def suivi(self, commande=None, temperatures=(None, None), arret=lambda: False):
        coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
        self.vus, self.barre = [], []
        coeur.suivi_mesure = lambda *valeurs: self.vus.append(valeurs)
        coeur.progress = self.barre.append
        coeur.arret = arret
        lectures = iter(temperatures) if isinstance(temperatures, list) else None
        executer = coeur._executer
        coeur._executer = lambda _, **options: executer(commande, encodage="utf-8", **options)
        with mock.patch.object(core.smart, "disque_de", return_value=0), \
                mock.patch.object(core.smart, "temperature",
                                  lambda _: next(lectures, temperatures[-1]) if lectures else temperatures), \
                mock.patch.object(core.smart, "lire", return_value={"usure": 9}), \
                mock.patch.object(core.SuiviMesure, "PAUSE", 0.05):
            return coeur, coeur.performance_test()

    def test_etapes_dans_toutes_les_langues(self):
        etapes = [e for e, _ in core.performances.etapes(self.CHINOIS)]
        self.assertEqual(etapes, ["", "graphique", "cpu", "ram", "seq", "alea"])
        etapes = [e for e, _ in core.performances.etapes(self.JOURNAL)]
        self.assertEqual(etapes, ["", "graphique", "video", "cpu", "ram", "seq", "alea"])
        francais = "> Exécution : évaluation de l'UC '-compression2'\r\n"
        self.assertEqual(core.performances.etapes(francais), [("cpu", "-compression2")])
        self.assertEqual(core.performances.etapes("> 运行时间 00:00:01.00\r\nl'UC\r\n"), [])

    def test_meme_etape_a_l_ecran_et_dans_le_journal(self):
        coeur = core.CoreMaintenance(langue="fr")
        vus, barre = [], []
        coeur.suivi_mesure = lambda *valeurs: vus.append(valeurs)
        coeur.progress = barre.append
        suivi = core.SuiviMesure(coeur)
        for texte in (self.JOURNAL, self.CHINOIS, self.JOURNAL):
            suivi.reconnaitre(texte)
        self.assertEqual([(etape, rang) for etape, rang, _ in vus if rang],
                         [("cpu", 1), ("ram", 2), ("seq", 3), ("alea", 4)])
        self.assertEqual(barre, sorted(barre))
        self.assertLess(barre[-1], 100)

    def test_journal_de_winsat_sans_les_mesures_precedentes(self):
        chemin = os.path.join(self.dossier, "winsat.log")
        with mock.patch.object(core.performances, "journal", return_value=chemin):
            with open(chemin, "w", encoding="utf-16-le", newline="") as f:
                f.write(self.JOURNAL)
            suivi = core.SuiviMesure(core.CoreMaintenance(langue="fr"))
            suivi.lire_journal()
            self.assertEqual(suivi.etape, "")
            with open(chemin, "a", encoding="utf-16-le", newline="") as f:
                f.write(self.JOURNAL[:self.JOURNAL.index("5720219")])
            suivi.lire_journal()
            self.assertEqual(suivi.etape, "cpu")

    def test_arret_demande(self):
        debut = time.monotonic()
        coeur, (succes, texte) = self.suivi(
            [sys.executable, "-c", "import time; time.sleep(30)"], (47, None),
            arret=lambda: time.monotonic() - debut > 0.5)
        self.assertLess(time.monotonic() - debut, 15)
        self.assertFalse(succes)
        self.assertTrue(coeur.partiel)
        self.assertIn("Mesure arrêtée avant la fin.", texte)
        self.assertEqual(historique.charger(), [])

    def test_arret_a_la_limite_du_disque(self):
        debut = time.monotonic()
        _, (succes, texte) = self.suivi([sys.executable, "-c", "import time; time.sleep(30)"],
                                        [(47, 84), (70, 84), (84, 84)])
        self.assertLess(time.monotonic() - debut, 15)
        self.assertFalse(succes)
        self.assertIn("le disque a atteint 84\u00a0°C, la limite indiquée par son fabricant", texte)
        self.assertIn("47\u00a0°C au début, 84\u00a0°C au plus haut", texte)
        self.assertEqual(self.vus[0][2], 47)

    def test_disque_deja_trop_chaud(self):
        with mock.patch.object(core.CoreMaintenance, "_executer", side_effect=AssertionError):
            _, (_, texte) = self.suivi(temperatures=(86, 84))
        self.assertIn("86\u00a0°C", texte)

    def test_aucune_limite_inventee(self):
        self.ecrire("nouvelle", age=-60)
        _, (succes, texte) = self.suivi([sys.executable, "-c", "pass"], (99, None))
        self.assertTrue(succes, texte)
        mesure, = historique.charger()
        self.assertEqual((mesure["temp"], mesure["usure"]), (99, 9))
        self.assertNotIn("limite", mesure)

    def test_temperature_du_disque(self):
        def reponse(temp, limite, nombre=1):
            return (struct.pack("<IIhhH10x", 24, 40, limite, 80, nombre)
                    + struct.pack("<Hhhh8x", 0, temp, 0, 0))

        for brut, attendu in ((reponse(47, 84), (47, 84)), (reponse(-32768, -32768), (None, None)),
                              (reponse(47, 0), (47, None)), (reponse(47, 84, 0), (None, 84)),
                              (b"", (None, None))):
            self.assertEqual(smart.decoder_temperature(brut), attendu)


class ComparaisonDesMesures(unittest.TestCase):
    DISQUE = {"cpu": "A", "ram": 32, "disque": "A"}

    def mesure(self, jour, heure=12, materiel=None, mode=None, libre=None, **debits):
        date = datetime(2026, 1, 1, heure).timestamp() + jour * 86400
        return historique.mesure(date, {"cpu": 1000, "ram": 40000, "seq": 5000, "alea": 1000, **debits},
                                 {**self.DISQUE, **(materiel or {})}, "app", mode=mode, libre=libre)

    def conclure(self, *mesures):
        self.analyse = historique.Analyse(list(mesures))
        role, titre, suite = historique.conclusion("fr", self.analyse)
        return role, " ".join([titre] + suite)

    def test_sans_mesure(self):
        self.assertIn("Aucune mesure", self.conclure()[1])

    def test_reference_apres_trois_jours_differents(self):
        role, texte = self.conclure(self.mesure(0))
        self.assertIn("Première mesure", texte)
        # trois mesures le même jour ne font qu'un jour
        role, texte = self.conclure(*(self.mesure(0, h) for h in (9, 12, 15)))
        self.assertIn("1 jour(s) de mesure sur 3", texte)
        role, texte = self.conclure(*(self.mesure(j, seq=v) for j, v in
                                      enumerate((5000, 9000, 5100))))
        self.assertEqual(role, "ok")
        self.assertEqual(self.analyse.series["seq"].reference, 5100)  # valeur du milieu

    def test_une_valeur_par_jour(self):
        self.conclure(self.mesure(0, 9, seq=1000), self.mesure(0, 10), self.mesure(0, 11, seq=5200),
                      self.mesure(1))
        self.assertEqual([p.valeurs["seq"] for p in self.analyse.points], [5000, 5000])
        self.assertEqual(len(self.analyse.mesures), 4)

    def test_alerte_a_la_deuxieme_mesure_basse(self):
        normales = [self.mesure(j) for j in range(3)]
        role, texte = self.conclure(*normales, self.mesure(4, seq=3500))
        self.assertEqual(role, "info")
        self.assertIn("relancez la mesure", texte)
        role, texte = self.conclure(*normales, self.mesure(4, seq=3500), self.mesure(5, seq=3550))
        self.assertEqual(role, "alerte")
        self.assertIn("gros fichiers 29\u00a0% moins vite", texte)
        # la même journée suffit : c'est la mesure que l'application a demandé de refaire
        self.assertEqual(self.conclure(*normales, self.mesure(4, 9, seq=3500),
                                       self.mesure(4, 10, seq=3550))[0], "alerte")
        # redevenue normale
        self.assertEqual(self.conclure(*normales, self.mesure(4, seq=3500), self.mesure(5))[0], "ok")

    def test_ecart_habituel(self):
        role, _ = self.conclure(*(self.mesure(j) for j in range(3)),
                                *(self.mesure(j, alea=810) for j in (4, 5)))
        self.assertEqual(role, "ok")

    def test_conseil_selon_l_espace_libre(self):
        for libre, attendu in ((7, "Il ne reste que 7\u00a0%"), (50, "Santé des disques"),
                               (None, "Santé des disques")):
            _, texte = self.conclure(*(self.mesure(j) for j in range(3)),
                                     *(self.mesure(j, libre=libre, alea=500) for j in (4, 5)))
            self.assertIn(attendu, texte)
            self.assertEqual("Il ne reste que" in texte, libre == 7)

    def test_nouveau_disque_nouvelle_reference(self):
        avant = [self.mesure(j, seq=500, alea=200) for j in range(4)]
        neuf = [self.mesure(j, materiel={"disque": "B"}) for j in range(5, 8)]
        role, texte = self.conclure(*avant, neuf[0])
        self.assertEqual((role, self.analyse.series["seq"].reference), ("ok", None))
        self.assertIn("Matériel changé le 06/01/2026\u00a0: Disque système", texte)
        self.assertEqual(self.analyse.series["cpu"].reference, 1000)
        self.conclure(*avant, *neuf)
        self.assertEqual(self.analyse.series["seq"].reference, 5000)
        self.assertEqual(self.analyse.precedente()[1], ["cpu", "ram", "seq", "alea"])
        self.conclure(*avant, neuf[0])
        self.assertEqual(self.analyse.precedente()[1], ["cpu", "ram"])

    def test_materiel_inconnu_n_est_pas_un_changement(self):
        inconnu = {"cpu": None, "ram": None, "disque": None}
        self.conclure(self.mesure(0, materiel=inconnu), self.mesure(1), self.mesure(2, materiel=inconnu),
                      self.mesure(3))
        self.assertFalse(any(p.changes for p in self.analyse.points))

    def test_economie_d_energie_a_part(self):
        normales = [self.mesure(j) for j in range(3)]
        eco = [self.mesure(j, mode="economie", cpu=500) for j in (4, 5)]
        role, texte = self.conclure(*normales, *eco)
        self.assertEqual(role, "info")
        self.assertIn("économie d'énergie", texte)
        self.assertEqual(self.conclure(*normales, *eco, self.mesure(6))[0], "ok")
        # toujours mesuré ainsi : les mesures se comparent entre elles
        self.assertEqual(self.conclure(*(self.mesure(j, mode="economie") for j in range(3)))[0], "ok")

    def test_toutes_les_conclusions_dans_toutes_les_langues(self):
        normales = [self.mesure(j) for j in range(3)]
        cas = [[], normales[:1], normales[:2], normales, [*normales, self.mesure(4, mode="economie")],
               [*normales, self.mesure(4, cpu=1)],
               [*normales, self.mesure(4, materiel={"disque": "B", "ram": 64})],
               *([*normales, *(self.mesure(j, libre=7, **{c: 100}) for j in (4, 5))]
                 for c in historique.SERIES)]
        for langue in ("fr", "en", *langues.AUTRES):
            for mesures in cas:
                analyse = historique.Analyse(mesures)
                _, titre, suite = historique.conclusion(langue, analyse)
                lignes = [titre] + suite
                if mesures:
                    lignes += historique.comparaison(langue, analyse)[1]
                for ligne in lignes:
                    self.assertNotRegex(ligne, r"[{}]|None", langue)

    def test_milliers(self):
        self.assertEqual([langues.entier(l, 41500.4) for l in ("fr", "en", "de", "ar")],
                         ["41\u00a0500", "41,500", "41.500", "41,500"])


class PourcentageDansUnNom(unittest.TestCase):
    """Les barres de progression sont retirées, jamais un logiciel ou un périphérique."""
    def lancer(self, commande, texte, **options):
        coeur = core.CoreMaintenance(langue="fr")
        avancees = []
        coeur.progress = avancees.append
        with mock.patch.object(core.systeme, "commande", lambda c: [
                sys.executable, "-c", f"import sys; sys.stdout.buffer.write({texte.encode()!r})"]):
            return coeur._executer(commande, "utf-8", **options)[1], avancees

    def test_listes_completes(self):
        ligne = "Remise 50 % Pro|28"
        self.assertEqual(self.lancer(["powershell", "x"], ligne), (ligne, []))
        self.assertEqual(self.lancer(["winget", "upgrade"], ligne, avancee=False), (ligne, []))

    def test_barre_toujours_retiree(self):
        self.assertEqual(self.lancer(["sfc"], "Vérification 50 % terminée\nFini"), ("Fini", [50]))


class CalendrierDuPays(unittest.TestCase):
    def test_dates_toujours_en_annees_courantes(self):
        """En Arabie saoudite ou en Thaïlande, Windows écrirait 1448 ou 2569."""
        for operation, nombre in (("system_info", 2), ("windows_errors", 1)):
            scripts, coeur = [], core.CoreMaintenance(langue="fr")
            coeur._executer = lambda commande, *a, **k: scripts.append(commande[-1]) or (1, "")
            getattr(coeur, operation)()
            script = "\n".join(scripts)
            self.assertIn("[Globalization.CultureInfo]::InvariantCulture", script)
            dates = re.findall(r"ToString\('[^']*[yM][^)]*\)", script)
            self.assertGreaterEqual(len(dates), nombre, operation)
            for date in dates:
                self.assertRegex(date, r", ?\$i\)$")
            self.assertNotRegex(script, r"\{\d:[^}]*(yy|MM)")


class CartesDeconnectees(unittest.TestCase):
    def test_carte_utilisee_en_premier(self):
        """Deux cartes : la première est celle que Windows utilise (métrique la plus basse)."""
        self.assertRegex(serveurs_dns.CARTES,
                         r"Sort-Object .*RouteMetric \+ \$_\.InterfaceMetric")

    def test_ecartees_partout(self):
        scripts = [serveurs_dns.SCRIPT_CONFIG]
        for operation in ("system_info", "network_test"):
            coeur = core.CoreMaintenance(langue="fr")
            coeur._executer = lambda commande, *a, **k: scripts.append(commande[-1]) or (1, "")
            getattr(coeur, operation)()
        self.assertEqual(len(scripts), 3)
        for script in scripts:
            self.assertIn(serveurs_dns.CARTES, script)
            self.assertNotIn("Where-Object IPv4DefaultGateway", script)


class TestMemoire(unittest.TestCase):
    def zones(self, taille=4):
        return memoire.reserver(taille * memoire.MIO, morceau=2 * memoire.MIO)

    def essayer(self, **options):
        zones = self.zones()
        try:
            return memoire.tester(zones, **{"attente": 0, **options})
        finally:
            memoire.liberer(zones)  # aucune vue ne doit retenir la mémoire

    def suivi(self):
        """Note tout ce que le test raconte."""
        suivi, vus = memoire.Suivi(), []
        for nom in ("avancer", "etape", "premiere_erreur", "cycle_fini", "rendu",
                    "repris"):
            setattr(suivi, nom, lambda *valeurs, nom=nom: vus.append((nom, *valeurs)))
        return suivi, vus

    def test_taille_prudente(self):
        gio = memoire.GIO
        for libre, attendue in ((3 * gio, 2 * gio), (8 * gio, 6.4 * gio), (26 * gio, 24 * gio),
                                (60 * gio, 58 * gio), (gio, 0)):
            self.assertEqual(memoire.taille_a_tester(libre), int(attendue) // memoire.MIO
                             * memoire.MIO)

    def test_memoire_saine(self):
        suivi, vus = self.suivi()
        bilan = self.essayer(suivi=suivi)
        self.assertEqual((bilan.erreurs, bilan.essais, bilan.cycles, bilan.complet, bilan.blocs),
                         (0, {}, 1, True, 4))
        # par bloc : trois relectures par inversion, la copie (une moitié, deux fois), la rétention
        self.assertEqual(bilan.relus, (3 * (2 + memoire.HASARDS) + 1 + 2) * 4 * memoire.MIO)
        self.assertEqual(vus[-1], ("avancer", 100))
        etapes = [v[2] for v in vus if v[0] == "etape"]
        self.assertEqual(list(dict.fromkeys(etapes)), list(memoire.TESTS))

    def test_chaque_essai_detecte_un_octet_modifie(self):
        for cible in memoire.TESTS:
            suivi, vus = self.suivi()

            def abimer(blocs, essai):
                if essai == cible:
                    ctypes.c_ubyte.from_address(blocs[1] + 10).value ^= 0xFF

            bilan = self.essayer(apres_ecriture=abimer, suivi=suivi)
            self.assertEqual(set(bilan.essais), {cible})
            self.assertEqual([v for v in vus if v[0] == "premiere_erreur"],
                             [("premiere_erreur", cible)])  # dite une seule fois
            self.assertEqual([v[3] for v in vus if v[0] == "etape"][-1], bilan.erreurs)

    def test_erreur_isolee_ou_repetee(self):
        def abimer(blocs, essai):
            if essai == "bits" or toujours:
                ctypes.c_ubyte.from_address(blocs[0]).value ^= 1

        for toujours in (False, True):
            bilan = self.essayer(apres_ecriture=abimer)
            self.assertGreaterEqual(bilan.erreurs, 1)
            self.assertEqual(bilan.repete, toujours)

    def test_case_abimee_par_une_voisine_avant_ou_apres_elle(self):
        """Écrire toujours dans le même sens réécrit la case abîmée avant de la relire : la
        moitié de ces défauts passait inaperçue jusqu'à la v1.43."""
        vrai = ctypes.memmove
        loin, milieu = 3 * memoire.MIO, memoire.MIO // 2
        for victime, voisine, sens in ((100, loin, 0), (100, loin, 1), (loin, 100, 0),
                                       (loin, 100, 1), (5, milieu, 1), (milieu, 5, 0)):
            with self.subTest(victime=victime, voisine=voisine, sens=sens):
                zones = memoire.reserver(4 * memoire.MIO)
                vue = (ctypes.c_ubyte * len(zones[0])).from_buffer(zones[0])
                base = ctypes.addressof(vue)

                def copier(cible, source, n):
                    debut = cible - base
                    avant = vue[voisine] & 1
                    vrai(cible, source, n)
                    if debut <= voisine < debut + n and avant != vue[voisine] & 1 == sens \
                            and not (debut <= victime < debut + n and victime > voisine):
                        vue[victime] ^= 1

                with mock.patch.object(memoire.ctypes, "memmove", copier), \
                        mock.patch.object(memoire.os, "cpu_count", return_value=1):
                    bilan = memoire.tester(zones, attente=0)
                del vue, copier
                memoire.liberer(zones)
                self.assertIn("fixes", bilan.essais)

    def test_cycles_repetes_jusqu_a_la_duree(self):
        suivi, vus = self.suivi()
        bilan = self.essayer(duree=0.5, suivi=suivi)
        self.assertEqual((bilan.erreurs, bilan.complet), (0, True))
        self.assertGreater(bilan.cycles, 1)
        self.assertIn(("cycle_fini", 1, 0), vus)

    def test_arret_demande(self):
        bilan = self.essayer(arret=lambda: True)
        self.assertEqual((bilan.erreurs, bilan.cycles, bilan.complet), (0, 0, False))

    def test_arret_pendant_la_retention(self):
        demande = []
        bilan = self.essayer(attente=30, arret=lambda: bool(demande),
                             apres_ecriture=lambda _, essai: essai == "retention"
                             and demande.append(1))
        self.assertFalse(bilan.complet)

    def test_memoire_rendue_quand_le_pc_en_manque(self):
        zones, (suivi, vus) = self.zones(8), self.suivi()
        demandes = iter([3 * memoire.MIO, 0, 100 * memoire.MIO])
        try:
            bilan = memoire.tester(zones, suivi=suivi, attente=0,
                                   manque=lambda: next(demandes, 0))
            self.assertEqual(len(zones), 1)  # la dernière zone est toujours gardée
        finally:
            memoire.liberer(zones)
        self.assertEqual((bilan.blocs, bilan.erreurs, bilan.complet), (2, 0, True))
        self.assertEqual([v[1] // memoire.MIO for v in vus if v[0] == "rendu"], [4, 2])

    def rendre_puis_reprendre(self, zones, suivi=None, place=lambda manquant: manquant, **options):
        """Quatre Mio rendus pendant le premier cycle, puis de nouveau libres."""
        demandes = iter([4 * memoire.MIO])
        with mock.patch.object(memoire, "PAUSE", 0):
            return memoire.tester(zones, 0.5, suivi, attente=0, place=place,
                                  manque=lambda: next(demandes, 0), **options)

    def test_memoire_reprise_quand_elle_se_libere(self):
        """Sans dépasser la taille de départ, et entre deux cycles seulement."""
        zones, (suivi, vus) = self.zones(8), self.suivi()
        try:
            bilan = self.rendre_puis_reprendre(zones, suivi)
            self.assertEqual(sum(map(len, zones)), 8 * memoire.MIO)
        finally:
            memoire.liberer(zones)
        self.assertEqual([v for v in vus if v[0] in ("rendu", "repris")],
                         [("rendu", 4 * memoire.MIO), ("repris", 4 * memoire.MIO)])
        self.assertLess(vus.index(("cycle_fini", 1, 0)), vus.index(("repris", 4 * memoire.MIO)))
        self.assertEqual((bilan.blocs, bilan.repris, bilan.erreurs), (8, 4, 0))
        self.assertEqual(bilan.cycles_repris, bilan.cycles - 1)  # ni plus, ni autant que le reste

    def test_rien_a_reprendre(self):
        for place, pause in ((lambda manquant: 0, 0), (lambda manquant: manquant, 60)):
            zones, demandes = self.zones(8), iter([4 * memoire.MIO])
            try:
                with mock.patch.object(memoire, "PAUSE", pause):
                    bilan = memoire.tester(zones, 0.3, attente=0, place=place,
                                           manque=lambda: next(demandes, 0))
            finally:
                memoire.liberer(zones)
            self.assertEqual((bilan.blocs, bilan.repris, bilan.cycles_repris), (4, 0, 0))

    def test_zone_reprise_sans_cycle_complet(self):
        """Arrêt pendant le cycle de la reprise : cette mémoire n'est pas dite testée."""
        zones, (suivi, vus) = self.zones(8), self.suivi()
        try:
            bilan = self.rendre_puis_reprendre(
                zones, suivi, arret=lambda: any(v[0] == "repris" for v in vus))
        finally:
            memoire.liberer(zones)
        self.assertEqual((bilan.blocs, bilan.repris, bilan.complet), (4, 0, False))

    def test_erreurs_d_une_zone_rendue_puis_d_une_zone_reprise(self):
        """Même adresse, mais pas la même mémoire : deux erreurs, et rien ne se reproduit."""
        zones, adresses = self.zones(8), []

        def abimer(blocs, essai):
            if (len(blocs), essai) == (8, "retention" if adresses else "fixes") \
                    and len(adresses) < 2:
                adresses.append(blocs[-1])
                ctypes.c_ubyte.from_address(blocs[-1]).value ^= 1

        try:
            bilan = self.rendre_puis_reprendre(zones, apres_ecriture=abimer)
        finally:
            memoire.liberer(zones)
        self.assertEqual(len(adresses), 2)
        self.assertEqual(bilan.erreurs, 2)

    def test_zone_reprise_refusee_par_windows(self):
        with mock.patch.object(memoire._verrou, "origine", (1, 2)), \
                mock.patch.object(memoire._verrou, "verrouiller", return_value=0):
            self.assertEqual(memoire.reprendre(4 * memoire.MIO), [])

    def test_combien_reprendre(self):
        mio, gio = memoire.MIO, memoire.GIO
        for libre, manquant, attendu in (
                (int(1.25 * gio), 768 * mio, 0),  # juste après avoir rendu : rien
                (int(1.3 * gio), 200 * mio, 200 * mio),  # tout ce qui manque
                (int(1.75 * gio), gio, 768 * mio),  # une bonne partie, 1 Gio reste libre
                (8 * gio, 768 * mio, 768 * mio), (0, gio, 0)):
            with mock.patch.object(memoire, "physique", return_value=(16 * gio, libre)):
                self.assertEqual(memoire.a_reprendre(manquant), attendu, (libre, manquant))

    def test_combien_rendre(self):
        for libre, attendu in ((3 * memoire.GIO, 0), (200 * memoire.MIO, 824 * memoire.MIO)):
            with mock.patch.object(memoire, "physique", return_value=(8 * memoire.GIO, libre)):
                self.assertEqual(memoire.a_rendre(), attendu)
        with mock.patch.object(memoire, "physique", return_value=(0, 0)):  # inconnu
            self.assertEqual(memoire.a_rendre(), 0)

    @unittest.skipUnless(sys.platform == "win32", "Windows seulement")
    def test_verrou_pose_puis_retire(self):
        verrou = memoire._verrou

        def limites():
            bas, haut = ctypes.c_size_t(), ctypes.c_size_t()
            verrou.k32.GetProcessWorkingSetSize(verrou.moi, ctypes.byref(bas), ctypes.byref(haut))
            return bas.value, haut.value

        avant, zones = limites(), self.zones(16)
        try:
            self.assertEqual(memoire.verrouiller(zones), 16 * memoire.MIO)
            zones.pop().close()
            reprises = memoire.reprendre(2 * memoire.MIO)  # verrouillées elles aussi
            self.assertEqual(sum(map(len, reprises)), 2 * memoire.MIO)
            zones += reprises
            self.assertTrue(memoire.tester(zones, attente=0).complet)
        finally:
            memoire.liberer(zones)
        for apres, initiale in zip(limites(), avant):  # à quelques pages près
            self.assertLess(abs(apres - initiale), memoire.MIO)


class ResultatDuTestDeMemoire(unittest.TestCase):
    """Le journal, à partir d'un bilan donné."""

    def lancer(self, bilan, whea="whea|0", fixee=True, langue="fr"):
        coeur = core.CoreMaintenance(log=lambda _: None, langue=langue)
        coeur.selection = 15
        coeur._executer = mock.Mock(return_value=(0, whea))
        zones = [bytearray(1024)]
        with mock.patch.object(memoire, "physique", return_value=(8 << 30, 4 << 30)), \
                mock.patch.object(memoire, "reserver", return_value=zones), \
                mock.patch.object(memoire, "verrouiller", return_value=1024 * fixee), \
                mock.patch.object(memoire, "liberer"), \
                mock.patch.object(memoire, "tester", return_value=bilan) as essai:
            succes, texte = coeur.memory_test()
        self.assertEqual(essai.call_args[0][1], 900)  # la durée choisie
        return coeur, succes, texte

    def bilan(self, fois=0, **options):
        fautes = {"fautes": collections.Counter({1: fois, 2: 1}),
                  "essais": {"hasard": {1, 2}, "copie": {1}}} if fois else {}
        return memoire.Bilan(**{"blocs": 3072, "cycles": 3, "complet": True, "relus": 90 << 30,
                                **fautes, **options})

    def test_un_seul_cycle(self):
        """Rien n'a été répété : le nombre seul."""
        texte = self.lancer(self.bilan(cycles=1))[2]
        self.assertIn("Cycles complets   : 1\n", texte)

    def test_sans_erreur(self):
        coeur, succes, texte = self.lancer(self.bilan())
        self.assertEqual((succes, coeur.partiel, coeur.erreur_memoire), (True, False, False))
        lignes = texte.replace("\u00a0", " ").split("\n")
        self.assertEqual(lignes[0], "Aucune erreur trouvée")
        self.assertIn("Mémoire testée    : 3,00 Go sur 8,00 Go installés", lignes)
        self.assertIn("Cycles complets   : 3 (chaque essai répété au moins 3 fois)", lignes)
        self.assertIn("Données vérifiées : 90 Go", lignes)
        self.assertEqual(sum(l.startswith("✅") for l in lignes), len(memoire.TESTS))
        self.assertIn("Non testés : 5,00 Go, laissés à Windows et à vos logiciels.", lignes)
        # un seul conseil, avec les deux tests qui atteignent toute la mémoire
        self.assertEqual([l for l in lignes if l.startswith("💡")], [
            "💡 En cas de plantages inexpliqués, testez toute la mémoire avec Memtest86+ ou le "
            "« Diagnostic de mémoire Windows »."])
        self.assertNotIn("Pour confirmer l'erreur", texte)

    def test_memoire_reprise(self):
        texte = self.lancer(self.bilan(repris=575, cycles_repris=2))[2].replace("\u00a0", " ")
        self.assertIn("Dont reprise      : 575,0 Mo, sur au moins 2 cycle(s)\n", texte)
        self.assertNotIn("Dont reprise", self.lancer(self.bilan())[2])

    def test_erreurs(self):
        for fois, attendu in ((1, "une seule fois"), (4, "au même endroit")):
            coeur, succes, texte = self.lancer(self.bilan(fois))
            self.assertEqual((succes, coeur.erreur_memoire), (False, True))
            lignes = texte.replace("\u00a0", " ").split("\n")
            self.assertEqual(lignes[0], "🔴 Erreurs de mémoire dans 2 zone(s) de 1 Mo sur 3 072")
            self.assertIn("❌ Données aléatoires : 2 zone(s) en erreur", lignes)
            self.assertIn("❌ Copie de blocs : 1 zone(s) en erreur", lignes)
            self.assertIn("✅ Tout à 0, puis tout à 1", lignes)
            self.assertIn(attendu, texte)
            titre = lignes.index("▸ Pour confirmer l'erreur")
            self.assertEqual(lignes[titre - 1], "")  # une ligne vide avant, pour bien la voir
            self.assertEqual([l[:2] for l in lignes[titre + 1:]], ["• "] * 3)

    def test_arrete(self):
        coeur, succes, texte = self.lancer(self.bilan(cycles=0, complet=False))
        self.assertEqual((succes, coeur.partiel, coeur.annule), (False, True, True))
        self.assertIn("arrêté", texte)
        # une erreur déjà trouvée est toujours dite ; un essai pas fait n'est pas dit réussi
        coeur, succes, texte = self.lancer(self.bilan(1, cycles=0, complet=False))
        self.assertFalse(coeur.annule)
        self.assertNotIn("✅", texte)
        self.assertEqual(texte.count("❌"), 2)

    def test_erreurs_materielles_de_windows(self):
        coeur, succes, texte = self.lancer(self.bilan(), whea="whea|3")
        self.assertEqual((succes, coeur.partiel, coeur.erreur_memoire), (False, True, False))
        self.assertIn("🟠 Windows a noté 3", texte)
        with mock.patch.object(core, "noter") as noter:
            _, succes, texte = self.lancer(self.bilan(), whea="accès refusé")
        self.assertTrue(succes)
        noter.assert_called_once()

    def test_memoire_mal_reservee(self):
        self.assertIn("🔵 Windows n'a pas permis", self.lancer(self.bilan(), fixee=False)[2])
        self.assertNotIn("🔵", self.lancer(self.bilan())[2])

    def test_toutes_les_langues(self):
        for langue in ("fr", "en", *langues.AUTRES):
            for bilan in (self.bilan(), self.bilan(2)):
                texte = self.lancer(bilan, langue=langue)[2]
                self.assertEqual(texte.count("▸"), 3 if bilan.erreurs else 2, langue)

    def test_journal_pendant_le_test(self):
        lignes, etapes = [], []
        coeur = core.CoreMaintenance(log=lignes.append, langue="fr")
        coeur.suivi_memoire = lambda *valeurs: etapes.append(valeurs)
        suivi = core.SuiviMemoire(coeur)
        for cycle in range(1, 60):
            suivi.etape(cycle, "bits", 0)
            suivi.cycle_fini(cycle, 0)
        self.assertEqual(len(lignes), 1)  # pas une ligne par cycle
        suivi.premiere_erreur("hasard")
        suivi.rendu(256 << 20)
        self.assertTrue(lignes[1].startswith("🔴 Première erreur trouvée (essai\u00a0: données"))
        self.assertIn("256", lignes[2])
        suivi.repris(256 << 20)
        self.assertRegex(lignes[3], r"^🔵 De la mémoire s'est libérée.*256")
        self.assertEqual(etapes[-1], (59, "bits", 0))


    def points(self, duree, cycle=8, erreurs=0):
        """Lignes du journal pendant un test de `duree` minutes, un cycle toutes les `cycle` s."""
        lignes, horloge = [], [1000.0]
        with mock.patch.object(core.time, "monotonic", lambda: horloge[0]):
            suivi = core.SuiviMemoire(core.CoreMaintenance(log=lignes.append, langue="fr"), duree)
            for n in range(1, duree * 60 // cycle + 1):
                horloge[0] += cycle
                if horloge[0] - 1000 < duree * 60:
                    suivi.cycle_fini(n, erreurs)
        return [ligne.replace("\u00a0", " ") for ligne in lignes]

    def test_un_point_de_temps_en_temps(self):
        self.assertEqual(len(self.points(5)), 1)  # seulement la fin du premier cycle
        self.assertEqual(self.points(15)[1:], ["5 min : 38 cycles terminés, aucune erreur.",
                                               "10 min : 75 cycles terminés, aucune erreur."])
        self.assertEqual(len(self.points(30)), 1 + 5)
        for duree in (45, 60, 61, 90, 120, 180, 181, 360, 361, 720):
            self.assertLessEqual(len(self.points(duree)), 1 + 12, duree)
            self.assertGreaterEqual(len(self.points(duree)), 1 + 6, duree)
        # beaucoup de mémoire, cycles de 7 minutes : l'heure réelle, et jamais deux fois la même
        self.assertEqual([l.split(" min")[0] for l in self.points(30, 420)[1:]],
                         ["14", "21", "28"])
        self.assertEqual(self.points(15, erreurs=3)[0],
                         "5 min : 38 cycles terminés, 3 zone(s) en erreur.")


class MiseEnLignes(unittest.TestCase):
    def test_une_phrase_par_ligne(self):
        self.assertEqual(core.par_phrases("Fini. Lancez 1.5 Go ; puis rien."),
                         "Fini.\nLancez 1.5 Go ;\npuis rien.")
        self.assertEqual(core.par_phrases("完成。重试。"), "完成。\n重试。")


class MessagesReseau(unittest.TestCase):
    def diagnostiquer(self, box, internet, dns, coeur=None):
        coeur = coeur or core.CoreMaintenance(log=lambda _: None, langue="fr")
        lignes = [] if box is None else [f"gw|192.168.1.1|{box}|3"]
        lignes += [f"net|1.1.1.1|{internet}|12", f"dns|www.microsoft.com|{int(dns)}|20"]
        coeur._executer = lambda *_, **__: (0, "\n".join(lignes))
        return coeur, *coeur.network_test()

    def test_chaque_cas_a_son_resume(self):
        cas = [((4, 4, True), "net_ok", False), ((0, 4, True), "net_ok", False),
               ((4, 2, True), "net_instable", True), ((1, 4, True), "net_instable", True),
               ((4, 0, True), "net_ping", True), ((None, 4, False), "net_dns_ko", False),
               ((4, 0, False), "net_box_seule", False), ((None, 0, False), "net_aucune", False),
               ((0, 0, False), "net_sans_reponse", False)]
        for mesures, attendu, partiel in cas:
            coeur, succes, texte = self.diagnostiquer(*mesures)
            self.assertEqual((coeur.panne, coeur.partiel), (attendu, partiel), mesures)
            self.assertEqual(succes, mesures[2])
            self.assertEqual(coeur.reseau, "" if mesures[2] else "netfix")
            self.assertTrue(texte.startswith(core.par_phrases(core.t("fr", attendu))))

    def test_box_muette_sans_alerte_si_internet_repond(self):
        _, _, texte = self.diagnostiquer(0, 4, True)
        self.assertIn("🔵", texte)
        self.assertNotIn("⚠️", texte)

    def test_sortie_illisible(self):
        coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
        coeur._executer = lambda *_, **__: (1, "bloqué")
        succes, texte = coeur.network_test()
        self.assertFalse(succes)
        self.assertIn("bloqué", texte)
        self.assertIsNone(coeur.reseau)

    def test_pas_de_reinitialisation_si_seule_la_box_repond(self):
        for mesures, suite in (((4, 0, False), ""), ((0, 0, False), "netreset")):
            coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
            sortie = "\n".join([f"gw|b|{mesures[0]}|1", f"net|i|{mesures[1]}|1", "dns|d|0|-1"])
            coeur._executer = lambda *_, **__: (0, sortie)
            coeur.network_fix()
            self.assertEqual(coeur.reseau, suite, mesures)


class FauxServeurDNS:
    """Serveur UDP local : répond, refuse ou reste muet."""
    def __init__(self, mode):
        self.mode = mode
        self.prise = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.prise.bind(("127.0.0.1", 0))
        self.port = self.prise.getsockname()[1]
        threading.Thread(target=self.servir, daemon=True).start()

    def servir(self):
        while True:
            try:
                question, client = self.prise.recvfrom(512)
            except OSError:
                return
            if self.mode == "muet":
                continue
            drapeaux, reponses = (0x8180, 1) if self.mode == "ok" else (0x8185, 0)
            entete = question[:2] + struct.pack(">5H", drapeaux, 1, reponses, 0, 0)
            self.prise.sendto(entete + question[12:], client)


class RequetesDNS(unittest.TestCase):
    def test_seule_une_vraie_reponse_compte(self):
        for mode, attendu in (("ok", True), ("refus", False), ("muet", False)):
            serveur = FauxServeurDNS(mode)
            try:
                temps = serveurs_dns.interroger("127.0.0.1", delai=0.2, port=serveur.port)
            finally:
                serveur.prise.close()
            self.assertEqual(temps is not None, attendu, mode)

    def test_adresse_invalide(self):
        self.assertIsNone(serveurs_dns.interroger("pas une adresse", delai=0.1))


class ListeDNS(unittest.TestCase):
    def test_adresses_valides_et_descriptions_traduites(self):
        ids = [f.id for f in serveurs_dns.FOURNISSEURS]
        self.assertEqual(len(ids), len(set(ids)))
        for f in serveurs_dns.FOURNISSEURS:
            self.assertIn(f.categorie, serveurs_dns.CATEGORIES)
            self.assertTrue(f.v4 and f.v6, f.id)
            self.assertEqual({ipaddress.ip_address(a).version for a in f.v4}, {4})
            self.assertEqual({ipaddress.ip_address(a).version for a in f.v6}, {6})
            for cle in filter(None, (f.avantage, f.inconvenient)):
                self.assertNotEqual(core.t("ko", cle), cle)
            for a in f.v4 + f.v6:  # écrite comme Windows la rend, donc sans zéro de tête
                self.assertEqual(str(ipaddress.ip_address(a)), a)

    def test_nom_dit_ce_que_la_variante_ajoute(self):
        """Deux serveurs s'appelaient « DNS4EU », et un seul bloquait les publicités."""
        for langue in ("fr", "en", *langues.AUTRES):
            noms = [serveurs_dns.nom_complet(langue, f.marque, f.genre)
                    for f in serveurs_dns.FOURNISSEURS]
            self.assertEqual(len(noms), len(set(noms)), langue)
            self.assertFalse([n for n in noms if "dns_cat" in n], langue)
        self.assertIn("DNS4EU (anti-malveillants + anti-publicités)",
                      [serveurs_dns.nom_complet("fr", f.marque, f.genre)
                       for f in serveurs_dns.FOURNISSEURS])

    def test_tout_ce_qui_est_bloque_est_dit(self):
        """« Anti-publicités » cachait la protection contre les sites malveillants."""
        for f in serveurs_dns.FOURNISSEURS:
            with self.subTest(serveur=f.id):
                self.assertEqual(isinstance(f.bloque, str), f.categorie == "sans")
                self.assertTrue(f.genre is None or f.genre.startswith(f.categorie))
                for langue in ("fr", "en", *langues.AUTRES):
                    texte = serveurs_dns.blocage(langue, f.bloque)
                    self.assertNotIn("dns_", texte)
                    self.assertNotIn("{", texte)
                if f.categorie == "sans":
                    continue
                self.assertLessEqual({"malveillants", "hameconnage"}, set(f.bloque))
                publicites = {"pub", "pisteurs"} & set(f.bloque)
                self.assertEqual(len(publicites), 2 if "pub" in f.genre else 0)
                self.assertEqual("adultes" in f.bloque, f.categorie == "famille")
        dns4eu = next(f for f in serveurs_dns.FOURNISSEURS if f.id == "dns4eu_pub")
        self.assertEqual(serveurs_dns.blocage("fr", dns4eu.bloque),
                         "Bloque\u00a0: sites malveillants, faux sites (hameçonnage), serveurs qui "
                         "pilotent des PC infectés, publicités, pisteurs")

    def test_liste_selon_le_pays(self):
        noms = lambda pays: {f.id for f in serveurs_dns.fournisseurs(pays)}
        self.assertLessEqual({"dns4eu_secu", "cloudflare"}, noms("FR"))
        self.assertIn("dns4eu_pub", noms("DE"))
        self.assertNotIn("fdn", noms("FR"))  # réservé aux membres de FDN
        self.assertLessEqual({"yandex", "yandex_famille"}, noms("RU"))
        self.assertLessEqual({"alidns", "dnspod"}, noms("CN"))
        for pays in ("US", ""):
            self.assertFalse({"dns4eu_secu", "yandex", "alidns"} & noms(pays))
        for pays in ("FR", "US", "CN", "RU"):
            categories = {f.categorie for f in serveurs_dns.fournisseurs(pays)}
            self.assertEqual(categories, set(serveurs_dns.CATEGORIES))

    def test_seconde_adresse_de_controle(self):
        self.assertEqual([serveurs_dns.seconde_adresse(p) for p in ("FR", "CN", "RU")],
                         ["8.8.8.8", "223.5.5.5", "77.88.8.8"])


GUID = "{01234567-89ab-cdef-0123-456789abcdef}"


def config_windows(**valeurs):
    base = {"guid": GUID, "indice": 7, "carte": "Ethernet", "v4": ["192.0.2.1"],
            "v6": ["fec0:0:0:ffff::1", "fe80::1"], "fixe4": "192.0.2.1", "fixe6": "",
            "dhcp4": "192.168.1.1", "vpn": False, "domaine": False}
    base.update(valeurs)
    return "cfg|" + json.dumps(base)


class ReglageDNS(unittest.TestCase):
    def test_lecture(self):
        config = serveurs_dns.lire_config("bruit\n" + config_windows(fixe4="1.1.1.1,8.8.8.8"))
        self.assertEqual(config["v6"], ["fe80::1%7"])  # valeur d'attente écartée
        self.assertEqual(config["fixe4"], ["1.1.1.1", "8.8.8.8"])
        for illisible in ("", "cfg|{", "cfg|{}"):
            self.assertIsNone(serveurs_dns.lire_config(illisible))

    def test_etat(self):
        config = serveurs_dns.lire_config(config_windows(v6=["2001:db8::1"]))
        for repondent, etat in (({"192.0.2.1", "1.1.1.1"}, True), ({"1.1.1.1"}, False),
                                (set(), None)):
            analyse = serveurs_dns.analyser(
                config, "FR", lambda l: {a: 9 if a in repondent else None for a in l})
            self.assertEqual(analyse["etat"], etat, repondent)
            # sans Internet en IPv6, un DNS IPv6 public n'est pas déclaré en panne
            self.assertEqual(analyse["non_testes"], ["2001:db8::1"])

    def test_script_refuse_les_valeurs_douteuses(self):
        script = serveurs_dns.script_reglage(GUID, ["1.1.1.1", "2606:4700:4700::1111"], False)
        # une commande par famille d'adresses
        self.assertIn("-ServerAddresses ('1.1.1.1')", script)
        self.assertIn("-ServerAddresses ('2606:4700:4700::1111')", script)
        self.assertNotIn("-ResetServerAddresses", script)
        self.assertIn("-ResetServerAddresses",
                      serveurs_dns.script_reglage(GUID, [], True))
        for guid, adresses in (("x'; calc #", []), (GUID, ["1.1.1.1'); calc #"]),
                               (GUID, ["fe80::1%'; calc #"])):
            with self.assertRaises(ValueError):
                serveurs_dns.script_reglage(guid, adresses, False)


class LigneDeConfiguration(unittest.TestCase):
    def test_pas_prise_pour_une_progression(self):
        self.assertIn(".Replace('%', '\\u0025')", serveurs_dns.SCRIPT_CONFIG)
        ligne = config_windows(v6=["fe80::1%12"], carte="Wi-Fi 100 %").replace("%", "\\u0025")
        self.assertIsNone(core.POURCENT.search(ligne))
        config = serveurs_dns.lire_config(ligne)
        self.assertEqual((config["v6"], config["carte"]), (["fe80::1%12"], "Wi-Fi 100 %"))


class ChangementDNS(unittest.TestCase):
    """PowerShell et le réseau sont simulés."""
    def setUp(self):
        self.dossier, self.retirees = tempfile.TemporaryDirectory(), set()
        self.addCleanup(self.dossier.cleanup)
        self.registre = registre_factice(self)
        for remplacement in (
                patch.dict(os.environ, {"LOCALAPPDATA": self.dossier.name}),
                patch.object(serveurs_dns, "carte_retiree", lambda guid: guid in self.retirees),
                patch.object(serveurs_dns, "pays", lambda: "FR"),
                patch.object(serveurs_dns, "tester", self.reponses)):
            remplacement.start()
            self.addCleanup(remplacement.stop)
        self.muets, self.config, self.scripts, self.resolution = {"192.0.2.1", "fe80::1%7"}, {}, [], True
        self.windows, self.essais = False, []
        self.coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
        self.coeur._executer = self.executer

    def reponses(self, adresses):
        return {a: None if a in self.muets else 12 for a in adresses}

    def executer(self, commande, *_, **__):
        script = commande[-1]
        if "'cfg|'" in script:
            return 0, config_windows(**self.config)
        if "'alea|1'" in script:
            self.essais.append(script)
            return 0, "alea|%d" % self.windows
        if "P 'net'" in script:
            return 0, "gw|192.168.1.1|4|2\nnet|1.1.1.1|4|9\ndns|www.microsoft.com|0|-1"
        self.scripts.append(script)
        return 0, "regle|1\nresolu|%d" % (self.resolution or len(self.scripts) > 1)

    def test_dns_muets_proposition_sans_preselection(self):
        succes, message = self.coeur.network_test()
        self.assertFalse(succes)
        self.assertEqual((self.coeur.panne, self.coeur.reseau), ("net_dns_ko", "dnschange"))
        self.assertIn("192.0.2.1", message)
        self.assertTrue(self.coeur.dns["manuel"])
        self.assertEqual(self.coeur.dns["actuels"], ["192.0.2.1", "fe80::1"])
        self.assertTrue(self.coeur.dns["auto"]["possible"])
        self.assertEqual({c["categorie"] for c in self.coeur.dns["choix"]},
                         set(serveurs_dns.CATEGORIES))
        self.assertEqual(self.scripts, [])  # le diagnostic ne modifie rien

    def test_windows_resout_malgre_le_test_direct(self):
        # DNS chiffré ou filtrage : avertissement, sans panne ni changement proposé
        self.windows = True
        for test in (self.coeur.network_test, self.coeur.dns_list):
            self.coeur.partiel, self.coeur.dns = False, None
            succes, message = test()
            self.assertTrue(succes, message)
            self.assertTrue(self.coeur.partiel)
            self.assertIn(core.par_phrases(core.t("fr", "net_dns_indirect")), message)
            self.assertNotIn("❌", message)
        self.assertFalse(self.coeur.dns["panne"])
        self.assertEqual(self.scripts, [])

    def test_second_avis_sans_cache(self):
        self.coeur.network_test()
        self.coeur.network_test()
        self.assertEqual(len(set(self.essais)), 2)  # un nouveau nom à chaque fois
        self.assertNotIn("-Server", self.essais[0])  # le résolveur de Windows, tel quel

    def test_ipv6_desactive_signale_et_laisse_tel_quel(self):
        self.config = {"v6": [], "fixe6": "2001:db8::1"}
        self.muets |= set(serveurs_dns.references("FR")[1])  # pas d'Internet en IPv6
        _, message = self.coeur.network_test()
        self.assertIn(core.t("fr", "net_serveur_inactif", icone="🔵", hote="2001:db8::1"),
                      message)
        self.assertTrue(self.coeur.dns["inactif6"])
        self.assertFalse(self.coeur.dns["ipv6"])
        self.coeur.selection = {"id": "cloudflare", "ipv6": self.coeur.dns["ipv6"]}
        succes, message = self.coeur.dns_apply()
        self.assertTrue(succes)
        self.assertNotIn("2606:4700", self.scripts[0])
        self.assertIn(core.t("fr", "dns_v6_inactif").split(" :")[0], message)

    def test_dns_ipv6_manuel_remplace_meme_sans_internet_ipv6(self):
        self.config = {"v6": ["2001:db8::1"], "fixe6": "2001:db8::1"}
        self.muets |= set(serveurs_dns.references("FR")[1])  # pas d'Internet en IPv6
        self.muets.add("2001:db8::1")
        _, message = self.coeur.network_test()
        self.assertIn(core.t("fr", "net_serveur_non_teste", icone="🔵", hote="2001:db8::1"),
                      message)
        self.assertTrue(self.coeur.dns["ipv6"])
        self.assertFalse(self.coeur.dns["inactif6"])
        cloudflare = next(c for c in self.coeur.dns["choix"] if c["id"] == "cloudflare")
        self.assertIn("2606:4700:4700::1111", cloudflare["adresses"])

    def test_outil_dns_sans_panne_ne_modifie_rien(self):
        self.muets = set()
        self.config = {"v4": ["1.1.1.2"], "fixe4": "1.1.1.2"}
        succes, message = self.coeur.dns_list()
        self.assertTrue(succes, message)
        self.assertIn("1.1.1.2", message)
        self.assertFalse(self.coeur.dns["panne"])
        self.assertEqual(self.coeur.dns["actuel"], "cloudflare_secu")
        self.assertIsNone(self.coeur.reseau)  # le diagnostic n'est pas concerné
        self.assertEqual(self.scripts, [])

    def test_outil_dns_avec_vpn(self):
        self.config = {"vpn": True}
        succes, _ = self.coeur.dns_list()
        self.assertFalse(succes)
        self.assertTrue(self.coeur.partiel)
        self.assertIsNone(self.coeur.dns)

    def test_choix_actuel(self):
        for reglage, attendu in (({"fixe4": ""}, "auto"), ({"v4": ["8.8.8.8"]}, "google"),
                                 ({}, None)):
            config = serveurs_dns.lire_config(config_windows(**reglage))
            self.assertEqual(serveurs_dns.choix_actuel(config), attendu, reglage)

    def test_la_reparation_douce_garde_la_proposition(self):
        self.coeur._executer = lambda c, *a, **k: (
            (0, "") if c[0] == "ipconfig" else self.executer(c))
        self.coeur.network_fix()
        self.assertEqual(self.coeur.reseau, "dnschange")

    def test_un_seul_serveur_muet(self):
        self.muets = {"192.0.2.1"}
        succes, message = self.coeur.network_test()
        self.assertTrue(succes)
        self.assertTrue(self.coeur.partiel)
        self.assertIsNone(self.coeur.dns)

    def test_vpn_ou_entreprise_rien_a_changer(self):
        for reglage in ({"vpn": True}, {"domaine": True}):
            self.config = reglage
            self.coeur.network_test()
            self.assertEqual(self.coeur.reseau, "netfix")
            self.assertIsNone(self.coeur.dns)
            self.coeur.selection = {"id": "google", "ipv6": True}
            self.assertFalse(self.coeur.dns_apply()[0])
        self.assertEqual(self.scripts, [])

    def test_aucune_reponse_nulle_part_pas_de_proposition(self):
        self.coeur._config_dns = lambda: serveurs_dns.lire_config(config_windows())
        with patch.object(serveurs_dns, "tester", dict.fromkeys):
            self.coeur.network_test()
        self.assertIsNone(self.coeur.dns)

    def test_application_puis_restauration(self):
        self.coeur.selection = {"id": "cloudflare_secu", "ipv6": True}
        succes, message = self.coeur.dns_apply()
        self.assertTrue(succes, message)
        self.assertIn("('1.1.1.2','1.0.0.2')", self.scripts[0])
        self.assertIn("('2606:4700:4700::1112','2606:4700:4700::1002')", self.scripts[0])
        self.assertEqual(serveurs_dns.sauvegardes()[GUID]["fixe4"], ["192.0.2.1"])
        # un second changement ne remplace pas le réglage d'origine
        applique = serveurs_dns.sauvegardes()[GUID]["applique"]
        self.config = {"fixe4": ",".join(a for a in applique if ":" not in a),
                       "fixe6": ",".join(a for a in applique if ":" in a)}
        self.coeur.dns_apply()
        self.assertEqual(serveurs_dns.sauvegardes()[GUID]["fixe4"], ["192.0.2.1"])
        self.scripts.clear()
        self.assertTrue(self.coeur.dns_restore()[0])
        self.assertIn("-ResetServerAddresses", self.scripts[0])
        self.assertIn("('192.0.2.1')", self.scripts[0])
        self.assertEqual(serveurs_dns.sauvegardes(), {})
        self.assertFalse(self.coeur.dns_restaurable)

    def test_yandex_garde_l_original_au_changement_suivant(self):
        # Windows rend « feed:ff » ; la v1.40 a pu enregistrer « feed:0ff »
        for ecriture in ("feed:ff", "feed:0ff"):
            self.config = {}
            self.coeur.selection = {"id": "yandex", "ipv6": True}
            self.assertTrue(self.coeur.dns_apply()[0])
            applique = [a.replace("feed:ff", ecriture)
                        for a in serveurs_dns.sauvegardes()[GUID]["applique"]]
            serveurs_dns.noter_applique(GUID, applique)
            self.config = {"fixe4": "77.88.8.8,77.88.8.1",
                           "fixe6": "2a02:6b8::feed:ff,2a02:6b8:0:1::feed:ff"}
            self.coeur.selection = {"id": "google", "ipv6": True}
            self.assertTrue(self.coeur.dns_apply()[0])
            self.assertEqual(serveurs_dns.sauvegardes()[GUID]["fixe4"], ["192.0.2.1"], ecriture)
            serveurs_dns.oublier(GUID)

    def test_reglage_modifie_dans_windows_devient_l_original(self):
        self.coeur.selection = {"id": "google", "ipv6": True}
        self.coeur.dns_apply()
        self.config = {"fixe4": "9.9.9.9"}  # changé à la main depuis
        self.coeur.dns_apply()
        self.assertEqual(serveurs_dns.sauvegardes()[GUID]["fixe4"], ["9.9.9.9"])

    def test_carte_retiree_du_pc(self):
        """Rien à y rétablir : ni erreur sans fin, ni promesse d'un réglage remis."""
        self.coeur.selection = {"id": "google", "ipv6": False}
        self.coeur.dns_apply()
        self.scripts.clear()
        self.retirees.add(GUID)
        self.assertEqual(self.coeur.dns_restore(), (True, core.t("fr", "dns_carte_retiree")))
        self.assertEqual(tableau.icone(None if self.coeur.partiel else True, self.coeur.etat), "🔵")
        self.assertEqual((self.scripts, serveurs_dns.sauvegardes()), ([], {}))
        self.assertFalse(self.coeur.dns_restaurable)

    def test_echec_retour_en_arriere(self):
        self.resolution = False
        self.coeur.selection = {"id": "google", "ipv6": False}
        succes, message = self.coeur.dns_apply()
        self.assertFalse(succes)
        self.assertNotIn("2001:4860", self.scripts[0])
        self.assertEqual(len(self.scripts), 2)
        self.assertIn("('192.0.2.1')", self.scripts[1])
        self.assertIn(core.t("fr", "dns_echec").split(" :")[0], message)
        # tout est comme avant : rien à restaurer, donc pas de bouton
        self.assertFalse(self.coeur.dns_restaurable)
        self.assertEqual(serveurs_dns.sauvegardes(), {})

    def test_echec_apres_un_premier_changement(self):
        """Le réglage d'avant est remis, et l'original reste restaurable."""
        self.changer("cloudflare_secu")
        self.scripts.clear()
        self.resolution = False
        self.coeur.selection = {"id": "google", "ipv6": False}
        self.assertFalse(self.coeur.dns_apply()[0])
        self.assertTrue(self.coeur.dns_restaurable)
        self.assertEqual(serveurs_dns.sauvegardes()[GUID]["fixe4"], ["192.0.2.1"])

    def test_reglage_en_place_relu_dans_windows(self):
        """Réussite, retour en arrière et restauration : même présentation que « DNS actuels »."""
        self.muets = {"9.9.9.9"}
        lu = {"v4": ["1.1.1.1", "9.9.9.9"], "v6": [], "fixe4": "1.1.1.1,9.9.9.9"}
        regler = self.coeur._regler_dns
        self.coeur._regler_dns = lambda *a: (regler(*a), setattr(self, "config", lu))[0]
        self.coeur.selection = {"id": "google", "ipv6": False}
        attendu = ["Vos DNS actuels (carte «\u00a0Ethernet\u00a0», réglage manuel)\u00a0:",
                   "✅ DNS configuré 1.1.1.1\u00a0: 12 ms",
                   core.t("fr", "net_serveur_muet", icone="⚠️", hote="9.9.9.9")]
        for resolution, action in ((True, self.coeur.dns_apply), (True, self.coeur.dns_restore),
                                   (False, self.coeur.dns_apply)):
            self.scripts.clear()
            self.resolution = resolution
            succes, message = action()
            self.assertEqual(succes, resolution)
            self.assertEqual(message.split("\n")[-3:], attendu)
            self.assertNotIn("8.8.8.8", message)  # demandée, mais Windows ne la rend pas
        lu.update(v4=["192.168.1.1"], fixe4="")
        self.assertIn("réglage automatique)\u00a0:\n✅ DNS configuré 192.168.1.1", self.coeur.dns_restore()[1])

    def test_relecture_impossible_le_changement_reste_reussi(self):
        self.coeur.selection = {"id": "google", "ipv6": False}
        lire = self.coeur._config_dns
        for panne in (None, erreurs.SansReponse(5), OSError("x")):
            lectures = [lire(), panne]
            with patch.object(self.coeur, "_config_dns", side_effect=lectures):
                succes, message = self.coeur.dns_apply()
            self.assertTrue(succes)
            self.assertEqual(message.split("\n"), ["DNS changé\u00a0: Google (sans filtre).",
                                                   "La résolution des noms fonctionne."])

    def test_couleur_du_resultat_dans_toutes_les_langues(self):
        for langue in ["fr", "en", *langues.AUTRES]:
            self.coeur.langue = langue
            for cle, role in tableau.RESULTATS.items():
                texte = (core.par_phrases(langues.t(langue, cle, nom="Quad9 (9.9.9.9)")) if role == "ok"
                         else self.coeur._echec_dns(cle))
                for rang, ligne in enumerate(texte.split("\n")):
                    if rang and role != "ok":
                        self.assertTrue(ligne.startswith("💡 "), (langue, ligne))
                    else:
                        self.assertEqual(tableau.role_conseil(langue, ligne), "conseil_" + role, langue)
            for autre in ("DNS", langues.t(langue, "net_serveur", icone="✅", hote="1.1.1.1", ms=5)):
                self.assertEqual(tableau.role_conseil(langue, autre), "")

    def test_retour_impossible_le_bouton_reste(self):
        self.coeur._regler_dns = lambda *_: (False, False)
        self.coeur.selection = {"id": "google", "ipv6": False}
        self.assertFalse(self.coeur.dns_apply()[0])
        self.assertTrue(self.coeur.dns_restaurable)

    def changer(self, choix):
        """Change les DNS, puis fait lire à Windows le nouveau réglage."""
        self.coeur.selection = {"id": choix, "ipv6": True}
        self.assertTrue(self.coeur.dns_apply()[0])
        applique = serveurs_dns.sauvegardes()[GUID]["applique"]
        self.config = {"fixe4": ",".join(a for a in applique if ":" not in a),
                       "fixe6": ",".join(a for a in applique if ":" in a)}

    def test_bouton_seulement_s_il_y_a_quelque_chose_a_restaurer(self):
        self.coeur.dns_list()
        self.assertFalse(self.coeur.dns_restaurable)
        self.changer("google")
        self.assertTrue(self.coeur.dns_restaurable)
        for lecture in (self.coeur.dns_list, self.coeur.network_test):
            self.coeur.dns_restaurable = None
            lecture()
            self.assertTrue(self.coeur.dns_restaurable)
        self.config = {}  # l'original, remis à la main dans Windows
        for lecture in (self.coeur.dns_list, self.coeur.network_test):
            lecture()
            self.assertFalse(self.coeur.dns_restaurable)

    def test_reglage_garde_au_prochain_changement(self):
        """Ce que la fenêtre annonce est ce que « Restaurer mes DNS » remettra."""
        self.config = {"fixe4": "1.1.1.1,1.0.0.1",
                       "fixe6": "2606:4700:4700::1111,2606:4700:4700::1001"}
        self.coeur.dns_list()
        self.assertEqual((self.coeur.dns["garde"], self.coeur.dns["retours"]),
                         (False, ["cloudflare"]))
        self.assertTrue(self.coeur.dns["ipv6"])
        self.changer("google")
        self.coeur.dns_list()
        self.assertEqual((self.coeur.dns["garde"], self.coeur.dns["retours"]),
                         (True, ["cloudflare"]))
        self.config = {"fixe4": "9.9.9.9"}  # changé à la main dans Windows depuis
        self.coeur.dns_list()
        self.assertEqual((self.coeur.dns["garde"], self.coeur.dns["retours"]), (False, []))
        self.config = {"fixe4": ""}  # automatique
        self.abimer()
        self.coeur.dns_list()
        self.assertEqual((self.coeur.dns["garde"], self.coeur.dns["retours"]), (False, ["auto"]))

    def test_retour_a_l_original_explique(self):
        """Sans bouton « Restaurer mes DNS », le journal dit pourquoi, dans chaque langue."""
        for langue in ("fr", "en", *langues.AUTRES):
            self.coeur.langue = langue
            texte = "🔵 " + core.t(langue, "dns_origine")
            self.config = {"fixe4": "1.1.1.1,1.0.0.1"}  # réglage d'origine
            for choix, restaurable in (("google", True), ("cloudflare", False)):
                self.coeur.selection = {"id": choix, "ipv6": False}
                succes, message = self.coeur.dns_apply()
                self.assertTrue(succes)
                self.assertEqual(self.coeur.dns_restaurable, restaurable)
                self.assertEqual(texte in message.splitlines(), not restaurable, message)
                self.config = {"fixe4": "8.8.8.8,8.8.4.4"}
            self.assertEqual(serveurs_dns.sauvegardes(), {})

    def abimer(self):
        dossier = os.path.dirname(serveurs_dns.chemin_sauvegarde())
        os.makedirs(dossier, exist_ok=True)
        for nom in ("dns_precedent.json", "dns_precedent_copie.json"):
            abimer(os.path.join(dossier, nom))
        self.registre.clear()  # fichiers d'une version précédente, pas encore repris
        return dossier

    def test_sauvegarde_abimee_signalee_et_conservee(self):
        dossier = self.abimer()
        avis = core.t("fr", "dns_abime")
        self.coeur.dns_list()
        self.assertTrue(self.coeur.dns["abime"])
        self.assertFalse(self.coeur.dns_restaurable)
        self.assertEqual(self.coeur.dns_restore(), (False, avis))
        self.assertEqual(self.scripts, [])
        self.coeur.selection = {"id": "google", "ipv6": True}
        succes, message = self.coeur.dns_apply()
        self.assertTrue(succes)
        self.assertIn("⚠️ " + avis, message)
        self.assertEqual(sum("_abime_" in n for n in os.listdir(dossier)), 2)
        # le changement suivant est de nouveau restaurable, sans avertissement
        self.assertTrue(self.coeur.dns_restaurable)
        self.coeur.dns_list()
        self.assertFalse(self.coeur.dns["abime"])

    def test_une_copie_suffit(self):
        self.changer("google")
        originaux.ecrire(serveurs_dns.chemin_sauvegarde(), serveurs_dns.sauvegardes())
        self.registre.clear()  # comme les gardait une version précédente
        abimer(serveurs_dns.chemin_sauvegarde())
        self.assertFalse(serveurs_dns.abimees())
        self.assertTrue(self.coeur.dns_restore()[0])
        self.assertIn("('192.0.2.1')", self.scripts[-1])

    def test_fichier_abime_impossible_a_ecarter(self):
        self.abimer()
        self.coeur.selection = {"id": "google", "ipv6": True}
        with patch.object(originaux.os, "replace", side_effect=PermissionError):
            self.assertFalse(self.coeur.dns_apply()[0])
        self.assertEqual(self.scripts, [])  # rien n'est changé

    def test_sans_sauvegarde_aucun_changement(self):
        with patch.object(serveurs_dns, "sauvegarder", lambda config: False):
            self.coeur.selection = {"id": "google", "ipv6": False}
            self.assertFalse(self.coeur.dns_apply()[0])
        self.assertEqual(self.scripts, [])


class ReparationReseau(unittest.TestCase):
    def coeur(self, dns_ok=True, codes=(0, 0), sauvegarde=("C:/reseau.txt",)):
        coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
        coeur.commandes = []

        def faux(commande, *_, **__):
            coeur.commandes.append(" ".join(commande[:4]))
            if commande[0] == "netsh":
                return codes[1 if "ip" in commande else 0], "sortie"
            return 0, ""

        def diagnostic():
            coeur.reseau = "" if dns_ok else "netfix"
            return dns_ok, "mesures"

        coeur._executer, coeur.network_test = faux, diagnostic
        coeur.sauvegarder_reseau = lambda: sauvegarde
        return coeur

    def test_reinitialisation_proposee_seulement_apres_echec(self):
        coeur = self.coeur(dns_ok=True)
        self.assertTrue(coeur.network_fix()[0])
        self.assertEqual(coeur.reseau, "")
        coeur = self.coeur(dns_ok=False)
        self.assertFalse(coeur.network_fix()[0])
        self.assertEqual(coeur.reseau, "netreset")
        self.assertFalse([c for c in coeur.commandes if c.startswith("netsh")])

    def test_diagnostic_illisible_rien_n_est_propose(self):
        coeur = self.coeur()
        coeur.network_test = lambda: (False, "PowerShell bloqué")
        coeur.network_fix()
        self.assertIsNone(coeur.reseau)

    def test_aucune_carte_connectee_rien_a_reparer(self):
        def proposition(*cartes):
            coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
            sortie = "\n".join(("net|1.1.1.1|0|-1", "dns|www.microsoft.com|0|-1", *cartes))
            coeur._executer = lambda *a, **k: (0, sortie)
            coeur._config_dns = lambda: None
            coeur.network_test()
            self.assertEqual(coeur.panne, "net_aucune")
            return coeur.reseau

        self.assertEqual(proposition("cartes|0"), "")
        self.assertEqual(proposition("cartes|1"), "netfix")  # branchée, sans adresse
        self.assertEqual(proposition(), "netfix")  # nombre illisible

        coeur = self.coeur(dns_ok=False)  # débranché pendant la réparation
        coeur.network_test = lambda: (setattr(coeur, "reseau", ""), (False, "débranché"))[1]
        self.assertEqual(coeur.network_fix(), (False, "débranché"))
        self.assertEqual(coeur.reseau, "")

    def test_configuration_en_deux_fichiers(self):
        """La réponse de netsh est gardée telle quelle : Windows peut la relire."""
        script = b"# d\xe9but\r\npushd interface ipv4\r\n"
        coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
        reponses = {"ipconfig": (0, b"Carte Ethernet\r\n"), "netsh": (0, script)}
        coeur._brut = lambda commande: reponses[commande[0]]
        with tempfile.TemporaryDirectory() as dossier, \
                mock.patch.dict(os.environ, {"LOCALAPPDATA": dossier}):
            lisible, importable = coeur.sauvegarder_reseau()
            with open(importable, "rb") as f:
                self.assertEqual(f.read(), script)
            with open(lisible, encoding="utf-8-sig") as f:
                self.assertEqual(f.read(), "Carte Ethernet\n")
            for panne in ((1, script), (0, b" ")):
                reponses["netsh"] = panne
                self.assertIsNone(coeur.sauvegarder_reseau())
            self.assertEqual(len(os.listdir(os.path.join(dossier, "k1rOuX"))), 2)

    def test_rien_sans_sauvegarde(self):
        coeur = self.coeur(sauvegarde=None)
        self.assertFalse(coeur.network_reset()[0])
        self.assertEqual(coeur.commandes, [])

    def test_resultats_de_la_reinitialisation(self):
        self.assertTrue(self.coeur().network_reset()[0])
        coeur = self.coeur(codes=(0, 1))
        self.assertFalse(coeur.network_reset()[0])
        self.assertTrue(coeur.partiel)
        coeur = self.coeur(codes=(5, 5))
        coeur.network_reset()
        self.assertFalse(coeur.partiel)


class BoutonsEtSens(unittest.TestCase):
    def test_aucune_confirmation_avec_les_boutons_de_qt(self):
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for nom in os.listdir(racine):
            if nom.endswith(".py") and nom != "questions.py":
                with open(os.path.join(racine, nom), encoding="utf-8") as fichier:
                    source = fichier.read()
                for interdit in ("QMessageBox.question(", "QMessageBox.Yes |"):
                    self.assertNotIn(interdit, source, nom)

    def test_adresses_de_gauche_a_droite_en_arabe(self):
        adresse = "2606:4700:4700::1112"
        self.assertEqual(langues.lisible("ar", adresse), f"\u202a{adresse}\u202c")
        self.assertEqual(langues.lisible("fr", adresse), adresse)


class Traductions(unittest.TestCase):
    """Porte sur toutes les clés : un nouveau texte est contrôlé sans rien ajouter ici."""

    def test_toutes_les_cles_dans_toutes_les_langues(self):
        for code, textes in langues.AUTRES.items():
            self.assertEqual(set(langues.TEXTES) - set(textes), set(), f"manquantes : {code}")
            self.assertEqual(set(textes) - set(langues.TEXTES), set(), f"orphelines : {code}")

    def test_textes_non_vides_et_memes_champs(self):
        def champs(texte):
            return {c for _, c, _, _ in Formatter().parse(texte) if c}

        for cle, (fr, en) in langues.TEXTES.items():
            versions = {"fr": fr, "en": en}
            versions.update({code: textes[cle] for code, textes in langues.AUTRES.items()
                             if cle in textes})
            for code, texte in versions.items():
                self.assertTrue(texte.strip(), f"vide : {cle} {code}")
                self.assertEqual(champs(texte), champs(fr), f"{cle} {code}")


class BilanDeMaintenance(unittest.TestCase):
    def test_duree_lisible(self):
        for secondes, attendu in ((0, "0,0 s"), (54.52, "54,5 s"), (59.96, "1 min 0 s"),
                                  (259.9, "4 min 20 s"), (4210, "70 min 10 s")):
            self.assertEqual(tableau.duree_lisible("fr", secondes), attendu)

    def test_bilan_dans_toutes_les_langues(self):
        for langue in ("fr", "en", *langues.AUTRES):
            texte = tableau.bilan_maintenance(langue, [("⚠️", "A"), ("❌", "B")], 3, 5,
                                              ["C", "D"], 75)
            lignes = texte.split("\n")
            self.assertEqual(lignes[0], "🔵 " + langues.t(langue, "fin_arret"))
            self.assertEqual(lignes[1:3], ["⚠️ A", "❌ B"])
            self.assertEqual(len(lignes), 6, langue)
            for points in (1, 2):
                self.assertIn(str(points), tableau.phrase_fin(langue, True, points))


class AvertissementsComplets(unittest.TestCase):
    """Un avertissement raccourci dans une langue cache un risque à ceux qui la lisent."""
    # longueur habituelle d'un texte complet, comparée à l'anglais
    DENSITE = {"zh": 0.42, "ja": 0.6, "ko": 0.6, "ar": 0.85}
    ATTENDUS = {"confirmer_reparation": "30", "avis_suppr": "100"}

    def test_meme_contenu_que_l_anglais(self):
        for cle, (_, anglais) in langues.TEXTES.items():
            if not cle.startswith(("confirmer_", "avis_", "occupe_critique", "par_corbeille")):
                continue
            for code, textes in langues.AUTRES.items():
                attendue = len(anglais) * self.DENSITE.get(code, 1)
                self.assertGreater(len(textes[cle]), attendue * 0.55, f"{cle} {code}")

    def test_precisions_importantes(self):
        for code in ["fr", "en", *langues.AUTRES]:
            for cle, nombre in self.ATTENDUS.items():
                self.assertIn(nombre, langues.t(code, cle), f"{cle} {code}")
            # la question, puis « impossible à annuler »
            texte = langues.t(code, "confirmer_suppr", n=1, taille="1 Go")
            self.assertTrue(texte.replace("？", "?").split("?")[-1].strip(), code)
            self.assertEqual(langues.t(code, "confirmer_reparation").count("\n\n"), 2, code)

    def test_choix_dns_nomme_comme_dans_la_fenetre(self):
        for code in ["fr", "en", *langues.AUTRES]:
            self.assertIn(langues.t(code, "dns_automatique"), langues.t(code, "dns_abime"), code)


class ProgrammesDeWindows(unittest.TestCase):
    """Un programme appelé par son seul nom serait d'abord cherché à côté du .exe."""

    def outil(self, nom):
        with mock.patch.object(systeme.sys, "platform", "win32"), \
                mock.patch.object(systeme, "dossier_systeme", return_value="SYS"), \
                mock.patch.object(systeme, "dossier_windows", return_value="WIN"):
            return systeme.outil(nom)

    def test_chemins_complets(self):
        for nom, attendu in (("ipconfig", ("SYS", "ipconfig.exe")),
                             ("sc.exe", ("SYS", "sc.exe")),
                             ("net", ("SYS", "net.exe")),
                             ("explorer.exe", ("WIN", "explorer.exe")),
                             ("powershell", ("SYS", "WindowsPowerShell", "v1.0",
                                             "powershell.exe"))):
            self.assertEqual(self.outil(nom), os.path.join(*attendu), nom)

    VRAI = ("Microsoft.DesktopAppInstaller_1.29.250.0_x64__8wekyb3d8bbwe", "winget.exe")

    def winget(self, dossier, cibles):
        """Programme retenu ; cibles : {raccourci du Store: ce qu'il désigne}."""
        local, programmes, ailleurs = (os.path.join(dossier, d)
                                       for d in ("local", "Program Files", "outils"))
        chemin = os.pathsep.join([".", ailleurs, os.path.join(programmes, "winget")])
        with mock.patch.dict(os.environ, {"PATH": chemin}, clear=True), \
                mock.patch.object(systeme, "dossier_local", return_value=local), \
                mock.patch.object(systeme, "dossiers_programmes", return_value=[programmes]), \
                mock.patch.object(systeme, "_cible_alias", lambda c: cibles.get(c, "")):
            return self.outil("winget")

    def test_winget_seulement_d_un_endroit_protege(self):
        with tempfile.TemporaryDirectory() as dossier:
            dossier = os.path.realpath(dossier)
            alias = os.path.join(dossier, "local", "Microsoft", "WindowsApps", "winget.exe")
            ailleurs = os.path.join(dossier, "outils", "winget.exe")
            protege = os.path.join(dossier, "Program Files", "winget", "winget.exe")
            for fichier in (alias, ailleurs, protege):
                os.makedirs(os.path.dirname(fichier))
                open(fichier, "w").close()
            store = os.path.join(dossier, "Program Files", "WindowsApps")
            self.assertEqual(self.winget(dossier, {alias: os.path.join(store, *self.VRAI)}), alias)
            # un faux winget.exe, ou un raccourci vers un autre programme
            for cible in ("", ailleurs, os.path.join(store, "Autre_1.0_x64__abc", "winget.exe"),
                          os.path.join(store, self.VRAI[0], "..", "..", "..", "outils", "winget.exe"),
                          os.path.join(store, self.VRAI[0], "autre.exe"),
                          os.path.join(dossier, "WindowsApps", *self.VRAI)):
                self.assertEqual(self.winget(dossier, {alias: cible}), protege, cible)
            os.remove(protege)
            # introuvable : un chemin, jamais le nom seul
            self.assertEqual(self.winget(dossier, {}), os.path.join("SYS", "winget.exe"))

    def test_lecture_d_un_raccourci_du_store(self):
        cible = "C:\\Program Files\\WindowsApps\\" + "\\".join(self.VRAI)
        textes = "\0".join(["Paquet", "Paquet!winget", cible, "0", ""]).encode("utf-16-le")
        entete = (0x8000001B).to_bytes(4, "little") + len(textes).to_bytes(4, "little")
        version = (3).to_bytes(4, "little")
        self.assertEqual(systeme.lire_alias(entete + version + textes), cible)
        jonction = (0xA0000003).to_bytes(4, "little") + entete[4:]
        for donnees in (b"", entete, jonction + version + textes, entete + version + b"a\0"):
            self.assertEqual(systeme.lire_alias(donnees), "", donnees)

    def test_powershell_n_utilise_que_les_modules_de_windows(self):
        for appel in (["powershell", "-NoProfile", "-Command", "Get-PhysicalDisk"],):
            programme, *_, script = systeme.commande(appel)
            self.assertTrue(script.startswith("$env:PSModulePath = $PSHOME + '\\Modules'; "), script)
            self.assertTrue(script.endswith("Get-PhysicalDisk"))
        self.assertEqual(appel[-1], "Get-PhysicalDisk")
        # aucun appel direct, qui oublierait cette protection
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for fichier in os.listdir(racine):
            if fichier.endswith(".py") and fichier != "systeme.py":
                with open(os.path.join(racine, fichier), encoding="utf-8") as f:
                    self.assertNotIn('outil("powershell")', f.read(), fichier)

    def test_variables_du_compte_remises_en_ordre(self):
        faux = {"SystemRoot": "D:\\faux", "ProgramFiles": "D:\\faux", "ComSpec": "D:\\faux.exe",
                "COR_ENABLE_PROFILING": "1", "Cor_Profiler_Path": "D:\\faux.dll",
                "QT_QPA_PLATFORM_PLUGIN_PATH": "D:\\faux", "QT_SCALE_FACTOR": "1.5", "Corail": "x"}
        connus = {systeme.PROGRAMMES: "C:\\Program Files", systeme.PROGRAMMES_32: "",
                  systeme.DONNEES_COMMUNES: "C:\\ProgramData"}
        with mock.patch.dict(os.environ, faux, clear=True), \
                mock.patch.object(systeme.sys, "platform", "win32"), \
                mock.patch.object(systeme, "dossier_systeme", return_value="SYS"), \
                mock.patch.object(systeme, "dossier_windows", return_value="C:\\Windows"), \
                mock.patch.object(systeme, "_connu", connus.get):
            systeme.fiabiliser_environnement()
            obtenu = {nom.lower(): valeur for nom, valeur in os.environ.items()}
        self.assertEqual(obtenu, {
            "systemroot": "C:\\Windows", "windir": "C:\\Windows", "systemdrive": "C:",
            "comspec": os.path.join("SYS", "cmd.exe"), "programfiles": "C:\\Program Files",
            "programw6432": "C:\\Program Files", "programdata": "C:\\ProgramData",
            "qt_scale_factor": "1.5", "corail": "x"})

    def test_compilation_verrouillee(self):
        """Actions et paquets désignés par leur empreinte ; droit d'écrire réservé à « publier »."""
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        def lire(*parties):
            with open(os.path.join(racine, *parties), encoding="utf-8") as f:
                return f.read()

        for fichier in ("build.yml", "captures.yml"):
            texte = lire(".github", "workflows", fichier)
            actions = re.findall(r"uses: (\S+)", texte)
            self.assertTrue(actions)
            for action in actions:
                self.assertRegex(action, r"^actions/[\w-]+@[0-9a-f]{40}$")
            self.assertIn("--require-hashes", texte)
            compiler, _, publier = texte.partition("\n  publier:")
            self.assertNotIn(": write", compiler)
            self.assertNotIn("checkout", publier)
        for parties in (("requirements.txt",), ("captures", "requirements.txt")):
            texte = re.sub(r"\\\n\s*", "", lire(*parties))
            for ligne in texte.splitlines():
                if not ligne.startswith("#"):
                    self.assertRegex(ligne, r"^[\w-]+==[\w.]+ --hash=sha256:[0-9a-f]{64}$")

    @unittest.skipUnless(sys.platform == "win32", "réponses de Windows")
    def test_emplacements_donnes_par_windows(self):
        self.assertTrue(os.path.isdir(systeme.dossier_local()), systeme.dossier_local())
        self.assertTrue(all(map(os.path.isdir, systeme.dossiers_programmes())))
        self.assertTrue(systeme.dossiers_programmes())
        with mock.patch.dict(os.environ, {"SystemRoot": "D:\\faux", "LOCALAPPDATA": "D:\\faux"}):
            systeme.fiabiliser_environnement()
            self.assertTrue(os.path.samefile(os.environ["SystemRoot"], systeme.dossier_windows()))
            self.assertNotIn("faux", systeme.dossier_local())
        alias = os.path.join(systeme.dossier_local(), "Microsoft", "WindowsApps", "winget.exe")
        cible = systeme._cible_alias(alias)
        if cible:  # winget installé sur ce PC : il doit être reconnu
            self.assertTrue(systeme._est_winget(alias), cible)

    def test_aucun_lancement_sans_chemin_complet(self):
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for fichier in sorted(os.listdir(racine)):
            if not fichier.endswith(".py") or fichier == "systeme.py":
                continue
            with open(os.path.join(racine, fichier), encoding="utf-8") as f:
                source = f.read()
            for appel in ast.walk(ast.parse(source)):
                if not (isinstance(appel, ast.Call) and appel.args
                        and ast.unparse(appel.func) in ("subprocess.run", "subprocess.Popen")):
                    continue
                self.assertIn("systeme.", ast.unparse(appel.args[0]),
                              f"{fichier}, ligne {appel.lineno}")

    def test_captures_remplacent_tout_ce_que_l_application_utilise(self):
        """« Captures » s'arrêtait : l'heure imitée n'avait pas time.time(), utilisé depuis."""
        racine = os.path.dirname(os.path.abspath(core.__file__))
        with open(os.path.join(racine, "main.py"), encoding="utf-8") as f:
            source = f.read()
        with open(os.path.join(racine, "captures", "generer.py"), encoding="utf-8") as f:
            arbre = ast.parse(f.read())
        imites = 0
        for noeud in ast.walk(arbre):
            if not (isinstance(noeud, ast.Assign) and isinstance(noeud.value, ast.Call)
                    and ast.unparse(noeud.targets[0]) in ("main.time", "main.shutil")):
                continue
            imites += 1
            module = ast.unparse(noeud.targets[0])[len("main."):]
            fournis = {cle.arg for cle in noeud.value.keywords}
            if None in fournis:  # **{**vars(module), ...} : rien ne manque
                self.assertIn(f"vars({module})", ast.unparse(noeud.value))
                continue
            utilises = set(re.findall(rf"(?<![\w.]){module}\.(\w+)", source))
            self.assertLessEqual(utilises, fournis, module)
        self.assertEqual(imites, 2)

    def test_recherche_web_sans_droits_administrateur(self):
        fenetre = mock.Mock(element={"nom": "Outil"}, fichier="")
        with mock.patch.object(demarrage.maj, "ouvrir") as ouvrir:
            demarrage.FenetreDetails.chercher(fenetre)
        ouvrir.assert_called_once_with("https://www.google.com/search?q=Outil")

    def test_adresse_entre_guillemets(self):
        with mock.patch.object(systeme.subprocess, "Popen") as popen, \
                mock.patch.object(systeme, "outil", return_value="explorer"):
            systeme.explorer("https://exemple.fr/?a=1")
        self.assertEqual(popen.call_args[0][0], '"explorer" "https://exemple.fr/?a=1"')


class Textes(unittest.TestCase):
    RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def sources(self):
        for fichier in sorted(os.listdir(self.RACINE)):
            if fichier.endswith(".py"):
                with open(os.path.join(self.RACINE, fichier), encoding="utf-8") as f:
                    yield fichier, ast.parse(f.read())

    def test_aucun_nom_defini_deux_fois(self):
        """Le second texte écraserait le premier sans rien signaler."""
        vus = set()

        def noter(cle, codes):
            for code in codes:
                self.assertNotIn((cle, code), vus, cle)
                vus.add((cle, code))

        for nom, table in vars(traductions).items():
            if not nom.startswith("TABLE"):
                continue
            codes = {"TABLE": traductions.CODES, "TABLE_2": traductions.CODES_2}.get(
                nom, ("fr", "en") + traductions.CODES_3)
            for ligne in table.strip().splitlines():
                noter(ligne.split("~")[0], codes)
        for fichier, arbre in self.sources():
            for n in ast.walk(arbre):
                if (fichier == "langues.py" and isinstance(n, ast.Assign)
                        and ast.unparse(n.targets[0]) == "TEXTES"):
                    for cle in n.value.keys:
                        noter(cle.value, ("fr", "en"))

    def test_chaque_message_recoit_ses_valeurs(self):
        def cles(n):
            if isinstance(n, ast.Constant):
                return [n.value]
            return cles(n.body) + cles(n.orelse) if isinstance(n, ast.IfExp) else []

        for fichier, arbre in self.sources():
            for a in ast.walk(arbre):
                if not (isinstance(a, ast.Call) and ast.unparse(a.func) == "t"
                        and len(a.args) == 2 and all(k.arg for k in a.keywords)):
                    continue
                donnes = {k.arg: 1 for k in a.keywords}
                for cle in cles(a.args[1]):
                    for code in ("fr", "en", *langues.AUTRES):
                        try:
                            langues.t(code, cle, **donnes)
                        except (KeyError, IndexError) as e:
                            self.fail(f"{fichier}, ligne {a.lineno} : {cle} ({code}) {e!r}")

    def test_cache_dns_vide(self):
        coeur = core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None, langue="fr")
        with mock.patch.object(coeur, "_executer", return_value=(0, "")):
            self.assertEqual(coeur.flush_dns(), (True, "Cache DNS vidé."))


class Nombres(unittest.TestCase):
    def test_virgule_selon_la_langue(self):
        self.assertEqual(langues.nombre("fr", 108.524, 2), "108,52")
        self.assertEqual(langues.nombre("en", 108.524, 2), "108.52")
        self.assertEqual(core.taille_lisible(3 * 1024 ** 2, "de"), "3,0 MB")

    def test_un_petit_fichier_ne_parait_pas_vide(self):
        """12 Ko s'écrivait « 0,0 Mo »."""
        for octets, attendu in ((0, "0 Ko"), (1, "1 Ko"), (200, "1 Ko"), (12 * 1024, "12 Ko"),
                                (1023 * 1024, "1\u00a0023 Ko"), (1024 ** 2 - 1, "1,0 Mo"),
                                (1024 ** 2, "1,0 Mo"), (3 * 1024 ** 3, "3,00 Go")):
            self.assertEqual(core.taille_lisible(octets), attendu)
        self.assertEqual(core.taille_lisible(12 * 1024, "en"), "12 KB")
        self.assertEqual(core.taille_lisible(12 * 1024, "ar"), "\u202a12 KB\u202c")

    def test_ponctuation_francaise_jamais_seule(self):
        """« ? » passait seul à la ligne dans la question avant un changement de DNS."""
        for cle, (francais, _) in langues.TEXTES.items():
            self.assertNotRegex(francais, r" [?!:;»%]|« ", cle)
        self.assertEqual(langues.t("fr", "dns_confirmer", nom="A", carte="B 1"),
                         "Utiliser «\u00a0A\u00a0» sur la carte «\u00a0B 1\u00a0»\u00a0?")

    def test_memoire_selon_la_langue_et_non_windows(self):
        """PowerShell suit les réglages de Windows : la langue de l'appli doit l'emporter."""
        sortie = ("os|Windows\nmemoire|5,4 / 15.9 GB\n"
                  "barrette|8 GB, 3600 MT/s, Crucial BLS8G4.16FBD\n")
        for langue, attendu in (("fr", "5,4 / 15,9 Go"), ("en", "5.4 / 15.9 GB")):
            coeur = core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None,
                                         langue=langue)
            with mock.patch.object(coeur, "_executer", return_value=(0, sortie)):
                succes, texte = coeur.system_info()
            self.assertTrue(succes)
            self.assertIn(attendu, texte)
            self.assertIn("BLS8G4.16FBD", texte)  # une référence reste telle quelle


class SecondTableauWinget(unittest.TestCase):
    """Les logiciels que winget n'inclut pas d'office : proposés décochés, installés si cochés."""

    def lancer(self, selection):
        n = (20, 22, 10, 11)

        def ligne(*valeurs):
            return colonnes(*valeurs, largeurs=n)

        entete = ligne("Name", "Id", "Version", "Available", "Source")
        sortie = "\n".join(table_winget(
            entete, ligne("7-Zip", "7zip.7zip", "23.01", "24.00", "winget"),
            "1 upgrades available.",
            "The following packages have an upgrade available, but require explicit "
            "targeting for upgrade:", entete, "-" * 71,
            ligne("Discord", "Discord.Discord", "1.0.1", "1.0.2", "winget")))
        coeur = core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None, langue="fr")
        installes = []

        def executer(commande, *_, **__):
            if "--id" in commande:
                installes.append(commande[commande.index("--id") + 1])
                return 0, ""
            return 0, sortie

        coeur._executer = executer
        coeur.check_updates()
        self.assertEqual([p[1] for p in coeur.paquets], ["7zip.7zip", "Discord.Discord"])
        self.assertEqual(coeur.a_cibler, {"Discord.Discord"})
        coeur.selection = selection
        coeur.update_all()
        return installes, coeur

    def test_coche_donc_installe(self):
        installes, coeur = self.lancer({"7zip.7zip", "Discord.Discord"})
        self.assertEqual(installes, ["7zip.7zip", "Discord.Discord"])
        self.assertEqual(coeur.paquets, [])

    def test_non_coche_toujours_propose(self):
        installes, coeur = self.lancer({"7zip.7zip"})
        self.assertEqual(installes, ["7zip.7zip"])
        self.assertEqual([p[1] for p in coeur.paquets], ["Discord.Discord"])

    def test_sans_choix_seulement_le_premier_tableau(self):
        self.assertEqual(self.lancer(None)[0], ["7zip.7zip"])


class FichiersEpargnes(unittest.TestCase):
    def test_dossier_de_l_application(self):
        coeur = core.CoreMaintenance(log=lambda *_: None, progress=lambda *_: None, langue="fr")
        with tempfile.TemporaryDirectory() as temp:
            temp = os.path.realpath(temp)  # sans nom court (« RUNNER~1 »)
            chemins = [os.path.join(temp, d, "fichier") for d in ("_MEI123", "autre")]
            for chemin in chemins:
                os.mkdir(os.path.dirname(chemin))
                open(chemin, "w").close()
                os.utime(chemin, (0, 0))
            with mock.patch.object(core.sys, "_MEIPASS", os.path.dirname(chemins[0]),
                                   create=True):
                coeur._vider(temp, time.time() + 60, {"supprimes": 0, "ignores": 0, "octets": 0})
            self.assertEqual([os.path.exists(c) for c in chemins], [True, False])


class AnnulationStore(unittest.TestCase):
    def test_application_desinstallee_non_recreee(self):
        ouvertures = []

        def cle(ruche, chemin, ecriture=False):
            ouvertures.append(ecriture)
            if not ecriture:
                raise FileNotFoundError(chemin)
            return mock.MagicMock()

        element = {"type": "store", "nom": "Appli", "chemin": "x", "actif": True}
        with mock.patch.object(demarrage, "cle", cle), \
                mock.patch.object(demarrage, "lire_memoire",
                                  return_value={"i": {"element": element, "original": 2}}), \
                mock.patch.object(demarrage, "ecrire_memoire") as ecrire:
            self.assertEqual(demarrage.annuler(), (1, []))
        self.assertEqual(ouvertures, [False])
        ecrire.assert_called_once_with({})


class ApplicationDisparue(unittest.TestCase):
    """Désinstallée pendant que la fenêtre est ouverte : expliquée, sans arrêter le reste."""

    def appliquer(self, memoire):
        registre = {"present": {"State": 2}}

        def cle(ruche, chemin, ecriture=False):
            if not ecriture and chemin not in registre:
                raise FileNotFoundError(chemin)
            registre.setdefault(chemin, {})
            return mock.MagicMock(**{"__enter__.return_value": chemin})

        def ecrire(chemin, nom, _, genre, donnee):
            registre[chemin][nom] = donnee

        changements = [({"type": "store", "nom": n, "chemin": n, "id": n, "actif": True}, False)
                       for n in ("disparu", "present")]
        with mock.patch.object(demarrage, "cle", cle), \
                mock.patch.object(demarrage, "valeurs", lambda _, c: registre.get(c, {})), \
                mock.patch.object(demarrage, "winreg", mock.Mock(SetValueEx=ecrire)), \
                mock.patch.object(originaux, "reprendre_protege", return_value=memoire), \
                mock.patch.object(demarrage, "ecrire_memoire"):
            return demarrage.appliquer(changements), registre

    def test_les_autres_changements_sont_faits(self):
        # jamais modifiée auparavant, puis déjà mémorisée par un premier changement
        for memoire in ({}, {"disparu": {"element": {}, "original": 2}}):
            (total, echecs), registre = self.appliquer(memoire)
            self.assertEqual(registre, {"present": {"State": 1}})  # aucune clé recréée
            self.assertEqual((total, len(echecs)), (2, 1))
            texte = erreurs.expliquer("fr", echecs, "refus_demarrage")
            self.assertEqual(len(texte), 1)
            self.assertIn("disparu\u00a0: introuvable, peut-être désinstallé", texte[0])
            self.assertEqual(memoire["present"]["original"], 2)



class EchecsDeWindows(unittest.TestCase):
    """Cause reconnue à son code, jamais au texte, qui dépend de la langue de Windows."""
    REFUS = ("Disable-ScheduledTask : Zugriff verweigert\nIn Zeile:1 Zeichen:1\n"
             "+ Disable-ScheduledTask -TaskName $env:TN\n"
             "    + CategoryInfo          : PermissionDenied: (PS_ScheduledTask) [Disable-ScheduledTask]\n"
             "    + FullyQualifiedErrorId : HRESULT 0x80070005,Disable-ScheduledTask\n")
    ABSENTE = ("+ Disable-ScheduledTask\n    + FullyQualifiedErrorId : "
               "CmdletizationQuery_NotFound_TaskName,Disable-ScheduledTask\n")

    def lancer(self, code, stdout="", stderr="", type_="tache"):
        element = {"type": type_, "nom": "E", "chemin": "\\"}
        reponse = mock.Mock(returncode=code, stdout=stdout.encode(), stderr=stderr.encode())
        with mock.patch.object(demarrage.subprocess, "run", return_value=reponse):
            with self.assertRaises(erreurs.EchecWindows) as leve:
                demarrage.modifier(element, False)
        return leve.exception

    def test_causes(self):
        for attendue, erreur in (
                ("refus", self.lancer(1, stderr=self.REFUS)),
                ("absent", self.lancer(1, stderr=self.ABSENTE)),
                ("", self.lancer(1, stderr="+ x\n+ FullyQualifiedErrorId : HRESULT 0x80041318,x")),
                ("refus", self.lancer(5, "[SC] OpenService FAILED 5:\n\nAccess is denied.\n", type_="service")),
                ("absent", self.lancer(1060, type_="service")),
                ("", self.lancer(1072, type_="service")),
                ("refus", PermissionError(13, "Zugriff verweigert")),
                ("absent", FileNotFoundError(2, "x")),
                ("", OSError("x"))):
            self.assertEqual(erreurs.cause(erreur), attendue, repr(erreur))

    def test_message_court(self):
        refus = self.lancer(1, stderr=self.REFUS)
        inconnu = self.lancer(1072, "[SC] ChangeServiceConfig FAILED 1072:\n\nMarked for deletion.\n",
                              type_="service")
        echecs = [("A", refus), ("B", inconnu), ("C", refus), ("D", inconnu), ("E", inconnu)]
        for langue in ["fr", "en", *langues.AUTRES]:
            lignes = erreurs.expliquer(langue, echecs, "refus_demarrage")
            texte = "\n".join(lignes)
            for nom, _ in echecs:
                self.assertEqual(lignes.count(f"   • {nom}"), 1)
            self.assertEqual(texte.count("Marked for deletion."), 1)  # une seule ligne de Windows
            self.assertEqual(texte.count("💡"), 2)
            for technique in ("FullyQualifiedErrorId", "ScheduledTask", "sc.exe", "1072", "0x"):
                self.assertNotIn(technique, texte)
        rapport = erreurs.rapport("Titre", echecs)  # pour le journal enregistré
        self.assertIn("HRESULT 0x80070005", rapport)
        self.assertIn("1072", rapport)

    def test_liste_limitee_dans_la_fenetre(self):
        echecs = [(str(i), PermissionError()) for i in range(40)]
        lignes = erreurs.expliquer("fr", echecs, "refus_orphelins", 15)
        self.assertEqual(sum("•" in l for l in lignes), 15)
        self.assertIn("40", lignes[0])
        self.assertIn("   …", lignes)

    def test_disque_plein(self):
        plein = OSError(erreurs.errno.ENOSPC, "No space left on device")
        self.assertIn("Espace disque insuffisant", erreurs.suite("fr", plein)[-1])
        self.assertIn("Réessayez", erreurs.suite("fr", OSError("x"))[-1])

    def test_aucun_texte_python_attribue_a_windows(self):
        for lignes in (erreurs.suite("fr", ValueError("bad digit")),
                       erreurs.expliquer("fr", [("A", ValueError("bad digit"))], "refus_demarrage")):
            self.assertNotIn("bad digit", "\n".join(lignes))


class LectureSansReponse(unittest.TestCase):
    """De vrais programmes, qui ne répondent pas."""
    ATTENTE = [sys.executable, "-c", "import time; print('debut', flush=True); time.sleep(60)"]

    def setUp(self):
        self.coeur = core.CoreMaintenance(log=lambda _: None, langue="fr")
        remplacement = mock.patch.object(systeme, "commande", lambda c: c)
        remplacement.start()
        self.addCleanup(remplacement.stop)
        self.debut = time.monotonic()
        self.addCleanup(lambda: self.assertLess(time.monotonic() - self.debut, 30))

    def test_delai_depasse(self):
        with self.assertRaises(erreurs.SansReponse):
            self.coeur._executer(self.ATTENTE, "utf-8", delai=1)
        self.assertEqual(self.coeur.processus, set())
        lignes = erreurs.suite("fr", erreurs.SansReponse(5))
        self.assertIn("5 minutes", lignes[0])
        self.assertIn("💡", lignes[1])

    def test_reponse_a_temps(self):
        commande = [sys.executable, "-c", "print('ok')"]
        for delai in (None, 60):
            self.assertEqual(self.coeur._executer(commande, "utf-8", delai=delai), (0, "ok"))

    def test_abandon_a_la_fermeture(self):
        threading.Timer(0.5, self.coeur.abandonner).start()
        self.assertNotEqual(self.coeur._executer(self.ATTENTE, "utf-8")[0], 0)
        self.assertNotEqual(self.coeur._executer(self.ATTENTE, "utf-8")[0], 0)  # ni les suivantes

    def test_jamais_de_delai_pour_une_modification(self):
        delais = {}
        coeur = core.CoreMaintenance(log=lambda _: None, progress=lambda _: None, langue="fr")

        def executer(commande, *_, delai=None, **__):
            delais[commande[-1]] = delai
            return 1, ""

        coeur._executer = executer
        with mock.patch.object(core, "est_admin", return_value=True, create=True):
            coeur.create_restore_point()
            coeur._regler_dns(GUID, ["192.0.2.1"], False)
            coeur.run_dism()
            coeur.run_sfc()
        self.assertGreaterEqual(len(delais), 4)
        self.assertEqual(set(delais.values()), {None})
        delais.clear()
        for lecture in (coeur.check_disks, coeur.system_info, coeur.network_test,
                        coeur.battery_health, coeur.windows_errors, coeur.device_problems):
            lecture()
        self.assertEqual(set(delais.values()), {core.DELAI_LECTURE})


class SortieBrute(unittest.TestCase):
    """Un échec est expliqué dans le journal ; la sortie technique reste dans le rapport."""
    # réponse réelle d'un Windows 11 en français
    POWERSHELL = """Checkpoint-Computer : Impossible d'exécuter cette commande en raison de l'erreur suivante: le service ne peut pas
démarrer car il est désactivé ou aucun des périphériques associés n'est activé.
Au caractère Ligne:1 : 155
+ ...  }; $a = N; Checkpoint-Computer -Description 'Maintenance Windows' -R ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
+ CategoryInfo          : InvalidOperation : (:) [Checkpoint-Computer], ArgumentException
+ FullyQualifiedErrorId : ServiceDisabled,Microsoft.PowerShell.Commands.CheckpointComputerCommand"""

    def coeur(self, sortie, code=1, langue="fr"):
        coeur = core.CoreMaintenance(log=lambda _: None, langue=langue)
        coeur._executer = lambda *_, **__: (code, sortie)
        return coeur

    def test_une_seule_phrase(self):
        phrase = core.phrase_utile(self.POWERSHELL)
        self.assertTrue(phrase.startswith("Impossible d'exécuter"), phrase)
        self.assertTrue(phrase.endswith("n'est activé."), phrase)
        self.assertEqual(core.phrase_utile("cpu|x\n" + self.POWERSHELL), phrase)
        self.assertEqual(core.phrase_utile("Titre\n\nAccès refusé.\n"), "Accès refusé.")
        self.assertEqual(core.phrase_utile(""), "")
        self.assertEqual(len(core.phrase_utile("x" * 900)), 200)

    def test_aucune_operation_ne_recopie_la_sortie(self):
        disque = mock.Mock(free=1, total=2, used=1)
        for methode in ("create_restore_point", "check_disks", "flush_dns", "run_chkdsk",
                        "run_dism", "run_sfc", "clean_components", "system_info",
                        "performance_test", "network_test", "windows_errors",
                        "device_problems", "battery_health", "check_updates", "update_all",
                        "network_reset"):
            coeur = self.coeur(self.POWERSHELL)
            coeur.sauvegarder_reseau = lambda: ("reseau.txt",)
            with mock.patch.object(core.shutil, "disk_usage", return_value=disque), \
                    mock.patch.object(core, "lire_depuis", return_value=("", False)), \
                    mock.patch.object(core, "sur_batterie", return_value=False), \
                    mock.patch.object(core.performances, "derniere", return_value=None), \
                    mock.patch.object(core.performances, "mode_alimentation", return_value=None):
                succes, message = getattr(coeur, methode)()
            self.assertFalse(succes, methode)
            for technique in ("FullyQualifiedErrorId", "~~~", "Au caractère"):
                self.assertNotIn(technique, message, methode)
            self.assertIn("FullyQualifiedErrorId", coeur.rapport, methode)
            self.assertIn("💡", message, methode)
            self.assertIn(langues.t("fr", "rapport"), message, methode)
            self.assertLessEqual(len(message.splitlines()), 6, methode)

    def point(self, identifiant, *services, protection=False, accord=False, langue="fr"):
        sortie = "\n".join([f"ERREUR|{identifiant}|Texte de Windows."]
                           + [f"SERVICE|{s}" for s in services] + [self.POWERSHELL])
        coeur = self.coeur(sortie, langue=langue)
        coeur.activer_protection = accord
        with mock.patch.object(core, "protection_desactivee", return_value=protection):
            return coeur.create_restore_point()[1]

    def test_cause_du_point_de_restauration(self):
        def attendu(cle, **valeurs):
            return langues.t("fr", cle, **valeurs)

        desactive = "ServiceDisabled"
        service = self.point(desactive, "Cliché instantané", protection=True)
        self.assertIn(attendu("point_service", nom="Cliché instantané"), service)
        self.assertNotIn("Texte de Windows", service)  # la cause est déjà expliquée
        self.assertIn(attendu("point_protection"), self.point(desactive, protection=True))
        # l'activation vient d'être acceptée : ne pas conseiller de l'accepter
        for cas in ({"protection": True, "accord": True}, {}):
            self.assertIn(attendu("point_desactive"),
                          self.point("CheckpointComputerServiceDisabled", **cas))
        inconnu = self.point("COMException", "Cliché instantané", protection=True)
        self.assertIn(attendu("point_inconnu"), inconnu)
        self.assertIn(attendu("message_windows", texte="Texte de Windows."), inconnu)

    def test_reponse_du_conseil_identique_au_bouton(self):
        for code in ("fr", "en", *langues.AUTRES):
            self.assertIn(langues.t(code, "oui"), langues.t(code, "point_protection_conseil"))

    def test_winget_a_jour_garde_une_ligne(self):
        coeur = self.coeur("Conditions du magasin\nAucune mise à jour disponible.", code=0)
        succes, message = coeur.check_updates()
        self.assertTrue(succes)
        self.assertIn("Aucune mise à jour disponible.", message)
        self.assertNotIn("Conditions", message)
        self.assertIn("Conditions", coeur.rapport)


if __name__ == "__main__":
    unittest.main()
