"""Détruit vraiment les fenêtres de chaque test, dès qu'il est fini.

Qt ne détruit une fenêtre confiée à deleteLater que dans une boucle d'événements, et les tests n'en
ont pas toujours. Sans ce ménage, plus de 20 000 éléments s'accumulaient : chaque changement de thème
les redessinait tous, et les tests duraient dix fois plus longtemps."""
import unittest

from PyQt5.QtCore import QCoreApplication, QEvent, QThread
from PyQt5.QtWidgets import QApplication

_nettoyer = unittest.TestCase.doCleanups


def _lecture_en_cours():
    return any(fil.isRunning() for fenetre in QApplication.topLevelWidgets()
               for fil in fenetre.findChildren(QThread))


def nettoyer_et_detruire(test):
    resultat = _nettoyer(test)
    # Détruire une fenêtre dont une lecture tourne encore planterait : ce sera après le test suivant
    if QApplication.instance() and not _lecture_en_cours():
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    return resultat


unittest.TestCase.doCleanups = nettoyer_et_detruire
