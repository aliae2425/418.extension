# -*- coding: utf-8 -*-
# Exclusions d'export : types de texte, styles de ligne, types de zone de
# remplissage (pochage) et types de cote à NE PAS faire apparaître dans le
# PDF / DWG.
#
# Revit n'offre aucune option d'export pour ça. Méthode : dans un
# TransactionGroup, masquer les éléments visés (`View.HideElements`) sur la
# feuille et sur chaque vue posée dessus, exporter, puis RollBack du groupe.
# Le modèle revient exactement à son état d'avant.

from __future__ import unicode_literals

import contextlib

try:
    from Autodesk.Revit import DB  # type: ignore
except Exception:
    DB = None  # type: ignore

# (genre, clé UserConfig, libellé). Le genre sert de clé partout ailleurs.
GENRES = (
    ('textes', 'exclure_textes', u'Types de texte'),
    ('lignes', 'exclure_lignes', u'Styles de ligne'),
    ('pochages', 'exclure_pochages', u'Zones de remplissage'),
    ('cotes', 'exclure_cotes', u'Types de cote'),
)

# `;` est interdit dans les noms Revit : séparateur sûr.
_SEP = u';'


def decoder(valeur):
    """'a;b' -> {'a', 'b'} (vides ignorés)."""
    return set(n.strip() for n in (valeur or u'').split(_SEP) if n.strip())


def encoder(noms):
    return _SEP.join(sorted(noms, key=lambda n: n.lower()))


# Bouton « Avec annotations » du pied de fenêtre : '1' = ignorer les
# exclusions pour cet export (tout s'imprime).
CLE_AVEC_ANNOTATIONS = 'export_avec_annotations'


def lire_config(cfg):
    """{genre: set(noms)} depuis la UserConfig `batch_export` ; tout vide
    si « Avec annotations » est activé."""
    out = {}
    try:
        avec = cfg is not None and cfg.get(CLE_AVEC_ANNOTATIONS, u'0') == u'1'
    except Exception:
        avec = False
    for genre, cle, _ in GENRES:
        try:
            out[genre] = decoder(cfg.get(cle, u'') if cfg is not None else u'')
        except Exception:
            out[genre] = set()
        if avec:
            out[genre] = set()
    return out


def cibles(paires, exclus):
    """Ids des `(id, genre, nom)` dont le nom est exclu pour ce genre."""
    return [eid for eid, genre, nom in paires
            if nom and nom in exclus.get(genre, ())]


def _nom(elem):
    """Nom d'un élément ; `Element.Name` est capricieux sous IronPython
    sur les ElementType, d'où le repli."""
    try:
        return elem.Name
    except Exception:
        try:
            return DB.Element.Name.GetValue(elem)
        except Exception:
            return u''


def noms_disponibles(doc, genre):
    """Noms triés proposés dans l'onglet Paramètres. [] hors Revit."""
    if DB is None or doc is None:
        return []
    noms = set()
    try:
        if genre == 'textes':
            for t in DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType):
                noms.add(_nom(t))
        elif genre == 'pochages':
            for t in DB.FilteredElementCollector(doc).OfClass(DB.FilledRegionType):
                noms.add(_nom(t))
        elif genre == 'cotes':
            for t in DB.FilteredElementCollector(doc).OfClass(DB.DimensionType):
                noms.add(_nom(t))
        elif genre == 'lignes':
            cat = doc.Settings.Categories.get_Item(DB.BuiltInCategory.OST_Lines)
            for sc in cat.SubCategories:
                noms.add(sc.Name)
    except Exception:
        pass
    noms.discard(u'')
    return sorted(noms, key=lambda n: n.lower())


def _paires_de_la_vue(doc, vue):
    """(id, genre, nom) des éléments masquables visibles dans `vue`."""
    out = []

    def _type(e):
        return _nom(doc.GetElement(e.GetTypeId()))

    for cls, genre, nom_de in (
            (DB.TextNote, 'textes', _type),
            (DB.FilledRegion, 'pochages', _type),
            (DB.Dimension, 'cotes', _type),  # cotes linéaires, angulaires, altimétriques…
            (DB.CurveElement, 'lignes',
             lambda e: _nom(e.LineStyle) if e.LineStyle is not None else u'')):
        try:
            for e in DB.FilteredElementCollector(doc, vue.Id).OfClass(cls):
                try:
                    out.append((e.Id, genre, nom_de(e)))
                except Exception:
                    pass
        except Exception:
            pass
    return out


def _vues(doc, feuilles):
    """Les feuilles et toutes leurs vues posées, sans doublon."""
    vues, vus = [], set()
    for f in feuilles:
        cands = [f]
        try:
            cands += [doc.GetElement(i) for i in f.GetAllPlacedViews()]
        except Exception:
            pass
        for v in cands:
            if v is None:
                continue
            k = v.Id.IntegerValue if hasattr(v.Id, 'IntegerValue') else v.Id
            if k not in vus:
                vus.add(k)
                vues.append(v)
    return vues


@contextlib.contextmanager
def masque(doc, feuilles, exclus, log_cb=None):
    """Masque les éléments exclus le temps du bloc `with`, puis annule tout.

    Sans exclusion (ou hors Revit) : ne fait rien. Une erreur de masquage
    est journalisée et l'export a lieu quand même, non masqué."""
    if DB is None or doc is None or not any(exclus.values()):
        yield
        return
    from System.Collections.Generic import List as Clist  # type: ignore
    groupe = DB.TransactionGroup(doc, u'Export : masquage temporaire')
    groupe.Start()
    try:
        t = DB.Transaction(doc, u'Masquer les éléments exclus')
        t.Start()
        n = 0
        try:
            for vue in _vues(doc, feuilles):
                ids = [i for i in cibles(_paires_de_la_vue(doc, vue), exclus)
                       if doc.GetElement(i).CanBeHidden(vue)]
                if ids:
                    vue.HideElements(Clist[DB.ElementId](ids))
                    n += len(ids)
            t.Commit()
            if log_cb and n:
                log_cb(u'Exclusions : {} élément(s) masqué(s) pour l\'export.'.format(n))
        except Exception as exc:
            if t.HasStarted() and not t.HasEnded():
                t.RollBack()
            if log_cb:
                log_cb(u'Exclusions non appliquées : {}'.format(exc))
        yield
    finally:
        groupe.RollBack()
