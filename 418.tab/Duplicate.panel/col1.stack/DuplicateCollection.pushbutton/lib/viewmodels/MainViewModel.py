# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.RailMainVM import RailMainVM
except Exception:
    from lib.ui.base.RailMainVM import RailMainVM

try:
    from ui.base.DuplicationFeuillesVM import DuplicationFeuillesVM, NoeudApercu
except Exception:
    from lib.ui.base.DuplicationFeuillesVM import DuplicationFeuillesVM, NoeudApercu


class JeuxOptionsVM(DuplicationFeuillesVM):
    """Pages Paramètres + Nommage de « Dupliquer feuilles », plus la ligne
    « Jeu ». `set_source_items` reçoit des `(nom_jeu, [(numero, nom, [vues])…])`."""

    @property
    def AvecJeu(self):
        return True

    @property
    def LibelleAction(self):
        return u'Dupliquer les jeux sélectionnés'

    def _lignes_apercu(self, count):
        # Même ordre et mêmes rangs que DuplicationJeuxService : un nœud
        # « Jeu » par copie, ses feuilles dessous, leurs vues dessous.
        jeu_renomme = any((self._JeuPrefix, self._JeuFind,
                           self._JeuReplace, self._JeuSuffix))
        lignes = []
        rang_jeu = rang = 0
        for nom_jeu, feuilles in self._source_items:
            for n in range(1, count + 1):
                rang_jeu += 1
                cle = ((nom_jeu, n),)
                enfants = []
                for feuille in feuilles:
                    rang += 1
                    noeud = self._noeud_feuille(feuille, n, rang, cle)
                    if noeud is not None:
                        enfants.append(noeud)
                if jeu_renomme or enfants:
                    lignes.append(NoeudApercu(
                        nom_jeu, self._svc_j.apply(nom_jeu, index=n, rang=rang_jeu),
                        enfants, cle, self._ouverts))
        return lignes


class MainViewModel(RailMainVM):
    """Dupliquer les jeux : mêmes pages que « Dupliquer feuilles »."""

    TITRE = u'418 · Dupliquer les jeux de feuilles'
    TITRE_SELECTION = u'Jeux à dupliquer'
    EST_IDENTIFIANT = False
    MODE_SUITE = u'params'

    def charger(self, descripteurs, ids_courants, feuilles_par_jeu):
        """`descripteurs` : (id, « 12 f. », nom), triés par nom ;
        `feuilles_par_jeu` : id -> [(numero, nom, [vues])…] pour l'aperçu."""
        self.OptionsVM = JeuxOptionsVM()
        self._charger(descripteurs, ids_courants,
                      dict((jid, (nom, feuilles_par_jeu.get(jid, [])))
                           for (jid, _nb, nom) in descripteurs),
                      self.OptionsVM)

    def _executer(self, jeux_par_id):
        """`jeux_par_id` : id -> (SheetCollection, [ViewSheet…])."""
        return self._service.duplicate_collections(
            self._elements(jeux_par_id), self.OptionsVM.build_options())
