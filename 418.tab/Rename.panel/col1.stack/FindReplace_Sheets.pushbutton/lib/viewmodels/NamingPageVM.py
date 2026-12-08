# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.RenommageVM import RenommageVM
except Exception:
    from lib.ui.base.RenommageVM import RenommageVM

try:
    from ui.base.SheetPreviewGroupVM import SheetPreviewGroupVM
except Exception:
    from lib.ui.base.SheetPreviewGroupVM import SheetPreviewGroupVM


class NamingPageVM(RenommageVM):
    """Blocs N° feuille + Nom feuille ; l'aperçu montre toutes les feuilles
    cochées, numéro et nom obtenus côte à côte."""

    def __init__(self):
        super(NamingPageVM, self).__init__(feuilles=True)

    def _lignes_apercu(self, services):
        svc_n, svc_nm = services['numero'], services['nom']
        feuilles = [f for _jeu, fs in self._jeux for f, _vues in fs]
        return [SheetPreviewGroupVM(f.SheetNumber, f.Name,
                                    svc_n.apply(f.SheetNumber, index=i),
                                    svc_nm.apply(f.Name, index=i))
                for i, f in enumerate(feuilles, start=1)]
