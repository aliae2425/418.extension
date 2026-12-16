# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.BaseViewModel import BaseViewModel, champ
except Exception:
    from lib.ui.base.BaseViewModel import BaseViewModel, champ

try:
    from core.duplication_feuilles import DuplicationOptions
except Exception:
    from lib.core.duplication_feuilles import DuplicationOptions

try:
    from core.rename_service import RenameService
except Exception:
    from lib.core.rename_service import RenameService


class NoeudApercu(object):
    """Ligne « avant → après » de l'aperçu et ses lignes filles
    (jeu > feuille > vue), repliables dans la page.

    L'aperçu est reconstruit à chaque frappe : l'état déplié vit donc dans
    `ouverts`, un ensemble tenu par le VM, sous `cle` — stable d'une frappe
    à l'autre (source + n° de copie), contrairement au texte « après »."""

    def __init__(self, avant, apres, enfants=(), cle=None, ouverts=None):
        self.Avant = avant
        self.Apres = apres
        self.Enfants = list(enfants)
        self.HasEnfants = bool(self.Enfants)
        self._cle = cle
        self._ouverts = ouverts if ouverts is not None else set()

    def _lire_ouvert(self):
        return self._cle in self._ouverts

    def _ecrire_ouvert(self, valeur):
        if valeur:
            self._ouverts.add(self._cle)
        else:
            self._ouverts.discard(self._cle)

    # Lié en TwoWay à Expander.IsExpanded.
    Ouvert = property(_lire_ouvert, _ecrire_ouvert)


class DuplicationFeuillesVM(BaseViewModel):
    """VM des pages Paramètres et Nommage de la duplication de feuilles
    (lib/ui/GUI/pages/ParamsPage.xaml, OptionsPage.xaml) : nommage +
    inclusions + option de duplication.

    La ligne de nommage « Jeu » n'est affichée que si `AvecJeu` est vrai :
    « Dupliquer jeu » sous-classe ce VM, le pose à vrai et surcharge
    `_lignes_apercu`.

    L'aperçu est un arbre de `NoeudApercu` : un niveau (vue, feuille, jeu)
    n'y paraît que si un de ses champs de nommage est rempli, ou comme
    en-tête d'un enfant qui y paraît.

    Les propriétés bindables (TwoWay) sont déclarées par `champ`.
    """

    def __init__(self):
        super(DuplicationFeuillesVM, self).__init__()
        defaults = DuplicationOptions()
        self._ViewFind = defaults.view_find
        self._ViewReplace = defaults.view_replace
        self._ViewPrefix = defaults.view_prefix
        self._ViewSuffix = defaults.view_suffix
        self._NumberFind = defaults.number_find
        self._NumberReplace = defaults.number_replace
        self._NumberPrefix = defaults.number_prefix
        self._NumberSuffix = defaults.number_suffix
        self._NameFind = defaults.name_find
        self._NameReplace = defaults.name_replace
        self._NamePrefix = defaults.name_prefix
        self._NameSuffix = defaults.name_suffix
        self._JeuFind = defaults.collection_find
        self._JeuReplace = defaults.collection_replace
        self._JeuPrefix = defaults.collection_prefix
        self._JeuSuffix = defaults.collection_suffix
        self._IncludeViews = defaults.include_views
        self._IncludeLegends = defaults.include_legends
        self._IncludeSchedules = defaults.include_schedules
        self._IncludeImages = defaults.include_images
        self._IncludeLines = defaults.include_lines
        self._IncludeText = defaults.include_text
        self._IncludeClouds = defaults.include_clouds
        self._IncludeDwgs = defaults.include_dwgs
        self._IncludeSymbols = defaults.include_symbols
        self._IncludeDimensions = defaults.include_dimensions
        self._IncludeAdditionalRevisions = defaults.include_additional_revisions
        self._UseExistingLegends = defaults.use_existing_legends
        self._UseExistingSchedules = defaults.use_existing_schedules
        self._ViewDuplicateOption = defaults.view_duplicate_option
        self._Count = u'1'
        self._source_items = []   # cf. set_source_items
        self._PreviewGroups = []
        self._RegexError = u''
        self._ouverts = set()     # cf. NoeudApercu

    # Chaque propriété PascalCase correspond 1:1 à un champ snake_case de
    # `DuplicationOptions`.
    ViewFind = champ('ViewFind', apres='_recompute_preview')
    ViewReplace = champ('ViewReplace', apres='_recompute_preview')
    ViewPrefix = champ('ViewPrefix', apres='_recompute_preview')
    ViewSuffix = champ('ViewSuffix', apres='_recompute_preview')

    NumberFind = champ('NumberFind', apres='_recompute_preview')
    NumberReplace = champ('NumberReplace', apres='_recompute_preview')
    NumberPrefix = champ('NumberPrefix', apres='_recompute_preview')
    NumberSuffix = champ('NumberSuffix', apres='_recompute_preview')

    NameFind = champ('NameFind', apres='_recompute_preview')
    NameReplace = champ('NameReplace', apres='_recompute_preview')
    NamePrefix = champ('NamePrefix', apres='_recompute_preview')
    NameSuffix = champ('NameSuffix', apres='_recompute_preview')

    # Ligne « Jeu » : affichée par « Dupliquer jeu » seulement (cf. AvecJeu).
    JeuFind = champ('JeuFind', apres='_recompute_preview')
    JeuReplace = champ('JeuReplace', apres='_recompute_preview')
    JeuPrefix = champ('JeuPrefix', apres='_recompute_preview')
    JeuSuffix = champ('JeuSuffix', apres='_recompute_preview')

    IncludeViews = champ('IncludeViews', coerce=bool, apres='_recompute_preview')
    IncludeLegends = champ('IncludeLegends', coerce=bool)
    IncludeSchedules = champ('IncludeSchedules', coerce=bool)
    IncludeImages = champ('IncludeImages', coerce=bool)
    IncludeLines = champ('IncludeLines', coerce=bool)
    IncludeText = champ('IncludeText', coerce=bool)
    IncludeClouds = champ('IncludeClouds', coerce=bool)
    IncludeDwgs = champ('IncludeDwgs', coerce=bool)
    IncludeSymbols = champ('IncludeSymbols', coerce=bool)
    IncludeDimensions = champ('IncludeDimensions', coerce=bool)
    IncludeAdditionalRevisions = champ('IncludeAdditionalRevisions', coerce=bool)
    UseExistingLegends = champ('UseExistingLegends', coerce=bool)
    UseExistingSchedules = champ('UseExistingSchedules', coerce=bool)

    ViewDuplicateOption = champ('ViewDuplicateOption')
    # Nombre de copies par feuille (chaîne : liée à un TextBox).
    Count = champ('Count', apres='_recompute_preview')

    @property
    def AvecJeu(self):
        return False

    @property
    def LibelleAction(self):
        return u'Dupliquer les feuilles sélectionnées'

    # -- Preview en temps réel ----------------------------------------------

    @property
    def PreviewGroups(self):
        return self._PreviewGroups

    @property
    def HasPreview(self):
        return bool(self._PreviewGroups)

    @property
    def RegexError(self):
        return self._RegexError

    @property
    def HasRegexError(self):
        return bool(self._RegexError)

    def set_source_items(self, items):
        """items : liste de tuples (numero, nom, [noms des vues]) — forme
        lue par `_lignes_apercu`, qu'une sous-classe peut redéfinir. La liste
        des vues est facultative."""
        self._source_items = list(items or [])
        self._recompute_preview()

    def _recompute_preview(self):
        self._svc_n = RenameService(
            prefixe=self._NumberPrefix, rechercher=self._NumberFind,
            remplacer=self._NumberReplace, suffixe=self._NumberSuffix, use_regex=True)
        self._svc_nm = RenameService(
            prefixe=self._NamePrefix, rechercher=self._NameFind,
            remplacer=self._NameReplace, suffixe=self._NameSuffix, use_regex=True)
        self._svc_v = RenameService(
            prefixe=self._ViewPrefix, rechercher=self._ViewFind,
            remplacer=self._ViewReplace, suffixe=self._ViewSuffix, use_regex=True)
        self._svc_j = RenameService(
            prefixe=self._JeuPrefix, rechercher=self._JeuFind,
            remplacer=self._JeuReplace, suffixe=self._JeuSuffix, use_regex=True)
        errors = [e for e in (self._svc_n.regex_error, self._svc_nm.regex_error,
                              self._svc_v.regex_error, self._svc_j.regex_error) if e]
        new_error = u' | '.join(errors)
        if new_error != self._RegexError:
            self._RegexError = new_error
            self.notify_property('RegexError')
            self.notify_property('HasRegexError')
        try:
            count = max(1, int(self._Count))
        except (ValueError, TypeError):
            count = 1
        self._PreviewGroups = self._lignes_apercu(count)
        self.notify_property('PreviewGroups')
        self.notify_property('HasPreview')

    def _lignes_apercu(self, count):
        """Aperçu : `count` copies de chaque feuille source."""
        # {i} : même rang global que duplicate(), feuille par feuille
        noeuds = (self._noeud_feuille(f, i + 1, s * count + i + 1)
                  for s, f in enumerate(self._source_items)
                  for i in range(count))
        return [x for x in noeuds if x is not None]

    def _noeud_feuille(self, feuille, n, rang, parent=()):
        """Copie n° `n` de `feuille` (numero, nom[, vues]) avec ses vues, ou
        None si ni elle ni ses vues ne sont renommées. Les vues prennent les
        mêmes {n} et {i} que leur feuille, comme dans duplicate_views()."""
        num, nom = feuille[0], feuille[1]
        cle = parent + ((num, n),)
        vues = []
        if self._IncludeViews and any((self._ViewPrefix, self._ViewFind,
                                       self._ViewReplace, self._ViewSuffix)):
            vues = [NoeudApercu(v, self._svc_v.apply(v, index=n, rang=rang))
                    for v in (feuille[2] if len(feuille) > 2 else ())]
        if not vues and not any((
                self._NumberPrefix, self._NumberFind, self._NumberReplace,
                self._NumberSuffix, self._NamePrefix, self._NameFind,
                self._NameReplace, self._NameSuffix)):
            return None
        return NoeudApercu(
            u'{} — {}'.format(num, nom),
            u'{} · {}'.format(self._svc_n.apply(num, index=n, rang=rang),
                                   self._svc_nm.apply(nom, index=n, rang=rang)),
            vues, cle, self._ouverts)

    # -- Production de l'objet de données ------------------------------------

    def build_options(self):
        """Construit un `DuplicationOptions` peuplé depuis l'état courant."""
        return DuplicationOptions(
            view_find=self._ViewFind,
            view_replace=self._ViewReplace,
            view_prefix=self._ViewPrefix,
            view_suffix=self._ViewSuffix,
            number_find=self._NumberFind,
            number_replace=self._NumberReplace,
            number_prefix=self._NumberPrefix,
            number_suffix=self._NumberSuffix,
            name_find=self._NameFind,
            name_replace=self._NameReplace,
            name_prefix=self._NamePrefix,
            name_suffix=self._NameSuffix,
            collection_find=self._JeuFind,
            collection_replace=self._JeuReplace,
            collection_prefix=self._JeuPrefix,
            collection_suffix=self._JeuSuffix,
            include_views=self._IncludeViews,
            include_legends=self._IncludeLegends,
            include_schedules=self._IncludeSchedules,
            include_images=self._IncludeImages,
            include_lines=self._IncludeLines,
            include_text=self._IncludeText,
            include_clouds=self._IncludeClouds,
            include_dwgs=self._IncludeDwgs,
            include_symbols=self._IncludeSymbols,
            include_dimensions=self._IncludeDimensions,
            include_additional_revisions=self._IncludeAdditionalRevisions,
            use_existing_legends=self._UseExistingLegends,
            use_existing_schedules=self._UseExistingSchedules,
            view_duplicate_option=self._ViewDuplicateOption,
            count=self._Count,
        )
