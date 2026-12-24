"""Parcours d'une arborescence, avec plusieurs lectures en parallèle sur SSD."""
import heapq
import os
import queue
import stat
import threading
import time

REPARSE_POINT = 0x400  # jonctions et liens symboliques Windows


class Releve:
    """Résultats propres à un lecteur : aucun verrou nécessaire pendant le parcours."""

    def __init__(self):
        self.tailles = ({}, {})  # dossiers de niveau 1 et 2 : {chemin: octets}
        self.fichiers, self.candidats = [], []
        self.octets = 0
        self.refus, self.erreurs, self.exemples = 0, 0, []  # éléments non lus

    def non_lu(self, chemin, erreur):
        if isinstance(erreur, FileNotFoundError):
            return  # disparu pendant l'analyse : normal
        if isinstance(erreur, PermissionError):
            self.refus += 1
            return
        self.erreurs += 1
        if len(self.exemples) < 3:
            self.exemples.append(chemin)


def garder(tas, element, limite):
    """Conserve les « limite » plus grands éléments."""
    if len(tas) < limite:
        heapq.heappush(tas, element)
    else:
        heapq.heappushpop(tas, element)


def lire_dossier(chemin, parents, releve, supprimable):
    """parents : dossiers suivis contenant celui-ci. Retourne ses sous-dossiers."""
    try:
        entrees = list(os.scandir(chemin))
    except OSError as erreur:
        releve.non_lu(chemin, erreur)
        return []
    suivants, total = [], 0
    for e in entrees:
        try:
            infos = e.stat(follow_symlinks=False)
            if (stat.S_ISLNK(infos.st_mode)
                    or getattr(infos, "st_file_attributes", 0) & REPARSE_POINT):
                continue
            if stat.S_ISDIR(infos.st_mode):
                niveau = len(parents)
                if niveau < 2:
                    releve.tailles[niveau].setdefault(e.path, 0)
                suivants.append((e.path, parents + (e.path,) if niveau < 2 else parents))
                continue
            taille = infos.st_size
            total += taille
            element = (taille, e.path)
            garder(releve.fichiers, element, 10)
            # le filtre n'est appelé que pour un fichier assez gros pour être retenu
            if ((len(releve.candidats) < 100 or element > releve.candidats[0])
                    and supprimable(e.path)):
                garder(releve.candidats, element, 100)
        except OSError as erreur:
            releve.non_lu(e.path, erreur)
    for niveau, parent in enumerate(parents):
        releve.tailles[niveau][parent] = releve.tailles[niveau].get(parent, 0) + total
    releve.octets += total
    return suivants


def parcourir(racine, lecteurs, supprimable, arret, suivi):
    """Retourne (niveaux 1 et 2, plus gros fichiers, candidats, non lus),
    ou None si arrêté. non lus : (accès refusés, autres erreurs, exemples).

    suivi(octets) est appelé depuis le fil appelant pour la progression."""
    attente, stop, pannes = queue.Queue(), threading.Event(), []
    releves = [Releve() for _ in range(lecteurs)]

    def lecteur(releve):
        while True:
            depart = attente.get()
            try:
                if depart is None:
                    return
                pile = [depart]
                while pile and not stop.is_set():
                    pile += lire_dossier(*pile.pop(), releve, supprimable)
                    # partage le travail quand d'autres lecteurs n'en ont plus
                    if lecteurs > 1 and len(pile) > 1 and attente.empty():
                        attente.put(pile.pop(0))
            except Exception as e:
                pannes.append(e)
                stop.set()
            finally:
                attente.task_done()

    attente.put((racine, ()))
    fils = [threading.Thread(target=lecteur, args=(r,), daemon=True) for r in releves]
    for fil in fils:
        fil.start()
    while attente.unfinished_tasks:
        if arret():
            stop.set()
        suivi(sum(r.octets for r in releves))
        time.sleep(0.1)
    for _ in fils:
        attente.put(None)
    for fil in fils:
        fil.join()
    if pannes:
        raise pannes[0]
    if stop.is_set() or arret():
        return None

    niveaux = [{}, {}]
    for releve in releves:
        for total, partiel in zip(niveaux, releve.tailles):
            for chemin, octets in partiel.items():
                total[chemin] = total.get(chemin, 0) + octets
    return ([[(o, c) for c, o in n.items()] for n in niveaux],
            heapq.nlargest(10, (f for r in releves for f in r.fichiers)),
            heapq.nlargest(100, (f for r in releves for f in r.candidats)),
            (sum(r.refus for r in releves), sum(r.erreurs for r in releves),
             [c for r in releves for c in r.exemples][:3]))
