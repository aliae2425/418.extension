# -*- coding: utf-8 -*-
from __future__ import unicode_literals

__title__ = "À propos"
__doc__ = "418.extension : version, nouveautés, documentation, fonctionnalités."
__author__ = 'Aliae'
__version__ = '2.13.0'
__min_revit_ver__ = 2026
__beta__ = False

from core import nouveautes
from ui.Nouveautes import Nouveautes

if __name__ == '__main__':
    version = nouveautes.lire_version()
    Nouveautes(version, url=nouveautes.url_accueil(version),
               titre=u'418 · À propos', taille=(760, 440)).ouvrir()
