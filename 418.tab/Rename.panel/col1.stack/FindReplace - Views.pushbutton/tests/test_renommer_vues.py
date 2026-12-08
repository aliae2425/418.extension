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


class _Vue(object):
    def __init__(self, iid, nom, type_vue=u'FloorPlan'):
        self.Id = iid
        self.Name = nom
        self.ViewType = type_vue


@contextlib.contextmanager
def _sans_transaction(doc, nom):
    yield


module_service.revit_transaction = _sans_transaction


class TestRenommerVues(unittest.TestCase):

    def setUp(self):
        self.vues = {1: _Vue(1, u'Niveau 1'), 2: _Vue(2, u'Coupe A', u'Section')}
        self.vm = MainViewModel()
        self.vm.charger([(i, v.ViewType, v.Name) for i, v in sorted(self.vues.items())],
                        [2, 1], self.vues)

    def test_apercu_toutes_les_vues_cochees(self):
        self.vm.NamingVM.VuePrefix = u'{n}-'
        self.assertEqual([(g.OriginalLabel, g.NomGenere) for g in self.vm.NamingVM.PreviewGroups],
                         [(u'Niveau 1 [FloorPlan]', u'1-Niveau 1'),
                          (u'Coupe A [Section]', u'2-Coupe A')])

    def test_lancer_renomme(self):
        self.vm.NamingVM.VueFind, self.vm.NamingVM.VueReplace = u'^C', u'K'
        self.assertEqual(self.vm.lancer(), 1)
        self.assertEqual(self.vues[2].Name, u'Koupe A')

    def test_regex_invalide_signalee(self):
        self.vm.NamingVM.VueFind = u'('
        self.assertTrue(self.vm.NamingVM.HasRegexError)


if __name__ == '__main__':
    unittest.main()
