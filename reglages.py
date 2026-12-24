"""Export et import des réglages : seules les valeurs connues et bien formées sont reprises."""
import json
import re

from perso import CHAMPS

APPLICATION = "k1rOuX Maintenance Tool"
OUI_NON = r"oui|non"


def regles(themes, etapes, groupes):
    """{clé : expression que la valeur doit respecter en entier}

    Volontairement absents : la langue et l'accord pour contacter GitHub (propres
    à chaque PC), l'historique des opérations et la géométrie de la fenêtre."""
    def parmi(noms):
        return "|".join(re.escape(n) for n in noms)

    resultat = {"theme": parmi(themes),
                "notifications": OUI_NON, "analyse_demarrage": OUI_NON,
                "taille_journal": r"[89]|1\d|2[0-4]",
                "maj_exclues": r"[\w.+\-{}|… \\]{0,4000}"}
    resultat.update({f"etape/{c}": OUI_NON for c in etapes})
    resultat.update({f"replie/{g}": OUI_NON for g in groupes})
    resultat.update({f"perso/{c}": r"#[0-9a-fA-F]{6}" for c in CHAMPS})
    return resultat


def exporter(preferences, regles_):
    valeurs = {cle: str(preferences.value(cle)) for cle in regles_ if preferences.contains(cle)}
    return json.dumps({"application": APPLICATION, "reglages": valeurs},
                      ensure_ascii=False, indent=1)


def lire(texte, regles_):
    """Valeurs acceptées ; ValueError si ce n'est pas un fichier de réglages."""
    donnees = json.loads(texte)
    if not isinstance(donnees, dict) or donnees.get("application") != APPLICATION \
            or not isinstance(donnees.get("reglages"), dict):
        raise ValueError("fichier de réglages non reconnu")
    valeurs = {cle: valeur for cle, valeur in donnees["reglages"].items()
               if cle in regles_ and isinstance(valeur, str)
               and re.fullmatch(regles_[cle], valeur)}
    if not valeurs:
        raise ValueError("aucun réglage utilisable")
    return valeurs
