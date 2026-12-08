# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os

from ui.base.BaseWindow import BaseWindow

# Chemin : lib/views/ -> lib/ -> pushbutton/
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_XAML = os.path.join(_ROOT, 'GUI', 'Views', 'MainWindow.xaml')


class MainWindowView(BaseWindow):
    def __init__(self, view_model):
        super(MainWindowView, self).__init__(_XAML, view_model)
        # Fermeture programmatique (clic sur une ligne) : au moment de l'appel,
        # BaseWindow._load() a déjà renseigné _window.
        view_model.on_fermer = self._fermer

    def _fermer(self):
        if self._window is not None:
            try:
                self._window.Close()
            except Exception:
                pass
