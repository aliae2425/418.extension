# -*- coding: utf-8 -*-
from __future__ import unicode_literals

__title__ = "Renommer\nfeuilles"
__doc__ = "Renomme les feuilles sélectionnées (numéro et nom) avec préfixe/suffixe/rechercher-remplacer."
__author__ = 'Aliae'
__version__ = '1.8.0'
__min_revit_ver__ = 2026
# Fenêtre non modale : le moteur doit survivre au script, ses clics
# rappellent du Python après coup (cf. ui.helpers.revit_externe).
__persistentengine__ = True

try:
    uidoc = __revit__.ActiveUIDocument  # type: ignore
    doc = __revit__.ActiveUIDocument.Document  # type: ignore
except Exception:
    uidoc = None
    doc = None

from lib.viewmodels.MainViewModel import MainViewModel
from lib.views.MainWindowView import MainWindowView
from core.selection import get_selected_sheets, all_sheets

from ui.base.BaseWindow import ramener

if __name__ == '__main__' and not ramener():
    sheets = all_sheets(doc) if doc is not None else []
    sheets_par_id = {}
    descripteurs = []
    for s in sheets:
        sheets_par_id[s.Id] = s
        descripteurs.append((s.Id, s.SheetNumber, s.Name))

    ids_courants = [s.Id for s in (get_selected_sheets(uidoc) if uidoc is not None else [])]

    vm = MainViewModel(doc=doc)
    vm.charger(descripteurs, ids_courants, sheets_par_id)

    view = MainWindowView(vm)
    view.ouvrir()
