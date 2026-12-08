# -*- coding: utf-8 -*-
# Service de nommage : résolution de patterns contre un élément Revit + persistance.
#
# Le motif est une CHAÎNE à jetons `{...}` (ex. "{numero}_{nom}") : voir la
# docstring de classe. Testable hors Revit, sans dépendance UI.

from __future__ import unicode_literals

import re

try:
    from Autodesk.Revit import DB  # type: ignore
except Exception:
    DB = None  # type: ignore

try:
    from core.journal import journal  # type: ignore
except Exception:
    try:
        from lib.core.journal import journal  # type: ignore
    except Exception:
        journal = None  # type: ignore


# Corps d'un jeton : tout sauf accolades, puis -- seulement après un `|` --
# un niveau d'accolades imbriquées, pour les quantificateurs du filtre
# (`{numero|\d{3}}`). Sans `|`, identique à l'ancien `\{([^{}]*)\}` :
# `{{numero}}` garde ses accolades extérieures littérales.
_TOKEN_RE = re.compile(r'\{([^{}|]*(?:\|(?:[^{}]|\{[^{}]*\})*)?)\}')


def _signaler(motif, erreur):
    """Trace une regex invalide dans `data/418.log` ; muet si le journal
    est injoignable."""
    try:
        if journal is not None:
            journal('nommage').warning(
                'regex de nommage invalide {0!r} : {1}'.format(motif, erreur))
    except Exception:
        pass


def _extraire(valeur, motif):
    """Filtre `{jeton|regex}` : 1er groupe s'il y en a un, sinon la
    correspondance entière ; '' si rien ne correspond ou si la regex est
    invalide (signalée au journal). Ne lève jamais."""
    try:
        m = re.search(motif, valeur or '', re.UNICODE)
    except Exception as e:
        _signaler(motif, e)
        return ''
    if m is None:
        return ''
    if m.re.groups:
        return m.group(1) or ''
    return m.group(0)

# Jetons spéciaux simples (sans argument), résolus avant le fallback
# paramètre. Clés en minuscules (comparaison insensible à la casse).
_SIMPLE_TOKENS = (
    'numero', 'nom', 'nom_tiret', 'nom_underscore', 'titre',
    'date', 'date_jour', 'date_mois', 'date_annee',
    'projet_nom', 'projet_numero', 'projet_client', 'projet_statut',
)


class NamingService(object):
    """Résout des patterns de nommage et persiste les patterns utilisateur.

    Le pattern est une CHAÎNE À JETONS : ``"{numero}_{nom}_{param:Phase}"``.
       Chaque `{...}` est remplacé par sa valeur résolue. Jetons spéciaux
       (insensibles à la casse), résolus avant tout fallback paramètre :

           {numero}            SheetNumber de la feuille
           {nom}               SheetName (ou nom/titre de la collection si
                                `elem` est une SheetCollection)
           {nom_tiret}         {nom} avec espaces -> '-'
           {nom_underscore}    {nom} avec espaces -> '_'
           {titre}             titre de la collection (carnet)
           {date}              date du jour AAAA-MM-JJ
           {date_jour}         jour (2 chiffres)
           {date_mois}         mois (2 chiffres)
           {date_annee}        année (4 chiffres)
           {projet_nom}        ProjectInformation.Name
           {projet_numero}     ProjectInformation.Number
           {projet_client}     ProjectInformation.ClientName
           {projet_statut}     ProjectInformation.Status
           {param:NOM}         paramètre NOM sur `elem`
           {param_projet:NOM}  paramètre NOM sur ProjectInformation

       Tout jeton accepte un filtre d'extraction après son PREMIER `|` :
       `{numero|\\d+}`, `{param:Phase|^\\w+}`. Le reste du corps est la regex
       (elle peut contenir `|`, `:` et un niveau d'accolades). Résultat : 1er
       groupe capturant s'il y en a un, sinon la correspondance ; '' si rien
       ne correspond ou si la regex est invalide.

       Un jeton `{X}` non reconnu comme spécial est traité comme un NOM DE
       PARAMÈTRE (compat avec les anciens motifs, ex. `{Numéro de projet}`) :
       lookup sur `elem` puis repli ProjectInfo, comme avant. Un jeton
       introuvable résout en chaîne vide (jamais de `{...}` brut dans le
       résultat).

    Noms système historiques toujours reconnus via le fallback paramètre :
        'Date: Jour', 'Date: Mois', 'Date: Année'
    """

    _PATTERN_KEY = {'sheet': 'pattern_sheet', 'set': 'pattern_set', 'date': 'pattern_date'}
    # 'date' : format de la date du cartouche.
    _DEFAUT = {'date': '{date_jour}.{date_mois}.{date_annee}'}

    def __init__(self, doc, config):
        # `config` : la UserConfig du VM, injectée (None toléré : rien n'est lu
        # ni écrit).
        self._doc = doc
        self._project_params_cache = None
        self._project_info_elem_cache = None
        self._cfg = config

    # ------------------------------------------------------------------
    # Résolution
    # ------------------------------------------------------------------

    def resolve_for_element(self, elem, pattern):
        """Résout `pattern` contre `elem`.

        `pattern` est une chaîne à jetons `{...}`.

        Une valeur de jeton introuvable/invalide résout en chaîne vide.
        Ne lève jamais : retourne '' en cas d'échec inattendu.
        """
        try:
            pattern = pattern or ''
            if not isinstance(pattern, (str, type(u''))):
                pattern = str(pattern)
        except Exception:
            return ''

        try:
            return _TOKEN_RE.sub(lambda m: self._resolve_token(elem, m.group(1)), pattern)
        except Exception:
            return ''

    def _resolve_token(self, elem, token_body):
        """Résout le contenu d'un `{...}` (sans les accolades) en chaîne."""
        # Filtre d'abord : la regex peut contenir ':' et ne doit pas être
        # prise pour un `{param:...}`. Filtre vide = pas de filtre.
        base, sep, motif = (token_body or '').partition('|')
        if sep and motif:
            return _extraire(self._resolve_token(elem, base), motif)
        token_body = base
        try:
            raw = token_body if token_body is not None else ''
            stripped = raw.strip()
            if not stripped:
                return ''

            lowered = stripped.lower()

            # Jetons paramétrés : {param:NOM} / {param_projet:NOM}
            if ':' in stripped:
                keyword, _, arg = stripped.partition(':')
                keyword_l = keyword.strip().lower()
                arg = arg.strip()
                if keyword_l == 'param':
                    return self._sanitize_resolved_value(self._get_param_value(elem, arg))
                if keyword_l == 'param_projet':
                    return self._sanitize_resolved_value(self._get_project_param_value(arg))
                # Préfixe ':' non reconnu -> traiter comme paramètre nommé
                # complet (fallback), au cas où un nom de paramètre contient
                # ':' (rare mais possible historiquement).
                return self._sanitize_resolved_value(self._get_param_value(elem, stripped))

            if lowered in _SIMPLE_TOKENS:
                return self._resolve_simple_token(elem, lowered)

            # Fallback : nom de paramètre (compat ancien système).
            return self._sanitize_resolved_value(self._get_param_value(elem, stripped))
        except Exception:
            return ''

    def _resolve_simple_token(self, elem, lowered):
        try:
            if lowered == 'numero':
                return self._sanitize_resolved_value(self._get_sheet_number(elem))
            if lowered == 'nom':
                return self._sanitize_resolved_value(self._get_display_name(elem))
            if lowered == 'nom_tiret':
                nom = self._get_display_name(elem)
                return self._sanitize_resolved_value(nom).replace(' ', '-')
            if lowered == 'nom_underscore':
                nom = self._get_display_name(elem)
                return self._sanitize_resolved_value(nom).replace(' ', '_')
            if lowered == 'titre':
                return self._sanitize_resolved_value(self._get_collection_title(elem))
            if lowered == 'date':
                return self._get_date_part('date')
            if lowered in ('date_jour', 'date_mois', 'date_annee'):
                return self._get_date_part(lowered)
            if lowered == 'projet_nom':
                return self._sanitize_resolved_value(self._get_project_info_property('Name'))
            if lowered == 'projet_numero':
                return self._sanitize_resolved_value(self._get_project_info_property('Number'))
            if lowered == 'projet_client':
                return self._sanitize_resolved_value(self._get_project_info_property('ClientName'))
            if lowered == 'projet_statut':
                return self._sanitize_resolved_value(self._get_project_info_property('Status'))
        except Exception:
            return ''
        return ''

    # ------------------------------------------------------------------
    # Jetons spéciaux : extraction élément / collection / projet
    # ------------------------------------------------------------------

    def _get_sheet_number(self, elem):
        if elem is None:
            return ''
        try:
            val = getattr(elem, 'SheetNumber', None)
            if val:
                return val
        except Exception:
            pass
        val = self._get_param_value(elem, 'Sheet Number')
        if val:
            return val
        return self._get_param_value(elem, 'SheetNumber')

    def _get_display_name(self, elem):
        """Nom d'affichage : SheetName pour une feuille, nom/titre pour une
        collection (carnet). Repli sur propriété 'Name' générique."""
        if elem is None:
            return ''
        try:
            val = getattr(elem, 'Name', None)
            if val:
                return val
        except Exception:
            pass
        val = self._get_param_value(elem, 'Sheet Name')
        if val:
            return val
        return self._get_param_value(elem, 'SheetName')

    def _get_collection_title(self, elem):
        """Titre d'une collection (carnet) : propriété 'Name', repli sur
        paramètre 'Titre'/'Title'."""
        if elem is None:
            return ''
        try:
            val = getattr(elem, 'Name', None)
            if val:
                return val
        except Exception:
            pass
        val = self._get_param_value(elem, 'Titre')
        if val:
            return val
        return self._get_param_value(elem, 'Title')

    def _get_date_part(self, kind):
        try:
            from datetime import datetime
            now = datetime.now()
            if kind == 'date':
                return now.strftime('%Y-%m-%d')
            if kind == 'date_jour':
                return now.strftime('%d')
            if kind == 'date_mois':
                return now.strftime('%m')
            if kind == 'date_annee':
                return now.strftime('%Y')
        except Exception:
            pass
        return ''

    def _get_project_info_elem(self):
        """Retourne l'élément ProjectInfo brut (mis en cache), ou None."""
        if self._project_info_elem_cache is not None:
            return self._project_info_elem_cache
        if self._doc is None or DB is None:
            return None
        try:
            proj_info = DB.FilteredElementCollector(self._doc).OfClass(DB.ProjectInfo).ToElements()
            if proj_info and len(proj_info) > 0:
                self._project_info_elem_cache = proj_info[0]
                return self._project_info_elem_cache
        except Exception:
            pass
        return None

    def _get_project_info_property(self, prop_name):
        """Lit une propriété .NET directe de ProjectInfo (Name, Number,
        ClientName, Status) -- indépendant de la langue Revit, à la
        différence d'un lookup par nom de paramètre localisé."""
        elem = self._get_project_info_elem()
        if elem is None:
            return ''
        try:
            val = getattr(elem, prop_name, None)
            if val is not None and type(val).__name__ in ('str', 'unicode'):
                return val
        except Exception:
            pass
        return ''

    # ------------------------------------------------------------------
    # Persistance (via UserConfig, namespace 'batch_export')
    # ------------------------------------------------------------------

    def save(self, kind, pattern):
        """Persiste `pattern` (chaîne à jetons) pour kind ('sheet', 'set'
        ou 'date')."""
        kpat = self._PATTERN_KEY.get(kind)
        if self._cfg is None or not kpat:
            return False
        try:
            self._cfg.set(kpat, pattern or '')
        except Exception:
            pass
        return True

    def load(self, kind):
        """Motif enregistré pour kind ('sheet', 'set' ou 'date' ; ce dernier
        retombe sur `_DEFAUT` si vide). '' si kind inconnu."""
        defaut = self._DEFAUT.get(kind, '')
        kpat = self._PATTERN_KEY.get(kind)
        if not kpat:
            return ''
        if self._cfg is None:
            return defaut
        try:
            return self._cfg.get(kpat, '') or defaut
        except Exception:
            return defaut

    # ------------------------------------------------------------------
    # Jetons disponibles (pour badges insérables côté UI)
    # ------------------------------------------------------------------

    def available_tokens(self):
        """Retourne `[{'token': '{numero}', 'desc': '...', 'source': '...', 'label': '...'}, ...]` :
        la liste des jetons génériques STATIQUES, pour affichage de badges
        insérables dans l'éditeur de nommage. Inclut le jeton générique
        `{param:NOM}` (feuille). Les paramètres PROJET réels sont énumérés
        séparément et dynamiquement via `project_param_tokens()`.

        `source` ∈ {'systeme', 'feuille', 'jeu', 'projet'} : catégorise
        l'origine de la valeur, pour permettre un filtrage/code couleur côté
        UI (modale NamingEditor). `{date}`/`{date_*}` sont classés 'systeme'
        (valeur du jour, indépendante de l'élément). `{numero}`/`{nom}`/... et
        `{param:NOM}` ciblent la feuille -> 'feuille'. `{titre}` (titre de la
        collection) -> 'jeu'. Les params projet (`project_param_tokens()`)
        -> 'projet'.

        `label` : nom COURT affiché sur le badge, SANS qualifier de source
        (la couleur du badge indique déjà l'origine -- voir `.source` /
        `TokenItemVM.CouleurBrush`). Le jeton complet (`token`) reste ce qui
        est inséré au clic ; `label` n'est qu'un texte d'affichage. Notez
        que `{nom}` et `{projet_nom}` partagent volontairement le même
        label 'nom' : seule la couleur du badge distingue leur source."""
        return [
            # Système : valeurs indépendantes de l'élément (date du jour).
            {'token': '{date}', 'desc': 'Date du jour (AAAA-MM-JJ)', 'source': 'systeme', 'label': 'date'},
            {'token': '{date_jour}', 'desc': 'Jour courant (JJ)', 'source': 'systeme', 'label': 'jour'},
            {'token': '{date_mois}', 'desc': 'Mois courant (MM)', 'source': 'systeme', 'label': 'mois'},
            {'token': '{date_annee}', 'desc': 'Année courante (AAAA)', 'source': 'systeme', 'label': 'année'},
            # Feuille : jetons génériques résolus par feuille à l'export.
            {'token': '{numero}', 'desc': 'Numéro de feuille', 'source': 'feuille', 'label': 'numéro'},
            {'token': '{nom}', 'desc': 'Nom de la feuille (ou titre du carnet)', 'source': 'feuille', 'label': 'nom'},
            {'token': '{nom_tiret}', 'desc': 'Nom avec espaces remplacés par -', 'source': 'feuille', 'label': 'nom (tirets)'},
            {'token': '{nom_underscore}', 'desc': 'Nom avec espaces remplacés par _', 'source': 'feuille', 'label': 'nom (underscores)'},
            {'token': '{param:NOM}', 'desc': "Paramètre NOM sur la feuille", 'source': 'feuille', 'label': 'paramètre…'},
            # Gabarit à compléter, comme {param:NOM} : inséré tel quel, il
            # résout en vide tant que `jeton` et `regex` ne sont pas remplacés.
            {'token': '{jeton|regex}', 'desc': 'Extrait une partie de la valeur (1er groupe ou correspondance)', 'source': 'systeme', 'label': 'extrait (regex)'},
            # Jeu (carnet) : titre de la collection.
            {'token': '{titre}', 'desc': 'Titre du carnet (jeu)', 'source': 'jeu', 'label': 'titre'},
            # NB : la catégorie « Projet » n'est plus statique -- les
            # paramètres réels de ProjectInformation sont énumérés
            # dynamiquement via `project_param_tokens()`. Les anciens
            # raccourcis {projet_*} et {param_projet:NOM} restent RÉSOLVABLES
            # (cf. _resolve_simple_token / resolve_project_values) pour ne pas
            # casser les motifs déjà enregistrés, mais ne figurent plus dans
            # la palette.
        ]

    # ------------------------------------------------------------------
    # Paramètres projet (ProjectInformation) : énumération nom+valeur
    # ------------------------------------------------------------------

    def _iter_project_params(self):
        """Retourne `[(nom, valeur), ...]` lus en UNE SEULE passe sur
        l'élément ProjectInformation (nom ET valeur depuis le même objet
        paramètre -- source unique de vérité, évite qu'un badge apparaisse
        sans que sa valeur d'aperçu se résolve). Trié alpha (insensible à la
        casse). `[]` sans doc / hors Revit. Ne lève jamais."""
        elem = self._get_project_info_elem()
        if elem is None:
            return []
        out = []
        seen = set()
        try:
            get_ordered = getattr(elem, 'GetOrderedParameters', None)
            params = get_ordered() if callable(get_ordered) else getattr(elem, 'Parameters', None)
            for param in (params or []):
                try:
                    pdef = getattr(param, 'Definition', None)
                    if pdef is None:
                        continue
                    name = getattr(pdef, 'Name', None)
                    if not name or not name.strip():
                        continue
                    name = name.strip()
                    if name.startswith('_') or name in seen:
                        continue
                    seen.add(name)
                    value = self._sanitize_resolved_value(self._extract_param_value(param))
                    out.append((name, value))
                except Exception:
                    continue
        except Exception:
            return []
        try:
            out.sort(key=lambda t: t[0].lower())
        except Exception:
            pass
        return out

    def project_param_tokens(self):
        """Retourne la liste de jetons dynamiques pour les paramètres projet :
        `[{'token':'{param_projet:NOM}', 'label':'NOM', 'desc':'Projet — <valeur>',
        'source':'projet', 'value':<valeur>}, ...]`. `[]` sans doc."""
        tokens = []
        for name, value in self._iter_project_params():
            tokens.append({
                'token': '{param_projet:' + name + '}',
                'label': name,
                'desc': 'Projet — ' + (value or ''),
                'source': 'projet',
                'value': value or '',
            })
        return tokens

    def resolve_project_values(self, pattern):
        """Aperçu « projet seulement » : substitue UNIQUEMENT les jetons de
        paramètre projet (`{param_projet:NOM}` + legacy `{projet_*}`) par leur
        valeur réelle ; laisse LITTÉRAL tout autre jeton (`{numero}`, `{nom}`,
        `{titre}`, `{date}`, ...). Ne lève jamais (repli : motif brut)."""
        try:
            pattern = pattern or ''
            if not isinstance(pattern, (str, type(u''))):
                pattern = str(pattern)
        except Exception:
            return ''

        values = {}
        for name, value in self._iter_project_params():
            values[name] = value

        def _repl(m):
            body = m.group(1)
            base, sep, motif = (body or '').partition('|')
            stripped = base.strip()
            if ':' in stripped:
                keyword, _, arg = stripped.partition(':')
                if keyword.strip().lower() == 'param_projet':
                    arg = arg.strip()
                    if arg in values:
                        val = values[arg]
                    else:
                        val = self._sanitize_resolved_value(self._get_project_param_value(arg))
                    return _extraire(val, motif) if motif else val
                return '{' + body + '}'  # autre jeton paramétré : littéral
            if stripped.lower() in ('projet_nom', 'projet_numero', 'projet_client', 'projet_statut'):
                val = self._resolve_simple_token(None, stripped.lower())
                return _extraire(val, motif) if motif else val
            return '{' + body + '}'  # tout autre jeton : littéral

        try:
            return _TOKEN_RE.sub(_repl, pattern)
        except Exception:
            return pattern

    # ------------------------------------------------------------------
    # Extraction de valeur paramètre (robuste, ordre de repli)
    # ------------------------------------------------------------------

    def _get_param_value(self, elem, param_name):
        """Retourne la valeur du paramètre nommé pour `elem`, via repli successif."""
        # 0. Paramètres système (Date)
        sys_val = self._get_system_param_value(param_name)
        if sys_val is not None:
            return sys_val

        # 1. LookupParameter (le plus fiable/rapide)
        try:
            p = elem.LookupParameter(param_name)
            if p:
                val = self._extract_param_value(p)
                if val:
                    return val
        except Exception:
            pass

        # 2. Itération manuelle sur .Parameters (fallback)
        try:
            params = getattr(elem, 'Parameters', None)
            if params:
                for p in params:
                    try:
                        d = getattr(p, 'Definition', None)
                        if d and getattr(d, 'Name', '') == param_name:
                            val = self._extract_param_value(p)
                            if val:
                                return val
                    except Exception:
                        continue
        except Exception:
            pass

        # 3. Propriété directe sur l'élément (ex: 'Name')
        try:
            if hasattr(elem, param_name):
                val = getattr(elem, param_name)
                if val and type(val).__name__ in ('str', 'unicode'):
                    return val
        except Exception:
            pass

        # 4. Repli : paramètres du projet (ProjectInformation)
        return self._get_project_param_value(param_name)

    def _extract_param_value(self, param):
        """Extrait la valeur d'un paramètre Revit de manière robuste."""
        if not param:
            return ''

        # AsString (textes)
        try:
            s = param.AsString()
            if s is not None and len(s) > 0:
                return s
        except Exception:
            pass

        # AsValueString (nombres/unités/booléens formatés)
        try:
            vs = param.AsValueString()
            if vs:
                return vs
        except Exception:
            pass

        # Fallback via StorageType
        try:
            if DB:
                st = param.StorageType
                if st == DB.StorageType.Integer:
                    return str(param.AsInteger())
                elif st == DB.StorageType.Double:
                    return "{:.3f}".format(param.AsDouble())
                elif st == DB.StorageType.String:
                    return param.AsString() or ''
                elif st == DB.StorageType.ElementId:
                    eid = param.AsElementId()
                    return str(eid.IntegerValue) if eid else ''
        except Exception:
            pass

        return ''

    def _get_system_param_value(self, param_name):
        """Retourne la valeur d'un paramètre système (Date), ou None si non concerné."""
        try:
            from datetime import datetime
            now = datetime.now()
            if param_name == 'Date: Jour':
                return now.strftime('%d')
            elif param_name == 'Date: Mois':
                return now.strftime('%m')
            elif param_name == 'Date: Année':
                return now.strftime('%Y')
        except Exception:
            pass
        return None

    def _get_project_param_value(self, param_name):
        """Retourne la valeur d'un paramètre du projet (ProjectInformation)."""
        if self._doc is None or DB is None:
            return ''

        if self._project_params_cache is None:
            self._project_params_cache = {}
            elem = self._get_project_info_elem()
            if elem is not None:
                try:
                    for param in elem.Parameters:
                        try:
                            pdef = param.Definition
                            if pdef is None:
                                continue
                            pname = pdef.Name
                            if not pname:
                                continue
                            val = self._extract_param_value(param)
                            val = self._sanitize_resolved_value(val)
                            self._project_params_cache[pname] = val
                        except Exception:
                            continue
                except Exception:
                    pass

        return self._project_params_cache.get(param_name, '')

    # ------------------------------------------------------------------
    # Nettoyage valeur (repr .NET invalide -> vide)
    # ------------------------------------------------------------------

    def _sanitize_resolved_value(self, val):
        """Nettoie une valeur destinée à un nom de fichier.

        Si pythonnet renvoie une représentation d'objet .NET (ex :
        "<Autodesk.Revit.DB.WallType object at 0x00000123>"), on retourne
        une chaîne vide plutôt que ce texte inutilisable.
        """
        if val is None:
            return ''

        try:
            if type(val).__name__ not in ('str', 'unicode'):
                val = str(val)
        except Exception:
            return ''

        if not val:
            return ''

        try:
            stripped = val.strip()
            if 'Autodesk.Revit.DB' in stripped and 'object at' in stripped and '0x' in stripped:
                return ''
        except Exception:
            pass

        return val
