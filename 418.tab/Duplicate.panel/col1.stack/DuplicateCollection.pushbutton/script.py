# -*- coding: utf-8 -*-
from __future__ import unicode_literals

__title__ = "Dupliquer\njeu"
__doc__ = "Duplique les jeux de feuilles sélectionnés : chaque copie forme un nouveau jeu avec ses feuilles, renommées en cascade."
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
from ui.base.RailWindow import DuplicationFeuillesWindow
from lib.services.DuplicationJeuxService import DuplicationJeuxService
from core.selection import (get_selected_collections, all_sheet_collections,
                            sheets_of_collection)

from ui.base.BaseWindow import ramener


def _vues_posees(feuille):
    """Noms des vues posées sur `feuille`, hors légendes : celles que la
    duplication renomme (cf. duplicate_views), pour l'aperçu."""
    from Autodesk.Revit.DB import ViewType
    vues = (doc.GetElement(doc.GetElement(i).ViewId) for i in feuille.GetAllViewports())
    return [v.Name for v in vues if v.ViewType != ViewType.Legend]


if __name__ == '__main__' and not ramener():
    jeux_par_id = {}
    feuilles_par_jeu = {}
    descripteurs = []
    for jeu in (all_sheet_collections(doc) if doc is not None else []):
        feuilles = sheets_of_collection(doc, jeu.Id)
        jeux_par_id[jeu.Id] = (jeu, feuilles)
        feuilles_par_jeu[jeu.Id] = [(s.SheetNumber, s.Name, _vues_posees(s))
                                    for s in feuilles]
        descripteurs.append((jeu.Id, u'{} f.'.format(len(feuilles)), jeu.Name))

    ids_courants = [j.Id for j in (get_selected_collections(uidoc) if uidoc is not None else [])]

    service = DuplicationJeuxService(doc)
    vm = MainViewModel(service=service)
    vm.charger(descripteurs, ids_courants, feuilles_par_jeu)

    view = DuplicationFeuillesWindow(vm, jeux_par_id)
    view.ouvrir()
