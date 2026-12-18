# -*- coding: utf-8 -*-
"""Fenêtre « Nouveautés » : une fois par version, au chargement de l'extension.

Logique pure (aucun import Revit ni WPF) pour rester testable hors Revit.
"""
from __future__ import unicode_literals
import io
import os

try:
    from core.AppPaths import AppPaths
except Exception:
    try:
        from lib.core.AppPaths import AppPaths
    except Exception:
        AppPaths = None

# Seul endroit où changer la page affichée ; `{version}` est remplacé par le
# contenu du fichier VERSION. Servie par 418.cloud (`/news/<slug>`), qui
# retombe sur sa page type tant que la version n'a pas la sienne.
URL = 'https://cloud.418.archi/news/v{version}'
# « À propos » : la page de l'extension sur 418.cloud (`/landextention`),
# pointée sur la version installée. Le site garde `/?version=` pour les
# extensions jusqu'à la 2.15.
ACCUEIL = 'https://cloud.418.archi/landextention?version={version}'

NAMESPACE = 'nouveautes'
_CLE = 'version_vue'


def lire_version():
    """Contenu du fichier VERSION à la racine de l'extension, ``''`` si illisible."""
    try:
        with io.open(os.path.join(AppPaths().ext_dir(), 'VERSION'),
                     'r', encoding='utf-8') as f:
            return f.read().strip()
    except Exception:
        return ''


def url(version):
    return URL.format(version=version)


def url_accueil(version):
    return ACCUEIL.format(version=version)


def avec_theme(adresse, theme):
    """`adresse` + `theme=…`, qu'elle ait déjà une query ou non."""
    return u'{}{}theme={}'.format(adresse, '&' if '?' in adresse else '?', theme)


def a_afficher(version, cfg):
    # Version illisible : rien à annoncer, et surtout pas à chaque lancement.
    return bool(version) and cfg.get(_CLE, '') != version


def marquer_vue(version, cfg):
    cfg.set(_CLE, version)
