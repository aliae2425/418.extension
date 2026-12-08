# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from services.checks.BaseCheck import BaseCheck
except Exception:
    from lib.services.checks.BaseCheck import BaseCheck
try:
    from models import A_REVOIR, CRITIQUE
    from models import AuditIssue
    from models import ThemeResult
except Exception:
    from lib.models import A_REVOIR, CRITIQUE
    from lib.models import AuditIssue
    from lib.models import ThemeResult
try:
    from config.AuditRules import charger
except Exception:
    from lib.config.AuditRules import charger


def gravite_pour(description, rules=None):
    """Critique si la description contient un des mots-clés de gravité (règles),
    sinon À revoir."""
    d = (description or u'').lower()
    for mot in (rules or charger()).mots_critiques():
        if mot in d:
            return CRITIQUE
    return A_REVOIR


class WarningsCheck(BaseCheck):
    cle = u'warnings'
    libelle = u'Avertissements'

    def run(self, doc):
        issues = []
        if doc is None:
            return ThemeResult(cle=self.cle, libelle=self.libelle, issues=issues)
        try:
            warnings = list(doc.GetWarnings())
        except Exception as e:
            return ThemeResult(cle=self.cle, libelle=self.libelle,
                               disponible=False,
                               message=u'GetWarnings indisponible : {}'.format(e))
        # Regrouper par description.
        groupes = {}
        for w in warnings:
            try:
                desc = w.GetDescriptionText()
            except Exception:
                desc = u'(avertissement)'
            groupes.setdefault(desc, 0)
            groupes[desc] += 1
        for desc, n in groupes.items():
            issues.append(AuditIssue(
                nom=desc, gravite=gravite_pour(desc, self._rules),
                emplacement=u'Modèle', type_=u'Avertissement',
                message=u'{} occurrence(s)'.format(n)))
        return ThemeResult(cle=self.cle, libelle=self.libelle,
                           issues=issues)
