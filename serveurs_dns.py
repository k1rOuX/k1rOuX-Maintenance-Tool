"""Serveurs DNS : liste proposée selon le pays, test réel de chaque adresse,
lecture du réglage de Windows, changement et retour arrière."""
import ipaddress
import json
import os
import re
import socket
import struct
import time
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor

import originaux
from langues import t

CATEGORIES = ("sans", "secu", "pub", "famille")
DOMAINES = ("www.microsoft.com", "example.com")

# zone : None (partout), "europe", "russie" ou "chine"
# FDN n'est pas proposé : ses résolveurs classiques sont réservés à ses membres
# genre : ce que le nom affiché ajoute à la marque (None si le service n'annonce rien) ;
# bloque : tout ce que le service annonce bloquer sur son propre site, et rien d'autre, ou la
# phrase à afficher s'il ne bloque rien (sources relues le 30 décembre 2026)
Fournisseur = namedtuple(
    "Fournisseur", "id marque genre categorie v4 v6 bloque avantage inconvenient zone")
MENACES = ("malveillants", "hameconnage")
# pourquoi un service peut rester muet, quand son fournisseur l'a annoncé
# (https://quad9.net/news/blog/au-revoir-france/ et
# https://blog.cloudflare.com/1111-withdrawal-from-belgium/, relus le 2 janvier 2027)
# Cloudflare n'a rien annoncé pour 1.1.1.2 et 1.1.1.3 : muets, ils restent sans explication
RAISONS = {"quad9": "dns_quad9_france", "cloudflare": "dns_cloudflare_belgique"}

FOURNISSEURS = (
    Fournisseur("cloudflare", "Cloudflare", "sans", "sans", ("1.1.1.1", "1.0.0.1"),
                ("2606:4700:4700::1111", "2606:4700:4700::1001"),
                "dns_rien", "av_rapide", "in_societe", None),
    Fournisseur("google", "Google", "sans", "sans", ("8.8.8.8", "8.8.4.4"),
                ("2001:4860:4860::8888", "2001:4860:4860::8844"),
                "dns_rien_sauf", "av_fiable", "in_google", None),
    Fournisseur("adguard_brut", "AdGuard", "sans", "sans", ("94.140.14.140", "94.140.14.141"),
                ("2a10:50c0::1:ff", "2a10:50c0::2:ff"),
                "dns_rien", None, "in_societe", None),
    Fournisseur("dns4eu_brut", "DNS4EU", "sans", "sans", ("86.54.11.100", "86.54.11.200"),
                ("2a13:1001::86:54:11:100", "2a13:1001::86:54:11:200"),
                "dns_rien", "av_europe", "in_recent", "europe"),
    Fournisseur("yandex", "Yandex", "sans", "sans", ("77.88.8.8", "77.88.8.1"),
                ("2a02:6b8::feed:ff", "2a02:6b8:0:1::feed:ff"),
                "dns_rien", "av_proche", "in_russe", "russie"),
    Fournisseur("alidns", "AliDNS", None, "sans", ("223.5.5.5", "223.6.6.6"),
                ("2400:3200::1", "2400:3200:baba::1"),
                "dns_rien_annonce", "av_proche", "in_chine", "chine"),
    Fournisseur("dnspod", "DNSPod", None, "sans", ("119.29.29.29",),
                ("2402:4e00::",),
                "dns_rien_annonce", "av_proche", "in_chine", "chine"),

    Fournisseur("cloudflare_secu", "Cloudflare", "secu", "secu", ("1.1.1.2", "1.0.0.2"),
                ("2606:4700:4700::1112", "2606:4700:4700::1002"),
                MENACES, "av_rapide", "in_tort", None),
    Fournisseur("quad9", "Quad9", "secu", "secu", ("9.9.9.9", "149.112.112.112"),
                ("2620:fe::fe", "2620:fe::9"),
                MENACES + ("botnets",), None, "in_tort", None),
    Fournisseur("dns4eu_secu", "DNS4EU", "secu", "secu", ("86.54.11.1", "86.54.11.201"),
                ("2a13:1001::86:54:11:1", "2a13:1001::86:54:11:201"),
                MENACES + ("botnets",), "av_europe", "in_recent", "europe"),
    Fournisseur("cleanbrowsing_secu", "CleanBrowsing", "secu", "secu",
                ("185.228.168.9", "185.228.169.9"), ("2a0d:2a00:1::2", "2a0d:2a00:2::2"),
                MENACES + ("botnets", "spam"), None, "in_societe", None),
    Fournisseur("yandex_secu", "Yandex", "secu", "secu", ("77.88.8.88", "77.88.8.2"),
                ("2a02:6b8::feed:bad", "2a02:6b8:0:1::feed:bad"),
                MENACES + ("botnets",), "av_proche", "in_russe", "russie"),

    Fournisseur("adguard", "AdGuard", "pub", "pub", ("94.140.14.14", "94.140.15.15"),
                ("2a10:50c0::ad1:ff", "2a10:50c0::ad2:ff"),
                MENACES + ("pub", "pisteurs"), None, "in_casse", None),
    Fournisseur("dns4eu_pub", "DNS4EU", "pub", "pub", ("86.54.11.13", "86.54.11.213"),
                ("2a13:1001::86:54:11:13", "2a13:1001::86:54:11:213"),
                MENACES + ("botnets", "pub", "pisteurs"), "av_europe", "in_casse", "europe"),
    # https://controld.com/free-dns et https://controld.com/blog/control-d-vs-quad9/, lus le 2 janvier 2027
    Fournisseur("controld_pub", "Control D", "pub", "pub", ("76.76.2.2", "76.76.10.2"),
                ("2606:1a40::2", "2606:1a40:1::2"),
                MENACES + ("pub", "pisteurs"), None, "in_casse", None),

    Fournisseur("cloudflare_famille", "Cloudflare", "famille", "famille", ("1.1.1.3", "1.0.0.3"),
                ("2606:4700:4700::1113", "2606:4700:4700::1003"),
                MENACES + ("adultes",), "av_rapide", "in_strict", None),
    Fournisseur("adguard_famille", "AdGuard", "famille_pub", "famille",
                ("94.140.14.15", "94.140.15.16"), ("2a10:50c0::bad1:ff", "2a10:50c0::bad2:ff"),
                MENACES + ("adultes", "pub", "pisteurs"), "av_recherche", "in_casse", None),
    Fournisseur("dns4eu_famille", "DNS4EU", "famille", "famille", ("86.54.11.12", "86.54.11.212"),
                ("2a13:1001::86:54:11:12", "2a13:1001::86:54:11:212"),
                MENACES + ("botnets", "adultes", "violence", "drogues"),
                "av_europe", "in_recent", "europe"),
    Fournisseur("dns4eu_famille_pub", "DNS4EU", "famille_pub", "famille",
                ("86.54.11.11", "86.54.11.211"),
                ("2a13:1001::86:54:11:11", "2a13:1001::86:54:11:211"),
                MENACES + ("botnets", "adultes", "violence", "drogues", "pub", "pisteurs"),
                "av_europe", "in_casse", "europe"),
    Fournisseur("cleanbrowsing_famille", "CleanBrowsing", "famille", "famille",
                ("185.228.168.168", "185.228.169.168"), ("2a0d:2a00:1::", "2a0d:2a00:2::"),
                MENACES + ("adultes", "mixtes", "vpn"), "av_recherche", "in_strict", None),
    Fournisseur("yandex_famille", "Yandex", "famille", "famille", ("77.88.8.7", "77.88.8.3"),
                ("2a02:6b8::feed:a11", "2a02:6b8:0:1::feed:a11"),
                MENACES + ("botnets", "adultes"), "av_proche", "in_russe", "russie"),
)

ZONES = {
    "europe": frozenset("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT "
                        "RO SK SI ES SE IS LI NO CH GB GF GP MQ RE YT MF".split()),
    "russie": frozenset(("RU", "BY")),
    "chine": frozenset(("CN",)),
}


def pays():
    """Réglage « Pays ou région » de Windows (deux lettres), sans rien envoyer."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Control Panel\International\Geo") as cle:
            return str(winreg.QueryValueEx(cle, "Name")[0]).upper()
    except (ImportError, OSError):
        return ""


def fournisseurs(code):
    return [f for f in FOURNISSEURS if f.zone is None or code in ZONES[f.zone]]


def nom_complet(langue, marque, genre):
    """« DNS4EU (anti-malveillants) » : deux variantes d'une marque ne se confondent pas."""
    return f"{marque} ({t(langue, 'dns_cat_' + genre)})" if genre else marque


def blocage(langue, bloque):
    """Tout ce que le service annonce bloquer, avec les mêmes mots pour tous."""
    if isinstance(bloque, str):
        return t(langue, bloque)
    virgule = {"zh": "、", "ja": "、", "ar": "، "}.get(langue, ", ")
    return t(langue, "dns_bloque",
             liste=virgule.join(t(langue, "dns_b_" + quoi) for quoi in bloque))


def seconde_adresse(code):
    """Seconde adresse de contrôle d'Internet, si 1.1.1.1 ne répond pas."""
    if code in ZONES["chine"]:
        return "223.5.5.5"
    return "77.88.8.8" if code in ZONES["russie"] else "8.8.8.8"


def references(code):
    """Serveurs témoins (IPv4, IPv6) : s'ils répondent, le DNS n'est pas filtré."""
    ids = ["cloudflare", "google"]
    ids += ["alidns"] if code in ZONES["chine"] else []
    ids += ["yandex"] if code in ZONES["russie"] else []
    choisis = [f for f in FOURNISSEURS if f.id in ids]
    return [f.v4[0] for f in choisis], [f.v6[0] for f in choisis]


# ---------- test d'un serveur ----------

def requete(identifiant, nom):
    """Question DNS « adresse IPv4 de ce nom »."""
    question = b"".join(bytes([len(p)]) + p.encode("ascii") for p in nom.split("."))
    return (struct.pack(">6H", identifiant, 0x0100, 1, 0, 0, 0)
            + question + b"\0" + struct.pack(">2H", 1, 1))


def reponse_valide(donnees, identifiant):
    """Une vraie réponse : sans erreur et avec au moins une adresse. Un refus
    (service retiré d'un pays, par exemple) ne compte pas."""
    if len(donnees) < 12:
        return False
    recu, drapeaux, _, reponses = struct.unpack(">4H", donnees[:8])
    return (recu == identifiant and bool(drapeaux & 0x8000)
            and not drapeaux & 0x000F and reponses > 0)


def interroger(serveur, domaines=DOMAINES, delai=1.5, port=53):
    """Temps de réponse en millisecondes, ou None. Interroge ce serveur et lui seul,
    sans passer par le cache de Windows."""
    for nom in domaines:
        identifiant = int.from_bytes(os.urandom(2), "big")
        try:
            famille, _, _, _, adresse = socket.getaddrinfo(
                serveur, port, type=socket.SOCK_DGRAM, flags=socket.AI_NUMERICHOST)[0]
            with socket.socket(famille, socket.SOCK_DGRAM) as prise:
                prise.settimeout(delai)
                prise.connect(adresse)
                debut = time.monotonic()
                prise.send(requete(identifiant, nom))
                donnees = prise.recv(4096)
        except OSError:
            continue
        if reponse_valide(donnees, identifiant):
            return max(1, round((time.monotonic() - debut) * 1000))
    return None


def tester(serveurs):
    """{adresse: millisecondes ou None}, tous les serveurs en même temps."""
    uniques = list(dict.fromkeys(serveurs))
    if not uniques:
        return {}
    with ThreadPoolExecutor(max_workers=min(32, len(uniques))) as groupe:
        return dict(zip(uniques, groupe.map(interroger, uniques)))


# ---------- réglage de Windows ----------

# cartes reliées à une box : une carte déconnectée peut garder une passerelle
# (Status vide, connexion PPP par exemple : la carte est conservée)
# avec Ethernet et Wi-Fi ensemble, celle dont Windows se sert en premier : la priorité la plus basse
CARTES = ("Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and "
          "$_.NetAdapter.Status -notin 'Disconnected','Disabled','Not Present' } | "
          "Sort-Object { ($_.IPv4DefaultGateway | ForEach-Object { "
          "$_.RouteMetric + $_.InterfaceMetric } | Measure-Object -Minimum).Minimum }")

SCRIPT_CONFIG = r"""$c = CARTES | Select-Object -First 1
if ($c) {
  $i = $c.InterfaceIndex
  $g = "$($c.NetAdapter.InterfaceGuid)"
  $p = 'HKLM:\SYSTEM\CurrentControlSet\Services\{0}\Parameters\Interfaces\{1}'
  $r4 = Get-ItemProperty ($p -f 'Tcpip', $g) -ErrorAction SilentlyContinue
  $r6 = Get-ItemProperty ($p -f 'Tcpip6', $g) -ErrorAction SilentlyContinue
  $vpn = [bool](Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' -and $_.InterfaceDescription -match 'VPN|TAP-|Wintun|WireGuard|AnyConnect|Fortinet|PANGP' }) -or [bool](Get-VpnConnection -ErrorAction SilentlyContinue | Where-Object ConnectionStatus -eq 'Connected')
  'cfg|' + (@{ guid = $g; indice = $i; carte = "$($c.InterfaceAlias)"
    v4 = @((Get-DnsClientServerAddress -InterfaceIndex $i -AddressFamily IPv4).ServerAddresses)
    v6 = @((Get-DnsClientServerAddress -InterfaceIndex $i -AddressFamily IPv6).ServerAddresses)
    fixe4 = "$($r4.NameServer)"; fixe6 = "$($r6.NameServer)"; dhcp4 = "$($r4.DhcpNameServer)"
    vpn = $vpn; domaine = [bool](Get-CimInstance Win32_ComputerSystem).PartOfDomain
  } | ConvertTo-Json -Compress).Replace('%', '\u0025')
}""".replace("CARTES", CARTES)


def _liste(texte):
    return [a for a in re.split(r"[,;\s]+", texte or "") if a]


def lire_config(sortie):
    """Réglage de la carte reliée à la box, ou None s'il n'a pas pu être lu."""
    ligne = next((l for l in sortie.splitlines() if l.startswith("cfg|")), None)
    if ligne is None:
        return None
    try:
        brut = json.loads(ligne[4:])
        v6 = []
        for a in brut["v6"]:
            if not a or a.lower().startswith("fec0:"):  # valeurs d'attente de Windows
                continue
            if a.lower().startswith("fe80") and "%" not in a:  # adresse de la box
                a = f"{a}%{int(brut['indice'])}"
            v6.append(a)
        return {"guid": brut["guid"], "carte": brut["carte"],
                "v4": [a for a in brut["v4"] if a], "v6": v6,
                "fixe4": _liste(brut["fixe4"]), "fixe6": _liste(brut["fixe6"]),
                "dhcp4": _liste(brut["dhcp4"]),
                "vpn": bool(brut["vpn"]), "domaine": bool(brut["domaine"])}
    except (ValueError, KeyError, TypeError):
        return None


def _locale(adresse):
    """Adresse IPv6 du réseau local : joignable même sans Internet en IPv6."""
    ip = ipaddress.ip_address(adresse.split("%")[0])
    return ip.is_link_local or ip in ipaddress.ip_network("fc00::/7")


def analyser(config, code, sonde=None):
    """Interroge chaque DNS configuré et les serveurs témoins. « etat » : True si
    un DNS configuré répond, False s'ils sont tous muets alors que les témoins
    répondent, None si rien ne permet de conclure. « inactifs » : DNS IPv6 réglés
    à la main mais que Windows n'utilise pas (IPv6 désactivé sur la carte)."""
    temoins4, temoins6 = references(code)
    configures = config["v4"] + config["v6"]
    resultats = (sonde or tester)(configures + temoins4 + temoins6)
    ipv6 = any(resultats.get(a) is not None for a in temoins6)
    testables = [a for a in configures if ":" not in a or ipv6 or _locale(a)
                 or resultats.get(a) is not None]
    mesures = [(a, resultats.get(a)) for a in testables]
    temoins_ok = any(resultats.get(a) is not None for a in temoins4 + temoins6)
    if any(ms is not None for _, ms in mesures):
        etat = True
    else:
        etat = False if mesures and temoins_ok else None
    return {"etat": etat, "mesures": mesures, "ipv6": ipv6, "temoins_ok": temoins_ok,
            "muets": [a for a, ms in mesures if ms is None],
            "non_testes": [a for a in configures if a not in testables],
            "inactifs": [] if config["v6"] else list(config["fixe6"])}


def regler_ipv6(config, ipv6):
    """Faut-il aussi écrire les adresses IPv6 ? Oui avec Internet en IPv6, ou pour
    remplacer un DNS IPv6 saisi à la main que Windows utilise."""
    return ipv6 or bool(config["v6"] and config["fixe6"])


def propositions(config, code, ipv6, sonde=None):
    """Choix proposés, chacun testé : « ms » vaut None s'il ne répond pas."""
    liste = fournisseurs(code)
    ecrit6 = regler_ipv6(config, ipv6)
    adresses = [a for f in liste for a in f.v4 + (f.v6 if ipv6 else ())]
    resultats = (sonde or tester)(adresses + config["dhcp4"])

    def meilleur(groupe):
        temps = [resultats[a] for a in groupe if resultats.get(a) is not None]
        return min(temps) if temps else None

    choix = [{"id": f.id, "marque": f.marque, "genre": f.genre, "categorie": f.categorie,
              "bloque": f.bloque, "avantage": f.avantage, "inconvenient": f.inconvenient,
              "adresses": list(f.v4 + (f.v6 if ecrit6 else ())),
              "ms": meilleur(f.v4 + (f.v6 if ipv6 else ()))} for f in liste]
    # si tout est muet, la panne est ailleurs : cette raison ne s'affiche pas
    repond = any(c["ms"] is not None for c in choix)
    for c in choix:
        c["raison"] = RAISONS.get(c["id"]) if repond and c["ms"] is None else None
    # adresses de la box inconnues : le choix reste possible, le contrôle tranchera
    auto = {"ms": meilleur(config["dhcp4"]), "possible": True}
    if config["dhcp4"] and auto["ms"] is None:
        auto["possible"] = False
    return {"auto": auto, "choix": choix}


def choix_actuel(config):
    """Identifiant du choix déjà en place, ou None s'il n'est pas dans la liste."""
    if not config["fixe4"] and not config["fixe6"]:
        return "auto"
    premier = config["v4"][0] if config["v4"] else None
    return next((f.id for f in FOURNISSEURS if premier in f.v4), None)


def adresses_de(identifiant, ipv6):
    """Adresses à appliquer pour un choix ; [] pour « automatique »."""
    if identifiant == "auto":
        return []
    f = next(f for f in FOURNISSEURS if f.id == identifiant)
    return list(f.v4 + (f.v6 if ipv6 else ()))


def script_reglage(guid, adresses, automatique):
    """Script PowerShell qui règle les DNS d'une carte puis vérifie la résolution.
    Les valeurs sont contrôlées avant d'être écrites dans la commande."""
    if not re.fullmatch(r"\{[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\}", guid):
        raise ValueError("carte réseau non reconnue")
    for a in adresses:
        ipaddress.ip_address(a.split("%")[0])
        if not re.fullmatch(r"[0-9A-Fa-f:.]+(%\d+)?", a):
            raise ValueError("adresse non reconnue")
    lignes = ["try {",
              f"$a = Get-NetAdapter | Where-Object InterfaceGuid -eq '{guid}'",
              "$i = $a.ifIndex",
              "if (-not $i) { throw 'carte introuvable' }"]
    if automatique:
        lignes.append("Set-DnsClientServerAddress -InterfaceIndex $i "
                      "-ResetServerAddresses -ErrorAction Stop")
    # une commande par famille : l'une ne touche pas au réglage de l'autre
    for ipv6 in (False, True):
        liste = ",".join(f"'{a}'" for a in adresses if (":" in a) is ipv6)
        if not liste:
            continue
        commande = ("Set-DnsClientServerAddress -InterfaceIndex $i "
                    f"-ServerAddresses ({liste}) -ErrorAction Stop")
        if ipv6:  # un refus n'est pas un échec si l'IPv6 est désactivé sur la carte
            commande = (f"try {{ {commande} }} catch {{ if ((Get-NetAdapterBinding "
                        "-Name $a.Name -ComponentID ms_tcpip6 -ErrorAction "
                        "SilentlyContinue).Enabled) { throw } }")
        lignes.append(commande)
    lignes += ["Clear-DnsClientCache", "'regle|1'", "} catch { \"$_\"; 'regle|0' }",
               "Start-Sleep -Seconds 1",
               "try { Resolve-DnsName 'www.microsoft.com' -DnsOnly -NoHostsFile "
               "-ErrorAction Stop | Out-Null; 'resolu|1' } catch { 'resolu|0' }"]
    return "\n".join(lignes)


# ---------- réglages enregistrés avant changement ----------

def chemin_sauvegarde():
    """Fichier des versions précédentes ; originaux.py garde maintenant ces réglages dans le registre."""
    return os.path.join(os.environ.get("LOCALAPPDATA", "."), "k1rOuX", "dns_precedent.json")


CARTES_CONNUES = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"


def carte_retiree(guid):
    """Vrai si Windows ne connaît plus cette carte. Une carte USB seulement débranchée garde sa
    clé : son réglage reste à remettre. Dans le doute, faux."""
    if not re.fullmatch(r"\{[0-9A-Fa-f-]{36}\}", guid):
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f"{CARTES_CONNUES}\\{guid}"):
            return False
    except FileNotFoundError:
        return True
    except (ImportError, OSError):
        return False


def _valide(reglage):
    return (isinstance(reglage, dict)
            and all(isinstance(reglage.get(c), list) for c in ("fixe4", "fixe6")))


def proteger():
    originaux.proteger(chemin_sauvegarde(), _valide)


def sauvegardes():
    """{carte : réglage d'avant le premier changement}. originaux.Abimes s'il est illisible."""
    return originaux.lire_protege(chemin_sauvegarde(), _valide)


def abimees():
    """Vrai si les réglages d'origine ont existé mais ne peuvent plus être lus."""
    try:
        sauvegardes()
    except originaux.Abimes:
        return True
    return False


def _ecrire(contenu):
    try:
        originaux.ecrire_protege(chemin_sauvegarde(), contenu)
    except OSError:
        return False
    return True


def _memes_adresses(a, b):
    """Compare des adresses et non leur écriture : « feed:0ff » et « feed:ff » sont la même."""
    def formes(adresses):
        resultat = set()
        for adresse in adresses:
            try:
                resultat.add(str(ipaddress.ip_address(adresse)))
            except ValueError:
                resultat.add(adresse)
        return resultat
    return formes(a) == formes(b)


def a_restaurer(config=None):
    """Vrai si un réglage d'origine diffère du réglage en place : lu dans Windows pour la
    carte de config, sinon le dernier que l'application a appliqué."""
    try:
        contenu = sauvegardes()
    except originaux.Abimes:
        return False
    for guid, reglage in contenu.items():
        if config and config["guid"] == guid:
            en_place = config["fixe4"] + config["fixe6"]
        else:
            en_place = reglage.get("applique")
        if en_place is None or not _memes_adresses(en_place, reglage["fixe4"] + reglage["fixe6"]):
            return True
    return False


def _deja_garde(contenu, config):
    """Réglage d'origine conservé au prochain changement, ou None si celui en place, modifié
    depuis dans Windows ou jamais enregistré, le devient."""
    ancien = contenu.get(config["guid"])
    if ancien and _memes_adresses(ancien.get("applique", ()), config["fixe4"] + config["fixe6"]):
        return ancien
    return None


def adresses_appliquees(identifiant, ipv6, config):
    """Adresses fixes en place après ce choix : sans IPv6, celles déjà fixées restent."""
    adresses = adresses_de(identifiant, ipv6)
    return adresses if ipv6 or identifiant == "auto" else adresses + config["fixe6"]


def origine(config, identifiants, ipv6):
    """(un réglage d'origine est déjà gardé, choix de la liste qui ramènent à l'origine)."""
    try:
        ancien = _deja_garde(sauvegardes(), config)
    except originaux.Abimes:
        ancien = None
    reglage = ancien or config
    adresses = reglage["fixe4"] + reglage["fixe6"]
    return ancien is not None, [i for i in identifiants if _memes_adresses(
        adresses_appliquees(i, ipv6, config), adresses)]


def sauvegarder(config):
    """Enregistre le réglage d'origine. Un second changement par l'appli ne l'écrase
    pas ; un réglage modifié depuis dans Windows devient le nouvel original."""
    try:
        contenu = originaux.reprendre_protege(chemin_sauvegarde(), _valide)
    except OSError:  # les réglages abîmés n'ont pas pu être mis de côté
        return False
    if _deja_garde(contenu, config):
        return True
    contenu[config["guid"]] = {"carte": config["carte"], "fixe4": config["fixe4"],
                               "fixe6": config["fixe6"],
                               "applique": config["fixe4"] + config["fixe6"]}
    return _ecrire(contenu)


def noter_applique(guid, adresses):
    """Retient le réglage fixe désormais en place. Si c'est celui d'origine, il n'y a plus
    rien à restaurer : il est oublié."""
    contenu = {} if abimees() else sauvegardes()
    reglage = contenu.get(guid)
    if reglage is None:
        return
    if _memes_adresses(adresses, reglage["fixe4"] + reglage["fixe6"]):
        del contenu[guid]
    else:
        reglage["applique"] = adresses
    _ecrire(contenu)


def oublier(guid):
    contenu = sauvegardes()
    if contenu.pop(guid, None) is not None:
        _ecrire(contenu)
