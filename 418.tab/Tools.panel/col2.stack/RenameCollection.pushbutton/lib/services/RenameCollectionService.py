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
    from core.rename_service import affecter
except Exception:
    from lib.core.rename_service import affecter


# Clé de bloc -> (libellé d'aperçu, attribut Revit renommé).
CHAMPS = {
    'jeu': (u'Jeu', 'Name'),
    'numero': (u'N° feuille', 'SheetNumber'),
    'nom': (u'Feuille', 'Name'),
    'vue': (u'Vue', 'Name'),
}


def planifier(jeux, services):
    """Liste des renommages à faire, dans l'ordre d'application.

    `jeux`     : [(jeu, [(feuille, [vues])])] — la cascade à parcourir.
    `services` : {'jeu'|'numero'|'nom'|'vue': RenameService ou None} ; None
                 (ou clé absente) = bloc désactivé.

    Retourne des tuples `(cle, element, attribut, ancien, nouveau)`, sans les
    éléments inchangés. Le même plan sert à l'aperçu et à l'application : ce
    qui est montré est ce qui est écrit. `{n}` compte par bloc, comme dans les
    outils Renommer feuilles/vues. Une vue posée sur plusieurs feuilles
    (légende) n'est renommée qu'une fois.
    """
    plan = []
    rangs = {}
    vues_vues = set()

    def _ajouter(cle, element):
        svc = services.get(cle)
        if svc is None:
            return
        rangs[cle] = rangs.get(cle, 0) + 1
        attribut = CHAMPS[cle][1]
        ancien = getattr(element, attribut)
        nouveau = sanitize_revit_name(svc.apply(ancien, index=rangs[cle]))
        if nouveau != ancien:
            plan.append((cle, element, attribut, ancien, nouveau))

    for jeu, feuilles in jeux:
        _ajouter('jeu', jeu)
        for feuille, vues in feuilles:
            _ajouter('numero', feuille)
            _ajouter('nom', feuille)
            for vue in vues:
                if vue.Id in vues_vues:
                    continue
                vues_vues.add(vue.Id)
                _ajouter('vue', vue)
    return plan


class RenameCollectionService(object):
    """Applique un plan de renommage en une transaction."""

    def __init__(self, doc):
        self._doc = doc

    def appliquer(self, plan):
        """Retourne le nombre de renommages tentés."""
        with revit_transaction(self._doc, u'Renommer les jeux de feuilles'):
            for (_cle, element, attribut, _ancien, nouveau) in plan:
                affecter(element, attribut, nouveau)
        return len(plan)
