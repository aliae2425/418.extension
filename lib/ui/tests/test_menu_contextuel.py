# -*- coding: utf-8 -*-
"""Menu contextuel : entrées selon la sélection, classes fidèles aux dossiers."""
from __future__ import unicode_literals
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.abspath(os.path.join(_HERE, '..', '..'))
if _LIB not in sys.path:
    sys.path.insert(0, _LIB)

from ui import menu_contextuel as mc

_TAB = os.path.join(_LIB, '..', '418.tab')


class TestMenuContextuel(unittest.TestCase):
    def test_entrees_selon_la_selection(self):
        self.assertEqual(mc.entrees(0, 0, 0), [])
        self.assertEqual([l for l, _ in mc.entrees(0, 2, 0)],
                         [u'418 · Dupliquer les feuilles', u'418 · Renommer les feuilles'])
        self.assertEqual(len(mc.entrees(1, 1, 3)), 6)

    def test_chaque_classe_correspond_a_un_bouton(self):
        """Nom que pyRevit génère pour chaque bouton des panneaux Duplicate
        et Rename : renommer un dossier sans suivre ici casse le menu."""
        generees = set()
        for panneau in ('Duplicate', 'Rename'):
            pile = os.path.join(_TAB, panneau + '.panel', 'col1.stack')
            for bouton in os.listdir(pile):
                if bouton.endswith('.pushbutton'):
                    nom = bouton[:-len('.pushbutton')].lower()
                    generees.add('_418_418_{0}_col1_{1}'.format(
                        panneau.lower(),
                        nom.replace('-', 'MINUS').replace(' ', '')))
        utilisees = set(c for _, c in mc._JEUX + mc._FEUILLES + mc._VUES)
        self.assertEqual(utilisees - generees, set())


if __name__ == '__main__':
    unittest.main()
