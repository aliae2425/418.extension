# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os
import re
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SHARED_LIB = os.path.abspath(os.path.join(_HERE, '..', '..', '..', '..', 'lib'))
if _SHARED_LIB not in sys.path:
    sys.path.insert(0, _SHARED_LIB)
_BUTTON = os.path.abspath(os.path.join(_HERE, '..'))
if _BUTTON not in sys.path:
    sys.path.insert(0, _BUTTON)

# Isole la persistance UserConfig dans un dossier temporaire (jamais le config réel).
import tempfile as _tf
os.environ['PY418_CONFIG_DIR'] = _tf.mkdtemp(prefix='418test_')

from lib.services.NamingService import NamingService


class FakeParameter(object):
    """Faux paramètre Revit exposant AsString/AsValueString/Definition."""

    def __init__(self, name, value):
        self.Definition = FakeDefinition(name)
        self._value = value

    def AsString(self):
        return self._value

    def AsValueString(self):
        return self._value

    @property
    def StorageType(self):
        return None

    def AsInteger(self):
        return 0

    def AsDouble(self):
        return 0.0

    def AsElementId(self):
        return None


class FakeDefinition(object):
    def __init__(self, name):
        self.Name = name


class FakeElement(object):
    """Faux élément Revit : LookupParameter + .Parameters, + attributs
    directs (SheetNumber/Name) pour exercer les jetons spéciaux."""

    def __init__(self, values, sheet_number=None, name=None):
        self._values = dict(values or {})
        if sheet_number is not None:
            self.SheetNumber = sheet_number
        if name is not None:
            self.Name = name

    def LookupParameter(self, name):
        if name in self._values:
            return FakeParameter(name, self._values[name])
        return None

    @property
    def Parameters(self):
        return [FakeParameter(n, v) for n, v in self._values.items()]


class FakeConfig(object):
    """Faux UserConfig en mémoire pour exercer le round-trip save/load."""

    def __init__(self):
        self._store = {}

    def get(self, key, default=None):
        return self._store.get(key, default)

    def set(self, key, value):
        self._store[key] = value
        return True


class TestNamingServiceResolution(unittest.TestCase):
    def setUp(self):
        self.service = NamingService(doc=None, config=FakeConfig())

    def test_resolution_pattern_simple(self):
        rows = [{'Name': 'X', 'Prefix': 'a-', 'Suffix': '-b'}]
        elem = FakeElement({'X': '42'})
        self.assertEqual(self.service.resolve_for_element(elem, rows), 'a-42-b')

    def test_date_annee_quatre_chiffres(self):
        rows = [{'Name': 'Date: Année', 'Prefix': '', 'Suffix': ''}]
        elem = FakeElement({})
        result = self.service.resolve_for_element(elem, rows)
        self.assertRegexpMatches(result, r'^\d{4}$') if hasattr(
            self, 'assertRegexpMatches') else self.assertTrue(
            re.match(r'^\d{4}$', result))

    def test_valeur_dotnet_invalide_nettoyee(self):
        rows = [{'Name': 'X', 'Prefix': 'a-', 'Suffix': '-b'}]
        elem = FakeElement({
            'X': '<Autodesk.Revit.DB.WallType object at 0x00000123456789AB>'
        })
        result = self.service.resolve_for_element(elem, rows)
        self.assertNotIn('Autodesk.Revit.DB', result)
        self.assertNotIn('object at', result)
        # Valeur nettoyée -> vide, donc uniquement prefix+suffix restent.
        self.assertEqual(result, 'a--b')

    def test_build_pattern(self):
        rows = [
            {'Name': 'Numero_Feuille', 'Prefix': '', 'Suffix': '-'},
            {'Name': 'date_day', 'Prefix': '', 'Suffix': ''},
        ]
        self.assertEqual(
            self.service.build_pattern(rows),
            '{Numero_Feuille}-{date_day}')

    def test_row_sans_name_ignoree(self):
        rows = [{'Name': '', 'Prefix': 'x', 'Suffix': 'y'}]
        elem = FakeElement({})
        self.assertEqual(self.service.resolve_for_element(elem, rows), '')


class TestNamingServiceJetons(unittest.TestCase):
    """Nouveau système de nommage à jetons : `pattern` est une chaîne."""

    def setUp(self):
        self.service = NamingService(doc=None, config=FakeConfig())

    def test_jeton_numero(self):
        elem = FakeElement({}, sheet_number='A-101')
        self.assertEqual(self.service.resolve_for_element(elem, '{numero}'), 'A-101')

    def test_jeton_nom(self):
        elem = FakeElement({}, name='Plan Rez de chaussee')
        self.assertEqual(self.service.resolve_for_element(elem, '{nom}'), 'Plan Rez de chaussee')

    def test_jeton_nom_tiret(self):
        elem = FakeElement({}, name='Plan Rez de chaussee')
        self.assertEqual(
            self.service.resolve_for_element(elem, '{nom_tiret}'),
            'Plan-Rez-de-chaussee')

    def test_jeton_nom_underscore(self):
        elem = FakeElement({}, name='Plan Rez de chaussee')
        self.assertEqual(
            self.service.resolve_for_element(elem, '{nom_underscore}'),
            'Plan_Rez_de_chaussee')

    def test_jeton_date_annee_quatre_chiffres(self):
        result = self.service.resolve_for_element(None, '{date_annee}')
        self.assertTrue(re.match(r'^\d{4}$', result))

    def test_jeton_date_complete(self):
        result = self.service.resolve_for_element(None, '{date}')
        self.assertTrue(re.match(r'^\d{4}-\d{2}-\d{2}$', result))

    def test_jeton_param_nomme(self):
        elem = FakeElement({'Phase': 'DCE'})
        self.assertEqual(self.service.resolve_for_element(elem, '{param:Phase}'), 'DCE')

    def test_jeton_inconnu_devient_vide(self):
        elem = FakeElement({})
        self.assertEqual(self.service.resolve_for_element(elem, '{ce_jeton_n_existe_pas}'), '')

    def test_motif_mixte_numero_nom(self):
        elem = FakeElement({}, sheet_number='A-101', name='Plan RDC')
        self.assertEqual(
            self.service.resolve_for_element(elem, '{numero}-{nom}'),
            'A-101-Plan RDC')

    def test_elem_none_jetons_param_donnent_vide_mais_date_fonctionne(self):
        result = self.service.resolve_for_element(None, '{numero}_{date_jour}')
        self.assertTrue(re.match(r'^_\d{2}$', result))

    def test_pattern_liste_rows_toujours_supporte(self):
        """Compat : `pattern` peut toujours être une liste de rows (ancien
        système) -- convertie en chaîne à jetons puis résolue."""
        rows = [{'Name': 'Date: Année', 'Prefix': '', 'Suffix': ''}]
        elem = FakeElement({})
        result = self.service.resolve_for_element(elem, rows)
        self.assertTrue(re.match(r'^\d{4}$', result))

    def test_available_tokens_contient_les_jetons_generiques(self):
        tokens = [t['token'] for t in self.service.available_tokens()]
        for attendu in ('{numero}', '{nom}', '{date}', '{param:NOM}', '{titre}'):
            self.assertIn(attendu, tokens)

    def test_available_tokens_ne_contient_plus_les_raccourcis_projet(self):
        """Les 4 raccourcis {projet_*} et le {param_projet:NOM} générique ont
        été retirés de la liste statique (désormais énumérés dynamiquement
        depuis ProjectInformation via project_param_tokens())."""
        tokens = [t['token'] for t in self.service.available_tokens()]
        for retire in ('{projet_nom}', '{projet_numero}', '{projet_client}',
                       '{projet_statut}', '{param_projet:NOM}'):
            self.assertNotIn(retire, tokens)

    def test_available_tokens_categories_systeme_feuille_jeu(self):
        par_token = dict((e['token'], e['source']) for e in self.service.available_tokens())
        self.assertEqual(par_token['{date}'], 'systeme')
        self.assertEqual(par_token['{date_annee}'], 'systeme')
        self.assertEqual(par_token['{numero}'], 'feuille')
        self.assertEqual(par_token['{param:NOM}'], 'feuille')
        self.assertEqual(par_token['{titre}'], 'jeu')

    def test_available_tokens_porte_un_label_court(self):
        entrees = self.service.available_tokens()
        for entree in entrees:
            self.assertIn('label', entree)
            self.assertTrue(entree['label'])

        par_token = dict((e['token'], e['label']) for e in entrees)
        self.assertEqual(par_token['{numero}'], 'numéro')
        self.assertEqual(par_token['{nom}'], 'nom')
        self.assertEqual(par_token['{date_annee}'], 'année')


class TestNamingServiceFiltreRegex(unittest.TestCase):
    """`{jeton|regex}` : extraction d'une partie de la valeur résolue."""

    def setUp(self):
        self.service = NamingService(doc=None, config=FakeConfig())
        self.elem = FakeElement(
            {'Phase': 'APD indice B', 'Ref': 'a:12'},
            sheet_number='A-012', name='Plan RDC haut')

    def r(self, motif):
        return self.service.resolve_for_element(self.elem, motif)

    def test_sans_groupe_garde_la_correspondance(self):
        self.assertEqual(self.r(r'{numero|\d+}'), '012')

    def test_groupe_garde_le_premier(self):
        self.assertEqual(self.r(r'{nom|(\w+)$}'), 'haut')
        self.assertEqual(self.r(r'{numero|(\w)-(\d+)}'), 'A')

    def test_groupe_optionnel_non_capture_donne_vide(self):
        self.assertEqual(self.r(r'{numero|(Z)?A}'), '')

    def test_sans_correspondance_donne_vide(self):
        self.assertEqual(self.r(r'x{numero|Z+}y'), 'xy')

    def test_regex_invalide_vide_et_journalisee(self):
        import lib.services.NamingService as module
        traces = []
        origine = module._signaler
        module._signaler = lambda motif, erreur: traces.append(motif)
        try:
            self.assertEqual(self.r(r'x{numero|(}y'), 'xy')
        finally:
            module._signaler = origine
        self.assertEqual(traces, ['('])

    def test_quantificateur_entre_accolades(self):
        self.assertEqual(self.r(r'{numero|\d{3}}'), '012')
        self.assertEqual(self.r(r'{nom|\w{2,4}}'), 'Plan')
        self.assertEqual(self.r(r'{numero|\d{2}}_{nom|\w{3}$}'), '01_aut')

    def test_alternance_apres_le_premier_pipe(self):
        self.assertEqual(self.r(r'{nom|RDC|R\+1}'), 'RDC')

    def test_regex_contenant_deux_points(self):
        self.assertEqual(self.r(r'{param:Ref|:(\d+)}'), '12')
        self.assertEqual(self.r(r'{numero|(?:A)-(\d+)}'), '012')

    def test_filtre_sur_param(self):
        self.assertEqual(self.r(r'{param:Phase|^\w+}'), 'APD')

    def test_filtre_vide_equivaut_au_jeton_nu(self):
        self.assertEqual(self.r('{numero|}'), 'A-012')

    def test_non_regression_jetons_nus(self):
        self.assertEqual(self.r('{numero}_{nom}'), 'A-012_Plan RDC haut')
        self.assertEqual(self.r('{param:Phase}'), 'APD indice B')
        self.assertEqual(self.r('{numero'), '{numero')
        # Accolades doublées : l'extérieure reste littérale, comme avant.
        self.assertEqual(self.r('{{numero}}'), '{A-012}')

    def test_aide_porte_le_gabarit_regex(self):
        par_token = dict((e['token'], e) for e in self.service.available_tokens())
        self.assertEqual(par_token['{jeton|regex}']['label'], 'extrait (regex)')

    def test_apercu_projet_applique_le_filtre(self):
        self.service._project_info_elem_cache = FakeElement({'Client': 'ACME 2026'})
        self.assertEqual(
            self.service.resolve_project_values(r'{param_projet:Client|\d+}_{numero|\d+}'),
            r'2026_{numero|\d+}')


class TestNamingServiceProjectParams(unittest.TestCase):
    """Énumération des paramètres projet (ProjectInformation) + aperçu
    'projet seulement'. Le cache ProjectInfo est pré-alimenté pour contourner
    le collector DB indisponible hors Revit."""

    def setUp(self):
        self.service = NamingService(doc=None, config=FakeConfig())
        elem = FakeElement(
            {'Client': 'ACME', 'Numero de projet': 'P-2026', 'Adresse': '1 rue X'},
            name='MonProjet')
        self.service._project_info_elem_cache = elem

    def test_project_param_tokens_nom_valeur_token_source(self):
        toks = self.service.project_param_tokens()
        par_nom = dict((t['label'], t) for t in toks)
        self.assertIn('Client', par_nom)
        self.assertEqual(par_nom['Client']['value'], 'ACME')
        self.assertEqual(par_nom['Client']['token'], '{param_projet:Client}')
        self.assertEqual(par_nom['Client']['source'], 'projet')

    def test_project_param_tokens_vide_sans_project_info(self):
        service = NamingService(doc=None, config=FakeConfig())
        self.assertEqual(service.project_param_tokens(), [])

    def test_resolve_project_values_resout_projet_et_laisse_le_reste_litteral(self):
        pattern = '{numero}_{param_projet:Client}_{date}'
        out = self.service.resolve_project_values(pattern)
        self.assertEqual(out, '{numero}_ACME_{date}')

    def test_resolve_project_values_legacy_projet_token_resolu(self):
        # {projet_nom} (legacy, retiré de la palette) reste résolu (propriété
        # .Name de ProjectInfo) -> non littéral.
        out = self.service.resolve_project_values('{projet_nom}')
        self.assertEqual(out, 'MonProjet')

    def test_resolve_project_values_param_projet_inconnu_devient_vide(self):
        out = self.service.resolve_project_values('{param_projet:Inexistant}')
        self.assertEqual(out, '')


class TestNamingServicePersistence(unittest.TestCase):
    def setUp(self):
        self.config = FakeConfig()
        self.service = NamingService(doc=None, config=self.config)

    def test_round_trip_save_load_sheet(self):
        rows = [{'Name': 'Numero_Feuille', 'Prefix': '', 'Suffix': '-'}]
        pattern = self.service.build_pattern(rows)
        self.service.save('sheet', pattern, rows)

        loaded_pattern, loaded_rows = self.service.load('sheet')
        self.assertEqual(loaded_pattern, pattern)
        self.assertEqual(loaded_rows, rows)

    def test_round_trip_save_load_set(self):
        rows = [
            {'Name': 'Date: Jour', 'Prefix': '', 'Suffix': '_'},
            {'Name': 'Date: Mois', 'Prefix': '', 'Suffix': ''},
        ]
        pattern = self.service.build_pattern(rows)
        self.service.save('set', pattern, rows)

        loaded_pattern, loaded_rows = self.service.load('set')
        self.assertEqual(loaded_pattern, pattern)
        self.assertEqual(loaded_rows, rows)

    def test_kind_inconnu_ne_leve_pas(self):
        self.assertFalse(self.service.save('bogus', 'p', []))
        pattern, rows = self.service.load('bogus')
        self.assertEqual(pattern, '')
        self.assertEqual(rows, [])

    def test_config_none_reste_utilisable(self):
        # config=None : le service instancie un UserConfig réel (persistance
        # propre via fichier JSON, indépendante de pyRevit). Le service doit
        # rester utilisable sans lever, quel que soit l'environnement.
        service = NamingService(doc=None, config=None)
        try:
            rows = [{'Name': 'X', 'Prefix': '', 'Suffix': ''}]
            service.save('sheet', service.build_pattern(rows), rows)
            service.load('sheet')
        except Exception as e:
            self.fail('NamingService(config=None) a leve: {!r}'.format(e))

    def test_round_trip_save_load_motif_chaine_sans_rows(self):
        """Motif à jetons enregistré sans rows : `load` rend le même pattern
        et une liste de rows vide."""
        pattern = '{numero}_{nom}_{param:Phase}'
        self.service.save('sheet', pattern)

        loaded_pattern, loaded_rows = self.service.load('sheet')
        self.assertEqual(loaded_pattern, pattern)
        self.assertEqual(loaded_rows, [])


    def test_date_defaut_jour_mois_annee(self):
        self.assertEqual(('{date_jour}.{date_mois}.{date_annee}', []),
                         self.service.load('date'))

    def test_date_aller_retour_sans_rows(self):
        self.assertTrue(self.service.save('date', '{date}'))
        self.assertEqual('{date}', self.config.get('pattern_date'))
        self.assertEqual(('{date}', []), self.service.load('date'))
        # Aucune clé rows parasite pour la date.
        self.assertNotIn('pattern_date_rows', self.config._store)


if __name__ == '__main__':
    unittest.main()
