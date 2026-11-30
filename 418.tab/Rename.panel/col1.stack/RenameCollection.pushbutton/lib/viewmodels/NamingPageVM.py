# -*- coding: utf-8 -*-
from __future__ import unicode_literals

try:
    from ui.base.BaseViewModel import BaseViewModel
except Exception:
    from lib.ui.base.BaseViewModel import BaseViewModel

try:
    from core.rename_service import RenameService
except Exception:
    from lib.core.rename_service import RenameService

try:
    from lib.services.RenameCollectionService import planifier, CHAMPS
except Exception:
    from services.RenameCollectionService import planifier, CHAMPS


class LigneApercu(object):
    """Une ligne d'aperçu : catégorie, ancien → nouveau."""

    def __init__(self, categorie, ancien, nouveau):
        self.Categorie = categorie
        self.Ancien = ancien
        self.Nouveau = nouveau


class NamingPageVM(BaseViewModel):
    """Page Nommage : trois blocs (Jeu, Feuilles numéro + nom, Vues), chacun
    activable, avec préfixe/rechercher (regex)/remplacer/suffixe, et un aperçu
    temps réel de la cascade."""

    # Préfixe de propriété -> blocs de `planifier` qu'il alimente.
    _BLOCS = (('Jeu', 'jeu', 'JeuActif'),
              ('Number', 'numero', 'FeuillesActif'),
              ('Name', 'nom', 'FeuillesActif'),
              ('Vue', 'vue', 'VuesActif'))

    def __init__(self):
        super(NamingPageVM, self).__init__()
        self._JeuActif = True
        self._FeuillesActif = False
        self._VuesActif = False
        self._JeuFind = u''
        self._JeuReplace = u''
        self._JeuPrefix = u''
        self._JeuSuffix = u''
        self._NumberFind = u''
        self._NumberReplace = u''
        self._NumberPrefix = u''
        self._NumberSuffix = u''
        self._NameFind = u''
        self._NameReplace = u''
        self._NamePrefix = u''
        self._NameSuffix = u''
        self._VueFind = u''
        self._VueReplace = u''
        self._VuePrefix = u''
        self._VueSuffix = u''
        self._jeux = []
        self._PreviewGroups = []
        self._RegexError = u''

    # -- Cases d'activation ------------------------------------------------

    @property
    def JeuActif(self):
        return self._JeuActif

    @JeuActif.setter
    def JeuActif(self, value):
        if value != self._JeuActif:
            self._JeuActif = value
            self.notify_property('JeuActif')
            self._recompute_preview()

    @property
    def FeuillesActif(self):
        return self._FeuillesActif

    @FeuillesActif.setter
    def FeuillesActif(self, value):
        if value != self._FeuillesActif:
            self._FeuillesActif = value
            self.notify_property('FeuillesActif')
            self._recompute_preview()

    @property
    def VuesActif(self):
        return self._VuesActif

    @VuesActif.setter
    def VuesActif(self, value):
        if value != self._VuesActif:
            self._VuesActif = value
            self.notify_property('VuesActif')
            self._recompute_preview()

    # -- Bloc Jeu ----------------------------------------------------------

    @property
    def JeuFind(self):
        return self._JeuFind

    @JeuFind.setter
    def JeuFind(self, value):
        if value != self._JeuFind:
            self._JeuFind = value
            self.notify_property('JeuFind')
            self._recompute_preview()

    @property
    def JeuReplace(self):
        return self._JeuReplace

    @JeuReplace.setter
    def JeuReplace(self, value):
        if value != self._JeuReplace:
            self._JeuReplace = value
            self.notify_property('JeuReplace')
            self._recompute_preview()

    @property
    def JeuPrefix(self):
        return self._JeuPrefix

    @JeuPrefix.setter
    def JeuPrefix(self, value):
        if value != self._JeuPrefix:
            self._JeuPrefix = value
            self.notify_property('JeuPrefix')
            self._recompute_preview()

    @property
    def JeuSuffix(self):
        return self._JeuSuffix

    @JeuSuffix.setter
    def JeuSuffix(self, value):
        if value != self._JeuSuffix:
            self._JeuSuffix = value
            self.notify_property('JeuSuffix')
            self._recompute_preview()

    # -- Bloc Feuilles : numéro --------------------------------------------

    @property
    def NumberFind(self):
        return self._NumberFind

    @NumberFind.setter
    def NumberFind(self, value):
        if value != self._NumberFind:
            self._NumberFind = value
            self.notify_property('NumberFind')
            self._recompute_preview()

    @property
    def NumberReplace(self):
        return self._NumberReplace

    @NumberReplace.setter
    def NumberReplace(self, value):
        if value != self._NumberReplace:
            self._NumberReplace = value
            self.notify_property('NumberReplace')
            self._recompute_preview()

    @property
    def NumberPrefix(self):
        return self._NumberPrefix

    @NumberPrefix.setter
    def NumberPrefix(self, value):
        if value != self._NumberPrefix:
            self._NumberPrefix = value
            self.notify_property('NumberPrefix')
            self._recompute_preview()

    @property
    def NumberSuffix(self):
        return self._NumberSuffix

    @NumberSuffix.setter
    def NumberSuffix(self, value):
        if value != self._NumberSuffix:
            self._NumberSuffix = value
            self.notify_property('NumberSuffix')
            self._recompute_preview()

    # -- Bloc Feuilles : nom -----------------------------------------------

    @property
    def NameFind(self):
        return self._NameFind

    @NameFind.setter
    def NameFind(self, value):
        if value != self._NameFind:
            self._NameFind = value
            self.notify_property('NameFind')
            self._recompute_preview()

    @property
    def NameReplace(self):
        return self._NameReplace

    @NameReplace.setter
    def NameReplace(self, value):
        if value != self._NameReplace:
            self._NameReplace = value
            self.notify_property('NameReplace')
            self._recompute_preview()

    @property
    def NamePrefix(self):
        return self._NamePrefix

    @NamePrefix.setter
    def NamePrefix(self, value):
        if value != self._NamePrefix:
            self._NamePrefix = value
            self.notify_property('NamePrefix')
            self._recompute_preview()

    @property
    def NameSuffix(self):
        return self._NameSuffix

    @NameSuffix.setter
    def NameSuffix(self, value):
        if value != self._NameSuffix:
            self._NameSuffix = value
            self.notify_property('NameSuffix')
            self._recompute_preview()

    # -- Bloc Vues ---------------------------------------------------------

    @property
    def VueFind(self):
        return self._VueFind

    @VueFind.setter
    def VueFind(self, value):
        if value != self._VueFind:
            self._VueFind = value
            self.notify_property('VueFind')
            self._recompute_preview()

    @property
    def VueReplace(self):
        return self._VueReplace

    @VueReplace.setter
    def VueReplace(self, value):
        if value != self._VueReplace:
            self._VueReplace = value
            self.notify_property('VueReplace')
            self._recompute_preview()

    @property
    def VuePrefix(self):
        return self._VuePrefix

    @VuePrefix.setter
    def VuePrefix(self, value):
        if value != self._VuePrefix:
            self._VuePrefix = value
            self.notify_property('VuePrefix')
            self._recompute_preview()

    @property
    def VueSuffix(self):
        return self._VueSuffix

    @VueSuffix.setter
    def VueSuffix(self, value):
        if value != self._VueSuffix:
            self._VueSuffix = value
            self.notify_property('VueSuffix')
            self._recompute_preview()

    # -- Aperçu -----------------------------------------------------------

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

    def set_source(self, jeux):
        """jeux : [(jeu, [(feuille, [vues])])]."""
        self._jeux = list(jeux or [])
        self._recompute_preview()

    def build_services(self):
        """{clé de bloc: RenameService ou None si le bloc est désactivé}."""
        services = {}
        for prefixe, cle, actif in self._BLOCS:
            if not getattr(self, actif):
                services[cle] = None
                continue
            services[cle] = RenameService(
                prefixe=getattr(self, prefixe + 'Prefix'),
                rechercher=getattr(self, prefixe + 'Find'),
                remplacer=getattr(self, prefixe + 'Replace'),
                suffixe=getattr(self, prefixe + 'Suffix'),
                use_regex=True)
        return services

    def plan(self):
        return planifier(self._jeux, self.build_services())

    def _recompute_preview(self):
        services = self.build_services()
        new_error = u' | '.join(s.regex_error for s in services.values()
                                if s is not None and s.regex_error)
        if new_error != self._RegexError:
            self._RegexError = new_error
            self.notify_property('RegexError')
            self.notify_property('HasRegexError')
        self._PreviewGroups = [
            LigneApercu(CHAMPS[cle][0], ancien, nouveau)
            for (cle, _el, _attr, ancien, nouveau) in planifier(self._jeux, services)]
        self.notify_property('PreviewGroups')
        self.notify_property('HasPreview')
