# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.RailMainVM import RailMainVM
except Exception:
    from lib.ui.base.RailMainVM import RailMainVM

try:
    from core.rename_service import appliquer
except Exception:
    from lib.core.rename_service import appliquer

try:
    from lib.viewmodels.NamingPageVM import NamingPageVM
except Exception:
    from viewmodels.NamingPageVM import NamingPageVM


class MainViewModel(RailMainVM):
    """Renommer les vues : Sélection -> Nommage."""

    TITRE = u'418 · Renommer les vues'
    TITRE_SELECTION = u'Vues à renommer'
    EST_IDENTIFIANT = False
    MODE_SUITE = u'nommage'

    def __init__(self, doc=None):
        super(MainViewModel, self).__init__()
        self._doc = doc

    def charger(self, descripteurs, ids_courants, views_par_id):
        """`descripteurs` : (id, type de vue, nom), triés par nom."""
        self.NamingVM = NamingPageVM()
        self._charger(descripteurs, ids_courants,
                      dict((i, (None, [(None, [v])]))
                           for i, v in views_par_id.items()),
                      self.NamingVM)

    def _executer(self, _cible):
        return appliquer(self._doc, self.NamingVM.plan(), u'Renommer les vues')
