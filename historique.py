"""Historique des mesures de performances : enregistrement et comparaison (logique sans interface).

Les mesures faites avec l'application y rejoignent celles que Windows a gardées de son côté.
Tout reste sur le PC, dans un fichier enregistré en double."""
import math
import os
from datetime import datetime
from statistics import median

import erreurs
import originaux
import performances
from langues import entier, lisible, t
from tableau import SAIN, niveau_espace

FICHIER = os.path.join(erreurs.DOSSIER, "historique_performances.json")
EFFACE = "efface"  # au lieu d'une mesure : tout ce qui précède cette date reste caché
SERIES = ("cpu", "ram", "seq", "alea")
# matériel dont dépend chaque vitesse : s'il change, la comparaison repart de zéro
DEPEND = {"cpu": {"cpu"}, "ram": {"cpu", "ram"}, "seq": {"disque"}, "alea": {"disque"}}
JOURS = 3  # jours de mesure qui servent de référence
ENTIERS = {"libre": (0, 100), "temp": (1, 119), "limite": (1, 119), "usure": (0, 255)}
MODES = {None, "normal", "economie", "elevees"}


# ---------- enregistrement ----------

def valide(entree):
    """Forme attendue d'une entrée du fichier : une mesure, ou la date du dernier effacement."""
    try:
        if datetime.fromisoformat(entree["date"]).tzinfo:
            return False
        if set(entree) == {"date"}:
            return True
        materiel = entree["materiel"]
        return (all(math.isfinite(entree[c]) and entree[c] > 0 for c in SERIES)
                and entree["source"] in ("app", "windows")
                and entree.get("mode") in MODES
                and all(entree.get(c) is None or mini <= int(entree[c]) <= maxi
                        for c, (mini, maxi) in ENTIERS.items())
                and all(isinstance(materiel[c], (str, type(None))) for c in ("cpu", "disque"))
                and isinstance(materiel["ram"], (int, type(None))))
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def mesure(date, debits, materiel, source="windows", **details):
    """Une entrée du fichier ; details : libre, temp, limite, usure et mode, quand ils sont connus."""
    return {"date": datetime.fromtimestamp(date).isoformat(timespec="seconds"),
            **{c: debits[c] for c in SERIES}, "materiel": materiel, "source": source,
            **{c: v for c, v in details.items() if v is not None}}


def quand(entree):
    return datetime.fromisoformat(entree["date"])


def recuperer(contenu):
    """{fichier: mesure} des résultats de Windows qui ne sont pas encore dans l'historique."""
    nouvelles = {}
    for date, chemin in performances.resultats(performances.dossier()):
        nom = os.path.basename(chemin)
        if nom in contenu:
            continue
        if EFFACE in contenu and datetime.fromtimestamp(date) <= quand(contenu[EFFACE]):
            continue
        resultat = performances.lire(chemin)
        if resultat:
            nouvelles[nom] = mesure(date, *resultat[1:])
    return nouvelles


def charger():
    """Toutes les mesures, de la plus ancienne à la plus récente. N'échoue jamais : un
    enregistrement impossible est noté, et les mesures sont affichées quand même."""
    contenu = {}
    try:
        contenu = originaux.reprendre(FICHIER, valide)
        nouvelles = recuperer(contenu)
        contenu.update(nouvelles)
        if nouvelles:
            originaux.ecrire(FICHIER, contenu)
    except OSError as e:
        erreurs.noter(f"Historique des performances : {e!r}")
        contenu.update(recuperer(contenu))
    return trier(contenu)


def trier(contenu):
    """De la plus ancienne à la plus récente. Windows recopie parfois un résultat dans un nouveau
    fichier, sans rien mesurer : les quatre vitesses sont alors identiques jusqu'aux décimales,
    ce que deux vraies mesures ne donnent pas. Seul le premier est montré."""
    gardees, vues = [], set()
    for e in sorted((e for cle, e in contenu.items() if cle != EFFACE), key=quand):
        vitesses = tuple(e[c] for c in SERIES)
        if e["source"] == "app" or vitesses not in vues:
            gardees.append(e)
        vues.add(vitesses)
    return gardees


def ajouter(chemin, entree):
    """Ajoute une mesure faite avec l'application, sous le nom du résultat gardé par Windows :
    il ne sera donc pas repris une seconde fois. OSError si l'enregistrement est impossible."""
    contenu = originaux.reprendre(FICHIER, valide)
    contenu.update(recuperer(contenu))
    contenu[os.path.basename(chemin)] = entree
    originaux.ecrire(FICHIER, contenu)


def effacer():
    """Vide l'historique. Les fichiers de Windows restent en place, mais ne reviennent pas."""
    originaux.ecrire(FICHIER, {EFFACE: {"date": datetime.now().isoformat(timespec="seconds")}})


# ---------- comparaison ----------

class Point:
    """Un jour de mesure : la valeur médiane si la mesure a été faite plusieurs fois."""

    def __init__(self, mesures, comptees, changes):
        self.mesures = mesures
        self.comptees = [m for m in mesures if id(m) in comptees]
        self.a_part = not self.comptees  # mesuré en économie d'énergie seulement
        self.changes = changes           # matériel remplacé depuis le point précédent
        self.valeurs = {c: median(m[c] for m in self.comptees or mesures) for c in SERIES}
        self.date = quand(mesures[-1])
        self.windows = all(m["source"] == "windows" for m in mesures)

    def detail(self, cle):
        """Dernière valeur connue ce jour-là (température : la plus haute), sinon None."""
        connues = [m[cle] for m in self.comptees or self.mesures if m.get(cle) is not None]
        return (max(connues) if cle == "temp" else connues[-1]) if connues else None

    def materiel(self, cle):
        return self.mesures[-1]["materiel"][cle]


class Serie:
    """Une vitesse au fil du temps. Une nouvelle référence commence quand le matériel change."""

    def __init__(self, cle, points):
        self.cle = cle
        self.ruptures = [i for i, p in enumerate(points) if i and p.changes & DEPEND[cle]]
        bornes = [0, *self.ruptures, len(points)]
        self.periodes = [(debut, fin, self._reference(points[debut:fin]))
                         for debut, fin in zip(bornes, bornes[1:])]
        self.ecarts = [None] * len(points)  # en %, par rapport à la référence de l'époque
        self.basses = [False] * len(points)
        for debut, fin, reference in self.periodes:
            for i in range(debut, fin):
                if reference and not points[i].a_part:
                    self.ecarts[i] = round(100 * points[i].valeurs[cle] / reference - 100)
                    self.basses[i] = self._basse(points[i].valeurs[cle], reference)
        debut, _, self.reference = self.periodes[-1]
        self.depuis = points[debut].date
        self.etat, self.ecart = None, None  # None : pas encore de référence
        comptes = [i for i in range(debut, len(points)) if not points[i].a_part]
        self.jours = len(comptes)
        if self.reference:
            recentes = [m[cle] for i in comptes for m in points[i].comptees][-2:]
            bas = [self._basse(v, self.reference) for v in recentes]
            self.ecart = self.ecarts[comptes[-1]]
            # une seule mesure basse ne prouve rien : un logiciel ouvert suffit à la fausser
            if self.basses[comptes[-1]] and all(bas) and len(bas) == 2:
                self.etat = "baisse"
            elif self.basses[comptes[-1]] or bas[-1]:
                self.etat = "a_confirmer"
            else:
                self.etat = "stable"

    def _reference(self, points):
        jours = [p.valeurs[self.cle] for p in points if not p.a_part][:JOURS]
        return median(jours) if len(jours) == JOURS else None

    @staticmethod
    def _basse(valeur, reference):
        return valeur < reference * (100 - performances.SEUIL) / 100


class Analyse:
    """Points à tracer, un par jour, et comparaison de chaque vitesse à sa référence."""

    def __init__(self, mesures):
        self.mesures = mesures
        # en économie d'énergie, le PC est ralenti exprès : ce n'est pas une baisse
        normales = [m for m in mesures if m.get("mode") != "economie"]
        self.comptees = normales or mesures
        self.retenues = {id(m) for m in self.comptees}
        self.points = self._points()
        self.series = {c: Serie(c, self.points) for c in SERIES} if self.points else {}

    def _points(self):
        groupes, connu, ouvert = [], {}, None
        for m in self.mesures:
            changes = {c for c, v in m["materiel"].items()
                       if v is not None and connu.get(c, v) != v}
            connu.update({c: v for c, v in m["materiel"].items() if v is not None})
            jour = quand(m).date()
            if jour != ouvert or changes:
                groupes.append(([], changes))
                ouvert = jour
            groupes[-1][0].append(m)
        return [Point(ensemble, self.retenues, changes) for ensemble, changes in groupes]

    @property
    def derniere_a_part(self):
        return bool(self.mesures) and id(self.mesures[-1]) not in self.retenues

    def dans_l_etat(self, etat):
        """Vitesses dans cet état, la plus en baisse d'abord."""
        return sorted((c for c, s in self.series.items() if s.etat == etat),
                      key=lambda c: self.series[c].ecart)

    def precedente(self):
        """(mesure, vitesses comparables) avant la dernière ; None s'il n'y en a pas."""
        comptees = [m for m in self.comptees if m is not self.mesures[-1]]
        if not comptees or self.derniere_a_part:
            return None
        avant, apres = comptees[-1]["materiel"], self.mesures[-1]["materiel"]
        changes = {c for c in avant if avant[c] and apres[c] and avant[c] != apres[c]}
        return comptees[-1], [c for c in SERIES if not changes & DEPEND[c]]


# ---------- textes ----------

def pourcent(langue, valeur, signe=False):
    espace = "\u00a0" if langue in ("fr", "de", "ru", "es") else ""
    debut = ("−" if valeur < 0 else "+" if valeur > 0 else "") if signe else ""
    return lisible(langue, f"{debut}{abs(valeur)}{espace}%")


def debit(langue, valeur):
    return lisible(langue, t(langue, "perf_debit", v=entier(langue, valeur)))


def date(langue, moment, heure=False):
    return lisible(langue, f"{moment:%d/%m/%Y %H:%M}" if heure else f"{moment:%d/%m/%Y}")


def conseils(langue, analyse, cle):
    """Que faire quand une baisse est confirmée."""
    if cle not in ("seq", "alea"):
        return ["💡 " + t(langue, "hist_conseil_" + cle, memoire=t(langue, "op_memory"))]
    libre = analyse.mesures[-1].get("libre")
    disques = t(langue, "op_disks")
    if libre is None or niveau_espace(libre) == SAIN:
        return ["💡 " + t(langue, "hist_conseil_disque", disques=disques)]
    return [t(langue, "hist_espace", p=pourcent(langue, libre)),
            "💡 " + t(langue, "hist_conseil_espace", nettoyage=t(langue, "op_clean"),
                      disques=disques)]


def conclusion(langue, analyse):
    """(rôle de couleur, phrase, lignes de conseil) : ce que l'historique veut dire."""
    if not analyse.mesures:
        return "", t(langue, "hist_vide"), [t(langue, "hist_vide_conseil")]
    if analyse.derniere_a_part:
        return "info", "🔵 " + t(langue, "hist_eco"), ["💡 " + t(langue, "hist_eco_conseil")]
    baisses = analyse.dans_l_etat("baisse")
    if baisses:
        cle = baisses[0]
        recul = pourcent(langue, -analyse.series[cle].ecart)
        return ("alerte", "🟠 " + t(langue, "hist_baisse_" + cle, p=recul),
                conseils(langue, analyse, cle))
    if analyse.dans_l_etat("a_confirmer"):
        return "info", "🔵 " + t(langue, "hist_a_confirmer"), ["💡 " + t(langue, "perf_conseil")]
    changement = lignes_changement(langue, analyse)
    if not analyse.dans_l_etat("stable"):
        jours = min(s.jours for s in analyse.series.values())
        titre = (t(langue, "hist_premiere") if len(analyse.mesures) == 1
                 else t(langue, "hist_jours", n=jours, total=JOURS))
        return ("info", "🔵 " + titre,
                changement + [t(langue, "hist_jours_conseil", total=JOURS)])
    # après un changement de matériel, seulement depuis celui-ci
    depuis = max(s.depuis for s in analyse.series.values() if s.reference)
    return ("ok", "✅ " + t(langue, "hist_stable_depuis", date=date(langue, depuis)),
            changement or [t(langue, "hist_stable_detail")])


def lignes_changement(langue, analyse):
    """Rappel du dernier changement de matériel, qui remet une référence à zéro."""
    for point in reversed(analyse.points):
        if point.changes:
            noms = ", ".join(t(langue, NOMS_MATERIEL[c]) for c in NOMS_MATERIEL
                             if c in point.changes)
            return [t(langue, "hist_change", nom=noms, date=date(langue, point.date))]
    return []


NOMS_MATERIEL = {"cpu": "perf_cpu", "ram": "perf_ram", "disque": "perf_disque"}
NOMS = {"cpu": "perf_n_cpu", "ram": "perf_ram", "seq": "perf_n_seq", "alea": "perf_n_alea"}


def comparaison(langue, analyse):
    """(rôle, lignes du journal) pour la mesure qui vient d'être faite."""
    role, titre, suite = conclusion(langue, analyse)
    if len(analyse.mesures) == 1:
        return "ok", [t(langue, "perf_premiere")]
    if analyse.derniere_a_part:
        return role, [titre] + suite

    def ligne(icone, debut, reculs):
        noms = ", ".join(f"{t(langue, NOMS[c])} {pourcent(langue, -p, signe=True)}"
                         for c, p in reculs.items())
        return f"{icone} {debut} {noms}"

    lignes, actuelle, reculs, precedente = [], analyse.mesures[-1], {}, analyse.precedente()
    if precedente and precedente[1]:
        avant, communes = precedente
        jour = date(langue, quand(avant), heure=True)
        reculs = performances.baisses({c: avant[c] for c in communes}, actuelle)
        lignes.append(ligne("🔵", t(langue, "perf_baisse", date=jour), reculs) if reculs
                      else "✅ " + t(langue, "perf_stable", date=jour))
    references = {c: s.reference for c, s in analyse.series.items() if s.reference}
    sous_reference = performances.baisses(references, actuelle)
    if sous_reference:
        lignes.append(ligne("🟠" if role == "alerte" else "🔵",
                            t(langue, "perf_ref_baisse"), sous_reference))
    elif references:
        lignes.append("✅ " + t(langue, "perf_ref_stable"))
    else:
        lignes.append(titre)
    if role == "alerte":
        return role, lignes + suite
    if reculs or sous_reference:
        return "info", lignes + ["💡 " + t(langue, "perf_conseil")]
    return "ok", lignes
