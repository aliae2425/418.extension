# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.RailMainVM import RailMainVM
except Exception:
    from lib.ui.base.RailMainVM import RailMainVM

try:
    from ui.base.RenommageVM import RenommageVM
except Exception:
    from lib.ui.base.RenommageVM import RenommageVM

try:
    from core.rename_service import appliquer
except Exception:
    from lib.core.rename_service import appliquer


class MainViewModel(RailMainVM):
    """Renommer les jeux de feuilles, en cascade : Sélection -> Nommage."""

    TITRE = u'418 · Renommer les jeux de feuilles'
    TITRE_SELECTION = u'Jeux à renommer'
    EST_IDENTIFIANT = False
    MODE_SUITE = u'nommage'

    def __init__(self, doc=None):
        super(MainViewModel, self).__init__()
        self._doc = doc

    def charger(self, descripteurs, ids_courants, arbre):
        """`arbre` : {id_jeu: (jeu, [(feuille, [vues])])}."""
        self.NamingVM = RenommageVM(jeu=True)
        self._charger(descripteurs, ids_courants, arbre, self.NamingVM)

    def _executer(self, _cible):
        return appliquer(self._doc, self.NamingVM.plan(),
                         u'Renommer les jeux de feuilles')
