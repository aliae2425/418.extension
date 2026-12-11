# -*- coding: utf-8 -*-
"""Importer la logique d'un bouton du ruban depuis le serveur d'outils.

Chaque bouton range ses services dans ``<bouton>/lib/`` et les importe sous
des noms courts — ``services``, ``models``, ``config`` — que pyRevit rend
visibles en ajoutant ce dossier à ``sys.path`` quand le bouton est cliqué.
Le serveur d'outils, lui, tourne dans le moteur du démarrage : ce chemin n'y
est pas, et deux boutons y déclarent chacun leur propre ``services``.

D'où ce contexte : il pose le ``lib`` du bouton en tête du chemin, retire de
``sys.modules`` les noms que ce ``lib`` déclare, et remet tout en place à la
sortie. Les imports PARESSEUX des services (``ExportOrchestrator`` importe
dans son constructeur) doivent donc aussi se faire DANS le ``with``.
"""
from __future__ import unicode_literals
import os
import sys
from contextlib import contextmanager

# lib/rvt/bundles.py → racine de l'extension → 418.tab
ONGLET = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), '418.tab')


def _noms(dossier):
    """Les noms de premier niveau qu'un ``lib`` de bouton déclare."""
    noms = set()
    for entree in os.listdir(dossier):
        base, ext = os.path.splitext(entree)
        if ext == '.py' and base != '__init__':
            noms.add(base)
        elif os.path.isdir(os.path.join(dossier, entree)) \
                and not entree.startswith(('_', '.')):
            noms.add(entree)
    return noms


def _a_nous(nom, noms):
    return nom.split('.')[0] in noms


@contextmanager
def bouton(chemin, racine=ONGLET):
    """``with bouton('Audit.panel/Audit.pushbutton'): from services…``"""
    dossier = os.path.join(racine, chemin, 'lib')
    if not os.path.isdir(dossier):
        raise ImportError('bouton introuvable : {0}'.format(dossier))
    noms = _noms(dossier)
    # ponytail: sys.modules est global au moteur. Le serveur ne traite
    # qu'une requête à la fois (ExternalEvent), donc pas de course ici ;
    # un appel concurrent verrait les modules du bouton.
    mis_de_cote = dict((k, sys.modules.pop(k)) for k in list(sys.modules)
                       if _a_nous(k, noms))
    sys.path.insert(0, dossier)
    try:
        yield dossier
    finally:
        try:
            sys.path.remove(dossier)
        except ValueError:
            pass
        for k in [k for k in sys.modules if _a_nous(k, noms)]:
            del sys.modules[k]
        sys.modules.update(mis_de_cote)
