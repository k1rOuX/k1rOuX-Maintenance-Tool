"""Captures de l'application, sur la machine de GitHub : python captures/generer.py --sortie dossier

L'application est ouverte avec les données factices de donnees.py, dans des fenêtres qui ne
s'affichent pas à l'écran. cadre.py ajoute ensuite la barre de titre, les coins arrondis et
l'ombre de Windows 11, aux mêmes mesures que sur un vrai PC : la machine de GitHub ne les
montre pas de la même façon.

Dans le dossier de sortie : « readme », les images des deux README, badges compris, à copier telles
quelles dans captures/, et « controle », des vues à plusieurs échelles, thèmes et langues.

Rien n'est modifié sur le système : les réglages vont dans un dossier temporaire, et tout
programme, écriture ailleurs, changement du registre ou accès au réseau est refusé et signalé.
Un défaut de Qt entoure parfois les emojis d'un liseré : emojis.py le corrige, et chaque image est
suivie d'un contrôle. rapport.txt dit ce qui a été refusé et ce qui n'est pas net.
Ces fichiers et Pillow ne servent qu'ici: ils ne sont jamais dans le .exe."""
import argparse
import os
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from datetime import datetime, timedelta
from types import SimpleNamespace

sys.dont_write_bytecode = True
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(ICI), ICI]

POLICES = ("MS Shell Dlg 2", "Segoe UI", "Segoe UI Symbol", "Segoe UI Emoji", "Consolas",
           "Microsoft YaHei UI", "Yu Gothic UI", "Malgun Gothic")
REFUS = []  # ce que l'application a tenté et que la surveillance a bloqué


# ---------- rien n'est modifié sur le système ----------

PROGRAMMES = {"subprocess.Popen", "os.system", "os.exec", "os.fork", "os.forkpty",
              "os.posix_spawn", "os.spawn", "os.startfile", "os.kill"}
RESEAU = {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto",
          "urllib.Request", "http.client.connect"}
REGISTRE = {"winreg.CreateKey", "winreg.DeleteKey", "winreg.DeleteValue", "winreg.SetValue",
            "winreg.SaveKey", "winreg.LoadKey", "winreg.DisableReflectionKey",
            "winreg.EnableReflectionKey"}
FICHIERS = {"os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.chmod", "os.truncate",
            "os.link", "os.symlink", "os.utime", "shutil.rmtree", "shutil.move"}
ECRITURE = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND


def surveiller(*dossiers):
    """Refuse, jusqu'à la fin du processus, ce qui sortirait des dossiers donnés."""
    permis = [os.path.normcase(os.path.realpath(d)) for d in dossiers]

    def ailleurs(chemin):
        if isinstance(chemin, int) or chemin == os.devnull:  # fichier déjà ouvert
            return False
        reel = os.path.normcase(os.path.realpath(os.fsdecode(chemin)))
        return not any(reel == d or reel.startswith(d + os.sep) for d in permis)

    def controler(evenement, arguments):
        if evenement == "open":
            chemin, mode, options = arguments
            ecrit = set(mode) & set("wax+") if mode else (options or 0) & ECRITURE
            refuse = ecrit and ailleurs(chemin)
        elif evenement in FICHIERS:
            refuse = ailleurs(arguments[0])
        else:
            refuse = evenement in PROGRAMMES | RESEAU | REGISTRE
        if refuse:
            REFUS.append(f"{evenement} : {arguments[0]!r}")
            raise PermissionError(f"Refusé pendant les captures : {evenement}")

    sys.addaudithook(controler)


# ---------- l'application, avec ses données factices ----------

class Rythme:
    """Durées factices, et pas à pas d'une installation : elle attend que son image soit prise."""

    def __init__(self):
        self.fil = threading.local()  # secondes écoulées, propres à chaque opération
        self.annonce, self.suite = threading.Semaphore(0), threading.Semaphore(0)

    def ecoulees(self):
        return getattr(self.fil, "total", 0.0)

    def ajouter(self, secondes):
        self.fil.total = self.ecoulees() + secondes

    def montrer(self, suivi, evenements):
        for evenement in evenements:  # un par seconde
            self.ajouter(1)
            suivi(evenement)
            self.annonce.release()
            self.suite.acquire()


class SansSurveillance:
    """À la place du script qui mesure les téléchargements de Windows."""

    def __init__(self, _):
        self.demarrer = self.nouveau = self.arreter = lambda: None


def charger_application(reglages, rythme):
    """Importe l'application et remplace tout ce qu'elle lirait ou changerait dans Windows."""
    import core
    core.batterie_presente = lambda: False  # avant main, qui choisit alors ses boutons
    import affichage
    import demarrage
    import diagnostic
    import donnees
    import erreurs
    import historique
    import main
    import memoire
    import mensuelle
    import parcours
    import serveurs_dns
    import smart
    import suivi_maj
    import tailles
    from PyQt5.QtCore import QSettings

    def executer(self, commande, *_, **__):
        try:
            reponse, duree = donnees.repondre(commande)
        except RuntimeError as erreur:
            REFUS.append(str(erreur))
            raise
        if "--id" in commande:  # installation d'un logiciel
            identifiant = commande[commande.index("--id") + 1]
            rythme.montrer(self.suivi, donnees.telechargement(identifiant))
        rythme.ajouter(duree)
        return 0, reponse

    class Horloge(datetime):
        @classmethod
        def now(cls, tz=None):
            return donnees.MAINTENANT + timedelta(seconds=rythme.ecoulees())

    def place(parent=None):  # comme dans l'application, sur l'écran imité
        largeur, hauteur = ecran(donnees)
        return largeur - 20, hauteur - 50

    core.CoreMaintenance._executer = executer
    core.time = SimpleNamespace(**{**vars(time), "monotonic": rythme.ecoulees})
    affichage.place = place
    demarrage.detecter = lambda: (donnees.DEMARRAGE, [])
    demarrage.Empreinte.run = empreinte
    parcours.copies_en_ligne = donnees.copies_en_ligne
    memoire.physique = lambda: donnees.MEMOIRE
    memoire.reserver = lambda taille: [range(taille)]  # la taille seulement, sans la mémoire
    memoire.verrouiller = lambda zones, _: sum(map(len, zones))
    memoire.liberer = lambda _: None
    historique.charger = lambda: donnees.mesures(historique.mesure)
    smart.lire = lambda numero, *_: donnees.SANTE[numero]
    tailles.chercher = lambda identifiant, _: donnees.TAILLES[identifiant]
    suivi_maj.Surveillance = SansSurveillance
    serveurs_dns.tester = donnees.tester_dns
    serveurs_dns.pays = lambda: "FR"
    simuler_nettoyage(core.CoreMaintenance, diagnostic, donnees, rythme)
    erreurs.FICHIER = donnees.FICHIER_ERREURS
    erreurs.journaux = lambda: [donnees.FICHIER_ERREURS]
    diagnostic.redemarrage_en_attente = main.redemarrage_en_attente = lambda: False
    mensuelle.planifiee = lambda: False
    mensuelle.emplacement_protege = lambda: True
    main.extras.lire = lambda _: donnees.JOURNAL_ERREURS
    main.couleur_accent = lambda: donnees.ACCENT
    main.preferences = lambda: QSettings(reglages, QSettings.IniFormat)
    main.datetime = mensuelle.datetime = Horloge
    main.time = SimpleNamespace(**{**vars(time), "monotonic": rythme.ecoulees})
    main.shutil = SimpleNamespace(disk_usage=lambda _: SimpleNamespace(
        total=donnees.ESPACE_TOTAL, free=donnees.ESPACE_LIBRE))
    return main, donnees


def empreinte(calcul):
    """À la place de la lecture du fichier, qui n'existe pas."""
    import donnees
    calcul.resultat = donnees.EMPREINTE
    calcul.fini.emit()


def simuler_nettoyage(coeur, diagnostic, donnees, rythme):
    """L'application mesure et présente elle-même des dossiers inventés."""
    octets = {cle: taille for cle, taille, _ in donnees.NETTOYAGE}
    blocages = {cle: raison for cle, _, raison in donnees.NETTOYAGE}

    def dossiers(_):
        rythme.ajouter(donnees.DUREE_MESURE)
        return {cle: ([cle], 0) for cle in octets}

    coeur._dossiers_nettoyage = dossiers
    coeur._peser = lambda _, dossier, *__: octets[dossier]
    coeur._processus = lambda _: ()
    coeur._blocage = lambda _, cle, *__: blocages[cle]
    diagnostic.dossiers_temp = lambda: ([], [])


def ecran(donnees):
    """(largeur, hauteur) de l'écran imité à cette échelle, barre des tâches déduite."""
    import affichage
    echelle = affichage.echelle()
    imite = donnees.ECRANS[min(donnees.ECRANS, key=lambda e: abs(e - echelle))]
    largeur, hauteur = (int(cote / echelle) for cote in imite)
    return largeur, hauteur - donnees.BARRE_DES_TACHES


def attendre(condition, delai=20):
    """Laisse vivre l'interface jusqu'à ce que la condition soit remplie."""
    from PyQt5.QtWidgets import QApplication
    fin = time.monotonic() + delai
    while not condition():
        if time.monotonic() > fin:
            raise TimeoutError("L'application n'a pas terminé à temps.")
        QApplication.processEvents()
        time.sleep(0.01)
    for _ in range(5):  # derniers signaux, puis mise en page
        QApplication.processEvents()


def ajuster(dialogue):
    """La taille que Qt choisirait sur un écran assez grand : celui de GitHub est petit."""
    voulue, disposition = dialogue.sizeHint(), dialogue.layout()
    largeur = max(voulue.width(), dialogue.minimumWidth())
    hauteur = (disposition.totalHeightForWidth(largeur) if disposition.hasHeightForWidth()
               else voulue.height())
    dialogue.setFixedSize(largeur, hauteur)


def cacher(fenetre):
    """La fenêtre vit normalement, sans paraître à l'écran."""
    from PyQt5.QtCore import Qt
    fenetre.setAttribute(Qt.WA_DontShowOnScreen)


class Atelier:
    """Ouvre l'application dans un état choisi et en prend l'image."""

    def __init__(self, application, reglages):
        self.rythme = Rythme()
        self.main, self.donnees = charger_application(reglages, self.rythme)
        application.setWindowIcon(self.main.QIcon(self.main.chemin_ressource("icone.ico")))

    def ouvrir(self, langue, theme, groupes=(), operations=(), exclus=None):
        main, preferences = self.main, self.main.preferences()
        preferences.clear()
        for cle, valeur in {**self.donnees.REGLAGES, "langue": langue, "theme": theme,
                            "maj_exclues": exclus or self.donnees.EXCLUS}.items():
            preferences.setValue(cle, valeur)
        main.orienter(langue)
        main.appliquer_theme(theme)
        fenetre = main.MainWindow()
        # la taille que l'application choisit elle-même, sur l'écran imité
        largeur, hauteur = ecran(self.donnees)
        fenetre.setFixedSize(min(1000, largeur), min(640, int(hauteur * 0.9)))
        cacher(fenetre)
        fenetre.show()
        for groupe in groupes:
            fenetre.replier(groupe)
        attendre(fenetre.verification.isFinished)
        for cles in operations:
            fenetre.lignes.clear()  # seule la dernière opération reste dans le journal
            fenetre.journal.clear()
            fenetre.lancer(list(cles))
            attendre(fenetre.boutons[0].isEnabled)
        return fenetre

    def cadre(self, fenetre, active=True):
        import cadre
        return cadre.encadrer(fenetre, self.donnees.ACCENT, active)

    def dialogue(self, ouvrir, prendre=None, taille=None, pret=lambda _: True, valider=False):
        """ouvrir() montre une fenêtre de choix. Une fois prête, elle est photographiée, ou
        passée à prendre(fenêtre), puis refermée par « Annuler », ou validée."""
        from PyQt5.QtCore import Qt
        from PyQt5.QtWidgets import QDialog, QMessageBox
        origine, images = QDialog.exec_, []

        def executer(dialogue):
            if taille:
                dialogue.setFixedSize(*taille)
            elif dialogue.testAttribute(Qt.WA_Resized):  # taille choisie par l'application
                dialogue.setFixedSize(dialogue.size())
            else:
                dialogue.ensurePolished()
                ajuster(dialogue)
            cacher(dialogue)
            dialogue.show()
            attendre(lambda: pret(dialogue))
            if isinstance(dialogue, QMessageBox):  # en s'ouvrant, Qt l'a limitée au vrai écran
                largeur = max(dialogue.width(), dialogue.layout().totalMinimumSize().width())
                dialogue.setFixedSize(largeur, dialogue.layout().totalHeightForWidth(largeur))
            images.append((prendre or self.cadre)(dialogue))
            dialogue.hide()
            return QDialog.Accepted if valider else QDialog.Rejected

        QDialog.exec_ = executer
        try:
            ouvrir()
        finally:
            QDialog.exec_ = origine
        return images[0]


# ---------- images ----------

ANALYSE = ("disks", "events", "drivers")  # ce que l'application lit à l'ouverture


def principale(atelier, chemin, langue, theme, groupes=()):
    fenetre = atelier.ouvrir(langue, theme, groupes, [ANALYSE])
    atelier.cadre(fenetre).save(chemin, optimize=True)


def choix_des_mises_a_jour(atelier, fenetre, ouvrir, valider=False):
    """La fenêtre principale et, par-dessus, le choix des mises à jour."""
    import cadre
    from PyQt5.QtWidgets import QListWidget

    def tailles_connues(dialogue):
        liste = dialogue.findChild(QListWidget)
        return all("·" in liste.item(i).text() for i in range(liste.count()))

    dessous = atelier.cadre(fenetre, active=False)
    choix = atelier.dialogue(ouvrir, taille=(560, 280), pret=tailles_connues, valider=valider)
    return cadre.superposer(dessous, choix, (415, 306))


def mises_a_jour(atelier, chemin, langue):
    fenetre = atelier.ouvrir(langue, "sombre", ["grp_logiciels"], [ANALYSE, ["updates"]])
    choix_des_mises_a_jour(atelier, fenetre, fenetre.choisir_mises_a_jour).save(
        chemin, optimize=True)


def changer_dns(atelier, chemin, langue):
    import affichage
    import cadre
    fenetre = atelier.ouvrir(langue, "cx", ["grp_reseau"], [ANALYSE, ["dnstool"]])
    dessous = atelier.cadre(fenetre, active=False)
    # un peu moins haute que la fenêtre principale : la liste défile, comme sur un petit écran
    hauteur = dessous.height - 60
    ecran_imite, affichage.place = affichage.place, lambda *_: (980, hauteur)
    try:
        choix = atelier.dialogue(fenetre.choisir_dns, taille=(540, hauteur))
    finally:
        affichage.place = ecran_imite
    place = 970 - choix.width, (dessous.height - choix.height) // 2
    cadre.superposer(dessous, choix, place).save(chemin, optimize=True)


def avant_et_apres(atelier, choisir):
    """À donner à Atelier.dialogue : la fenêtre telle qu'elle s'ouvre, puis après un choix."""
    def prendre(dialogue):
        avant = atelier.cadre(dialogue)
        choisir(dialogue)
        attendre(lambda: True)
        return avant, atelier.cadre(dialogue)
    return prendre


def choix_du_nettoyage(atelier, langue):
    """Deux images : l'espace mesuré, puis une ligne cochée."""
    import cadre
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QListWidget
    fenetre, vues = atelier.ouvrir(langue, "cx", ["grp_nettoyage"], [ANALYSE]), []
    fenetre.lignes.clear()
    fenetre.journal.clear()

    def cocher(dialogue):
        dialogue.findChild(QListWidget).item(0).setCheckState(Qt.Checked)

    def prendre(dialogue):
        vues.extend(avant_et_apres(atelier, cocher)(dialogue))

    def mesurer():  # l'application ouvre elle-même la fenêtre, une fois l'espace mesuré
        fenetre.lancer(["preview"])
        attendre(lambda: vues)

    atelier.dialogue(mesurer, prendre, taille=(560, 316))
    dessous = atelier.cadre(fenetre, active=False)
    return [cadre.superposer(dessous, vue, (415, 306)) for vue in vues]


def choix_du_demarrage(atelier, langue):
    """Deux images : les programmes lancés avec Windows, puis l'un d'eux décoché."""
    import cadre
    from PyQt5.QtCore import Qt
    fenetre = atelier.ouvrir(langue, "sombre", ["grp_logiciels"], [ANALYSE])

    def decocher(dialogue):  # un clic sur la case sélectionne aussi la ligne
        ligne = next(l for l, e in dialogue.lignes if e["nom"] == atelier.donnees.DECOCHE)
        dialogue.arbre.setCurrentItem(ligne)
        ligne.setCheckState(0, Qt.Unchecked)

    vues = ouvrir_demarrage(atelier, fenetre, langue, avant_et_apres(atelier, decocher),
                            taille=(780, 420))
    dessous = atelier.cadre(fenetre, active=False)
    return [cadre.superposer(dessous, vue, (195, 196)) for vue in vues]


def details_du_demarrage(atelier, langue):
    """« Programmes au démarrage » et, par-dessus, les « Détails » de l'un d'eux."""
    import cadre
    fenetre = atelier.ouvrir(langue, "sombre", ["grp_logiciels"], [ANALYSE])

    def prendre(dialogue):
        dialogue.arbre.setCurrentItem(next(ligne for ligne, e in dialogue.lignes
                                           if e["nom"] == atelier.donnees.DETAILLE))
        attendre(lambda: True)
        return atelier.cadre(dialogue, active=False)

    liste = ouvrir_demarrage(atelier, fenetre, langue, prendre, taille=(780, 420))
    dessous = cadre.superposer(atelier.cadre(fenetre, active=False), liste, (195, 196))
    return [cadre.superposer(dessous, ouvrir_details(atelier, fenetre, langue), (372, 150))]


def ouvrir_details(atelier, fenetre, langue, cas="valide"):
    import demarrage as module
    element, infos = atelier.donnees.DETAILS[cas]
    lecture = module.Lecture(element)
    lecture.resultat = infos, infos["fichier"]  # déjà lue
    return atelier.dialogue(lambda: module.FenetreDetails(
        fenetre, langue, element, lecture, atelier.main.couleurs_fenetre()).exec_(),
                            taille=(620, 450) if cas == "valide" else None,
                            pret=lambda d: d.bouton_avis.isEnabled())


def vues_des_fichiers(atelier, fenetre, taille=None):
    """« Suppression de fichiers » : la liste, la même derrière une autre fenêtre, et la question
    posée ensuite. Des nuages y signalent les fichiers présents aussi en ligne."""
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QListWidget
    fenetre.fichiers, vues = atelier.donnees.FICHIERS, []

    def prendre(dialogue):
        liste = dialogue.findChild(QListWidget)
        if liste:  # la question n'en a pas
            if taille:
                dialogue.setFixedSize(*taille)
            for rang in atelier.donnees.CHOISIS:
                liste.item(rang).setCheckState(Qt.Checked)
            attendre(lambda: True)
            vues.append(atelier.cadre(dialogue))
        vues.append(atelier.cadre(dialogue, active=not liste))

    # la question s'ouvre une fois la liste validée ; rien n'est supprimé après elle
    atelier.dialogue(fenetre.choisir_fichiers, prendre, valider=True)
    return vues


def choix_des_fichiers(atelier, langue):
    """Deux images : les plus gros fichiers, puis la question qui prévient pour ceux en ligne."""
    import cadre
    fenetre = atelier.ouvrir(langue, "sombre", ["grp_nettoyage"], [ANALYSE])
    liste, derriere, question = vues_des_fichiers(atelier, fenetre, (800, 440))
    dessous = atelier.cadre(fenetre, active=False)
    ensemble = cadre.superposer(dessous, derriere, (40, 70))
    return (cadre.superposer(dessous, liste, (40, 70)),
            cadre.superposer(ensemble, question, (980 - question.width, 380)))


def lancer_memoire(atelier, fenetre, pendant, abimee=False):
    """Test de la mémoire, sans y toucher. pendant() : ce qu'il faut faire au milieu du test."""
    import memoire as module
    from PyQt5.QtWidgets import QRadioButton
    donnees, rythme = atelier.donnees, atelier.rythme

    def tester(zones, duree, suivi, *_):
        bilan = module.Bilan(blocs=sum(map(len, zones)) // module.MIO, complet=True)
        pas = duree / donnees.CYCLES / len(module.TESTS)
        for bilan.cycles in range(1, donnees.CYCLES + 1):
            for essai in module.TESTS:
                suivi.etape(bilan.cycles, essai, bilan.erreurs)
                if (bilan.cycles, essai) == donnees.VU:
                    rythme.annonce.release()
                    rythme.suite.acquire()
                rythme.ajouter(pas)
                suivi.avancer(min(99, int(100 * rythme.ecoulees() / duree)))
                if abimee and (bilan.cycles, essai) == donnees.DECOUVERTE:
                    suivi.premiere_erreur(essai)
                if abimee and (bilan.cycles, essai) >= donnees.DECOUVERTE:
                    for bloc in donnees.ABIMES.get(essai, ()):
                        bilan.fautes[bloc] += 1
                        bilan.essais.setdefault(essai, set()).add(bloc)
            if bilan.cycles < donnees.CYCLES:
                suivi.cycle_fini(bilan.cycles, bilan.erreurs)
        bilan.relus = bilan.blocs * module.MIO * bilan.cycles * donnees.RELECTURES
        suivi.avancer(100)
        return bilan

    def choisir(dialogue):
        dialogue.findChildren(QRadioButton)[(5, 15, 30).index(donnees.MINUTES)].setChecked(True)

    def avancer(cycle, essai, erreurs):  # l'heure de la fenêtre suit celle du test
        faits = (cycle - 1) * len(module.TESTS) + module.TESTS.index(essai)
        passees = 60 * donnees.MINUTES * faits / donnees.CYCLES / len(module.TESTS)
        rythme.ajouter(debut + passees - rythme.ecoulees())
        suivre(cycle, essai, erreurs)

    module.tester = tester
    fenetre.lignes.clear()
    fenetre.journal.clear()
    debut, suivre, fenetre.suivre_memoire = rythme.ecoulees(), fenetre.suivre_memoire, avancer
    fenetre.action_notif.setChecked(False)  # sans la fenêtre de fin : le journal suffit
    atelier.dialogue(lambda: fenetre.lancer(["memory"]), choisir, valider=True)
    attendre(lambda: rythme.annonce.acquire(blocking=False))
    pendant()
    rythme.suite.release()
    attendre(fenetre.boutons[0].isEnabled)


def test_de_la_memoire(atelier, langue):
    """Plusieurs images : le test, dont la roue tourne, puis son bilan."""
    fenetre, vues = atelier.ouvrir(langue, "cx", ["grp_diag"], [ANALYSE]), []
    lancer_memoire(atelier, fenetre, lambda: vues.extend(tourner(atelier, fenetre, 20)))
    return [*vues, atelier.cadre(fenetre)]


def reglage_mensuel(atelier, langue):
    """Trois images : la maintenance mensuelle, un autre jour choisi, puis son rappel au journal."""
    import cadre
    from PyQt5.QtWidgets import QSpinBox
    fenetre = atelier.ouvrir(langue, "cx", (), [ANALYSE])

    def choisir(dialogue):
        for champ, valeur in zip(dialogue.findChildren(QSpinBox), (15, 20 * 60)):
            champ.setValue(valeur)

    vues = atelier.dialogue(lambda: fenetre.choisir_mensuelle(None), avant_et_apres(atelier, choisir))
    dessous = atelier.cadre(fenetre, active=False)
    fenetre.lignes.clear()
    fenetre.journal.clear()
    rappeler(atelier, fenetre, langue)
    return [*(cadre.superposer(dessous, v, (980 - v.width, 200)) for v in vues),
            atelier.cadre(fenetre)]


def ouvrir_demarrage(atelier, fenetre, langue, *arguments, **options):
    return atelier.dialogue(lambda: atelier.main.FenetreDemarrage(
        fenetre, langue, atelier.main.couleurs_fenetre()).exec_(),
                            *arguments, pret=lambda d: d.analyse.isFinished() and d.lignes,
                            **options)


def apres_le_choix(atelier, chemin, langue, montrer, rang=-1):
    montrer(atelier, langue)[rang].save(chemin, optimize=True)


def nettoyage(atelier, chemin, langue, theme):
    fenetre = atelier.ouvrir(langue, theme)
    fenetre.categories = atelier.donnees.NETTOYAGE
    atelier.dialogue(fenetre.choisir_nettoyage).save(chemin, optimize=True)


def demarrage(atelier, chemin, langue, theme):
    fenetre = atelier.ouvrir(langue, theme)
    ouvrir_demarrage(atelier, fenetre, langue).save(chemin, optimize=True)


def fichiers(atelier, chemin, langue, theme, question=False):
    """« Suppression de fichiers » : la liste, ou la question posée ensuite."""
    fenetre = atelier.ouvrir(langue, theme)
    vues_des_fichiers(atelier, fenetre)[2 if question else 0].save(chemin, optimize=True)


def details(atelier, chemin, langue, theme, cas="valide"):
    """« Détails » d'un programme au démarrage, selon sa signature."""
    ouvrir_details(atelier, atelier.ouvrir(langue, theme), langue, cas).save(chemin, optimize=True)


def duree_memoire(atelier, chemin, langue, theme):
    """Test de la mémoire : le choix de la durée."""
    fenetre = atelier.ouvrir(langue, theme)
    atelier.dialogue(fenetre.choisir_duree_memoire).save(chemin, optimize=True)


def test_memoire(atelier, chemin, langue, theme, abimee=False, en_cours=False):
    """Test de la mémoire : pendant qu'il tourne, ou son bilan, dans une fenêtre assez haute pour
    le montrer en entier."""
    fenetre, vues = atelier.ouvrir(langue, theme, ["grp_diag"], [ANALYSE]), []
    lancer_memoire(atelier, fenetre, lambda: vues.append(atelier.cadre(fenetre)), abimee)
    if not en_cours:
        manque = fenetre.journal.verticalScrollBar().maximum()
        fenetre.setFixedSize(fenetre.width(), fenetre.height() + manque)
        attendre(lambda: True)
        vues.append(atelier.cadre(fenetre))
    vues[-1].save(chemin, optimize=True)


def erreurs(atelier, chemin, langue, theme):
    import erreurs as module
    os.makedirs(module.DOSSIER, exist_ok=True)  # temporaire : « Ouvrir le dossier » est actif
    fenetre = atelier.ouvrir(langue, theme)
    atelier.dialogue(lambda: atelier.main.extras.montrer_erreurs(fenetre, langue)).save(
        chemin, optimize=True)


def historique(atelier, chemin, langue, theme, page=0):
    """Historique des performances : les quatre courbes, l'une d'elles agrandie, ou la liste."""
    fenetre = atelier.ouvrir(langue, theme)

    def prendre(dialogue):
        dialogue.aller(page)
        attendre(lambda: True)
        return atelier.cadre(dialogue)

    atelier.dialogue(fenetre.ouvrir_historique, prendre).save(chemin, optimize=True)


def mensuelle(atelier, chemin, langue, theme, activee=False):
    """Maintenance mensuelle : l'activer, ou changer le jour et l'heure."""
    fenetre, tache = atelier.ouvrir(langue, theme), None
    if activee:
        module = atelier.main.mensuelle
        prevue = module.prochaine(15, 20 * 60, module.datetime.now())
        tache = module.Tache(15, 20 * 60, "", prevue, True, True, "", "")
    atelier.dialogue(lambda: fenetre.choisir_mensuelle(tache)).save(chemin, optimize=True)


def reparation(atelier, chemin, langue, theme):
    """Le rappel du journal après une maintenance mensuelle, avec les réparations conseillées."""
    fenetre = atelier.ouvrir(langue, theme)
    rappeler(atelier, fenetre, langue)
    atelier.cadre(fenetre).save(chemin, optimize=True)


def rappeler(atelier, fenetre, langue):
    from langues import t
    preferences, date = atelier.main.preferences(), atelier.donnees.MAINTENANT - timedelta(days=1)
    preferences.setValue("mensuelle/reparer", "chkdsk,sfc")
    preferences.setValue("mensuelle/bilan", "\n".join((
        "⚠️ " + t(langue, "mens_avis", date=f"{date:%d/%m} 12:46"),
        "❌ " + t(langue, "op_chkdsk"), t(langue, "fs_non", code=3),
        "⚠️ " + t(langue, "op_sfc"), t(langue, "sfc_abime"))))
    fenetre.montrer_mensuelle()
    attendre(lambda: True)


def logo(atelier, chemin):
    """Le logo de la zone de notification, à sa taille réelle à 100, 125, 150, 200 et 300 %."""
    import icones
    from cadre import vers_pillow
    from PyQt5.QtGui import QColor, QImage, QPainter
    image = QImage(240, 120, QImage.Format_RGB32)
    peintre = QPainter(image)
    for y, fond in ((0, "#1c1f26"), (60, "#e9eff6")):
        peintre.fillRect(0, y, 240, 60, QColor(fond))
        x = 12
        for cote in (16, 20, 24, 32, 48):
            peintre.drawImage(x, y + (60 - cote) // 2, icones.petit_logo(cote, 0))
            x += cote + 18
    peintre.end()
    vers_pillow(image).save(chemin, optimize=True)


def langue_entiere(atelier, chemin, langue):
    """Tous les groupes ouverts, dans une fenêtre assez haute pour les montrer."""
    fenetre = atelier.ouvrir(langue, "sombre", [g for g, _ in atelier.main.GROUPES], [ANALYSE])
    liste = fenetre.titres["grp_diag"].parentWidget()
    manque = liste.sizeHint().height() - liste.parentWidget().height()
    fenetre.setFixedSize(fenetre.width(), fenetre.height() + max(0, manque))
    attendre(lambda: True)
    atelier.cadre(fenetre).save(chemin, optimize=True)


# ---------- animation ----------

def menu_des_reglages(atelier, fenetre, reglage):
    """Le menu ⚙ ouvert sur « Langue » ou « Thème »."""
    import cadre
    from PyQt5.QtCore import QPoint
    menu, sous_menu = fenetre.reglages.menu(), fenetre.sous_menus[reglage]
    fenetre.reglages.setDown(True)
    image = atelier.cadre(fenetre)
    fenetre.reglages.setDown(False)
    place = fenetre.reglages.mapTo(fenetre, QPoint(0, fenetre.reglages.height()))
    x, y = place.x(), place.y() + cadre.HAUTEUR_TITRE
    for ouvert in (menu, sous_menu):
        cacher(ouvert)
        ouvert.ensurePolished()
        ouvert.resize(ouvert.sizeHint())
    menu.setActiveAction(sous_menu.menuAction())
    ligne = menu.actionGeometry(sous_menu.menuAction())
    for ouvert, ici in ((menu, (x, y)), (sous_menu, (x + menu.width() - 1, y + ligne.y() - 1))):
        image = cadre.poser_menu(image, cadre.vers_pillow(cadre.contenu(ouvert)), ici)
        ouvert.hide()
    return image


def installation(atelier, fenetre):
    """Les mises à jour choisies s'installent : la roue tourne, la barre avance."""
    roue, segments = fenetre.findChild(atelier.main.Roue), fenetre.segments
    images, rythme = [], atelier.rythme
    while True:
        attendre(lambda: rythme.annonce.acquire(blocking=False) or fenetre.boutons[0].isEnabled())
        if fenetre.boutons[0].isEnabled():
            return images
        rythme.ajouter(1)  # l'heure de la fenêtre avance aussi
        roue.rotation.stop()
        segments.minuterie.stop()
        fenetre.actualiser_statut()
        for _ in range(3):
            roue.angle += 360 / roue.DENTS / 4  # le mouvement se répète sans à-coup
            segments.pas += 1
            images.append((atelier.cadre(fenetre), 60))
        rythme.suite.release()


def theme_personnalise(atelier, fenetre):
    """La fenêtre des couleurs, et le choix de l'une d'elles."""
    import cadre
    from PyQt5.QtGui import QColor

    def choisir_couleur(selecteur):
        selecteur.setCurrentColor(QColor("#c2357e"))
        attendre(lambda: True)
        return atelier.cadre(selecteur)

    def prendre(dialogue):
        depart = dialogue.base.findData("ocean")
        dialogue.base.setCurrentIndex(depart)
        dialogue.partir_de(depart)
        vues = {}

        def pendant(selecteur):
            vues["couleur"] = choisir_couleur(selecteur)
            vues["dialogue"] = atelier.cadre(dialogue, active=False)

        atelier.dialogue(lambda: dialogue.choisir("accent"), pendant)
        return vues

    dessous = atelier.cadre(fenetre, active=False)
    vues = atelier.dialogue(lambda: fenetre.regler("theme", "perso"), prendre)
    image = cadre.superposer(dessous, vues["dialogue"], (980 - vues["dialogue"].width, 104))
    return cadre.superposer(image, vues["couleur"], (14, 640 - vues["couleur"].height))


def tourner(atelier, fenetre, nombre):
    """La roue de l'application, pendant une opération."""
    roue, images = fenetre.findChild(atelier.main.Roue), []
    roue.rotation.stop()
    for _ in range(nombre):
        roue.angle += 360 / roue.DENTS / 4  # le mouvement se répète sans à-coup
        images.append(atelier.cadre(fenetre))
    return images


def animation(atelier, chemin, langue):
    import cadre
    scenes = []

    def montrer(image, duree, degrades=False):
        scenes.append(([(image, duree)], degrades))

    def enchainer(images, *durees):  # des fenêtres l'une sur l'autre : leur ombre est un dégradé
        scenes.append((list(zip(images, durees)), True))

    montrer(atelier.cadre(atelier.ouvrir(langue, "cx", (), [ANALYSE])), 1700)
    # mises à jour : choix, installation, résultat
    fenetre = atelier.ouvrir(langue, "sombre", ["grp_logiciels"], [ANALYSE, ["updates"]],
                             atelier.donnees.EXCLUS_ANIMATION)
    fenetre.action_notif.setChecked(False)  # sans la fenêtre de fin : le journal suffit
    montrer(choix_des_mises_a_jour(atelier, fenetre, lambda: fenetre.lancer(["upgrade"]),
                                   valider=True), 3000, degrades=True)  # l'ombre
    scenes.append((installation(atelier, fenetre), False))
    montrer(atelier.cadre(fenetre), 2000)
    # nettoyage, suppression de fichiers, puis programmes au démarrage
    enchainer(choix_du_nettoyage(atelier, langue), 1200, 2800)
    enchainer(choix_des_fichiers(atelier, langue), 2600, 4200)
    liste, decoche = choix_du_demarrage(atelier, langue)
    enchainer((liste, *details_du_demarrage(atelier, langue), decoche), 1500, 4200, 1500)
    # test de la mémoire, puis maintenance mensuelle
    *pendant, bilan = test_de_la_memoire(atelier, langue)
    scenes.append(([(image, 60) for image in pendant], False))
    montrer(bilan, 3000)
    *_, reglage, rappel = reglage_mensuel(atelier, langue)
    montrer(reglage, 4000, degrades=True)
    montrer(rappel, 3200)
    # thèmes
    fenetre = atelier.ouvrir(langue, "cx", ["grp_diag"], [ANALYSE])
    montrer(menu_des_reglages(atelier, fenetre, "theme"), 800)
    for theme in ("clair", "laiton", "ocean"):
        fenetre.regler("theme", theme)
        attendre(lambda: True)
        montrer(atelier.cadre(fenetre), 600)
    montrer(theme_personnalise(atelier, fenetre), 1300, degrades=True)
    # langues
    fenetre = atelier.ouvrir(langue, "cx", (), [ANALYSE])
    montrer(menu_des_reglages(atelier, fenetre, "langue"), 1000)
    for autre in ("ja", "ar"):
        montrer(atelier.cadre(atelier.ouvrir(autre, "cx", (), [ANALYSE])), 800)
    cadre.ecrire_gif(scenes, chemin)


# ---------- liste ----------

def liste_des_images():
    """{fichier : (échelle, fonction, *arguments)}"""
    images = {"readme/principale.png": (1, principale, "fr", "cx")}
    for langue, fin in (("fr", ""), ("en", "_en")):  # en français, les noms déjà utilisés
        images[f"readme/demo{fin}.gif"] = 1, animation, langue
        images[f"readme/mises_a_jour{fin}.png"] = 1, mises_a_jour, langue
        images[f"readme/changer_dns{fin}.png"] = 1, changer_dns, langue
        images[f"readme/nettoyage{fin}.png"] = 1, apres_le_choix, langue, choix_du_nettoyage
        images[f"readme/demarrage{fin}.png"] = 1, apres_le_choix, langue, choix_du_demarrage
        images[f"readme/details{fin}.png"] = 1, apres_le_choix, langue, details_du_demarrage
        images[f"readme/suppression{fin}.png"] = 1, apres_le_choix, langue, choix_des_fichiers
        images[f"readme/memoire{fin}.png"] = 1, apres_le_choix, langue, test_de_la_memoire
        images[f"readme/mensuelle{fin}.png"] = 1, apres_le_choix, langue, reglage_mensuel, 1
        images[f"readme/performances{fin}.png"] = 1, historique, langue, "sombre"
    for echelle in (1, 1.5, 2, 2.5):
        for theme in ("sombre", "clair"):
            images[f"controle/principale_{echelle * 100:g}_{theme}.png"] = (
                echelle, principale, "fr", theme, ("grp_nettoyage", "grp_logiciels"))
    vues = {prendre.__name__: (prendre,) for prendre in (
        nettoyage, demarrage, erreurs, mensuelle, reparation, fichiers, details, duree_memoire)}
    vues |= {"fichiers_question": (fichiers, True), "details_alerte": (details, "alerte"),
             "memoire_en_cours": (test_memoire, False, True), "memoire_bilan": (test_memoire,),
             "memoire_erreurs": (test_memoire, True)}
    for vue, (prendre, *options) in vues.items():
        for echelle, theme in ((1, "sombre"), (2.5, "clair")):
            images[f"controle/{vue}_{echelle * 100:g}_{theme}.png"] = (
                echelle, prendre, "fr", theme, *options)
    for vue in ("fichiers_question", "details", "memoire_erreurs"):
        prendre, *options = vues[vue]
        images[f"controle/{vue}_ar.png"] = 1, prendre, "ar", "sombre", *options
    images["controle/logo_maintenance.png"] = 1, logo
    for page, vue in enumerate(("courbes", "detail", "liste")):
        for echelle, theme in ((1, "sombre"), (2.5, "clair")):
            images[f"controle/historique_{vue}_{echelle * 100:g}_{theme}.png"] = (
                echelle, historique, "fr", theme, page)
    for langue in ("de", "ru", "ar", "ja", "zh", "ko"):
        images[f"controle/langue_{langue}.png"] = 1, langue_entiere, langue
        images[f"controle/historique_{langue}.png"] = 1, historique, langue, "sombre", 1
        images[f"controle/mensuelle_{langue}.png"] = 1, mensuelle, langue, "sombre", True
    return images


# ---------- lancement ----------

def machine(application):
    """Ce qui peut expliquer une différence d'aspect avec un vrai PC."""
    from PyQt5.QtGui import QFont, QFontInfo
    ecran = application.primaryScreen()
    lignes = [f"Python {sys.version.split()[0]}",
              f"Écran : {ecran.size().width()} x {ecran.size().height()}"]
    if sys.platform == "win32":
        import ctypes
        version = sys.getwindowsversion()
        lignes.insert(0, f"Windows {version.major}.{version.minor}, build {version.build}")
        for nom, question in (("Lissage des textes", 0x004A), ("ClearType (2 : oui)", 0x200A)):
            valeur = ctypes.c_uint()
            ctypes.windll.user32.SystemParametersInfoW(question, 0, ctypes.byref(valeur), 0)
            lignes.append(f"{nom} : {valeur.value}")
    for police in POLICES:
        lignes.append(f"Police {police} : {QFontInfo(QFont(police)).family()}")
    return lignes


def une_image(nom, sortie, temporaire):
    """Une image, dans son propre processus : Qt ne lit l'échelle qu'une fois, et une image
    ratée n'empêche pas les autres."""
    os.environ["LOCALAPPDATA"] = os.environ["APPDATA"] = temporaire
    from PIL import Image
    Image.init()
    surveiller(temporaire, sortie)
    import affichage
    import emojis
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QApplication
    affichage.suivre_echelle()
    application = QApplication(sys.argv[:1])
    application.setAttribute(Qt.AA_DisableWindowContextHelpButton)
    application.setStyle("Fusion")
    application.setQuitOnLastWindowClosed(False)
    images = liste_des_images()
    _, prendre, *arguments = images[nom]
    lignes = machine(application) if nom == next(iter(images)) else []
    try:
        emojis.corriger()
    except Exception:  # l'image est prise quand même, et le contrôle la signalera
        lignes.append(traceback.format_exc())
    try:
        prendre(Atelier(application, os.path.join(temporaire, "reglages.ini")),
                os.path.join(sortie, *nom.split("/")), *arguments)
    except Exception:
        lignes.append(traceback.format_exc())
        reussie = False
    else:
        restes = emojis.liseres(23)
        if restes:
            lignes.append("LISERÉ possible autour des emojis : " + " ".join(restes))
        elif lignes:
            lignes.append(f"Emojis dessinés avec la correction : {len(emojis.ESSAI)}"
                          f" sur {len(emojis.ESSAI)}")
        reussie = not REFUS and not restes
    print("\n".join(lignes + ["REFUSÉ : " + refus for refus in REFUS]))
    sys.stdout.flush()
    os._exit(0 if reussie else 1)  # sans attendre Qt, dont l'ordre de fermeture peut planter


def tout(sortie):
    for dossier in ("readme", "controle"):
        os.makedirs(os.path.join(sortie, dossier), exist_ok=True)
    import dessiner_badges
    from version import VERSION
    rapport, echecs = [], 0
    for nom in dessiner_badges.ecrire(os.path.join(sortie, "readme", "badges"), VERSION):
        rapport.append(f"Prête : readme/badges/{nom}")
    print("\n".join(rapport), flush=True)
    for nom, (echelle, *_) in liste_des_images().items():
        with tempfile.TemporaryDirectory(prefix="captures_") as temporaire:
            commande = [sys.executable, os.path.abspath(__file__), "--sortie", sortie,
                        "--temporaire", temporaire, "--image", nom]
            try:
                r = subprocess.run(
                    commande, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120,
                    env={**os.environ, "QT_SCALE_FACTOR": str(echelle), "PYTHONUTF8": "1"})
                reussie, reponse = r.returncode == 0, r.stdout
            except subprocess.TimeoutExpired as erreur:
                reussie, reponse = False, erreur.stdout or b""
        lignes = [f"{'Prête' if reussie else 'ÉCHEC'} : {nom}"]
        lignes += ["    " + ligne.rstrip()
                   for ligne in reponse.decode("utf-8", "replace").split("\n") if ligne.strip()]
        print("\n".join(lignes), flush=True)
        rapport += lignes
        echecs += not reussie
    with open(os.path.join(sortie, "rapport.txt"), "w", encoding="utf-8-sig") as fichier:
        fichier.write("\n".join(rapport) + "\n")
    return echecs


if __name__ == "__main__":
    lecteur = argparse.ArgumentParser(description="Captures de l'application")
    lecteur.add_argument("--sortie", default="captures_generees")
    # réservés aux processus que ce script lance lui-même
    lecteur.add_argument("--image", help=argparse.SUPPRESS)
    lecteur.add_argument("--temporaire", help=argparse.SUPPRESS)
    choix = lecteur.parse_args()
    dossier = os.path.abspath(choix.sortie)
    if choix.image:
        une_image(choix.image, dossier, choix.temporaire)
    sys.exit(1 if tout(dossier) else 0)
