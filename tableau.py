"""Tableau de bord compact : état résumé par quatre pastilles (logique sans interface)."""
import re

import gravite
from langues import nombre, par_phrases, t

# ordre d'affichage, de gauche à droite (clés des opérations lancées au clic)
CASES = ("disks", "space", "events", "drivers")
TITRES = {"disks": "past_disques", "space": "past_libre",
          "events": "past_erreurs", "drivers": "past_pilotes"}
# actions sans tuile : leur résultat s'affiche sur celle de l'analyse d'origine
TUILES = {"purge": "clean", "upgrade": "updates", "netfix": "net", "netreset": "net",
          "dnschange": "net"}
SAIN = 0  # vert ; l'absence d'état (None) reste grise : rien n'est supposé


def niveau_espace(pct_libre):
    if pct_libre < 5:
        return gravite.CRITIQUE
    return gravite.SURVEILLER if pct_libre < 15 else SAIN


def role_couleur(etat):
    """Rôle de couleur du journal ; None pour une case non vérifiée."""
    if etat is None:
        return None
    return {SAIN: "ok", gravite.INFO: "info", gravite.SURVEILLER: "alerte",
            gravite.CRITIQUE: "erreur"}[etat[0]]


def icone(succes, etat):
    """Pictogramme d'un résultat ; succes vaut None si le résultat est à nuancer."""
    if succes is None and etat and etat[0] == gravite.INFO:
        return gravite.ICONES[gravite.INFO]  # rien que des informations
    return {True: "✅", None: "⚠️", False: "❌"}[succes]


# lignes colorées, sans gras : l'analyse de l'espace disque qui rassure (rien n'a été
# supprimé), et le conseil sous une erreur de disque, à la couleur de son niveau
CONSEILS = {"space_resume": "ok",
            "disque_conseil_absent": "info", "disque_conseil_surveiller": "alerte",
            "disque_conseil_materiel": "alerte", "disque_conseil_secteur": "erreur",
            "disque_conseil_fichiers": "erreur"}
# résultat d'un changement de DNS, écrit phrase par phrase
RESULTATS = {"dns_change_ok": "ok", "dns_restaures": "ok", "dns_echec": "alerte",
             "dns_echec_total": "erreur", "dns_restaurer_ko": "erreur"}


def role_conseil(langue, ligne):
    """Rôle d'une ligne de conseil du journal (sans gras), ou chaîne vide."""
    for cle, role in CONSEILS.items():
        if ligne.strip() == t(langue, cle):
            return "conseil_" + role
    for cle, role in RESULTATS.items():
        for phrase in par_phrases(t(langue, cle, nom="{nom}")).split("\n"):
            if re.fullmatch(re.escape(phrase).replace(re.escape("{nom}"), ".+"), ligne.strip()):
                return "conseil_" + role
    return ""


def duree_lisible(langue, secondes):
    if secondes < 59.95:  # 59,96 s s'écrirait « 60,0 s »
        return t(langue, "fin_secondes", s=nombre(langue, secondes))
    minutes, secondes = divmod(round(secondes), 60)
    return t(langue, "fin_minutes", m=minutes, s=secondes)


def phrase_fin(langue, complete, points, secondes=None):
    """Conclusion de la maintenance ; points : nombre d'étapes à regarder."""
    if not complete:
        phrase = "🔵 " + t(langue, "fin_arret")
    elif points:
        phrase = "⚠️ " + t(langue, "fin_point" if points == 1 else "fin_points", n=points)
    else:
        phrase = "✅ " + t(langue, "fin_ok")
    return phrase if secondes is None else f"{phrase} ({duree_lisible(langue, secondes)})"


def bilan_maintenance(langue, points, faites, total, lus, secondes):
    """Bilan du journal ; points : (icône, étape) à regarder, lus : étapes sautées."""
    lignes = [phrase_fin(langue, faites == total, len(points)), *(f"{i} {nom}" for i, nom in points),
              t(langue, "fin_etapes", n=faites, total=total)]
    if lus:
        virgule = {"zh": "、", "ja": "、", "ar": "، "}.get(langue, ", ")
        lignes.append(t(langue, "fin_lus", noms=virgule.join(lus)))
    return "\n".join([*lignes, t(langue, "fin_duree", d=duree_lisible(langue, secondes))])


def valeur(langue, etat):
    """etat : (niveau, nombre de problèmes) ou None."""
    if etat is None:
        return t(langue, "past_non")
    niveau, n = etat
    if niveau == gravite.INFO:
        return t(langue, "past_info", n=n)
    return t(langue, "past_verifier", n=n) if niveau else t(langue, "past_ok")
