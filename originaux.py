"""Ce que l'application doit retrouver intact, jamais écrasé s'il est abîmé.

L'historique des performances est dans un fichier, en double. Les réglages d'origine (démarrage,
DNS), que l'application remet avec les droits administrateur, sont dans une partie du registre
où seul un administrateur peut écrire : dans un fichier du compte, n'importe quel programme
aurait pu choisir les DNS ou les services « restaurés »."""
import json
import os
from datetime import datetime
try:
    import winreg
except ImportError:  # hors Windows
    winreg = None

import erreurs
import systeme

PROTEGES = r"Software\k1rOuX\MaintenanceTool\Origine"  # dans HKEY_LOCAL_MACHINE


class Abimes(ValueError):
    """Les réglages d'origine ont été enregistrés, mais ne peuvent plus être lus."""


def nom_voisin(chemin, ajout):
    """« dossier\\reglages.json » -> « dossier\\reglages_copie.json »."""
    base, extension = os.path.splitext(chemin)
    return f"{base}_{ajout}{extension}"


def versions(chemin):
    return chemin, nom_voisin(chemin, "copie")


def _conforme(contenu, valide):
    return isinstance(contenu, dict) and all(map(valide, contenu.values()))


def lire(chemin, valide):
    """Contenu du fichier, sinon de sa copie ; {} si rien n'a encore été enregistré.
    valide : dit si une entrée a la forme attendue."""
    abime = False
    for version in versions(chemin):
        try:
            with open(version, encoding="utf-8") as f:
                contenu = json.load(f)
            if _conforme(contenu, valide):
                return contenu
        except FileNotFoundError:
            continue
        except (OSError, ValueError, RecursionError):
            pass
        abime = True
    if abime:
        raise Abimes(chemin)
    return {}


def reprendre(chemin, valide):
    """Comme lire(), avant un nouvel enregistrement : un fichier abîmé est mis de côté."""
    try:
        return lire(chemin, valide)
    except Abimes:
        for version in versions(chemin):
            if os.path.exists(version):
                garde = nom_voisin(version, f"abime_{datetime.now():%Y-%m-%d_%H%M%S}")
                os.replace(version, garde)
                erreurs.noter(f"Réglages d'origine illisibles, fichier gardé : {garde}")
        return {}


def ecrire(chemin, contenu):
    """La copie d'abord. Fichier temporaire puis remplacement : une coupure ne tronque rien."""
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    for version in reversed(versions(chemin)):
        provisoire = version + ".tmp"
        try:
            with open(provisoire, "w", encoding="utf-8") as f:
                json.dump(contenu, f, ensure_ascii=False, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(provisoire, version)
        finally:
            if os.path.exists(provisoire):
                os.remove(provisoire)


# ---------- réglages d'origine, dans le registre protégé ----------

def lire_valeur(nom):
    """Texte enregistré, ou None s'il n'y en a jamais eu. OSError si Windows refuse."""
    if winreg is None:
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, PROTEGES, 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            return str(winreg.QueryValueEx(k, nom)[0])
    except FileNotFoundError:
        return None


def ecrire_valeur(nom, texte):
    if winreg is None:
        raise OSError("registre de Windows absent")
    with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, PROTEGES, 0, winreg.KEY_READ
                            | winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY) as k:
        winreg.SetValueEx(k, nom, 0, winreg.REG_SZ, texte)
        winreg.FlushKey(k)  # sur le disque avant le changement qui suit


def nom_protege(chemin):
    """Une valeur par compte Windows, d'après le dossier du profil : demandé à Windows, car une
    variable modifiée ferait croire à un compte où rien n'a encore été enregistré."""
    return os.path.join(systeme.dossier_local(), os.path.basename(chemin)).lower()


def lire_protege(chemin, valide):
    """Réglages d'origine ; {} si rien n'a encore été enregistré. chemin : fichier où les
    versions précédentes les gardaient, lu seulement si le registre n'a encore rien."""
    try:
        texte = lire_valeur(nom_protege(chemin))
    except OSError as erreur:
        raise Abimes(chemin) from erreur
    if texte is None:
        return lire(chemin, valide)
    try:
        contenu = json.loads(texte)
    except (ValueError, RecursionError):
        contenu = None
    if not _conforme(contenu, valide):
        raise Abimes(chemin)
    return contenu


def ecrire_protege(chemin, contenu):
    ecrire_valeur(nom_protege(chemin), json.dumps(contenu))


def reprendre_protege(chemin, valide):
    """Comme lire_protege(), avant un nouvel enregistrement : ce qui est abîmé est mis de côté."""
    try:
        return lire_protege(chemin, valide)
    except Abimes:
        nom = nom_protege(chemin)
        texte = lire_valeur(nom)
        if texte:
            garde = f"{nom}_abime_{datetime.now():%Y-%m-%d_%H%M%S}"
            ecrire_valeur(garde, texte)
            erreurs.noter(f"Réglages d'origine illisibles, valeur gardée : {garde}")
        reprendre(chemin, valide)  # fichiers abîmés d'une version précédente : de côté aussi
        return {}


def proteger(chemin, valide):
    """Au lancement : reprend une fois pour toutes les réglages d'une version précédente, dont
    les fichiers restent en place. « Rien » est noté aussi : un fichier ajouté ensuite par un
    autre programme ne sera jamais lu."""
    try:
        if lire_valeur(nom_protege(chemin)) is not None:
            return
        try:
            ecrire_protege(chemin, lire(chemin, valide))
        except Abimes:  # le reste, pour que l'application le dise
            ecrire_valeur(nom_protege(chemin), "")
    except OSError as erreur:
        erreurs.noter(f"Réglages d'origine non protégés : {erreur!r}")
