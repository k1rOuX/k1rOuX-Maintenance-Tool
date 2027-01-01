"""Notifications de Windows, sans icône près de l'horloge, et logo de la maintenance mensuelle.

Windows rattache chaque notification à une icône. Elle est déclarée cachée : rien n'apparaît dans
la barre des tâches. QSystemTrayIcon ne sait pas le faire, d'où ces appels directs.
Seul le logo de la maintenance mensuelle est visible : elle n'a pas de fenêtre, et il montre
qu'elle est en cours."""
import ctypes
import functools
import struct
import sys
import time
from ctypes import wintypes

from PyQt5.QtCore import QObject, QTimer, pyqtSignal
from PyQt5.QtGui import QImage

import icones

DUREE = 15000  # au plus, avant de retirer la notification et son icône
ATTENTE = 3000  # sans signe de Windows, l'icône cachée est jugée refusée
IMAGES, RYTHME = 5, 66  # d'une dent à la suivante ; en ms : même vitesse que la roue de la fenêtre
REPRISE = 5  # secondes avant de redemander une icône que Windows refuse

RAPPEL = 0x8001  # message par lequel Windows répond à notre fenêtre invisible
AJOUTER, MODIFIER, RETIRER, VERSION = 0, 1, 2, 4
CHAMP_RAPPEL, CHAMP_ICONE, CHAMP_BULLE, CHAMP_ETAT, CHAMP_TEXTE = 1, 2, 4, 8, 16
CACHEE = 1
AFFICHEE = 0x402
FINIES = {0x403, 0x404}  # retirée par Windows, fermée ou expirée
CLICS = {0x405, 0x400, 0x401, 0x7B}  # sur la notification, ou sur l'icône si elle est visible


class Donnees(ctypes.Structure):
    """NOTIFYICONDATAW"""
    _fields_ = [("taille", wintypes.DWORD), ("fenetre", wintypes.HWND), ("numero", wintypes.UINT),
                ("champs", wintypes.UINT), ("rappel", wintypes.UINT), ("icone", wintypes.HICON),
                ("bulle", ctypes.c_wchar * 128), ("etat", wintypes.DWORD),
                ("masque", wintypes.DWORD), ("texte", ctypes.c_wchar * 256),
                ("version", wintypes.UINT), ("titre", ctypes.c_wchar * 64),
                ("genre", wintypes.DWORD), ("guid", ctypes.c_ubyte * 16),
                ("grande_icone", wintypes.HICON)]


def couper(texte, longueur):
    """Windows compte en unités de 16 bits : un emoji en prend deux."""
    return texte.encode("utf-16-le", "replace")[:2 * longueur].decode("utf-16-le", "ignore")


def format_icone(image):
    """Une image carrée, telle que Windows la range dans un fichier .ico : en-tête, pixels de bas
    en haut, puis un masque vide, la transparence étant dans les pixels."""
    cote = image.width()
    image = image.convertToFormat(QImage.Format_ARGB32).mirrored()
    pixels = image.constBits().asstring(image.sizeInBytes())
    masque = bytes((cote + 31) // 32 * 4 * cote)
    return struct.pack("<IiiHHIIiiII", 40, cote, 2 * cote, 1, 32, 0, 0, 0, 0, 0, 0) + pixels + masque


class Zone:
    """Les appels à Windows. Une fenêtre invisible reçoit ses réponses."""

    def __init__(self):
        self.suivis = {}  # {fenêtre : fonction à appeler}
        entier = ctypes.c_ssize_t
        reponse = wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
        genre = ctypes.WINFUNCTYPE(entier, *reponse)

        class Classe(ctypes.Structure):
            """WNDCLASSW"""
            _fields_ = [("style", wintypes.UINT), ("procedure", genre), ("a", ctypes.c_int),
                        ("b", ctypes.c_int), ("instance", wintypes.HINSTANCE),
                        ("icone", wintypes.HICON), ("curseur", wintypes.HANDLE),
                        ("fond", wintypes.HBRUSH), ("menu", wintypes.LPCWSTR),
                        ("nom", wintypes.LPCWSTR)]

        # des accès à part : ceux de ctypes.windll sont partagés avec le reste de l'application
        self.user32, self.shell32 = ctypes.WinDLL("user32"), ctypes.WinDLL("shell32")
        for fonction, rendu, *recus in (
                (self.user32.DefWindowProcW, entier, *reponse),
                (self.user32.RegisterClassW, wintypes.ATOM, ctypes.POINTER(Classe)),
                (self.user32.CreateWindowExW, wintypes.HWND, wintypes.DWORD, wintypes.LPCWSTR,
                 wintypes.LPCWSTR, wintypes.DWORD, *[ctypes.c_int] * 4, wintypes.HWND,
                 wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID),
                (self.user32.DestroyWindow, wintypes.BOOL, wintypes.HWND),
                (self.user32.LoadImageW, wintypes.HANDLE, wintypes.HINSTANCE, wintypes.LPCWSTR,
                 wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT),
                (self.user32.CreateIconFromResourceEx, wintypes.HICON, ctypes.c_char_p,
                 wintypes.DWORD, wintypes.BOOL, wintypes.DWORD, ctypes.c_int, ctypes.c_int,
                 wintypes.UINT),
                (self.user32.DestroyIcon, wintypes.BOOL, wintypes.HICON),
                (self.shell32.Shell_NotifyIconW, wintypes.BOOL, wintypes.DWORD,
                 ctypes.POINTER(Donnees))):
            fonction.restype, fonction.argtypes = rendu, recus
        self.classe = Classe(procedure=genre(self.repondre), nom="k1rOuX.Notification")
        self.user32.RegisterClassW(ctypes.byref(self.classe))

    def repondre(self, fenetre, message, w, l):
        if message == RAPPEL and fenetre in self.suivis:
            self.suivis[fenetre](l & 0xFFFF)
            return 0
        return self.user32.DefWindowProcW(fenetre, message, w, l)

    def ouvrir(self, recevoir):
        fenetre = self.user32.CreateWindowExW(0, self.classe.nom, None, 0, 0, 0, 0, 0,
                                              None, None, None, None)
        if fenetre:
            self.suivis[fenetre] = recevoir
        return fenetre

    def fermer(self, fenetre):
        self.suivis.pop(fenetre, None)
        self.user32.DestroyWindow(fenetre)

    def cote(self):
        """Taille d'une petite icône, en pixels : elle suit l'échelle de Windows."""
        return self.user32.GetSystemMetrics(49)

    def charger(self, chemin):
        cote = self.cote()
        return self.user32.LoadImageW(None, chemin, 1, cote, cote, 0x10)

    def convertir(self, image):
        donnees, cote = format_icone(image), image.width()
        return self.user32.CreateIconFromResourceEx(donnees, len(donnees), True, 0x30000,
                                                    cote, cote, 0)

    def liberer(self, icone):
        self.user32.DestroyIcon(icone)

    def demander(self, action, donnees):
        return bool(self.shell32.Shell_NotifyIconW(action, ctypes.byref(donnees)))


@functools.cache
def zone():
    """Une seule par processus ; None hors de Windows."""
    return Zone() if sys.platform == "win32" else None


class Notification(QObject):
    """Une notification à la fois : la suivante remplace la précédente."""
    cliquee = pyqtSignal()
    finie = pyqtSignal()

    def __init__(self, icone, parent=None):
        super().__init__(parent)
        self.chemin_icone = icone
        self.donnees, self.affichee, self.contenu = None, False, ("", "")
        self.attente, self.duree = QTimer(self), QTimer(self)
        for minuterie, suite in ((self.attente, self.secourir), (self.duree, self.terminer)):
            minuterie.setSingleShot(True)
            minuterie.timeout.connect(suite)

    def montrer(self, titre, texte):
        self.retirer()
        self.contenu = couper(titre, 63), couper(texte, 255)
        self.duree.start(DUREE)
        if self.ajouter(CACHEE):
            self.attente.start(ATTENTE)
        else:
            self.ajouter(0)

    def secourir(self):
        """Windows a pu accepter l'icône cachée sans rien afficher : mieux vaut une icône visible
        qu'une notification perdue."""
        if not self.affichee:
            self.retirer()
            self.duree.start(DUREE)
            self.ajouter(0)

    def ajouter(self, etat):
        """Vrai si Windows accepte l'icône et la notification."""
        windows = zone()
        fenetre = windows and windows.ouvrir(self.recevoir)
        if not fenetre:
            return False
        self.affichee = False
        self.donnees = d = Donnees(
            taille=ctypes.sizeof(Donnees), fenetre=fenetre, numero=1, rappel=RAPPEL,
            champs=CHAMP_RAPPEL | CHAMP_ICONE | CHAMP_BULLE | CHAMP_ETAT, etat=etat, masque=CACHEE,
            icone=windows.charger(self.chemin_icone), bulle="k1rOuX Maintenance Tool")
        accepte = windows.demander(AJOUTER, d)
        if accepte:
            d.version = 4  # celle de Windows 7 et des suivants
            windows.demander(VERSION, d)
            d.champs, d.genre = CHAMP_TEXTE | CHAMP_ETAT, 1  # 1 : information
            d.titre, d.texte = self.contenu
            accepte = windows.demander(MODIFIER, d)
        if not accepte:
            self.oter()
        return accepte

    def recevoir(self, evenement):
        """Appelé par Windows : la suite attend que cet appel soit terminé."""
        if evenement == AFFICHEE:
            self.affichee = True
        elif evenement in FINIES | CLICS:
            QTimer.singleShot(0, functools.partial(self.conclure, self.donnees, evenement))

    def conclure(self, donnees, evenement):
        if donnees is None or donnees is not self.donnees:
            return  # réponse en double, ou à une notification déjà remplacée
        self.terminer()
        if evenement in CLICS:
            self.cliquee.emit()

    def terminer(self):
        self.retirer()
        self.finie.emit()

    def oter(self):
        d, self.donnees = self.donnees, None
        if d is not None:
            zone().demander(RETIRER, d)
            zone().fermer(d.fenetre)
            if d.icone:
                zone().liberer(d.icone)

    def retirer(self):
        """Sans effet s'il n'y a rien à retirer."""
        self.attente.stop()
        self.duree.stop()
        self.oter()


class LogoAnime(QObject):
    """Le logo près de l'horloge, sa roue tourne. Un clic n'y fait rien ; au survol, une bulle dit ce
    qui est en cours."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.donnees, self.images, self.rang = None, [], 0
        self.present, self.essai = False, 0
        self.rotation = QTimer(self)
        self.rotation.timeout.connect(self.tourner)

    def montrer(self, bulle):
        """Le fait apparaître, ou change seulement la bulle."""
        windows = zone()
        if self.donnees is None:
            fenetre = windows and windows.ouvrir(lambda evenement: None)
            if not fenetre:
                return
            pas, cote = 360 / icones.DENTS / IMAGES, max(16, windows.cote())
            self.images = [windows.convertir(icones.petit_logo(cote, n * pas))
                           for n in range(IMAGES)]
            self.donnees = Donnees(taille=ctypes.sizeof(Donnees), fenetre=fenetre, numero=1)
            self.rotation.start(RYTHME)
        self.donnees.bulle = couper(bulle, 127)
        self.dessiner(CHAMP_BULLE)

    def tourner(self):
        self.rang = (self.rang + 1) % IMAGES
        self.dessiner()

    def dessiner(self, champs=0):
        """Si la barre des tâches n'est pas prête ou redémarre, l'icône est redemandée plus tard."""
        d = self.donnees
        d.icone = self.images[self.rang]
        if self.present:
            d.champs = CHAMP_ICONE | champs
            self.present = zone().demander(MODIFIER, d)
        if not self.present and time.monotonic() >= self.essai:
            d.champs = CHAMP_ICONE | CHAMP_BULLE
            self.present = zone().demander(AJOUTER, d)
            self.essai = time.monotonic() + REPRISE

    def retirer(self):
        """Sans effet s'il n'est pas là."""
        self.rotation.stop()
        d, self.donnees = self.donnees, None
        if d is not None:
            zone().demander(RETIRER, d)
            zone().fermer(d.fenetre)
            for image in filter(None, self.images):
                zone().liberer(image)
        self.images, self.present, self.essai = [], False, 0
