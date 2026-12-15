# -*- coding: utf-8 -*-
"""`dans_revit` : immédiat sans évènement, différé et dans l'ordre avec."""
from __future__ import unicode_literals
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.abspath(os.path.join(_HERE, '..', '..'))
if _LIB not in sys.path:
    sys.path.insert(0, _LIB)

from ui.helpers import revit_externe as rx


class _Evenement(object):
    def __init__(self):
        self.leves = 0

    def Raise(self):                       # noqa: N802
        self.leves += 1


class TestDansRevit(unittest.TestCase):
    def tearDown(self):
        del rx._EVENEMENT[:]
        del rx._GUICHET.file[:]

    def test_sans_evenement_execute_tout_de_suite(self):
        vu = []
        rx.dans_revit(lambda: vu.append(1))
        self.assertEqual(vu, [1])

    def test_avec_evenement_differe_puis_execute_dans_l_ordre(self):
        ev = _Evenement()
        rx._EVENEMENT.append(ev)
        vu = []
        rx.dans_revit(lambda: vu.append('a'))
        # Une action qui en dépose une autre : servie dans le même tour.
        rx.dans_revit(lambda: (vu.append('b'),
                               rx.dans_revit(lambda: vu.append('c'))))
        self.assertEqual(vu, [])
        self.assertEqual(ev.leves, 2)
        rx._GUICHET.Execute(None)
        self.assertEqual(vu, ['a', 'b', 'c'])

    def test_une_action_qui_leve_n_arrete_pas_la_file(self):
        rx._EVENEMENT.append(_Evenement())
        vu = []
        rx.dans_revit(lambda: 1 / 0)
        rx.dans_revit(lambda: vu.append('suite'))
        rx._GUICHET.Execute(None)
        self.assertEqual(vu, ['suite'])


if __name__ == '__main__':
    unittest.main()
