# -*- coding: utf-8 -*-
"""Journal de débogage, écrit dans ``data/418.log``.

Le panneau ancrable ne dispose d'aucune fenêtre de sortie pyRevit : un
``print`` s'y perd. Tout ce qu'on veut pouvoir relire après coup passe donc
par ici, et le fichier se donne tel quel.

Logique pure (aucun import Revit ni WPF) pour rester testable hors Revit.
"""
from __future__ import unicode_literals
import logging
import os

try:
    from core.AppPaths import AppPaths
except Exception:
    try:
        from lib.core.AppPaths import AppPaths
    except Exception:
        AppPaths = None

FICHIER = '418.log'
_RACINE = 'openarchi'
_configure = []


def chemin():
    """Chemin du journal, ``''`` si aucun dossier de données n'est joignable."""
    if AppPaths is None:
        return ''
    try:
        return os.path.join(AppPaths().data_dir(), FICHIER)
    except Exception:
        return ''


def journal(nom):
    """Logger nommé ``openarchi.<nom>``, prêt à écrire."""
    _installer()
    return logging.getLogger('{0}.{1}'.format(_RACINE, nom))


def vider():
    fichier = chemin()
    if not fichier:
        return
    # On tronque au lieu de supprimer : le FileHandler tient le fichier
    # ouvert et, sous Windows, la suppression échoue alors en silence. Il
    # écrit en mode ajout, donc il repart bien de zéro après troncature.
    for handler in list(logging.getLogger(_RACINE).handlers):
        try:
            handler.flush()
        except Exception:
            pass
    try:
        with open(fichier, 'wb'):
            pass
    except Exception:
        pass


def _installer():
    # ponytail: un seul fichier, jamais tourné. Passer en
    # RotatingFileHandler le jour où il devient gênant.
    if _configure:
        return
    _configure.append(True)
    racine = logging.getLogger(_RACINE)
    racine.setLevel(logging.DEBUG)
    # Le journal se suffit : sans ça, pyRevit reçoit aussi chaque ligne.
    racine.propagate = False
    fichier = chemin()
    if not fichier:
        return
    try:
        sortie = logging.FileHandler(fichier, encoding='utf-8')
    except Exception:
        return
    sortie.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)-5s %(name)s | %(message)s',
        '%H:%M:%S'))
    racine.addHandler(sortie)
