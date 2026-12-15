# -*- coding: utf-8 -*-
from __future__ import unicode_literals

__title__ = "Dupliquer\nvues"
__doc__ = "Duplique les vues sélectionnées (nombre de copies + mode de duplication)."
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
from lib.views.MainWindowView import MainWindowView
from lib.services.ViewsDuplicationService import ViewsDuplicationService
from core.selection import get_selected_views, all_views, type_de_vue


from ui.base.BaseWindow import ramener

if __name__ == '__main__' and not ramener():
    vues = all_views(doc) if doc is not None else []
    views_par_id = {}
    descripteurs = []
    for v in vues:
        views_par_id[v.Id] = v
        descripteurs.append((v.Id, v.Name, type_de_vue(v)))

    ids_courants = [v.Id for v in (get_selected_views(uidoc) if uidoc is not None else [])]

    service = ViewsDuplicationService(doc)
    vm = MainViewModel(service=service)
    vm.charger(descripteurs, ids_courants)

    view = MainWindowView(vm, views_par_id, uidoc)
    view.ouvrir()
