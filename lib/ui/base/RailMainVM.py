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


class RailMainVM(BaseViewModel):
    """VM racine des outils à rail de Duplicate.panel / Rename.panel.

    Porte ce que les six outils faisaient chacun à l'identique : le mode
    courant (contrat de `RailWindow`), la page Sélection, et la page de
    travail réalimentée à chaque changement de sélection.

    Une sous-classe déclare `TITRE`, `TITRE_SELECTION`, `EST_IDENTIFIANT`,
    `MODE_SUITE` (onglet ouvert d'office quand Revit a déjà une sélection)
    et `VIDE` (ce que `lancer` rend s'il n'y a rien à faire), appelle
    `_charger` depuis son `charger`, et écrit `_executer(cible)`.
    """

    TITRE = u''
    TITRE_SELECTION = u''
    EST_IDENTIFIANT = True
    MODE_SUITE = u'options'
    VIDE = 0

    def __init__(self, service=None):
        super(RailMainVM, self).__init__()
        self._service = service
        self._mode = u'selection'
        self._source_par_id = {}
        self._page = None
        self.SelectedIds = []
        self.SelectionVM = None

    @property
    def Titre(self):
        return self.TITRE

    @property
    def Mode(self):
        return self._mode

    @classmethod
    def decide_initial_mode(cls, has_selection):
        return cls.MODE_SUITE if has_selection else u'selection'

    def set_mode(self, mode):
        if mode != self._mode:
            self._mode = mode
            self.notify_property('Mode')

    def _charger(self, descripteurs, ids_courants, source_par_id, page):
        """`descripteurs` : triplets `(id, colonne_gauche, nom)`, déjà dans
        l'ordre de la liste. `source_par_id` : id -> ce que `page.
        set_source_items` attend pour cet id.

        La sélection Revit arrive en vrac : elle est remise dans l'ordre de
        `descripteurs`, pour que l'aperçu ET l'ordre de traitement suivent
        celui de la liste.
        """
        selset = set(ids_courants or [])
        ids = [d[0] for d in descripteurs if d[0] in selset]
        self._source_par_id = source_par_id
        self._page = page
        self.SelectionVM = SelectionPageVM.depuis_descripteurs(
            descripteurs, ids, titre=self.TITRE_SELECTION,
            est_identifiant=self.EST_IDENTIFIANT,
            on_selection_changed=self._on_selection_changed)
        self._on_selection_changed(ids)
        self.set_mode(self.decide_initial_mode(bool(ids)))

    def _on_selection_changed(self, ids):
        self.SelectedIds = list(ids)
        self._page.set_source_items(
            [self._source_par_id[i] for i in ids if i in self._source_par_id])

    def _elements(self, cible):
        """Les éléments de `cible` (id -> élément) cochés, dans l'ordre."""
        return [cible[i] for i in self.SelectedIds if i in cible]

    def lancer(self, cible=None):
        if not self.SelectedIds:
            return self.VIDE
        return self._executer(cible)

    def _executer(self, cible):
        raise NotImplementedError
