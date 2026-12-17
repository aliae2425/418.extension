# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SHARED_LIB = os.path.abspath(os.path.join(_HERE, '..', '..', '..', '..', 'lib'))
if _SHARED_LIB not in sys.path:
    sys.path.insert(0, _SHARED_LIB)
_BUTTON = os.path.abspath(os.path.join(_HERE, '..'))
if _BUTTON not in sys.path:
    sys.path.insert(0, _BUTTON)

from lib.services import ExclusionService as ex


class _Cfg(object):
    def __init__(self, **kw):
        self.d = kw

    def get(self, cle, defaut=u''):
        return self.d.get(cle, defaut)


class TestExclusionService(unittest.TestCase):

    def test_aller_retour_config(self):
        noms = {u'2.5mm Arial', u'Cote é'}
        self.assertEqual(ex.decoder(ex.encoder(noms)), noms)
        self.assertEqual(ex.decoder(u''), set())
        self.assertEqual(ex.decoder(u' ; a ;'), {u'a'})

    def test_lire_config(self):
        lu = ex.lire_config(_Cfg(exclure_lignes=u'Cachées;Axes'))
        self.assertEqual(lu, {'textes': set(), 'lignes': {u'Cachées', u'Axes'},
                              'pochages': set(), 'cotes': set()})

    def test_avec_annotations_ignore_les_exclusions(self):
        lu = ex.lire_config(_Cfg(exclure_cotes=u'Cote 2mm',
                                 export_avec_annotations=u'1'))
        self.assertFalse(any(lu.values()))

    def test_groupe_resume_et_persistance(self):
        from lib.viewmodels.items import ExclusionGroupeVM
        ecrit = []
        g = ExclusionGroupeVM(u'Types de cote', [u'A', u'B', u'C'], {u'B'},
                              on_change=lambda: ecrit.append(list(g.Coches)))
        self.assertEqual(g.Resume, u'B')
        g.Items[0].IsActif = True
        self.assertEqual(g.Resume, u'2 exclus')
        self.assertEqual(ecrit, [[u'A', u'B']])
        g.Items[0].IsActif = g.Items[1].IsActif = False
        self.assertEqual(g.Resume, u'Aucun')

    def test_cibles_par_genre(self):
        paires = [(1, 'textes', u'Note'), (2, 'lignes', u'Note'),
                  (3, 'lignes', u'Axes'), (4, 'pochages', u'')]
        exclus = {'textes': {u'Note'}, 'lignes': {u'Axes'}, 'pochages': {u''}}
        # Même nom, genre différent : seul le genre visé est masqué.
        self.assertEqual(ex.cibles(paires, exclus), [1, 3])

    def test_masque_sans_exclusion_ne_touche_a_rien(self):
        # Hors Revit (DB None) ou rien d'exclu : le bloc s'exécute tel quel.
        passe = []
        with ex.masque(object(), [], {'textes': set()}):
            passe.append(1)
        self.assertEqual(passe, [1])


if __name__ == '__main__':
    unittest.main()
