"""Programmes de Windows lancés par l'application, désignés par leur chemin complet.

Appelé par son seul nom, un programme est d'abord cherché par Windows dans le dossier du
.exe (souvent « Téléchargements ») : un faux « ipconfig.exe » posé là s'exécuterait avec
les droits administrateur de l'application."""
import ctypes
import ntpath
import os
import re
import subprocess
import sys

PROGRAMMES = "{905E63B6-C1BF-494E-B29C-65B732D3D21A}"  # C:\Program Files
PROGRAMMES_32 = "{7C5A40EF-A0FB-4BFC-874A-C0F2E0B9FA8E}"
DONNEES_COMMUNES = "{62AB5D82-FDC1-4DC3-A9DD-070D1D495D97}"  # C:\ProgramData
# feraient charger la bibliothèque d'un autre programme par PowerShell ou par Qt
VARIABLES_REFUSEES = re.compile(
    r"(COR|CORECLR|COMPLUS|DOTNET)_.*|QT_QPA_PLATFORM_PLUGIN_PATH|__COMPAT_LAYER", re.I)
# PowerShell cherche ses commandes d'abord dans les Documents de l'utilisateur
MODULES_DE_WINDOWS = "$env:PSModulePath = $PSHOME + '\\Modules'; "
ALIAS = 0x8000001B  # raccourci d'une application du Microsoft Store


def _dossier(fonction, secours):
    if sys.platform != "win32":
        return secours
    tampon = ctypes.create_unicode_buffer(32768)
    trouve = getattr(ctypes.windll.kernel32, fonction)(tampon, len(tampon))
    return tampon.value if trouve else secours


def dossier_systeme():
    # demandé à Windows : une variable d'environnement peut être modifiée
    return _dossier("GetSystemDirectoryW", r"C:\Windows\System32")


def dossier_windows():
    return _dossier("GetSystemWindowsDirectoryW", r"C:\Windows")


def de_windows(chemin):
    """Placé directement dans le dossier de Windows ou dans System32 : y écrire demande les droits
    administrateur, contrairement à certains de leurs sous-dossiers (Temp…)."""
    windows = dossier_windows()
    dossiers = windows, dossier_systeme(), ntpath.join(windows, "SysWOW64")
    return ntpath.dirname(chemin).lower() in [d.lower() for d in dossiers]


def _connu(identifiant):
    """Dossier commun de Windows ; "" s'il n'existe pas."""
    guid, chemin = (ctypes.c_ubyte * 16)(), ctypes.c_wchar_p()
    ole = ctypes.windll.ole32
    ole.CLSIDFromString(ctypes.c_wchar_p(identifiant), guid)
    echec = ctypes.windll.shell32.SHGetKnownFolderPath(guid, 0, None, ctypes.byref(chemin))
    texte = "" if echec else chemin.value or ""
    ole.CoTaskMemFree(chemin)
    return texte


def dossiers_programmes():
    """« Program Files » : y écrire demande les droits administrateur."""
    return [d for d in map(_connu, (PROGRAMMES, PROGRAMMES_32)) if d]


def dossier_local():
    """« AppData\\Local » du compte. Demandé à Windows, qui protège l'emplacement du profil,
    contrairement à la variable LOCALAPPDATA."""
    if sys.platform != "win32":
        return os.environ.get("LOCALAPPDATA", "")
    jeton = ctypes.c_void_p()
    tampon, taille = ctypes.create_unicode_buffer(32768), ctypes.c_uint32(32768)
    noyau = ctypes.windll.kernel32
    noyau.GetCurrentProcess.restype = ctypes.c_void_p
    if not ctypes.windll.advapi32.OpenProcessToken(
            ctypes.c_void_p(noyau.GetCurrentProcess()), 8, ctypes.byref(jeton)):  # 8 : lecture
        return ""
    try:
        trouve = ctypes.windll.userenv.GetUserProfileDirectoryW(jeton, tampon, ctypes.byref(taille))
    finally:
        noyau.CloseHandle(jeton)
    return os.path.join(tampon.value, "AppData", "Local") if trouve else ""


def animations():
    """Réglage « Effets d'animation » de Windows ; faux s'il est illisible."""
    if sys.platform != "win32":
        return True
    actif = ctypes.c_int()
    lu = ctypes.windll.user32.SystemParametersInfoW(  # SPI_GETCLIENTAREAANIMATION
        0x1042, 0, ctypes.byref(actif), 0)
    return bool(lu and actif.value)


def fiabiliser_environnement():
    """Un programme sans droits administrateur peut modifier les variables du compte ;
    l'application et les outils qu'elle lance en hériteraient avec ces droits."""
    if sys.platform != "win32":
        return
    for nom in [n for n in os.environ if VARIABLES_REFUSEES.fullmatch(n)]:
        del os.environ[nom]
    windows, programmes = dossier_windows(), _connu(PROGRAMMES)
    sures = {"SystemRoot": windows, "windir": windows, "SystemDrive": windows[:2],
             "ComSpec": os.path.join(dossier_systeme(), "cmd.exe"),
             "ProgramFiles": programmes, "ProgramW6432": programmes,
             "ProgramFiles(x86)": _connu(PROGRAMMES_32), "ProgramData": _connu(DONNEES_COMMUNES)}
    os.environ.update({nom: valeur for nom, valeur in sures.items() if valeur})


def _cible_alias(chemin):
    """Programme désigné par un raccourci d'application du Store ; "" pour tout autre fichier."""
    noyau = ctypes.windll.kernel32
    noyau.CreateFileW.restype = ctypes.c_void_p
    # 7 : partagé ; 3 : existant ; 0x02200000 : le raccourci lui-même, sans le suivre
    acces = ctypes.c_void_p(noyau.CreateFileW(ctypes.c_wchar_p(chemin), 0, 7, None, 3,
                                              0x02200000, None))
    if acces.value in (None, ctypes.c_void_p(-1).value):
        return ""
    tampon, lus = ctypes.create_string_buffer(16384), ctypes.c_uint32()
    try:
        # 0x900A8 : lire la redirection
        if not noyau.DeviceIoControl(acces, 0x900A8, None, 0, tampon, len(tampon),
                                     ctypes.byref(lus), None):
            return ""
    finally:
        noyau.CloseHandle(acces)
    return lire_alias(tampon.raw[:lus.value])


def lire_alias(donnees):
    """Type (4 octets), longueur (2), réservé (2), version (4), puis des textes terminés par
    un zéro : paquet, application, programme."""
    if len(donnees) < 12 or int.from_bytes(donnees[:4], "little") != ALIAS:
        return ""
    textes = donnees[12:].decode("utf-16-le", "replace").split("\0")
    return textes[2] if len(textes) > 2 else ""


def _est_winget(chemin):
    """Le compte peut écrire dans le dossier des raccourcis et dans ceux de son PATH : un faux
    winget.exe y serait lancé en administrateur. Seuls comptent un raccourci vers le vrai
    winget, ou un fichier placé dans « Program Files »."""
    programmes = [os.path.normpath(d).lower() + os.sep for d in dossiers_programmes()]
    cible = _cible_alias(chemin).lower()
    if cible:
        dossier, nom = os.path.split(os.path.normpath(cible))
        parent, paquet = os.path.split(dossier)
        return (nom == "winget.exe" and paquet.startswith("microsoft.desktopappinstaller_")
                and paquet.endswith("__8wekyb3d8bbwe")  # signature de Microsoft
                and parent in [p + "windowsapps" for p in programmes])
    return (os.path.isfile(chemin)
            and os.path.realpath(chemin).lower().startswith(tuple(programmes)))


def _winget():
    """Raccourci installé par Windows, à défaut le PATH. Introuvable : un chemin absent,
    jamais le nom seul."""
    alias = os.path.join("Microsoft", "WindowsApps")
    dossiers = [os.path.join(d, alias) for d in (dossier_local(), os.environ.get("LOCALAPPDATA"))
                if d] + os.environ.get("PATH", "").split(os.pathsep)
    candidats = [os.path.join(d, "winget.exe") for d in dossiers if os.path.isabs(d)]
    return next((c for c in candidats if os.path.lexists(c) and _est_winget(c)),
                os.path.join(dossier_systeme(), "winget.exe"))


def outil(nom):
    """« ipconfig » ou « sc.exe » -> chemin complet du programme de Windows."""
    if sys.platform != "win32":
        return nom
    base = nom.lower()
    if base.endswith(".exe"):
        base = base[:-4]
    if base == "explorer":
        return os.path.join(dossier_windows(), "explorer.exe")
    if base == "winget":
        return _winget()
    if base == "powershell":
        return os.path.join(dossier_systeme(), "WindowsPowerShell", "v1.0", "powershell.exe")
    return os.path.join(dossier_systeme(), base + ".exe")


def commande(arguments):
    """La même commande, son programme désigné par son chemin complet. PowerShell, dont le
    script est le dernier argument, n'utilise que les modules de Windows."""
    programme, *suite = arguments
    if programme == "powershell":
        suite[-1] = MODULES_DE_WINDOWS + suite[-1]
    return [outil(programme), *suite]


def explorer(cible):
    """Ouvre une page ou un fichier par l'Explorateur : le programme qui s'ouvre n'hérite
    pas des droits administrateur. Les guillemets sont indispensables : sans eux, une
    adresse contenant « = » ouvre le dossier Documents."""
    subprocess.Popen(f'"{outil("explorer")}" "{cible}"')
