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

from core.duplication_feuilles import DuplicationOptions
from lib.services import DuplicationJeuxService as _mod
from lib.services.DuplicationJeuxService import DuplicationJeuxService
from lib.viewmodels.MainViewModel import MainViewModel

# La duplication d'une feuille est couverte par
# lib/core/tests/test_duplication_feuilles.py. Ici : le nommage du jeu et le
# rangement des copies dans le nouveau jeu.


@contextlib.contextmanager
def _null_tx(*args, **kwargs):
    yield


class _Objet(object):
    def __init__(self, **kw):
        self.__dict__.update(kw)


class _FakeSheetCollection(object):
    """`SheetCollection.Create` : refuse un nom déjà pris, comme Revit."""
    pris = set()

    @classmethod
    def Create(cls, doc, nom):
        if nom in cls.pris:
            raise ValueError(u'nom déjà pris : %s' % nom)
        cls.pris.add(nom)
        return _Objet(Id=u'jeu:' + nom, Name=nom)


class TestDuplicationJeux(unittest.TestCase):

    def setUp(self):
        _FakeSheetCollection.pris = set([u'Lot A'])
        self._anciens = (_mod.SheetCollection, _mod.revit_transaction)
        _mod.SheetCollection = _FakeSheetCollection
        _mod.revit_transaction = _null_tx
        self.svc = DuplicationJeuxService(None)
        self.appels = []
        self.copies = []

        def _duplicate_one(sheet, options, index, rang=None):
            self.appels.append((sheet.SheetNumber, index, rang))
            self.copies.append(_Objet(SheetCollectionId=None))
            return self.copies[-1]
        self.svc._duplicate_one = _duplicate_one

    def tearDown(self):
        _mod.SheetCollection, _mod.revit_transaction = self._anciens

    def _lancer(self, **options):
        jeu = _Objet(Id=1, Name=u'Lot A')
        feuilles = [_Objet(SheetNumber=u'A101'), _Objet(SheetNumber=u'A102')]
        return self.svc.duplicate_collections([(jeu, feuilles)],
                                              DuplicationOptions(**options))

    def test_nom_du_jeu_suit_la_regle_de_nommage(self):
        self._lancer(collection_suffix=u' - copie {n}', count=2)
        self.assertIn(u'Lot A - copie 1', _FakeSheetCollection.pris)
        self.assertIn(u'Lot A - copie 2', _FakeSheetCollection.pris)

    def test_nom_pris_recoit_un_suffixe(self):
        self._lancer()  # aucun renommage : « Lot A » existe déjà
        self.assertIn(u'Lot A (2)', _FakeSheetCollection.pris)

    def test_les_copies_sont_rangees_dans_le_nouveau_jeu(self):
        cree = self._lancer(collection_prefix=u'B-', count=2)
        self.assertEqual(cree, 4)
        self.assertEqual([c.SheetCollectionId for c in self.copies],
                         [u'jeu:B-Lot A'] * 2 + [u'jeu:B-Lot A (2)'] * 2)
        # {n} = numéro de copie, {i} = rang global des feuilles
        self.assertEqual(self.appels, [(u'A101', 1, 1), (u'A102', 1, 2),
                                       (u'A101', 2, 3), (u'A102', 2, 4)])


class TestApercuJeux(unittest.TestCase):

    def test_apercu_jeu_puis_feuilles_puis_vues(self):
        vm = MainViewModel()
        vm.charger([(1, u'2 f.', u'Lot A'), (2, u'0 f.', u'Lot B')], [1],
                   {1: [(u'A101', u'RDC', [u'Plan RDC']), (u'A102', u'R+1', [])]})
        self.assertEqual(vm.Mode, u'params')
        options = vm.OptionsVM
        self.assertTrue(options.AvecJeu)
        options.JeuSuffix = u' {n}'
        options.NumberSuffix = u'-{n}'
        options.Count = u'2'
        self.assertEqual([(j.Apres, [f.Apres for f in j.Enfants])
                          for j in options.PreviewGroups],
                         [(u'Lot A 1', [u'A101-1 \u00b7 RDC', u'A102-1 \u00b7 R+1']),
                          (u'Lot A 2', [u'A101-2 \u00b7 RDC', u'A102-2 \u00b7 R+1'])])
        self.assertEqual(options.build_options().collection_suffix, u' {n}')
        # Vue renommée : rangée sous sa feuille, même {i} qu'elle.
        options.ViewSuffix = u'_{i}'
        feuille = options.PreviewGroups[1].Enfants[0]
        self.assertEqual([(v.Avant, v.Apres) for v in feuille.Enfants],
                         [(u'Plan RDC', u'Plan RDC_3')])

    def test_apercu_jeu_seul_ou_rien(self):
        vm = MainViewModel()
        vm.charger([(1, u'1 f.', u'Lot A')], [1], {1: [(u'A101', u'RDC', [])]})
        options = vm.OptionsVM
        self.assertFalse(options.HasPreview)
        options.JeuPrefix = u'B-'
        self.assertEqual([(j.Apres, j.HasEnfants) for j in options.PreviewGroups],
                         [(u'B-Lot A', False)])


if __name__ == '__main__':
    unittest.main()
