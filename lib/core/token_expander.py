# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import datetime as _datetime
import re

# {i} ou {i|N} : N, numéro de départ du rang (défaut 1) ; ses chiffres
# fixent la largeur : {i|01} -> 01, 02…
_RANG = re.compile(r'\{i(?:\|(\d+))?\}')

try:
    _str = unicode
except NameError:
    _str = str


class TokenExpander(object):
    """Résout les tokens de génération de texte dans un template.

    Tokens intégrés
    ───────────────
        {date}   date du jour  AAAA-MM-JJ
        {annee}  année 4 chiffres
        {mois}   mois 2 chiffres
        {jour}   jour 2 chiffres
        {n}      numéro de la copie courante (1-based)
        {i}      rang dans l'ensemble des éléments renommés (1-based) ;
                 vaut ``rang``, ou ``index`` si ``rang`` est None
        {i|N}    même rang, compté à partir de N : {i|5} donne 5, 6, 7…
                 et complété de zéros à la largeur de N : {i|01} donne
                 01, 02… ; {i|001} donne 001, 002…
        {type}   type de vue (injecté via context)

    Tokens personnalisés
    ────────────────────
        Passer un dict ``context={'cle': 'valeur'}`` pour résoudre ``{cle}``.

    Usage
    ─────
        expander = TokenExpander()
        expander.expand(u'{annee}_{n}', index=2)   # '2026_2'
    """

    def __init__(self, today=None):
        self._today = today or _datetime.date.today()

    def expand(self, template, index=1, context=None, rang=None):
        """Retourne ``template`` avec tous les tokens résolus.

        Les tokens inconnus sont laissés tels quels.
        """
        if not template:
            return template
        ctx = context or {}
        d = self._today
        result = template
        result = result.replace(u'{date}',  d.strftime('%Y-%m-%d'))
        result = result.replace(u'{annee}', d.strftime('%Y'))
        result = result.replace(u'{mois}',  d.strftime('%m'))
        result = result.replace(u'{jour}',  d.strftime('%d'))
        result = result.replace(u'{n}',     _str(index))
        r = index if rang is None else rang
        result = _RANG.sub(
            lambda m: _str(r + int(m.group(1) or 1) - 1).zfill(len(m.group(1) or '')),
            result)
        for key, value in ctx.items():
            result = result.replace(u'{' + key + u'}', _str(value))
        return result
