"""Lecture directe des données de santé des disques (NVMe et SMART), sans rien modifier.

Les compteurs de Windows sont souvent incomplets ; les disques, eux, fournissent
ces valeurs quand on les interroge directement (droits administrateur requis)."""
import ctypes
import struct
import sys

IOCTL_STORAGE_QUERY_PROPERTY = 0x002D1400
SMART_RCV_DRIVE_DATA = 0x0007C088
IOCTL_ATA_PASS_THROUGH = 0x0004D02C
IOCTL_STORAGE_GET_DEVICE_NUMBER = 0x002D1080
DISQUE = 7  # FILE_DEVICE_DISK


class CommandeATA(ctypes.Structure):
    """Structure ATA_PASS_THROUGH_EX de Windows."""
    _fields_ = [("Length", ctypes.c_uint16), ("AtaFlags", ctypes.c_uint16),
                ("PathId", ctypes.c_uint8), ("TargetId", ctypes.c_uint8),
                ("Lun", ctypes.c_uint8), ("ReservedAsUchar", ctypes.c_uint8),
                ("DataTransferLength", ctypes.c_uint32), ("TimeOutValue", ctypes.c_uint32),
                ("ReservedAsUlong", ctypes.c_uint32), ("DataBufferOffset", ctypes.c_size_t),
                ("PreviousTaskFile", ctypes.c_uint8 * 8),
                ("CurrentTaskFile", ctypes.c_uint8 * 8)]


def demande_journal(page):
    """READ LOG EXT, journal 04h « Device Statistics » : une page de 512 octets."""
    entete = ctypes.sizeof(CommandeATA)
    commande = CommandeATA(Length=entete, AtaFlags=0x01 | 0x02 | 0x08,  # prêt, lecture, 48 bits
                           DataTransferLength=512, TimeOutValue=5, DataBufferOffset=entete)
    #                             -, nombre, journal, page, -, périphérique, commande, -
    commande.CurrentTaskFile[:] = (0, 1, 0x04, page, 0, 0x40, 0x2F, 0)
    return bytes(commande) + bytes(512)


def page_journal(reponse, page):
    entete = ctypes.sizeof(CommandeATA)
    if len(reponse) < entete + 512:
        return b""
    etat = CommandeATA.from_buffer_copy(reponse[:entete]).CurrentTaskFile[6]
    donnees = reponse[entete:entete + 512]
    # commande refusée, ou contenu qui n'est pas la page demandée
    return donnees if not etat & 0x01 and donnees[2] == page else b""


def statistique(page, position, bits):
    """Valeur normalisée, ou None si le disque ne la déclare pas présente et valide."""
    if len(page) < position + 8:
        return None
    brut = struct.unpack_from("<Q", page, position)[0]
    if brut >> 62 != 3:
        return None
    return brut & ((1 << bits) - 1)


def decoder_statistiques(pages, secteur):
    """pages : {numéro: 512 octets}. Définitions de la norme ATA, communes aux fabricants."""
    valeurs = {}
    demarrages = statistique(pages.get(1, b""), 8, 32)
    if demarrages is not None:
        valeurs["demarrages"] = demarrages
    heures = statistique(pages.get(1, b""), 16, 32)
    if heures is not None:
        valeurs["heures"] = heures
    secteurs = statistique(pages.get(1, b""), 24, 48)
    if secteurs:
        valeurs["ecrit"] = secteurs * secteur
    temp = statistique(pages.get(5, b""), 8, 8)
    if temp is not None and 0 < temp < 120:
        valeurs["temp"] = temp
    usure = statistique(pages.get(7, b""), 8, 8)
    if usure is not None:
        valeurs["usure"] = usure
    return valeurs


def demande_nvme():
    """Demande de la page de santé NVMe (journal n° 2, 512 octets)."""
    requete = struct.pack("<II", 50, 0)  # propriété propre au protocole, requête standard
    protocole = struct.pack("<10I", 3, 2, 2, 0, 40, 512, 0, 0, 0, 0)  # NVMe, page de journal
    return requete + protocole + bytes(512)


def decoder_nvme(reponse):
    if len(reponse) < 48 + 512:
        return {}
    decalage, longueur = struct.unpack_from("<II", reponse, 8 + 16)
    page = reponse[8 + decalage:8 + decalage + longueur]
    if len(page) < 512:
        return {}
    kelvin = struct.unpack_from("<H", page, 1)[0]
    valeurs = {"usure": page[5], "heures": int.from_bytes(page[128:144], "little")}
    valeurs["demarrages"] = int.from_bytes(page[112:128], "little")
    valeurs["brutaux"] = int.from_bytes(page[144:160], "little")
    # unités de 1000 blocs de 512 octets
    valeurs["ecrit"] = int.from_bytes(page[48:64], "little") * 512_000
    signes = []
    erreurs = int.from_bytes(page[160:176], "little")
    if erreurs:
        signes.append(("signe_erreurs", erreurs))
    if page[3] < page[4]:  # réserve sous le seuil du fabricant
        signes.append(("signe_reserve", page[3]))
    # le bit 1 (température) est passager ; les autres annoncent un vrai problème
    if page[0] & ~0x02:
        signes.append(("signe_critique", page[0]))
    valeurs["signes"] = signes
    valeurs["media"] = erreurs  # le NVMe compte des erreurs de support, pas des secteurs
    if 233 < kelvin < 423:  # hors de -40 à 150 °C : donnée absente
        valeurs["temp"] = kelvin - 273
    return valeurs


def demande_smart(numero):
    """Commande ATA « SMART READ ATTRIBUTES » (lecture)."""
    registres = bytes([0xD0, 1, 1, 0x4F, 0xC2, 0xA0 | ((numero & 1) << 4), 0xB0, 0])
    return (struct.pack("<I", 512) + registres + bytes([numero & 0xFF])
            + bytes(3 + 16 + 1))


def decoder_smart(reponse, nom, secteur=512):
    if len(reponse) < 16 + 512:
        return {}
    page = reponse[16:16 + 512]
    attributs = {}
    for i in range(30):
        bloc = page[2 + 12 * i:14 + 12 * i]
        if bloc[0]:
            attributs[bloc[0]] = (bloc[3], bloc[5:11])  # valeur normalisée, valeur brute
    valeurs = {}
    if 9 in attributs:
        valeurs["heures"] = int.from_bytes(attributs[9][1][:4], "little")
    for numero in (194, 190):  # Samsung utilise souvent 190
        if numero in attributs and 0 < attributs[numero][1][0] < 120:
            valeurs["temp"] = attributs[numero][1][0]
            break
    def brut(numero):
        return int.from_bytes(attributs[numero][1][:4], "little") if numero in attributs else 0

    if 12 in attributs:
        valeurs["demarrages"] = brut(12)
    # coupures sans arrêt propre : le numéro d'attribut dépend du fabricant
    for numero in ((235,) if "samsung" in nom.lower() else (174, 192)):
        if numero in attributs:
            valeurs["brutaux"] = brut(numero)
            break
    # compteurs affichés même à zéro, mais seulement si le disque les fournit
    if 5 in attributs:
        valeurs["realloues"] = brut(5)
    instables = [brut(n) for n in (197, 198) if n in attributs]
    if instables:
        valeurs["instables"] = max(instables)
    signes = []
    if brut(5):
        signes.append(("signe_realloues", brut(5)))
    if max(brut(197), brut(198)):
        signes.append(("signe_instables", max(brut(197), brut(198))))
    if brut(187):  # total des erreurs non corrigées depuis la mise en service
        signes.append(("signe_erreurs", brut(187)))
    valeurs["signes"] = signes
    # hors norme : numéro et unité varient ; règle appliquée seulement là où elle est connue
    if "samsung" in nom.lower() and 241 in attributs:
        valeurs["ecrit"] = int.from_bytes(attributs[241][1], "little") * secteur
    # l'indicateur d'usure dépend du fabricant : seul celui de Samsung est interprété
    if "samsung" in nom.lower() and 177 in attributs and 0 < attributs[177][0] <= 100:
        valeurs["usure"] = 100 - attributs[177][0]
    return valeurs


def demande_temperature():
    """Température et limites du disque (Windows 10 et suivants)."""
    return struct.pack("<III", 52, 0, 0)  # StorageDeviceTemperatureProperty, requête standard


def decoder_temperature(reponse):
    """(température, limite critique) en °C ; None pour ce que le disque n'indique pas."""
    if len(reponse) < 24:
        return None, None
    limite, _, nombre = struct.unpack_from("<hhH", reponse, 8)
    # la première est la température d'ensemble ; -32768 : non communiquée
    temp = struct.unpack_from("<h", reponse, 26)[0] if nombre and len(reponse) >= 40 else 0
    return (temp if 0 < temp < 120 else None), (limite if 40 <= limite <= 120 else None)


def temperature(numero):
    """(température, limite critique déclarée par le disque), None si inconnues."""
    if sys.platform != "win32":
        return None, None
    try:
        temp, limite = decoder_temperature(_interroger(
            numero, IOCTL_STORAGE_QUERY_PROPERTY, demande_temperature(), 24 + 16 * 16))
    except (OSError, ValueError, struct.error):
        temp = limite = None
    return (temp if temp is not None else lire(numero, "").get("temp")), limite


def disque_de(lecteur):
    """Numéro du disque physique qui porte « C: » ; None s'il y en a plusieurs (volume réparti)."""
    if sys.platform != "win32":
        return None
    try:
        reponse = _interroger(lecteur, IOCTL_STORAGE_GET_DEVICE_NUMBER, b"", 12, acces=0)
        genre, numero, _ = struct.unpack("<Iii", reponse)
    except (OSError, ValueError, struct.error):
        return None
    return numero if genre == DISQUE and numero >= 0 else None


def _interroger(appareil, code, demande, taille, acces=0xC0000000):
    """appareil : numéro d'un disque physique, ou lecteur (« C: »)."""
    from ctypes import wintypes
    noyau = ctypes.WinDLL("kernel32", use_last_error=True)
    noyau.CreateFileW.restype = wintypes.HANDLE
    noyau.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                  ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
                                  wintypes.HANDLE]
    noyau.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p,
                                      wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                      ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    noyau.CloseHandle.argtypes = [wintypes.HANDLE]
    # lecture et écriture demandées par Windows pour transmettre la commande
    nom = appareil if isinstance(appareil, str) else f"PhysicalDrive{appareil}"
    disque = noyau.CreateFileW(rf"\\.\{nom}", acces, 3, None, 3, 0, None)
    if disque == wintypes.HANDLE(-1).value:
        return b""
    try:
        entree = ctypes.create_string_buffer(demande, len(demande))
        sortie = ctypes.create_string_buffer(taille)
        lus = wintypes.DWORD()
        if not noyau.DeviceIoControl(disque, code, entree, len(demande), sortie, taille,
                                     ctypes.byref(lus), None):
            return b""
        return sortie.raw[:lus.value]
    finally:
        noyau.CloseHandle(disque)


def lire_sata(numero, nom, secteur):
    smart = decoder_smart(_interroger(numero, SMART_RCV_DRIVE_DATA,
                                      demande_smart(numero), 16 + 512), nom, secteur)
    pages = {}
    for page in (1, 5, 7):  # général, température, SSD
        demande = demande_journal(page)
        contenu = page_journal(_interroger(numero, IOCTL_ATA_PASS_THROUGH,
                                           demande, len(demande)), page)
        if contenu:
            pages[page] = contenu
    # les statistiques normalisées priment sur les attributs propres aux fabricants
    valeurs = {**smart, **decoder_statistiques(pages, secteur)}
    if "demarrages" in smart:  # l'attribut 12 compte les mises sous tension, pas les réinitialisations
        valeurs["demarrages"] = smart["demarrages"]
    return valeurs


def lire(numero, nom, secteur="512"):
    """{"temp", "heures", "usure", "ecrit", "demarrages", "brutaux", "signes"} : seulement ce que le disque a fourni.

    NVMe : page de santé normalisée. SATA : statistiques ATA normalisées, puis attributs SMART."""
    if sys.platform != "win32" or not str(numero).isdigit():
        return {}
    numero = int(numero)
    secteur = int(secteur) if str(secteur) in ("512", "4096") else 512
    try:
        demande = demande_nvme()
        valeurs = decoder_nvme(_interroger(numero, IOCTL_STORAGE_QUERY_PROPERTY,
                                           demande, len(demande)))
        valeurs = valeurs or lire_sata(numero, nom, secteur)
    except (OSError, ValueError, struct.error):
        return {}  # on garde alors les valeurs de Windows
    if valeurs.get("ecrit", 0) > 10 ** 17:  # plus de 100 000 To : donnée aberrante
        del valeurs["ecrit"]
    return valeurs
