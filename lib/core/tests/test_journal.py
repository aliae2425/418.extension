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

from core import journal


def _lire():
    for handler in journal.logging.getLogger('openarchi').handlers:
        handler.flush()
    with io.open(journal.chemin(), encoding='utf-8') as ouvert:
        return ouvert.read()


class TestJournal(unittest.TestCase):
    def setUp(self):
        journal.vider()

    def tearDown(self):
        journal.vider()

    def test_ecrit_puis_relit(self):
        journal.journal('test').error('bouée %s', 42)
        fin = _lire()
        self.assertIn('bouée 42', fin)
        self.assertIn('openarchi.test', fin)
        self.assertIn('ERROR', fin)

    def test_accents_et_niveaux(self):
        log = journal.journal('accents')
        log.info('café à l\'œil')
        self.assertIn('café à l\'œil', _lire())

    def test_vider_remet_a_zero(self):
        journal.journal('test').info('avant')
        journal.vider()
        self.assertEqual(_lire(), '')

    def test_pas_de_remontee_vers_la_racine_logging(self):
        # Sinon pyRevit reçoit une copie de chaque ligne.
        self.assertFalse(journal.journal('test').parent.propagate)


if __name__ == '__main__':
    unittest.main()
