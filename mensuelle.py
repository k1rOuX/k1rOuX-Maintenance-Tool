"""Maintenance mensuelle : la tâche planifiée de Windows, et ce qu'elle fait sans fenêtre.

La tâche a deux déclencheurs : la date prévue, puis l'ouverture de la session. Le second n'agit
qu'à partir de cette même date : si la maintenance a été manquée, Windows lance l'application
environ 10 minutes après l'ouverture de la session suivante. Une fois faite, les deux sont
repoussés au mois suivant : l'application n'est donc jamais lancée pour rien."""
import ctypes
import os
import re
import subprocess
import sys
import threading
from collections import namedtuple
from datetime import datetime, timedelta
from xml.etree import ElementTree

import erreurs
import systeme
import tableau
from core import CoreMaintenance, est_admin
from demarrage import SID, powershell
from langues import t
from version import AUTEUR, VERSION

TACHE = "k1rOuX Maintenance mensuelle"
JOUR, HEURE = 1, 12 * 60  # proposés au départ : le 1er à 12:00 (heure en minutes depuis minuit)
JOUR_MAX = 28  # existe dans tous les mois
# sans risque et sans confirmation ; DISM et SFC contrôlent seulement, sans réparer
CLES_AUTO = {"clean_temp": "clean", "check_disks": "disks", "windows_errors": "events",
             "device_problems": "drivers", "run_chkdsk": "chkdsk", "check_dism": "dism",
             "check_sfc": "sfc"}
VERIFICATIONS = {"clean", "chkdsk", "dism", "sfc"}  # une lecture seule n'est pas une maintenance
VERROU = "Global\\k1rOuX.MaintenanceTool"  # tenu par la fenêtre tant qu'elle est ouverte
VERROU_AUTO = VERROU + ".mensuelle"  # tenu pendant la maintenance mensuelle
SANS_FENETRE = getattr(subprocess, "CREATE_NO_WINDOW", 0)
LIMITE = (3 * 60 + 50) * 60  # secondes : avant les 4 heures de Windows, pour pouvoir prévenir
ESSAIS = 3  # une maintenance toujours interrompue n'est pas relancée sans fin


# ---------- la tâche planifiée ----------

# heure : minutes depuis minuit ; prevue : date de la maintenance à faire, None dans une tâche des
# versions précédentes ; version : celle du .exe lancé, None s'il n'existe plus
Tache = namedtuple("Tache", "jour heure programme prevue active complete derniere version")

OUVRIR = r"""$s = New-Object -ComObject Schedule.Service
$s.Connect()
$d = $s.GetFolder('\')
"""
LIRE = r"""
$i = [Globalization.CultureInfo]::InvariantCulture
$t = $d.GetTasks(1) | Where-Object { $_.Name -eq $env:K1_TACHE }
if (-not $t) { 'ABSENTE'; exit 0 }
$t.LastRunTime.ToString('yyyy-MM-dd', $i)
$p = $t.Definition.Actions.Item(1).Path
if (Test-Path -LiteralPath $p) { "version $((Get-Item -LiteralPath $p).VersionInfo.FileVersion)" }
else { 'sans fichier' }
$t.Xml
"""
# 4 : mensuel ; 9 : ouverture de session ; 6 : créer ou remplacer ; 3 : session ouverte
ECRIRE = r"""$t = $s.NewTask(0)
$t.RegistrationInfo.Author = $env:K1_AUTEUR
$t.RegistrationInfo.Description = $env:K1_DESCRIPTION
$t.Principal.RunLevel = 1
$t.Principal.LogonType = 3
$t.Settings.DisallowStartIfOnBatteries = $false
$t.Settings.StopIfGoingOnBatteries = $false
$t.Settings.StartWhenAvailable = $true
$t.Settings.MultipleInstances = 2
$t.Settings.ExecutionTimeLimit = 'PT4H'
$m = $t.Triggers.Create(4)
$m.StartBoundary = $env:K1_DATE
$m.MonthsOfYear = 4095
$m.DaysOfMonth = 1 -shl ([int]$env:K1_JOUR - 1)
$o = $t.Triggers.Create(9)
$o.StartBoundary = $env:K1_DATE
$o.Delay = 'PT10M'
$o.UserId = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$a = $t.Actions.Create(0)
$a.Path = $env:K1_PROGRAMME
$a.Arguments = '--auto'
$d.RegisterTaskDefinition($env:K1_TACHE, $t, 6, $null, $null, 3) | Out-Null
"""
COMPTES = SID + ("\"$(sid $env:K1_COMPTE)|"
                 "$([Security.Principal.WindowsIdentity]::GetCurrent().User.Value)\"")


def protege(programme):
    """Seul un .exe dans Program Files peut être lancé automatiquement en administrateur :
    ailleurs, n'importe quel programme pourrait le remplacer et obtenir ces droits."""
    chemin = os.path.normcase(os.path.realpath(programme))
    dossiers = (os.environ.get(v) for v in ("ProgramFiles", "ProgramFiles(x86)"))
    return any(d and chemin.startswith(os.path.normcase(d) + os.sep) for d in dossiers)


def emplacement_protege():
    return bool(getattr(sys, "frozen", False)) and protege(sys.executable)


def schtasks(*arguments, delai=30):
    try:
        return subprocess.run([systeme.outil("schtasks"), *arguments], capture_output=True,
                              creationflags=SANS_FENETRE, timeout=delai).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def planifiee():
    """Réponse rapide : la tâche existe-t-elle ?"""
    return sys.platform == "win32" and schtasks("/Query", "/TN", TACHE, delai=4)


def _date(texte):
    try:
        return datetime.strptime((texte or "")[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None


def comprendre(reponse):
    """Réponse de LIRE -> Tache, ou None si elle n'existe pas. ValueError si elle est illisible."""
    derniere, _, suite = reponse.strip().partition("\n")
    if derniere.strip() == "ABSENTE":
        return None
    fichier, _, xml = suite.partition("\n")
    try:  # sans sa déclaration, qui annonce un autre encodage
        racine = ElementTree.fromstring(re.sub(r"^\s*<\?xml.*?\?>", "", xml))
    except ElementTree.ParseError as e:
        raise ValueError(f"tâche illisible : {e}") from None
    for element in racine.iter():
        element.tag = element.tag.rpartition("}")[2]

    def lu(chemin):
        return (racine.findtext(chemin) or "").strip()

    mensuel, session = (racine.find(f"Triggers/{nom}") for nom in ("CalendarTrigger", "LogonTrigger"))
    debut = _date(mensuel.findtext("StartBoundary")) if mensuel is not None else None
    jour = (mensuel.findtext("ScheduleByMonth/DaysOfMonth/Day") or "") if debut else ""
    prevue = _date(session.findtext("StartBoundary")) if session is not None else None
    complete = (prevue is not None and bool(lu("RegistrationInfo/Description"))
                and [lu(f"Settings/{nom}") for nom in (
                    "DisallowStartIfOnBatteries", "StopIfGoingOnBatteries", "StartWhenAvailable",
                    "ExecutionTimeLimit")] == ["false", "false", "true", "PT4H"])
    return Tache(min(int(jour), JOUR_MAX) if jour.isdecimal() and int(jour) else JOUR,
                 debut.hour * 60 + debut.minute if debut else HEURE,
                 lu("Actions/Exec/Command").strip('"'), prevue,
                 lu("Settings/Enabled") != "false", complete, derniere.strip(),
                 fichier[len("version "):].strip() if fichier.startswith("version") else None)


def lire():
    """Tache, ou None si elle n'existe pas. OSError si Windows ne répond pas."""
    try:
        return comprendre(powershell(OUVRIR + LIRE, K1_TACHE=TACHE))
    except ValueError as e:
        raise OSError(str(e)) from None


def enregistrer(langue, jour, heure, prevue, programme=None):
    """Crée ou remplace la tâche, puis relit ce que Windows a gardé. Rend cette Tache, ou None."""
    programme = programme or sys.executable
    try:
        # le nom vient parfois de la tâche, qu'un programme sans droits a pu créer lui-même
        if not protege(programme):
            raise OSError(f"hors de Program Files : {programme}")
        powershell(OUVRIR + ECRIRE, K1_TACHE=TACHE, K1_PROGRAMME=programme, K1_JOUR=str(jour),
                   K1_DATE=f"{prevue:%Y-%m-%dT%H:%M:%S}", K1_AUTEUR=AUTEUR,
                   K1_DESCRIPTION=t(langue, "mens_description"))
        lue = lire()
        if lue and lue.complete and lue.active and meme_fichier(lue.programme, programme) \
                and (lue.jour, lue.heure, lue.prevue) == (jour, heure, prevue):
            return lue
        raise OSError(f"réglages refusés : {lue}")
    except OSError as e:
        erreurs.noter(f"Tâche planifiée : {e!r}")
        return None


def supprimer():
    return schtasks("/Delete", "/TN", TACHE, "/F")


def meme_fichier(a, b):
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


# ---------- la prochaine date ----------

def prochaine(jour, heure, apres, mois_fait=""):
    """Première date après « apres », dans un mois qui suit mois_fait (« 2027-01 »)."""
    # jamais au-delà du mois en cours : un réglage abîmé ne repousse pas la maintenance
    mois_fait = min(mois_fait, f"{apres:%Y-%m}")
    annee, mois = apres.year, apres.month
    while True:
        date = datetime(annee, mois, jour, *divmod(heure, 60))
        if date > apres and f"{date:%Y-%m}" > mois_fait:
            return date
        annee, mois = annee + mois // 12, mois % 12 + 1


def mois_fait(reglages, tache=None):
    """Mois de la dernière maintenance mensuelle, ou "". Pour une tâche d'une version précédente,
    la date vient de Windows."""
    note = str(reglages.value("mensuelle/faite", "") or "")
    if not note and tache and tache.prevue is None:
        note = tache.derniere
    return note[:7] if re.fullmatch(r"\d{4}-\d\d-\d\d.*", note) else ""


def quand(langue, date):
    return t(langue, "mens_quand", date=f"{date:%d/%m/%Y}", heure=f"{date:%H:%M}")


def annoncer_date(langue, tache, maintenant=None):
    """Prochaine maintenance, telle qu'elle s'affiche ; "" si la date est inconnue."""
    if tache.prevue is None:
        return ""
    if tache.prevue <= (maintenant or datetime.now()):  # manquée : elle sera rattrapée
        return t(langue, "mens_bientot")
    return quand(langue, tache.prevue)


# ---------- à l'ouverture de l'application ----------

def numero(version):
    """« 1.44 » -> (1, 44) ; () si elle est inconnue."""
    return tuple(map(int, re.findall(r"\d+", version or "")[:4]))


def verifier(langue, reglages):
    """(Tache ou None, [messages]) : l'état réel, et ce qu'il faut en dire. Une tâche créée par
    une version précédente est remplacée, sinon elle lancerait toujours l'ancien fichier."""
    if not planifiee():
        return None, []
    tache = lire()
    if not tache or not tache.active:
        return None, []
    actuelle = meme_fichier(tache.programme, sys.executable)
    ancienne = not actuelle and (numero(tache.version) < numero(VERSION)
                                 or not protege(tache.programme))
    if not ancienne and tache.complete:
        return tache, []
    if not tache.complete and autre_compte():
        return tache, ["⚠️ " + t(langue, "mens_compte")]
    if not emplacement_protege():
        if tache.version is None:
            return tache, ["⚠️ " + t(langue, "mens_absente")]
        if not ancienne or reglages.value("mensuelle/signalee", "") == VERSION:
            return tache, []
        reglages.setValue("mensuelle/signalee", VERSION)  # dit une seule fois par version
        return tache, ["🔵 " + t(langue, "mens_ancienne", v=tache.version or "—")]
    if not ancienne and not actuelle:
        return tache, []  # une version plus récente s'en occupe
    # le jour et l'heure choisis sont gardés, et une maintenance à rattraper le reste
    prevue = tache.prevue or prochaine(tache.jour, tache.heure, datetime.now(),
                                       mois_fait(reglages, tache))
    nouvelle = enregistrer(langue, tache.jour, tache.heure, prevue)
    if not nouvelle:
        return tache, ["⚠️ " + t(langue, "mens_maj_non")]
    return nouvelle, [] if actuelle else ["✅ " + t(langue, "mens_version")]


def autre_compte():
    """Vrai si l'application a les droits d'un autre compte que celui de la session : la tâche
    appartiendrait à cet autre compte, et attendrait sa session. Dans le doute, faux."""
    if sys.platform != "win32":
        return False
    wts, noms = ctypes.WinDLL("wtsapi32"), []
    wts.WTSFreeMemory.argtypes = [ctypes.c_void_p]
    for information in (7, 5):  # domaine, puis nom du compte de la session
        texte, taille = ctypes.c_wchar_p(), ctypes.c_uint32()
        if not wts.WTSQuerySessionInformationW(None, ctypes.c_uint32(-1), information,
                                               ctypes.byref(texte), ctypes.byref(taille)):
            return False
        noms.append(texte.value or "")
        wts.WTSFreeMemory(texte)
    if not all(noms):
        return False
    try:
        session, _, processus = powershell(COMPTES, K1_COMPTE="\\".join(noms)).strip().partition("|")
    except OSError as e:
        erreurs.noter(f"Compte de la session : {e!r}")
        return False
    return bool(session and processus) and session != processus


def interrompue(langue, reglages):
    """Message sur une maintenance coupée avant sa fin, ou "". Dit une seule fois."""
    debut = str(reglages.value("mensuelle/en_cours", "") or "")
    if not debut or ouvert(VERROU_AUTO):
        return ""
    reglages.remove("mensuelle/en_cours")
    return _coupee(langue, _date(debut) or datetime.now(), _essais(reglages)[2])


def _coupee(langue, date, essais):
    return "🔵 " + t(langue, "mens_interrompue" if essais < ESSAIS else "mens_abandon",
                    date=f"{date:%d/%m %H:%M}", n=ESSAIS)


# ---------- la maintenance, sans fenêtre ----------

def ouvert(nom):
    """Ce verrou est-il tenu par un processus ?"""
    if sys.platform != "win32":
        return False
    noyau = ctypes.WinDLL("kernel32", use_last_error=True)
    noyau.OpenMutexW.restype = ctypes.c_void_p
    verrou = noyau.OpenMutexW(0x100000, False, nom)  # accès minimal
    if verrou:
        noyau.CloseHandle(ctypes.c_void_p(verrou))
    return bool(verrou) or ctypes.get_last_error() == 5  # 5 : tenu par un autre compte


def fenetre_ouverte():
    return ouvert(VERROU)


def tenir():
    """Signale la maintenance en cours, jusqu'à la fin du processus."""
    if sys.platform == "win32":
        ctypes.WinDLL("kernel32").CreateMutexW(None, False, VERROU_AUTO)


def _essais(reglages):
    """(mois concerné, jour du dernier essai, nombre d'essais)"""
    parties = str(reglages.value("mensuelle/essais", "") or "").split("|")
    if len(parties) == 3 and parties[2].isdecimal():
        return parties[0], parties[1], int(parties[2])
    return "", "", 0


def maintenance_auto(langue, reglages, noter_date, annoncer, avancer=lambda texte: None):
    """Exécution lancée par le Planificateur de tâches (--auto).
    annoncer(texte, garder="") : notification ; garder : ce que le journal dira à la prochaine
    ouverture ; avancer(texte) : appelée au début de chaque étape.
    Rend True si la maintenance est allée à son terme, avec au moins une étape réussie."""
    if not est_admin():
        erreurs.noter("Maintenance automatique : droits administrateur absents.")
        return False
    maintenant = datetime.now()
    try:
        tache = lire()
    except OSError as e:
        erreurs.noter(f"Maintenance automatique, lecture de la tâche : {e!r}")
        tache = None
    prevue = tache and tache.prevue or maintenant
    if prevue > maintenant + timedelta(minutes=1):
        return False  # déjà faite : Windows avait aussi prévu de la rattraper
    mois = f"{prevue:%Y-%m}"

    def terminer():
        """Ce mois est réglé : la suite est repoussée au mois suivant."""
        for cle in ("en_cours", "essais", "ouverte"):
            reglages.remove("mensuelle/" + cle)
        reglages.setValue("mensuelle/mois", mois)
        reglages.sync()
        if tache:
            enregistrer(langue, tache.jour, tache.heure,
                        prochaine(tache.jour, tache.heure, datetime.now(), mois), tache.programme)

    if reglages.value("mensuelle/mois", "") == mois:
        terminer()  # faite, mais Windows avait refusé de repousser la date
        return False
    date = f"{maintenant:%d/%m %H:%M}"
    if fenetre_ouverte():  # une réparation y est peut-être en cours
        if reglages.value("mensuelle/ouverte", "") != mois:  # dit une seule fois
            reglages.setValue("mensuelle/ouverte", mois)
            lignes = "🔵 " + t(langue, "mens_ouverte", date=date), t(langue, "mens_rattrapage")
            annoncer("\n".join(lignes), lignes[0] + "\n💡 " + lignes[1])
        return False
    mois_essaye, jour_essaye, essais = _essais(reglages)
    if mois_essaye != mois:
        essais = 0
    elif jour_essaye == f"{maintenant:%Y-%m-%d}":
        return False  # interrompue aujourd'hui : pas à chaque ouverture de session
    if essais >= ESSAIS:
        terminer()
        texte = _coupee(langue, maintenant, essais)
        annoncer(texte, texte)
        return False
    essais += 1
    reglages.setValue("mensuelle/essais", f"{mois}|{maintenant:%Y-%m-%d}|{essais}")
    reglages.setValue("mensuelle/en_cours", f"{maintenant:%Y-%m-%dT%H:%M:%S}")
    reglages.sync()  # lu après une coupure
    tenir()
    annoncer(t(langue, "mens_debut") + "\n" + t(langue, "mens_debut_2"))

    lignes, a_voir, reussie = [f"{maintenant:%Y-%m-%d %H:%M} — v{VERSION}"], [], False
    a_reparer = []
    core = CoreMaintenance(log=lignes.append, langue=langue)
    trop_long = threading.Event()
    minuterie = threading.Timer(LIMITE, lambda: (trop_long.set(), core.abandonner()))
    minuterie.daemon = True
    minuterie.start()
    for numero, (methode, cle) in enumerate(CLES_AUTO.items(), 1):
        if trop_long.is_set():
            break
        avancer(t(langue, "mens_debut") + "\n" + t(
            langue, "perf_etape", n=numero, total=len(CLES_AUTO), nom=t(langue, "op_" + cle)))
        core.etat, core.a_reparer, core.erreurs_disque = None, False, None
        try:
            succes, message = getattr(core, methode)()
        except Exception as e:
            succes, message = False, str(e)
            erreurs.noter(f"Maintenance automatique, {methode} : {e!r}")
        if trop_long.is_set():  # coupée : son résultat ne veut rien dire
            break
        if core.partiel:
            succes, core.partiel = None, False  # même règle que dans la fenêtre
        icone = tableau.icone(succes, core.etat)
        lignes.append(f"{icone} {message}")
        if icone in ("⚠️", "❌"):  # une simple information ne dérange pas
            a_voir.append(f"{icone} {t(langue, 'op_' + cle)}\n{message}")
        if core.rapport:  # aucun journal à enregistrer ici : la sortie complète suit
            lignes.append(core.rapport)
            core.rapport = ""
        if core.a_reparer or core.erreurs_disque:
            a_reparer.append(cle)
        noter_date(cle, icone)
        reussie = reussie or (cle in VERIFICATIONS and succes is not False)
    minuterie.cancel()
    try:
        os.makedirs(erreurs.DOSSIER, exist_ok=True)
        with open(os.path.join(erreurs.DOSSIER, "maintenance_auto.log"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(lignes))
    except OSError as e:
        erreurs.noter(str(e))
    if trop_long.is_set():
        reglages.remove("mensuelle/en_cours")
        texte = _coupee(langue, maintenant, essais)
        if essais >= ESSAIS:
            terminer()
        annoncer(texte, texte)
        return False
    reglages.setValue("mensuelle/faite", f"{datetime.now():%Y-%m-%d}")
    reglages.setValue("mensuelle/reparer", ",".join(a_reparer))
    terminer()
    if a_voir:
        avis = "⚠️ " + t(langue, "mens_avis", date=date)
        suite = t(langue, "mens_notif_reparer" if a_reparer else "mens_notif")
        annoncer(avis + "\n" + suite, "\n".join([avis, *a_voir]))
    else:
        annoncer("✅ " + t(langue, "mens_fin"))
    return reussie
