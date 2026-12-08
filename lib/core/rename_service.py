# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import re as _re

try:
    from core.token_expander import TokenExpander
except Exception:
    from lib.core.token_expander import TokenExpander

try:
    from core.sanitize import sanitize_revit_name
except Exception:
    from lib.core.sanitize import sanitize_revit_name

try:
    from core.transaction import revit_transaction
except Exception:
    try:
        from lib.core.transaction import revit_transaction
    except Exception:
        revit_transaction = None


class RenameService(object):
    """Applique une transformation de nommage à une chaîne.

    Modes
    ─────
        littéral  str.replace (défaut)
        regex     re.sub — regex invalide → regex_error non vide,
                  apply() retourne le nom intact (jamais d'exception)

    Tokens
    ──────
        Les tokens ({date}, {n}, {type}…) sont résolus dans prefixe,
        remplacer et suffixe via TokenExpander avant chaque apply().
        Passer ``index``, ``rang`` et ``context`` à apply() pour les valoriser.
    """

    def __init__(self, prefixe=u'', rechercher=u'', remplacer=u'',
                 suffixe=u'', use_regex=False, expander=None):
        self.prefixe = prefixe
        self.rechercher = rechercher
        self.remplacer = remplacer
        self.suffixe = suffixe
        self.use_regex = use_regex
        self._expander = expander or TokenExpander()
        self._pattern = None
        self._regex_error = u''
        if use_regex and rechercher:
            self._compile()

    def _compile(self):
        try:
            self._pattern = _re.compile(self.rechercher)
            self._regex_error = u''
        except Exception as exc:
            self._pattern = None
            try:
                self._regex_error = unicode(exc)
            except NameError:
                self._regex_error = str(exc)

    @property
    def regex_error(self):
        """Message d'erreur si l'expression régulière est invalide, sinon vide."""
        return self._regex_error

    def apply(self, name, index=1, context=None, rang=None):
        """Retourne prefixe + substitution(name) + suffixe, tokens résolus.

        Args:
            name    : chaîne source
            index   : numéro de la copie courante — alimente {n}
            context : dict de tokens supplémentaires, ex. {'type': 'FloorPlan'}
            rang    : rang dans l'ensemble des éléments renommés — alimente {i}
                      (défaut : ``index``)
        """
        remplacer = self._expander.expand(self.remplacer, index=index, context=context, rang=rang)
        result = name
        if self.rechercher:
            if self.use_regex:
                if self._pattern is not None:
                    try:
                        result = self._pattern.sub(remplacer, result)
                    except Exception:
                        pass
            else:
                result = result.replace(self.rechercher, remplacer)
        prefixe = self._expander.expand(self.prefixe, index=index, context=context, rang=rang)
        suffixe = self._expander.expand(self.suffixe, index=index, context=context, rang=rang)
        return prefixe + result + suffixe


def affecter(element, attribut, valeur, essais=5):
    """Pose `valeur` sur `element.<attribut>` (Name, SheetNumber…).

    Revit refuse un nom ou un numéro déjà pris : on réessaie en suffixant
    « * », jusqu'à `essais` fois, puis on abandonne en silence. Règle de
    collision commune à tous les outils de renommage.
    """
    candidat = valeur
    for _ in range(essais):
        try:
            setattr(element, attribut, candidat)
            return
        except Exception:
            candidat += u'*'


# Clé de bloc -> (libellé d'aperçu, attribut Revit renommé).
CHAMPS = {
    'jeu': (u'Jeu', 'Name'),
    'numero': (u'N° feuille', 'SheetNumber'),
    'nom': (u'Feuille', 'Name'),
    'vue': (u'Vue', 'Name'),
}


def planifier(jeux, services):
    """Liste des renommages à faire, dans l'ordre d'application.

    `jeux`     : [(jeu, [(feuille, [vues])])] — la cascade à parcourir. Un
                 niveau absent vaut None : les outils feuilles et vues passent
                 `(None, [(feuille, [])])` et `(None, [(None, [vue])])`.
    `services` : {'jeu'|'numero'|'nom'|'vue': RenameService ou None} ; None
                 (ou clé absente) = bloc désactivé.

    Retourne des tuples `(cle, element, attribut, ancien, nouveau)`, sans les
    éléments inchangés. Le même plan sert à l'aperçu et à l'application : ce
    qui est montré est ce qui est écrit. `{n}` compte par bloc. Une vue posée
    sur plusieurs feuilles (légende) n'est renommée qu'une fois.
    """
    plan = []
    rangs = {}
    vues_vues = set()

    def _ajouter(cle, element):
        svc = services.get(cle)
        if svc is None or element is None:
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


def appliquer(doc, plan, titre):
    """Applique `plan` (cf. `planifier`) en une transaction nommée `titre`.
    Retourne le nombre de renommages tentés."""
    with revit_transaction(doc, titre):
        for (_cle, element, attribut, _ancien, nouveau) in plan:
            affecter(element, attribut, nouveau)
    return len(plan)
