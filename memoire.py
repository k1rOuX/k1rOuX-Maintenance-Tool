"""Test rapide de la mémoire libre : écrire des motifs, les relire, comparer.

Seule la mémoire que Windows accepte de nous prêter est testée : une erreur signale
un vrai problème, son absence ne prouve pas que toute la mémoire est saine."""
import ctypes
import mmap
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

MIO = 1 << 20
PAR_LOT = 64  # blocs de 1 Mio confiés d'un coup à un cœur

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


def tester(zones, avancer=lambda pourcent: None, arret=lambda: False,
           apres_ecriture=lambda blocs: None):
    """Retourne (blocs de 1 Mio en erreur, test complet)."""
    vues = [(ctypes.c_char * len(zone)).from_buffer(zone) for zone in zones]
    blocs = [ctypes.addressof(vue) + debut
             for vue in vues for debut in range(0, len(vue), MIO)]
    # motifs fixes puis aléatoires ; 2 Mio pour pouvoir décaler d'un bloc à l'autre
    hasard = os.urandom(2 * MIO)
    motifs = [bytes([octet]) * (2 * MIO) for octet in (0x00, 0xFF, 0x55, 0xAA)]
    motifs += [hasard, bytes(hasard).translate(bytes(range(255, -1, -1)))]
    lots = [range(i, min(i + PAR_LOT, len(blocs))) for i in range(0, len(blocs), PAR_LOT)]
    erreurs, faits, total = set(), 0, len(lots) * len(motifs) * 2
    try:
        with ThreadPoolExecutor(max_workers=min(os.cpu_count() or 1, 8)) as coeurs:
            for motif in motifs:
                modele = ctypes.create_string_buffer(motif, len(motif))
                base = ctypes.addressof(modele)
                # tout écrire avant de relire : le cache du processeur ne suffit pas
                for relire in (False, True):
                    def traiter(lot):
                        for i in lot:
                            if arret():
                                return False
                            # décalage propre à chaque bloc : une adresse confondue
                            # avec une autre se voit à la relecture
                            source = base + i * 4099 % MIO
                            if not relire:
                                ctypes.memmove(blocs[i], source, MIO)
                            elif _memcmp(blocs[i], source, MIO):
                                erreurs.add(i)
                        return True

                    complet = True
                    for tache in as_completed([coeurs.submit(traiter, lot) for lot in lots]):
                        complet = tache.result() and complet
                        faits += 1
                        avancer(int(100 * faits / total))
                    if not complet:
                        return len(erreurs), False
                    if not relire:
                        apres_ecriture(blocs)
        return len(erreurs), True
    finally:
        vues.clear()  # sinon la mémoire ne peut pas être rendue


def liberer(zones):
    for zone in zones:
        zone.close()
    zones.clear()
