# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.RailMainVM import RailMainVM
except Exception:
    from lib.ui.base.RailMainVM import RailMainVM

try:
    from lib.viewmodels.OptionsPageVM import OptionsPageVM
except Exception:
    from viewmodels.OptionsPageVM import OptionsPageVM


class MainViewModel(RailMainVM):
    """Dupliquer les vues : Sélection -> Options."""

    TITRE = u'418 · Dupliquer les vues'
    TITRE_SELECTION = u'Vues à dupliquer'
    EST_IDENTIFIANT = False
    VIDE = []

    def charger(self, descripteurs, ids_courants):
        """`descripteurs` : (id, nom, type de vue), triés par nom."""
        self.OptionsVM = OptionsPageVM()
        self._charger([(i, tl, nom) for (i, nom, tl) in descripteurs],
                      ids_courants,
                      dict((i, (nom, tl)) for (i, nom, tl) in descripteurs),
                      self.OptionsVM)

    def _executer(self, views_par_id):
        return self._service.duplicate(self._elements(views_par_id),
                                       self.OptionsVM.build_options())
