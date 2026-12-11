# -*- coding: utf-8 -*-
"""Les outils des boutons 418, rendus au chat.

Aligner, renommer, dupliquer, auditer, exporter en lot : la logique existe
déjà derrière le ruban. On ne la réécrit pas, on l'appelle — sans ses
fenêtres. Ce qui vit dans ``lib/core`` s'importe tel quel ; ce qui vit dans
le dossier d'un bouton passe par ``rvt.bundles``.
"""
from __future__ import unicode_literals

try:
    from rvt.registre import outil
    from rvt import base, bundles
except Exception:
    from lib.rvt.registre import outil
    from lib.rvt import base, bundles

try:
    from core import align, selection
    from core.rename_service import RenameService, planifier, appliquer
    from core.duplication_feuilles import (DuplicationOptions,
                                           DuplicationSheetsService)
    from core.UserConfig import UserConfig
except Exception:
    from lib.core import align, selection
    from lib.core.rename_service import RenameService, planifier, appliquer
    from lib.core.duplication_feuilles import (DuplicationOptions,
                                               DuplicationSheetsService)
    from lib.core.UserConfig import UserConfig

try:
    from Autodesk.Revit import DB
except Exception:
    DB = None

AUDIT = 'Audit.panel/Audit.pushbutton'
EXPORT = 'Export.panel/BatchExport.pushbutton'
VUES = 'Duplicate.panel/col1.stack/views_duplicate.pushbutton'

MODES_VUE = ('duplicate', 'with_detailing', 'as_dependent')

_RENOMMAGE = {
    'type': 'object',
    'properties': {
        'rechercher': {'type': 'string'}, 'remplacer': {'type': 'string'},
        'prefixe': {'type': 'string'}, 'suffixe': {'type': 'string'}},
    'description': 'rechercher (regex), remplacer, prefixe, suffixe — '
                   'jetons {n} (numéro de copie), {i} (rang), {date}'}

_IDS = {'type': 'array', 'items': {'type': 'integer'}}


def _elements(doc, ids, classe=None):
    trouves = [doc.GetElement(base.element_id(i)) for i in ids or []]
    trouves = [e for e in trouves if e is not None
               and (classe is None or isinstance(e, classe))]
    if ids and not trouves:
        raise base.ErreurOutil('aucun des ids ne désigne l\'élément attendu')
    return trouves


# --- aligner -----------------------------------------------------------------

@outil('aligner',
       'Aligne ou répartit des éléments dans l\'orientation de la vue active '
       '(bouton Aligner). MODIFIE la maquette (annulable). Les éléments '
       'épinglés servent de référence et ne bougent pas. Sans « ids », agit '
       'sur la sélection courante.',
       proprietes={
           'mode': {'type': 'string', 'enum': sorted(align.MODES)},
           'ids': _IDS},
       requis=('mode',), ecrit=True, besoins=('doc', 'uidoc'))
def aligner(doc, uidoc, donnees=None):
    donnees = donnees or {}
    mode = donnees.get('mode')
    if mode not in align.MODES:
        raise base.ErreurOutil('mode inconnu : {0}'.format(mode))
    axe_nom, operation = align.MODES[mode]
    vue = uidoc.ActiveView
    axe = vue.RightDirection if axe_nom == 'right' else vue.UpDirection
    elements = (_elements(doc, donnees['ids']) if donnees.get('ids') else
                [doc.GetElement(i) for i in uidoc.Selection.GetElementIds()])
    mesures = [(e, b) for e, b in ((e, align._bornes(e, vue, axe))
                                   for e in elements if e is not None)
               if b is not None]
    minimum = 3 if operation == 'repartir' else 2
    if len(mesures) < minimum:
        raise base.ErreurOutil('au moins {0} éléments visibles dans la vue '
                               'active'.format(minimum))
    ancres = [bool(e.Pinned) for e, _ in mesures]
    if all(ancres):
        raise base.ErreurOutil('tous les éléments sont épinglés')
    if operation == 'repartir':
        deltas = align.deltas_distribution(
            [(b[0] + b[1]) / 2.0 for _, b in mesures], ancres)
    else:
        deltas = align.deltas_alignement([b for _, b in mesures], operation,
                                         ancres)
    deplaces = []
    with base.transaction(doc, 'Aligner ({0})'.format(mode)):
        for (element, _), delta in zip(mesures, deltas):
            if abs(delta) < align.TOLERANCE:
                continue
            DB.ElementTransformUtils.MoveElement(doc, element.Id,
                                                 axe.Multiply(delta))
            deplaces.append(base.id_valeur(element.Id))
    return {'mode': mode, 'deplaces': deplaces, 'total': len(mesures)}


# --- renommer ----------------------------------------------------------------

CIBLES = ('feuilles', 'vues', 'jeux')


def jeux_a_renommer(cible, elements):
    """La cascade attendue par ``planifier`` pour une cible plate."""
    if cible == 'feuilles':
        return [(None, [(f, []) for f in elements])]
    if cible == 'vues':
        return [(None, [(None, list(elements))])]
    return [(j, []) for j in elements]


def services_de_renommage(cible, donnees):
    """``{bloc: RenameService}`` d'après les arguments de l'outil."""
    if cible == 'feuilles':
        champs = donnees.get('champs') or ['nom']
    else:
        champs = ['vue' if cible == 'vues' else 'jeu']
    regle = dict(prefixe=donnees.get('prefixe') or '',
                 rechercher=donnees.get('rechercher') or '',
                 remplacer=donnees.get('remplacer') or '',
                 suffixe=donnees.get('suffixe') or '',
                 use_regex=bool(donnees.get('regex')))
    if not (regle['prefixe'] or regle['rechercher'] or regle['suffixe']):
        raise base.ErreurOutil('rien à faire : préciser rechercher, prefixe '
                               'ou suffixe')
    services = dict((c, RenameService(**regle)) for c in champs)
    erreur = next((s.regex_error for s in services.values()
                   if s.regex_error), '')
    if erreur:
        raise base.ErreurOutil('regex invalide : {0}'.format(erreur))
    return services


@outil('renommer',
       'Renomme des feuilles (numéro et/ou nom), des vues ou des jeux de '
       'feuilles (boutons Renommer) : rechercher/remplacer, préfixe, '
       'suffixe, regex, jetons {n} {i} {date}. MODIFIE la maquette avec '
       'apercu=false ; par défaut rend un APERÇU sans rien écrire — le '
       'montrer à l\'architecte avant d\'appliquer. Les collisions de noms '
       'sont suffixées « * ».',
       proprietes={
           'cible': {'type': 'string', 'enum': list(CIBLES)},
           'ids': _IDS,
           'toutes': {'type': 'boolean',
                      'description': 'toute la cible, sans ids'},
           'champs': {'type': 'array',
                      'items': {'type': 'string', 'enum': ['numero', 'nom']},
                      'description': 'feuilles seulement — défaut : nom'},
           'rechercher': {'type': 'string'}, 'remplacer': {'type': 'string'},
           'prefixe': {'type': 'string'}, 'suffixe': {'type': 'string'},
           'regex': {'type': 'boolean'},
           'apercu': {'type': 'boolean',
                      'description': 'défaut true : rend le plan sans '
                                     'rien écrire'}},
       requis=('cible',), ecrit=True)
def renommer(doc, donnees=None):
    donnees = donnees or {}
    cible = donnees.get('cible')
    if cible not in CIBLES:
        raise base.ErreurOutil('cible inconnue : {0}'.format(cible))
    tout = {'feuilles': selection.all_sheets, 'vues': selection.all_views,
            'jeux': selection.all_sheet_collections}[cible]
    if donnees.get('ids'):
        elements = _elements(doc, donnees['ids'])
    elif donnees.get('toutes'):
        elements = tout(doc)
    else:
        raise base.ErreurOutil('préciser « ids » ou « toutes »')
    plan = planifier(jeux_a_renommer(cible, elements),
                     services_de_renommage(cible, donnees))
    lignes = [{'id': base.id_valeur(e.Id), 'champ': cle, 'ancien': ancien,
               'nouveau': nouveau}
              for (cle, e, _attr, ancien, nouveau) in plan]
    if donnees.get('apercu', True) or not plan:
        return {'apercu': True, 'changements': len(lignes),
                'plan': lignes[:100]}
    appliquer(doc, plan, 'Renommer ({0})'.format(cible))
    return {'renommes': len(lignes), 'plan': lignes[:100]}


# --- dupliquer -----------------------------------------------------------------

def _regle(donnees, cle):
    r = donnees.get(cle) or {}
    return (r.get('rechercher') or '', r.get('remplacer') or '',
            r.get('prefixe') or '', r.get('suffixe') or '')


def options_feuilles(donnees):
    """``DuplicationOptions`` d'après les arguments de l'outil."""
    inclure = donnees.get('inclure') or {}
    o = {}
    for cle, (cherche, remplace, prefixe, suffixe) in (
            ('view', _regle(donnees, 'vue')),
            ('number', _regle(donnees, 'numero')),
            ('name', _regle(donnees, 'nom'))):
        o.update({cle + '_find': cherche, cle + '_replace': remplace,
                  cle + '_prefix': prefixe, cle + '_suffix': suffixe})
    correspondance = {
        'vues': 'include_views', 'legendes': 'include_legends',
        'nomenclatures': 'include_schedules', 'images': 'include_images',
        'lignes': 'include_lines', 'textes': 'include_text',
        'nuages': 'include_clouds', 'dwg': 'include_dwgs',
        'symboles': 'include_symbols', 'cotes': 'include_dimensions'}
    for court, long_ in correspondance.items():
        if court in inclure:
            o[long_] = bool(inclure[court])
    mode = donnees.get('mode_vues') or 'duplicate'
    if mode not in MODES_VUE:
        raise base.ErreurOutil('mode_vues inconnu : {0}'.format(mode))
    return DuplicationOptions(view_duplicate_option=mode,
                              count=donnees.get('copies') or 1, **o)


@outil('dupliquer_feuilles',
       'Duplique des feuilles avec leur contenu (bouton Dupliquer feuilles) : '
       'vues, légendes, nomenclatures, lignes, textes, images…, puis '
       'renomme numéro, nom et vues des copies. MODIFIE la maquette '
       '(annulable). Un numéro déjà pris reçoit '
       '« (2) », « (3) »…',
       proprietes={
           'ids': _IDS,
           'copies': {'type': 'integer', 'minimum': 1},
           'mode_vues': {'type': 'string', 'enum': list(MODES_VUE)},
           'numero': _RENOMMAGE, 'nom': _RENOMMAGE, 'vue': _RENOMMAGE,
           'inclure': {'type': 'object', 'description':
                       'booléens : vues, legendes, nomenclatures, images, '
                       'lignes, textes, nuages, dwg, symboles, cotes'}},
       requis=('ids',), ecrit=True)
def dupliquer_feuilles(doc, donnees=None):
    donnees = donnees or {}
    feuilles = _elements(doc, donnees.get('ids'), DB.ViewSheet)
    if not feuilles:
        raise base.ErreurOutil('préciser les « ids » des feuilles')
    avant = set(f.Id for f in selection.all_sheets(doc))
    creees = DuplicationSheetsService(doc).duplicate(
        feuilles, options_feuilles(donnees))
    nouvelles = [f for f in selection.all_sheets(doc) if f.Id not in avant]
    return {'creees': creees,
            'feuilles': [{'id': base.id_valeur(f.Id), 'numero': f.SheetNumber,
                          'nom': f.Name} for f in nouvelles[:50]]}


@outil('dupliquer_vues',
       'Duplique des vues (bouton Dupliquer vues) : nombre de copies, mode '
       '(duplicate, with_detailing, as_dependent) et renommage des copies. '
       'MODIFIE la maquette (annulable). '
       'Nomenclatures et légendes prennent d\'office le mode qui leur va.',
       proprietes={
           'ids': _IDS,
           'copies': {'type': 'integer', 'minimum': 1},
           'mode': {'type': 'string', 'enum': list(MODES_VUE)},
           'rechercher': {'type': 'string'}, 'remplacer': {'type': 'string'},
           'prefixe': {'type': 'string'}, 'suffixe': {'type': 'string'},
           'regex': {'type': 'boolean'}},
       requis=('ids',), ecrit=True)
def dupliquer_vues(doc, donnees=None):
    donnees = donnees or {}
    vues = _elements(doc, donnees.get('ids'), DB.View)
    if not vues:
        raise base.ErreurOutil('préciser les « ids » des vues')
    mode = donnees.get('mode') or 'duplicate'
    if mode not in MODES_VUE:
        raise base.ErreurOutil('mode inconnu : {0}'.format(mode))
    with bundles.bouton(VUES):
        from services.ViewsDuplicationService import ViewsDuplicationService
        from services.ViewsDuplicationOptions import ViewsDuplicationOptions
        options = ViewsDuplicationOptions(
            view_duplicate_option=mode, count=donnees.get('copies') or 1,
            prefixe=donnees.get('prefixe') or '',
            rechercher=donnees.get('rechercher') or '',
            remplacer=donnees.get('remplacer') or '',
            suffixe=donnees.get('suffixe') or '',
            use_regex=bool(donnees.get('regex')))
        ids = ViewsDuplicationService(doc).duplicate(vues, options)
    return {'creees': [base.decrire(doc.GetElement(i)) for i in ids[:50]],
            'total': len(ids)}


# --- audit -------------------------------------------------------------------

def _id(brut):
    if brut is None:
        return None
    return base.id_valeur(brut) if hasattr(brut, 'Value') or \
        hasattr(brut, 'IntegerValue') else brut


def _constat(i):
    return {'nom': i.nom, 'gravite': i.gravite, 'id': _id(i.element_id),
            'emplacement': i.emplacement, 'message': i.message}


@outil('audit',
       'Audit de santé du modèle (bouton Audit) : score sur 100 et constats '
       'par thème — avertissements, purge, vues et feuilles, imports CAO, '
       'nommage. Lecture seule.',
       proprietes={'par_theme': {'type': 'integer', 'minimum': 0,
                                 'description': 'constats rendus par thème '
                                                '(défaut 10)'}})
def audit(doc, donnees=None):
    limite = int((donnees or {}).get('par_theme', 10))
    with bundles.bouton(AUDIT):
        from services.AuditRunner import AuditRunner
        resultat = AuditRunner().run(doc)
    return {
        'score': resultat.score,
        'pires': [_constat(i) for i in resultat.top_critiques],
        'themes': [{'cle': t.cle, 'libelle': t.libelle,
                    'disponible': t.disponible, 'message': t.message,
                    'compte': len(t.issues),
                    'constats': [_constat(i) for i in t.issues[:limite]]}
                   for t in resultat.themes]}


# --- export par lot ------------------------------------------------------------

def drapeaux(jeux):
    """Arguments → ``(nom, export, carnet, dwg, pdf)`` de l'orchestrateur."""
    sortie = []
    for j in jeux or []:
        if not isinstance(j, dict) or not j.get('nom'):
            raise base.ErreurOutil('chaque jeu : {nom, pdf, dwg, carnet}')
        pdf = bool(j.get('pdf', True))
        dwg = bool(j.get('dwg', False))
        if not (pdf or dwg):
            raise base.ErreurOutil('« {0} » : ni pdf ni dwg'.format(j['nom']))
        sortie.append((j['nom'], True, bool(j.get('carnet', False)), dwg, pdf))
    return sortie


@outil('export_lot',
       'DANGER — export par lot des JEUX de feuilles (bouton Export) avec les '
       'réglages du bouton : motifs de nommage, setups PDF/DWG, '
       'sous-dossiers. IRRÉVERSIBLE : écrit sur le disque. Jamais sans '
       'demande explicite. « profil » '
       'applique un profil d\'export et le garde comme réglage courant du '
       'bouton. Sans « jeux », rend les jeux et profils disponibles sans '
       'rien exporter.',
       proprietes={
           'jeux': {'type': 'array', 'items': {
               'type': 'object', 'properties': {
                   'nom': {'type': 'string'}, 'pdf': {'type': 'boolean'},
                   'dwg': {'type': 'boolean'},
                   'carnet': {'type': 'boolean',
                              'description': 'un PDF combiné pour le jeu'}},
               'required': ['nom']}},
           'destination': {'type': 'string',
                           'description': 'défaut : dossier du bouton'},
           'profil': {'type': 'string'},
           'ecraser': {'type': 'boolean',
                       'description': 'remplacer les fichiers existants ; '
                                      'sinon ils sont suffixés (1), (2)…'}},
       irreversible=True)
def export_lot(doc, donnees=None):
    donnees = donnees or {}
    config = UserConfig('batch_export')
    with bundles.bouton(EXPORT):
        from services.ProfileService import ProfileService
        profils = ProfileService(config=config)
        if not donnees.get('jeux'):
            return {'jeux': [j.Name for j in
                             selection.all_sheet_collections(doc)],
                    'profils': profils.list()}
        if donnees.get('profil'):
            if donnees['profil'] not in profils.list():
                raise base.ErreurOutil('profil inconnu : {0}'.format(
                    donnees['profil']))
            profils.apply(donnees['profil'])
        from services.ExportOrchestrator import ExportOrchestrator
        from services.formats.PdfExporterService import PdfExporterService
        from services.formats.DwgExporterService import DwgExporterService
        orch = ExportOrchestrator(config, pdf=PdfExporterService(config=config),
                                  dwg=DwgExporterService(config=config))
        erreur = orch.erreur_dependances()
        if erreur:
            raise base.ErreurOutil(erreur)
        # Jamais la boîte de dialogue pyRevit depuis une route : la réponse
        # est fixée d'avance par l'argument.
        politique = 'ecraser_tous' if donnees.get('ecraser') else 'renommer_tous'
        orch._demander_collision = lambda _chemin: politique
        journal = []
        fini = orch.run(doc, drapeaux(donnees['jeux']),
                        log_cb=lambda *a: journal.append(
                            ' '.join('{0}'.format(x) for x in a)),
                        destination=donnees.get('destination'))
    return {'termine': fini is not False, 'journal': journal[-60:]}
