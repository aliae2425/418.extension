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
    from ui.base.DuplicationFeuillesVM import DuplicationFeuillesVM
except Exception:
    from lib.ui.base.DuplicationFeuillesVM import DuplicationFeuillesVM

try:
    from ui.base.SheetPreviewGroupVM import SheetPreviewGroupVM
except Exception:
    from lib.ui.base.SheetPreviewGroupVM import SheetPreviewGroupVM


class JeuxOptionsVM(DuplicationFeuillesVM):
    """Pages Paramètres + Nommage de « Dupliquer feuilles », plus la ligne
    « Jeu ». `set_source_items` reçoit des `(nom_jeu, [(numero, nom)…])`."""

    @property
    def AvecJeu(self):
        return True

    @property
    def LibelleAction(self):
        return u'Dupliquer les jeux sélectionnés'

    def _lignes_apercu(self, svc_n, svc_nm, svc_j, count):
        # Même ordre et mêmes rangs que DuplicationJeuxService : une ligne
        # « Jeu » par copie, suivie de ses feuilles.
        lignes = []
        rang_jeu = rang = 0
        for nom_jeu, feuilles in self._source_items:
            for n in range(1, count + 1):
                rang_jeu += 1
                lignes.append(SheetPreviewGroupVM(
                    u'Jeu', nom_jeu, u'Jeu',
                    svc_j.apply(nom_jeu, index=n, rang=rang_jeu)))
                for num, nom in feuilles:
                    rang += 1
                    lignes.append(SheetPreviewGroupVM(
                        num, nom, svc_n.apply(num, index=n, rang=rang),
                        svc_nm.apply(nom, index=n, rang=rang)))
        return lignes


class MainViewModel(BaseViewModel):
    """VM racine : sélection des jeux, page initiale, lancement."""

    def __init__(self, doc=None, uidoc=None, service=None):
        super(MainViewModel, self).__init__()
        self._doc = doc
        self._uidoc = uidoc
        self._service = service
        self._mode = u'selection'
        self._apercu_par_id = {}
        self.SelectedIds = []
        self.SelectionVM = None
        self.OptionsVM = None

    @property
    def Titre(self):
        return u'418 · Dupliquer les jeux de feuilles'

    @property
    def Mode(self):
        return self._mode

    def set_mode(self, mode):
        if mode != self._mode:
            self._mode = mode
            self.notify_property('Mode')

    def charger(self, descripteurs, ids_courants, feuilles_par_jeu):
        """`descripteurs` : (id, « 12 f. », nom), triés par nom ;
        `feuilles_par_jeu` : id -> [(numero, nom)…] pour l'aperçu."""
        # Sélection Revit remise dans l'ordre de la liste, comme les feuilles.
        selset = set(ids_courants or [])
        ids_courants = [d[0] for d in descripteurs if d[0] in selset]
        self._apercu_par_id = dict((jid, (nom, feuilles_par_jeu.get(jid, [])))
                                   for (jid, _nb, nom) in descripteurs)
        self.SelectionVM = SelectionPageVM.depuis_descripteurs(
            descripteurs, ids_courants,
            titre=u'Jeux à dupliquer', est_identifiant=False,
            on_selection_changed=self._on_selection_changed)
        self.OptionsVM = JeuxOptionsVM()
        self._on_selection_changed(ids_courants)
        self.notify_property('SelectionVM')
        self.notify_property('OptionsVM')
        self.set_mode(u'params' if ids_courants else u'selection')

    def _on_selection_changed(self, ids):
        self.SelectedIds = list(ids)
        if self.OptionsVM is not None:
            self.OptionsVM.set_source_items(
                [self._apercu_par_id[i] for i in ids if i in self._apercu_par_id])

    def lancer(self, jeux_par_id):
        """`jeux_par_id` : id -> (SheetCollection, [ViewSheet…])."""
        if not self.SelectedIds or self._service is None:
            return 0
        jeux = [jeux_par_id[i] for i in self.SelectedIds if i in jeux_par_id]
        return self._service.duplicate_collections(jeux, self.OptionsVM.build_options())
