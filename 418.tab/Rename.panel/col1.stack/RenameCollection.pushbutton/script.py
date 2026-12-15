# -*- coding: utf-8 -*-
from __future__ import unicode_literals

__title__ = "Renommer\njeu"
__doc__ = ("Renomme les jeux de feuilles sélectionnés et, en cascade, le numéro "
           "et le nom de leurs feuilles et le nom des vues qui y sont placées.")
__author__ = 'Aliae'
__version__ = '0.1.0'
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
from core.selection import (get_selected_collections, all_sheet_collections,
                            sheets_of_collection)


def _vues_placees(sheet):
    """Vues posées sur la feuille (fenêtres de vue), triées par nom."""
    vues = [doc.GetElement(i) for i in sheet.GetAllPlacedViews()]
    return sorted([v for v in vues if v is not None], key=lambda v: v.Name)


from ui.base.BaseWindow import ramener

if __name__ == '__main__' and not ramener():
    jeux = all_sheet_collections(doc) if doc is not None else []
    arbre = {}
    descripteurs = []
    for jeu in jeux:
        feuilles = sheets_of_collection(doc, jeu.Id)
        arbre[jeu.Id] = (jeu, [(f, _vues_placees(f)) for f in feuilles])
        descripteurs.append((jeu.Id, u'{} f.'.format(len(feuilles)), jeu.Name))

    ids_courants = [j.Id for j in (get_selected_collections(uidoc) if uidoc is not None else [])]

    vm = MainViewModel(doc=doc)
    vm.charger(descripteurs, ids_courants, arbre)

    view = MainWindowView(vm)
    view.ouvrir()
