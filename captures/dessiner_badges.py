"""Badges des README (version et téléchargement) : python captures/dessiner_badges.py

À lancer après un changement de version.py, d'un double-clic par exemple : les trois images de
captures/badges sont redessinées sur place, avec le bon numéro. « Captures » les crée aussi, dans
le dossier « readme ». Un test compare celles du dépôt à ce que donne ce script.
Rien d'autre n'est modifié, et ce fichier n'est jamais dans le .exe."""
import math
import os
import sys

sys.dont_write_bytecode = True
ICI = os.path.dirname(os.path.abspath(__file__))

TELECHARGEMENT = """\
<svg xmlns="http://www.w3.org/2000/svg" width="{largeur}" height="48" role="img" aria-label="{texte}">
<rect width="{largeur}" height="48" rx="8" fill="#7b2cb5"/>
<path d="M34 14V27M28 21.5L34 27.5L40 21.5M26 33.5H42" fill="none" stroke="#fff" stroke-width="2.4" \
stroke-linecap="round" stroke-linejoin="round"/>
<text x="56" y="30" fill="#fff" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="17" \
font-weight="600" textLength="{longueur}">{texte}</text>
</svg>
"""

VERSION = """\
<svg xmlns="http://www.w3.org/2000/svg" width="{largeur}" height="20" role="img" \
aria-label="version: {texte}">
<clipPath id="r"><rect width="{largeur}" height="20" rx="3"/></clipPath>
<g clip-path="url(#r)"><rect width="51" height="20" fill="#555"/>\
<rect x="51" width="{droite}" height="20" fill="#007ec6"/></g>
<g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">
<text x="25.5" y="15" fill="#010101" fill-opacity=".3" textLength="41" aria-hidden="true">version</text>\
<text x="25.5" y="14" textLength="41">version</text>
<text x="{milieu}" y="15" fill="#010101" fill-opacity=".3" textLength="{longueur}" \
aria-hidden="true">{texte}</text><text x="{milieu}" y="14" textLength="{longueur}">{texte}</text>
</g>
</svg>
"""


def telechargement(texte, longueur):
    return TELECHARGEMENT.format(texte=texte, longueur=longueur, largeur=longueur + 84)


def version(numero):
    """Largeurs des lettres de Verdana, en 11 pixels : « v » 6,5, un chiffre 7, un point 4."""
    longueur = math.ceil(6.5 + sum(4 if signe == "." else 6.99 for signe in numero))
    droite = longueur + 10
    return VERSION.format(texte=f"v{numero}", longueur=longueur, droite=droite,
                          largeur=51 + droite, milieu=51 + droite / 2)


def badges(numero):
    """{fichier : contenu}"""
    return {"version.svg": version(numero),
            "telecharger.svg": telechargement("Télécharger pour Windows", 210),
            "download.svg": telechargement("Download for Windows", 182)}


def ecrire(dossier, numero):
    os.makedirs(dossier, exist_ok=True)
    images = badges(numero)
    for nom, contenu in images.items():
        with open(os.path.join(dossier, nom), "w", encoding="utf-8", newline="\n") as fichier:
            fichier.write(contenu)
    return list(images)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(ICI))
    from version import VERSION as NUMERO
    print(f"Badges redessinés pour la v{NUMERO} : "
          + ", ".join(ecrire(os.path.join(ICI, "badges"), NUMERO)))
    if sys.stdin and sys.stdin.isatty():  # double-clic : laisser le temps de lire
        input("Entrée pour fermer.")
