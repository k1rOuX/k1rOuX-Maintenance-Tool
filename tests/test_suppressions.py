"""Tests des suppressions, sur des dossiers temporaires et un registre simulé."""
import contextlib
import hashlib
import os
import struct
import sys
import tempfile
import time
import unittest
from datetime import datetime
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core
import demarrage
import diagnostic
import langues
import orphelins
import suppression
import systeme
import tableau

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

    def creation_comme_modification(self):
        """Un fichier créé par un test vient de naître : sa création suit ici la date choisie."""
        remplacement = mock.patch.object(diagnostic, "date_creation", lambda infos: infos.st_mtime)
        remplacement.start()
        self.addCleanup(remplacement.stop)


class GrosFichiers(Base):
    def test_seuls_les_fichiers_choisis(self):
        choisi = creer(self.dossier, "choisi.bin")
        autre = creer(self.dossier, "autre.bin")
        self.coeur.selection = ([choisi], False, [(7, choisi), (7, autre)], set())
        succes, resume = self.coeur.delete_files()
        self.assertTrue(succes)
        # définitif : le journal le dit, et ne parle pas d'échecs quand il n'y en a pas
        self.assertEqual(resume, "1 fichier(s) supprimé(s) définitivement, 1 Ko libérés.")
        self.assertFalse(os.path.exists(choisi))
        self.assertTrue(os.path.exists(autre))

    def test_corbeille_sans_suppression_definitive(self):
        fichier = creer(self.dossier, "a.bin")
        self.coeur.selection = ([fichier], True, [(7, fichier)], set())
        with mock.patch.object(core, "vers_corbeille", return_value="corbeille") as corbeille, \
                mock.patch.object(suppression, "effacer") as effacer:
            self.coeur.delete_files()
        corbeille.assert_called_once_with(fichier)
        effacer.assert_not_called()

    def test_fichier_protege_conserve(self):
        fichier = creer(self.dossier, "a.bin")
        self.coeur.selection = ([fichier], False, [(7, fichier)], set())
        with mock.patch.object(core, "supprimable", return_value=False):
            succes, resume = self.coeur.delete_files()
        self.assertFalse(succes)
        self.assertEqual(resume.splitlines(), [
            "Aucun fichier supprimé.", "❌ Non fait\u00a0: 1", "💡 " + langues.t("fr", "conseil_fichier"),
            langues.t("fr", "rapport")])  # refusé par l'application : pas de « message de Windows »
        self.assertTrue(os.path.exists(fichier))


    def test_cause_de_l_echec_et_conseil(self):
        """Court dans le journal ; le détail technique va dans le journal enregistré."""
        occupe = OSError(32, "Le fichier est utilisé par un autre processus")
        refus = PermissionError(13, "Accès refusé")
        fichiers = [creer(self.dossier, n) for n in ("a.bin", "b.bin")]
        for langue in ("fr", "en", *langues.AUTRES):
            self.coeur.langue = langue
            self.coeur.selection = (fichiers, False, [(7, f) for f in fichiers], set())
            with mock.patch.object(suppression, "effacer", side_effect=[occupe, refus]):
                lignes = self.coeur.delete_files()[1].splitlines()
            self.assertEqual(lignes, [
                langues.t(langue, "suppr_aucun"), "❌ " + langues.t(langue, "echec_refus", n=1),
                "❌ " + langues.t(langue, "echec_autre", n=1),
                langues.t(langue, "message_windows", texte=occupe.strerror),
                "💡 " + langues.t(langue, "conseil_fichier"), langues.t(langue, "rapport")])
            for attendu in (*fichiers, "Accès refusé"):
                self.assertIn(attendu, self.coeur.rapport)


def fiche(chemin, taille, version=2):
    """« $I… » : ce que Windows note pour chaque élément de la corbeille."""
    longueur = struct.pack("<i", len(chemin) + 1) if version == 2 else b""
    return struct.pack("<3q", version, taille, 0) + longueur + (chemin + "\0").encode("utf-16-le")


class IssueDeLaCorbeille(Base):
    """Un fichier trop gros n'y va pas : Windows propose de le supprimer définitivement."""
    def supprimer(self, issues, langue="fr"):
        """Rend l'icône du journal, les lignes par fichier et le résumé."""
        fichiers = {creer(self.dossier, f"{n}.bin"): i for n, i in enumerate(issues)}
        lignes = []
        self.coeur.log, self.coeur.langue = lignes.append, langue
        self.coeur.partiel, self.coeur.etat = False, None
        self.coeur.selection = (list(fichiers), True, [(7, f) for f in fichiers], set())

        def vers_corbeille(chemin):
            if fichiers[chemin] == "echec":
                raise OSError("corbeille")
            return fichiers[chemin]

        with mock.patch.object(core, "vers_corbeille", vers_corbeille):
            succes, resume = self.coeur.delete_files()
        self.restants = len(self.coeur.gros_fichiers)
        icone = tableau.icone(None if self.coeur.partiel else succes, self.coeur.etat)
        return icone, "\n".join(lignes), resume

    def test_journal_fidele(self):
        icone, journal, resume = self.supprimer(["corbeille"])
        self.assertEqual((icone, self.restants), ("✅", 0))
        self.assertIn("1 fichier(s) envoyé(s) à la corbeille", resume)
        self.assertNotIn("définitivement", journal + resume)
        self.assertNotIn("❌", resume)

        icone, journal, resume = self.supprimer(["direct"])
        self.assertEqual((icone, self.restants), ("✅", 0))
        self.assertIn("définitivement", journal)
        self.assertIn("définitivement", resume)
        self.assertNotIn("envoyé(s) à la corbeille", resume)

        icone, journal, resume = self.supprimer(["garde"])  # « Non » à la question de Windows
        self.assertEqual((icone, self.restants), ("🔵", 1))
        self.assertIn("🔵 ", journal)
        self.assertNotIn("❌", resume)

        icone, _, resume = self.supprimer(["corbeille", "direct", "garde", "inconnu", "echec"])
        self.assertEqual((icone, self.restants), ("⚠️", 2))
        self.assertEqual(len(resume.splitlines()), 7)
        self.assertIn("❌ Non fait\u00a0: 1", resume.splitlines())
        icone, _, resume = self.supprimer(["echec"])
        self.assertEqual((icone, resume.splitlines()[0]), ("❌", "Aucun fichier supprimé."))

    def test_textes_dans_chaque_langue(self):
        for langue in ("fr", "en", *langues.AUTRES):
            resume = self.supprimer(["corbeille", "direct", "garde", "inconnu"], langue)[2]
            self.assertEqual(len(resume.splitlines()), 4, langue)

    def test_fiche_de_windows(self):
        chemin = "C:\\Users\\Zoé\\gros fichier.iso"
        for version in (1, 2):
            donnees = fiche(chemin, 8 * 1024 ** 3, version)
            if version == 1:  # avant Windows 10 : toujours 520 octets pour le chemin
                donnees = donnees.ljust(24 + 520, b"\0")
            self.assertEqual(core.lire_fiche(donnees), (8 * 1024 ** 3, chemin))
        for donnees in (b"", b"x" * 100, donnees[:20]):
            self.assertIsNone(core.lire_fiche(donnees))

    def test_presence_dans_la_corbeille(self):
        fichier = os.path.join(self.dossier, "sous", "a.iso")
        ecran = mock.patch.object(core.os.path, "ismount", lambda d: d == self.dossier)
        ecran.start()
        self.addCleanup(ecran.stop)
        self.assertIsNone(core.fiches_corbeille(fichier))
        self.assertIsNone(core.dans_corbeille(fichier, 7, None))  # illisible : rien d'affirmé
        sid = os.path.join(self.dossier, "$Recycle.Bin", "S-1-5-21-1")
        os.makedirs(sid)

        def ecrire(nom, contenu):
            with open(os.path.join(sid, nom), "wb") as f:
                f.write(contenu)

        # un double déjà supprimé, de même taille, ne trompe pas
        ecrire("$IANCIEN.iso", fiche(fichier, 7))
        avant = core.fiches_corbeille(fichier)
        self.assertEqual(len(avant), 1)
        self.assertIs(core.dans_corbeille(fichier, 7, avant), False)
        ecrire("$RNOUVEAU.iso", fiche(fichier, 7))  # le contenu, pas une fiche
        self.assertIs(core.dans_corbeille(fichier, 7, avant), False)
        ecrire("$IABIME.iso", b"abc")
        self.assertIsNone(core.dans_corbeille(fichier, 7, avant))
        for contenu in (fiche(fichier.upper(), 1), fiche("C:\\autre~1.iso", 7)):
            ecrire("$INOUVEAU.iso", contenu)
            self.assertIs(core.dans_corbeille(fichier, 7, avant), True)

    def test_reponse_a_la_question_de_windows(self):
        """Chaque issue est lue dans ce que Windows a fait du fichier, jamais dans un texte."""
        def operation(code=0, abandon=0, efface=True):
            def appel(reference):
                if efface:
                    os.remove(self.fichier)
                reference._obj.fAnyOperationsAborted = abandon
                return code
            return appel

        for options, trouve, attendu in (
                ({}, True, "corbeille"), ({}, False, "direct"), ({}, None, "inconnu"),
                ({"abandon": 1, "efface": False}, False, "garde"),
                ({"code": 1223, "efface": False}, False, "garde"),
                ({"code": 5, "efface": False}, False, None)):
            self.fichier = creer(self.dossier, "a.iso")
            windll = mock.Mock()
            windll.shell32.SHFileOperationW = operation(**options)
            with mock.patch.object(core.ctypes, "windll", windll, create=True), \
                    mock.patch.object(core, "fiches_corbeille", return_value=set()), \
                    mock.patch.object(core, "dans_corbeille", return_value=trouve):
                if attendu:
                    self.assertEqual(core.vers_corbeille(self.fichier), attendu)
                else:
                    self.assertRaises(OSError, core.vers_corbeille, self.fichier)


class Nettoyage(Base):
    def test_recents_et_fichiers_hors_dossier_epargnes(self):
        self.creation_comme_modification()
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

    def test_fichiers_qui_viennent_d_etre_extraits_epargnes(self):
        # une archive extraite à l'instant rend aux fichiers leur date d'origine
        temp = os.path.join(self.dossier, "temp")
        extrait = creer(temp, "installation", "pilote.dll", ancien=True)
        vide = os.path.join(temp, "installation", "vide")
        os.mkdir(vide)
        os.utime(vide, (ANCIEN, ANCIEN))
        limite = time.time() - 86400
        compte = {"supprimes": 0, "ignores": 0, "octets": 0}
        self.coeur._vider(temp, limite, compte)
        self.assertTrue(os.path.exists(extrait))
        self.assertTrue(os.path.isdir(vide))
        self.assertEqual(compte["supprimes"], 0)
        self.assertEqual(self.coeur._peser(temp, limite, []), 0)  # l'aperçu dit la même chose

    def test_categorie_non_cochee_intacte(self):
        self.creation_comme_modification()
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


class DossierRemplacePendantLeNettoyage(Base):
    """Un programme sans droits administrateur échange un dossier contre un lien, entre le
    contrôle et l'effacement : rien ne doit être supprimé hors du dossier nettoyé."""
    def setUp(self):
        super().setUp()
        self.creation_comme_modification()
        self.temp = os.path.join(self.dossier, "temp")
        self.dehors = os.path.join(self.dossier, "documents")
        self.piege = os.path.join(self.temp, "piege")
        self.compte = {"supprimes": 0, "ignores": 0, "octets": 0}

    def echanger(self):
        os.rename(self.piege, self.piege + "_avant")
        lier(self.dehors, self.piege)

    def vider(self, au_moment):
        """Nettoie ; l'échange a lieu au dernier contrôle de l'élément nommé au_moment."""
        effacer = suppression.effacer

        def echanger_puis_effacer(chemin, **options):
            if os.path.basename(chemin) == au_moment:
                self.echanger()
            effacer(chemin, **options)

        with mock.patch.object(suppression, "effacer", echanger_puis_effacer):
            self.coeur._vider(self.temp, time.time() - 86400, self.compte)

    def test_fichier_hors_du_dossier_conserve(self):
        creer(self.piege, "a.txt", ancien=True)
        important = creer(self.dehors, "a.txt", ancien=True)
        self.vider("a.txt")
        self.assertTrue(os.path.exists(important))
        self.assertEqual((self.compte["supprimes"], self.compte["ignores"]), (0, 1))

    def test_dossier_hors_du_dossier_conserve(self):
        for parent in (self.piege, self.dehors):
            os.makedirs(os.path.join(parent, "vide"))
        os.utime(os.path.join(self.piege, "vide"), (ANCIEN, ANCIEN))
        self.vider("vide")
        self.assertTrue(os.path.isdir(os.path.join(self.dehors, "vide")))

    def test_dossier_principal_remplace(self):
        important = creer(self.dehors, "a.txt", ancien=True)
        lier(self.dehors, self.temp)
        self.coeur._vider(self.temp, time.time() - 86400, self.compte)
        self.assertTrue(os.path.exists(important))
        self.assertEqual(self.compte["supprimes"], 0)


class SuppressionSure(Base):
    def test_fichier_et_dossier_vide(self):
        fichier = creer(self.dossier, "Été", "a b.txt")
        with self.assertRaises(OSError):  # dossier non vide
            suppression.effacer(os.path.dirname(fichier), dossier=True)
        suppression.effacer(fichier)
        self.assertFalse(os.path.exists(fichier))
        suppression.effacer(os.path.dirname(fichier), dossier=True)
        self.assertEqual(os.listdir(self.dossier), [])

    def test_forme_longue_des_chemins(self):
        self.assertEqual(suppression._long("C:\\Temp\\a.txt"), "\\\\?\\C:\\Temp\\a.txt")
        self.assertEqual(suppression._long("\\\\serveur\\partage\\a.txt"),
                         "\\\\?\\UNC\\serveur\\partage\\a.txt")

    def test_nature_inattendue_refusee(self):
        fichier = creer(self.dossier, "sous", "a.txt")
        with self.assertRaises(OSError):
            suppression.effacer(os.path.dirname(fichier))
        with self.assertRaises(OSError):
            suppression.effacer(fichier, dossier=True)
        with self.assertRaises(FileNotFoundError):
            suppression.effacer(fichier + "x")
        self.assertTrue(os.path.exists(fichier))

    def test_lien_jamais_suivi(self):
        fichier = creer(self.dossier, "cible", "a.txt")
        lien = os.path.join(self.dossier, "lien")
        lier(os.path.dirname(fichier), lien)
        for chemin, options in ((os.path.join(lien, "a.txt"), {}), (lien, {"dossier": True})):
            with self.assertRaises(suppression.Deplace):
                suppression.effacer(chemin, **options)
        self.assertTrue(os.path.exists(fichier))

    def test_fichier_ouvert_ailleurs(self):
        fichier = creer(self.dossier, "a.txt")
        if sys.platform != "win32":
            self.skipTest("Windows seul refuse d'effacer un fichier ouvert")
        with open(fichier):
            with self.assertRaises(PermissionError):
                suppression.effacer(fichier)
        self.assertTrue(os.path.exists(fichier))


class Services(Base):
    def purger(self, refus_arret=(), refus_relance=(), dependants=None):
        """Purge de Windows Update avec un état propre à chaque service."""
        dependants = dependants or {}
        etats = {"wuauserv": "RUNNING", "bits": "RUNNING"}
        etats.update(dict.fromkeys(sum(dependants.values(), []), "RUNNING"))
        relances = []

        def commande(programme, verbe, service, *_):
            if programme == "sc":
                return 0, etats[service]
            if verbe == "stop":  # « /y » arrête d'abord les services dépendants
                etats.update(dict.fromkeys(dependants.get(service, []), "STOPPED"))
                if service in refus_arret:
                    return 2, ""
                etats[service] = "STOPPED"
            else:
                relances.append(service)
                if service in refus_relance:
                    return 2, ""
                etats[service] = "RUNNING"
            return 0, ""

        self.coeur.partiel = False
        self.coeur.selection = ["wu"]
        with mock.patch.object(self.coeur, "_dossiers_nettoyage", return_value={"wu": ([], 0)}), \
                mock.patch.object(self.coeur, "_blocage", return_value=""), \
                mock.patch.object(self.coeur, "_dependants",
                                  side_effect=lambda s: dependants.get(s, [])), \
                mock.patch.object(self.coeur, "_service", side_effect=commande):
            message = self.coeur.purge_caches()[1]
        return message, etats, relances

    def test_services_dependants_relances(self):
        """« net stop /y » les arrête aussi, même quand il échoue ensuite."""
        for refus in ((), ("bits",)):
            _, etats, relances = self.purger(refus, dependants={"bits": ["d1", "d2"]})
            self.assertEqual(set(etats.values()), {"RUNNING"}, refus)
            self.assertLess(relances.index("d1"), relances.index("d2"))
        message, _, _ = self.purger(refus_relance=("d2",), dependants={"bits": ["d1", "d2"]})
        self.assertIn(core.t("fr", "service_arrete", s="d2"), message)
        self.assertTrue(self.coeur.partiel)

    def test_lecture_des_dependants(self):
        for reponse, attendu in (((0, "d1\nd2\nfini"), ["d1", "d2"]), ((0, "fini"), []),
                                 ((0, ""), None), ((1, "refus"), None)):
            with mock.patch.object(self.coeur, "_powershell", return_value=reponse):
                if attendu is None:  # inconnus : rien ne sera arrêté
                    self.assertRaises(OSError, self.coeur._dependants, "bits")
                else:
                    self.assertEqual(self.coeur._dependants("bits"), attendu)

    def test_etat_inconnu_ne_touche_pas_au_cache(self):
        cache = creer(self.dossier, "wu", "maj.cab", ancien=True)
        dossiers = {"wu": ([os.path.dirname(cache)], 0)}
        for service in ("wuauserv", "bits"):
            for reponse in ((1060, "RUNNING"), (0, "STATE : 3 STOP_PENDING"), (0, "")):
                def commande(programme, verbe, nom, *_):
                    if programme != "sc":
                        return 0, ""
                    return reponse if nom == service else (0, "STOPPED")

                self.coeur.partiel = False
                self.coeur.selection = ["wu"]
                with mock.patch.object(self.coeur, "_dossiers_nettoyage", return_value=dossiers), \
                        mock.patch.object(self.coeur, "_blocage", return_value=""), \
                        mock.patch.object(self.coeur, "_service", side_effect=commande):
                    self.coeur.purge_caches()
                self.assertTrue(os.path.exists(cache), (service, reponse))
                self.assertTrue(self.coeur.partiel)

    def test_tout_est_relance(self):
        _, etats, relances = self.purger()
        self.assertEqual(relances, ["wuauserv", "bits"])
        self.assertEqual(set(etats.values()), {"RUNNING"})
        self.assertFalse(self.coeur.partiel)

    def test_relance_refusee_signale_le_bon_service(self):
        for refuse, autre in (("wuauserv", "bits"), ("bits", "wuauserv")):
            message, etats, _ = self.purger(refus_relance=(refuse,))
            self.assertTrue(self.coeur.partiel)
            self.assertIn(refuse, message)
            self.assertNotIn(autre, message)
            self.assertEqual(etats[autre], "RUNNING")

    def test_arret_refuse_relance_le_premier_service(self):
        _, etats, relances = self.purger(refus_arret=("bits",))
        self.assertEqual(relances, ["wuauserv"])
        self.assertEqual(set(etats.values()), {"RUNNING"})
        self.assertTrue(self.coeur.partiel)


class ExceptionsDesServices(Base):
    def purger(self, panne):
        appels = []

        def commande(*arguments):
            appels.append(arguments[:3])
            if arguments[:3] == panne:
                raise OSError("panne")
            return 0, "RUNNING"

        self.coeur.partiel = False
        self.coeur.selection = ["wu"]
        with mock.patch.object(self.coeur, "_dossiers_nettoyage", return_value={"wu": ([], 0)}), \
                mock.patch.object(self.coeur, "_blocage", return_value=""), \
                mock.patch.object(self.coeur, "_dependants", return_value=[]), \
                mock.patch.object(self.coeur, "_service", side_effect=commande):
            self.coeur.purge_caches()
        self.assertTrue(self.coeur.partiel or panne is None)
        return appels

    def test_panne_sur_le_second_service(self):
        for panne in (("sc", "query", "bits"), ("net", "stop", "bits")):
            self.assertIn(("net", "start", "wuauserv"), self.purger(panne), panne)

    def test_panne_de_relance_n_empeche_pas_l_autre(self):
        appels = self.purger(("net", "start", "wuauserv"))
        self.assertIn(("net", "start", "bits"), appels)


class DossierTempRedirige(Base):
    def test_cible_intacte_et_signalee(self):
        dehors = creer(self.dossier, "documents", "important.txt", ancien=True)
        temp = os.path.join(self.dossier, "temp")
        lier(os.path.dirname(dehors), temp)
        with mock.patch.dict(os.environ, {"TEMP": temp + os.sep}, clear=True), \
                mock.patch.object(systeme, "dossier_local", return_value=""):
            succes, message = self.coeur.clean_temp()
        self.assertFalse(succes)
        self.assertTrue(self.coeur.partiel)
        self.assertIn("jonction", message)
        self.assertTrue(os.path.exists(dehors))


class DossierTempInhabituel(Base):
    def setUp(self):
        super().setUp()
        self.creation_comme_modification()
        self.temporaire = creer(self.dossier, "local", "Temp", "ancien.tmp", ancien=True)
        self.document = creer(self.dossier, "Documents", "photos", "a.jpg", ancien=True)
        self.documents = os.path.join(self.dossier, "Documents")

    @contextlib.contextmanager
    def environnement(self, temp):
        with mock.patch.dict(os.environ, {"TEMP": temp}, clear=True), \
                mock.patch.object(systeme, "dossier_local",
                                  return_value=os.path.join(self.dossier, "local")):
            yield

    def test_documents_intacts_et_signales(self):
        with self.environnement(self.documents):
            succes, message = self.coeur.clean_temp()
        self.assertTrue(succes)
        self.assertTrue(self.coeur.partiel)
        self.assertIn(core.t("fr", "temp_inhabituel", d=self.documents), message)
        self.assertTrue(os.path.exists(self.document))
        self.assertFalse(os.path.exists(self.temporaire))  # le dossier habituel est nettoyé

    def test_nettoyage_choisi_et_apercu(self):
        self.coeur.selection = ["temp"]
        with self.environnement(self.documents), \
                mock.patch.object(self.coeur, "_processus", return_value=""):
            apercu = self.coeur.measure_cleanup()[1]
            message = self.coeur.purge_caches()[1]
        for texte in (apercu, message):
            self.assertIn(core.t("fr", "temp_inhabituel", d=self.documents), texte)
        self.assertTrue(os.path.exists(self.document))
        self.assertFalse(os.path.exists(self.temporaire))

    def test_emplacements(self):
        habituel = os.path.dirname(self.temporaire)
        session = os.path.join(habituel, "2")  # Bureau à distance
        os.mkdir(session)
        for temp in (habituel, habituel + os.sep, session):
            with self.environnement(temp):
                self.assertEqual(diagnostic.dossiers_temp(), ([habituel], []), temp)
        # racine du disque, profil, et nom qui commence seulement comme le bon
        voisin = habituel + "orairement"
        os.mkdir(voisin)
        for temp in (os.path.abspath(os.sep), self.dossier, voisin):
            with self.environnement(temp):
                self.assertEqual(diagnostic.dossiers_temp(),
                                 ([habituel], [("temp_inhabituel", temp)]))


class SauvegardeIncomplete(Base):
    def test_aucun_fichier_laisse(self):
        with mock.patch.object(orphelins, "DOSSIER", self.dossier), \
                mock.patch.object(orphelins, "lire_cle", return_value={}), \
                mock.patch.object(orphelins, "texte_reg", return_value=""), \
                mock.patch.object(orphelins, "pour_json", return_value={}), \
                mock.patch.object(orphelins, "cle", side_effect=OSError):
            with self.assertRaises(OSError):
                orphelins.sauvegarder([entree("a")])
        self.assertEqual(os.listdir(self.dossier), [])


class Apercu(Base):
    def mesurer(self, dossiers, scandir):
        with mock.patch.object(self.coeur, "_dossiers_nettoyage",
                               return_value={"temp": (dossiers, 0)}), \
                mock.patch.object(self.coeur, "_blocage", return_value=""), \
                mock.patch.object(self.coeur, "_processus", return_value=""), \
                mock.patch.object(os, "scandir", side_effect=scandir):
            return self.coeur.measure_cleanup()

    def test_dossier_refuse_signale(self):
        def refus(_):
            raise PermissionError

        succes, message = self.mesurer([self.dossier], refus)
        self.assertTrue(succes)
        self.assertTrue(self.coeur.partiel)
        self.assertIn("incomplète\u00a0: 1", message)

    def test_dossier_absent_non_signale(self):
        absent = os.path.join(self.dossier, "absent")
        _, message = self.mesurer([absent], os.scandir)
        self.assertNotIn("incomplète", message)


class ValeursVides(Base):
    def test_seule_la_valeur_nommee_et_vide_est_signalee(self):
        def lecture(ruche, chemin):
            if ruche == "HKCU" and chemin == orphelins.CV + r"\Run":
                return {"GalaxyClient": "", "": "", "Taille": 0, "Inconnu": "%X%"}
            return {}

        with mock.patch.object(orphelins, "valeurs", side_effect=lecture), \
                mock.patch.object(orphelins, "sous_cles", return_value=[]):
            trouvees = orphelins.detecter()
        self.assertEqual([(e["nom"], e["valeur"], e["fichier"]) for e in trouvees],
                         [("GalaxyClient", "GalaxyClient", "")])
        self.assertIn('"GalaxyClient"=""', orphelins.ligne_reg("GalaxyClient", "", 1))


class NomsDuRegistre(Base):
    """Windows ne distingue pas les majuscules : « WINDOWSINSTALLER » vaut « WindowsInstaller »."""

    def test_programme_gere_par_windows_jamais_propose(self):
        fiche = {"displayname": "Acme", "UninstallSTRING": r"C:\Acme\u.exe"}
        for ajout, noms in (({}, ["Acme"]), ({"WINDOWSINSTALLER": 1}, []), ({"systemcomponent": 1}, []),
                            ({"parentkeyname": "X"}, [])):
            with self.subTest(ajout), \
                    mock.patch.object(orphelins, "sous_cles", lambda ruche, chemin: ["Acme"] if (
                        ruche, chemin) == ("HKCU", orphelins.CV + r"\Uninstall") else []), \
                    mock.patch.object(orphelins, "valeurs", lambda _, chemin: demarrage.Valeurs(
                        {**fiche, **ajout} if chemin.endswith("Acme") else {})), \
                    mock.patch.object(orphelins, "introuvable", lambda commande, _: commande):
                self.assertEqual([e["nom"] for e in orphelins.detecter()], noms)

    def test_entree_revenue_sous_un_nom_ecrit_autrement(self):
        """La restauration l'aurait remplacée."""
        with mock.patch.object(orphelins, "valeurs",
                               return_value=demarrage.Valeurs(ACME="nouveau")):
            self.assertFalse(orphelins.absente(entree("Acme")))
            self.assertTrue(orphelins.absente(entree("Autre")))

    def test_sauvegarde_sous_le_vrai_nom(self):
        registre = mock.Mock(QueryInfoKey=lambda _: (0, 2), EnumValue=lambda _, i: (
            ("ACME", "a.exe", 1), ("Autre", "b.exe", 1))[i])
        with mock.patch.object(orphelins, "cle"), \
                mock.patch.object(orphelins, "winreg", registre, create=True):
            self.assertEqual(orphelins.lire_cle("HKCU", "Run", "Acme"),
                             {"valeurs": [["ACME", "a.exe", 1]], "cles": {}})


class CheminsDApplications(Base):
    def test_app_paths_lus_une_seule_fois(self):
        """Windows partage cette clé entre les programmes 32 et 64 bits (depuis Windows 7)."""
        def sous_cles(ruche, chemin):
            return ["a.exe"] if ruche == "HKLM" and chemin.endswith("App Paths") else []

        def valeurs(ruche, chemin):
            return {"": r"C:\Ancien\a.exe"} if chemin.endswith("a.exe") else {}

        with mock.patch.object(orphelins, "sous_cles", sous_cles), \
                mock.patch.object(orphelins, "valeurs", valeurs), \
                mock.patch.object(orphelins, "introuvable", lambda commande, ruche: commande):
            trouvees = orphelins.detecter()
        self.assertEqual([(e["type"], e["nom"]) for e in trouvees], [("apppaths", "a.exe")])


def entree(nom):
    return {"ruche": "HKCU", "chemin": "Test\\Run", "valeur": nom, "nom": nom}


class Registre(Base):
    def test_seule_l_entree_choisie(self):
        with mock.patch.object(orphelins, "detecter", return_value=[entree("a"), entree("b")]), \
                mock.patch.object(orphelins, "sauvegarder", return_value="s.reg"), \
                mock.patch.object(orphelins, "cle"), \
                mock.patch.object(orphelins, "winreg", create=True) as registre:
            faites, _, echecs, laissees = orphelins.supprimer([entree("b")])
        self.assertEqual([e["nom"] for e in faites], ["b"])
        self.assertEqual((echecs, laissees), ([], []))
        self.assertEqual(registre.DeleteValue.call_count, 1)

    def test_rien_sans_sauvegarde(self):
        with mock.patch.object(orphelins, "detecter", return_value=[entree("a")]), \
                mock.patch.object(orphelins, "sauvegarder", side_effect=OSError), \
                mock.patch.object(orphelins, "winreg", create=True) as registre:
            with self.assertRaises(orphelins.erreurs.SauvegardeImpossible):
                orphelins.supprimer([entree("a")])
        registre.DeleteValue.assert_not_called()

    def test_entree_plus_orpheline_laissee_et_nommee(self):
        """Logiciel réinstallé pendant que la fenêtre était ouverte."""
        with mock.patch.object(orphelins, "detecter", return_value=[]), \
                mock.patch.object(orphelins, "sauvegarder") as sauvegarde:
            resultat = orphelins.supprimer([entree("a")])
        self.assertEqual(resultat, ([], "", [], [entree("a")]))
        sauvegarde.assert_not_called()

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


class FauxRegistre:
    """Registre en mémoire, avec des clés dont Windows refuse la suppression."""
    HKEY_LOCAL_MACHINE = HKEY_CURRENT_USER = "racine"
    KEY_READ = KEY_WRITE = KEY_WOW64_64KEY = 0
    REG_SZ = 1

    def __init__(self, cles, refus=(), refus_annonce=True):
        self.cles, self.refus, self.refus_annonce = cles, refus, refus_annonce

    @contextlib.contextmanager
    def OpenKey(self, _racine, chemin, _reserve, acces):
        if chemin not in self.cles:
            raise FileNotFoundError(chemin)
        if acces & 0x10000 and self.refus_annonce and chemin in self.refus:
            raise PermissionError(5, "Accès refusé")
        yield chemin

    @contextlib.contextmanager
    def CreateKeyEx(self, _racine, chemin, _reserve, _acces):
        self.cles.setdefault(chemin, {})
        yield chemin

    def noms(self, chemin):
        debut = chemin + "\\"
        return [c[len(debut):] for c in self.cles
                if c.startswith(debut) and "\\" not in c[len(debut):]]

    def QueryInfoKey(self, chemin):
        return len(self.noms(chemin)), len(self.cles[chemin]), 0

    def EnumKey(self, chemin, i):
        return self.noms(chemin)[i]

    def EnumValue(self, chemin, i):
        return (*list(self.cles[chemin].items())[i], 1)

    def SetValueEx(self, chemin, nom, _reserve, _genre, donnee):
        self.cles[chemin][nom] = donnee

    def DeleteKeyEx(self, _racine, chemin, _acces, _reserve):
        if chemin in self.refus:
            raise PermissionError(5, "Accès refusé")
        del self.cles[chemin]


class SuppressionEntiereOuRien(Base):
    """Une clé que Windows garde ne perd pas ses sous-clés."""
    def supprimer(self, **options):
        cles = {"C": {"DisplayName": "Appli"}, "C\\A": {"x": "1"}, "C\\A\\D": {"y": "2"},
                "C\\B": {}}
        registre = FauxRegistre({c: dict(v) for c, v in cles.items()}, **options)
        element = {"ruche": "HKLM", "chemin": "C", "valeur": None, "nom": "Appli"}
        with mock.patch.object(orphelins, "winreg", registre), \
                mock.patch.object(demarrage, "winreg", registre), \
                mock.patch.object(orphelins, "detecter", return_value=[element]), \
                mock.patch.object(orphelins, "sauvegarder", return_value="s.reg"):
            faites, _, echecs, _ = orphelins.supprimer([element])
        return len(faites), len(echecs), registre.cles, cles

    def test_suppression(self):
        self.assertEqual(self.supprimer()[:3], (1, 0, {}))

    def test_refus(self):
        for refus in ("C", "C\\B", "C\\A\\D"):
            for annonce in (True, False):  # vu avant de commencer, ou seulement en route
                faites, echecs, restantes, avant = self.supprimer(refus=(refus,),
                                                                  refus_annonce=annonce)
                self.assertEqual((faites, echecs), (0, 1))
                self.assertEqual(restantes, avant, (refus, annonce))


class EntreesDeTousLesComptes(Base):
    def test_variable_propre_au_compte_laissee(self):
        """Absent pour l'administrateur, le fichier existe peut-être pour un autre compte."""
        with mock.patch.object(orphelins, "disque_fixe", return_value=True), \
                mock.patch.object(orphelins, "existe", return_value=False), \
                mock.patch.dict(os.environ, {"LOCALAPPDATA": "C:\\Users\\a\\AppData\\Local",
                                             "ProgramData": "C:\\ProgramData"}):
            for commande, ruche, signalee in (
                    ("%LOCALAPPDATA%\\x\\a.exe", "HKLM", False),
                    ('"%LocalAppData%\\x\\a.exe" /u', "HKLM", False),
                    ("%LOCALAPPDATA%\\x\\a.exe", "HKCU", True),
                    ("%ProgramData%\\x\\a.exe", "HKLM", True),
                    ("C:\\Jeux\\a.exe", "HKLM", True)):
                self.assertEqual(bool(orphelins.introuvable(commande, ruche)), signalee,
                                 (commande, ruche))


class SauvegardesSuccessives(Base):
    """Chaque suppression reste réparable, pas seulement la dernière."""

    def setUp(self):
        super().setUp()
        self.registre = {("HKCU", "Test\\Run"): {}}  # {(ruche, clé): {valeur: donnée}}
        self.empreintes = {}
        self.instant = 0

        def cle(ruche, chemin, ecriture=False):
            if chemin != orphelins.EMPREINTES and (ruche, chemin) not in self.registre:
                raise FileNotFoundError(chemin)
            return mock.MagicMock()

        def valeurs(ruche, chemin):
            return (self.empreintes if chemin == orphelins.EMPREINTES
                    else self.registre.get((ruche, chemin), {}))

        def lire_cle(ruche, chemin, seulement=None):
            return {"valeurs": [[n, d, 1] for n, d in self.registre[ruche, chemin].items()
                                if seulement in (None, n)], "cles": {}}

        def ecrire(ruche, chemin, contenu):
            self.registre.setdefault((ruche, chemin), {}).update(
                {n: d for n, d, _ in contenu["valeurs"]})

        winreg = mock.Mock(REG_SZ=1)
        winreg.SetValueEx = lambda k, nom, _, genre, donnee: self.empreintes.update({nom: donnee})
        for nom, valeur in (("DOSSIER", self.dossier), ("cle", cle), ("valeurs", valeurs),
                            ("lire_cle", lire_cle), ("ecrire", ecrire), ("winreg", winreg)):
            remplacement = mock.patch.object(orphelins, nom, valeur)
            remplacement.start()
            self.addCleanup(remplacement.stop)

    def supprimer(self, *entrees):
        """Sauvegarde puis suppression ; rend le nom de la sauvegarde."""
        for e in entrees:
            self.registre.setdefault((e["ruche"], e["chemin"]), {}).setdefault(
                e["valeur"] or "", e["nom"] + ".exe")
        self.instant += 1
        with mock.patch.object(orphelins, "datetime") as horloge:
            horloge.now.return_value = datetime(2026, 12, 28, 12, self.instant)
            fichier = orphelins.sauvegarder(entrees)
        for e in entrees:
            if e["valeur"] is None:
                del self.registre[e["ruche"], e["chemin"]]
            else:
                del self.registre[e["ruche"], e["chemin"]][e["valeur"]]
        return os.path.basename(fichier)[:-4]

    def suivante(self):
        nom, entrees = orphelins.prochaine_sauvegarde()
        return nom, [e["nom"] for e in entrees]

    def test_de_la_plus_recente_a_la_plus_ancienne(self):
        logiciel = {"ruche": "HKLM", "chemin": "Test\\Uninstall\\C", "valeur": None, "nom": "C"}
        self.assertIsNone(orphelins.prochaine_sauvegarde())
        premiere = self.supprimer(entree("a"), logiciel)
        seconde = self.supprimer(entree("b"))
        self.assertEqual(self.suivante(), (seconde, ["b"]))
        orphelins.restaurer(seconde)
        self.assertEqual(self.suivante(), (premiere, ["a", "C"]))
        self.assertEqual(len(orphelins.restaurer(premiere)), 2)
        self.assertIsNone(orphelins.prochaine_sauvegarde())
        self.assertEqual(self.registre, {("HKCU", "Test\\Run"): {"a": "a.exe", "b": "b.exe"},
                                         ("HKLM", "Test\\Uninstall\\C"): {"": "C.exe"}})
        self.assertEqual(len(os.listdir(self.dossier)), 4)  # aucune sauvegarde effacée

    def test_entree_recreee_jamais_ecrasee(self):
        nom = self.supprimer(entree("a"), entree("b"))
        self.registre["HKCU", "Test\\Run"]["a"] = "nouveau.exe"
        self.assertEqual(self.suivante(), (nom, ["b"]))
        self.assertEqual([e["nom"] for e in orphelins.restaurer(nom)], ["b"])
        self.assertEqual(self.registre["HKCU", "Test\\Run"]["a"], "nouveau.exe")

    def test_une_sauvegarde_modifiee_ne_bloque_pas_les_autres(self):
        bonne = self.supprimer(entree("a"))
        modifiee = self.supprimer(entree("b"))
        with open(os.path.join(self.dossier, modifiee + ".json"), "ab") as f:
            f.write(b" ")
        self.assertEqual(self.suivante(), (bonne, ["a"]))
        orphelins.restaurer(bonne)
        self.assertEqual(self.suivante(), (modifiee, []))  # proposée pour expliquer le refus
        with self.assertRaises(orphelins.SauvegardeModifiee):
            orphelins.restaurer(modifiee)


if __name__ == "__main__":
    unittest.main()
