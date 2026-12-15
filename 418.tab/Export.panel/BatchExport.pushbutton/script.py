# -*- coding: utf-8 -*-
from __future__ import unicode_literals

__title__ = "Export"
__doc__ = "Export en lot PDF/DWG des feuilles et jeux de feuilles."
__author__ = 'Aliae'
__version__ = '2.23.1'
__min_revit_ver__ = 2026
# Fenêtre non modale : le moteur doit survivre au script, ses clics
# rappellent du Python après coup (cf. ui.helpers.revit_externe).
__persistentengine__ = True

try:
    doc = __revit__.ActiveUIDocument.Document  # type: ignore
except Exception:
    doc = None

from lib.viewmodels.MainViewModel import MainViewModel
from lib.views.MainWindowView import MainWindowView

from ui.base.BaseWindow import ramener

if __name__ == '__main__' and not ramener():
    vm = MainViewModel(doc=doc)
    view = MainWindowView(vm)
    view.ouvrir()
