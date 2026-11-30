# -*- coding: utf-8 -*-
"""Fenêtre « Nouveautés » : la page de release de la version, en WebView2.

Ouverte une fois par version par le `startup.py` racine, et à la demande
depuis « À propos ».
"""
from __future__ import unicode_literals
import os

try:
    from core.AppPaths import AppPaths
    from core import nouveautes
except Exception:
    from lib.core.AppPaths import AppPaths
    from lib.core import nouveautes

try:
    from ui.base.BaseWindow import BaseWindow
    from ui.helpers.webview import controle_webview
except Exception:
    from lib.ui.base.BaseWindow import BaseWindow
    from lib.ui.helpers.webview import controle_webview


class Nouveautes(BaseWindow):
    def __init__(self, version=None):
        chemins = AppPaths()
        super(Nouveautes, self).__init__(
            os.path.join(chemins.ui_gui_dir(), 'Nouveautes.xaml'))
        self._version = version or nouveautes.lire_version()
        self._url = nouveautes.url(self._version)
        self._dossier_donnees = os.path.join(chemins.data_dir(), 'webview2')

    def _load(self):
        super(Nouveautes, self)._load()
        if self._window is None:
            return
        self._window.Title = u'418 · Nouveautés v{}'.format(self._version)
        self._monte_navigateur()
        bouton = self._window.FindName('NavigateurButton')
        if bouton is not None:
            bouton.Click += lambda sender, args: os.startfile(self._url)

    def _monte_navigateur(self):
        hote = self._window.FindName('WebHost')
        if hote is None:
            return
        try:
            navigateur = controle_webview(self._url, self._dossier_donnees)
            hote.Child = navigateur
            # Libère le processus Edge à la fermeture plutôt qu'au GC.
            self._window.Closed += lambda sender, args: navigateur.Dispose()
        except Exception as erreur:
            message = self._window.FindName('WebHostMessage')
            if message is not None:
                message.Text = (
                    u'Page non affichable ici : {}\n\n'
                    u'Utilisez « Ouvrir dans le navigateur ».'.format(erreur))

    def ouvrir(self):
        """Comme `show()`, mais NON modal : Revit reste utilisable."""
        if self._window is None:
            self._load()
        if self._window is None:
            return
        try:
            # Rattachée à Revit : ne passe pas derrière sa fenêtre principale.
            from System.Diagnostics import Process
            from System.Windows.Interop import WindowInteropHelper
            WindowInteropHelper(self._window).Owner = (
                Process.GetCurrentProcess().MainWindowHandle)
        except Exception:
            pass
        self._window.Show()
