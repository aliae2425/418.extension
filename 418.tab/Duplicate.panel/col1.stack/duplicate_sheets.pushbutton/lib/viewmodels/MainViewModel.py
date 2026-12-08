# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.RailMainVM import RailMainVM
except Exception:
    from lib.ui.base.RailMainVM import RailMainVM

try:
    from ui.base.DuplicationFeuillesVM import DuplicationFeuillesVM
except Exception:
    from lib.ui.base.DuplicationFeuillesVM import DuplicationFeuillesVM


class MainViewModel(RailMainVM):
    """Dupliquer les feuilles : Sélection -> Paramètres -> Nommage."""

    TITRE = u'418 · Dupliquer les feuilles'
    TITRE_SELECTION = u'Feuilles à dupliquer'
    MODE_SUITE = u'params'

    def charger(self, descripteurs, ids_courants):
        """`descripteurs` : (id, numéro, nom), triés par numéro."""
        self.OptionsVM = DuplicationFeuillesVM()
        self._charger(descripteurs, ids_courants,
                      dict((i, (num, nom)) for (i, num, nom) in descripteurs),
                      self.OptionsVM)

    def _executer(self, sheets_par_id):
        return self._service.duplicate(self._elements(sheets_par_id),
                                       self.OptionsVM.build_options())
