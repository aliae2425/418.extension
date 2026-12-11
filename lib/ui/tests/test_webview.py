# -*- coding: utf-8 -*-
"""`chemins_joints` : le seul morceau pur de `ui.helpers.webview`.

Le reste monte un contrôle WebView2 et ne tourne que dans Revit.
"""
from __future__ import unicode_literals
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.abspath(os.path.join(_HERE, '..', '..'))
if _LIB not in sys.path:
    sys.path.insert(0, _LIB)

from ui.helpers.webview import chemins_joints


class _Fichier(object):
    def __init__(self, chemin):
        self.Path = chemin


class TestCheminsJoints(unittest.TestCase):

    def test_les_chemins_dans_l_ordre(self):
        self.assertEqual(
            chemins_joints([_Fichier('C:\\a\\plan.dwg'), _Fichier('D:\\é.pdf')]),
            ['C:\\a\\plan.dwg', 'D:\\é.pdf'])

    def test_un_objet_sans_chemin_garde_sa_place(self):
        # La page apparie par rang : un trou décalerait tout le reste.
        self.assertEqual(
            chemins_joints([object(), _Fichier(None), _Fichier('C:\\x.rvt')]),
            ['', '', 'C:\\x.rvt'])

    def test_rien_rend_une_liste_vide(self):
        self.assertEqual(chemins_joints(None), [])
        self.assertEqual(chemins_joints([]), [])


if __name__ == '__main__':
    unittest.main()
