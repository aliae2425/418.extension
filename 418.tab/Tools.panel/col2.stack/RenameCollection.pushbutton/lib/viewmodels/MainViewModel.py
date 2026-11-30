# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.BaseViewModel import BaseViewModel
except Exception:
    from lib.ui.base.BaseViewModel import BaseViewModel

try:
    from ui.base.SelectionPageVM import SelectionPageVM
except Exception:
    from lib.ui.base.SelectionPageVM import SelectionPageVM

try:
    from lib.viewmodels.NamingPageVM import NamingPageVM
except Exception:
    from viewmodels.NamingPageVM import NamingPageVM


class MainViewModel(BaseViewModel):
    """VM racine : sélection des jeux, navigation Sélection/Nommage, et appel
    au service avec le plan affiché en aperçu."""

    def __init__(self, service=None):
        super(MainViewModel, self).__init__()
        self._service = service
        self._mode = u'selection'
        self._arbre = {}
        self.SelectedIds = []
        self.SelectionVM = None
        self.NamingVM = None

    @property
    def Titre(self):
        return u'418 · Renommer les jeux de feuilles'

    @property
    def Mode(self):
        return self._mode

    @staticmethod
    def decide_initial_mode(has_selection):
        return u'nommage' if has_selection else u'selection'

    def set_mode(self, mode):
        if mode != self._mode:
            self._mode = mode
            self.notify_property('Mode')

    def charger(self, descripteurs, ids_courants, arbre):
        """`arbre` : {id_jeu: (jeu, [(feuille, [vues])])}."""
        # Réordonne la sélection Revit sur `descripteurs` (tri naturel par nom).
        selset = set(ids_courants or [])
        ids_courants = [d[0] for d in descripteurs if d[0] in selset]
        self._arbre = arbre
        self.SelectedIds = list(ids_courants)
        self.SelectionVM = SelectionPageVM.depuis_descripteurs(
            descripteurs, ids_courants,
            titre=u'Jeux à renommer', est_identifiant=False,
            on_selection_changed=self._on_selection_changed)
        self.NamingVM = NamingPageVM()
        self.NamingVM.set_source(self._jeux(ids_courants))
        self.notify_property('SelectionVM')
        self.notify_property('NamingVM')
        self.set_mode(self.decide_initial_mode(bool(ids_courants)))

    def _jeux(self, ids):
        return [self._arbre[i] for i in ids if i in self._arbre]

    def _on_selection_changed(self, ids):
        self.SelectedIds = list(ids)
        if self.NamingVM is not None:
            self.NamingVM.set_source(self._jeux(ids))

    def lancer(self, _cible=None):
        if not self.SelectedIds or self._service is None:
            return 0
        return self._service.appliquer(self.NamingVM.plan())
