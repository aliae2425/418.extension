# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import contextlib
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SHARED_LIB = os.path.abspath(os.path.join(_HERE, '..', '..', '..', '..', '..', 'lib'))
if _SHARED_LIB not in sys.path:
    sys.path.insert(0, _SHARED_LIB)
_BUTTON = os.path.abspath(os.path.join(_HERE, '..'))
if _BUTTON not in sys.path:
    sys.path.insert(0, _BUTTON)

import core.rename_service as module_service
from lib.viewmodels.MainViewModel import MainViewModel


class _Feuille(object):
    def __init__(self, iid, numero, nom):
        self.Id = iid
        self.SheetNumber = numero
        self.Name = nom


@contextlib.contextmanager
def _sans_transaction(doc, nom):
    yield


module_service.revit_transaction = _sans_transaction


class TestRenommerFeuilles(unittest.TestCase):

    def _vm(self, ids):
        self.feuilles = dict((f.Id, f) for f in (
            _Feuille(1, u'A101', u'RDC'), _Feuille(2, u'A102', u'R+1'),
            _Feuille(3, u'A103', u'R+2')))
        vm = MainViewModel()
        vm.charger([(i, f.SheetNumber, f.Name) for i, f in sorted(self.feuilles.items())],
                   ids, self.feuilles)
        return vm

    def test_selection_revit_remise_dans_l_ordre_et_apercu(self):
        vm = self._vm([3, 1])
        self.assertEqual(vm.Mode, u'nommage')
        self.assertEqual(vm.SelectedIds, [1, 3])
        vm.NamingVM.NumberFind, vm.NamingVM.NumberReplace = u'^A', u'B'
        vm.NamingVM.NameSuffix = u' ({n})'
        self.assertEqual([(g.NumeroGenere, g.NomGenere) for g in vm.NamingVM.PreviewGroups],
                         [(u'B101', u'RDC (1)'), (u'B103', u'R+2 (2)')])

    def test_lancer_renomme_numero_et_nom(self):
        vm = self._vm([1, 2])
        vm.NamingVM.NumberPrefix = u'X'
        self.assertEqual(vm.lancer(), 2)   # seuls les numéros changent
        self.assertEqual([(f.SheetNumber, f.Name) for _i, f in sorted(self.feuilles.items())],
                         [(u'XA101', u'RDC'), (u'XA102', u'R+1'), (u'A103', u'R+2')])

    def test_sans_selection_rien(self):
        vm = self._vm([])
        self.assertEqual(vm.Mode, u'selection')
        self.assertEqual(vm.lancer(), 0)


if __name__ == '__main__':
    unittest.main()
