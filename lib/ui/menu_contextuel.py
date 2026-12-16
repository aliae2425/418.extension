# -*- coding: utf-8 -*-
"""Clic droit (arborescence et vues) : Dupliquer / Renommer selon la sélection.

Revit (2025+) appelle `BuildContextMenu` à chaque clic droit. Une entrée ne
peut lancer qu'une commande Revit compilée, désignée par sa classe et son
assembly : on pointe sur celles que pyRevit génère pour chaque bouton. Ouvrir
l'outil par ce chemin revient à cliquer son bouton — il lit la sélection à
l'ouverture.

L'assembly change à chaque Reload pyRevit (`pyRevit_<an>_<hash>_418.dll`) :
on la cherche au moment du clic, la plus récente chargée. Revit n'offre pas
de désenregistrement — un second `RegisterContextMenu` doublerait les
entrées —, d'où l'enregistrement unique par session (cf. `enregistrer`).
"""
from __future__ import unicode_literals

try:
    from Autodesk.Revit.UI import IContextMenuCreator, CommandMenuItem
except Exception:
    IContextMenuCreator = object
    CommandMenuItem = None

try:
    from core.journal import journal
    _log = journal('ui')
except Exception:
    _log = None

# Classes générées par pyRevit : _<extension>_<onglet>_<panneau>_<pile>_<bouton>,
# en minuscules, « - » écrit MINUS, espaces ôtés. Renommer un dossier de
# bouton = mettre à jour ici (tests/test_menu_contextuel.py le vérifie).
_JEUX = ((u'418 · Dupliquer les jeux', '_418_418_duplicate_col1_duplicatecollection'),
         (u'418 · Renommer les jeux', '_418_418_rename_col1_renamecollection'))
_FEUILLES = ((u'418 · Dupliquer les feuilles', '_418_418_duplicate_col1_duplicate_sheets'),
             (u'418 · Renommer les feuilles', '_418_418_rename_col1_findreplace_sheets'))
_VUES = ((u'418 · Dupliquer les vues', '_418_418_duplicate_col1_views_duplicate'),
         (u'418 · Renommer les vues', '_418_418_rename_col1_findreplaceMINUSviews'))

_CLE = '418.menu_contextuel'


def entrees(jeux, feuilles, vues):
    """(libellé, classe) à proposer, d'après le NOMBRE d'éléments
    sélectionnés de chaque sorte."""
    return [e for n, groupe in ((jeux, _JEUX), (feuilles, _FEUILLES), (vues, _VUES))
            if n for e in groupe]


def _assembly(classe):
    """Chemin de la dernière assembly 418 chargée qui définit `classe`."""
    from System import AppDomain
    for asm in reversed(list(AppDomain.CurrentDomain.GetAssemblies())):
        try:
            if (not asm.IsDynamic and asm.GetName().Name.endswith('_418')
                    and asm.GetType(classe) is not None):
                return asm.Location
        except Exception:
            continue
    return None


class _Createur(IContextMenuCreator):
    def __init__(self, uiapp):
        self._uiapp = uiapp

    def BuildContextMenu(self, menu):      # noqa: N802
        # Appelé à CHAQUE clic droit : rien ne doit en sortir.
        try:
            from core.selection import (get_selected_collections,
                                        get_selected_sheets, get_selected_views)
            uidoc = self._uiapp.ActiveUIDocument
            if uidoc is None:
                return
            items = entrees(len(get_selected_collections(uidoc)),
                            len(get_selected_sheets(uidoc)),
                            len(get_selected_views(uidoc)))
            chemin = _assembly(items[0][1]) if items else None
            if chemin is None:
                return
            for libelle, classe in items:
                menu.AddItem(CommandMenuItem(libelle, classe, chemin))
        except Exception:
            if _log is not None:
                _log.exception('menu contextuel')


def enregistrer(uiapp):
    """Une fois par session Revit : le drapeau vit sur l'AppDomain, que les
    Reload pyRevit ne remettent pas à zéro."""
    from System import AppDomain
    if AppDomain.CurrentDomain.GetData(_CLE):
        return 'déjà enregistré'
    uiapp.RegisterContextMenu('418.MenuContextuel', _Createur(uiapp))
    AppDomain.CurrentDomain.SetData(_CLE, True)
    return 'enregistré'
