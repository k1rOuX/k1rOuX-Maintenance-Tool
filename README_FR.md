<div align="center">

[![k1rOuX Maintenance Tool](captures/roue.svg)](../../releases/latest)

# k1rOuX Maintenance Tool

**Une application gratuite pour nettoyer, réparer et diagnostiquer Windows, même sans être expert.**

Application de maintenance pour Windows, écrite en Python avec PyQt5. Auteur : k1rOuX.

[![Version](captures/badges/version.svg)](https://github.com/k1rOuX/k1rOuX-Maintenance-Tool/releases/latest)
[![License: GPL-3.0](captures/badges/license.svg)](LICENSE)
[![Build and tests](https://github.com/k1rOuX/k1rOuX-Maintenance-Tool/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/k1rOuX/k1rOuX-Maintenance-Tool/actions/workflows/build.yml)
[![Platform: Windows 10 | 11](captures/badges/platform.svg)](https://github.com/k1rOuX/k1rOuX-Maintenance-Tool/releases/latest)

[![Télécharger pour Windows](captures/badges/telecharger.svg)](../../releases/latest)

🇬🇧 [Read in English](README.md)

![Démonstration : mises à jour, nettoyage, suppression de fichiers, programmes au démarrage, test de la mémoire, maintenance mensuelle, thèmes et langues](captures/demo.gif)

</div>

## En bref

- **Tout au même endroit** : nettoyage, mises à jour de logiciels, programmes au démarrage, DNS, santé des disques, erreurs et réparation de Windows.
- **Un seul fichier `.exe`, gratuit et open source** : ni installation, ni compte, ni publicité, ni télémétrie.
- **Vous choisissez ce qui est supprimé** : rien n'est coché d'avance dans les fenêtres de nettoyage, et une confirmation est demandée. Seule exception : les fichiers temporaires de plus de 24 h, que la maintenance (et la maintenance mensuelle, si vous l'activez) supprime sans autre question.
- **Retour en arrière possible** pour les DNS, les programmes au démarrage et les entrées orphelines : l'état d'origine est enregistré avant tout changement.
- **Des résultats clairs** : les problèmes détectés sont classés par gravité, avec un conseil.
- **12 langues et 8 thèmes**, plus un thème à vos couleurs.

## Captures d'écran

| Mises à jour de logiciels | Changer de DNS |
|:---:|:---:|
| ![Choix des logiciels à mettre à jour, avec leur taille](captures/mises_a_jour.png) | ![Changement de DNS, chaque serveur testé en direct](captures/changer_dns.png) |
| **Nettoyage** | **Suppression de fichiers** |
| ![Choix de ce qui sera vidé, avec l'espace à libérer](captures/nettoyage.png) | ![Gros fichiers à supprimer, avec un avertissement pour ceux qui sont aussi en ligne](captures/suppression.png) |
| **Programmes au démarrage** | **Détails d'un programme** |
| ![Choix des programmes lancés avec Windows](captures/demarrage.png) | ![Détails d'un programme au démarrage : éditeur, signature numérique et empreinte](captures/details.png) |
| **Maintenance mensuelle** | **Test de la mémoire** |
| ![Choix du jour et de l'heure de la maintenance mensuelle](captures/mensuelle.png) | ![Bilan du test de la mémoire, avec le résultat de chaque essai](captures/memoire.png) |

| Historique des performances |
|:---:|
| ![Courbes du processeur, de la mémoire et du disque, avec une baisse signalée](captures/performances.png) |

## Téléchargement

Le dernier `.exe` se trouve sur la [page des versions](../../releases/latest). Son empreinte SHA-256 est dans `SHA256.txt`.

**Alerte SmartScreen :** le `.exe` n'est pas encore signé, Windows peut donc afficher « Windows a protégé votre ordinateur ». Cliquez sur **Informations complémentaires**, puis sur **Exécuter quand même**. Ne le téléchargez que depuis ce dépôt.

**Où le placer :** de préférence dans un dossier à lui, sous `C:\Program Files`. Les autres programmes ne peuvent pas l'y modifier sans droits administrateur.

## Prérequis

- Windows 10 ou 11 (la couleur de la barre de titre nécessite Windows 11)
- Droits administrateur (demandés au lancement)
- `winget` pour les mises à jour de logiciels

Si un compte standard saisit le mot de passe d'un autre compte administrateur au lancement, l'application agit sur ce dernier compte (fichiers temporaires, corbeille, programmes au démarrage, réglages).

## Fonctions

### Maintenance

Le bouton **Lancer la maintenance** enchaîne les étapes cochées, dans l'ordre ci-dessous. Elles le sont toutes au départ. La ligne placée sous ce bouton indique combien d'étapes sont cochées ; cliquez sur **Choisir les étapes** pour en cocher ou en décocher. La même liste se trouve dans ⚙️ → *Étapes de la maintenance*.

Pendant la maintenance, le bas de la fenêtre indique l'étape en cours, par exemple « Étape 2 sur 7 ». À la fin, une phrase y reste affichée et un bilan s'ajoute au journal : aucun problème, ou les étapes à regarder, avec la durée totale.

| Étape | Rôle |
|---|---|
| Point de restauration | Crée un point de restauration, qui permet de ramener Windows à cet état mais ne sauvegarde pas vos documents, et signale si Windows n'en a pas créé de nouveau. Si la protection du système est désactivée, propose de l'activer. Si la création échoue, la maintenance demande avant de continuer. Si l'étape est décochée, un rappel s'affiche au début du journal et avant DISM ou SFC |
| Santé des disques | Affiche l'état des disques physiques ; étape sautée s'ils ont été lus sans échec il y a moins d'une heure |
| Erreurs récentes de Windows | Résume les erreurs importantes des 7 derniers jours, sans rien modifier ; sautée de la même façon |
| État des pilotes | Liste les périphériques signalés en erreur ou désactivés, sans rien modifier ; sautée de la même façon |
| Nettoyage temporaire | Supprime les fichiers temporaires créés et modifiés il y a plus de 24 h |
| Vider la corbeille | Suppression définitive, sur tous les disques, après une confirmation qui indique le nombre d'éléments et la taille |
| Vider le cache DNS | Efface les adresses retenues (`ipconfig /flushdns`), utile si un site ne s'ouvre plus. Ne touche ni à l'historique ni aux mots de passe |
| Vérifier le disque (CHKDSK) | Analyse `C:` sans redémarrage (`chkdsk C: /scan`) |
| Vérifier l'image Windows (DISM) | Vérifie l'image Windows et ne la répare que si nécessaire |
| Vérifier les fichiers système (SFC) | Vérifie les fichiers système |

Les composants Windows et les entrées orphelines n'en font pas partie : ils se lancent à part, depuis les groupes *Nettoyage* et *Logiciels*.

Chaque étape peut aussi être lancée seule. **Arrêter après l'étape en cours** n'interrompt pas l'opération en cours.

**DISM et SFC** sont surtout utiles en cas de fichiers corrompus ou de bugs étranges. Ils peuvent durer longtemps. Ne les interrompez pas : l'application bloque sa fermeture et la mise en veille automatique pendant leur exécution (la veille est aussi bloquée pendant les mises à jour de logiciels, la mesure des performances et le test de la mémoire). Elle ne peut pas empêcher un arrêt forcé ni une coupure de courant.

Le résultat de SFC est lu dans le journal de Windows (`CBS.log`), donc compris quelle que soit la langue de Windows : sain, réparé, non réparé, en attente de redémarrage, vérification impossible ou non reconnu.

DISM analyse d'abord l'image et ne lance la réparation (`RestoreHealth`) que si une corruption est détectée ou si le résultat de l'analyse n'est pas reconnu. Les erreurs courantes sont expliquées avec leur code ; la sortie utile de DISM et de SFC (2 000 derniers caractères par commande) figure dans le journal enregistré.

Quand une opération échoue, le journal l'explique en quelques lignes, avec un conseil. La réponse technique de Windows figure seulement dans le journal enregistré.

Si CHKDSK signale un problème, un bouton propose de vérifier et réparer le disque au prochain redémarrage (`chkdsk /f /r`). Le PC est inutilisable pendant ce temps, parfois plusieurs heures. Sauvegardez d'abord vos données. Les secteurs défectueux déjà connus de Windows sont signalés, quelle que soit sa langue ; si le bilan de CHKDSK n'est pas reconnu, « — » s'affiche.

### Nettoyage du disque

- **Espace disque** : plus gros dossiers et fichiers de `C:`. Plusieurs lectures en parallèle sur SSD. Un bouton permet ensuite de choisir des fichiers à supprimer. Les fichiers présents seulement en ligne (OneDrive ou service semblable) ne prennent pas de place sur le disque : ils ne sont ni comptés ni proposés, et leur nombre est indiqué.
- **Composants Windows** : supprime les anciennes versions de composants (WinSxS). L'option `/ResetBase`, décochée par défaut et soumise à confirmation, libère plus d'espace mais empêche de désinstaller les mises à jour déjà installées.

### Logiciels

- **Rechercher les mises à jour** : liste les mises à jour `winget`, puis permet de choisir lesquelles installer. Pendant l'installation, une case par logiciel montre l'avancement, avec la quantité téléchargée et la vitesse quand Windows les fournit. La fenêtre de choix indique le poids de chaque téléchargement quand le serveur de l'éditeur le fournit.
- **Programmes au démarrage** : liste et désactive les éléments lancés avec Windows.
- **Entrées orphelines** : logiciels désinstallés encore listés, démarrages automatiques et « App Paths » visant un fichier disparu, valeurs de démarrage vides. Rien n'est coché par défaut ; une sauvegarde est créée avant toute suppression dans `%LOCALAPPDATA%\k1rOuX\sauvegardes_registre` (fichier `.reg`). Les sauvegardes se restaurent depuis la fenêtre, de la plus récente à la plus ancienne ; une entrée recréée entre-temps n'est jamais écrasée.

### Réseau

- **Diagnostic réseau** : test de la passerelle, d'Internet et du DNS, avec un résumé qui indique où se situe la panne (câble ou Wi-Fi, box, fournisseur d'accès, DNS) et signale une connexion instable. Chaque DNS configuré (IPv4 et IPv6) est interrogé ; s'ils sont tous muets alors que d'autres répondent, l'appli propose d'en changer : liste adaptée au pays, classée par type de protection et testée en direct, réglage d'origine enregistré et restaurable. S'il échoue, un bouton propose une réparation douce (cache DNS et adresse IP). Seulement si elle ne suffit pas, une réinitialisation de Winsock et TCP/IP est proposée, après confirmation et enregistrement de la configuration ; un redémarrage est nécessaire.
- **Changer de DNS** : disponible même quand tout fonctionne. Vos serveurs actuels sont testés, puis vous choisissez dans la même liste que le diagnostic réseau. Pour chaque service, l'appli affiche tout ce qu'il annonce bloquer (sites malveillants, faux sites, publicités…), ou qu'il ne bloque rien. Le réglage d'origine est enregistré et restaurable.

### Suppression de fichiers

- Rien n'est coché au départ, et une confirmation est demandée.
- La corbeille est proposée par défaut. Décochée, la suppression est **définitive**.
- Si un fichier est trop gros pour la corbeille, Windows demande s'il faut le supprimer définitivement. Le journal indique ensuite ce qui s'est vraiment passé pour chaque fichier : corbeille, suppression définitive ou fichier conservé.
- Supprimer un fichier synchronisé avec OneDrive ou un service semblable le supprime aussi en ligne et sur vos autres appareils. Un nuage signale ces fichiers dans la liste, et la confirmation demande de cocher une case avant de les supprimer. Le journal rappelle ensuite où les retrouver en cas d'erreur.
- Sont reconnus : OneDrive, les services qui déclarent leur dossier à Windows, Dropbox et Google Drive. Un autre service qui utilise un dossier ordinaire peut ne pas l'être.
- Les dossiers système ne sont pas proposés, y compris `Windows.old`, qui permet de revenir à la version précédente de Windows (Windows le supprime de lui-même, 10 jours après la mise à niveau). Un gros fichier peut néanmoins être un document ou les données d'un logiciel : ne cochez que ce que vous reconnaissez.

### Programmes au démarrage

- Décochez un élément, puis cliquez sur **Appliquer**. Rien n'est désinstallé : l'élément ne se lance plus avec Windows. Le changement se vérifie après redémarrage.
- **Annuler mes changements** rétablit l'état d'origine.
- **Masquer les éléments Microsoft**, cochée à l'ouverture, ne cache que les programmes reconnus comme ceux de Microsoft à leur emplacement dans Windows ou à leur signature numérique. Dans le doute, l'élément reste affiché.
- **Détails** (ou double-clic) : ce qu'est l'élément, quand il se lance, son logiciel, son éditeur et sa signature numérique, avec une phrase qui dit ce qu'elle prouve. Dessous, les détails techniques : droits, dernier lancement d'une tâche, emplacement de la déclaration, commande, fichier, version, taille, date et empreinte SHA-256 (calculée sur votre PC).
- Dans cette fenêtre, **Ouvrir le dossier** montre le fichier sans l'exécuter ; **Rechercher sur le Web** envoie seulement le nom de l'élément et du fichier ; **Voir sur VirusTotal** ouvre l'avis des antivirus sur ce fichier, sans jamais l'envoyer : seule son empreinte est transmise. Un fichier inconnu de VirusTotal ne prouve rien, et une alerte isolée peut être une erreur.
- Le signe ⚠️ indique un logiciel de sécurité ou un pilote probable. Un élément sans ce signe peut aussi être important.
- La détection ne couvre pas tout (pilotes, extensions de l'Explorateur). L'outil Autoruns de Microsoft Sysinternals est plus complet.

## Diagnostic et nettoyage

- **Santé des disques** : lue directement sur le disque (page de santé NVMe ; pour le SATA, statistiques ATA normalisées puis attributs SMART). Affiche la température, l'usure des SSD, les heures d'utilisation, le volume écrit, les démarrages, les arrêts brutaux et les secteurs défectueux (erreurs de support en NVMe). Une valeur non fournie est omise ou remplacée par « — » ; les boîtiers USB et les modes RAID les masquent souvent.
- **Erreurs récentes de Windows** : écrans bleus, arrêts brutaux, erreurs de disque et matérielles, redémarrages du pilote graphique sur 7 jours. Les codes d'écran bleu courants sont nommés avec une piste probable, qui oriente sans prouver la cause ; en cas d'overclocking, revenez d'abord aux réglages d'origine. Les erreurs de disque sont détaillées disque par disque avec un conseil adapté ; celles d'un disque absent (clé USB retirée) sont signalées comme information, sauf secteur défectueux ou système de fichiers endommagé.
- **Santé de la batterie** (PC portables seulement) : capacité actuelle comparée à la capacité d'origine et nombre de cycles de charge, d'après `powercfg /batteryreport`. En dessous de 80 %, la batterie est signalée usée ; sous 60 %, un remplacement est à envisager. Ne modifie rien sur le PC.
- **État des pilotes** : périphériques signalés en erreur ou désactivés.
- **Mesure des performances** : note le processeur, la mémoire et le disque système (sur 9,9, avec les débits mesurés) à l'aide de WinSAT, l'outil intégré à Windows. Compter 1 à 3 minutes ; un PC portable doit être sur secteur. La note graphique n'est pas affichée, Windows ne la mesurant plus.
  - **Historique** : chaque mesure est gardée, et celles que Windows a conservées sont reprises. Quatre courbes montrent l'évolution du processeur, de la mémoire et du disque ; un clic en agrandit une, avec l'espace libre, la température et l'usure du disque au moment de la mesure. Sur cette courbe agrandie, une case montre chaque mesure au lieu de la valeur médiane du jour, et **−** et **+** règlent la période affichée ; ces réglages n'apparaissent que s'il y a assez de mesures. La liste complète s'enregistre dans un fichier CSV.
  - **Comparaison** : la référence vient de vos trois premiers jours de mesure, et repart de zéro si le matériel change. Une baisse de plus de 20 % invite à refaire la mesure ; elle n'est signalée 🟠 que si la suivante la confirme.
  - **Pendant la mesure** : l'étape en cours et la température du disque système sont affichées. La mesure s'arrête à la demande, ou si ce disque atteint la limite critique qu'il indique lui-même.
- **Test de la mémoire** : pendant 5, 15 ou 30 minutes, ou la durée de votre choix (jusqu'à 12 heures), enchaîne en boucle cinq essais sur la mémoire libre, avec plusieurs cœurs : tout à 0 puis tout à 1, un seul bit différent à la fois, données aléatoires, copie de blocs et conservation des données. La mémoire est parcourue dans les deux sens, pour repérer aussi une case abîmée par l'écriture d'une voisine, et Windows est invité à la garder hors du disque pendant le test. Si d'autres logiciels manquent de mémoire, le test leur en rend, puis la reprend quand elle se libère. L'essai en cours et les erreurs trouvées s'affichent sous le journal ; le bilan donne le résultat de chaque essai et la mémoire non testée. Une erreur signale un vrai problème ; son absence ne garantit rien pour la mémoire laissée à Windows et à vos logiciels. Après une erreur, deux boutons aident à la confirmer : le site de Memtest86+, un logiciel libre qui démarre sur une clé USB, et le Diagnostic de mémoire Windows.
- **Redémarrage en attente** : signalé au lancement et avant DISM ou SFC.
- **Nettoyage** : mesure d'abord l'espace récupérable, puis vide seulement ce que vous cochez (fichiers temporaires, téléchargements de Windows Update, caches d'Edge, Chrome et Firefox). Rien n'est coché par défaut. Les navigateurs doivent être fermés : la fenêtre indique ceux qui sont encore ouverts. La maintenance ne vide que les fichiers temporaires. Seuls les deux dossiers temporaires habituels de Windows sont vidés (`%LOCALAPPDATA%\Temp` et `C:\Windows\Temp`). Si la variable `TEMP` désigne un autre emplacement, ou si l'un de ces dossiers est remplacé par une jonction, il n'est pas nettoyé et l'application le signale.
- **Informations système** : version de Windows, matériel, mémoire, réseau et sécurité.

## Rapport, maintenance planifiée et aide

- **Rapport HTML** : lit en parallèle les informations système, les disques et le réseau, puis enregistre un rapport avec les résultats de la session, et l'ouvre.
- **Annuler l'analyse** : interrompt l'analyse de l'espace disque.
- **Fermer pendant une analyse** : la fenêtre peut se fermer pendant une simple lecture (disques, erreurs, réseau…), même si Windows ne répond plus. Pendant une opération qui modifie le PC, elle reste ouverte jusqu'à la fin.
- **Maintenance mensuelle planifiée** (⚙️) : chaque mois, elle supprime les fichiers temporaires de plus de 24 h, vérifie le disque (CHKDSK), l'image et les fichiers de Windows (DISM et SFC), et lit la santé des disques, les erreurs récentes et l'état des pilotes. Elle contrôle sans réparer. Une notification prévient au début et à la fin. Entre les deux seulement, le logo de l'application tourne près de l'horloge (Windows peut le ranger derrière la flèche ^) ; au survol, il indique l'étape en cours. Si un problème est trouvé, l'application recommande la réparation adaptée à son ouverture suivante. Par défaut, elle se fait le 1er du mois à 12:00, même sur batterie ; le jour (de 1 à 28) et l'heure se choisissent, et la prochaine date est affichée dans ⚙️. Si le PC est éteint, si la session est fermée ou si l'application est ouverte à ce moment-là, elle se fait plus tard, environ 10 minutes après l'ouverture de la session. Le `.exe` doit être placé dans `C:\Program Files`. Après une mise à jour, ouvrez une fois la nouvelle version depuis ce dossier : la tâche l'utilisera. Désactivez l'option avant de déplacer ou de supprimer le `.exe`.
- **À propos** (⚙️) : version, README et journal d'erreurs. **Effacer** supprime ce journal après confirmation ; **Ouvrir le dossier** montre son fichier.

## Confort

- **Tableau de bord** : quatre pastilles au-dessus du journal (disques, espace libre, erreurs Windows, pilotes), colorées selon la gravité. L'espace libre est lu immédiatement ; les trois autres restent grises tant que rien n'est vérifié. Un clic lance ou relance l'analyse.
- **Analyse au démarrage** : la santé des disques, les erreurs Windows et les pilotes sont vérifiés à l'ouverture, sans rien modifier. Désactivable dans ⚙️.
- **Thème personnalisé** (⚙️ → Thème → Personnalisé…) : 11 couleurs au choix, avec aperçu. Choisissez à nouveau cette entrée pour les modifier. Enregistré sous la sous-clé `perso`.
- **Notifications Windows** : à la fin d'une opération longue (désactivable dans ⚙️) et quand une nouvelle version est disponible. Un clic sur la notification ramène la fenêtre au premier plan. Ces notifications n'ajoutent aucune icône près de l'horloge, sauf si Windows ne les affiche pas autrement : l'icône y reste alors 15 secondes au plus.
- **Nouvelles versions** : avec votre accord (demandé au premier lancement, modifiable dans ⚙️), l'application interroge GitHub au démarrage et affiche un bouton si une version plus récente existe. Rien n'est téléchargé ni installé automatiquement.
- **Bandeau d'état** : date de la dernière maintenance (en couleur après 30 jours ; elle change après une maintenance menée à son terme ou une maintenance mensuelle, pas après une opération lancée seule) et redémarrage en attente.
- **Barre des tâches** : affiche la progression de l'opération.
- **Journal** : bouton **Effacer** ; **A−** et **A+**, en bas du journal, ou `Ctrl` + molette changent la taille du texte, gardée pour la prochaine fois. Les longs chemins de l'analyse du disque y sont abrégés ; le chemin entier s'affiche au survol et figure dans le texte copié et dans le journal enregistré.
- **Échelle de Windows** : toute la fenêtre suit le réglage de Windows (125 %, 150 %, 250 %…). Dans le nettoyage, les mises à jour et la suppression de fichiers, un appui sur le texte coche la ligne, à la souris comme au doigt.
- **Écran tactile** : glissez le doigt pour faire défiler le journal, le panneau latéral, les listes et les textes. Rien n'est coché ni lancé tant que le doigt glisse. Pour sélectionner du texte, utilisez la souris ou le pavé tactile.
- **Panneau latéral** : cinq groupes, *Nettoyage*, *Logiciels*, *Réseau*, *Diagnostic* et *Vérification et réparation*. Ils sont fermés à l'ouverture ; cliquez sur un titre pour l'ouvrir ou le refermer. Le bouton **Point de restauration** reste toujours visible sous *Lancer la maintenance*.
- **Export / import des réglages** (⚙️) : thème et couleurs personnalisées, étapes cochées, notifications, analyse au démarrage, taille du texte du journal, logiciels exclus des mises à jour, dans un fichier `.json`. La langue, l'accord pour la recherche de nouvelles versions et l'historique ne sont pas transférés.
- **Niveaux de gravité** : les problèmes détectés sont marqués 🔴 critique, 🟠 à surveiller ou 🔵 information, avec un conseil.
- **Alertes de fin** : seulement pour DISM, SFC, les composants Windows, les mises à jour, le test de la mémoire et les opérations de plus de 60 s. Désactivables dans ⚙️.

## Réglages (⚙️)

- **Étapes de la maintenance** : en haut du menu, la même liste que sous le bouton **Lancer la maintenance**.
- **Langue** : français, anglais, allemand, russe, chinois, japonais, arabe, espagnol, portugais, italien, polonais, coréen. Au premier lancement, la langue de Windows est utilisée, sinon l'anglais.
- **Thème** : Clair, Sombre, Laiton, Phosphore, Océan, Nuit violette, Sépia ou CX tribute (assorti au logo). Au premier lancement : CX tribute si Windows est en mode sombre, Clair sinon.
- **Alertes de fin (opérations longues)** : activées ou non.
- **Analyse au démarrage** et **Signaler les nouvelles versions** : activées ou non.
- **Maintenance mensuelle planifiée** : l'activer, choisir le jour et l'heure, ou la désactiver. Sa prochaine date est affichée à côté.
- **Exporter / importer les réglages** et **À propos**.

Les messages renvoyés par les outils Windows restent dans la langue du système.

## Emplacement des paramètres

### Registre Windows

```
HKEY_CURRENT_USER\Software\k1rOuX\MaintenanceTool
```

| Valeur ou sous-clé | Contenu |
|---|---|
| `langue` | Code de la langue (`fr`, `en`, `de`…) |
| `theme` | `clair`, `sombre`, `laiton`, `phosphore`, `ocean`, `violet`, `sepia`, `cx` ou `perso` (thème personnalisé) |
| `notifications` | `oui` ou `non` |
| `analyse_demarrage` | `oui` ou `non` |
| `maj_auto` | Recherche de nouvelles versions : `oui` ou `non` |
| `maj_vue` | Dernière nouvelle version annoncée |
| `maintenance` | Date de la dernière maintenance |
| `mensuelle\` | Maintenance mensuelle : date de la dernière, interruption et réparation recommandée |
| `taille_journal` | Taille du texte du journal |
| `replie\` | Groupes repliés du panneau latéral |
| `perso\` | Couleurs du thème personnalisé |
| `etape\` | Étapes cochées de la maintenance |
| `dernier\` | Date et résultat de la dernière exécution de chaque opération |
| `maj_exclues` | Logiciels décochés dans les mises à jour |
| `geometrie` | Taille et position de la fenêtre |
| `geometrie_echelle` | Échelle de Windows au moment où cette taille a été enregistrée |

Une valeur n'apparaît qu'une fois enregistrée.

```
HKEY_LOCAL_MACHINE\Software\k1rOuX\MaintenanceTool
```

| Sous-clé | Contenu |
|---|---|
| `Origine\` | État d'origine des programmes au démarrage et réglages DNS d'origine, pour chaque compte Windows |
| `Sauvegardes\` | Empreintes qui vérifient les sauvegardes des entrées orphelines |

**Ne supprimez pas ces deux sous-clés** si vous voulez pouvoir annuler ou restaurer. Un programme sans droits administrateur ne peut pas les modifier ; les autres comptes du PC peuvent les lire.

### Fichiers

Dossier `%LOCALAPPDATA%\k1rOuX\` :

| Fichier | Contenu |
|---|---|
| `historique_performances.json` | Historique des mesures de performances |
| `demarrage_original.json`, `dns_precedent.json` | Réglages d'origine enregistrés par une version antérieure à la v1.44. La v1.44 les reprend à son premier lancement, puis ne lit plus ces fichiers. |
| `*_copie.json` | Copies de ces trois fichiers, utilisées si l'un d'eux est abîmé |
| `*_abime_*.json` | Fichiers trouvés abîmés, mis de côté au lieu d'être écrasés |
| `network_*.txt` | Configuration réseau enregistrée avant une réinitialisation, facile à relire. Contient vos adresses IP et MAC. |
| `network_*_netsh.txt` | La même configuration, dans un fichier que Windows peut relire. Pour la remettre : `netsh exec "chemin du fichier"` dans un Terminal administrateur. Contient vos adresses IP. |
| `coche_*.png` | Images des cases cochées selon le thème, recréées par l'application |
| `erreurs.log` | Erreurs de l'application ; au-delà de 500 Ko, les plus anciennes passent dans `erreurs.log.ancien` |
| `maintenance_auto.log` | Résultat de la dernière maintenance planifiée |
| `sauvegardes_registre\` | Sauvegardes faites avant de supprimer des entrées orphelines |

Le journal n'est enregistré que si vous cliquez sur **Enregistrer le journal**, à l'emplacement de votre choix. Il peut contenir le nom du PC, les adresses IP locale et MAC, des chemins de fichiers et la sortie des commandes : relisez-le avant de le partager.

### Réinitialisation

Fermez l'application, puis supprimez la clé `HKEY_CURRENT_USER\Software\k1rOuX\MaintenanceTool` avec `regedit`. Les paramètres sont propres à chaque compte Windows.

Ne supprimez pas la clé du même nom dans `HKEY_LOCAL_MACHINE` : elle sert à annuler et à restaurer (voir plus haut).

## Questions fréquentes

### Pourquoi Windows affiche-t-il « Windows a protégé votre ordinateur » ?

Le `.exe` n'est pas encore signé, et SmartScreen se méfie des programmes qu'il ne connaît pas. Téléchargez-le uniquement depuis ce dépôt, puis cliquez sur **Informations complémentaires** et **Exécuter quand même**.

### L'application supprime-t-elle quelque chose sans demander ?

- **Nettoyage**, **Suppression de fichiers** et **Entrées orphelines** : seul ce que vous cochez est supprimé, et rien n'est coché au départ.
- **Maintenance** : les fichiers temporaires créés et modifiés il y a plus de 24 h sont supprimés sans autre question. La corbeille n'est vidée qu'après confirmation. Chaque étape peut être décochée avec **Choisir les étapes**.
- **Maintenance mensuelle planifiée**, si vous l'activez : les mêmes fichiers temporaires sont supprimés automatiquement. Rien d'autre n'est supprimé, et rien n'est réparé sans vous.

### Pourquoi une mise à jour de logiciel échoue-t-elle ?

Les causes courantes : le logiciel est ouvert, le fichier de l'éditeur ne correspond pas à l'empreinte connue de winget, ou winget ne sait pas mettre à jour ce logiciel. Fermez-le et réessayez, ou faites la mise à jour depuis le logiciel lui-même ou son site officiel. Une empreinte différente est une protection : ne la contournez pas. Pour ne plus voir un logiciel proposé, décochez-le : le choix est mémorisé.

### Que signifie « taille inconnue » ?

Le serveur de l'éditeur n'a pas indiqué le poids du téléchargement. La mise à jour reste possible. Fermer puis rouvrir la fenêtre relance la recherche.

### Pourquoi l'application propose-t-elle d'activer la protection du système ?

Sans elle, Windows ne peut pas créer de point de restauration. Elle n'est activée que si vous répondez **Oui**, et elle réserve de l'espace sur le disque de Windows.

### Que se passe-t-il si le point de restauration ne peut pas être créé ?

La maintenance s'interrompt et vous demande quoi faire : continuer sans point, ou annuler avant les étapes suivantes. **Annuler** est le choix par défaut, et la raison de l'échec est dans le journal. Si Windows garde simplement un point récent (par défaut, il n'en crée qu'un toutes les 24 h), la maintenance continue sans question.

## Organisation du code

| Fichier | Rôle |
|---|---|
| `main.py` | Interface |
| `core.py` | Opérations de maintenance |
| `demarrage.py` | Programmes au démarrage |
| `langues.py` | Textes français et anglais |
| `traductions.py` | Autres langues |
| `extras.py` | À propos, rapport HTML |
| `mensuelle.py` | Maintenance mensuelle : tâche planifiée et exécution en arrière-plan |
| `parcours.py` | Analyse rapide de l'espace disque |
| `orphelins.py` | Entrées orphelines du registre : détection, sauvegarde, restauration |
| `maj.py` | Recherche d'une nouvelle version sur GitHub |
| `codes_arret.py` | Codes d'arrêt des écrans bleus |
| `tests/` | Tests automatiques, lancés avant chaque compilation |
| `captures/` | Images des README et scripts qui les créent, absents du `.exe` |
| `reglages.py` | Export et import des réglages |
| `gravite.py` | Niveaux de gravité des problèmes détectés |
| `tableau.py` | Logique du tableau de bord |
| `perso.py` | Thème personnalisé |
| `questions.py` | Confirmations Oui / Non dans la langue de l'appli |
| `icones.py` | Icônes du panneau latéral et logo de la zone de notification |
| `affichage.py` | Échelle de Windows, taille des fenêtres, listes à cocher, menus et journal |
| `version_exe.py` | Informations de version du `.exe` |
| `notification.py` | Notifications de Windows, sans icône près de l'horloge, et logo animé de la maintenance mensuelle |
| `memoire.py` | Test de la mémoire libre |
| `performances.py` | Mesure des performances (WinSAT) |
| `historique.py` | Historique des mesures : enregistrement et comparaison |
| `courbes.py` | Fenêtre de l'historique des performances |
| `serveurs_dns.py` | Test et changement des DNS |
| `smart.py` | Lecture directe de la santé des disques (NVMe, SMART) |
| `diagnostic.py` | Diagnostic et nettoyage avec aperçu |
| `erreurs.py` | Journal d'erreurs et explication des échecs |
| `originaux.py` | Réglages d'origine (démarrage, DNS), protégés dans le registre ; fichier de l'historique, en double |
| `suppression.py` | Suppression sûre : un lien n'est jamais suivi |
| `systeme.py` | Programmes et dossiers de Windows, désignés sans risque de détournement |
| `suivi_maj.py` | Suivi des mises à jour de logiciels |
| `barre_segmentee.py` | Barre d'avancement : une case par logiciel |
| `tailles.py` | Poids des téléchargements |
| `version.py` | Numéro de version |
| `icone.ico` | Icône |

## Licence

Copyright © 2026 k1rOuX.

Ce programme est un logiciel libre, distribué selon les termes de la licence publique générale GNU, version 3 (voir le fichier `LICENSE`). Il est fourni sans aucune garantie. Il utilise PyQt5, distribué sous GPL v3.

## Politique de signature du code

**État :** les versions actuelles ne sont **pas signées**. Une demande à SignPath Foundation est envisagée.

Si elle est acceptée : signature du code fournie gratuitement par [SignPath.io](https://about.signpath.io/), certificat délivré par [SignPath Foundation](https://signpath.org/).

Rôles dans l'équipe :

- Auteur et relecteur : [k1rOuX](https://github.com/k1rOuX)
- Approbateur de chaque demande de signature : [k1rOuX](https://github.com/k1rOuX)

## Confidentialité

Ce programme ne transfère aucune information vers d'autres systèmes en réseau, sauf demande expresse de l'utilisateur ou de la personne qui l'installe ou l'exploite. Il ne contient aucune télémétrie. Le test réseau, *Changer de DNS* et la recherche de mises à jour de logiciels (`winget`) n'utilisent le réseau que lorsque vous les lancez. Le test réseau contacte par ping votre box, Cloudflare et, si besoin, une seconde adresse publique, et envoie une question DNS de test (pour un site de Microsoft, puis pour `example.com` si le serveur ne répond pas) à vos serveurs DNS et à quelques serveurs publics (Cloudflare, Google, plus Yandex en Russie ou AliDNS en Chine) ; les autres services de la liste ne sont interrogés que si les vôtres ne répondent pas. *Changer de DNS* envoie cette même question à vos serveurs et à tous les services qu'il propose. Après un changement ou une restauration des DNS, les serveurs en place sont testés comme dans le test réseau. Si vos serveurs semblent muets, l'application demande aussi à Windows de chercher un nom tiré au hasard sous `microsoft.com`, qui ne contient aucune information sur vous ou votre PC. À l'ouverture de la fenêtre de choix des mises à jour, l'application demande aux serveurs des éditeurs la taille de chaque installateur, sans le télécharger. Dans *Programmes au démarrage*, le bouton *Rechercher sur le Web* des détails ouvre dans votre navigateur une recherche Google avec le nom de l'élément et celui de son fichier, jamais son emplacement. Au même endroit, *Voir sur VirusTotal* ouvre la page de ce fichier sur `virustotal.com` avec son empreinte (SHA-256), un code calculé sur votre PC et affiché dans cette fenêtre. Rien n'est envoyé avant ce clic ; ni le fichier, ni son nom, ni son emplacement ne le sont. Pour vérifier une signature numérique, à l'ouverture de *Programmes au démarrage* ou de ses détails, Windows peut demander à l'autorité qui a délivré le certificat s'il est toujours valable, sans envoyer le fichier ni son nom. Après une erreur du *Test de la mémoire*, le bouton *Site de Memtest86+* ouvre `memtest.org` dans votre navigateur, une fois la question acceptée ; l'application n'y envoie et n'y télécharge rien. La réparation DISM, si elle est nécessaire, peut télécharger des fichiers depuis Windows Update. L'historique des performances (dates, vitesses, noms du processeur et du disque) reste sur votre PC, dans `%LOCALAPPDATA%\k1rOuX`, et s'efface depuis sa fenêtre. La recherche d'une nouvelle version de l'application ne contacte GitHub que si vous l'acceptez au premier lancement, l'activez dans ⚙️ ou cliquez sur le bouton dans *À propos* ; seule la version de l'application est envoyée, avec les informations propres à toute requête web (comme votre adresse IP). Rien n'est téléchargé ni installé automatiquement.
