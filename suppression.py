"""Suppression sûre : ce qui est effacé est toujours ce qui a été contrôlé.

L'application a les droits administrateur. Entre le contrôle d'un dossier et l'effacement
de son contenu, un programme qui ne les a pas pourrait remplacer ce dossier par un lien vers
un dossier de Windows : effacer par le nom supprimerait alors tout autre chose. Le fichier
est donc d'abord ouvert, son emplacement réel vérifié, puis c'est ce fichier ouvert, et lui
seul, qui est supprimé."""
import ctypes
import os
import stat
import sys

LIEN = 0x400  # FILE_ATTRIBUTE_REPARSE_POINT
DOSSIER = 0x10
LONG = "\\\\?\\"


def en_ligne(etiquette):
    """Vrai pour l'étiquette de OneDrive ou d'un service du même genre (IO_REPARSE_TAG_CLOUD et
    ses variantes). Windows marque ces éléments comme des liens, mais ils n'en sont pas."""
    return etiquette & 0xFFFF0FFF == 0x9000001A


class Deplace(OSError):
    """L'élément n'est pas, ou plus, à l'endroit indiqué : il est laissé en place."""


def _attendu(chemin):
    """Emplacement réel si aucun dossier du chemin n'est un lien ; seul le lecteur, parfois
    une simple lettre donnée à un dossier (« subst »), est suivi."""
    lecteur, reste = os.path.splitdrive(os.path.abspath(chemin))
    return os.path.join(os.path.realpath(lecteur + os.sep), reste.lstrip("\\/"))


def _long(chemin):
    """Forme sans limite de longueur, celle que Windows donne aussi pour un fichier ouvert."""
    reseau = chemin.startswith("\\\\")
    return LONG + ("UNC" + chemin[1:] if reseau else chemin)


def effacer(chemin, dossier=False):
    """Supprime un fichier, ou un dossier vide. OSError si Windows refuse, ou si un lien se
    trouve sur le chemin."""
    if sys.platform == "win32":
        _effacer_windows(chemin, dossier)
    else:  # essais sous Linux
        infos = os.lstat(chemin)
        if (stat.S_ISLNK(infos.st_mode) or stat.S_ISDIR(infos.st_mode) != dossier
                or os.path.realpath(chemin) != _attendu(chemin)):
            raise Deplace(chemin)
        (os.rmdir if dossier else os.remove)(chemin)


def _effacer_windows(chemin, dossier):
    noyau = ctypes.WinDLL("kernel32", use_last_error=True)
    noyau.CreateFileW.restype = ctypes.c_void_p

    def echec():
        erreur = ctypes.WinError(ctypes.get_last_error())
        erreur.filename = chemin
        return erreur

    attendu = _long(_attendu(chemin))
    # 0x10080 : supprimer et lire les attributs ; 7 : partagé ; 3 : existant ;
    # 0x02200000 : un dossier est accepté, et un lien n'est pas suivi
    acces = ctypes.c_void_p(noyau.CreateFileW(ctypes.c_wchar_p(attendu), 0x10080, 7,
                                              None, 3, 0x02200000, None))
    if acces.value in (None, ctypes.c_void_p(-1).value):
        raise echec()
    try:
        attributs = (ctypes.c_uint32 * 2)()  # attributs, type de lien
        if not noyau.GetFileInformationByHandleEx(acces, 9, attributs, 8):
            raise echec()
        reel = ctypes.create_unicode_buffer(32768)
        if not noyau.GetFinalPathNameByHandleW(acces, reel, len(reel), 0):
            raise echec()
        lien = attributs[0] & LIEN and not en_ligne(attributs[1])
        if (lien or bool(attributs[0] & DOSSIER) != dossier
                or os.path.normcase(reel.value) != os.path.normcase(attendu)):
            raise Deplace(chemin)
        # 4 : à supprimer dès que l'accès est refermé ; refusé pour un dossier non vide
        if not noyau.SetFileInformationByHandle(acces, 4, ctypes.byref(ctypes.c_ubyte(1)), 1):
            raise echec()
    finally:
        noyau.CloseHandle(acces)
