# -*- coding: utf-8 -*-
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

try:
    from ui.base.BaseViewModel import BaseViewModel
except Exception:
    BaseViewModel = object

try:
    from ui.helpers.DarkMode import is_dark
except Exception:
    def is_dark():
        return False

try:
    from ui.helpers.RelayCommand import RelayCommand
except Exception:
    RelayCommand = None

try:
    from ui.Nouveautes import Nouveautes
except Exception:
    try:
        from lib.ui.Nouveautes import Nouveautes
    except Exception:
        Nouveautes = None

try:
    from System.Diagnostics import Process
except Exception:
    Process = None

def _lire_version():
    """Numéro de version lu dans le fichier VERSION à la racine de l'extension.

    Source unique de la version : un seul endroit à bumper.
    """
    try:
        chemin = os.path.join(AppPaths().ext_dir(), 'VERSION')
        with io.open(chemin, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except Exception:
        return u'inconnue'


__version__ = _lire_version()


class AboutViewModel(BaseViewModel):
    """Données affichées dans la fenêtre « À propos »."""

    def __init__(self):
        super(AboutViewModel, self).__init__()
        self._nom = u'418.extension'
        self._version = u'Version {0}'.format(__version__)
        self._description = (
            u'Extension pyRevit pour l\'automatisation et la gestion '
            u'dans Revit.')
        self._auteur = u'Aliae'
        self._licence = u'Licence MIT © 2025'
        self._url_depot = u'https://github.com/aliae2425/418.extension'
        self.ouvrir_depot_cmd = (
            RelayCommand(self._ouvrir_depot) if RelayCommand else None)
        self.ouvrir_nouveautes_cmd = (
            RelayCommand(self._ouvrir_nouveautes) if RelayCommand else None)

    def _ouvrir_depot(self, _param):
        """Ouvre le dépôt dans le navigateur par défaut."""
        if Process is None:
            return
        try:
            Process.Start(self._url_depot)
        except Exception:
            pass

    def _ouvrir_nouveautes(self, _param):
        """Rouvre « Nouveautés », qu'elle ait déjà été vue ou non."""
        if Nouveautes is None:
            return
        Nouveautes(__version__).show()

    @property
    def Nom(self):
        return self._nom

    @property
    def Version(self):
        return self._version

    @property
    def Description(self):
        return self._description

    @property
    def Auteur(self):
        return self._auteur

    @property
    def Licence(self):
        return self._licence

    @property
    def UrlDepot(self):
        return self._url_depot

    @property
    def IconPath(self):
        """Chemin absolu vers l'icône selon le thème (dark/clair)."""
        racine = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        clair = os.path.join(racine, u'icon.png')
        try:
            actif_dark = bool(is_dark())
        except Exception:
            actif_dark = False
        if actif_dark:
            sombre = os.path.join(racine, u'icon.dark.png')
            if os.path.exists(sombre):
                return sombre
        return clair
