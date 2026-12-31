"""Test de la mémoire libre : écrire des données, les relire, comparer.

Seule la mémoire que Windows accepte de nous prêter est testée : une erreur signale
un vrai problème, son absence ne prouve pas que toute la mémoire est saine."""
import ctypes
import itertools
import mmap
import os
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field

MIO = 1 << 20
GIO = 1 << 30
PAR_LOT = 64  # blocs de 1 Mio confiés d'un coup à un cœur
MORCEAU = MIO // 4  # au retour ; plus petit, Python deviendrait plus lent que la mémoire
RETENTION = 10  # secondes d'attente entre l'écriture et la relecture, au premier cycle
RAPPEL = 1  # aux suivants : déjà bien plus que les 64 ms entre deux rafraîchissements
TESTS = ("fixes", "bits", "hasard", "copie", "retention")
HASARDS = 4  # données aléatoires différentes, à chaque cycle
INVERSE = bytes(range(255, -1, -1))
RESERVE, MANQUE = GIO, GIO // 2  # laissé à Windows au départ ; en dessous, on lui en rend
PAUSE = 30  # secondes sans rien reprendre après en avoir rendu ; plus longue à chaque reprise

_libc = ctypes.cdll.msvcrt if sys.platform == "win32" else ctypes.CDLL(None)
_memcmp = _libc.memcmp
_memcmp.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t)
_memcmp.restype = ctypes.c_int


class EtatMemoire(ctypes.Structure):  # MEMORYSTATUSEX
    _fields_ = [("longueur", ctypes.c_uint32), ("charge", ctypes.c_uint32)] + [
        (nom, ctypes.c_uint64) for nom in
        ("totale", "libre", "echange", "echange_libre", "virtuelle",
         "virtuelle_libre", "etendue")]


def physique():
    """(mémoire installée, mémoire libre) en octets ; (0, 0) si inconnu."""
    if sys.platform != "win32":
        return 0, 0
    etat = EtatMemoire()
    etat.longueur = ctypes.sizeof(etat)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(etat)):
        return 0, 0
    return etat.totale, etat.libre


def taille_a_tester(libre, minimum=256 * MIO):
    """Laisse à Windows un cinquième de la mémoire libre, entre 1 et 2 Gio : sinon il
    enverrait la mémoire sur le disque, ce qui ne testerait plus rien."""
    taille = libre - max(RESERVE, min(libre // 5, 2 * RESERVE))
    return taille // MIO * MIO if taille >= minimum else 0


def a_rendre():
    """Octets à rendre pendant le test, si d'autres logiciels viennent à en manquer."""
    totale, libre = physique()
    return RESERVE - libre if totale and libre < MANQUE else 0


def a_reprendre(manquant):
    """Octets à reprendre pendant le test, sur les `manquant` rendus plus tôt. Windows garde
    autant de mémoire libre qu'au départ. Une petite partie seulement ne vaut pas la peine :
    il faudrait sans doute la rendre aussitôt."""
    possible = taille_a_tester(physique()[1])
    return min(manquant, possible) if possible >= min(manquant, MANQUE) else 0


def reserver(taille, morceau=256 * MIO):
    """Réserve par morceaux ; s'arrête sans erreur au premier refus."""
    zones = []
    while taille >= MIO:
        n = min(morceau, taille)
        try:
            zones.append(mmap.mmap(-1, n))
        except (OSError, MemoryError, ValueError):
            break
        taille -= n
    return zones


def reprendre(octets):
    """Nouvelles zones, verrouillées comme les autres ; aucune si Windows le refuse."""
    zones = reserver(octets)
    if _verrou.origine and _verrou.verrouiller(zones) < sum(map(len, zones)):
        for zone in zones:
            zone.close()
        return []
    return zones


def liberer(zones):
    for zone in zones:
        zone.close()
    zones.clear()
    _verrou.rendre()


# ---------- garder la mémoire testée hors du disque ----------

class Privilege(ctypes.Structure):  # TOKEN_PRIVILEGES, pour un seul privilège
    _pack_, _layout_ = 4, "ms"
    _fields_ = [("nombre", ctypes.c_uint32), ("luid", ctypes.c_int64),
                ("attributs", ctypes.c_uint32)]


class Verrou:
    """Windows limite la mémoire qu'un programme peut verrouiller : la limite de ce
    processus est relevée le temps du test, puis remise comme avant."""
    MARGE = 32 * MIO

    def __init__(self):
        self.origine = None  # (minimum, maximum) avant le test
        if sys.platform != "win32":
            return
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.adv = ctypes.WinDLL("advapi32", use_last_error=True)
        poignee, taille = ctypes.c_void_p, ctypes.c_size_t
        for fonction, arguments in (
                (self.k32.GetProcessWorkingSetSize, (poignee, poignee, poignee)),
                (self.k32.SetProcessWorkingSetSize, (poignee, taille, taille)),
                (self.k32.VirtualLock, (poignee, taille)),
                (self.k32.CloseHandle, (poignee,)),
                (self.adv.OpenProcessToken, (poignee, ctypes.c_uint32, poignee)),
                (self.adv.LookupPrivilegeValueW, (ctypes.c_wchar_p, ctypes.c_wchar_p, poignee)),
                (self.adv.AdjustTokenPrivileges, (poignee, ctypes.c_int, poignee,
                                                  ctypes.c_uint32, poignee, poignee))):
            fonction.argtypes, fonction.restype = arguments, ctypes.c_int
        self.k32.GetCurrentProcess.restype = poignee
        self.moi = self.k32.GetCurrentProcess()

    def _autoriser(self):
        """Active, pour ce processus, un droit que tous les comptes ont déjà."""
        jeton, droit = ctypes.c_void_p(), Privilege(1, 0, 2)  # SE_PRIVILEGE_ENABLED
        if not self.adv.OpenProcessToken(self.moi, 0x28, ctypes.byref(jeton)):
            return
        if self.adv.LookupPrivilegeValueW(
                None, "SeIncreaseWorkingSetPrivilege",
                ctypes.addressof(droit) + Privilege.luid.offset):
            self.adv.AdjustTokenPrivileges(jeton, 0, ctypes.byref(droit), 0, None, None)
        self.k32.CloseHandle(jeton)

    def _limiter(self, minimum, maximum):
        return bool(self.k32.SetProcessWorkingSetSize(self.moi, minimum, maximum))

    def poser(self, zones, arret=lambda: False):
        """Verrouille les zones ; rend le nombre d'octets que Windows a acceptés."""
        if sys.platform != "win32" or not zones:
            return 0
        bas, haut = ctypes.c_size_t(), ctypes.c_size_t()
        if not self.k32.GetProcessWorkingSetSize(self.moi, ctypes.byref(bas), ctypes.byref(haut)):
            return 0
        self._autoriser()
        total = sum(map(len, zones))
        while not self._limiter(bas.value + total + self.MARGE, haut.value + total + 2 * self.MARGE):
            total = total * 3 // 4
            if total < MIO:
                return 0
        self.origine = bas.value, haut.value
        return self.verrouiller(zones, arret)

    def verrouiller(self, zones, arret=lambda: False):
        """Dans la limite déjà relevée par `poser`."""
        verrouilles = 0
        for zone in zones:
            vue = (ctypes.c_char * len(zone)).from_buffer(zone)
            accepte = not arret() and self.k32.VirtualLock(ctypes.addressof(vue), len(zone))
            del vue  # sinon la mémoire ne peut pas être rendue
            if not accepte:
                break
            verrouilles += len(zone)
        return verrouilles

    def rendre(self):
        """À appeler une fois les zones fermées, ce qui les déverrouille."""
        if self.origine:
            self._limiter(*self.origine)
            self.origine = None


_verrou = Verrou()
verrouiller = _verrou.poser


def _ceder_la_place():
    """Le test passe après les autres logiciels : la fenêtre et le PC restent fluides."""
    if sys.platform == "win32":
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentThread.restype = ctypes.c_void_p
        k32.SetThreadPriority.argtypes = ctypes.c_void_p, ctypes.c_int
        k32.SetThreadPriority(k32.GetCurrentThread(), -1)  # BELOW_NORMAL


# ---------- le test ----------

@dataclass
class Bilan:
    """Ce que le test a fait et trouvé ; les blocs font 1 Mio."""
    blocs: int = 0  # testés jusqu'au bout
    fautes: Counter = field(default_factory=Counter)  # bloc : relectures en erreur
    essais: dict = field(default_factory=dict)  # essai : blocs en erreur
    cycles: int = 0
    complet: bool = False  # faux si le test a été arrêté
    relus: int = 0  # octets comparés
    repris: int = 0  # parmi `blocs`, ceux rendus à Windows puis repris en cours de test
    cycles_repris: int = 0  # cycles complets sur ces derniers, au moins

    @property
    def erreurs(self):
        return len(self.fautes)

    @property
    def repete(self):
        """Un même bloc a échoué plusieurs fois : ce n'est pas un accident isolé."""
        return max(self.fautes.values(), default=0) > 1


class Arrete(Exception):
    """L'utilisateur a demandé l'arrêt."""


class Suivi:
    """Ce que le test raconte pendant qu'il tourne, toujours depuis le même fil."""

    def avancer(self, pourcent):
        pass

    def etape(self, cycle, essai, erreurs):
        pass

    def premiere_erreur(self, essai):
        pass

    def cycle_fini(self, cycle, erreurs):
        """Le test continue par un autre cycle."""

    def rendu(self, octets):
        pass

    def repris(self, octets):
        pass


def tester(zones, duree=0, suivi=None, arret=lambda: False, manque=lambda: 0,
           place=lambda manquant: 0, apres_ecriture=lambda blocs, essai: None, attente=RETENTION):
    """Enchaîne les essais en boucle pendant au moins `duree` secondes, et au minimum un
    cycle complet. `manque` dit combien d'octets rendre à Windows : les dernières zones
    sont alors fermées et retirées de la liste. `place` dit combien en reprendre plus tard,
    sans dépasser la taille de départ. Rend un Bilan."""
    return _Test(zones, duree, suivi or Suivi(), arret, manque, place, apres_ecriture,
                 attente).lancer()


class _Test:
    def __init__(self, zones, duree, suivi, arret, manque, place, apres_ecriture, attente):
        self.zones, self.duree, self.suivi, self.arret = zones, duree, suivi, arret
        self.manque, self.place = manque, place
        self.apres_ecriture, self.attente = apres_ecriture, attente
        self.bilan, self.essai, self.vues = Bilan(), "", []
        self.maximum = sum(map(len, zones))
        self.arrivees = []  # par zone : (numéro, cycles déjà terminés à son arrivée)
        self.numeros = itertools.count()
        self.reprises, self.pas_avant = 0, 0
        self.depart = time.monotonic()

    # ---------- déroulement ----------

    def lancer(self):
        self.accueillir(self.zones)
        deroulement = [("fixes", self.fixes), ("bits", self.bits),
                       *[("hasard", self.hasard)] * HASARDS,
                       ("copie", self.copie), ("retention", self.retention)]
        try:
            with ThreadPoolExecutor(min(os.cpu_count() or 1, 8),
                                    initializer=_ceder_la_place) as self.coeurs:
                while True:
                    for self.essai, action in deroulement:
                        self.raconter()
                        action()
                        self.rendre()
                        if self.bilan.cycles and self.ecoule() >= self.duree:
                            return self.finir()
                    self.bilan.cycles += 1
                    if self.ecoule() >= self.duree:
                        return self.finir()
                    self.suivi.cycle_fini(self.bilan.cycles, self.bilan.erreurs)
                    self.reprendre()
        except Arrete:
            return self.bilan
        finally:
            self.compter()
            self.vues.clear()  # sinon la mémoire ne peut pas être rendue

    def finir(self):
        self.suivi.avancer(100)
        self.bilan.complet = True
        return self.bilan

    def ecoule(self):
        return time.monotonic() - self.depart

    def progres(self):
        if self.duree:
            self.suivi.avancer(min(99, int(100 * self.ecoule() / self.duree)))

    def raconter(self):
        self.suivi.etape(self.bilan.cycles + 1, self.essai, self.bilan.erreurs)

    def accueillir(self, zones):
        for zone in zones:
            self.vues.append((ctypes.c_char * len(zone)).from_buffer(zone))
            self.arrivees.append((next(self.numeros), self.bilan.cycles))
        self.reperer()

    def reperer(self):
        """Adresse de chaque bloc, et son nom : une zone reprise peut recevoir l'adresse d'une
        zone rendue, sans être la même mémoire."""
        self.noms = {ctypes.addressof(vue) + debut: (numero, debut)
                     for vue, (numero, _) in zip(self.vues, self.arrivees)
                     for debut in range(0, len(vue), MIO)}
        self.blocs = list(self.noms)

    def compter(self):
        """Une zone reprise ne compte que si elle a passé au moins un cycle complet."""
        reprises = [(len(vue) // MIO, self.bilan.cycles - arrivee)
                    for vue, (_, arrivee) in zip(self.vues, self.arrivees) if arrivee]
        comptees = [(blocs, cycles) for blocs, cycles in reprises if cycles]
        self.bilan.repris = sum(blocs for blocs, _ in comptees)
        self.bilan.cycles_repris = min((cycles for _, cycles in comptees), default=0)
        self.bilan.blocs = (len(self.blocs) - sum(blocs for blocs, _ in reprises)
                            + self.bilan.repris)

    def rendre(self):
        """D'autres logiciels manquent de mémoire : leur en laisser, sauf la dernière zone."""
        voulu, rendu = self.manque(), 0
        while rendu < voulu and len(self.zones) > 1:
            self.vues.pop()
            self.arrivees.pop()
            zone = self.zones.pop()
            rendu += len(zone)
            zone.close()
        if rendu:
            self.reperer()
            self.pas_avant = time.monotonic() + PAUSE * (1 + self.reprises)
            self.suivi.rendu(rendu)

    def reprendre(self):
        """Entre deux cycles : la mémoire rendue est de nouveau libre. Rien n'est repris s'il
        ne reste pas le temps d'un cycle complet."""
        manquant = self.maximum - sum(map(len, self.zones))
        if (not manquant or time.monotonic() < self.pas_avant
                or self.ecoule() * (1 + 1 / self.bilan.cycles) > self.duree):
            return
        octets = self.place(manquant)
        if not octets:
            return
        zones = reprendre(octets)
        if not zones:  # refusé : nouvel essai plus tard
            self.pas_avant = time.monotonic() + PAUSE
            return
        self.zones += zones
        self.accueillir(zones)
        self.reprises += 1
        self.suivi.repris(sum(map(len, zones)))

    # ---------- parcours de la mémoire ----------

    def partout(self, action, n=None, retour=False):
        """action(i) pour chaque bloc, sur plusieurs cœurs, du dernier au premier si retour."""
        n = len(self.blocs) if n is None else n
        sens = -1 if retour else 1

        def lot(premier):
            for i in range(premier, min(premier + PAR_LOT, n))[::sens]:
                if self.arret():
                    return False
                action(i)
            return True

        fini = True
        taches = [self.coeurs.submit(lot, p) for p in range(0, n, PAR_LOT)[::sens]]
        for tache in as_completed(taches):
            fini = tache.result() and fini
            self.progres()
        if not fini:
            raise Arrete

    def patienter(self, secondes):
        fin = time.monotonic() + secondes
        while (reste := fin - time.monotonic()) > 0:
            if self.arret():
                raise Arrete
            time.sleep(min(0.2, reste))
            self.progres()

    def modele(self, contenu):
        """Adresse du contenu attendu dans le bloc i. Le décalage est propre à chaque bloc :
        une adresse confondue avec une autre se voit à la relecture."""
        tampon = (ctypes.c_char * len(contenu)).from_buffer_copy(contenu)
        base = ctypes.addressof(tampon)
        return lambda i, _=tampon: base + i * 4099 % MIO  # le tampon reste en vie avec elle

    def ecrire(self, cible, source, n=None):
        self.partout(lambda i: ctypes.memmove(cible(i), source(i), MIO), n)

    def relire(self, cible, attendu, n=None, nouveau=None, retour=False):
        """Compare chaque bloc et, si `nouveau` est donné, y écrit aussitôt ce contenu."""
        mauvais = set()
        pas = MORCEAU if retour else MIO

        def verifier(i):
            bloc, bon, suite = cible(i), attendu(i), nouveau and nouveau(i)
            for d in range(0, MIO, pas)[::-1 if retour else 1]:
                if _memcmp(bloc + d, bon + d, pas):
                    mauvais.add(bloc)
                if suite:
                    ctypes.memmove(bloc + d, suite + d, pas)

        try:
            self.partout(verifier, n, retour)
            self.bilan.relus += MIO * (len(self.blocs) if n is None else n)
        finally:
            if mauvais:  # noté aussi quand l'arrêt est demandé
                self.noter(mauvais)

    def noter(self, mauvais):
        premiere = not self.bilan.fautes
        mauvais = {self.noms[bloc] for bloc in mauvais}
        self.bilan.fautes.update(mauvais)
        self.bilan.essais.setdefault(self.essai, set()).update(mauvais)
        if premiere:
            self.suivi.premiere_erreur(self.essai)
        self.raconter()

    # ---------- essais ----------

    def inversions(self, contenu):
        """Aller, puis retour, en inversant chaque bloc sitôt relu. Une case abîmée par
        l'écriture d'une voisine se voit donc, que cette voisine soit avant ou après elle."""
        bloc = self.blocs.__getitem__
        endroit, envers = self.modele(contenu), self.modele(contenu.translate(INVERSE))
        self.ecrire(bloc, endroit)
        self.apres_ecriture(self.blocs, self.essai)
        self.relire(bloc, endroit, nouveau=envers)
        self.relire(bloc, envers, nouveau=endroit, retour=True)
        self.relire(bloc, endroit)

    def fixes(self):
        """Commence par des 0, puis par des 1 au cycle suivant : l'aller et le retour ne
        provoquent pas les mêmes défauts à l'intérieur d'un bloc."""
        self.inversions(bytes([255 * (self.bilan.cycles % 2)]) * (2 * MIO))

    def bits(self):
        """Un seul bit à 1 par octet, puis un seul à 0. Il change de place d'un octet, d'un
        bloc et d'un cycle à l'autre."""
        self.inversions(bytes(1 << (k + self.bilan.cycles) % 8 for k in range(8)) * (MIO // 4))

    def hasard(self):
        """Des voisines aux valeurs toutes différentes : ce que des données régulières
        ne produisent jamais."""
        self.inversions(os.urandom(2 * MIO))

    def copie(self):
        """Lecture et écriture simultanées, d'une moitié à l'autre et retour."""
        blocs, moitie = self.blocs, len(self.blocs) // 2
        if not moitie:
            return
        attendu = self.modele(os.urandom(2 * MIO))

        def haut(i):
            return blocs[moitie + i]

        def decale(i):
            return blocs[(i + 1) % moitie]

        self.ecrire(blocs.__getitem__, attendu, moitie)
        self.apres_ecriture(blocs, self.essai)
        self.ecrire(haut, blocs.__getitem__, moitie)
        self.relire(haut, attendu, moitie)
        self.ecrire(decale, haut, moitie)
        self.relire(decale, attendu, moitie)

    def retention(self):
        """Les données restent-elles en place sans être relues ? Les deux valeurs de chaque
        bit au premier cycle."""
        donnees = os.urandom(2 * MIO)
        premier = not self.bilan.cycles
        for contenu in (donnees, donnees.translate(INVERSE))[:2 if premier else 1]:
            attendu = self.modele(contenu)
            self.ecrire(self.blocs.__getitem__, attendu)
            self.apres_ecriture(self.blocs, self.essai)
            self.patienter(self.attente if premier else min(self.attente, RAPPEL))
            self.relire(self.blocs.__getitem__, attendu)
