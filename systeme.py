"""Programmes de Windows lancés par l'application, désignés par leur chemin complet.

Appelé par son seul nom, un programme est d'abord cherché par Windows dans le dossier du
.exe (souvent « Téléchargements ») : un faux « ipconfig.exe » posé là s'exécuterait avec
les droits administrateur de l'application."""
import ctypes
import os
import subprocess
import sys


def _dossier(fonction, secours):
    tampon = ctypes.create_unicode_buffer(32768)
    return tampon.value if fonction(tampon, len(tampon)) else secours


def dossier_systeme():
    # demandé à Windows : une variable d'environnement peut être modifiée
    return _dossier(ctypes.windll.kernel32.GetSystemDirectoryW, r"C:\Windows\System32")


def dossier_windows():
    return _dossier(ctypes.windll.kernel32.GetSystemWindowsDirectoryW, r"C:\Windows")


def _winget():
    """Raccourci installé par Windows ; à défaut le PATH, sans le dossier de l'application
    ni le dossier courant. Introuvable : un chemin absent, jamais le nom seul."""
    alias = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps",
                         "winget.exe")
    exclus = {os.path.normcase(os.path.normpath(d))
              for d in (os.path.dirname(sys.executable), os.getcwd())}
    candidats = [alias] + [os.path.join(d, "winget.exe")
                           for d in os.environ.get("PATH", "").split(os.pathsep)
                           if os.path.normcase(os.path.normpath(d)) not in exclus]
    # lexists : le raccourci de Windows ne se « suit » pas comme un fichier ordinaire
    return next((c for c in candidats if os.path.isabs(c) and os.path.lexists(c)),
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
    """La même commande, son programme désigné par son chemin complet."""
    return [outil(arguments[0]), *arguments[1:]]


def explorer(cible):
    """Ouvre une page ou un fichier par l'Explorateur : le programme qui s'ouvre n'hérite
    pas des droits administrateur. Les guillemets sont indispensables : sans eux, une
    adresse contenant « = » ouvre le dossier Documents."""
    subprocess.Popen(f'"{outil("explorer")}" "{cible}"')
