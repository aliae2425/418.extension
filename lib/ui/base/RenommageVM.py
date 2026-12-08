# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.BaseViewModel import BaseViewModel, champ
except Exception:
    from lib.ui.base.BaseViewModel import BaseViewModel, champ

try:
    from core.rename_service import RenameService, planifier, CHAMPS
except Exception:
    from lib.core.rename_service import RenameService, planifier, CHAMPS


class LigneApercu(object):
    """Une ligne d'aperçu : catégorie, ancien → nouveau."""

    def __init__(self, categorie, ancien, nouveau):
        self.Categorie = categorie
        self.Ancien = ancien
        self.Nouveau = nouveau


# Préfixe de propriété -> (bloc de `planifier`, case qui l'active).
_BLOCS = (('Jeu', 'jeu', 'JeuActif'),
          ('Number', 'numero', 'FeuillesActif'),
          ('Name', 'nom', 'FeuillesActif'),
          ('Vue', 'vue', 'VuesActif'))


def _bloc(prefixe):
    return [champ(prefixe + nom, apres='_recompute_preview')
            for nom in ('Find', 'Replace', 'Prefix', 'Suffix')]


class RenommageVM(BaseViewModel):
    """Page Nommage des trois outils Renommer (jeux, feuilles, vues).

    Quatre blocs — Jeu, N° feuille, Nom feuille, Vue — de préfixe /
    rechercher (regex) / remplacer / suffixe, activés par trois cases. Chaque
    outil n'affiche que ses blocs (sa NamingPage.xaml) et active d'office
    ceux qu'il renomme. La source est la cascade de `planifier` ; le même
    plan sert à l'aperçu et à l'application.

    Par défaut l'aperçu liste les seuls éléments modifiés (`LigneApercu`) ;
    un outil peut surcharger `_lignes_apercu`.
    """

    JeuActif = champ('JeuActif', apres='_recompute_preview')
    FeuillesActif = champ('FeuillesActif', apres='_recompute_preview')
    VuesActif = champ('VuesActif', apres='_recompute_preview')
    JeuFind, JeuReplace, JeuPrefix, JeuSuffix = _bloc('Jeu')
    NumberFind, NumberReplace, NumberPrefix, NumberSuffix = _bloc('Number')
    NameFind, NameReplace, NamePrefix, NameSuffix = _bloc('Name')
    VueFind, VueReplace, VuePrefix, VueSuffix = _bloc('Vue')

    def __init__(self, jeu=False, feuilles=False, vues=False):
        super(RenommageVM, self).__init__()
        self._JeuActif = jeu
        self._FeuillesActif = feuilles
        self._VuesActif = vues
        for prefixe, _cle, _actif in _BLOCS:
            for nom in ('Find', 'Replace', 'Prefix', 'Suffix'):
                setattr(self, '_' + prefixe + nom, u'')
        self._jeux = []
        self._PreviewGroups = []
        self._RegexError = u''

    @property
    def PreviewGroups(self):
        return self._PreviewGroups

    @property
    def HasPreview(self):
        return bool(self._PreviewGroups)

    @property
    def RegexError(self):
        return self._RegexError

    @property
    def HasRegexError(self):
        return bool(self._RegexError)

    def set_source_items(self, jeux):
        """jeux : [(jeu, [(feuille, [vues])])], cf. `planifier`."""
        self._jeux = list(jeux or [])
        self._recompute_preview()

    def build_services(self):
        """{clé de bloc: RenameService ou None si le bloc est désactivé}."""
        services = {}
        for prefixe, cle, actif in _BLOCS:
            services[cle] = RenameService(
                prefixe=getattr(self, prefixe + 'Prefix'),
                rechercher=getattr(self, prefixe + 'Find'),
                remplacer=getattr(self, prefixe + 'Replace'),
                suffixe=getattr(self, prefixe + 'Suffix'),
                use_regex=True) if getattr(self, actif) else None
        return services

    def plan(self):
        return planifier(self._jeux, self.build_services())

    def _recompute_preview(self):
        services = self.build_services()
        actifs = [services[cle] for _prefixe, cle, _actif in _BLOCS
                  if services[cle] is not None]
        new_error = u' | '.join(s.regex_error for s in actifs if s.regex_error)
        if new_error != self._RegexError:
            self._RegexError = new_error
            self.notify_property('RegexError')
            self.notify_property('HasRegexError')
        self._PreviewGroups = self._lignes_apercu(services)
        self.notify_property('PreviewGroups')
        self.notify_property('HasPreview')

    def _lignes_apercu(self, services):
        return [LigneApercu(CHAMPS[cle][0], ancien, nouveau)
                for (cle, _el, _attr, ancien, nouveau)
                in planifier(self._jeux, services)]
