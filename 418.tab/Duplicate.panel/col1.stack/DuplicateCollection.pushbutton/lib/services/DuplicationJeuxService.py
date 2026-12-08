# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from Autodesk.Revit.DB import SheetCollection
except Exception:
    SheetCollection = None

try:
    from core.duplication_feuilles import DuplicationSheetsService, apply_unique
except Exception:
    from lib.core.duplication_feuilles import DuplicationSheetsService, apply_unique

try:
    from core.transaction import revit_transaction
except Exception:
    try:
        from lib.core.transaction import revit_transaction
    except Exception:
        revit_transaction = None


class DuplicationJeuxService(DuplicationSheetsService):
    """Duplication de jeux de feuilles : un nouveau jeu par copie, garni des
    copies de ses feuilles. La duplication d'une feuille est celle du socle."""

    def duplicate_collections(self, jeux, options):
        """`jeux` : liste de `(SheetCollection, [ViewSheet…])`. Chaque jeu est
        copié `options.count` fois, en une transaction. {n} = numéro de la
        copie ; {i} = rang du jeu parmi les jeux créés, et de la feuille parmi
        les feuilles créées. Retourne le nombre de feuilles créées."""
        created = 0
        rang_jeu = 0
        with revit_transaction(self._doc, u'Dupliquer les jeux de feuilles'):
            for jeu, feuilles in jeux:
                for index in range(1, options.count + 1):
                    rang_jeu += 1
                    nouveau = self._creer_jeu(self._resolve_name(
                        jeu.Name, options.collection_prefix,
                        options.collection_find, options.collection_replace,
                        options.collection_suffix, index, rang_jeu))
                    for feuille in feuilles:
                        created += 1
                        copie = self._duplicate_one(feuille, options, index, created)
                        copie.SheetCollectionId = nouveau.Id
        return created

    def _creer_jeu(self, nom):
        """Crée le jeu `nom`, puis « nom (2) », « nom (3) »… si le nom est pris
        — la règle de `apply_unique`, appliquée à la création."""
        cree = []
        apply_unique(
            lambda: None,
            lambda valeur: cree.append(SheetCollection.Create(self._doc, valeur)),
            nom)
        return cree[0]
