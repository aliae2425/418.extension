# -*- coding: utf-8 -*-
from __future__ import unicode_literals

# Journal de diagnostic de l'outil Matériaux : `data/418.log`, logger
# `openarchi.materiaux` de `core.journal`. Relisible après coup, y compris
# par un agent — `filelogging` de pyRevit est à false et n'écrit rien.
try:
    from core import journal as _journal
except Exception:
    from lib.core import journal as _journal

_LOG = _journal.journal('materiaux')


def nouvelle_session(titre):
    """Marque le début d'une session. Le journal est partagé avec le panneau
    OpenArchi : on ne le vide pas, on lit à partir du dernier marqueur."""
    log(u'=== session : {} ===', titre)


def log(gabarit, *args):
    """`log(u'{} porteurs', n)` -> « 3 porteurs »."""
    try:
        message = gabarit.format(*args) if args else gabarit
    except Exception:
        message = gabarit
    _LOG.info(message)


def nom(element):
    """Nom lisible d'un élément, pour les lignes de log."""
    try:
        return u'%s (%s)' % (element.Name, element.Id)
    except Exception:
        return u'<?>'
