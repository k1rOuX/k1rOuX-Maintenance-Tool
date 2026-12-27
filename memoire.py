"""Test rapide de la mémoire libre : écrire des motifs, les relire, comparer.

Seule la mémoire que Windows accepte de nous prêter est testée : une erreur signale
un vrai problème, son absence ne prouve pas que toute la mémoire est saine."""
import ctypes
import mmap
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

MIO = 1 << 20
PAR_LOT = 64  # blocs de 1 Mio confiés d'un coup à un cœur
RETENTION = 10  # secondes d'attente entre l'écriture et la relecture
TESTS = ("fixes", "bits", "hasard", "copie", "retention")
INVERSE = bytes(range(255, -1, -1))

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


def taille_a_tester(libre, reserve=1024 * MIO, minimum=256 * MIO):
    """Laisse à Windows au moins 1 Gio (ou un cinquième du libre) pour ne pas
    envoyer la mémoire sur le disque, ce qui ne testerait plus rien."""
    taille = libre - max(reserve, libre // 5)
    return taille // MIO * MIO if taille >= minimum else 0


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


def tester(zones, duree=0, avancer=lambda pourcent: None, arret=lambda: False,
           cycle_fini=lambda cycle, erreurs: None,
           apres_ecriture=lambda blocs, essai: None, attente=RETENTION):
    """Enchaîne les essais en boucle pendant au moins `duree` secondes, et au
    minimum un cycle complet. Retourne (blocs de 1 Mio en erreur, essais qui les
    ont trouvés, cycles complets, True si le test n'a pas été arrêté)."""
    vues = [(ctypes.c_char * len(zone)).from_buffer(zone) for zone in zones]
    blocs = [ctypes.addressof(vue) + debut
             for vue in vues for debut in range(0, len(vue), MIO)]
    depart = time.monotonic()
    erreurs, echecs, cycles = set(), set(), 0

    def ecoule():
        return time.monotonic() - depart

    def progres():
        if duree:
            avancer(min(99, int(100 * ecoule() / duree)))

    try:
        with ThreadPoolExecutor(max_workers=min(os.cpu_count() or 1, 8)) as coeurs:
            def partout(n, action):
                """action(i) pour n blocs, sur tous les cœurs ; False si arrêt demandé."""
                def lot(premier):
                    for i in range(premier, min(premier + PAR_LOT, n)):
                        if arret():
                            return False
                        action(i)
                    return True

                fini = True
                for tache in as_completed([coeurs.submit(lot, p) for p in range(0, n, PAR_LOT)]):
                    fini = tache.result() and fini
                    progres()
                return fini

            def patienter(secondes):
                fin = time.monotonic() + secondes
                while not arret():
                    reste = fin - time.monotonic()
                    if reste <= 0:
                        return True
                    time.sleep(min(0.2, reste))
                    progres()
                return False

            def modele_de(contenu):
                """(tampon à garder en vie, adresse du contenu attendu du bloc i)."""
                tampon = (ctypes.c_char * len(contenu)).from_buffer_copy(contenu)
                base = ctypes.addressof(tampon)
                # décalage propre à chaque bloc : une adresse confondue avec une
                # autre se voit à la relecture
                return tampon, lambda i: base + i * 4099 % MIO

            def ecrire(cible, source, n):
                return partout(n, lambda i: ctypes.memmove(cible(i), source(i), MIO))

            def relire(cible, source, n, essai):
                def comparer(i):
                    if _memcmp(cible(i), source(i), MIO):
                        erreurs.add(cible(i))
                        echecs.add(essai)
                return partout(n, comparer)

            def motifs(essai, contenus, pause=0):
                """Tout écrire, puis tout relire : le cache du processeur ne suffit pas."""
                for contenu in contenus:
                    tampon, attendu = modele_de(contenu)
                    if not ecrire(blocs.__getitem__, attendu, len(blocs)):
                        return False
                    apres_ecriture(blocs, essai)
                    if not (patienter(pause)
                            and relire(blocs.__getitem__, attendu, len(blocs), essai)):
                        return False
                return True

            def uniformes(octets):
                return (bytes([octet]) * (2 * MIO) for octet in octets)

            def hasard():
                donnees = os.urandom(2 * MIO)
                return motifs("hasard", (donnees, donnees.translate(INVERSE)))

            def copie():
                """Lecture et écriture simultanées, d'une moitié à l'autre et retour."""
                moitie = len(blocs) // 2
                if not moitie:
                    return True
                tampon, attendu = modele_de(os.urandom(2 * MIO))
                bas = blocs.__getitem__
                haut = lambda i: blocs[moitie + i]
                decale = lambda i: blocs[(i + 1) % moitie]
                if not ecrire(bas, attendu, moitie):
                    return False
                apres_ecriture(blocs, "copie")
                return (ecrire(haut, bas, moitie)
                        and relire(haut, attendu, moitie, "copie")
                        and ecrire(decale, haut, moitie)
                        and relire(decale, attendu, moitie, "copie"))

            essais = (
                lambda: motifs("fixes", uniformes((0x00, 0xFF, 0x55, 0xAA))),
                # un seul bit à 1, puis un seul à 0, sur chacune des huit positions
                lambda: motifs("bits", uniformes(
                    [1 << b for b in range(8)] + [255 ^ (1 << b) for b in range(8)])),
                hasard,
                copie,
                lambda: motifs("retention", (os.urandom(2 * MIO),), attente),
            )
            while True:
                for essai in essais:
                    if not essai():
                        return _bilan(erreurs, echecs, cycles, False)
                    if cycles and ecoule() >= duree:
                        avancer(100)
                        return _bilan(erreurs, echecs, cycles, True)
                cycles += 1
                cycle_fini(cycles, len(erreurs))
                if ecoule() >= duree:
                    avancer(100)
                    return _bilan(erreurs, echecs, cycles, True)
    finally:
        vues.clear()  # sinon la mémoire ne peut pas être rendue


def _bilan(erreurs, echecs, cycles, complet):
    return len(erreurs), echecs, cycles, complet


def liberer(zones):
    for zone in zones:
        zone.close()
    zones.clear()
