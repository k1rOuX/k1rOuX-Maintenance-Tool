"""Fichier « hosts » et proxy : deux réglages de Windows qui peuvent détourner un site.

L'application les lit, explique et ouvre le bon endroit de Windows ; elle n'y change rien. Tout se
passe sur le PC : aucun nom de site n'est envoyé ni écrit dans le journal."""
import ctypes
import ipaddress
import os
import re
import socket
import sys
from urllib.parse import urlsplit

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

import affichage
import erreurs
import systeme
from demarrage import bulle, montrer_dans_explorateur, propre
from gravite import ICONES, INFO, SURVEILLER
from langues import entier, lisible, t

TAILLE_MAX = 64 * 1024 * 1024  # les plus longues listes anti-publicité font quelques Mo
MONTRES = 1000  # sites affichés dans la fenêtre, les plus importants d'abord
LONGUEUR = 80  # caractères gardés d'une adresse de proxy

# par importance : dans la fenêtre, l'ordre des lignes
REDIRIGE, SECURITE, LOCAL, BLOQUE = "redirige", "securite", "local", "bloque"
GENRES = REDIRIGE, SECURITE, LOCAL, BLOQUE

# réseau de la maison ou de l'entreprise, VPN compris ; is_private de Python contient aussi des
# adresses d'exemple, qui n'ont rien de local
RESEAUX_LOCAUX = [ipaddress.ip_network(r) for r in (
    "10.0.0.0/8", "100.64.0.0/10", "169.254.0.0/16", "172.16.0.0/12", "192.168.0.0/16",
    "fc00::/7", "fe80::/10")]
# ces noms ne peuvent pas être ceux d'un site public : un NAS, une imprimante, Docker…
NOM_LOCAL = re.compile(r"[^.]+|.+\.(local|localhost|localdomain|lan|home|home\.arpa|internal|"
                       r"intranet|corp|private|test)")
MISES_A_JOUR = re.compile(r"(.+\.)?(windowsupdate\.com|(windows)?update\.microsoft\.com|"
                          r"(wdcp|wdcpalt|definitionupdates|delivery\.mp)\.microsoft\.com)")
# le site de l'antivirus et ses mises à jour ; pas ses adresses de statistiques ou de publicité, que
# les listes anti-publicité bloquent souvent
ANTIVIRUS = re.compile(
    r"(www\.|(.+\.)?(live|down|up|def|dnl)[^.]*\.(.+\.)?)?"
    r"(avast|avg|avira|bitdefender|drweb|emsisoft|eset|f-secure|gdatasoftware|kaspersky|"
    r"kaspersky-labs|malwarebytes|mcafee|norton|pandasecurity|sophos|symantec|symantecliveupdate|"
    r"trendmicro|virustotal|withsecure)\.com")


# ---------- fichier « hosts » ----------

def dossier_hosts():
    return os.path.join(systeme.dossier_systeme(), "drivers", "etc")


def adresse_ip(texte):
    """Adresse lue comme le fait Windows, qui accepte aussi « 127.1 » ou « 0x7f000001 »."""
    try:
        ip = ipaddress.ip_address(texte)
    except ValueError:
        if ":" in texte or not texte[:1].isdigit():
            return None
        try:
            return ipaddress.IPv4Address(socket.inet_aton(texte))
        except OSError:
            return None
    return getattr(ip, "ipv4_mapped", None) or ip


def sans_issue(ip):
    """Rien ne répond à cette adresse, ou seulement ce PC : le site ne s'ouvre pas."""
    return (ip.is_loopback or ip.is_unspecified or ip.is_multicast
            or (ip.version == 4 and ip.is_reserved))


def classer(site, ip):
    bloque = sans_issue(ip)
    if NOM_LOCAL.fullmatch(site) and (bloque or any(ip in r for r in RESEAUX_LOCAUX)):
        return LOCAL
    if not bloque:
        return REDIRIGE
    return SECURITE if MISES_A_JOUR.fullmatch(site) or ANTIVIRUS.fullmatch(site) else BLOQUE


def analyser_hosts(octets):
    """[(genre, site, adresse)] sans doublon, dans l'ordre du fichier."""
    lues, entrees = {}, {}
    # les zéros : un fichier enregistré en UTF-16 ne doit pas passer pour vide
    for ligne in octets.replace(b"\0", b"").lstrip(b"\xef\xbb\xbf\xff\xfe").splitlines():
        adresse, *sites = ligne.partition(b"#")[0].decode("utf-8", "replace").split() or [""]
        if not sites:
            continue
        if adresse not in lues:  # une liste anti-publicité répète la même des milliers de fois
            lues[adresse] = adresse_ip(adresse)
        ip = lues[adresse]
        for site in sites if ip else ():
            site = site.lower().rstrip(".")
            if 0 < len(site) <= 255 and not adresse_ip(site):  # au-delà, ce n'est pas un site
                entrees[classer(site, ip), site, str(ip)] = None
    return list(entrees)


def lire_hosts():
    """(entrées, lecture complète). Sans ce fichier, Windows ne redirige rien."""
    try:
        with open(os.path.join(dossier_hosts(), "hosts"), "rb") as f:
            octets = f.read(TAILLE_MAX + 1)
    except FileNotFoundError:
        return [], True
    except OSError as e:
        erreurs.noter(f"Fichier hosts : {e!r}")
        return [], False
    return analyser_hosts(octets[:TAILLE_MAX]), len(octets) <= TAILLE_MAX


def compter(entrees, genre):
    """Nombre de sites : un même site peut avoir une adresse IPv4 et une adresse IPv6."""
    return len({site for g, site, _ in entrees if g == genre})


def au_nombre(langue, cle, n):
    return t(langue, cle + ("_un" if n == 1 else "_n"), n=entier(langue, n))


# ---------- proxy ----------

class _Proxy(ctypes.Structure):  # WINHTTP_CURRENT_USER_IE_PROXY_CONFIG
    _fields_ = [("detection", ctypes.c_int), ("script", ctypes.c_void_p),
                ("serveurs", ctypes.c_void_p), ("exceptions", ctypes.c_void_p)]


def lire_proxy():
    """(serveurs, script) du compte, vides sans proxy ; None si Windows ne répond pas."""
    if sys.platform != "win32":
        return "", ""
    try:
        # 0x800 : seulement dans System32, jamais à côté du .exe
        winhttp = ctypes.WinDLL("winhttp.dll", use_last_error=True, winmode=0x800)
        lu = _Proxy()
        if not winhttp.WinHttpGetIEProxyConfigForCurrentUser(ctypes.byref(lu)):
            return ("", "") if ctypes.get_last_error() == 2 else None  # 2 : aucun réglage
    except (OSError, AttributeError) as e:
        erreurs.noter(f"Proxy : {e!r}")
        return None
    textes = [ctypes.wstring_at(p) if p else "" for p in (lu.serveurs, lu.script)]
    for p in (lu.script, lu.serveurs, lu.exceptions):
        if p:
            ctypes.windll.kernel32.GlobalFree(ctypes.c_void_p(p))
    return tuple(textes)


def serveurs_proxy(texte):
    """« http=127.0.0.1:8080;https=127.0.0.1:8080 » -> [("127.0.0.1", "8080")]"""
    trouves = {}
    for morceau in re.split(r"[;\s]+", texte):
        # sans le protocole, ni un nom de compte et son mot de passe
        morceau = morceau.partition("=")[2] or morceau
        morceau = morceau.rpartition("://")[2].rpartition("@")[2].strip("/=")
        hote, _, port = morceau.rpartition(":")
        if not hote or not port.isdigit():
            hote, port = morceau, ""
        if hote:
            trouves[propre(hote)[:LONGUEUR], port[:5]] = None
    return list(trouves)


def origine_script(adresse):
    """Serveur du script, ou son nom de fichier : l'adresse entière peut contenir un nom de compte."""
    try:
        morceaux = urlsplit(adresse)
        hote = "" if morceaux.scheme == "file" else morceaux.hostname
    except ValueError:
        hote = ""
    return propre(hote or re.split(r"[\\/]", adresse.partition("?")[0])[-1])[:LONGUEUR] or "—"


# ---------- résultat dans « Diagnostic réseau » ----------

def examiner(langue):
    """(lignes du journal, réglages à vérifier : « hosts », « proxy »)."""
    lignes, a_voir = [], []

    def ajouter(icone, texte):
        lignes.append(f"{icone} {texte}")

    entrees, complet = lire_hosts()
    nombres = {genre: compter(entrees, genre) for genre in GENRES}
    for genre in (REDIRIGE, SECURITE):
        if nombres[genre]:
            ajouter(ICONES[SURVEILLER], au_nombre(langue, "hosts_" + genre, nombres[genre]))
    if not complet:
        ajouter(ICONES[SURVEILLER], t(langue, "hosts_illisible"))
    if nombres[BLOQUE]:
        ajouter(ICONES[INFO], au_nombre(langue, "hosts_bloque", nombres[BLOQUE]))
    if not lignes:
        ajouter("✅", t(langue, "hosts_rien"))
    if nombres[REDIRIGE] or nombres[SECURITE] or not complet:
        a_voir.append("hosts")

    reglage = lire_proxy()
    if reglage is None:
        ajouter(ICONES[INFO], t(langue, "proxy_illisible"))
    elif any(reglage):
        a_voir.append("proxy")
        serveurs, script = reglage
        if serveurs:
            ou = " ; ".join(lisible(langue, h) if not port
                            else t(langue, "proxy_ou", hote=lisible(langue, h), port=port)
                            for h, port in serveurs_proxy(serveurs)) or "—"
            ajouter(ICONES[SURVEILLER], t(langue, "proxy_actif", ou=ou))
        if script:
            ajouter(ICONES[SURVEILLER], t(langue, "proxy_script",
                                          ou=lisible(langue, origine_script(script))))
    else:
        ajouter("✅", t(langue, "proxy_aucun"))

    sens = ["• " + t(langue, "red_sens_" + cle) for cle, utile in (
        ("hosts", nombres[REDIRIGE]), ("securite", nombres[SECURITE]), ("proxy", "proxy" in a_voir))
        if utile]
    if sens:
        lignes += ["▸ " + t(langue, "red_sens"), *sens, "💡 " + t(langue, "red_conseil")]
    elif a_voir:  # fichier illisible, rien d'autre
        lignes.append("💡 " + t(langue, "conseil_reessayer"))
    return lignes, tuple(a_voir)


# ---------- fenêtre ----------

class Lecture(QThread):
    fini = pyqtSignal(list, bool)

    def run(self):
        try:
            self.fini.emit(*lire_hosts())
        except Exception as e:
            erreurs.noter(f"Fichier hosts : {e!r}")
            self.fini.emit([], False)


class FenetreHosts(QDialog):
    """Contenu du fichier, expliqué ligne par ligne. Rien ne s'y modifie."""

    def __init__(self, parent, langue):
        super().__init__(parent)
        self.langue = langue
        self.setWindowTitle(t(langue, "hosts_titre"))
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        affichage.dimensionner(self, 820, 460)
        disposition = QVBoxLayout(self)
        self.info, self.consigne = QLabel(), QLabel()
        self.consigne.setObjectName("consigne")
        for texte in (self.info, self.consigne):
            texte.setWordWrap(True)
            disposition.addWidget(texte)
        self.arbre = QTreeWidget()
        self.arbre.setRootIsDecorated(False)
        self.arbre.setUniformRowHeights(True)
        affichage.defiler_au_doigt(self.arbre)
        self.arbre.setHeaderLabels(t(langue, "hosts_colonnes").split("|"))
        disposition.addWidget(self.arbre)
        bas = QHBoxLayout()
        self.boutons = {}
        for cle, action in (("ouvrir_dossier", self.ouvrir), ("actualiser", self.lire),
                            ("fermer", self.reject)):
            bouton = self.boutons[cle] = QPushButton(t(langue, cle))
            bouton.setAutoDefault(False)
            bouton.clicked.connect(action)
            bas.addWidget(bouton)
            if cle == "ouvrir_dossier":
                bas.addStretch()  # l'action à gauche, le reste à droite
        disposition.addLayout(bas)
        self.boutons["fermer"].setDefault(True)
        self.lecture = Lecture()
        self.lecture.fini.connect(self.remplir)
        self.lire()

    def lire(self):
        self.info.setText(t(self.langue, "recherche"))
        self.consigne.hide()
        self.boutons["actualiser"].setEnabled(False)
        self.arbre.clear()
        self.lecture.start()

    def remplir(self, entrees, complet):
        def brut(texte, prete=propre):  # écrit par un autre programme
            return lisible(self.langue, prete(texte))

        entrees = sorted(entrees, key=lambda e: GENRES.index(e[0]))  # garde l'ordre du fichier
        for genre, site, adresse in entrees[:MONTRES]:
            alerte = "⚠️ " if genre in (REDIRIGE, SECURITE) else ""
            ligne = QTreeWidgetItem([alerte + brut(site), brut(adresse),
                                     t(self.langue, "hosts_est_" + genre)])
            ligne.setToolTip(0, brut(site, bulle))
            self.arbre.addTopLevelItem(ligne)
        for i, largeur in enumerate((270, 150)):
            self.arbre.setColumnWidth(i, largeur)

        infos = [t(self.langue, "hosts_info")]
        if len(entrees) > MONTRES:
            infos.append(t(self.langue, "hosts_reste", n=entier(self.langue, MONTRES),
                           total=entier(self.langue, len(entrees))))
        elif complet and not entrees:
            infos.append(t(self.langue, "hosts_vide"))
        self.info.setText("\n".join(infos))
        avis = []
        if rediriges := compter(entrees, REDIRIGE):
            avis.append(au_nombre(self.langue, "hosts_avis", rediriges))
        if compter(entrees, SECURITE):
            avis.append(t(self.langue, "hosts_avis_securite"))
        if not complet:
            avis.append(t(self.langue, "hosts_illisible"))
        self.consigne.setText("\n".join("⚠️ " + a for a in avis))
        self.consigne.setVisible(bool(avis))
        self.boutons["actualiser"].setEnabled(True)

    def ouvrir(self):
        try:
            montrer_dans_explorateur(os.path.join(dossier_hosts(), "hosts"))
        except OSError as e:
            erreurs.noter(f"Dossier du fichier hosts : {e!r}")

    def done(self, resultat):
        affichage.laisser_finir(self.lecture)
        super().done(resultat)
