"""Captures de l'application, sans PC à préparer : python captures/generer.py --sortie dossier

L'application est ouverte avec les données factices de donnees.py, dans des fenêtres qui ne
s'affichent pas à l'écran. La barre de titre, les coins arrondis et l'ombre de Windows 11 sont
ajoutés ensuite, aux mêmes mesures que sur un vrai PC : la machine de GitHub ne les montre pas
de la même façon.

Rien n'est modifié sur le système : les réglages vont dans un dossier temporaire, et tout
programme, écriture ailleurs, changement du registre ou accès au réseau est refusé et signalé.
Ce fichier et Pillow ne servent qu'ici : ils ne sont jamais dans le .exe."""
import argparse
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from types import SimpleNamespace

sys.dont_write_bytecode = True
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(ICI), ICI]

POLICES = ("MS Shell Dlg 2", "Segoe UI", "Segoe UI Symbol", "Segoe UI Emoji", "Consolas")
REFUS = []  # ce que l'application a tenté et que la surveillance a bloqué
REMARQUES = []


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

def charger_application(reglages):
    """Importe l'application et remplace tout ce qu'elle lirait ou changerait dans Windows."""
    import core
    core.batterie_presente = lambda: False  # avant main, qui choisit alors ses boutons
    import diagnostic
    import donnees
    import main
    import smart
    import tailles
    from PyQt5.QtCore import QSettings

    ecoule = threading.local()  # durée factice de chaque opération, dans son propre fil

    def executer(self, commande, *_, **__):
        try:
            reponse, duree = donnees.repondre(commande)
        except RuntimeError as erreur:
            REFUS.append(str(erreur))
            raise
        ecoule.total = getattr(ecoule, "total", 0) + duree
        return 0, reponse

    class Horloge(datetime):
        @classmethod
        def now(cls, tz=None):
            return donnees.MAINTENANT

    core.CoreMaintenance._executer = executer
    smart.lire = lambda numero, *_: donnees.SANTE[numero]
    tailles.chercher = lambda identifiant, _: donnees.TAILLES[identifiant]
    diagnostic.redemarrage_en_attente = main.redemarrage_en_attente = lambda: False
    main.extras.planifie = lambda: False
    main.couleur_accent = lambda: donnees.ACCENT
    main.preferences = lambda: QSettings(reglages, QSettings.IniFormat)
    main.datetime = Horloge
    main.time = SimpleNamespace(monotonic=lambda: getattr(ecoule, "total", 0.0))
    main.shutil = SimpleNamespace(disk_usage=lambda _: SimpleNamespace(
        total=donnees.ESPACE_TOTAL, free=donnees.ESPACE_LIBRE))
    return main, donnees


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


class Atelier:
    """Ouvre l'application dans un état choisi et en prend l'image."""

    def __init__(self, application, reglages, reelle=False):
        self.application, self.reelle = application, reelle
        self.main, self.donnees = charger_application(reglages)
        application.setWindowIcon(self.main.QIcon(self.main.chemin_ressource("icone.ico")))
        if reelle:  # la barre de titre de Windows, colorée comme par l'application
            self.titres = self.main.TitresColores(application)
            application.installEventFilter(self.titres)

    def montrer(self, fenetre):
        from PyQt5.QtCore import Qt
        fenetre.setAttribute(Qt.WA_DontShowOnScreen, not self.reelle)
        fenetre.show()

    def ouvrir(self, langue, theme, groupes=(), operations=()):
        main, preferences = self.main, self.main.preferences()
        preferences.clear()
        for cle, valeur in {**self.donnees.REGLAGES, "langue": langue, "theme": theme,
                            "maj_exclues": self.donnees.EXCLUS}.items():
            preferences.setValue(cle, valeur)
        main.orienter(langue)
        main.appliquer_theme(theme)
        fenetre = main.MainWindow()
        # taille fixée : sinon Windows la limiterait à celle de l'écran
        fenetre.setFixedSize(1000, 640)
        self.montrer(fenetre)
        for groupe in groupes:
            fenetre.replier(groupe)
        attendre(fenetre.verification.isFinished)
        for cles in operations:
            fenetre.lignes.clear()  # seule la dernière opération reste dans le journal
            fenetre.journal.clear()
            fenetre.lancer(list(cles))
            attendre(fenetre.boutons[0].isEnabled)
        return fenetre

    def dialogue(self, ouvrir, taille, pret, prendre):
        """ouvrir() montre une fenêtre de choix : prendre(fenêtre) reçoit la sienne, une fois
        prête, puis elle est refermée comme par « Annuler »."""
        from PyQt5.QtWidgets import QDialog
        origine, images = QDialog.exec_, []

        def executer(dialogue):
            dialogue.setFixedSize(*taille)
            self.montrer(dialogue)
            attendre(lambda: pret(dialogue))
            images.append(prendre(dialogue))
            dialogue.hide()
            return QDialog.Rejected

        QDialog.exec_ = executer
        try:
            ouvrir()
        finally:
            QDialog.exec_ = origine
        return images[0]

    def choix_des_mises_a_jour(self, fenetre, prendre):
        from PyQt5.QtWidgets import QListWidget

        def tailles_connues(dialogue):
            liste = dialogue.findChild(QListWidget)
            return all("·" in liste.item(i).text() for i in range(liste.count()))

        return self.dialogue(fenetre.choisir_mises_a_jour, (560, 280), tailles_connues, prendre)


# ---------- cadre d'une fenêtre de Windows 11 ----------
# mesures relevées sur des captures d'un vrai PC, à 100 %

HAUTEUR_TITRE, RAYON, BOUTON = 30, 8, 46
BORDURE = (117, 117, 117, 102)
OMBRE = SimpleNamespace(flou=16, decalage=12, opacite=0.384)
SYMBOLES = re.compile("([\u2190-\u2bff\U0001f000-\U0001faff]+)")


def vers_pillow(image):
    from PIL import Image
    from PyQt5.QtGui import QImage
    image = image.convertToFormat(QImage.Format_RGBA8888)
    octets = image.constBits().asstring(image.sizeInBytes())
    return Image.frombytes("RGBA", (image.width(), image.height()), octets)


def contenu(fenetre):
    """Image de la fenêtre, sans barre de titre. Fond opaque : les textes gardent le même
    lissage (ClearType) qu'à l'écran."""
    from PyQt5.QtCore import QPoint
    from PyQt5.QtGui import QImage
    echelle = fenetre.devicePixelRatioF()
    image = QImage(round(fenetre.width() * echelle), round(fenetre.height() * echelle),
                   QImage.Format_RGB32)
    image.setDevicePixelRatio(echelle)
    fenetre.render(image, QPoint())
    return image


def texte_du_titre(texte, couleur, largeur, echelle):
    """Le titre, en gris lissé sur fond transparent, comme Windows l'écrit : tracé en blanc sur
    noir, il sert ensuite de masque."""
    from PyQt5.QtCore import QPointF, Qt
    from PyQt5.QtGui import QFont, QFontMetricsF, QImage, QPainter
    taille = round(largeur * echelle), round(HAUTEUR_TITRE * echelle)
    masque = QImage(*taille, QImage.Format_RGB32)
    masque.setDevicePixelRatio(echelle)
    masque.fill(Qt.black)
    peintre = QPainter(masque)
    peintre.setPen(Qt.white)
    x = 30.0
    for i, morceau in enumerate(SYMBOLES.split(texte.replace("\ufe0f", ""))):
        police = QFont("Segoe UI Symbol" if i % 2 else "Segoe UI")  # Windows : sans couleurs
        police.setPixelSize(12)
        peintre.setFont(police)
        peintre.drawText(QPointF(x, 19), morceau)
        x += QFontMetricsF(police).horizontalAdvance(morceau)
    peintre.end()
    image = QImage(*taille, QImage.Format_RGB32)
    image.fill(couleur)
    image.setAlphaChannel(masque.convertToFormat(QImage.Format_Grayscale8))
    image.setDevicePixelRatio(echelle)
    return image


def barre_de_titre(fenetre, accent, active, reduire):
    """Fond, icône, titre et boutons. reduire : montre aussi « Réduire » et « Agrandir »."""
    from PyQt5.QtCore import QPointF, QRectF, Qt
    from PyQt5.QtGui import QColor, QImage, QPainter, QPen
    from PyQt5.QtWidgets import QApplication
    echelle, largeur = fenetre.devicePixelRatioF(), fenetre.width()
    image = QImage(round(largeur * echelle), round(HAUTEUR_TITRE * echelle), QImage.Format_RGB32)
    image.setDevicePixelRatio(echelle)
    image.fill(QColor(accent & 0xFF, accent >> 8 & 0xFF, accent >> 16))
    peintre = QPainter(image)
    couleur = QColor("#ffffff" if active else "#aaaaaa")
    QApplication.windowIcon().paint(peintre, 8, 6, 16, 16)
    titre = texte_du_titre(fenetre.windowTitle(), couleur, largeur, echelle)
    peintre.drawImage(QPointF(0, 0), titre)
    trait = max(1, round(echelle)) / echelle
    peintre.setRenderHint(QPainter.Antialiasing)
    centre = largeur - BOUTON / 2
    peintre.setPen(QPen(couleur, 1.2 * trait, Qt.SolidLine, Qt.FlatCap))
    for pente in (4.9, -4.9):  # croix de fermeture
        peintre.drawLine(QPointF(centre - 4.9, 14 - pente), QPointF(centre + 4.9, 14 + pente))
    if reduire:
        peintre.setPen(QPen(couleur, trait))
        gauche = centre - BOUTON - 5
        cadre = QRectF(gauche, 9, 10, 10).adjusted(trait / 2, trait / 2, -trait / 2, -trait / 2)
        peintre.drawRoundedRect(cadre, 1, 1)
        peintre.setRenderHint(QPainter.Antialiasing, False)
        peintre.fillRect(QRectF(gauche - BOUTON + 1, 14, 10, trait), couleur)
    peintre.end()
    return vers_pillow(image)


def arrondi(taille, rayon):
    """Masque aux coins arrondis, dessiné quatre fois plus grand pour être lisse."""
    from PIL import Image, ImageDraw
    grand = Image.new("L", (taille[0] * 4, taille[1] * 4))
    ImageDraw.Draw(grand).rounded_rectangle(
        (0, 0, grand.width - 1, grand.height - 1), rayon * 4, fill=255)
    return grand.resize(taille, Image.Resampling.BOX)


def encadrer(fenetre, accent, active=True):
    """La fenêtre comme Windows 11 la montre, sur fond transparent."""
    from PIL import Image
    from PyQt5.QtWidgets import QMainWindow
    titre = barre_de_titre(fenetre, accent, active, isinstance(fenetre, QMainWindow))
    dedans = vers_pillow(contenu(fenetre))
    image = Image.new("RGBA", (dedans.width, titre.height + dedans.height))
    image.paste(titre, (0, 0))
    image.paste(dedans, (0, titre.height))
    image.putalpha(arrondi(image.size, round(RAYON * fenetre.devicePixelRatioF())))
    return image


def superposer(dessous, dessus, place, echelle):
    """Pose une fenêtre sur une autre, avec sa bordure et son ombre."""
    from PIL import Image, ImageChops, ImageFilter
    x, y = (round(v * echelle) for v in place)
    bord = round(echelle)
    contour = (dessus.width + 2 * bord, dessus.height + 2 * bord)
    forme = arrondi(contour, round(RAYON * echelle))
    ombre = Image.new("L", dessous.size)
    ombre.paste(forme, (x, y + round(OMBRE.decalage * echelle)))
    ombre = ombre.filter(ImageFilter.GaussianBlur(OMBRE.flou * echelle))
    noir = Image.new("RGBA", dessous.size)
    noir.putalpha(ombre.point(lambda v: round(v * OMBRE.opacite)))
    ensemble = Image.alpha_composite(dessous, noir)
    calque = Image.new("RGBA", dessous.size)
    lisere = Image.new("RGBA", contour, BORDURE)
    lisere.putalpha(ImageChops.multiply(forme, lisere.getchannel("A")))
    calque.paste(lisere, (x, y))
    ensemble = Image.alpha_composite(ensemble, calque)
    calque = Image.new("RGBA", dessous.size)
    calque.paste(dessus, (x + bord, y + bord))
    ensemble = Image.alpha_composite(ensemble, calque)
    ensemble.putalpha(dessous.getchannel("A"))  # l'ombre ne déborde pas des coins
    return ensemble


# ---------- images ----------

ANALYSE = ("disks", "events", "drivers")  # ce que l'application lit à l'ouverture


def exemple_principale(atelier, chemin):
    fenetre = atelier.ouvrir("fr", "cx", operations=[ANALYSE])
    encadrer(fenetre, atelier.donnees.ACCENT).save(chemin, optimize=True)


def exemple_mises_a_jour(atelier, chemin):
    fenetre = atelier.ouvrir("fr", "sombre", ["grp_logiciels"], [ANALYSE, ["updates"]])
    accent = atelier.donnees.ACCENT
    choix = atelier.choix_des_mises_a_jour(fenetre, lambda d: encadrer(d, accent))
    superposer(encadrer(fenetre, accent, active=False), choix, (415, 306),
               fenetre.devicePixelRatioF()).save(chemin, optimize=True)


def reelle_principale(atelier, chemin):
    fenetre = atelier.ouvrir("fr", "cx", operations=[ANALYSE])
    photographier(fenetre, chemin)


def reelle_mises_a_jour(atelier, chemin):
    fenetre = atelier.ouvrir("fr", "sombre", ["grp_logiciels"], [ANALYSE, ["updates"]])
    atelier.choix_des_mises_a_jour(fenetre, lambda d: photographier(fenetre, chemin, d))


# nom du fichier : (échelle, vraie capture de l'écran, fonction)
IMAGES = {
    "principale_fr": (1, False, exemple_principale),
    "mises_a_jour_fr": (1, False, exemple_mises_a_jour),
    "controle_principale_fr_250": (2.5, False, exemple_principale),
    "comparaison_ecran_principale": (1, True, reelle_principale),
    "comparaison_ecran_mises_a_jour": (1, True, reelle_mises_a_jour),
}


def photographier(fenetre, chemin, dialogue=None):
    """Vraie capture de l'écran, avec la barre de titre que cette machine dessine."""
    import ctypes
    from ctypes import wintypes
    from PyQt5.QtWidgets import QApplication
    fenetre.move(0, 0)
    if dialogue:
        dialogue.move(fenetre.x() + 415, fenetre.y() + 306)
    active = dialogue or fenetre
    active.raise_()
    active.activateWindow()
    fin = time.monotonic() + 2  # le temps que Windows termine ses animations
    attendre(lambda: time.monotonic() > fin)
    zone = wintypes.RECT()  # 9 : contour visible, sans la marge invisible de la fenêtre
    ctypes.windll.dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(int(fenetre.winId())), 9, ctypes.byref(zone), ctypes.sizeof(zone))
    image = vers_pillow(QApplication.primaryScreen().grabWindow(
        0, zone.left, zone.top, zone.right - zone.left, zone.bottom - zone.top).toImage())
    fonce, clair = image.convert("L").getextrema()
    if clair == fonce:  # simple comparaison : son absence n'est pas un échec
        REMARQUES.append(f"{os.path.basename(chemin)} : cette machine ne laisse pas lire l'écran")
    else:
        image.convert("RGB").save(chemin, optimize=True)


# ---------- lancement ----------

def machine(application):
    """Ce qui peut expliquer une différence d'aspect avec un vrai PC."""
    from PyQt5.QtGui import QFont, QFontInfo
    ecran = application.primaryScreen()
    lignes = [f"Python {sys.version.split()[0]}",
              f"Écran : {ecran.size().width()} x {ecran.size().height()}, "
              f"échelle {ecran.devicePixelRatio():g}"]
    if sys.platform == "win32":
        import ctypes
        version = sys.getwindowsversion()
        lignes.insert(0, f"Windows {version.major}.{version.minor}, build {version.build}")
        for nom, question in (("Lissage des textes", 0x004A), ("ClearType (2 : oui)", 0x200A)):
            valeur = ctypes.c_uint()
            ctypes.windll.user32.SystemParametersInfoW(question, 0, ctypes.byref(valeur), 0)
            lignes.append(f"{nom} : {valeur.value}")
    for police in POLICES:
        trouvee = QFontInfo(QFont(police)).family()
        lignes.append(f"Police {police} : {trouvee}")
    return lignes


def une_partie(echelle, reelle, sortie, temporaire):
    """Les images d'une même échelle, dans leur propre processus : Qt ne la lit qu'une fois."""
    os.environ["LOCALAPPDATA"] = os.environ["APPDATA"] = temporaire
    from PIL import Image
    Image.init()
    surveiller(temporaire, sortie)
    import affichage
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QApplication
    affichage.suivre_echelle()
    application = QApplication(sys.argv[:1])
    application.setAttribute(Qt.AA_DisableWindowContextHelpButton)
    application.setStyle("Fusion")
    application.setQuitOnLastWindowClosed(False)
    atelier = Atelier(application, os.path.join(temporaire, "reglages.ini"), reelle)
    for nom, (e, r, prendre) in IMAGES.items():
        if (e, r) == (echelle, reelle):
            chemin = os.path.join(sortie, nom + ".png")
            prendre(atelier, chemin)
            for fenetre in application.topLevelWidgets():
                fenetre.hide()
            if os.path.exists(chemin):
                print(f"Image prête : {nom}.png")
    for ligne in REMARQUES + machine(application) + ["REFUSÉ : " + refus for refus in REFUS]:
        print("  " + ligne)
    sys.stdout.flush()
    os._exit(1 if REFUS else 0)  # sans attendre Qt, dont l'ordre de fermeture peut planter


def tout(sortie):
    """Lance chaque partie ; une partie en échec n'empêche pas les autres."""
    os.makedirs(sortie, exist_ok=True)
    rapport, echecs = [], 0
    for echelle, reelle in dict.fromkeys((e, r) for e, r, _ in IMAGES.values()):
        if reelle and sys.platform != "win32":
            continue
        with tempfile.TemporaryDirectory(prefix="captures_") as temporaire:
            r = subprocess.run(
                [sys.executable, os.path.abspath(__file__), "--sortie", sortie, "--temporaire",
                 temporaire, "--echelle", str(echelle)] + ["--reelle"] * reelle,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300,
                env={**os.environ, "QT_SCALE_FACTOR": str(echelle), "PYTHONUTF8": "1"})
        genre = "vraie capture de l'écran" if reelle else "cadre de Windows 11 ajouté"
        rapport.append(f"Échelle {echelle:g}, {genre} : {'ÉCHEC' if r.returncode else 'réussi'}\n"
                       + r.stdout.decode("utf-8", "replace"))
        echecs += r.returncode != 0
        print(rapport[-1], flush=True)
    with open(os.path.join(sortie, "rapport.txt"), "w", encoding="utf-8-sig") as fichier:
        fichier.write("\n".join(rapport))
    return echecs


if __name__ == "__main__":
    lecteur = argparse.ArgumentParser(description="Captures de l'application")
    lecteur.add_argument("--sortie", default="captures_generees")
    # réservés aux parties que ce script lance lui-même
    lecteur.add_argument("--echelle", type=float, help=argparse.SUPPRESS)
    lecteur.add_argument("--reelle", action="store_true", help=argparse.SUPPRESS)
    lecteur.add_argument("--temporaire", help=argparse.SUPPRESS)
    choix = lecteur.parse_args()
    dossier = os.path.abspath(choix.sortie)
    if choix.echelle:
        une_partie(choix.echelle, choix.reelle, dossier, choix.temporaire)
    sys.exit(1 if tout(dossier) else 0)
