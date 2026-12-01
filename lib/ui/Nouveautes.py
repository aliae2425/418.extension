# -*- coding: utf-8 -*-
"""Fenêtre « Nouveautés » : la page de release de la version, en WebView2.

Ouverte une fois par version par le `startup.py` racine. Sert aussi
« À propos », sur l'accueil de 418.cloud.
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
    from ui.helpers.DarkMode import is_dark
except Exception:
    from lib.ui.base.BaseWindow import BaseWindow
    from lib.ui.helpers.webview import controle_webview
    from lib.ui.helpers.DarkMode import is_dark

# DWMWA_WINDOW_CORNER_PREFERENCE / DWMWCP_ROUND (dwmapi.h, Windows 11).
_DWM_COINS = 33
_DWM_ARRONDIS = 2


class Nouveautes(BaseWindow):
    def __init__(self, version=None, url=None, titre=None, taille=None):
        # taille : (largeur, hauteur) en DIP → fenêtre fixe, non redimensionnable.
        self._taille = taille
        chemins = AppPaths()
        super(Nouveautes, self).__init__(
            os.path.join(chemins.ui_gui_dir(), 'Nouveautes.xaml'))
        self._version = version or nouveautes.lire_version()
        self._url = url or nouveautes.url(self._version)
        self._titre = titre or u'418 · Nouveautés v{}'.format(self._version)
        self._dossier_donnees = os.path.join(chemins.data_dir(), 'webview2')

    def _load(self):
        super(Nouveautes, self)._load()
        if self._window is None:
            return
        self._window.Title = self._titre
        titre = self._window.FindName('TitreTextBlock')
        if titre is not None:
            titre.Text = self._window.Title
        if self._taille:
            from System.Windows import ResizeMode
            self._window.Width, self._window.Height = self._taille
            self._window.ResizeMode = ResizeMode.NoResize
        self._arrondit_coins()
        self._monte_navigateur()

    def _arrondit_coins(self):
        # Coins arrondis par Windows lui-même : seule façon de rogner aussi
        # le HWND de WebView2 (voir Nouveautes.xaml). Échoue sans bruit sous
        # Windows 10, qui garde des coins droits.
        try:
            import ctypes
            from System.Windows.Interop import WindowInteropHelper
            hwnd = WindowInteropHelper(self._window).EnsureHandle().ToInt64()
            valeur = ctypes.c_int(_DWM_ARRONDIS)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd), _DWM_COINS,
                ctypes.byref(valeur), ctypes.sizeof(valeur))
        except Exception:
            pass

    def _monte_navigateur(self):
        hote = self._window.FindName('WebHost')
        if hote is None:
            return
        try:
            # La page suit le thème de REVIT, pas celui de Windows.
            theme = 'sombre' if is_dark() else 'clair'
            navigateur = controle_webview(
                nouveautes.avec_theme(self._url, theme), self._dossier_donnees)
            hote.Child = navigateur
            # Libère le processus Edge à la fermeture plutôt qu'au GC.
            self._window.Closed += lambda sender, args: navigateur.Dispose()
        except Exception as erreur:
            message = self._window.FindName('WebHostMessage')
            if message is not None:
                message.Text = (
                    u'Page non affichable ici : {}\n\n{}'.format(
                        erreur, self._url))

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
