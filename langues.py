"""Textes de l'application en français et en anglais."""

import re

# clé : (français, anglais)
from traductions import AUTRES, NOUVEAUX

TEXTES = {
    "si_mac": ("Adresse MAC", "MAC address"),
    "laiton": ("Laiton", "Brass"),
    "phosphore": ("Phosphore", "Phosphor"),
    "ocean": ("Océan", "Ocean"),
    "violet": ("Nuit violette", "Violet night"),
    "sepia": ("Sépia", "Sepia"),
    "cx": ("CX tribute", "CX tribute"),
    'op_delete': ('🗑 Choisir des fichiers à supprimer…', '🗑 Choose files to delete…'),
    'avis_suppr': ("Les plus gros fichiers hors dossiers système (100 au maximum). Ne cochez que ce que vous reconnaissez : un gros fichier peut être un document, une machine virtuelle ou les données d'un logiciel.", 'Largest files outside system folders (100 at most). Only tick what you recognise: a large file may be a document, a virtual machine or application data.'),
    'par_corbeille': ("Envoyer à la corbeille (récupérable ; la vider pour libérer l'espace)", 'Send to the recycle bin (recoverable; empty it to free space)'),
    'supprimer': ('Supprimer…', 'Delete…'),
    'selection': ('Sélection : {n} fichier(s), {taille}', 'Selected: {n} file(s), {taille}'),
    'confirmer_corbeille': ('Envoyer {n} fichier(s) ({taille}) à la corbeille ?', 'Send {n} file(s) ({taille}) to the recycle bin?'),
    'confirmer_suppr': ('Supprimer DÉFINITIVEMENT {n} fichier(s) ({taille}) ? Impossible à annuler.', 'PERMANENTLY delete {n} file(s) ({taille})? This cannot be undone.'),
    'corbeille_ok': ("{n} fichier(s) envoyé(s) à la corbeille ({taille}). Videz la corbeille pour libérer l'espace.", '{n} file(s) sent to the recycle bin ({taille}). Empty the bin to free space.'),
    'suppr_ok': ('{n} fichier(s) supprimé(s) définitivement, {taille} libérés.', '{n} file(s) permanently deleted, {taille} freed.'),
    'si_systeme': ('Système', 'System'),
    'si_materiel': ('Matériel', 'Hardware'),
    'si_reseau': ('Réseau et sécurité', 'Network and security'),
    'si_os': ('Windows', 'Windows'),
    'si_version': ('Version', 'Version'),
    'si_installe': ('Installé le', 'Installed on'),
    'si_allume': ('Allumé depuis', 'Up for'),
    'si_nom': ('Nom du PC', 'PC name'),
    'si_cpu': ('Processeur', 'Processor'),
    'si_carte': ('Carte mère', 'Motherboard'),
    'si_bios': ('BIOS', 'BIOS'),
    'si_memoire': ('Mémoire libre / totale', 'Memory free / total'),
    'si_barrette': ('Barrette', 'Memory module'),
    'si_gpu': ('Carte graphique', 'Graphics card'),
    'si_ip': ('Adresse IP locale', 'Local IP address'),
    'si_secureboot': ('Secure Boot', 'Secure Boot'),
    'si_tpm': ('TPM prêt', 'TPM ready'),
    'si_defender': ('Defender temps réel', 'Defender real-time'),
    'oui': ('Oui', 'Yes'),
    'non': ('Non', 'No'),
    "titre_upgrade": ("Mises à jour", "Updates"),
    "conseil_technologie": ("Désinstallez l'ancienne version, puis installez la nouvelle (sauvegardez vos réglages).",
                            "Uninstall the old version, then install the new one (back up your settings)."),
    "conseil_hachage": ("Le fichier ne correspond pas à l'empreinte attendue. Ne contournez pas ce contrôle : réessayez plus tard ou passez par le site officiel.",
                        "The file does not match the expected hash. Do not bypass this check: retry later or use the official site."),
    "conseil_183": ("Souvent « existe déjà » : fermez les programmes liés et réessayez, sinon désinstallez puis réinstallez.",
                    "Often “already exists”: close related programs and retry, otherwise uninstall and reinstall."),
    "tout_cocher": ("Tout cocher", "Tick all"),
    "tout_decocher": ("Tout décocher", "Untick all"),
    "mettre_a_jour": ("Mettre à jour", "Update"),
    "annuler": ("Annuler", "Cancel"),
    "maj_paquet": ("⏳ [{i}/{n}] {nom} : {a} → {b}", "⏳ [{i}/{n}] {nom}: {a} → {b}"),
    "maj_tronque": ("{nom} : identifiant incomplet, à mettre à jour à la main", "{nom}: truncated ID, update it manually"),
    "maj_bilan": ("{ok} réussie(s), {ko} en échec, {r} non traitée(s)", "{ok} succeeded, {ko} failed, {r} not processed"),
    "grp_nettoyage": ("Nettoyage", "Cleanup"),
    "grp_reparation": ("Vérification et réparation", "Check and repair"),
    "journal": ("Journal", "Log"),
    'confirmer_reparation': ("DISM et SFC sont surtout utiles en cas de fichiers Windows corrompus ou de bugs étranges.\n\nIls peuvent être longs (30 minutes ou plus). Ne les interrompez pas : ne fermez pas l'application et n'éteignez pas l'ordinateur.\n\nContinuer ?", 'DISM and SFC are mainly useful for corrupted Windows files or strange bugs.\n\nThey can take a long time (30 minutes or more). Do not interrupt them: do not close the application or shut down the computer.\n\nContinue?'),
    'occupe_critique': ("DISM ou SFC est en cours. L'interrompre est risqué : attendez la fin.", 'DISM or SFC is running. Interrupting it is risky: please wait until it finishes.'),
    'op_startup': ('Programmes au démarrage', 'Startup programs'),
    'masquer_ms': ('Masquer les éléments Microsoft', 'Hide Microsoft items'),
    'colonnes': ('Nom|Éditeur|Source|Fichier lancé', 'Name|Publisher|Source|Command'),
    'appliquer': ('Appliquer', 'Apply'),
    'defaire': ('Annuler mes changements', 'Undo my changes'),
    'actualiser': ('Actualiser', 'Refresh'),
    'fermer': ('Fermer', 'Close'),
    'recherche': ('Recherche en cours…', 'Searching…'),
    "aide_fenetre": ("Décochez pour désactiver, puis « Appliquer ». Rien n'est désinstallé : l'élément ne se lance plus avec Windows. ⚠️ : sécurité ou pilote probable.",
                     "Untick to disable, then “Apply”. Nothing is uninstalled: the item just no longer starts with Windows. ⚠️: likely security or driver software."),
    'sensible': ('Logiciel de sécurité ou pilote probable : prudence.', 'Likely security or driver software: be careful.'),
    'erreurs': ('Liste incomplète :', 'Incomplete list:'),
    'recap': ('Appliquer ces changements ? (☑ activé, ☐ désactivé)', 'Apply these changes? (☑ enabled, ☐ disabled)'),
    'confirmer_defaire': ("Rétablir l'état d'origine de tout ce que vous avez modifié ici ?", 'Restore the original state of everything you changed here?'),
    'fait': ('Terminé. Redémarrez pour vérifier.', 'Done. Restart to check.'),
    'src_approuve': ('Registre / dossier', 'Registry / folder'),
    'src_store': ('Microsoft Store', 'Microsoft Store'),
    'src_tache': ('Tâche planifiée', 'Scheduled task'),
    'src_service': ('Service', 'Service'),
    'src_lecture': ('Lecture seule', 'Read only'),
    "maj_nombre": ("⬆ {n} mise(s) à jour disponible(s)", "⬆ {n} update(s) available"),
    'op_info': ('Informations système', 'System information'),
    'op_space': ('Espace disque', 'Disk space'),
    'op_updates': ('Rechercher les mises à jour', 'Check for updates'),
    'op_upgrade': ('⬆ Choisir et mettre à jour…', '⬆ Choose and update…'),
    'etapes': ('Étapes de la maintenance', 'Maintenance steps'),
    'confirmer_upgrade': ('Décochez les logiciels à ne pas mettre à jour ; ce choix est mémorisé. Fermez les logiciels cochés. Leurs licences seront acceptées.', 'Untick software you do not want updated; the choice is remembered. Close the ticked software. Their licences will be accepted.'),
    'deja': ("L'application est déjà ouverte.", 'The application is already running.'),
    'info': ('Windows : {os}\nProcesseur : {cpu}\nMémoire : {libre} Go libres sur {total} Go\nAllumé depuis : {j} j {h} h', 'Windows: {os}\nProcessor: {cpu}\nMemory: {libre} GB free of {total} GB\nUp for: {j} d {h} h'),
    'space_resume': ("Analyse de C: terminée (rien n'a été supprimé)", 'Drive C: scanned (nothing was deleted)'),
    'gros_dossiers': ('Plus gros dossiers :', 'Largest folders:'),
    'sous_dossiers': ('Plus gros sous-dossiers :', 'Largest subfolders:'),
    'gros_fichiers': ('Plus gros fichiers :', 'Largest files:'),
    'maj_oui': ('Mises à jour disponibles', 'Updates available'),
    'maj_non': ('Aucune mise à jour trouvée', 'No update found'),
    'maj_ok': ('Mises à jour terminées', 'Updates finished'),
    'aide_disks': ('État des disques physiques. Quelques secondes.', 'Physical disk health. A few seconds.'),
    "aide_restore": ("Permet de ramener Windows à son état d'aujourd'hui. Ne sauvegarde pas vos documents. 1 à 2 min.",
                     "Lets you take Windows back to how it is today. Does not back up your documents. 1-2 min."),
    'aide_bin': ('Vide définitivement la corbeille. Quelques secondes.', 'Permanently empties the recycle bin. A few seconds.'),
    "aide_dns": ("Efface les adresses retenues, utile si un site ne s'ouvre plus. Ne touche ni à l'historique ni aux mots de passe.",
                 "Clears the remembered addresses, useful if a site no longer opens. Does not touch your history or passwords."),
    'aide_chkdsk': ('Analyse C: sans redémarrage. Quelques minutes.', 'Scans C: without restarting. A few minutes.'),
    'aide_sfc': ('Vérifie les fichiers système. 5 à 20 min.', 'Checks system files. 5-20 min.'),
    'aide_info': ('Version de Windows, processeur, mémoire. Quelques secondes.', 'Windows version, processor, memory. A few seconds.'),
    'aide_space': ('Liste les plus gros dossiers et fichiers de C:. Plusieurs minutes.', 'Lists the largest folders and files on C:. Several minutes.'),
    'aide_updates': ('Liste les mises à jour avec winget. Environ 1 min.', 'Lists updates using winget. About 1 min.'),
    "fs_ok": ("✅ Aucun problème détecté sur le système de fichiers", "✅ No file system problem found"),
    "fs_non": ("⚠️ CHKDSK signale un problème (code {code})",
               "⚠️ CHKDSK reports a problem (code {code})"),
    "espace": ("Disque C: {libre} Go libres sur {total} Go ({pct} %)",
               "Drive C: {libre} GB free of {total} GB ({pct}%)"),
    "secteurs": ("{icone} Secteurs défectueux : {ko} Ko", "{icone} Bad sectors: {ko} KB"),
    "rapport": ("Rapport complet inclus dans le journal enregistré.", "Full report included in the saved log."),
    "op_disks": ("Santé des disques", "Disk health"),
    "op_bin": ("Vider la corbeille", "Empty recycle bin"),
    "op_dns": ("Vider le cache DNS", "Flush DNS cache"),
    "op_repair": ("🛠 Vérifier et réparer le disque au redémarrage",
                  "🛠 Check and repair the disk at restart"),
    "enregistrer": ("💾 Enregistrer le journal", "💾 Save log"),
    "erreur_fichier": ("Enregistrement impossible : {e}", "Could not save: {e}"),
    "confirmer_bin": ("Supprimer définitivement le contenu de la corbeille, sur tous les disques ?",
                      "Permanently delete the recycle bin contents, on all drives?"),
    "confirmer_repair": ("Le disque sera vérifié, et réparé si besoin, au prochain redémarrage. Le PC sera inutilisable pendant ce temps, parfois plusieurs heures. Sauvegardez d'abord vos données importantes. Continuer ?",
                         "The disk will be checked, and repaired if needed, at the next restart. The PC cannot be used during this time, sometimes for several hours. Back up important data first. Continue?"),
    "bin_vide": ("La corbeille est déjà vide.", "The recycle bin is already empty."),
    "bin_ok": ("Corbeille vidée, {taille} libérés.", "Recycle bin emptied, {taille} freed."),
    "bin_erreur": ("La corbeille n'a pas pu être vidée.", "The recycle bin could not be emptied."),
    "libere": ("Espace libéré : {taille}", "Space freed: {taille}"),
    "disque": ("{icone} {nom}  •  {type}, {go} Go  •  {etat}", "{icone} {nom}  •  {type}, {go} GB  •  {etat}"),
    "disques_ok": ("{n} disque(s) en bon état", "{n} disk(s) healthy"),
    "disques_alerte": ("{n} disque(s) à surveiller", "{n} disk(s) need attention"),
    "Healthy": ("Bon état", "Healthy"),
    "Warning": ("Avertissement", "Warning"),
    "Unhealthy": ("Défaillant", "Unhealthy"),
    "Unknown": ("État inconnu", "Unknown"),
    "disque_alerte": ("Sauvegardez vos données sans attendre.", "Back up your data now."),
    "disque_inconnu": ("État des disques illisible.", "Could not read disk health."),
    "repair_ok": ("Vérification du disque prévue. Redémarrez l'ordinateur pour la lancer.",
                  "Disk check scheduled. Restart the computer to run it."),
    "repair_non": ("Planification non confirmée. Dans un terminal administrateur : chkdsk C: /f /r",
                   "Scheduling not confirmed. In an administrator terminal: chkdsk C: /f /r"),
    "op_restore": ("Point de restauration", "Restore point"),
    "op_clean": ("Nettoyage temporaire", "Temp cleanup"),
    "op_chkdsk": ("Vérifier le disque (CHKDSK)", "Check the disk (CHKDSK)"),
    "op_dism": ("Vérifier l'image Windows (DISM)", "Check the Windows image (DISM)"),
    "op_sfc": ("Vérifier les fichiers système (SFC)", "Check system files (SFC)"),
    "complet": ("Lancer la maintenance", "Start maintenance"),
    "arret": ("⏹ Arrêter après l'étape en cours", "⏹ Stop after current step"),
    "pret": ("Prêt", "Ready"),
    "en_cours": ("En cours : {nom}", "Running: {nom}"),
    "arret_demande": ("Arrêt demandé : l'étape en cours va se terminer.",
                      "Stop requested: the current step will finish first."),
    "bilan": ("Bilan", "Summary"),
    "aucune": ("Aucune opération exécutée.", "No operation was run."),
    "occupe_titre": ("Opération en cours", "Operation in progress"),
    "occupe": ("Attendez la fin avant de quitter.", "Please wait before quitting."),
    "droits_titre": ("Droits insuffisants", "Insufficient rights"),
    "droits": ("Lancez l'application sous Windows en administrateur.",
               "Run the application on Windows as administrator."),
    "reglages": ("Réglages", "Settings"),
    "langue": ("Langue", "Language"),
    "theme": ("Thème", "Theme"),
    "clair": ("Clair", "Light"),
    "sombre": ("Sombre", "Dark"),
    "commande": ("Commande : {c}", "Command: {c}"),
    "nettoyage": ("Nettoyage de {d}", "Cleaning {d}"),
    "aucun_dossier": ("Aucun dossier temporaire trouvé.", "No temporary folder found."),
    "supprimes": ("Fichiers supprimés : {s} (inaccessibles ou utilisés : {i})",
                  "Files deleted: {s} (locked or inaccessible: {i})"),
    "termine": ("{nom} terminé (code {code})", "{nom} finished (code {code})"),
    "echec": ("{nom} a échoué (code {code})", "{nom} failed (code {code})"),
    "redemarrage": ("Redémarrage requis.", "Restart required."),
    "point_ok": ("Demande de point de restauration terminée.",
                 "Restore point request completed."),
    "point_non": ("Point de restauration non créé (code {code})",
                  "Restore point not created (code {code})"),
}


TEXTES.update(NOUVEAUX)


def insecables(texte):
    """Espaces que la ponctuation française exige : sans eux, un « ? » ou un guillemet
    peut se retrouver seul au début ou à la fin d'une ligne."""
    return re.sub(r" (?=[?!:;»%])|(?<=«) ", "\u00a0", texte)


TEXTES.update({cle: (insecables(fr), en) for cle, (fr, en) in TEXTES.items()})


def lisible(langue, texte):
    """En arabe, garde une adresse ou une valeur technique de gauche à droite
    (sinon « 2606:4700::1112 » s'affiche à l'envers)."""
    return f"\u202a{texte}\u202c" if langue == "ar" else texte


ARABE = re.compile("[\u0600-\u06ff]")
# nombre et unité : au milieu d'un texte arabe, « 41 °C » s'afficherait « C° 41 »
MESURE = re.compile(r"\d[\d.,]*\s?(?:°C|%|(?:ms|[KMGT]B(?:/s)?)\b)")
# nom de logiciel ou numéro de version, dans une liste en colonnes
COLONNE = re.compile(r"[^\s•]\S*(?: \S+)*")


def ligne_arabe(texte):
    """Ligne à lire de droite à gauche, même si elle commence en lettres latines : flèches
    retournées, mesures, noms et versions gardés de gauche à droite. Un chemin est inchangé."""
    texte, separateur, chemin = texte.partition(":\\")
    texte = texte.translate(str.maketrans("▸↳→", "◂↲←"))
    if ARABE.search(texte):
        texte = MESURE.sub(lambda mesure: lisible("ar", mesure.group()), texte)
        texte = re.sub("[•،]", "\u200f\\g<0>\u200f", texte)
    else:
        texte = COLONNE.sub(lambda colonne: lisible("ar", colonne.group()) + "\u200f", texte)
    return texte + separateur + chemin


# langues qui écrivent « 1,5 » et non « 1.5 »
VIRGULE = {"fr", "de", "ru", "es", "pt", "it", "pl"}


def par_phrases(texte):
    """Une phrase par ligne : un renvoi automatique perdrait le retrait du journal."""
    return re.sub(r"(?<=[.;]) (?=\S)|(?<=[。；])(?=\S)", "\n", texte)


def nombre(langue, valeur, decimales=1):
    """Nombre décimal écrit comme dans la langue de l'application."""
    texte = f"{valeur:.{decimales}f}"
    return texte.replace(".", ",") if langue in VIRGULE else texte


# séparateur des milliers ; ailleurs, une virgule
MILLIERS = {"fr": "\u00a0", "ru": "\u00a0", "pl": "\u00a0",
            "de": ".", "es": ".", "pt": ".", "it": "."}


def entier(langue, valeur):
    """Grand nombre sans décimale : « 41 500 » en français, « 41,500 » en anglais."""
    return f"{valeur:,.0f}".replace(",", MILLIERS.get(langue, ","))


def t(langue, cle, **valeurs):
    if langue in AUTRES:  # repli sur l'anglais si la phrase n'est pas traduite
        texte = AUTRES[langue].get(cle, TEXTES[cle][1])
    else:
        texte = TEXTES[cle][1 if langue == "en" else 0]
    return texte.format(**valeurs)
