# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import contextlib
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

import lib.services.DateCartoucheService as module_service
from lib.services.DateCartoucheService import DateCartoucheService


class _Ns(object):
    def __init__(self, **kw):
        self.__dict__.update(kw)


class _Worksharing(object):
    tenus = set()

    @staticmethod
    def GetCheckoutStatus(doc, eid):
        return u'autre' if eid in _Worksharing.tenus else u'libre'


# Double de l'API Revit : seul ce que le service touche.
module_service.DB = _Ns(
    BuiltInParameter=_Ns(SHEET_ISSUE_DATE=u'SHEET_ISSUE_DATE'),
    StorageType=_Ns(String=u'String'),
    CheckoutStatus=_Ns(OwnedByOtherUser=u'autre'),
    WorksharingUtils=_Ns(GetCheckoutStatus=_Worksharing.GetCheckoutStatus),
)

_transactions = []


@contextlib.contextmanager
def _transaction_espion(doc, nom):
    _transactions.append(nom)
    yield


module_service.revit_transaction = _transaction_espion


class _Param(object):
    def __init__(self, valeur, eid=1, lecture_seule=False, stockage=u'String'):
        self.valeur = valeur
        self.IsReadOnly = lecture_seule
        self.StorageType = stockage
        self.Element = _Ns(Id=eid)

    def AsString(self):
        return self.valeur

    def AsValueString(self):
        return self.valeur

    def Set(self, valeur):
        self.valeur = valeur
        return True


class _Feuille(object):
    def __init__(self, numero, param=None, nom_param=u'Date'):
        self.SheetNumber = numero
        self.Name = u'F' + numero
        self._param = param
        self._nom = nom_param

    def get_Parameter(self, bip):
        return self._param if bip == u'SHEET_ISSUE_DATE' else None

    def LookupParameter(self, nom):
        return self._param if nom == self._nom else None


class TestFeuillesAMettreAJour(unittest.TestCase):

    def test_detecte_les_dates_perimees(self):
        a = _Feuille(u'A1', _Param(u'01.01.2026'))
        b = _Feuille(u'A2', _Param(u' 07.12.2026 '))
        items = DateCartoucheService().feuilles_a_mettre_a_jour(
            [a, b], u'', u'07.12.2026')
        self.assertEqual([(f.SheetNumber, act) for f, _p, act in items],
                         [(u'A1', u'01.01.2026')])

    def test_feuille_sans_parametre_ignoree(self):
        sans = _Feuille(u'A1', None)
        autre_nom = _Feuille(u'A2', _Param(u'x'), nom_param=u'Autre')
        items = DateCartoucheService().feuilles_a_mettre_a_jour(
            [sans, autre_nom], u'Date', u'07.12.2026')
        self.assertEqual(items, [])

    def test_parametre_nomme_lu_sur_la_feuille(self):
        f = _Feuille(u'A1', _Param(u''), nom_param=u'Date')
        items = DateCartoucheService().feuilles_a_mettre_a_jour(
            [f], u'Date', u'07.12.2026')
        self.assertEqual(len(items), 1)


class TestMettreAJour(unittest.TestCase):

    def setUp(self):
        del _transactions[:]
        _Worksharing.tenus = set()
        self.doc = _Ns(IsWorkshared=True)

    def _items(self, *params):
        return [(_Feuille(u'A{}'.format(i), p), p, p.valeur)
                for i, p in enumerate(params)]

    def test_une_seule_transaction_et_valeur_ecrite(self):
        p1, p2 = _Param(u'a', eid=1), _Param(u'b', eid=2)
        maj, sautees = DateCartoucheService().mettre_a_jour(
            self.doc, self._items(p1, p2), u'07.12.2026')
        self.assertEqual((maj, sautees), (2, 0))
        self.assertEqual(_transactions, [u'Mise à jour des dates du cartouche'])
        self.assertEqual((p1.valeur, p2.valeur), (u'07.12.2026', u'07.12.2026'))

    def test_lecture_seule_et_non_texte_sautes(self):
        ro = _Param(u'a', lecture_seule=True)
        num = _Param(u'b', stockage=u'Double')
        ok = _Param(u'c')
        maj, sautees = DateCartoucheService().mettre_a_jour(
            self.doc, self._items(ro, num, ok), u'J')
        self.assertEqual((maj, sautees), (1, 2))
        self.assertEqual((ro.valeur, num.valeur, ok.valeur), (u'a', u'b', u'J'))

    def test_element_tenu_par_un_autre_saute(self):
        _Worksharing.tenus = set([5])
        tenu, libre = _Param(u'a', eid=5), _Param(u'b', eid=6)
        maj, sautees = DateCartoucheService().mettre_a_jour(
            self.doc, self._items(tenu, libre), u'J')
        self.assertEqual((maj, sautees), (1, 1))
        self.assertEqual(tenu.valeur, u'a')

    def test_une_feuille_qui_leve_ne_bloque_pas_les_autres(self):
        casse = _Param(u'a')
        casse.Set = None  # appel -> TypeError
        ok = _Param(u'b')
        maj, sautees = DateCartoucheService().mettre_a_jour(
            self.doc, self._items(casse, ok), u'J')
        self.assertEqual((maj, sautees), (1, 1))


class TestParametresTexte(unittest.TestCase):

    def test_texte_modifiable_seulement_trie_et_unique(self):
        def p(nom, stockage=u'String', lecture_seule=False):
            return _Ns(Definition=_Ns(Name=nom), StorageType=stockage,
                       IsReadOnly=lecture_seule)
        cartouches = [
            _Ns(Parameters=[p(u'phase'), p(u'Date indice'), p(u'Echelle', u'Double')]),
            _Ns(Parameters=[p(u'Date indice'), p(u'Verrou', lecture_seule=True)]),
        ]

        class _Collecteur(object):
            def __init__(self, doc):
                pass

            def OfCategory(self, cat):
                return self

            def WhereElementIsNotElementType(self):
                return cartouches

        module_service.DB.FilteredElementCollector = _Collecteur
        module_service.DB.BuiltInCategory = _Ns(OST_TitleBlocks=u'TB')
        self.assertEqual(DateCartoucheService().parametres_texte(object()),
                         [u'Date indice', u'phase'])


if __name__ == '__main__':
    unittest.main()
