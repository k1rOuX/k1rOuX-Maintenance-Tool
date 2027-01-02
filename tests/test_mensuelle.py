"""Tests de la maintenance mensuelle : la tâche planifiée, l'exécution sans fenêtre, les réglages."""
import ctypes
import faulthandler
import gc
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest import mock

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtCore import QEvent, QEventLoop, QSettings, Qt, QTimer
from PyQt5.QtGui import QFont, QFontInfo
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import (
    QApplication, QDialog, QLabel, QMessageBox, QPushButton)

import core
import main
import menage  # détruit les fenêtres après chaque test
import mensuelle
from langues import t
from notification import couper

application = QApplication.instance() or QApplication([])
faulthandler.enable()  # un arrêt brutal de Python dit où il s'est produit
MAINTENANT = datetime(2027, 1, 20, 18, 30)
SUIVANTE = datetime(2027, 2, 1, 12)
PROGRAMME = r"C:\Program Files\k1rOuX\k1rOuX-v1.44.exe"


class Horloge(datetime):
    """Nous sommes le 20 janvier 2027 à 18:30."""
    heure = MAINTENANT

    @classmethod
    def now(cls, tz=None):
        return cls.heure


def tache(**champs):
    valeurs = dict(jour=1, heure=720, programme=PROGRAMME, prevue=SUIVANTE, active=True,
                   complete=True, derniere="2027-01-01", version="1.44")
    return mensuelle.Tache(**{**valeurs, **champs})


def xml(mensuel="<StartBoundary>2027-02-15T20:30:00</StartBoundary><ScheduleByMonth>"
                "<DaysOfMonth><Day>15</Day></DaysOfMonth></ScheduleByMonth>",
        session="<LogonTrigger><StartBoundary>2027-02-15T20:30:00</StartBoundary></LogonTrigger>",
        description="Texte", limite="PT4H", active=""):
    return (
        '<?xml version="1.0" encoding="UTF-16"?>\r\n'
        '<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">'
        f"<RegistrationInfo><Description>{description}</Description></RegistrationInfo>"
        f"<Triggers><CalendarTrigger>{mensuel}</CalendarTrigger>{session}</Triggers>"
        "<Settings><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>"
        "<StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>"
        "<StartWhenAvailable>true</StartWhenAvailable>"
        f"<ExecutionTimeLimit>{limite}</ExecutionTimeLimit>{active}</Settings>"
        f'<Actions><Exec><Command>"{PROGRAMME}"</Command></Exec></Actions></Task>')


class AvecReglages(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier = dossier.name
        self.reglages = QSettings(os.path.join(self.dossier, "r.ini"), QSettings.IniFormat)
        self.remplacer(mensuelle, "datetime", Horloge)
        self.remplacer(mensuelle.erreurs, "DOSSIER", self.dossier)
        self.addCleanup(setattr, Horloge, "heure", MAINTENANT)

    def remplacer(self, objet, nom, valeur):
        remplacement = mock.patch.object(objet, nom, valeur)
        remplacement.start()
        self.addCleanup(remplacement.stop)
        return valeur

    def lu(self, cle):
        return self.reglages.value("mensuelle/" + cle, "")


def dans_program_files(programme):
    """Les chemins de Windows ne se lisent pas partout."""
    return programme.startswith("C:\\Program Files\\")


class TacheDeWindows(unittest.TestCase):
    def comprendre(self, fichier="version 1.44", **champs):
        return mensuelle.comprendre(f"2027-01-01\r\n{fichier}\r\n{xml(**champs)}")

    def test_tache_actuelle(self):
        lue = self.comprendre()
        self.assertEqual(lue, tache(jour=15, heure=20 * 60 + 30,
                                    prevue=datetime(2027, 2, 15, 20, 30)))

    def test_tache_d_une_version_precedente(self):
        """Créée par schtasks : ni ouverture de session, ni description, et 3 jours."""
        lue = self.comprendre(session="", description="", limite="P3D")
        self.assertEqual((lue.jour, lue.heure, lue.prevue, lue.complete), (15, 1230, None, False))
        for champs in ({"session": ""}, {"description": ""}, {"limite": "P3D"}):
            self.assertFalse(self.comprendre(**champs).complete, champs)

    def test_cas_particuliers(self):
        self.assertIsNone(mensuelle.comprendre("ABSENTE\r\n"))
        self.assertIsNone(self.comprendre("sans fichier").version)
        self.assertEqual(self.comprendre("version ").version, "")
        self.assertFalse(self.comprendre(active="<Enabled>false</Enabled>").active)
        for abimee in ("", "<StartBoundary>demain</StartBoundary>"):
            lue = self.comprendre(mensuel=abimee)
            self.assertEqual((lue.jour, lue.heure), (1, 720))
        # le 31 n'existe pas partout : Windows sauterait des mois
        self.assertEqual(self.comprendre(
            mensuel="<StartBoundary>2027-01-31T09:00:00</StartBoundary><ScheduleByMonth>"
                    "<DaysOfMonth><Day>31</Day></DaysOfMonth></ScheduleByMonth>").jour, 28)
        for illisible in ("", "2027-01-01\nversion 1.44\n<Task>"):
            with self.assertRaises(ValueError):
                mensuelle.comprendre(illisible)

    def test_lecture_refusee(self):
        with mock.patch.object(mensuelle, "powershell", return_value="n'importe quoi"), \
                self.assertRaises(OSError):
            mensuelle.lire()

    def enregistrer(self, lue, programme=PROGRAMME):
        with mock.patch.object(mensuelle, "powershell") as commande, \
                mock.patch.object(mensuelle, "lire", return_value=lue), \
                mock.patch.object(mensuelle, "protege", dans_program_files), \
                mock.patch.object(mensuelle.erreurs, "noter") as noter:
            rendue = mensuelle.enregistrer("fr", 1, 720, SUIVANTE, programme)
        return rendue, commande, noter

    def test_enregistrement(self):
        rendue, commande, noter = self.enregistrer(tache())
        self.assertEqual(rendue, tache())
        noter.assert_not_called()
        valeurs = commande.call_args[1]
        self.assertEqual((valeurs["K1_JOUR"], valeurs["K1_DATE"], valeurs["K1_PROGRAMME"]),
                         ("1", "2027-02-01T12:00:00", PROGRAMME))
        # ni le chemin ni les textes ne sont collés dans la commande
        self.assertNotIn(PROGRAMME, commande.call_args[0][0])

    def test_jamais_enregistree_sans_l_avoir_relue(self):
        for lue in (None, tache(heure=600), tache(jour=2), tache(complete=False),
                    tache(active=False), tache(programme=r"C:\autre.exe"),
                    tache(prevue=datetime(2027, 1, 1, 12))):
            rendue, _, noter = self.enregistrer(lue)
            self.assertIsNone(rendue, lue)
            noter.assert_called_once()

    def test_jamais_un_programme_hors_de_program_files(self):
        """Une tâche du même nom, créée sans droits, ne doit pas obtenir ceux d'administrateur."""
        piege = r"C:\Users\k1\piege.exe"
        rendue, commande, _ = self.enregistrer(tache(programme=piege), piege)
        self.assertIsNone(rendue)
        commande.assert_not_called()

    def test_reglages_de_la_tache(self):
        for attendu in ("RunLevel = 1", "DisallowStartIfOnBatteries = $false",
                        "StopIfGoingOnBatteries = $false", "StartWhenAvailable = $true",
                        "MultipleInstances = 2", "ExecutionTimeLimit = 'PT4H'",
                        "Triggers.Create(4)", "Triggers.Create(9)", "Delay = 'PT10M'",
                        "Arguments = '--auto'"):
            self.assertIn(attendu, mensuelle.ECRIRE)
        # même date pour les deux déclencheurs : jamais à chaque ouverture de session
        self.assertEqual(mensuelle.ECRIRE.count("StartBoundary = $env:K1_DATE"), 2)
        self.assertLess(mensuelle.LIMITE, 4 * 3600)  # avant Windows, pour pouvoir prévenir

    def test_schtasks_borne(self):
        trop_long = mensuelle.subprocess.TimeoutExpired("schtasks", 4)
        outil = mock.patch.object(mensuelle.systeme, "outil", return_value=r"C:\schtasks.exe")
        outil.start()
        self.addCleanup(outil.stop)
        with mock.patch.object(mensuelle.subprocess, "run", side_effect=trop_long):
            self.assertFalse(mensuelle.schtasks("/Query"))
        with mock.patch.object(mensuelle.subprocess, "run") as lancer, \
                mock.patch.object(mensuelle.sys, "platform", "win32"):
            lancer.return_value.returncode = 0
            self.assertTrue(mensuelle.planifiee())
        self.assertLessEqual(lancer.call_args[1]["timeout"], 5)
        self.assertEqual(lancer.call_args[0][0][0], r"C:\schtasks.exe")  # jamais par son seul nom

    def test_emplacement_protege(self):
        dossier = os.path.join(os.sep, "Program Files")
        for executable, attendu in ((os.path.join(dossier, "k1", "k1.exe"), True),
                                    (os.path.join(dossier + " faux", "k1.exe"), False),
                                    (os.path.join(os.sep, "Users", "k1.exe"), False)):
            with mock.patch.dict(os.environ, {"ProgramFiles": os.path.realpath(dossier)}), \
                    mock.patch.object(mensuelle.sys, "frozen", True, create=True), \
                    mock.patch.object(mensuelle.sys, "executable", executable):
                self.assertEqual(mensuelle.emplacement_protege(), attendu, executable)
        self.assertFalse(mensuelle.emplacement_protege())  # code source

    @unittest.skipUnless(sys.platform == "win32", "verrou de Windows")
    def test_verrou_reconnu(self):
        noyau = ctypes.WinDLL("kernel32")
        noyau.CreateMutexW.restype = ctypes.c_void_p
        self.assertFalse(mensuelle.ouvert("k1rOuX.essai"))
        verrou = noyau.CreateMutexW(None, False, "k1rOuX.essai")
        self.assertTrue(mensuelle.ouvert("k1rOuX.essai"))
        noyau.CloseHandle(ctypes.c_void_p(verrou))
        self.assertFalse(mensuelle.ouvert("k1rOuX.essai"))

    @unittest.skipUnless(sys.platform == "win32", "Planificateur de Windows")
    def test_vrai_planificateur_interroge(self):
        """Lecture seule : la machine d'essai n'a pas cette tâche."""
        with mock.patch.object(mensuelle, "TACHE", "k1rOuX essai inexistant"):
            self.assertIsNone(mensuelle.lire())
            self.assertFalse(mensuelle.planifiee())


class ProchaineDate(AvecReglages):
    def test_dates(self):
        for jour, heure, apres, fait, attendue in (
                (1, 720, MAINTENANT, "", SUIVANTE),
                (25, 720, MAINTENANT, "", datetime(2027, 1, 25, 12)),
                # celle de janvier est faite : pas deux le même mois
                (25, 720, MAINTENANT, "2027-01", datetime(2027, 2, 25, 12)),
                (20, 18 * 60 + 30, MAINTENANT, "", datetime(2027, 2, 20, 18, 30)),
                (20, 18 * 60 + 31, MAINTENANT, "", datetime(2027, 1, 20, 18, 31)),
                (1, 0, datetime(2027, 12, 31, 23, 59), "2027-12", datetime(2028, 1, 1)),
                (28, 1439, datetime(2027, 2, 1), "2027-01", datetime(2027, 2, 28, 23, 59)),
                # réglage abîmé : la maintenance n'est pas repoussée sans fin
                (25, 720, MAINTENANT, "9999-12", datetime(2027, 2, 25, 12))):
            self.assertEqual(mensuelle.prochaine(jour, heure, apres, fait), attendue,
                             (jour, heure, fait))

    def test_mois_deja_fait(self):
        ancienne = tache(prevue=None)
        self.assertEqual(mensuelle.mois_fait(self.reglages, ancienne), "2027-01")
        self.assertEqual(mensuelle.mois_fait(self.reglages, tache()), "")  # jamais notée
        self.assertEqual(mensuelle.mois_fait(self.reglages), "")
        for note, attendu in (("2026-12-31", "2026-12"), ("abîmé", "")):
            self.reglages.setValue("mensuelle/faite", note)
            self.assertEqual(mensuelle.mois_fait(self.reglages, ancienne), attendu)

    def test_date_affichee(self):
        self.assertEqual(mensuelle.annoncer_date("fr", tache()), "01/02/2027 à 12:00")
        self.assertEqual(mensuelle.annoncer_date("fr", tache(prevue=datetime(2027, 1, 1, 12))),
                         "à la prochaine ouverture de session")
        self.assertEqual(mensuelle.annoncer_date("fr", tache(prevue=None)), "")


class NouvelleVersion(AvecReglages):
    """À l'ouverture : la tâche garde le nom du .exe, qui contient le numéro de version."""

    def verifier(self, lue, protege=True, executable=PROGRAMME, compte=False, accepte=True):
        def enregistrer(langue, jour, heure, prevue):
            return tache(jour=jour, heure=heure, prevue=prevue) if accepte else None
        with mock.patch.object(mensuelle, "planifiee", return_value=True), \
                mock.patch.object(mensuelle, "lire", return_value=lue), \
                mock.patch.object(mensuelle, "VERSION", "1.44"), \
                mock.patch.object(mensuelle, "protege", dans_program_files), \
                mock.patch.object(mensuelle.sys, "executable", executable), \
                mock.patch.object(mensuelle, "autre_compte", return_value=compte), \
                mock.patch.object(mensuelle, "emplacement_protege", return_value=protege), \
                mock.patch.object(mensuelle, "enregistrer", side_effect=enregistrer) as self.ecrire:
            rendue, messages = mensuelle.verifier("fr", self.reglages)
        return rendue, "\n".join(messages)

    def test_rien_a_dire(self):
        for lue in (None, tache(active=False)):
            self.assertEqual(self.verifier(lue), (None, ""))
        self.assertEqual(self.verifier(tache()), (tache(), ""))
        # une copie ouverte ailleurs, ou une version plus ancienne, n'y touche pas
        ailleurs = r"C:\Users\k1\k1.exe"
        self.assertEqual(self.verifier(tache(), False, ailleurs)[1], "")
        recente = tache(version="1.50", complete=False)
        self.assertEqual(self.verifier(recente, True, ailleurs), (recente, ""))
        self.ecrire.assert_not_called()
        with mock.patch.object(mensuelle, "planifiee", return_value=False):
            self.assertEqual(mensuelle.verifier("fr", self.reglages), (None, []))

    def test_tache_remplacee_par_la_nouvelle_version(self):
        ancienne = tache(programme=r"C:\Program Files\k1rOuX\k1rOuX-v1.43.exe", version="1.43",
                         jour=5, heure=600, prevue=datetime(2027, 1, 5, 10))
        rendue, messages = self.verifier(ancienne)
        self.assertIn("utilise maintenant cette version", messages)
        # jour et heure choisis gardés, et une maintenance à rattraper le reste
        self.assertEqual((rendue.jour, rendue.heure, rendue.prevue),
                         (5, 600, datetime(2027, 1, 5, 10)))
        self.assertEqual(self.verifier(ancienne, accepte=False)[0], ancienne)
        self.assertIn("n'a pas pu être mise à jour", self.verifier(ancienne, accepte=False)[1])

    def test_ancienne_tache_completee_sans_rien_demander(self):
        """Même fichier, réglages de la v1.43 : janvier déjà fait, donc février."""
        rendue, messages = self.verifier(tache(prevue=None, complete=False))
        self.assertEqual((rendue.prevue, messages), (SUIVANTE, ""))

    def test_tache_piegee_remplacee(self):
        """Même nom, mais un fichier que n'importe quel programme peut changer."""
        piege = tache(programme=r"C:\Users\k1\piege.exe", version="9.9")
        self.assertEqual(self.verifier(piege)[0].programme, PROGRAMME)
        self.ecrire.assert_called_once()

    def test_numeros_de_version(self):
        for version, attendu in (("1.44", (1, 44)), ("1.44.0.0", (1, 44, 0, 0)), ("", ()),
                                 (None, ())):
            self.assertEqual(mensuelle.numero(version), attendu)
        self.assertLess(mensuelle.numero("1.9"), mensuelle.numero("1.10"))

    def test_hors_de_program_files(self):
        ancienne = tache(programme=r"C:\Program Files\k1-v1.43.exe", version="1.43")
        _, messages = self.verifier(ancienne, False)
        self.assertIn("encore la version 1.43", messages)
        self.assertEqual(self.verifier(ancienne, False)[1], "")  # dit une seule fois
        disparue = tache(programme=r"C:\Program Files\k1-v1.43.exe", version=None)
        for _ in range(2):  # plus rien ne se lance : rappelé à chaque ouverture
            self.assertIn("n'existe plus", self.verifier(disparue, False)[1])
        self.ecrire.assert_not_called()

    def test_droits_d_un_autre_compte(self):
        lue = tache(prevue=None, complete=False)
        rendue, messages = self.verifier(lue, compte=True)
        self.assertEqual(rendue, lue)
        self.assertIn("les droits d'un autre compte", messages)
        self.ecrire.assert_not_called()


class SansFenetre(AvecReglages):
    """maintenance_auto : ce qui est fait, noté et annoncé."""
    DUE = datetime(2027, 1, 20, 18, 30)

    def setUp(self):
        super().setUp()
        self.remplacer(mensuelle, "est_admin", lambda: True)
        self.remplacer(mensuelle, "tenir", lambda: None)
        self.ouverte = False
        self.remplacer(mensuelle, "fenetre_ouverte", lambda: self.ouverte)
        self.tache = tache(jour=20, heure=18 * 60 + 30, prevue=self.DUE)
        self.remplacer(mensuelle, "lire", lambda: self.tache)
        self.reportees = []
        self.remplacer(mensuelle, "enregistrer", self.enregistrer)

    def enregistrer(self, langue, jour, heure, prevue, programme):
        self.reportees.append((jour, heure, prevue, programme))
        self.tache = self.tache._replace(prevue=prevue)

    def lancer(self, **resultats):
        """resultats : méthode -> (succès, message), fonction, ou exception."""
        self.faits, self.annonces, self.gardes, self.dates = [], [], [], {}
        self.etapes = []
        self.coeur = mock.Mock(partiel=False, rapport="", a_reparer=False, erreurs_disque=None)

        def jouer(methode):
            self.faits.append(methode)
            resultat = resultats.get(methode, (True, f"{methode} bien"))
            if isinstance(resultat, Exception):
                raise resultat
            return resultat() if callable(resultat) else resultat
        for methode in mensuelle.CLES_AUTO:
            getattr(self.coeur, methode).side_effect = lambda m=methode: jouer(m)

        def annoncer(texte, garder=""):
            self.annonces.append(texte)
            if garder:
                self.gardes.append(garder)
        with mock.patch.object(mensuelle, "CoreMaintenance", return_value=self.coeur):
            return mensuelle.maintenance_auto("fr", self.reglages, self.dates.__setitem__, annoncer,
                                              self.etapes.append)

    def abimer(self, message, **etat):
        def resultat():
            for nom, valeur in etat.items():
                setattr(self.coeur, nom, valeur)
            return False, message
        return resultat

    def test_rien_a_signaler(self):
        self.assertTrue(self.lancer())
        self.assertEqual(self.faits, ["clean_temp", "check_disks", "windows_errors",
                                      "device_problems", "run_chkdsk", "check_dism", "check_sfc"])
        # jamais une réparation, ni une question
        appelees = {appel[0] for appel in self.coeur.method_calls}
        self.assertEqual(appelees, set(mensuelle.CLES_AUTO))
        self.assertEqual(self.annonces, [
            "Maintenance mensuelle en cours.\nVous pouvez continuer à utiliser votre PC.",
            "✅ Maintenance mensuelle terminée\u00a0: rien à signaler."])
        self.assertEqual(self.gardes, [])
        self.assertEqual(len(self.etapes), 7)
        self.assertEqual(self.etapes[5], "Maintenance mensuelle en cours.\nÉtape 6 sur 7\u00a0: "
                                         "Vérifier l'image Windows (DISM)")
        self.assertEqual(set(self.dates), set(mensuelle.CLES_AUTO.values()))
        self.assertEqual(self.reportees, [(20, 1110, datetime(2027, 2, 20, 18, 30), PROGRAMME)])
        self.assertEqual((self.lu("faite"), self.lu("mois"), self.lu("reparer")),
                         ("2027-01-20", "2027-01", ""))
        for cle in ("essais", "en_cours", "ouverte"):
            self.assertEqual(self.lu(cle), "", cle)

    def test_deuxieme_lancement_sans_effet(self):
        """Windows rattrape parfois les deux déclencheurs, l'un après l'autre."""
        self.lancer()
        self.assertFalse(self.lancer())
        self.assertEqual((self.faits, self.annonces, self.etapes), ([], [], []))
        # même si Windows avait refusé de repousser la date
        self.tache = self.tache._replace(prevue=self.DUE)
        self.assertFalse(self.lancer())
        self.assertEqual((self.faits, self.annonces), ([], []))
        self.assertEqual(self.tache.prevue, datetime(2027, 2, 20, 18, 30))

    def test_reparation_conseillee(self):
        self.assertTrue(self.lancer(
            run_chkdsk=self.abimer("disque abîmé", erreurs_disque=True),
            check_dism=self.abimer("image abîmée", a_reparer=True, partiel=True),
            check_sfc=(True, "fichiers sains")))
        self.assertEqual(self.lu("reparer"), "chkdsk,dism")
        self.assertEqual(self.annonces[-1],
                         "⚠️ Maintenance mensuelle du 20/01 18:30\u00a0: à regarder\n"
                         "Ouvrez l'application\u00a0: une réparation est conseillée.")
        rappel, = self.gardes
        for texte in ("disque abîmé", "image abîmée", t("fr", "op_dism")):
            self.assertIn(texte, rappel)
        self.assertNotIn("fichiers sains", rappel)
        self.assertEqual((self.dates["chkdsk"], self.dates["dism"], self.dates["sfc"]),
                         ("❌", "⚠️", "✅"))
        with open(os.path.join(self.dossier, "maintenance_auto.log"), encoding="utf-8") as f:
            self.assertIn("✅ fichiers sains", f.read())

    def test_a_regarder_sans_reparation(self):
        self.lancer(check_disks=self.abimer("SMART", partiel=True))
        self.assertEqual(self.lu("reparer"), "")
        self.assertTrue(self.annonces[-1].endswith("Ouvrez l'application pour voir le détail."))

    def test_une_etape_en_panne_n_arrete_pas_les_autres(self):
        with mock.patch.object(mensuelle.erreurs, "noter") as noter:
            self.assertTrue(self.lancer(check_disks=ValueError("panne")))
        noter.assert_called_once()
        self.assertEqual(len(self.faits), len(mensuelle.CLES_AUTO))
        self.assertIn("panne", self.gardes[0])

    def test_rien_n_a_reussi(self):
        """Des lectures seules ne comptent pas comme une maintenance."""
        echecs = {m: (False, "raté") for m, cle in mensuelle.CLES_AUTO.items()
                  if cle in mensuelle.VERIFICATIONS}
        self.assertFalse(self.lancer(**echecs))

    def test_application_ouverte(self):
        self.ouverte = True
        self.assertFalse(self.lancer())
        self.assertEqual(self.faits, [])
        self.assertIn("l'application était ouverte", self.annonces[0])
        self.assertIn("après la prochaine ouverture de votre session", self.annonces[0])
        self.assertEqual(self.reportees, [])  # elle reste à faire
        self.lancer()
        self.assertEqual(self.annonces, [])  # dit une seule fois
        self.ouverte = False
        self.assertTrue(self.lancer())

    def test_manquee_le_mois_dernier(self):
        """Faite avec retard : la suivante garde son jour, sans attendre un mois de plus."""
        self.tache = self.tache._replace(jour=25, heure=720, prevue=datetime(2026, 12, 25, 12))
        self.assertTrue(self.lancer())
        self.assertEqual(self.reportees[0][2], datetime(2027, 1, 25, 12))

    def test_interrompue(self):
        """PC éteint pendant la maintenance : refaite un autre jour, trois fois au plus."""
        for essai in range(1, mensuelle.ESSAIS + 1):
            with self.assertRaises(SystemExit):
                self.lancer(run_chkdsk=self.eteindre)
            self.assertFalse(self.lancer())  # pas deux fois le même jour
            self.assertEqual(self.faits, [])
            message = mensuelle.interrompue("fr", self.reglages)
            self.assertIn("refaite un autre jour" if essai < 3 else "mois prochain", message)
            self.assertEqual(mensuelle.interrompue("fr", self.reglages), "")
            Horloge.heure += timedelta(days=1)
        self.assertEqual(self.reportees, [])
        self.assertFalse(self.lancer())
        self.assertEqual(self.faits, [])
        self.assertIn("interrompue 3 fois", self.annonces[0])
        self.assertEqual(self.reportees[0][2], datetime(2027, 2, 20, 18, 30))
        self.assertEqual(self.lu("faite"), "")

    @staticmethod
    def eteindre():
        raise SystemExit

    def test_trop_longue(self):
        class Minuterie:
            def __init__(minuterie, delai, suite):
                self.assertEqual(delai, mensuelle.LIMITE)
                self.expirer = suite

            start = cancel = lambda _: None
        with mock.patch.object(mensuelle.threading, "Timer", Minuterie):
            self.assertFalse(self.lancer(run_chkdsk=lambda: (self.expirer(), (False, "coupé"))[1]))
        self.coeur.abandonner.assert_called_once()
        self.assertEqual(self.faits[-1], "run_chkdsk")
        self.assertNotIn("chkdsk", self.dates)
        self.assertIn("interrompue avant la fin", self.annonces[-1])
        self.assertEqual((self.lu("en_cours"), self.reportees), ("", []))

    def test_sans_droits_ou_sans_reponse_de_windows(self):
        with mock.patch.object(mensuelle, "est_admin", return_value=False), \
                mock.patch.object(mensuelle.erreurs, "noter"):
            self.assertFalse(self.lancer())
        self.assertEqual(self.faits, [])
        with mock.patch.object(mensuelle, "lire", side_effect=OSError("panne")), \
                mock.patch.object(mensuelle.erreurs, "noter"):
            self.assertTrue(self.lancer())
            self.assertFalse(self.lancer())  # une seule ce mois-ci, même sans la tâche


class ControleSansReparation(unittest.TestCase):
    """DISM et SFC en lecture seule."""
    SAIN = "No component store corruption detected."
    ABIME = "The component store is repairable."

    def setUp(self):
        self.coeur = core.CoreMaintenance(log=lambda texte: None, langue="fr")

    def dism(self, *reponses):
        with mock.patch.object(self.coeur, "_executer", side_effect=reponses) as executer:
            resultat = self.coeur.check_dism()
        self.commandes = [appel[0][0] for appel in executer.call_args_list]
        return resultat, self.coeur.a_reparer

    def test_dism(self):
        sain, abime = (0, self.SAIN), (0, self.ABIME)
        self.assertEqual(self.dism(sain, sain), ((True, t("fr", "dism_sain")), False))
        self.assertEqual([c[-1] for c in self.commandes], ["/CheckHealth", "/ScanHealth"])
        self.assertEqual(self.dism(sain, (0, "autre chose"))[1], False)
        self.assertTrue(self.coeur.partiel)
        for reponses in ((sain, abime), (abime, abime), (abime, sain)):
            self.coeur.a_reparer = False
            self.assertEqual(self.dism(*reponses), ((False, t("fr", "dism_abime")), True))

    def test_dism_en_echec(self):
        (succes, _), a_reparer = self.dism((1726, "Error: 1726"))
        self.assertEqual((succes, a_reparer, len(self.commandes)), (False, False, 1))

    def sfc(self, journal="", message="", code=0, tourne=False):
        self.coeur.a_reparer = self.coeur.partiel = False
        with mock.patch.object(self.coeur, "_executer", return_value=(code, message)) as executer, \
                mock.patch.object(core, "lire_depuis", return_value=(journal, tourne)):
            succes, texte = self.coeur.check_sfc()
        self.assertEqual(executer.call_args[0][0], ["sfc", "/verifyonly"])
        cle = next((c for c in ("sfc_ok", "sfc_abime", "sfc_impossible", "sfc_attente")
                    if texte.startswith(t("fr", c))), None)
        return succes, cle, self.coeur.a_reparer

    def test_sfc(self):
        def sr(*textes):
            return "".join(f"2027-01-01 12:00:00, Info  CSI  0000 [SR] {x}\n" for x in textes)
        sain = sr("Verifying 66 components", "Beginning Verify and Repair transaction",
                  "Verify complete")
        aucune = "Windows Resource Protection did not find any integrity violations."
        trouve = "Windows Resource Protection found integrity violations. Details are included"
        for cas, attendu in (
                ({"journal": sain, "message": aucune}, (True, "sfc_ok", False)),
                ({"journal": sain, "message": "langue inconnue"}, (True, "sfc_ok", False)),
                ({"message": aucune}, (True, "sfc_ok", False)),
                ({"message": trouve}, (False, "sfc_abime", True)),
                ({"message": "a trouvé des violations d'intégrité"}, (False, "sfc_abime", True)),
                # annoncé comme réparé, mais rien ne l'est en simple vérification
                ({"journal": sain + sr('Repairing corrupted file "a.dll" from store'),
                  "message": aucune}, (False, "sfc_abime", True)),
                ({"journal": sain + sr("Repairing 2 components")}, (False, "sfc_abime", True)),
                ({"journal": sain + sr('Cannot repair member file [l:7]"a.dll" of X')},
                 (False, "sfc_abime", True)),
                ({"journal": sain + sr("Repairing 0 components")}, (True, "sfc_ok", False)),
                # jamais « tout va bien » sans l'avoir lu
                ({}, (False, None, False)),
                ({"journal": sr("Verifying 66 components")}, (False, None, False)),
                ({"journal": sain, "tourne": True}, (False, None, False)),
                ({"journal": sain, "code": 1}, (False, None, False)),
                ({"message": "could not perform the requested operation", "code": 1},
                 (False, "sfc_impossible", False))):
            self.assertEqual(self.sfc(**cas), attendu, cas)


class Fond(AvecReglages):
    """Le processus lancé par le Planificateur : notifications et logo seulement."""

    def setUp(self):
        """Qt garde les fenêtres des tests précédents jusqu'à la première vraie boucle. Les détruire
        ici : pendant la maintenance, cela pouvait durer plus que le délai de secours."""
        super().setUp()
        application.sendPostedEvents(None, QEvent.DeferredDelete)
        gc.collect()

    def lancer(self, maintenance, notifications="oui"):
        self.reglages.setValue("notifications", notifications)
        self.reglages.setValue("langue", "fr")
        self.remplacer(main, "preferences", lambda: self.reglages)
        essai = self

        class Notif(main.Notification):
            def montrer(self, titre, texte):
                essai.montrees.append(texte)
                self.duree.start(20)  # Windows prévient que la notification est partie

        class Logo(main.LogoAnime):
            def montrer(self, bulle):
                essai.logo.append(bulle)

            def retirer(self):
                essai.logo.append("retiré")
        self.montrees, self.logo = [], []
        boucle = QEventLoop()
        appli = mock.Mock(exec_=boucle.exec_, quit=boucle.quit)
        secours = QTimer(singleShot=True)
        secours.timeout.connect(lambda: self.bloquees.append(1) or boucle.quit())
        self.bloquees = []
        secours.start(30000)

        def arreter(code):  # le vrai fermerait tous les tests, sans rien dire
            raise AssertionError("le processus s'est arrêté avant la fin de la maintenance")
        with mock.patch.object(main, "QApplication", return_value=appli), \
                mock.patch.object(main, "Notification", Notif), \
                mock.patch.object(main, "LogoAnime", Logo), \
                mock.patch.object(main.os, "_exit", arreter), \
                mock.patch.object(main, "dater_maintenance") as dater, \
                mock.patch.object(mensuelle, "maintenance_auto", maintenance):
            main.maintenance_en_fond()
        self.assertEqual(self.bloquees, [], "le processus ne se fermait pas")
        return dater.called

    @staticmethod
    def complete(langue, reglages, noter_date, annoncer, avancer):
        avancer("Étape 1")
        noter_date("sfc", "⚠️")
        annoncer("Début")
        annoncer("À voir\nDétail", "⚠️ À voir")
        return langue == "fr"

    def test_notifications_et_rappel(self):
        self.assertTrue(self.lancer(self.complete))
        self.assertEqual(self.montrees, ["Début", "À voir\nDétail"])
        self.assertEqual(self.lu("bilan"), "⚠️ À voir")
        self.assertTrue(self.reglages.value("dernier/sfc").endswith("⚠️"))

    def test_notifications_desactivees(self):
        self.assertTrue(self.lancer(self.complete, "non"))
        self.assertEqual((self.montrees, self.lu("bilan")), ([], "⚠️ À voir"))
        self.assertEqual(self.logo[0], "Étape 1")  # il ne dérange pas : montré quand même

    def test_rien_a_faire_se_ferme_sans_rien_montrer(self):
        self.assertFalse(self.lancer(lambda *_: False))
        self.assertEqual(self.montrees, [])
        self.assertEqual(set(self.logo), {"retiré"})

    def test_logo_retire_des_la_fin_du_travail(self):
        """La dernière notification reste ensuite quelques secondes, sans lui."""
        retires = []
        terminer = main.Notification.terminer

        def noter(notif):
            retires.append(list(self.logo))
            terminer(notif)
        self.remplacer(main.Notification, "terminer", noter)
        self.lancer(self.complete)
        self.assertEqual(retires[-1], ["Étape 1", "retiré"])

    def test_textes_de_la_bulle(self):
        """Windows coupe une bulle après 127 caractères."""
        for langue in main.LANGUES:
            for cle in mensuelle.CLES_AUTO.values():
                bulle = t(langue, "mens_debut") + "\n" + t(
                    langue, "perf_etape", n=7, total=7, nom=t(langue, "op_" + cle))
                self.assertEqual(couper(bulle, 127), bulle, (langue, cle))


class Champs(unittest.TestCase):
    def taper(self, champ, texte):
        champ.show()
        champ.setFocus()
        champ.selectAll()
        QTest.keyClicks(champ, texte)
        QTest.keyClick(champ, Qt.Key_Return)
        return champ.value()

    def test_heure_tapee(self):
        for texte, attendue in (("20", 1200), ("20:30", 1230), ("20h30", 1230), ("2030", 1230),
                                ("7:05", 425), ("0", 0), ("23:59", 1439),
                                # incomplète ou impossible : l'heure d'avant revient
                                ("", 720), ("abc", 720)):
            self.assertEqual(self.taper(main.Heure(720), texte), attendue, texte)
        for texte in ("24", "2460", "12:60"):
            self.assertIn(self.taper(main.Heure(720), texte), range(1440), texte)
        self.assertEqual(main.Heure(5).text(), "00:05")

    def test_boutons_de_l_heure(self):
        for depart, moins, plus in ((720, 690, 750), (725, 720, 750), (1410, 1380, 0),
                                    (0, 1410, 30), (1439, 1410, 0)):
            for bouton, attendue in ((0, moins), (1, plus)):
                heure = main.Heure(depart)
                heure.boutons[bouton].click()
                self.assertEqual(heure.value(), attendue, (depart, bouton))

    def test_jour(self):
        jour = main.Nombre(1, 28)
        jour.boutons[0].click()
        self.assertEqual(jour.value(), 1)
        jour.boutons[1].click()
        self.assertEqual(jour.value(), 2)
        self.assertEqual(self.taper(jour, "28"), 28)
        self.assertLessEqual(self.taper(jour, "31"), 28)


class DansLApplication(AvecReglages):
    def setUp(self):
        super().setUp()
        self.remplacer(main, "datetime", Horloge)
        self.remplacer(main, "preferences", lambda: self.reglages)
        self.remplacer(main, "enregistrer_image", lambda *_: "")
        self.remplacer(main, "redemarrage_en_attente", lambda: False)
        self.remplacer(main.VerifPlanification, "start", lambda _: None)
        self.remplacer(mensuelle, "emplacement_protege", lambda: True)
        self.remplacer(mensuelle, "protege", dans_program_files)
        self.remplacer(mensuelle, "autre_compte", lambda: False)
        self.addCleanup(main.orienter, "fr")
        self.addCleanup(gc.collect)
        gc.collect()

    def ouvrir(self, langue="fr", lue=None, messages=()):
        self.reglages.setValue("langue", langue)
        main.orienter(langue)
        fenetre = main.MainWindow()
        self.addCleanup(fenetre.deleteLater)
        fenetre.montrer_planification(lue, messages)
        return fenetre

    def regler(self, fenetre, geste=None, texte=None):
        """Clique sur l'option de ⚙, fait « geste », puis clique sur « texte » (Entrée sinon)."""
        self.dialogues = []

        def executer(dialogue):
            dialogue.show()
            application.processEvents()
            self.dialogues.append(" ".join(e.text() for e in dialogue.findChildren(QLabel)))
            self.par_defaut = [b.text() for b in dialogue.findChildren(QPushButton) if b.isDefault()]
            if geste:
                geste(dialogue.findChildren(main.Nombre)[0], dialogue.findChild(main.Heure))
                self.dialogues.append(dialogue.findChild(QLabel, "prochaine").text())
            if texte:
                next(b for b in dialogue.findChildren(QPushButton) if b.text() == texte).click()
            else:
                QTest.keyClick(dialogue.focusWidget() or dialogue, Qt.Key_Return)
            self.assertFalse(dialogue.isVisible())
            return dialogue.result()

        def enregistrer(langue, jour, heure, prevue, programme):
            return tache(jour=jour, heure=heure, prevue=prevue) if self.accepte else None
        with mock.patch.object(main.QDialog, "exec_", executer), \
                mock.patch.object(QMessageBox, "information") as self.information, \
                mock.patch.object(QMessageBox, "warning") as self.avertissement, \
                mock.patch.object(mensuelle, "supprimer", side_effect=lambda: self.accepte) \
                as self.supprimer, \
                mock.patch.object(mensuelle, "enregistrer", side_effect=enregistrer) as ecrire:
            fenetre.action_planif.trigger()
        return [appel[0][1:] for appel in ecrire.call_args_list]

    accepte = True

    def test_activer(self):
        fenetre = self.ouvrir()
        self.assertEqual(fenetre.action_planif.text(), "Maintenance mensuelle planifiée…")
        self.assertEqual(self.regler(fenetre), [])  # Entrée annule
        self.assertEqual(self.par_defaut, ["Annuler"])
        self.assertFalse(fenetre.action_planif.isChecked())
        self.assertEqual(self.regler(fenetre, texte="Activer"), [(1, 720, SUIVANTE, None)])
        self.assertTrue(fenetre.action_planif.isChecked())
        self.assertIn("\tProchaine\u00a0: 01/02/2027 à 12:00", fenetre.action_planif.text())

    def test_annuler_garde_la_case(self):
        fenetre = self.ouvrir(lue=tache())
        self.assertEqual(self.regler(fenetre, texte="Annuler"), [])
        self.assertTrue(fenetre.action_planif.isChecked())

    def test_changer_de_jour_sans_en_faire_deux(self):
        """Janvier est fait : le 25 janvier n'en lance pas une deuxième."""
        self.reglages.setValue("mensuelle/faite", "2027-01-01")
        fenetre = self.ouvrir(lue=tache())
        appels = self.regler(fenetre, lambda jour, heure: (jour.setValue(25), heure.setValue(1200)),
                             "Enregistrer")
        self.assertEqual(appels, [(25, 1200, datetime(2027, 2, 25, 20), None)])
        self.assertIn("25/02/2027 à 20:00", self.dialogues[1])
        self.assertIn("celle de ce mois est déjà faite", self.dialogues[1])

    def test_changer_d_heure_ne_lance_rien_tout_de_suite(self):
        """Une heure déjà passée attend le mois suivant."""
        fenetre = self.ouvrir(lue=tache())
        for heure, attendue in ((18 * 60, datetime(2027, 2, 20, 18)),
                                (19 * 60, datetime(2027, 1, 20, 19))):
            (_, _, prevue, _), = self.regler(
                fenetre, lambda j, h: (j.setValue(20), h.setValue(heure)), "Enregistrer")
            self.assertEqual(prevue, attendue)

    def test_rattrapage_garde_si_rien_ne_change(self):
        manquee = tache(prevue=datetime(2027, 1, 1, 12))
        fenetre = self.ouvrir(lue=manquee)
        self.assertEqual(self.regler(fenetre, texte="Enregistrer"),
                         [(1, 720, manquee.prevue, None)])
        self.assertIn("à la prochaine ouverture de session", self.dialogues[0])

    def test_desactiver(self):
        for cle in ("faite", "mois", "essais"):
            self.reglages.setValue("mensuelle/" + cle, "2027-01")
        fenetre = self.ouvrir(lue=tache())
        self.assertEqual(self.regler(fenetre, texte="Désactiver"), [])
        self.supprimer.assert_called_once()
        self.assertFalse(fenetre.action_planif.isChecked())
        self.assertEqual(fenetre.action_planif.text(), "Maintenance mensuelle planifiée…")
        self.assertEqual([self.lu(c) for c in ("faite", "mois", "essais")], ["", "", ""])

    def test_refus_de_windows(self):
        self.accepte = False
        fenetre = self.ouvrir()
        self.regler(fenetre, texte="Activer")
        self.avertissement.assert_called_once()
        self.assertFalse(fenetre.action_planif.isChecked())
        fenetre = self.ouvrir(lue=tache())
        self.regler(fenetre, texte="Désactiver")
        self.avertissement.assert_called_once()
        self.assertTrue(fenetre.action_planif.isChecked())

    def test_activation_impossible_ici(self):
        fenetre = self.ouvrir()
        for nom, valeur, attendu in (("autre_compte", True, "un autre compte Windows"),
                                     ("emplacement_protege", False, "Program Files")):
            with mock.patch.object(mensuelle, nom, return_value=valeur):
                self.assertEqual(self.regler(fenetre, texte="Activer"), [])
            self.assertEqual(self.dialogues, [])
            self.assertIn(attendu, self.information.call_args[0][2])
            self.assertFalse(fenetre.action_planif.isChecked())

    def test_copie_ouverte_ailleurs(self):
        """Elle peut changer l'heure, mais la tâche garde le .exe protégé."""
        fenetre = self.ouvrir(lue=tache())
        with mock.patch.object(mensuelle, "emplacement_protege", return_value=False):
            (*_, programme), = self.regler(fenetre, texte="Enregistrer")
            self.assertEqual(programme, PROGRAMME)
            for refusee in (tache(version=None), tache(programme=r"C:\Users\k1\piege.exe")):
                fenetre.montrer_planification(refusee)
                self.assertEqual(self.regler(fenetre, texte="Enregistrer"), [])
                self.information.assert_called_once()

    def test_reponse_de_windows(self):
        fil, recues = main.VerifPlanification("fr"), []
        fil.resultat.connect(lambda *valeurs: recues.append(valeurs), Qt.DirectConnection)
        with mock.patch.object(mensuelle, "verifier", return_value=(tache(), ["a"])):
            fil.run()
        with mock.patch.object(mensuelle, "verifier", side_effect=OSError("panne")), \
                mock.patch.object(main.erreurs, "noter"):
            fil.run()
        self.assertEqual(recues, [(tache(), ["a"]), (main.INCONNUE, [])])
        # la case reste cochée, sans inventer de date
        self.assertEqual(self.ouvrir(lue=main.INCONNUE).action_planif.text(),
                         "Maintenance mensuelle planifiée…")

    def journal(self, fenetre):
        return fenetre.journal.toPlainText()

    def test_messages_jamais_au_milieu_d_une_operation(self):
        fenetre = self.ouvrir(lue=tache(), messages=["✅ Tout neuf"])
        self.assertIn("Tout neuf", self.journal(fenetre))
        fenetre.worker = mock.Mock()
        with mock.patch.object(main.QTimer, "singleShot") as plus_tard:
            fenetre.dire_mensuelle(["✅ Encore"])
        self.assertNotIn("Encore", self.journal(fenetre))
        fenetre.worker = None
        plus_tard.call_args[0][1]()
        self.assertIn("Encore", self.journal(fenetre))

    def test_reparation_recommandee(self):
        for cles, conseil, disque, windows in (
                ("chkdsk", "Réparation conseillée", True, False),
                ("sfc", "Réparation conseillée", False, True),
                ("chkdsk,dism", "Deux réparations conseillées", True, True),
                ("", None, False, False), ("n'importe quoi", None, False, False)):
            self.reglages.setValue("mensuelle/bilan", "⚠️ À voir")
            self.reglages.setValue("mensuelle/reparer", cles)
            fenetre = self.ouvrir()
            fenetre.montrer_mensuelle()
            texte = self.journal(fenetre)
            self.assertIn("À voir", texte)
            self.assertEqual(conseil is not None, "conseillée" in texte, cles)
            self.assertIn(conseil or "", texte)
            self.assertEqual((not fenetre.reparer.isHidden(),
                              not fenetre.reparer_windows.isHidden()), (disque, windows), cles)
            self.assertEqual(self.lu("bilan"), "")  # dit une seule fois

    def test_bouton_garde_jusqu_a_la_reparation(self):
        self.reglages.setValue("mensuelle/reparer", "chkdsk,dism,sfc")
        fenetre = self.ouvrir()
        fenetre.montrer_mensuelle()
        for resultats, reste in (
                ([("dism", False), ("clean", True)], "chkdsk,dism,sfc"),
                ([("dism", True), ("sfc", None)], "chkdsk,sfc"),
                ([("repair", True)], "sfc"), ([("sfc", True)], "")):
            fenetre.montrer_reparations(resultats)
            self.assertEqual(self.lu("reparer"), reste)
            self.assertEqual(not fenetre.reparer_windows.isHidden(), "sfc" in reste)

    def test_bouton_de_reparation(self):
        """Un point de restauration, puis DISM, puis SFC, avec la question habituelle."""
        fenetre = self.ouvrir()
        with mock.patch.object(fenetre, "lancer") as lancer:
            fenetre.reparer_windows.click()
        lancer.assert_called_once_with(["restore", "dism", "sfc"])
        fenetre.activer(False)
        self.assertFalse(fenetre.reparer_windows.isEnabled())

    def test_jamais_deux_controles_en_meme_temps(self):
        fenetre = mock.Mock(langue="fr", worker=None)
        fenetre.confirmer.return_value = False
        with mock.patch.object(mensuelle, "ouvert", return_value=True), \
                mock.patch.object(QMessageBox, "information") as information:
            main.MainWindow.lancer(fenetre, ["dism"])
            information.assert_called_once()
            fenetre.confirmer.assert_not_called()
            main.MainWindow.lancer(fenetre, ["bin"])
            information.assert_called_once()
            fenetre.confirmer.assert_called_once()

    def test_en_cours_ou_interrompue(self):
        self.reglages.setValue("mensuelle/en_cours", "2027-01-20T12:00:00")
        self.reglages.setValue("mensuelle/essais", "2027-01|2027-01-20|1")
        fenetre = self.ouvrir()
        with mock.patch.object(mensuelle, "ouvert", return_value=True):
            fenetre.montrer_mensuelle()
        self.assertIn("en cours en arrière-plan", self.journal(fenetre))
        self.assertNotIn("interrompue", self.journal(fenetre))
        fenetre.montrer_mensuelle()
        self.assertIn("du 20/01 12:00 : interrompue avant la fin", self.journal(fenetre))

    def test_textes_entiers_dans_les_12_langues(self):
        police = QFont("Tahoma", 8)  # celle de l'application sous Windows
        if QFontInfo(police).family() != "Tahoma":
            self.skipTest("police Tahoma absente")
        self.addCleanup(application.setFont, application.font())
        application.setFont(police)
        for langue in main.LANGUES:
            fenetre = self.ouvrir(langue, tache())
            fenetre.setAttribute(Qt.WA_DontShowOnScreen)
            fenetre.reparer_windows.show()
            fenetre.show()
            application.processEvents()
            self.assertGreaterEqual(fenetre.reparer_windows.width(),
                                    fenetre.reparer_windows.sizeHint().width(), langue)

            def mesurer(dialogue):
                dialogue.show()
                application.processEvents()
                for element in (*dialogue.findChildren(QLabel), *dialogue.findChildren(QPushButton)):
                    with self.subTest(langue=langue, texte=element.text()):
                        if isinstance(element, QLabel) and element.wordWrap():
                            self.assertGreaterEqual(
                                element.height(), element.heightForWidth(element.width()))
                        else:
                            self.assertGreaterEqual(element.width(), element.sizeHint().width())
                dialogue.reject()
                return QDialog.Rejected
            with mock.patch.object(main.QDialog, "exec_", mesurer):
                self.assertIsNone(fenetre.choisir_mensuelle(tache()))

    def test_notifications_entieres_dans_les_12_langues(self):
        """Windows coupe un texte de plus de 255 caractères."""
        date = f"{MAINTENANT:%d/%m %H:%M}"
        for langue in main.LANGUES:
            for cles in (("mens_debut", "mens_debut_2"), ("mens_fin",), ("mens_interrompue",),
                         ("mens_abandon",), ("mens_ouverte", "mens_rattrapage"),
                         ("mens_avis", "mens_notif_reparer"), ("mens_avis", "mens_notif")):
                texte = "⚠️ " + "\n".join(t(langue, c, date=date, n=3) for c in cles)
                self.assertLess(len(texte.encode("utf-16-le")) // 2, 256, (langue, cles))
                self.assertNotRegex(texte, r"[{}]")


if __name__ == "__main__":
    unittest.main()
