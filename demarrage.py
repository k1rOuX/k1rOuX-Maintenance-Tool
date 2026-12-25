"""Programmes au démarrage : détection, désactivation réversible et fenêtre."""
import ctypes
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QMessageBox,
                             QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout)
try:
    import winreg
except ImportError:  # hors Windows
    winreg = None

from langues import t

CV = r"Software\Microsoft\Windows\CurrentVersion"
CV32 = r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion"
APPROUVE = CV + r"\Explorer\StartupApproved" + "\\"
STORE = (r"Software\Classes\Local Settings\Software\Microsoft\Windows"
         r"\CurrentVersion\AppModel\SystemAppData")
HOTES = {"rundll32.exe", "cmd.exe", "powershell.exe", "wscript.exe", "cscript.exe", "mshta.exe"}
SENSIBLE = re.compile(r"defender|antivirus|security|firewall|eset|kaspersky|bitdefender|avast|\bavg\b|"
                      r"malwarebytes|norton|mcafee|sophos|nvidia|\bamd\b|intel|realtek|synaptics|"
                      r"\belan|driver|vpn", re.I)
MEMOIRE = os.path.join(os.environ.get("LOCALAPPDATA", "."), "k1rOuX", "demarrage_original.json")


def cle(ruche, chemin, ecriture=False):
    racine = winreg.HKEY_LOCAL_MACHINE if ruche == "HKLM" else winreg.HKEY_CURRENT_USER
    if ecriture:
        return winreg.CreateKeyEx(racine, chemin, 0,
                                  winreg.KEY_READ | winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY)
    return winreg.OpenKey(racine, chemin, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY)


def valeurs(ruche, chemin):
    try:
        with cle(ruche, chemin) as k:
            return {n: v for n, v, _ in (winreg.EnumValue(k, i)
                                         for i in range(winreg.QueryInfoKey(k)[1]))}
    except OSError:
        return {}


def sous_cles(ruche, chemin):
    try:
        with cle(ruche, chemin) as k:
            return [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    except OSError:
        return []


def executable(commande):
    texte = os.path.expandvars(str(commande)).strip()
    m = re.match(r'"([^"]+)"|(.+?\.(?:exe|bat|cmd|vbs|lnk))(?=\s|$)', texte, re.I)
    return (m.group(1) or m.group(2)) if m else texte


def editeur(chemin):
    """Nom de société inscrit dans le fichier (information déclarative, non vérifiée)."""
    try:
        version = ctypes.windll.version
        taille = version.GetFileVersionInfoSizeW(chemin, None)
        if not taille:
            return ""
        tampon = ctypes.create_string_buffer(taille)
        version.GetFileVersionInfoW(chemin, 0, taille, tampon)
        ptr, n = ctypes.c_void_p(), ctypes.c_uint()
        if not version.VerQueryValueW(tampon, "\\VarFileInfo\\Translation",
                                      ctypes.byref(ptr), ctypes.byref(n)) or not n.value:
            return ""
        lang, page = (ctypes.c_ushort * 2).from_address(ptr.value)
        if not version.VerQueryValueW(tampon, f"\\StringFileInfo\\{lang:04x}{page:04x}\\CompanyName",
                                      ctypes.byref(ptr), ctypes.byref(n)) or not n.value:
            return ""
        return ctypes.wstring_at(ptr.value).strip()
    except (AttributeError, OSError):
        return ""


def element(type_, nom, commande, actif, **extra):
    fichier = executable(commande)
    societe = "" if os.path.basename(fichier).lower() in HOTES else editeur(fichier)
    e = {"type": type_, "nom": nom, "fichier": str(commande), "actif": actif,
         "editeur": societe, "microsoft": "microsoft" in societe.lower(), **extra}
    e["id"] = f"{type_}|{e.get('ruche', '')}|{e.get('sous', '')}|{e.get('chemin', '')}|{nom}"
    return e


def powershell(script, **variables):
    r = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command",
         "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; " + script],
        capture_output=True, env={**os.environ, **variables},
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode:
        raise OSError(r.stderr.decode("utf-8", "replace")[:300])
    return r.stdout.decode("utf-8-sig", "replace")


def detecter():
    """Retourne (éléments, erreurs) : une source en échec ne masque pas les autres."""
    liste, erreurs = [], []

    def approuve(ruche, sous, nom):
        octets = valeurs(ruche, APPROUVE + sous).get(nom)
        return not (octets and octets[0] & 1)  # premier octet impair : désactivé

    for ruche, base, sous in (("HKCU", CV, "Run"), ("HKLM", CV, "Run"), ("HKLM", CV32, "Run32")):
        for nom, commande in valeurs(ruche, base + r"\Run").items():
            liste.append(element("approuve", nom, commande, approuve(ruche, sous, nom),
                                 ruche=ruche, sous=sous))
    for ruche, variable in (("HKCU", "APPDATA"), ("HKLM", "ProgramData")):
        dossier = os.path.join(os.environ.get(variable, ""),
                               r"Microsoft\Windows\Start Menu\Programs\Startup")
        if os.path.isdir(dossier):
            for nom in os.listdir(dossier):
                if nom.lower() != "desktop.ini":
                    liste.append(element("approuve", nom, os.path.join(dossier, nom),
                                         approuve(ruche, "StartupFolder", nom),
                                         ruche=ruche, sous="StartupFolder"))
    for paquet in sous_cles("HKCU", STORE):
        for tache in sous_cles("HKCU", f"{STORE}\\{paquet}"):
            chemin = f"{STORE}\\{paquet}\\{tache}"
            etat = valeurs("HKCU", chemin).get("State")
            if etat in (0, 1, 2):  # 3 et 4 sont imposés par une stratégie
                e = element("store", paquet.split("_")[0], tache, etat == 2, chemin=chemin)
                e["microsoft"] = paquet.startswith(("Microsoft.", "MicrosoftWindows."))
                liste.append(e)
    for ruche in ("HKCU", "HKLM"):
        for chemin in (CV + r"\RunOnce", CV + r"\Policies\Explorer\Run"):
            for nom, commande in valeurs(ruche, chemin).items():
                liste.append(element("lecture", nom, commande, True, ruche=ruche, chemin=chemin))
    winlogon = valeurs("HKLM", r"Software\Microsoft\Windows NT\CurrentVersion\Winlogon")
    for nom in ("Shell", "Userinit"):
        if nom in winlogon:
            liste.append(element("lecture", nom, winlogon[nom].rstrip(","), True, chemin="Winlogon"))
    # les deux recherches les plus longues sont lancées en même temps
    with ThreadPoolExecutor(max_workers=2) as groupe:
        recherche_taches = groupe.submit(
            powershell,
            "$r=@(Get-ScheduledTask | Where-Object { $_.Triggers | Where-Object "
            "{ $_.CimClass.CimClassName -match 'LogonTrigger|BootTrigger' } } | ForEach-Object "
            "{ @{n=$_.TaskName; p=$_.TaskPath; c=\"$($_.Actions[0].Execute)\"; "
            "a=($_.State -ne 'Disabled')} }); ConvertTo-Json -InputObject $r -Compress")
        recherche_services = groupe.submit(
            powershell,
            "$r=@(Get-CimInstance Win32_Service -Filter \"StartMode='Auto'\" | ForEach-Object "
            "{ @{n=$_.Name; c=\"$($_.PathName)\"; d=[bool]$_.DelayedAutoStart} }); "
            "ConvertTo-Json -InputObject $r -Compress")
    try:
        sortie = recherche_taches.result()
        for x in json.loads(sortie or "[]"):
            e = element("tache", x["n"], x["c"], x["a"], chemin=x["p"])
            e["microsoft"] = e["microsoft"] or x["p"].startswith("\\Microsoft\\")
            liste.append(e)
    except (OSError, ValueError) as erreur:
        erreurs.append(str(erreur))
    try:
        sortie = recherche_services.result()
        for x in json.loads(sortie or "[]"):
            liste.append(element("service", x["n"], x["c"], True, differe=x["d"]))
    except (OSError, ValueError) as erreur:
        erreurs.append(str(erreur))
    # les services passés en Manuel ne sont plus « Auto » : on les reprend de la mémoire
    connus = {e["id"] for e in liste}
    liste += [{**m["element"], "actif": False} for i, m in lire_memoire().items()
              if i not in connus and m["element"]["type"] == "service"]
    return liste, erreurs


def lire_memoire():
    try:
        with open(MEMOIRE, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def ecrire_memoire(memoire):
    os.makedirs(os.path.dirname(MEMOIRE), exist_ok=True)
    # fichier temporaire puis remplacement : une coupure ne tronque pas la sauvegarde
    provisoire = MEMOIRE + ".tmp"
    with open(provisoire, "w", encoding="utf-8") as f:
        json.dump(memoire, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(provisoire, MEMOIRE)


def etat_initial(e):
    if e["type"] == "approuve":
        octets = valeurs(e["ruche"], APPROUVE + e["sous"]).get(e["nom"])
        return octets.hex() if octets else None
    if e["type"] == "store":
        return valeurs("HKCU", e["chemin"])["State"]
    return e["actif"]


def modifier(e, actif, original=None):
    """original est fourni seulement lors d'une annulation."""
    annulation = original is not None or (e["type"] == "approuve" and actif is None)
    if e["type"] == "approuve":
        with cle(e["ruche"], APPROUVE + e["sous"], True) as k:
            if annulation and original is None:
                winreg.DeleteValue(k, e["nom"])
            else:
                octets = bytes.fromhex(original) if annulation else (
                    bytes([2 if actif else 3]) + bytes(11))
                winreg.SetValueEx(k, e["nom"], 0, winreg.REG_BINARY, octets)
    elif e["type"] == "store":
        with cle("HKCU", e["chemin"], True) as k:
            winreg.SetValueEx(k, "State", 0, winreg.REG_DWORD,
                              original if annulation else (2 if actif else 1))
    elif e["type"] == "tache":
        verbe = "Enable" if actif else "Disable"
        powershell(f"{verbe}-ScheduledTask -TaskName $env:TN -TaskPath $env:TP | Out-Null",
                   TN=e["nom"], TP=e["chemin"])
    elif e["type"] == "service":
        mode = ("delayed-auto" if e.get("differe") else "auto") if actif else "demand"
        r = subprocess.run(["sc.exe", "config", e["nom"], "start=", mode], capture_output=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode:
            raise OSError(f"sc.exe : code {r.returncode}")


def appliquer(changements):
    memoire, erreurs = lire_memoire(), []
    for e, actif in changements:
        try:
            if e["id"] not in memoire:  # mémorisé AVANT de modifier
                memoire[e["id"]] = {"element": e, "original": etat_initial(e)}
                ecrire_memoire(memoire)
            modifier(e, actif)
        except OSError as erreur:
            erreurs.append(f"{e['nom']} : {erreur}")
    return erreurs


def annuler():
    memoire, erreurs = lire_memoire(), []
    for ident, m in list(memoire.items()):
        e, original = m["element"], m["original"]
        try:
            if e["type"] in ("approuve", "store"):
                modifier(e, None, original)
            else:
                modifier(e, original)
            del memoire[ident]
        except FileNotFoundError:
            del memoire[ident]  # la valeur n'existe déjà plus
        except OSError as erreur:
            erreurs.append(f"{e['nom']} : {erreur}")
    ecrire_memoire(memoire)
    return erreurs


class Analyse(QThread):
    fini = pyqtSignal(list, list)

    def run(self):
        try:
            self.fini.emit(*detecter())
        except Exception as e:
            self.fini.emit([], [str(e)])


class FenetreDemarrage(QDialog):
    def __init__(self, parent, langue):
        super().__init__(parent)
        self.langue, self.elements, self.lignes = langue, [], []
        self.setWindowTitle(t(langue, "op_startup"))
        self.resize(1000, 600)
        layout = QVBoxLayout(self)
        self.info = QLabel()
        layout.addWidget(self.info)
        self.masquer = QCheckBox(t(langue, "masquer_ms"))
        self.masquer.setChecked(True)
        self.masquer.toggled.connect(self.filtrer)
        layout.addWidget(self.masquer)
        self.arbre = QTreeWidget()
        self.arbre.setRootIsDecorated(False)
        self.arbre.setHeaderLabels(t(langue, "colonnes").split("|"))
        self.arbre.setSortingEnabled(True)
        layout.addWidget(self.arbre)
        bas = QHBoxLayout()
        self.boutons = []
        for texte, action in (("appliquer", self.valider), ("defaire", self.defaire),
                              ("actualiser", self.analyser), ("fermer", self.reject)):
            b = QPushButton(t(langue, texte))
            b.clicked.connect(action)
            bas.addWidget(b)
            self.boutons.append(b)
        layout.addLayout(bas)
        self.analyse = Analyse()
        self.analyse.fini.connect(self.remplir)
        self.analyser()

    def analyser(self):
        self.info.setText(t(self.langue, "recherche"))
        for b in self.boutons[:3]:
            b.setEnabled(False)
        self.arbre.clear()
        self.lignes = []
        self.analyse.start()

    def remplir(self, elements, erreurs):
        self.arbre.setSortingEnabled(False)
        for e in elements:
            sensible = SENSIBLE.search(f"{e['nom']} {e['editeur']} {e['fichier']}")
            ligne = QTreeWidgetItem([("⚠️ " if sensible else "") + e["nom"], e["editeur"],
                                     t(self.langue, "src_" + e["type"]), e["fichier"]])
            ligne.setToolTip(0, t(self.langue, "sensible") if sensible else "")
            ligne.setToolTip(3, e["fichier"])
            if e["type"] != "lecture":
                ligne.setCheckState(0, Qt.Checked if e["actif"] else Qt.Unchecked)
            self.arbre.addTopLevelItem(ligne)
            self.lignes.append((ligne, e))
        self.arbre.setSortingEnabled(True)
        self.arbre.sortItems(0, Qt.AscendingOrder)
        for i, largeur in enumerate((270, 180, 160)):
            self.arbre.setColumnWidth(i, largeur)
        self.filtrer()
        self.info.setText(t(self.langue, "erreurs") + " " + " ; ".join(erreurs)
                          if erreurs else t(self.langue, "aide_fenetre"))
        for b in self.boutons[:3]:
            b.setEnabled(True)

    def filtrer(self):
        for ligne, e in self.lignes:
            ligne.setHidden(self.masquer.isChecked() and e["microsoft"])

    def confirmer(self, texte):
        return QMessageBox.question(self, self.windowTitle(), texte,
                                    QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.No) == QMessageBox.Yes

    def valider(self):
        changements = [(e, ligne.checkState(0) == Qt.Checked) for ligne, e in self.lignes
                       if e["type"] != "lecture" and (ligne.checkState(0) == Qt.Checked) != e["actif"]]
        if not changements:
            return
        recap = "\n".join(f"{'☑' if a else '☐'} {e['nom']}" for e, a in changements)
        if self.confirmer(t(self.langue, "recap") + "\n\n" + recap):
            self.terminer(appliquer, changements)

    def defaire(self):
        if self.confirmer(t(self.langue, "confirmer_defaire")):
            self.terminer(annuler)

    def terminer(self, fonction, *arguments):
        try:
            erreurs = fonction(*arguments)
        except (OSError, ValueError) as e:  # fichier de mémoire illisible
            erreurs = [str(e)]
        QMessageBox.information(self, self.windowTitle(),
                                "\n".join(erreurs) or t(self.langue, "fait"))
        self.analyser()

    def done(self, resultat):
        self.analyse.wait()  # ne pas détruire un thread actif
        super().done(resultat)
