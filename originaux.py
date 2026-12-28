"""Réglages d'origine (démarrage, DNS) : enregistrés en double, jamais écrasés s'ils sont abîmés."""
import json
import os
from datetime import datetime

import erreurs


class Abimes(ValueError):
    """Ni le fichier ni sa copie ne sont lisibles : les réglages d'origine sont inconnus."""


def nom_voisin(chemin, ajout):
    """« dossier\\reglages.json » -> « dossier\\reglages_copie.json »."""
    base, extension = os.path.splitext(chemin)
    return f"{base}_{ajout}{extension}"


def versions(chemin):
    return chemin, nom_voisin(chemin, "copie")


def lire(chemin, valide):
    """Contenu du fichier, sinon de sa copie ; {} si rien n'a encore été enregistré.
    valide : dit si une entrée a la forme attendue."""
    abime = False
    for version in versions(chemin):
        try:
            with open(version, encoding="utf-8") as f:
                contenu = json.load(f)
            if isinstance(contenu, dict) and all(map(valide, contenu.values())):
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
