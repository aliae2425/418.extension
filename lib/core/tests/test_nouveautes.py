# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import io
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SHARED_LIB = os.path.abspath(os.path.join(_HERE, '..', '..'))  # -> lib
if _SHARED_LIB not in sys.path:
    sys.path.insert(0, _SHARED_LIB)

from core import nouveautes


class _CfgFactice(object):
    """Même API que UserConfig (get/set), sans disque."""

    def __init__(self):
        self.donnees = {}

    def get(self, key, default=None):
        return self.donnees.get(key, default)

    def set(self, key, value):
        self.donnees[key] = value


class TestNouveautes(unittest.TestCase):
    def setUp(self):
        self.cfg = _CfgFactice()

    def test_premiere_fois(self):
        self.assertTrue(nouveautes.a_afficher('2.13.0', self.cfg))

    def test_meme_version_deja_vue(self):
        nouveautes.marquer_vue('2.13.0', self.cfg)
        self.assertFalse(nouveautes.a_afficher('2.13.0', self.cfg))

    def test_nouvelle_version(self):
        nouveautes.marquer_vue('2.12.0', self.cfg)
        self.assertTrue(nouveautes.a_afficher('2.13.0', self.cfg))

    def test_version_illisible_jamais_affichee(self):
        self.assertFalse(nouveautes.a_afficher('', self.cfg))

    def test_url(self):
        self.assertEqual(
            nouveautes.url('2.13.0'),
            'https://cloud.418.archi/news/v2.13.0')

    def test_url_accueil(self):
        self.assertEqual(
            nouveautes.url_accueil('2.13.0'),
            'https://cloud.418.archi/landextention?version=2.13.0')

    def test_avec_theme(self):
        self.assertEqual(nouveautes.avec_theme('https://x/a', 'sombre'),
                         'https://x/a?theme=sombre')
        self.assertEqual(nouveautes.avec_theme('https://x/?version=1', 'clair'),
                         'https://x/?version=1&theme=clair')

    def test_lire_version(self):
        racine = os.path.abspath(os.path.join(_SHARED_LIB, '..'))
        with io.open(os.path.join(racine, 'VERSION'), encoding='utf-8') as f:
            attendu = f.read().strip()
        self.assertTrue(attendu)
        self.assertEqual(nouveautes.lire_version(), attendu)


if __name__ == '__main__':
    unittest.main()
