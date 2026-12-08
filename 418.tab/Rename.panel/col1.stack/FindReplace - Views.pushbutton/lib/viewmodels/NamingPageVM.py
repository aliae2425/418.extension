# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.RenommageVM import RenommageVM
except Exception:
    from lib.ui.base.RenommageVM import RenommageVM

try:
    from core.selection import type_de_vue
except Exception:
    from lib.core.selection import type_de_vue

try:
    from lib.viewmodels.ViewPreviewVM import ViewPreviewVM
except Exception:
    from viewmodels.ViewPreviewVM import ViewPreviewVM


class NamingPageVM(RenommageVM):
    """Bloc Vue seul ; l'aperçu montre toutes les vues cochées."""

    def __init__(self):
        super(NamingPageVM, self).__init__(vues=True)

    def _lignes_apercu(self, services):
        svc = services['vue']
        vues = [v for _jeu, fs in self._jeux for _f, vs in fs for v in vs]
        return [ViewPreviewVM(v.Name, type_de_vue(v), svc.apply(v.Name, index=i))
                for i, v in enumerate(vues, start=1)]
