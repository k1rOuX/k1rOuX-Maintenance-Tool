"""Fenêtre « À propos », rapport HTML et maintenance mensuelle planifiée."""
import ctypes
import os
import re
import subprocess
import sys
from datetime import datetime
from html import escape
from urllib.parse import urljoin

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QLayout, QMessageBox,
                             QPushButton, QTextBrowser, QVBoxLayout)

import affichage
import erreurs
import maj
import systeme
import tableau
from core import CoreMaintenance, est_admin
from demarrage import montrer_dans_explorateur, powershell
from langues import t
from questions import oui_non
from version import AUTEUR, VERSION

TACHE = "k1rOuX Maintenance mensuelle"
CLES_AUTO = {"clean_temp": "clean", "run_chkdsk": "chkdsk"}  # sans risque et sans confirmation
VERROU = "Global\\k1rOuX.MaintenanceTool"  # tenu par la fenêtre tant qu'elle est ouverte
SANS_FENETRE = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ---------- À propos ----------

def tableaux_en_listes(texte):
    """L'afficheur de Qt gère mal les tableaux Markdown : chaque ligne devient une puce."""
    lignes, bloc = [], []
    for ligne in texte.splitlines() + [""]:
        if ligne.strip().startswith("|"):
            bloc.append([c.strip() for c in ligne.strip().strip("|").split("|")])
            continue
        if bloc:
            # on retire l'en-tête et la ligne de séparation (|---|---|)
            if len(bloc) > 1 and all(c and set(c) <= set("-:") for c in bloc[1]):
                bloc = bloc[2:]
            lignes.append("")
            lignes += [f"- **{c[0]}** : {' — '.join(c[1:])}" for c in bloc]
            lignes.append("")
            bloc = []
        lignes.append(ligne)
    return "\n".join(lignes)


def sans_captures(texte):
    """Les images ne sont pas dans le .exe : on retire les badges, l'animation, la galerie, et le
    centrage de l'en-tête, que Qt ne sait pas lire."""
    texte = re.sub(r"(?m)^(\[?!\[|</?div\b).*\n?", "", texte)
    return re.sub(r"(?ms)^#+ (Screenshots|Captures d'écran)[ \t]*\n.*?(?=^#|\Z)", "", texte)


def adresse_lien(lien):
    """Adresse web à ouvrir, les liens relatifs visant le dépôt ; None sinon."""
    adresse = urljoin(maj.PAGE + "/blob/main/", lien)
    return adresse if re.fullmatch(r"https://[\w./%#?=&+-]+", adresse) else None


def suivre_lien(url):
    adresse = adresse_lien(url.toString())
    if adresse:  # l'application est en administrateur : rien d'autre qu'une page web
        maj.ouvrir(adresse)


def fenetre_texte(parent, langue, titre, texte="", markdown=False, actions=()):
    """Texte à lire, avec « Fermer » à droite ; actions : (clé du texte, fonction) des boutons
    de gauche. Rend la fenêtre, sa zone de texte et ces boutons."""
    dialogue = QDialog(parent)
    dialogue.setWindowTitle(titre)
    affichage.dimensionner(dialogue, 800, 600)
    disposition = QVBoxLayout(dialogue)
    zone = QTextBrowser()
    affichage.defiler_au_doigt(zone)
    zone.setOpenLinks(False)  # sinon Qt cherche la page dans la fenêtre
    zone.anchorClicked.connect(suivre_lien)
    if markdown and hasattr(zone, "setMarkdown"):  # Qt 5.14 ou plus
        zone.setMarkdown(tableaux_en_listes(sans_captures(texte)))
    else:
        zone.setPlainText(texte)
    disposition.addWidget(zone)
    bas, boutons = QHBoxLayout(), []
    for cle, action in (*actions, ("fermer", dialogue.accept)):
        if cle == "fermer":
            bas.addStretch()
        bouton = QPushButton(t(langue, cle))
        bouton.setAutoDefault(False)
        bouton.clicked.connect(action)
        bas.addWidget(bouton)
        boutons.append(bouton)
    boutons[-1].setObjectName("principal")
    boutons[-1].setDefault(True)  # Entrée ferme la fenêtre, sans rien faire d'autre
    disposition.addLayout(bas)
    return dialogue, zone, boutons[:-1]


def montrer_erreurs(parent, langue):
    """Journal d'erreurs : « Effacer » supprime ses fichiers, après une question."""
    def afficher():
        fichiers = erreurs.journaux()
        zone.setPlainText(lire(fichiers[0]) if fichiers else t(langue, "aucune_erreur"))
        vider.setEnabled(bool(fichiers))
        dossier.setEnabled(os.path.isdir(erreurs.DOSSIER))

    def effacer():
        titre = t(langue, "ouvrir_erreurs")
        if not oui_non(dialogue, titre, t(langue, "confirmer_erreurs"), langue,
                       detail=t(langue, "confirmer_erreurs_detail")):
            return
        try:
            erreurs.effacer()
        except OSError as e:
            QMessageBox.warning(dialogue, titre, "\n".join(
                [t(langue, "operation_non")] + erreurs.suite(langue, e)))
        afficher()

    def ouvrir_dossier():
        """Le fichier est sélectionné : le dossier contient aussi les réglages d'origine."""
        if os.path.isdir(erreurs.DOSSIER):  # sinon l'Explorateur ouvrirait Documents
            montrer_dans_explorateur((erreurs.journaux() or [erreurs.DOSSIER])[0])

    dialogue, zone, (vider, dossier) = fenetre_texte(
        parent, langue, erreurs.FICHIER,
        actions=(("effacer", effacer), ("ouvrir_dossier", ouvrir_dossier)))
    afficher()
    dialogue.exec_()


def lire(chemin):
    with open(chemin, encoding="utf-8", errors="replace") as f:
        return f.read()


def a_propos(parent, langue, ressource):
    dialogue = QDialog(parent)
    dialogue.setWindowTitle(t(langue, "apropos"))
    dialogue.setWindowFlags(dialogue.windowFlags() & ~Qt.WindowContextHelpButtonHint)
    disposition = QVBoxLayout(dialogue)
    disposition.setContentsMargins(28, 22, 28, 18)
    disposition.setSpacing(6)
    disposition.setSizeConstraint(QLayout.SetFixedSize)  # ajustée au contenu

    def centre(texte="", nom="", style=""):
        label = QLabel(texte)
        label.setAlignment(Qt.AlignCenter)
        label.setObjectName(nom)  # « discret » : couleur secondaire du thème
        label.setStyleSheet(style)
        disposition.addWidget(label)
        return label

    logo = centre()
    logo.setPixmap(QIcon(ressource("icone.ico")).pixmap(128, 128))
    disposition.addSpacing(6)
    centre("k1rOuX Maintenance Tool", style="font-size:17pt; font-weight:bold;")
    centre(f"Version {VERSION}", "discret", "font-size:10pt;")
    disposition.addSpacing(8)
    centre(t(langue, "apropos_desc"), style="font-size:10pt;")
    disposition.addSpacing(10)
    trait = QFrame()
    trait.setFixedHeight(1)
    trait.setStyleSheet("background: rgba(128, 128, 128, 90);")
    disposition.addWidget(trait)
    disposition.addSpacing(6)
    centre(f"© 2026 {AUTEUR}  •  GNU GPL v3", "discret", "font-size:9pt;")
    disposition.addSpacing(10)

    en_ligne = QHBoxLayout()
    page, chercher = (QPushButton(t(langue, c)) for c in ("page_github", "chercher_maj"))
    for bouton in (page, chercher):
        bouton.setAutoDefault(False)
        en_ligne.addWidget(bouton)
    disposition.addLayout(en_ligne)

    def proposer(version):
        chercher.setEnabled(True)
        if not dialogue.isVisible():
            return  # fenêtre refermée entre-temps : rien ne surgit après coup
        titre = dialogue.windowTitle()
        if not version:
            QMessageBox.warning(dialogue, titre, t(langue, "maj_erreur"))
        elif not maj.plus_recente(version):
            QMessageBox.information(dialogue, titre, t(langue, "maj_ajour", v=VERSION))
        elif oui_non(dialogue, titre, t(langue, "maj_ouvrir", v=version), langue,
                     defaut_oui=True):
            maj.ouvrir(maj.PAGE_TELECHARGEMENT)

    verification = maj.Verification(dialogue)
    verification.resultat.connect(proposer)

    def lancer_recherche():
        chercher.setEnabled(False)
        verification.lancer()

    page.clicked.connect(lambda: maj.ouvrir(maj.PAGE))
    chercher.clicked.connect(lancer_recherche)
    ligne = QHBoxLayout()

    def montrer_texte(titre, texte, markdown=False):
        fenetre_texte(dialogue, langue, titre, texte, markdown)[0].exec_()

    def readme():
        noms = ["README_FR.md", "README.md"]
        if langue != "fr":  # anglais pour toutes les autres langues
            noms.reverse()
        # fichiers inclus dans le .exe d'abord, puis posés à côté de lui
        chemins = [f(n) for n in noms
                   for f in (ressource, lambda n: os.path.join(os.path.dirname(sys.executable), n))]
        chemin = next((c for c in chemins if os.path.isfile(c)), None)
        try:
            if chemin:
                montrer_texte(os.path.basename(chemin), lire(chemin), markdown=True)
            else:  # ne jamais rester sans réaction : montrer ce qui a été cherché
                montrer_texte("README", "README ?\n\n" + "\n".join(chemins))
        except Exception as e:
            erreurs.noter(f"README : {e!r}")
            montrer_texte("README", f"{chemin}\n\n{e}")

    for cle, action in (("lire_readme", readme), ("ouvrir_erreurs", lambda: montrer_erreurs(dialogue, langue)),
                        ("fermer", dialogue.accept)):
        bouton = QPushButton(t(langue, cle))
        bouton.clicked.connect(action)
        bouton.setAutoDefault(False)
        if cle == "fermer":
            bouton.setObjectName("principal")  # couleur d'accentuation du thème
            bouton.setDefault(True)
        ligne.addWidget(bouton)
    disposition.addLayout(ligne)
    dialogue.exec_()


# ---------- Rapport HTML ----------

def rapport_html(langue, resultats):
    """resultats : {clé: (libellé, icône, message)} de la session."""
    ordre = [c for c in ("info", "disks", "net") if c in resultats]
    ordre += [c for c in resultats if c not in ordre]
    sections = "".join(
        f"<section><h2>{escape(icone)} {escape(libelle)}</h2><pre>{escape(message)}</pre></section>"
        for libelle, icone, message in (resultats[c] for c in ordre))
    sens = "rtl" if langue == "ar" else "ltr"
    return f"""<!doctype html>
<html lang="{langue}" dir="{sens}"><head><meta charset="utf-8">
<title>{escape(t(langue, "rapport_titre"))}</title>
<style>
body {{ font-family: Segoe UI, sans-serif; max-width: 900px; margin: auto; padding: 24px; color: #1f2328; }}
h1 {{ color: #0d47a1; }} h2 {{ font-size: 1.1em; border-bottom: 2px solid #d0d4da; padding-bottom: 4px; }}
pre {{ font-family: Consolas, monospace; white-space: pre-wrap; overflow-wrap: anywhere; }}
.avis {{ color: #6b7280; font-size: .9em; }}
</style></head><body>
<h1>{escape(t(langue, "rapport_titre"))}</h1>
<p>k1rOuX Maintenance Tool v{VERSION} — {datetime.now():%Y-%m-%d %H:%M}</p>
<p class="avis">{escape(t(langue, "rapport_avis"))}</p>
{sections}
</body></html>"""


# ---------- Maintenance mensuelle ----------

def emplacement_protege():
    """Seul un .exe dans Program Files peut être lancé automatiquement en administrateur :
    ailleurs, n'importe quel programme pourrait le remplacer et obtenir ces droits."""
    if not getattr(sys, "frozen", False):
        return False
    executable = os.path.normcase(os.path.realpath(sys.executable))
    dossiers = (os.environ.get(v) for v in ("ProgramFiles", "ProgramFiles(x86)"))
    return any(d and executable.startswith(os.path.normcase(d) + os.sep) for d in dossiers)


def schtasks(*arguments, delai=30):
    try:
        return subprocess.run([systeme.outil("schtasks"), *arguments], capture_output=True,
                              creationflags=SANS_FENETRE, timeout=delai).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def planifie():
    return sys.platform == "win32" and schtasks("/Query", "/TN", TACHE, delai=4)


def planifier(actif):
    if not actif:
        return schtasks("/Delete", "/TN", TACHE, "/F")
    if not schtasks("/Create", "/TN", TACHE, "/TR", f'"{sys.executable}" --auto',
                    "/SC", "MONTHLY", "/D", "1", "/ST", "12:00", "/RL", "HIGHEST", "/F"):
        return False
    if regler_tache():
        return True
    planifier(False)  # pas de tâche qui ne ferait pas ce qui est annoncé
    return False


# schtasks ne sait pas régler ceci : par défaut, Windows ne lance pas la tâche sur batterie, et
# l'oublie si le PC est éteint à l'heure prévue. 4 : mettre à jour ; 3 : session ouverte
REGLAGES_TACHE = r"""$s = New-Object -ComObject Schedule.Service
$s.Connect()
$d = $s.GetFolder('\')
$t = $d.GetTask($env:TACHE).Definition
$t.Settings.DisallowStartIfOnBatteries = $false
$t.Settings.StopIfGoingOnBatteries = $false
$t.Settings.StartWhenAvailable = $true
$d.RegisterTaskDefinition($env:TACHE, $t, 4, $null, $null, 3) | Out-Null
$r = $d.GetTask($env:TACHE).Definition.Settings
"$($r.DisallowStartIfOnBatteries)|$($r.StopIfGoingOnBatteries)|$($r.StartWhenAvailable)"
"""


def regler_tache():
    """Vrai si la tâche peut démarrer sur batterie, et se rattraper si le PC était éteint."""
    try:
        if powershell(REGLAGES_TACHE, TACHE=TACHE).strip() == "False|False|True":
            return True
        raise OSError("réglages refusés")
    except OSError as e:
        erreurs.noter(f"Réglages de la tâche planifiée : {e!r}")
        return False


def fenetre_ouverte():
    noyau = ctypes.WinDLL("kernel32", use_last_error=True)
    noyau.OpenMutexW.restype = ctypes.c_void_p
    verrou = noyau.OpenMutexW(0x100000, False, VERROU)  # accès minimal
    if verrou:
        noyau.CloseHandle(ctypes.c_void_p(verrou))
    return bool(verrou) or ctypes.get_last_error() == 5  # 5 : ouverte par un autre compte


def maintenance_auto(langue, noter_date, prevenir):
    """Exécution sans fenêtre lancée par le Planificateur de tâches (--auto).
    prevenir(langue, texte) : appelé seulement s'il y a quelque chose à regarder.
    Rend True si la maintenance est allée à son terme, avec au moins une étape réussie."""
    if not est_admin():
        erreurs.noter("Maintenance automatique : droits administrateur absents.")
        return False
    date = f"{datetime.now():%d/%m %H:%M}"
    if fenetre_ouverte():  # une réparation y est peut-être en cours
        prevenir(langue, "\n".join(["🔵 " + t(langue, "mens_ouverte", date=date),
                                    "💡 " + t(langue, "mens_conseil")]))
        return False
    lignes, a_voir, reussie = [f"{datetime.now():%Y-%m-%d %H:%M} — v{VERSION}"], [], False
    core = CoreMaintenance(log=lignes.append, langue=langue)
    for methode in CLES_AUTO:
        try:
            succes, message = getattr(core, methode)()
        except Exception as e:
            succes, message = False, str(e)
            erreurs.noter(f"Maintenance automatique, {methode} : {e!r}")
        if core.partiel:
            succes, core.partiel = None, False  # même règle que dans la fenêtre
        icone, cle = tableau.icone(succes, None), CLES_AUTO[methode]
        lignes.append(f"{icone} {message}")
        if not succes:
            a_voir.append(f"{icone} {t(langue, 'op_' + cle)}\n{message}")
        if core.rapport:  # aucun journal à enregistrer ici : la sortie complète suit
            lignes.append(core.rapport)
            core.rapport = ""
        noter_date(cle, succes)
        reussie = reussie or succes is not False
    try:
        os.makedirs(erreurs.DOSSIER, exist_ok=True)
        with open(os.path.join(erreurs.DOSSIER, "maintenance_auto.log"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(lignes))
    except OSError as e:
        erreurs.noter(str(e))
    if a_voir:
        prevenir(langue, "\n".join(["⚠️ " + t(langue, "mens_avis", date=date), *a_voir]))
    return reussie
