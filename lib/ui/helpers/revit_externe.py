# -*- coding: utf-8 -*-
"""Faire exécuter du code par Revit depuis une fenêtre NON modale.

Une fenêtre ouverte en `Show()` rend la main à Revit : ses clics arrivent
HORS du contexte API, où toute transaction, tout export et toute sélection
lèvent. `dans_revit(fn)` met `fn` dans une file et lève un `ExternalEvent` :
Revit l'exécute dès qu'il est libre, dans son contexte.

`preparer()` crée l'évènement. Il DOIT être appelé dans le contexte API,
c'est-à-dire pendant le script du bouton — `BaseWindow.ouvrir()` le fait.
Sans évènement (tests, fenêtre modale), `dans_revit` exécute sur-le-champ :
l'ancien comportement.

La file vit dans le moteur IronPython du bouton : le script doit déclarer
`__persistentengine__ = True`, sinon le moteur est détruit à la fin du script
et les clics suivants appellent du code mort.
"""
from __future__ import unicode_literals

try:
    from Autodesk.Revit.UI import IExternalEventHandler, ExternalEvent
except Exception:
    IExternalEventHandler = object
    ExternalEvent = None

try:
    from core.journal import journal
    _log = journal('ui')
except Exception:
    _log = None


class _Guichet(IExternalEventHandler):
    def __init__(self):
        self.file = []

    def Execute(self, uiapp):              # noqa: N802
        # `while` et non `for` : une action peut en déposer une autre
        # (l'éditeur de Matériaux enregistre depuis une action), qui passe
        # alors dans le même tour.
        while self.file:
            fn = self.file.pop(0)
            try:
                fn()
            except Exception:
                if _log is not None:
                    _log.exception('action différée dans Revit')

    def GetName(self):                     # noqa: N802
        return '418 · action différée'


_GUICHET = _Guichet()
_EVENEMENT = []


def preparer():
    """Crée l'évènement, une fois par moteur. Contexte API obligatoire."""
    if ExternalEvent is not None and not _EVENEMENT:
        _EVENEMENT.append(ExternalEvent.Create(_GUICHET))
    return bool(_EVENEMENT)


def dans_revit(fn):
    """Exécute `fn` dans le contexte API : différé si une fenêtre non modale
    l'a préparé, immédiat sinon. Ne rend rien : le résultat se traite DANS
    `fn` (fermer la fenêtre, afficher un bilan)."""
    if not _EVENEMENT:
        fn()
        return
    _GUICHET.file.append(fn)
    _EVENEMENT[0].Raise()
