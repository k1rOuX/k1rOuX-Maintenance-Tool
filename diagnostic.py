"""Diagnostic (erreurs, pilotes, redémarrage) et nettoyage avec aperçu."""
import os
import stat
import sys
import time
import codes_arret
import gravite
import parcours
import systeme
from erreurs import phrase_utile
from concurrent.futures import ThreadPoolExecutor

from langues import t

REPARSE_POINT = 0x400
DELAI_LECTURE = 300  # secondes : une lecture dure d'ordinaire bien moins d'une minute

NAVIGATEURS = {  # clé : (processus, nom affiché)
    "edge": ("msedge.exe", "Microsoft Edge"),
    "chrome": ("chrome.exe", "Google Chrome"),
    "firefox": ("firefox.exe", "Mozilla Firefox"),
}


def dossiers_temp():
    """(dossiers temporaires à nettoyer, dossiers refusés : (texte, dossier)).

    Une jonction à la place d'un dossier Temp, ou une variable TEMP réglée sur un disque
    ou sur Documents, ferait effacer, avec les droits administrateur, tout autre chose que
    des fichiers temporaires : seuls les deux emplacements de Windows sont nettoyés."""
    local = systeme.dossier_local()
    racine = os.environ.get("SystemRoot", "")
    candidats = ((os.path.join(local, "Temp") if local else "", True),
                 (os.path.join(racine, "Temp") if racine else "", True),
                 (os.environ.get("TEMP", ""), False))  # comparé aux deux premiers
    surs, refuses = {}, {}
    for d, habituel in candidats:
        if not d or not os.path.isdir(d):
            continue
        try:
            # sans le séparateur final, qui ferait suivre la jonction
            lien = est_lien(os.lstat(os.path.normpath(d)))
        except OSError:
            continue
        cle = os.path.normcase(os.path.normpath(d))
        reel = os.path.normcase(os.path.realpath(d))
        if lien:
            refuses[cle] = ("temp_redirige", d)
        elif habituel:
            # l'emplacement attendu, et non celui d'un lien posé juste après le contrôle
            parent, nom = os.path.split(os.path.normpath(d))
            surs[reel] = os.path.join(os.path.realpath(parent), nom)
        # TEMP désigne d'ordinaire l'un des deux, ou un de ses sous-dossiers (Bureau à distance)
        elif not any(reel == s or reel.startswith(s + os.sep) for s in surs):
            refuses[cle] = ("temp_inhabituel", d)
    return list(surs.values()), list(refuses.values())


def date_creation(infos):
    """Date d'arrivée du fichier sur ce disque (st_ctime sous Windows avant Python 3.12)."""
    return getattr(infos, "st_birthtime", infos.st_ctime)


def est_ancien(infos, limite):
    """Créé et modifié avant la limite : un fichier extrait à l'instant d'une archive
    garde sa date de modification d'origine, parfois vieille de plusieurs années."""
    return infos.st_mtime < limite and date_creation(infos) < limite


def details_disques(langue, disques, presents):
    """Niveau le plus élevé et lignes d'explication, disque par disque.
    presents vaut None si la liste des disques branchés n'a pas pu être lue."""
    groupes = []
    for (genre, repere), evenements in disques.items():
        absent = False
        if genre == "volume":
            cible = (t(langue, "disque_volume", lettre=repere) if repere
                     else t(langue, "disque_volume_inconnu"))
        elif not repere:
            cible = t(langue, "disque_non_identifie")
        elif presents is None:
            cible = t(langue, "disque_numero", n=repere)
        elif repere in presents:
            cible = t(langue, "disque_present", n=repere, nom=presents[repere])
        else:
            absent = True
            cible = t(langue, "disque_absent", n=repere)

        # secteur illisible ou système abîmé : grave, même disque retiré
        if 7 in evenements:
            niveau, conseil = gravite.CRITIQUE, "disque_conseil_secteur"
        elif 55 in evenements:
            niveau, conseil = gravite.CRITIQUE, "disque_conseil_fichiers"
        elif absent:
            niveau, conseil = gravite.INFO, "disque_conseil_absent"
        elif 154 in evenements or not repere:
            niveau, conseil = gravite.SURVEILLER, "disque_conseil_materiel"
        else:
            niveau, conseil = gravite.SURVEILLER, "disque_conseil_surveiller"

        liste = " ; ".join(
            t(langue, "disque_fois", texte=t(langue, f"disque_ev{numero}"), n=n)
            for numero, n in sorted(evenements.items()))
        lignes = ["      ↳ " + t(langue, "disque_detail", cible=cible, details=liste),
                  "         " + t(langue, conseil)]
        groupes.append((niveau, repere, lignes))

    groupes.sort(key=lambda g: (-g[0], g[1]))  # le plus grave d'abord
    return (max(g[0] for g in groupes),
            [ligne for g in groupes for ligne in g[2]])


class Annulation(Exception):
    pass


def redemarrage_en_attente():
    """Indicateurs de maintenance et de Windows Update."""
    if sys.platform != "win32":
        return False
    import winreg
    base = r"SOFTWARE\Microsoft\Windows\CurrentVersion"
    for chemin in (base + r"\Component Based Servicing\RebootPending",
                   base + r"\WindowsUpdate\Auto Update\RebootRequired"):
        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, chemin, 0,
                                           winreg.KEY_READ | winreg.KEY_WOW64_64KEY))
            return True
        except OSError:
            pass
    return False


def est_lien(infos):
    return (stat.S_ISLNK(infos.st_mode)
            or bool(getattr(infos, "st_file_attributes", 0) & REPARSE_POINT))


def sous_dossiers(base, *parties):
    """Emplacement réel d'un dossier sous base, refusé si un lien le redirige ailleurs."""
    if not base:
        return []
    chemin = os.path.join(base, *parties)
    attendu = os.path.join(os.path.realpath(base), *parties)
    if (os.path.isdir(chemin)
            and os.path.normcase(os.path.realpath(chemin)) == os.path.normcase(attendu)):
        return [attendu]
    return []


def contenu(dossier):
    try:
        return [e.name for e in os.scandir(dossier) if e.is_dir(follow_symlinks=False)]
    except OSError:
        return []


class Diagnostic:
    """Complète CoreMaintenance."""
    categories = None  # (clé, octets, blocage) proposées au nettoyage

    def _powershell(self, script, delai=DELAI_LECTURE):
        """delai=None pour un script qui modifie quelque chose : il n'est jamais interrompu."""
        return self._executer(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "[Console]::OutputEncoding=[Text.Encoding]::UTF8\n" + script],
            "utf-8-sig", limite=100_000, delai=delai)

    def _echec(self, message, sortie, outil, conseil="conseil_reessayer", detail=None):
        """Échec expliqué à l'utilisateur : le message, une ligne de Windows et un conseil.
        La sortie complète va dans le rapport, jamais dans le journal affiché."""
        lignes = [message]
        detail = phrase_utile(sortie) if detail is None else detail
        if detail:
            lignes.append(t(self.langue, "message_windows", texte=detail))
        lignes.append("💡 " + t(self.langue, conseil))
        if sortie.strip():
            bloc = f"===== {outil} =====\n{sortie}"
            self.rapport = f"{self.rapport}\n{bloc}" if self.rapport else bloc
            lignes.append(t(self.langue, "rapport"))
        return "\n".join(lignes)

    def _illisible(self, sortie, code, outil):
        return self._echec(t(self.langue, "lecture_non", code=code), sortie,
                           f"{outil} (code {code})")

    # ---------- erreurs récentes ----------

    def windows_errors(self):
        # regroupées par Windows : même des milliers d'erreurs tiennent en quelques lignes
        # calendrier fixe : l'Arabie saoudite ou la Thaïlande compteraient 1448 ou 2569
        script = r"""$g=[ordered]@{}; $i=[Globalization.CultureInfo]::InvariantCulture
try {
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddDays(-7); Id=1,7,11,17,18,19,41,47,51,55,153,154,1001,4101} -ErrorAction Stop |
ForEach-Object { $e=$_; $c=''
if ($e.ProviderName -match 'WER-SystemErrorReporting|Kernel-Power') { $c="$($e.Properties[0].Value)" }
elseif ($e.ProviderName -eq 'disk') { $d=$true
  $p=($e.Properties | ForEach-Object { "$($_.Value)" }) -join ' '
  if ($p -match 'Harddisk(\d+)') { $c=$Matches[1] } elseif ($e.Message -match '(?:Harddisk|Disk |Disque )(\d+)') { $c=$Matches[1] } }
elseif ($e.ProviderName -match 'Ntfs') {
  $p=($e.Properties | ForEach-Object { "$($_.Value)" }) -join ' '
  if ("$p $($e.Message)" -match '(?<![A-Za-z])([A-Za-z]:)(?![\w\\])') { $c=$Matches[1] } }
$k="$($e.ProviderName)|$($e.Id)|$c"
if ($g.Contains($k)) { $g[$k].n++ }
else { $g[$k]=@{ n=1; l='{0}|{1}|{2}|{3}' -f $e.ProviderName,$e.Id,$e.TimeCreated.ToString('yyyy-MM-dd HH:mm',$i),$c } } }
} catch { if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { $_; exit 1 } }
if ($d) { try { Get-CimInstance Win32_DiskDrive -ErrorAction Stop |
ForEach-Object { 'D|{0}|{1}' -f $_.Index,$_.Model }; 'DISQUES' } catch {} }
foreach ($x in $g.Values) { "$($x.l)|$($x.n)" }
'fin'"""
        code, sortie = self._powershell(script)
        lignes = sortie.splitlines()
        if code != 0 or "fin" not in lignes:
            return False, self._illisible(sortie, code, "Get-WinEvent")
        trouves = {}  # catégorie : [nombre, dernière date]
        codes = {}  # code d'arrêt : catégorie
        disques = {}  # (genre, numéro ou lettre) : {événement : nombre}
        presents = {}  # numéro : modèle des disques branchés en ce moment
        for ligne in lignes:
            parties = ligne.split("|")
            if len(parties) == 3 and parties[0] == "D":
                presents[parties[1]] = parties[2].strip()
                continue
            if len(parties) != 5:
                continue
            source, numero, date, valeur, fois = parties  # la plus récente de ces erreurs
            numero, fois = int(numero), int(fois)
            if source == "Microsoft-Windows-WER-SystemErrorReporting" and numero == 1001:
                cat = "bsod"
            elif source == "Microsoft-Windows-Kernel-Power" and numero == 41:
                cat = "arret"
            elif ((source == "disk" and numero in (7, 11, 51, 153, 154))
                  or (source in ("Ntfs", "Microsoft-Windows-Ntfs") and numero == 55)):
                cat = "disque"
                cible = ("volume" if numero == 55 else "disque", valeur.strip().upper())
                evenements = disques.setdefault(cible, {})
                evenements[numero] = evenements.get(numero, 0) + fois
            elif source == "Microsoft-Windows-WHEA-Logger":
                cat = "materiel"
            elif source == "Display" and numero == 4101:
                cat = "affichage"
            else:  # même numéro, autre source : sans rapport
                continue
            if cat in ("bsod", "arret"):
                code = codes_arret.extraire(numero, valeur)
                if code and (cat == "bsod" or code not in codes):
                    codes[code] = cat
            total = trouves.setdefault(cat, [0, ""])
            total[0] += fois
            total[1] = max(total[1], date)
        message = []
        if redemarrage_en_attente():
            message.append(gravite.marque(gravite.INFO, t(self.langue, "reboot_attente")))
        if not trouves:
            self.etat = (0, 0)
            return True, "\n".join([t(self.langue, "evt_aucun")] + message)
        self.partiel = True
        niveaux = []
        for cat in ("bsod", "arret", "disque", "materiel", "affichage"):
            if cat in trouves:
                n, date = trouves[cat]
                detail = []
                niveau = gravite.SURVEILLER
                if cat == "disque":
                    niveau, detail = details_disques(
                        self.langue, disques, presents if "DISQUES" in lignes else None)
                niveaux.append(niveau)
                message.append(gravite.marque(niveau, t(self.langue, "evt_" + cat, n=n, date=date)))
                for code in [c for c, origine in codes.items() if origine == cat][:5]:
                    nom, piste = codes_arret.decrire(code)
                    message.append(f"      ↳ {nom} — {t(self.langue, piste)}")
                message += detail
        if any(origine in ("bsod", "arret") for origine in codes.values()):
            # une seule fois : un réglage instable fausse toutes les pistes ci-dessus
            message.append("💡 " + t(self.langue, "conseil_overclocking"))
        # une simple information (disque retiré) n'appelle pas de conseil général
        message += gravite.conseil(self.langue, [n for n in niveaux if n > gravite.INFO])
        self.etat = (max(niveaux), sum(n for n, _ in trouves.values()))
        return False, "\n".join([t(self.langue, "evt_resume")] + message)

    # ---------- pilotes ----------

    def device_problems(self):
        script = r"""try {
Get-CimInstance Win32_PnPEntity -Filter 'ConfigManagerErrorCode <> 0' -ErrorAction Stop |
ForEach-Object { '{0}|{1}' -f $_.Name,$_.ConfigManagerErrorCode }
} catch { $_; exit 1 }
'fin'"""
        code, sortie = self._powershell(script)
        lignes = sortie.splitlines()
        if code != 0 or "fin" not in lignes:
            return False, self._illisible(sortie, code, "Win32_PnPEntity")
        problemes, inactifs = [], []
        for ligne in lignes:
            nom, _, numero = ligne.rpartition("|")
            if not numero.isdigit():
                continue
            nom = nom or "?"
            if numero == "22":  # désactivé volontairement : simple information
                inactifs.append(gravite.marque(gravite.INFO, t(self.langue, "pil_inactif", nom=nom)))
                continue
            cle = "pil_" + numero if numero in ("10", "28", "43") else "pil_autre"
            problemes.append(gravite.marque(gravite.SURVEILLER, t(self.langue, cle, nom=nom, code=numero)))
        if problemes:
            self.partiel = True
            resume = t(self.langue, "pil_resume", n=len(problemes))
        else:
            resume = t(self.langue, "pil_aucun")
        conseil = gravite.conseil(self.langue, [gravite.SURVEILLER] if problemes else [])
        self.etat = (gravite.SURVEILLER if problemes else 0, len(problemes))
        return not problemes, "\n".join([resume] + problemes + inactifs + conseil)

    # ---------- nettoyage avec aperçu ----------

    def _dossiers_nettoyage(self):
        """{catégorie: (dossiers, âge minimal en heures)}"""
        local = systeme.dossier_local()
        racine = os.environ.get("SystemRoot", "")
        dossiers = {"temp": (dossiers_temp()[0], 24),
                    "wu": (sous_dossiers(racine, "SoftwareDistribution", "Download"), 0)}
        for cle, editeur in (("edge", ("Microsoft", "Edge")), ("chrome", ("Google", "Chrome"))):
            profils = os.path.join(local, *editeur, "User Data")
            dossiers[cle] = ([d for p in contenu(profils)
                              if p == "Default" or p.startswith("Profile ")
                              for nom in ("Cache", "Code Cache", "GPUCache")
                              for d in sous_dossiers(local, *editeur, "User Data", p, nom)], 0)
        profils = ("Mozilla", "Firefox", "Profiles")
        dossiers["firefox"] = ([d for p in contenu(os.path.join(local, *profils))
                                for d in sous_dossiers(local, *profils, p, "cache2")], 0)
        return {c: v for c, v in dossiers.items() if v[0]}

    def _processus(self):
        """Liste des processus en cours, ou None si elle n'a pas pu être lue."""
        code, sortie = self._executer(["tasklist", "/FO", "CSV", "/NH"],
                                       limite=1_000_000, avancee=False)
        return sortie.lower() if code == 0 else None

    def _blocage(self, cle, processus=None):
        """Clé du texte expliquant pourquoi la catégorie ne peut pas être vidée."""
        if cle == "wu" and redemarrage_en_attente():
            return "bloque_reboot"
        if cle in NAVIGATEURS:
            if processus is None:
                processus = self._processus()
            # en cas de doute, on ne touche pas au cache
            if processus is None or f'"{NAVIGATEURS[cle][0]}"' in processus:
                return "bloque_navigateur"
        return ""

    def _peser(self, dossier, limite, non_lus):
        if self.arret():
            raise Annulation
        total = 0
        try:
            entrees = list(os.scandir(dossier))
        except FileNotFoundError:  # cache absent de ce PC : rien à compter
            return 0
        except OSError:
            non_lus.append(dossier)
            return 0
        for entree in entrees:
            try:
                infos = entree.stat(follow_symlinks=False)
                if est_lien(infos):
                    continue
                if stat.S_ISDIR(infos.st_mode):
                    total += self._peser(entree.path, limite, non_lus)
                elif est_ancien(infos, limite):
                    total += infos.st_size
            except FileNotFoundError:  # supprimé pendant la mesure
                pass
            except OSError:
                non_lus.append(entree.path)
        return total

    def measure_cleanup(self):
        """Lecture seule : ne supprime rien."""
        dossiers = self._dossiers_nettoyage()
        resultat, lignes, non_lus = [], [], []

        def peser(element):
            chemins, age = element
            limite = time.time() - age * 3600 if age else float("inf")
            with parcours.fichiers_en_ligne_visibles():
                return sum(self._peser(d, limite, non_lus) for d in chemins)

        # catégories mesurées en même temps, liste des processus lue une seule fois
        try:
            with ThreadPoolExecutor(max_workers=4) as groupe:
                processus = groupe.submit(self._processus)
                for i, (cle, octets) in enumerate(
                        zip(dossiers, groupe.map(peser, dossiers.values())), 1):
                    blocage = self._blocage(cle, processus.result())
                    resultat.append((cle, octets, blocage))
                    ligne = f"• {t(self.langue, 'cat_' + cle)} : {self._taille(octets)}"
                    if blocage:
                        ligne += f" — {t(self.langue, blocage)}"
                    lignes.append(ligne)
                    self.progress(int(100 * i / len(dossiers)))
        except Annulation:
            self.partiel = True
            return False, t(self.langue, "analyse_annulee")
        self.categories = resultat
        total = sum(o for _, o, _ in resultat)
        if non_lus:
            self.partiel = True
            lignes.insert(0, t(self.langue, "apercu_incomplet", n=len(non_lus)))
        for cle, d in dossiers_temp()[1]:
            self.partiel = True
            lignes.insert(0, "🟠 " + t(self.langue, cle, d=d))
        return True, "\n".join([t(self.langue, "apercu_total", taille=self._taille(total))]
                               + lignes)

    def _service(self, *arguments):
        return self._executer(list(arguments))

    def _dependants(self, service):
        """Services en marche que l'arrêt de celui-ci arrête aussi, dans l'ordre où les
        relancer. OSError s'ils sont inconnus."""
        code, sortie = self._powershell(
            f"$d = @((Get-Service -Name '{service}' -ErrorAction Stop).DependentServices |\n"
            "  Where-Object { $_.Status -eq 'Running' } | ForEach-Object { $_.Name })\n"
            "[array]::Reverse($d); $d; 'fini'")  # Windows les donne dans l'ordre d'arrêt
        lignes = sortie.split("\n")
        if code or lignes[-1] != "fini":
            raise OSError(f"services dépendants de {service} inconnus")
        return lignes[:-1]

    def purge_caches(self):
        """Vide les catégories cochées (self.selection)."""
        dossiers = self._dossiers_nettoyage()
        lignes, total, ignores = [], 0, 0
        if "temp" in (self.selection or ()):
            for cle, d in dossiers_temp()[1]:
                self.partiel = True
                lignes.append("🟠 " + t(self.langue, cle, d=d))
        for i, (cle, (chemins, age)) in enumerate(dossiers.items(), 1):
            if cle not in (self.selection or ()):
                continue
            if self.arret():
                self.partiel = True
                break
            nom = t(self.langue, "cat_" + cle)
            blocage = self._blocage(cle)  # l'état a pu changer depuis l'aperçu
            relancer = []
            try:
                if not blocage and cle == "wu":
                    try:
                        for service in ("wuauserv", "bits"):
                            code, etat = self._service("sc", "query", service)
                            if code == 0 and "STOPPED" in etat:
                                continue
                            # en cas de doute (état inconnu ou transitoire), rien n'est touché
                            if code == 0 and "RUNNING" in etat:
                                # noté avant l'arrêt : une exception en route ne l'oublie pas
                                dependants = self._dependants(service)
                                relancer += [service, *dependants]
                                if self._service("net", "stop", service, "/y")[0] == 0:
                                    continue
                                relancer.remove(service)  # les autres ont pu s'arrêter
                            blocage = "bloque_service"
                            break
                    except OSError:
                        blocage = "bloque_service"
                if blocage:
                    self.partiel = True
                    lignes.append(f"⚠️ {nom} — {t(self.langue, blocage)}")
                    continue
                limite = time.time() - age * 3600 if age else float("inf")
                compte = {"supprimes": 0, "ignores": 0, "octets": 0}
                with parcours.fichiers_en_ligne_visibles():  # reconnus, et laissés en place
                    for d in chemins:
                        self._vider(d, limite, compte)
                total += compte["octets"]
                ignores += compte["ignores"]
                lignes.append(f"• {nom} : {self._taille(compte['octets'])}")
            finally:
                for service in relancer:
                    # « net start » échoue aussi si Windows l'a déjà relancé : on vérifie
                    try:
                        relance = (self._service("net", "start", service)[0] == 0
                                   or "RUNNING" in self._service("sc", "query", service)[1])
                    except OSError:  # l'autre service doit quand même être tenté
                        relance = False
                    if not relance:
                        self.partiel = True
                        lignes.append("⚠️ " + t(self.langue, "service_arrete", s=service))
                self.progress(int(100 * i / len(dossiers)))
        lignes.append(t(self.langue, "libere", taille=self._taille(total)))
        if ignores:
            lignes.append(t(self.langue, "fichiers_ignores", n=ignores))
        return True, "\n".join(lignes)
