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

import lib.services.RenameCollectionService as module_service
from lib.viewmodels.MainViewModel import MainViewModel


class _El(object):
    """Double d'élément Revit : Id + Name (+ SheetNumber pour une feuille).
    `pris` = valeurs que « Revit » refuse (nom ou numéro déjà utilisé)."""

    def __init__(self, iid, nom, numero=None, pris=()):
        self.Id = iid
        self._pris = set(pris)
        self.Name = nom
        if numero is not None:
            self.SheetNumber = numero

    def __setattr__(self, attr, valeur):
        if attr in ('Name', 'SheetNumber') and valeur in self.__dict__.get('_pris', ()):
            raise ValueError(valeur)
        object.__setattr__(self, attr, valeur)


@contextlib.contextmanager
def _sans_transaction(doc, nom):
    yield


# Hors Revit, pas de Transaction : le service écrit directement sur les doubles.
module_service.revit_transaction = _sans_transaction


def _arbre():
    legende = _El(30, u'Légende')
    a101 = _El(10, u'RDC', numero=u'A101')
    a102 = _El(11, u'R+1', numero=u'A102')
    jeu = _El(1, u'APD')
    autre = _El(2, u'PRO')
    return {
        1: (jeu, [(a101, [_El(20, u'APD - Plan RDC'), legende]),
                  (a102, [_El(21, u'APD - Plan R+1'), legende])]),
        2: (autre, [(_El(12, u'Coupe', numero=u'P101'), [])]),
    }


class TestCascade(unittest.TestCase):

    def _vm(self, arbre, ids=(1,)):
        vm = MainViewModel(service=module_service.RenameCollectionService(None))
        vm.charger([(i, u'', arbre[i][0].Name) for i in sorted(arbre)], list(ids), arbre)
        return vm

    def test_mode_initial(self):
        self.assertEqual(self._vm(_arbre()).Mode, u'nommage')
        self.assertEqual(self._vm(_arbre(), ids=()).Mode, u'selection')

    def test_par_defaut_seul_le_jeu_est_renomme(self):
        arbre = _arbre()
        vm = self._vm(arbre)
        n = vm.NamingVM
        n.JeuFind, n.JeuReplace = u'APD', u'PRO2'
        n.NumberPrefix = u'X'   # bloc Feuilles inactif : ignoré
        self.assertEqual([(l.Categorie, l.Ancien, l.Nouveau) for l in n.PreviewGroups],
                         [(u'Jeu', u'APD', u'PRO2')])
        self.assertEqual(vm.lancer(), 1)
        self.assertEqual(arbre[1][0].Name, u'PRO2')
        self.assertEqual(arbre[1][1][0][0].SheetNumber, u'A101')

    def test_cascade_complete(self):
        arbre = _arbre()
        vm = self._vm(arbre)
        n = vm.NamingVM
        n.JeuSuffix = u' bis'
        n.FeuillesActif = True
        n.NumberFind, n.NumberReplace = u'^A', u'B'
        n.NameSuffix = u' ({n})'
        n.VuesActif = True
        n.VueFind, n.VueReplace = u'^APD', u'PRO'
        self.assertEqual(vm.lancer(), 1 + 2 + 2 + 2)
        jeu, feuilles = arbre[1]
        self.assertEqual(jeu.Name, u'APD bis')
        self.assertEqual([(f.SheetNumber, f.Name) for f, _ in feuilles],
                         [(u'B101', u'RDC (1)'), (u'B102', u'R+1 (2)')])
        self.assertEqual([v.Name for v in feuilles[0][1]], [u'PRO - Plan RDC', u'Légende'])
        self.assertEqual(feuilles[1][1][0].Name, u'PRO - Plan R+1')
        # jeu non sélectionné : intact
        self.assertEqual(arbre[2][0].Name, u'PRO')

    def test_vue_partagee_renommee_une_fois(self):
        arbre = _arbre()
        vm = self._vm(arbre)
        n = vm.NamingVM
        n.JeuActif = False
        n.VuesActif = True
        n.VuePrefix = u'Z-'
        self.assertEqual([l.Ancien for l in n.PreviewGroups],
                         [u'APD - Plan RDC', u'Légende', u'APD - Plan R+1'])
        vm.lancer()
        self.assertEqual(arbre[1][1][0][1][1].Name, u'Z-Légende')

    def test_selection_change_l_apercu(self):
        vm = self._vm(_arbre())
        vm.NamingVM.JeuPrefix = u'_'
        vm.SelectionVM.select_all()
        self.assertEqual([l.Nouveau for l in vm.NamingVM.PreviewGroups], [u'_APD', u'_PRO'])

    def test_collision_suffixe_etoile(self):
        jeu = _El(1, u'APD', pris=(u'PRO',))
        arbre = {1: (jeu, [])}
        vm = self._vm(arbre)
        vm.NamingVM.JeuFind, vm.NamingVM.JeuReplace = u'APD', u'PRO'
        vm.lancer()
        self.assertEqual(jeu.Name, u'PRO*')

    def test_regex_invalide_signalee(self):
        vm = self._vm(_arbre())
        vm.NamingVM.JeuFind = u'('
        self.assertTrue(vm.NamingVM.HasRegexError)
        self.assertFalse(vm.NamingVM.HasPreview)


if __name__ == '__main__':
    unittest.main()
