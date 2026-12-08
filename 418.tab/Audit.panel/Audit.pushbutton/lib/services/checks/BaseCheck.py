# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from config.AuditRules import charger
except Exception:
    from lib.config.AuditRules import charger


class BaseCheck(object):
    cle = u'?'
    libelle = u'?'

    def __init__(self, rules=None):
        # Règles injectées (tests) ou singleton chargé depuis audit_rules.json.
        self._rules = rules or charger()

    def run(self, doc):
        raise NotImplementedError
