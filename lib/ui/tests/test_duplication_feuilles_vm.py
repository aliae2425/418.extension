# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SHARED_LIB = os.path.abspath(os.path.join(_HERE, '..', '..'))
if _SHARED_LIB not in sys.path:
    sys.path.insert(0, _SHARED_LIB)

from ui.base.DuplicationFeuillesVM import DuplicationFeuillesVM


class TestDuplicationFeuillesVM(unittest.TestCase):
    def test_defauts_mappent_vers_options(self):
        o = DuplicationFeuillesVM().build_options()
        self.assertEqual(o.view_prefix, u'')
        self.assertTrue(o.include_views)
        self.assertFalse(o.include_dimensions)
        self.assertEqual(o.view_duplicate_option, u'duplicate')

    def test_modifs_se_refletent_dans_options(self):
        vm = DuplicationFeuillesVM()
        vm.ViewPrefix = u'DUP_'
        vm.NumberSuffix = u'-b'
        vm.IncludeDimensions = True
        vm.UseExistingLegends = False
        vm.ViewDuplicateOption = u'as_dependent'
        o = vm.build_options()
        self.assertEqual(o.view_prefix, u'DUP_')
        self.assertEqual(o.number_suffix, u'-b')
        self.assertTrue(o.include_dimensions)
        self.assertFalse(o.use_existing_legends)
        self.assertEqual(o.view_duplicate_option, u'as_dependent')

    def test_count_multiplie_les_lignes_d_apercu(self):
        vm = DuplicationFeuillesVM()
        vm.NumberSuffix = u'-b'
        vm.set_source_items([(u'A101', u'Plan RDC'), (u'A102', u'Plan R+1')])
        self.assertEqual(len(vm.PreviewGroups), 2)
        vm.Count = u'3'
        self.assertEqual(len(vm.PreviewGroups), 6)
        self.assertEqual(vm.build_options().count, 3)

    def test_count_invalide_retombe_sur_une_ligne_par_feuille(self):
        vm = DuplicationFeuillesVM()
        vm.NumberSuffix = u'-b'
        vm.set_source_items([(u'A101', u'Plan RDC')])
        vm.Count = u''
        self.assertEqual(len(vm.PreviewGroups), 1)

    def test_token_n_numerote_les_copies_dans_l_apercu(self):
        vm = DuplicationFeuillesVM()
        vm.NumberSuffix = u'_{n}'
        vm.Count = u'2'
        vm.set_source_items([(u'A101', u'Plan RDC')])
        self.assertEqual([g.Apres for g in vm.PreviewGroups],
                         [u'A101_1 \u00b7 Plan RDC', u'A101_2 \u00b7 Plan RDC'])

    def test_token_i_suit_le_rang_global_dans_l_apercu(self):
        vm = DuplicationFeuillesVM()
        vm.NumberSuffix = u'_{n}-{i}'
        vm.Count = u'2'
        vm.set_source_items([(u'A101', u'Plan RDC'), (u'A102', u'Plan R+1')])
        self.assertEqual([g.Apres.split(u' ')[0] for g in vm.PreviewGroups],
                         [u'A101_1-1', u'A101_2-2', u'A102_1-3', u'A102_2-4'])

    def test_un_niveau_ne_parait_que_si_ses_champs_sont_remplis(self):
        """Rien de rempli : aperçu vide. Champ Vue seul : la feuille paraît
        en en-tête de ses vues ; case « Vues » décochée : plus rien."""
        vm = DuplicationFeuillesVM()
        vm.set_source_items([(u'A101', u'RDC', [u'Plan RDC', u'Coupe AA']),
                             (u'A102', u'R+1', [])])
        self.assertFalse(vm.HasPreview)
        vm.ViewSuffix = u'_{i}'
        self.assertEqual([g.Avant for g in vm.PreviewGroups], [u'A101 \u2014 RDC'])
        self.assertEqual([(v.Avant, v.Apres) for v in vm.PreviewGroups[0].Enfants],
                         [(u'Plan RDC', u'Plan RDC_1'), (u'Coupe AA', u'Coupe AA_1')])
        self.assertTrue(vm.PreviewGroups[0].HasEnfants)
        vm.IncludeViews = False
        self.assertFalse(vm.HasPreview)
        vm.NameSuffix = u'*'
        self.assertEqual(len(vm.PreviewGroups), 2)
        self.assertFalse(vm.PreviewGroups[0].HasEnfants)

    def test_le_depliage_survit_a_une_frappe(self):
        vm = DuplicationFeuillesVM()
        vm.Count = u'2'
        vm.set_source_items([(u'A101', u'RDC', [u'Plan RDC'])])
        vm.ViewSuffix = u'_a'
        self.assertFalse(vm.PreviewGroups[0].Ouvert)
        vm.PreviewGroups[1].Ouvert = True
        vm.ViewSuffix = u'_ab'
        self.assertEqual([g.Ouvert for g in vm.PreviewGroups], [False, True])
        vm.PreviewGroups[1].Ouvert = False
        vm.NameSuffix = u'*'
        self.assertFalse(vm.PreviewGroups[1].Ouvert)


if __name__ == '__main__':
    unittest.main()
