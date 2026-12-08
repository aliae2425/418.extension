# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from Autodesk.Revit.DB import ViewSchedule, ViewType, ViewDuplicateOption
except Exception:
    ViewSchedule = None
    ViewType = None
    ViewDuplicateOption = None

try:
    from core.transaction import revit_transaction
    from core.rename_service import RenameService
    from core.selection import type_de_vue
    from core.duplication_feuilles import apply_unique
except Exception:
    from lib.core.transaction import revit_transaction
    from lib.core.rename_service import RenameService
    from lib.core.selection import type_de_vue
    from lib.core.duplication_feuilles import apply_unique

_VIEW_DUP_MAP = {
    u'duplicate': 'Duplicate',
    u'with_detailing': 'WithDetailing',
    u'as_dependent': 'AsDependent',
}


class ViewsDuplicationService(object):
    """Duplique des vues Revit selon un mode, un nombre de copies et un nommage."""

    def __init__(self, doc, transaction=revit_transaction):
        """`transaction(doc, nom)` : gestionnaire de contexte ; les tests
        injectent un double qui n'ouvre rien."""
        self._doc = doc
        self._transaction = transaction

    def _view_dup_option(self, key):
        """Retourne l'énum ViewDuplicateOption, ou la chaîne du nom hors Revit."""
        name = _VIEW_DUP_MAP.get(key, 'Duplicate')
        if ViewDuplicateOption is None:
            return name
        return getattr(ViewDuplicateOption, name)

    def _build_rename_service(self, options):
        return RenameService(
            prefixe=getattr(options, 'prefixe', u''),
            rechercher=getattr(options, 'rechercher', u''),
            remplacer=getattr(options, 'remplacer', u''),
            suffixe=getattr(options, 'suffixe', u''),
            use_regex=getattr(options, 'use_regex', False),
        )

    def _process_copy(self, view, opt, rename, index, new_view_ids, rang=None):
        """Duplique `view` une fois avec `opt`, renomme si nécessaire,
        capture l'id. `index` alimente le token {n}, `rang` le token {i}."""
        nom_source = view.Name
        new_id = view.Duplicate(opt)
        new_view_ids.append(new_id)
        copie = self._doc.GetElement(new_id)
        if copie is None or rename is None:
            return
        ctx = {u'type': type_de_vue(view)}
        target = rename.apply(nom_source, index=index, context=ctx, rang=rang)
        # Renommer uniquement si le nom cible diffère du nom source :
        # évite de renommer quand l'utilisateur n'a rien saisi et reste
        # cohérent avec PreviewGroupVM.IsRenamed.
        if target and target != nom_source:
            apply_unique(lambda: copie.Name,
                         lambda valeur: setattr(copie, 'Name', valeur), target)

    def duplicate(self, views, options):
        """Duplique `views` `options.count` fois chacune, applique le
        renommage, et retourne les ElementId créés (schedules & legends inclus)."""
        new_view_ids = []
        rename = self._build_rename_service(options)
        opt_default = self._view_dup_option(options.view_duplicate_option)
        opt_schedule = self._view_dup_option(u'duplicate')
        opt_legend = self._view_dup_option(u'with_detailing')

        rang = 0  # {i} : rang global, toutes vues confondues
        with self._transaction(self._doc, u'Dupliquer les vues'):
            for view in views:
                if ViewSchedule is not None and isinstance(view, ViewSchedule):
                    opt = opt_schedule
                elif ViewType is not None and view.ViewType == ViewType.Legend:
                    opt = opt_legend
                else:
                    opt = opt_default
                for i in range(1, options.count + 1):
                    rang += 1
                    self._process_copy(view, opt, rename, i, new_view_ids, rang)
        return new_view_ids
