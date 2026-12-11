# -*- coding: utf-8 -*-
"""Les outils des boutons 418 : ce qui se vérifie sans Revit.

Le chargeur de boutons (deux ``services`` homonymes ne se mélangent pas) et
la traduction des arguments du modèle vers les options des services.
"""
from __future__ import unicode_literals
import os
import shutil
import sys
import tempfile
import unittest

_LIB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if _LIB not in sys.path:
    sys.path.insert(0, _LIB)

from rvt import bundles, registre                               # noqa: E402
from rvt.base import ErreurOutil                                # noqa: E402
from rvt.outils import maison                                   # noqa: E402


class TestBouton(unittest.TestCase):
    def setUp(self):
        self.racine = tempfile.mkdtemp()
        for nom in ('A', 'B'):
            dossier = os.path.join(self.racine, nom, 'lib', 'services')
            os.makedirs(dossier)
            open(os.path.join(dossier, '__init__.py'), 'w').close()
            with open(os.path.join(dossier, 'qui.py'), 'w') as f:
                f.write('NOM = %r\n' % nom)

    def tearDown(self):
        shutil.rmtree(self.racine)

    def _qui(self, nom):
        with bundles.bouton(nom, racine=self.racine):
            from services.qui import NOM
            return NOM

    def test_deux_boutons_homonymes_ne_se_melangent_pas(self):
        self.assertEqual(self._qui('A'), 'A')
        self.assertEqual(self._qui('B'), 'B')

    def test_tout_est_remis_en_place(self):
        avant = list(sys.path)
        self._qui('A')
        self.assertEqual(sys.path, avant)
        self.assertNotIn('services', sys.modules)

    def test_un_bouton_absent_le_dit(self):
        with self.assertRaises(ImportError):
            with bundles.bouton('nulle-part', racine=self.racine):
                pass

    def test_les_vrais_boutons_existent(self):
        for chemin in (maison.AUDIT, maison.EXPORT, maison.VUES):
            self.assertTrue(os.path.isdir(
                os.path.join(bundles.ONGLET, chemin, 'lib')), chemin)


class TestArguments(unittest.TestCase):
    def test_les_outils_sont_declares(self):
        for nom in ('aligner', 'renommer', 'dupliquer_feuilles',
                    'dupliquer_vues', 'audit', 'export_lot'):
            self.assertIn('revit_' + nom, registre.OUTILS)
        self.assertTrue(registre.OUTILS['revit_export_lot'].irreversible)
        self.assertFalse(registre.OUTILS['revit_audit'].ecrit)

    def test_renommer_sans_regle_refuse(self):
        with self.assertRaises(ErreurOutil):
            maison.services_de_renommage('vues', {})

    def test_regex_invalide_refusee(self):
        with self.assertRaises(ErreurOutil):
            maison.services_de_renommage('vues', {'rechercher': '(',
                                                  'regex': True})

    def test_feuilles_numero_et_nom(self):
        s = maison.services_de_renommage(
            'feuilles', {'prefixe': 'X', 'champs': ['numero', 'nom']})
        self.assertEqual(sorted(s), ['nom', 'numero'])
        self.assertEqual(s['nom'].apply('A'), 'XA')

    def test_options_de_duplication(self):
        o = maison.options_feuilles({'copies': 2, 'numero': {'suffixe': '-B'},
                                     'inclure': {'cotes': True, 'vues': False}})
        self.assertEqual((o.count, o.number_suffix), (2, '-B'))
        self.assertTrue(o.include_dimensions)
        self.assertFalse(o.include_views)

    def test_mode_de_vue_inconnu_refuse(self):
        with self.assertRaises(ErreurOutil):
            maison.options_feuilles({'mode_vues': 'nawak'})

    def test_drapeaux_d_export(self):
        self.assertEqual(maison.drapeaux([{'nom': 'APS', 'carnet': True}]),
                         [('APS', True, True, False, True)])
        with self.assertRaises(ErreurOutil):
            maison.drapeaux([{'nom': 'APS', 'pdf': False}])


if __name__ == '__main__':
    unittest.main()
