# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.helpers.wpf_runtime import ensure_wpf as _ensure_wpf
    _ensure_wpf()
except Exception:
    pass

try:
    from System.Windows.Markup import XamlReader
    from System.IO import FileStream, FileMode, FileAccess
    _has_wpf = True
except Exception:
    XamlReader = None
    FileStream = None
    _has_wpf = False

try:
    from System.Windows import WindowState
except Exception:
    WindowState = None

try:
    from ui.helpers.UIResourceLoader import UIResourceLoader
except Exception:
    UIResourceLoader = None

try:
    from ui.helpers.DarkMode import is_dark as _is_dark
except Exception:
    def _is_dark():
        return False


class BaseWindow(object):
    def __init__(self, xaml_path, view_model=None):
        self._xaml_path = xaml_path
        self._vm = view_model
        self._window = None

    def _load(self):
        if not _has_wpf:
            print('BaseWindow: WPF non disponible')
            return
        stream = None
        try:
            stream = FileStream(self._xaml_path, FileMode.Open, FileAccess.Read)
            self._window = XamlReader.Load(stream)
        except Exception as e:
            print('BaseWindow [001]: Impossible de charger le XAML: {}'.format(e))
            return
        finally:
            if stream is not None:
                try:
                    stream.Close()
                except Exception:
                    pass
        if UIResourceLoader is not None:
            loader = UIResourceLoader(self._window, dark=_is_dark())
            loader.merge_theme()
        if self._vm is not None:
            self._window.DataContext = self._vm
        # Câblage du glisser-déposer par une barre de titre nommée « TitleBar ».
        # Gardé : les fenêtres sans « TitleBar » continuent de charger sans erreur.
        try:
            tb = self._window.FindName('TitleBar')
            if tb is not None:
                def _on_title_bar_down(sender, args):
                    try:
                        self._window.DragMove()
                    except Exception:
                        pass
                tb.MouseLeftButtonDown += _on_title_bar_down
        except Exception:
            pass
        # Câblage opt-in des boutons de la barre commune. Chaque bouton est
        # optionnel : FindName peut renvoyer None (ex. modal About). Tout est
        # protégé afin qu'une fenêtre sans ces boutons charge sans erreur.
        try:
            btn_min = self._window.FindName('MinimizeButton')
            if btn_min is not None and WindowState is not None:
                def _on_minimize(sender, args):
                    try:
                        self._window.WindowState = WindowState.Minimized
                    except Exception:
                        pass
                btn_min.Click += _on_minimize
        except Exception:
            pass
        try:
            btn_maxr = self._window.FindName('MaximizeRestoreButton')
            if btn_maxr is not None and WindowState is not None:
                def _on_maximize_restore(sender, args):
                    try:
                        if self._window.WindowState == WindowState.Maximized:
                            self._window.WindowState = WindowState.Normal
                        else:
                            self._window.WindowState = WindowState.Maximized
                    except Exception:
                        pass
                btn_maxr.Click += _on_maximize_restore
        except Exception:
            pass
        try:
            btn_close = self._window.FindName('CloseButton')
            if btn_close is not None:
                def _on_close(sender, args):
                    try:
                        self._window.Close()
                    except Exception:
                        pass
                btn_close.Click += _on_close
        except Exception:
            pass

    def show(self):
        """Modale : bloque Revit jusqu'à la fermeture. Pour les dialogues."""
        if self._window is None:
            self._load()
        if self._window is not None:
            self._window.ShowDialog()

    def ouvrir(self):
        """Fenêtre principale d'un outil : NON modale, Revit reste utilisable.

        Une seule fenêtre d'outil 418 à la fois (`ramener`). Ce que la fenêtre
        écrit dans la maquette passe par `dans_revit`. Elle se ferme avec son
        document. Hors Revit, ou si l'évènement ne peut être créé : modale.
        """
        if ramener():
            return
        if self._window is None:
            self._load()
        if self._window is None:
            return
        try:
            from ui.helpers.revit_externe import preparer
            if not preparer():
                raise RuntimeError('ExternalEvent indisponible')
            from System import AppDomain
            from System.Diagnostics import Process
            from System.Windows.Interop import WindowInteropHelper
        except Exception:
            self._window.ShowDialog()
            return
        fenetre = self._window
        # Posée sur Revit : reste devant lui, se réduit avec lui.
        WindowInteropHelper(fenetre).Owner = \
            Process.GetCurrentProcess().MainWindowHandle
        AppDomain.CurrentDomain.SetData(_CLE_FENETRE, fenetre)
        app, doc = _application_et_document()

        def _doc_ferme(sender, args):
            try:
                if doc is not None and args.Document.Equals(doc):
                    fenetre.Close()
            except Exception:
                pass

        def _fermee(sender, args):
            AppDomain.CurrentDomain.SetData(_CLE_FENETRE, None)
            if app is not None:
                try:
                    app.DocumentClosing -= _doc_ferme
                except Exception:
                    pass

        if app is not None:
            app.DocumentClosing += _doc_ferme
        fenetre.Closed += _fermee
        fenetre.Show()


# La fenêtre d'outil ouverte, rangée sur l'AppDomain : chaque bouton tourne
# dans son propre moteur IronPython, c'est le seul endroit qu'ils voient tous.
_CLE_FENETRE = '418.fenetre'


def ramener():
    """Si une fenêtre d'outil 418 est ouverte, la remet devant et rend True.

    À appeler en tête de script, AVANT de construire le ViewModel : un
    second clic ne doit pas relire toute la maquette pour rien.
    """
    try:
        from System import AppDomain
        from System.Windows import WindowState as _Etat
        fenetre = AppDomain.CurrentDomain.GetData(_CLE_FENETRE)
        if fenetre is None or not fenetre.IsVisible:
            return False
        if fenetre.WindowState == _Etat.Minimized:
            fenetre.WindowState = _Etat.Normal
        fenetre.Activate()
        return True
    except Exception:
        return False


def _application_et_document():
    """L'application Revit et le document actif, `(None, None)` hors Revit."""
    try:
        uiapp = __revit__                  # noqa: F821 -- injecté par pyRevit
        return uiapp.Application, uiapp.ActiveUIDocument.Document
    except Exception:
        return None, None
