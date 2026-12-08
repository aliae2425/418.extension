# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.BaseViewModel import BaseViewModel, champ
except Exception:
    from lib.ui.base.BaseViewModel import BaseViewModel, champ

try:
    from lib.services.ViewsDuplicationOptions import ViewsDuplicationOptions
except Exception:
    from services.ViewsDuplicationOptions import ViewsDuplicationOptions

try:
    from core.rename_service import RenameService
except Exception:
    from lib.core.rename_service import RenameService

try:
    from lib.viewmodels.PreviewGroupVM import PreviewGroupVM, PreviewCopyVM
except Exception:
    from viewmodels.PreviewGroupVM import PreviewGroupVM, PreviewCopyVM


class OptionsPageVM(BaseViewModel):
    """VM de la page Options : mode de duplication, nombre de copies,
    nommage (littéral ou regex + tokens) et aperçu temps-réel."""

    def __init__(self):
        super(OptionsPageVM, self).__init__()
        self._ViewDuplicateOption = u'duplicate'
        self._Count = u'1'
        self._Prefixe = u''
        self._Rechercher = u''
        self._Remplacer = u''
        self._Suffixe = u''
        self._UseRegex = True
        self._source_items = []   # list of (nom, type_label)
        self._PreviewGroups = []
        self._RegexError = u''

    # ------------------------------------------------------------------
    # Propriétés bindables
    # ------------------------------------------------------------------

    ViewDuplicateOption = champ('ViewDuplicateOption')
    Count = champ('Count', apres='_recompute_preview')
    Prefixe = champ('Prefixe', apres='_recompute_preview')
    Rechercher = champ('Rechercher', apres='_recompute_preview')
    Remplacer = champ('Remplacer', apres='_recompute_preview')
    Suffixe = champ('Suffixe', apres='_recompute_preview')
    UseRegex = champ('UseRegex', apres='_recompute_preview', coerce=bool)

    @property
    def RegexError(self):
        return self._RegexError

    @property
    def HasRegexError(self):
        return bool(self._RegexError)

    @property
    def PreviewGroups(self):
        return self._PreviewGroups

    @property
    def HasPreview(self):
        return bool(self._PreviewGroups)

    # ------------------------------------------------------------------
    # Alimentation des sources
    # ------------------------------------------------------------------

    def set_source_items(self, items):
        """items : liste de tuples (nom, type_label)."""
        self._source_items = list(items or [])
        self._recompute_preview()

    # ------------------------------------------------------------------
    # Logique de preview
    # ------------------------------------------------------------------

    def _build_rename_service(self):
        return RenameService(
            prefixe=self._Prefixe,
            rechercher=self._Rechercher,
            remplacer=self._Remplacer,
            suffixe=self._Suffixe,
            use_regex=self._UseRegex,
        )

    def _recompute_preview(self):
        try:
            count = max(1, int(self._Count))
        except (ValueError, TypeError):
            count = 1

        svc = self._build_rename_service()

        new_error = svc.regex_error if self._UseRegex else u''
        if new_error != self._RegexError:
            self._RegexError = new_error
            self.notify_property('RegexError')
            self.notify_property('HasRegexError')

        groups = []
        # {i} : même rang global que ViewsDuplicationService.duplicate()
        for g, (nom, type_label) in enumerate(self._source_items):
            ctx = {u'type': type_label} if type_label else {}
            copies = [
                PreviewCopyVM(i + 1, svc.apply(nom, index=i + 1, context=ctx,
                                               rang=g * count + i + 1))
                for i in range(count)
            ]
            groups.append(PreviewGroupVM(nom, copies))
        self._PreviewGroups = groups
        self.notify_property('PreviewGroups')
        self.notify_property('HasPreview')

    # ------------------------------------------------------------------

    def build_options(self):
        """Construit un `ViewsDuplicationOptions` peuplé depuis l'état courant."""
        return ViewsDuplicationOptions(
            view_duplicate_option=self._ViewDuplicateOption,
            count=self._Count,
            prefixe=self._Prefixe,
            rechercher=self._Rechercher,
            remplacer=self._Remplacer,
            suffixe=self._Suffixe,
            use_regex=self._UseRegex,
        )
