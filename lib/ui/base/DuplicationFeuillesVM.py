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

try:
    from ui.base.SheetPreviewGroupVM import SheetPreviewGroupVM
except Exception:
    from lib.ui.base.SheetPreviewGroupVM import SheetPreviewGroupVM


class DuplicationFeuillesVM(BaseViewModel):
    """VM des pages Paramètres et Nommage de la duplication de feuilles
    (lib/ui/GUI/pages/ParamsPage.xaml, OptionsPage.xaml) : nommage +
    inclusions + option de duplication.

    La ligne de nommage « Jeu » n'est affichée que si `AvecJeu` est vrai :
    « Dupliquer jeu » sous-classe ce VM, le pose à vrai et surcharge
    `_lignes_apercu`.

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

    # Chaque propriété PascalCase correspond 1:1 à un champ snake_case de
    # `DuplicationOptions`. Le nommage des vues ne change pas l'aperçu.
    ViewFind = champ('ViewFind')
    ViewReplace = champ('ViewReplace')
    ViewPrefix = champ('ViewPrefix')
    ViewSuffix = champ('ViewSuffix')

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

    IncludeViews = champ('IncludeViews', coerce=bool)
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
        """items : liste de tuples (numero, nom) — forme lue par
        `_lignes_apercu`, qu'une sous-classe peut redéfinir."""
        self._source_items = list(items or [])
        self._recompute_preview()

    def _recompute_preview(self):
        svc_n = RenameService(
            prefixe=self._NumberPrefix, rechercher=self._NumberFind,
            remplacer=self._NumberReplace, suffixe=self._NumberSuffix, use_regex=True)
        svc_nm = RenameService(
            prefixe=self._NamePrefix, rechercher=self._NameFind,
            remplacer=self._NameReplace, suffixe=self._NameSuffix, use_regex=True)
        svc_j = RenameService(
            prefixe=self._JeuPrefix, rechercher=self._JeuFind,
            remplacer=self._JeuReplace, suffixe=self._JeuSuffix, use_regex=True)
        errors = [e for e in (svc_n.regex_error, svc_nm.regex_error,
                              svc_j.regex_error) if e]
        new_error = u' | '.join(errors)
        if new_error != self._RegexError:
            self._RegexError = new_error
            self.notify_property('RegexError')
            self.notify_property('HasRegexError')
        try:
            count = max(1, int(self._Count))
        except (ValueError, TypeError):
            count = 1
        self._PreviewGroups = self._lignes_apercu(svc_n, svc_nm, svc_j, count)
        self.notify_property('PreviewGroups')
        self.notify_property('HasPreview')

    def _lignes_apercu(self, svc_n, svc_nm, svc_j, count):
        """Lignes d'aperçu : `count` copies de chaque feuille source."""
        # {i} : même rang global que duplicate(), feuille par feuille
        return [
            SheetPreviewGroupVM(num, nom,
                                svc_n.apply(num, index=i + 1,
                                            rang=s * count + i + 1),
                                svc_nm.apply(nom, index=i + 1,
                                             rang=s * count + i + 1))
            for s, (num, nom) in enumerate(self._source_items)
            for i in range(count)
        ]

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
