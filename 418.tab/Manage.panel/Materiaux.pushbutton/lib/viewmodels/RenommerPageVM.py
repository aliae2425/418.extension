# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.BaseViewModel import BaseViewModel, champ
except Exception:
    from lib.ui.base.BaseViewModel import BaseViewModel, champ

try:
    from core.rename_service import RenameService
except Exception:
    from lib.core.rename_service import RenameService


def _texte(valeur):
    return valeur or u''


class RenommerPageVM(BaseViewModel):
    """Onglet Renommer : renommage en masse des matériaux cochés.

    La page porte SA liste ET SA sélection : la `SelectionPageVM` de cet
    onglet est construite sur les mêmes `MaterialCardVM` que les deux autres
    mais sur la case `IsSelectedRenommer`, donc cocher ici ne coche rien
    ailleurs, et la recherche est propre à l'onglet.

    Il n'y a pas de liste d'aperçu séparée : le nom obtenu vit sur la card
    (`MaterialCardVM.NouveauNom`), recalculé à chaque frappe, et le tableau
    de la page affiche les deux colonnes côte à côte. Une seule liste, donc
    rien à tenir synchrone avec la sélection.

    Toute la transformation vient de `core.rename_service` (préfixe/suffixe,
    tokens {n}/{date}/{annee}...) — le même moteur que les outils
    « Rechercher/Remplacer » sur les feuilles et les vues, ici en mode regex
    d'office.

    Les outils Renommer (feuilles, vues, jeux) partagent `ui.base.
    RenommageVM` ; cette page garde ses quatre champs parce que son aperçu
    vit sur les cards, pas dans une liste à part.
    """

    def __init__(self, service=None, selection_vm=None, materiaux_par_id=None):
        super(RenommerPageVM, self).__init__()
        self._service = service
        # Page de sélection de CET onglet (case `IsSelectedRenommer`) ; le
        # XAML s'y lie par `SelectionVM.FilteredItems` / `.FilterText`.
        self.SelectionVM = selection_vm
        self._materiaux_par_id = dict(materiaux_par_id or {})
        self._ids = []
        self._Rechercher = u''
        self._Remplacer = u''
        self._Prefixe = u''
        self._Suffixe = u''
        # Regex TOUJOURS active : plus de case dans la page, le champ
        # Rechercher est une expression régulière et son ⓘ le dit. La
        # propriété reste — RenameService en a besoin, et la désactiver
        # depuis du code garde un sens.
        self._UseRegex = True
        self._RegexError = u''
        self._Etat = u''

    # -- Champs ------------------------------------------------------------

    Rechercher = champ('Rechercher', apres='_recalculer', coerce=_texte)
    Remplacer = champ('Remplacer', apres='_recalculer', coerce=_texte)
    Prefixe = champ('Prefixe', apres='_recalculer', coerce=_texte)
    Suffixe = champ('Suffixe', apres='_recalculer', coerce=_texte)
    UseRegex = champ('UseRegex', apres='_recalculer', coerce=bool)

    # -- Aperçu ------------------------------------------------------------

    @property
    def _cartes(self):
        return list(self.SelectionVM.AllItems) if self.SelectionVM else []

    @property
    def _cartes_cochees(self):
        """Les cards cochées, dans l'ordre de la liste — c'est cet ordre qui
        numérote {n} ET qui est passé au service, les deux doivent coïncider."""
        coches = set(self._ids)
        return [carte for carte in self._cartes if carte.Id in coches]

    @property
    def RegexError(self):
        return self._RegexError

    @property
    def HasRegexError(self):
        return bool(self._RegexError)

    @property
    def Etat(self):
        return self._Etat

    @property
    def NombreChanges(self):
        return sum(1 for carte in self._cartes_cochees if carte.NomChange)

    @property
    def Recapitulatif(self):
        nombre = len(self._ids)
        if not nombre:
            return u'Aucun matériau coché.'
        changes = self.NombreChanges
        if not changes:
            return u'%d matériau(x) coché(s) · aucun changement de nom.' % nombre
        return u'%d matériau(x) coché(s) · %d renommage(s).' % (nombre, changes)

    @property
    def PeutRenommer(self):
        return (bool(self._ids) and self._service is not None
                and not self._RegexError and self.NombreChanges > 0)

    def set_sources(self, ids):
        """`ids` : ids des cards cochées, tels que renvoyés par la page de
        sélection. Appelé par `MainViewModel` à chaque changement."""
        self._ids = list(ids or [])
        self._Etat = u''
        self.notify_property('Etat')
        self._recalculer()

    def _construire_service(self):
        return RenameService(
            prefixe=self._Prefixe, rechercher=self._Rechercher,
            remplacer=self._Remplacer, suffixe=self._Suffixe,
            use_regex=self._UseRegex)

    def _recalculer(self):
        """Écrit `NouveauNom` sur chaque card : le nom obtenu pour les
        cochées, vide pour les autres. {n} ne numérote que les cochées."""
        svc = self._construire_service()
        self._RegexError = svc.regex_error
        coches = set(self._ids)
        index = 0
        for carte in self._cartes:
            if carte.Id not in coches:
                carte.NouveauNom = u''
                continue
            index += 1
            carte.NouveauNom = svc.apply(carte.Nom, index=index)
        for nom in ('RegexError', 'HasRegexError', 'NombreChanges',
                    'Recapitulatif', 'PeutRenommer'):
            self.notify_property(nom)

    # -- Action ------------------------------------------------------------

    def renommer(self):
        if not self.PeutRenommer:
            return
        cartes = self._cartes_cochees
        materiaux = [self._materiaux_par_id[carte.Id] for carte in cartes
                     if carte.Id in self._materiaux_par_id]
        changes = self._service.renommer(materiaux, self._construire_service())
        # Le service assainit et suffixe `*` sur collision : la card reprend
        # le nom que Revit a réellement accepté, pas celui de l'aperçu.
        for carte in cartes:
            materiau = self._materiaux_par_id.get(carte.Id)
            if materiau is not None:
                carte.Nom = materiau.Name
        self._Etat = u'%d matériau(x) renommé(s).' % changes
        self.notify_property('Etat')
        self._recalculer()
