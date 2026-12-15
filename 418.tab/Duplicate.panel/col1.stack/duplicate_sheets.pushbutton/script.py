# -*- coding: utf-8 -*-
from __future__ import unicode_literals

__title__ = "Dupliquer\nfeuilles"
__doc__ = "Duplique les feuilles sélectionnées (vues, légendes, nomenclatures, éléments) avec renommage."
__author__ = 'Aliae'
__version__ = '1.7.1'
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
from ui.base.RailWindow import DuplicationFeuillesWindow
from core.duplication_feuilles import DuplicationSheetsService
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

    service = DuplicationSheetsService(doc)
    vm = MainViewModel(service=service)
    vm.charger(descripteurs, ids_courants)

    view = DuplicationFeuillesWindow(vm, sheets_par_id)
    view.ouvrir()
