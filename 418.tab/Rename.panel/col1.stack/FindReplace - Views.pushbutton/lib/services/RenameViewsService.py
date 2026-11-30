# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from core.transaction import revit_transaction
except Exception:
    revit_transaction = None

try:
    from core.sanitize import sanitize_revit_name
except Exception:
    def sanitize_revit_name(x):
        return x or u'SansNom'

try:
    from core.rename_service import RenameService, affecter
except Exception:
    from lib.core.rename_service import RenameService, affecter


class RenameViewsService(object):
    """Renomme des vues Revit en une transaction."""

    def __init__(self, doc):
        self._doc = doc

    def rename(self, views, options):
        """Renomme chaque vue de `views` selon `options` (RenameViewOptions).
        Retourne le nombre de vues traitées."""
        svc = RenameService(
            prefixe=options.view_prefix, rechercher=options.view_find,
            remplacer=options.view_replace, suffixe=options.view_suffix,
            use_regex=True)
        count = 0
        with revit_transaction(self._doc, u'Renommer les vues'):
            for index, view in enumerate(views, start=1):
                new_name = sanitize_revit_name(svc.apply(view.Name, index=index))
                if new_name != view.Name:
                    affecter(view, 'Name', new_name)
                count += 1
        return count
