"""Niveaux de gravité des problèmes détectés."""
from langues import t

INFO, SURVEILLER, CRITIQUE = 1, 2, 3
ICONES = {CRITIQUE: "🔴", SURVEILLER: "🟠", INFO: "🔵"}

# signes relevés sur le disque ; les compteurs cumulés ne sont pas jugés critiques
SIGNES = {"signe_critique": CRITIQUE, "signe_reserve": CRITIQUE}


def marque(niveau, texte):
    """Remplace l'éventuel pictogramme de départ par celui du niveau."""
    for ancien in ("⚠️ ", "⏸ ", "💡 "):
        if texte.startswith(ancien):
            texte = texte[len(ancien):]
    return f"{ICONES[niveau]} {texte}"


def conseil(langue, niveaux):
    """Une ligne de conseil pour le niveau le plus élevé, ou rien."""
    return ["💡 " + t(langue, f"grav_{max(niveaux)}")] if niveaux else []
