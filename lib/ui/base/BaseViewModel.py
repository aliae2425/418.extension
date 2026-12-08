# -*- coding: utf-8 -*-
from __future__ import unicode_literals

# IMPORTANT : référencer les assemblies .NET AVANT d'importer
# System.ComponentModel. Sous IronPython, l'assembly `System` (qui contient
# INotifyPropertyChanged) n'est pas référencée par défaut ; sans ce préchargement,
# l'import ci-dessous échoue silencieusement et BaseViewModel retombe sur la
# branche `object` (notifications PropertyChanged inertes -> les bindings WPF ne
# se rafraîchissent jamais). BaseViewModel pouvant être importé AVANT BaseWindow
# (qui appelle déjà ensure_wpf), on doit garantir le référencement ici aussi.
try:
    from ui.helpers.wpf_runtime import ensure_wpf as _ensure_wpf
    _ensure_wpf()
except Exception:
    pass

try:
    from System.ComponentModel import INotifyPropertyChanged, PropertyChangedEventArgs
except Exception:
    INotifyPropertyChanged = object
    PropertyChangedEventArgs = None

try:
    from core.AppPaths import AppPaths as _AppPaths
except Exception:
    _AppPaths = None


def champ(nom, apres=None, coerce=None):
    """Propriété notifiante `nom`, stockée dans `self._<nom>`.

    `coerce` normalise ce que WPF envoie (un Slider écrit des `double`, une
    case des booléens .NET). `apres` est appelé après chaque changement
    effectif : nom d'une méthode (ex. '_recalculer') ou fonction(self).

    À déclarer dans le CORPS de la classe : le binding TwoWay d'IronPython ne
    voit pas de façon fiable une propriété attachée après coup par `setattr`.
    """
    interne = '_' + nom

    def _lire(self):
        return getattr(self, interne)

    def _ecrire(self, valeur):
        if coerce is not None:
            valeur = coerce(valeur)
        if valeur == getattr(self, interne):
            return
        setattr(self, interne, valeur)
        self.notify_property(nom)
        if callable(apres):
            apres(self)
        elif apres is not None:
            getattr(self, apres)()

    return property(_lire, _ecrire)


class BaseViewModel(INotifyPropertyChanged):
    def __init__(self):
        self._pc_handlers = []

    def add_PropertyChanged(self, handler):
        self._pc_handlers.append(handler)

    def remove_PropertyChanged(self, handler):
        try:
            self._pc_handlers.remove(handler)
        except ValueError:
            pass

    def notify_property(self, name):
        if PropertyChangedEventArgs is None or not self._pc_handlers:
            return
        args = PropertyChangedEventArgs(name)
        for h in list(self._pc_handlers):
            try:
                h(self, args)
            except Exception:
                pass

    @property
    def BrandLogoPath(self):
        # Pastille de marque : fond dégradé accent, foncé dans les deux
        # thèmes -> toujours le logo clair. '' si indisponible.
        if _AppPaths is None:
            return ''
        return _AppPaths().resource_path('logo.dark.png')
