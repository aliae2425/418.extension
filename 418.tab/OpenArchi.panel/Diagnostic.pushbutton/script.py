# -*- coding: utf-8 -*-
"""Diagnostic de plateforme Revit 2027 — étape 0 du harnais OpenArchi.

JETABLE : à supprimer une fois O1 validé. Chaque vérification tourne seule ;
une qui échoue n'arrête pas les autres. Chacune rend « OK », « ÉCHEC » ou
« IGNORÉ » dans la fenêtre de sortie pyRevit ET dans data/418.log.

Deux temps, imposés par Revit :
- pendant la commande : serveur de routes (a), DPAPI (f), hmac (g),
  comportement des murs (h) et lien DWG (i) ;
- APRÈS la commande, dans une fenêtre non modale : route de test (b) et
  WebView2 (c, d, e). Voir `Banc` pour la raison.
"""
from __future__ import unicode_literals
import math
import os
import tempfile
import threading
from xml.sax.saxutils import escape

__title__ = 'Diagnostic'
__doc__ = ('Vérifie la plateforme du harnais OpenArchi sur Revit 2027 : '
           'routes pyRevit, WebView2, DPAPI, et deux comportements Revit '
           '(retournement de mur, lien DWG). Outil jetable.')
__version__ = '0.1.0'
__min_revit_ver__ = 2027
# Le moteur doit survivre à la commande : la route de test et les évènements
# de la fenêtre non modale rappellent du code Python après la fin du script.
__persistentengine__ = True

try:                                   # CPython 3
    from urllib.request import urlopen
except ImportError:                    # IronPython 2.7
    from urllib2 import urlopen

from pyrevit import DB, HOST_APP, forms, revit, routes, script

try:
    from core.AppPaths import AppPaths
    from core.journal import journal
    from core import routes418
except Exception:
    from lib.core.AppPaths import AppPaths
    from lib.core.journal import journal
    from lib.core import routes418

try:
    from ui.helpers.webview import controle_webview
except Exception:
    from lib.ui.helpers.webview import controle_webview

_log = journal('diagnostic')
_sortie = script.get_output()

MM = 304.8                             # pieds → mm
TOLERANCE = 1.0                        # mm
DOSSIER_DWG = r'C:\01_TestAI'
API_DIAG = 'openarchi-diag'
HOTE = 'diag.418.local'
ENTETE = 'X-Diag-418'
DELAI_PING = 10                        # s
DELAI_BANC = 20                        # s


class Ignore(Exception):
    """La vérification n'a pas pu être tentée (choix de l'utilisateur)."""


def rapporter(statut, nom, detail=''):
    ligne = '{0} — {1}'.format(statut, nom)
    if detail:
        ligne += ' : {0}'.format(detail)
    (_log.error if statut == 'ÉCHEC' else _log.info)(ligne)
    try:
        _sortie.print_html('<div>{0}</div>'.format(escape(ligne)))
    except Exception:
        _log.exception('sortie pyRevit')


def verifier(nom, fonction):
    try:
        rapporter('OK', nom, fonction() or '')
    except Ignore as e:
        rapporter('IGNORÉ', nom, '{0}'.format(e))
    except Exception as e:
        rapporter('ÉCHEC', nom, '{0}'.format(e))


# --- a, f, g : sans maquette ------------------------------------------------

def _serveur():
    actif = routes418.serveur()
    if actif is None:
        raise RuntimeError(routes418.ABSENT)
    return 'port {0} — {1}'.format(actif.port, routes418.base())


def _dpapi():
    import clr
    try:
        clr.AddReference('System.Security.Cryptography.ProtectedData')
    except Exception:
        clr.AddReference('System.Security')
    from System.Security.Cryptography import (ProtectedData,
                                              DataProtectionScope)
    from System.Text import Encoding
    texte = 'clé de test — 418'
    chiffre = ProtectedData.Protect(Encoding.UTF8.GetBytes(texte), None,
                                    DataProtectionScope.CurrentUser)
    rendu = Encoding.UTF8.GetString(ProtectedData.Unprotect(
        chiffre, None, DataProtectionScope.CurrentUser))
    if rendu != texte:
        raise RuntimeError('texte restitué différent : {0!r}'.format(rendu))
    return '{0} octets chiffrés'.format(len(chiffre))


def _hmac():
    import hmac
    import sys
    moteur = sys.version.split()[0]
    if not hasattr(hmac, 'compare_digest'):
        raise RuntimeError('absent sous {0} — prévoir un repli'.format(moteur))
    return 'présent sous {0}'.format(moteur)


# --- h, i : sur une maquette jetable ----------------------------------------

def _doc_jetable():
    """(doc, jetable) : un projet neuf, sinon le document actif sur accord."""
    app = HOST_APP.app
    try:
        gabarit = app.DefaultProjectTemplate
        if gabarit and os.path.isfile(gabarit):
            return app.NewProjectDocument(gabarit), True
        return app.NewProjectDocument(DB.UnitSystem.Metric), True
    except Exception as e:
        _log.exception('projet neuf impossible')
        if revit.doc is not None and forms.alert(
                'Projet neuf impossible ({0}).\n\nFaire les essais sur le '
                'document actif ? Tout est annulé à la fin (groupe de '
                'transactions annulé).'.format(e), yes=True, no=True):
            return revit.doc, False
    return None, False


def _niveau(doc):
    niveau = DB.FilteredElementCollector(doc).OfClass(DB.Level).FirstElement()
    return niveau or DB.Level.Create(doc, 0.0)


def _mesure(doc, mur):
    """(corps, ligne de référence) en Y, mm. Le mur court selon X."""
    doc.Regenerate()
    bb = mur.get_BoundingBox(None)
    return ((bb.Min.Y + bb.Max.Y) / 2 * MM,
            mur.Location.Curve.GetEndPoint(0).Y * MM)


def _murs(doc, reglage_avant):
    """Retournement et ligne de référence, dans un ordre ou dans l'autre.

    Attendu (§ 3.8) : régler la ligne de référence ne déplace jamais le
    corps ; un Flip le déplace d'une épaisseur s'il est fait APRÈS le
    réglage (il pivote autour de la face intérieure), pas avant (autour de
    l'axe, le corps est symétrique).
    """
    def retourner(mur):
        mur.Flip()

    def regler(mur):
        mur.get_Parameter(DB.BuiltInParameter.WALL_KEY_REF_PARAM).Set(
            int(DB.WallLocationLine.FinishFaceInterior))

    y = 10000 / MM if reglage_avant else 0.0   # deux murs loin l'un de l'autre
    t = DB.Transaction(doc, 'Diagnostic — murs')
    t.Start()
    try:
        mur = DB.Wall.Create(doc, DB.Line.CreateBound(
            DB.XYZ(0, y, 0), DB.XYZ(5000 / MM, y, 0)), _niveau(doc).Id, False)
        depart = mur.get_Parameter(
            DB.BuiltInParameter.WALL_KEY_REF_PARAM).AsInteger()
        mesures = [_mesure(doc, mur)]
        for geste in ((regler, retourner) if reglage_avant
                      else (retourner, regler)):
            geste(mur)
            mesures.append(_mesure(doc, mur))
        epaisseur = mur.Width * MM
    finally:
        t.RollBack()
    corps = [m[0] - mesures[0][0] for m in mesures[1:]]
    axe = [m[1] - mesures[0][1] for m in mesures[1:]]
    detail = ('épaisseur {0:.1f} mm, ligne de départ {1} ; corps {2:+.1f} '
              'puis {3:+.1f} mm ; référence {4:+.1f} puis {5:+.1f} mm').format(
        epaisseur, depart, corps[0], corps[1], axe[0], axe[1])
    attendu_2 = epaisseur if reglage_avant else 0.0
    if abs(corps[0]) > TOLERANCE or abs(abs(corps[1]) - attendu_2) > TOLERANCE:
        raise RuntimeError('inattendu — ' + detail)
    return detail


def _vue_plan(doc):
    for vue in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan):
        if not vue.IsTemplate:
            return vue
    type_plan = [v for v in DB.FilteredElementCollector(doc)
                 .OfClass(DB.ViewFamilyType)
                 if v.ViewFamily == DB.ViewFamily.FloorPlan][0]
    return DB.ViewPlan.Create(doc, type_plan.Id, _niveau(doc).Id)


def _dwg(doc):
    chemin = forms.pick_file(file_ext='dwg', init_dir=DOSSIER_DWG)
    if not chemin:
        raise Ignore('aucun DWG choisi')
    options = DB.DWGImportOptions()
    options.Placement = DB.ImportPlacement.Centered
    t = DB.Transaction(doc, 'Diagnostic — lien DWG')
    t.Start()
    try:
        # Paramètre `out` : IronPython rend (bool, ElementId).
        resultat = doc.Link(chemin, options, _vue_plan(doc))
        t.Commit()
    except Exception:
        t.RollBack()
        raise
    lien = resultat[-1] if isinstance(resultat, tuple) else resultat
    try:
        doc.AcquireCoordinates(lien)
    except Exception:
        # ponytail: on ne sait pas encore s'il veut une transaction ouverte ;
        # l'essai sans, puis avec, le dira dans le journal.
        _log.exception('AcquireCoordinates hors transaction')
        t = DB.Transaction(doc, 'Diagnostic — coordonnées')
        t.Start()
        doc.AcquireCoordinates(lien)
        t.Commit()

    def repere(tr):
        return '({0:.0f}, {1:.0f}, {2:.0f}) mm, {3:.3f}°'.format(
            tr.Origin.X * MM, tr.Origin.Y * MM, tr.Origin.Z * MM,
            math.degrees(math.atan2(tr.BasisX.Y, tr.BasisX.X)))

    return 'repère partagé {0} ; lien {1}'.format(
        repere(doc.ActiveProjectLocation.GetTotalTransform()),
        repere(doc.GetElement(lien).GetTotalTransform()))


def comportement_revit():
    noms = ('h1 — Flip puis FinishFaceInterior : le corps ne bouge pas',
            'h2 — FinishFaceInterior puis Flip : le corps bouge d\'une épaisseur',
            'i — lien DWG Centered puis AcquireCoordinates')
    doc, jetable = _doc_jetable()
    if doc is None:
        for nom in noms:
            rapporter('IGNORÉ', nom, 'aucune maquette jetable')
        return
    groupe = DB.TransactionGroup(doc, 'Diagnostic OpenArchi')
    groupe.Start()
    try:
        verifier(noms[0], lambda: _murs(doc, False))
        verifier(noms[1], lambda: _murs(doc, True))
        verifier(noms[2], lambda: _dwg(doc))
    finally:
        groupe.RollBack()              # TOUJOURS : rien ne doit rester
        if jetable:
            doc.Close(False)


# --- b, c, d, e : après la commande -----------------------------------------

PAGE = '''<!doctype html><meta charset="utf-8"><body>Diagnostic 418<script>
const w = window.chrome.webview;
w.addEventListener('message', e => {
  if (e.data === 'ping-hote') w.postMessage('ack:' + e.data);
});
w.postMessage('prete:' + location.origin);
fetch('/echo', {headers: {'%s': 'sentinelle'}})
  .then(r => r.text().then(t => w.postMessage('entete:' + r.status + ':' + t)))
  .catch(e => w.postMessage('entete:erreur:' + e));
</script>''' % ENTETE


class Banc(object):
    """Fenêtre NON modale, et ping depuis un fil de fond.

    Une route pyRevit s'exécute par ExternalEvent, donc seulement quand
    Revit est oisif — c'est-à-dire APRÈS la fin de cette commande. L'appeler
    d'ici en synchrone, même depuis un fil de fond qu'on attendrait,
    interbloque jusqu'au délai : la commande attend la route, qui attend la
    fin de la commande. D'où un banc qui vit après le script, et qui ferme
    seul quand tout a répondu ou au bout de DELAI_BANC.

    WebView2 : `EnsureCoreWebView2Async` n'aboutit pas tant que le contrôle
    est invisible — la fenêtre est montrée AVANT. La Task est jetée, jamais
    attendue (`.Result` sur le fil d'interface interbloque).
    """
    NOMS = {
        'b': 'b — route GET /{0}/ping/ répond'.format(API_DIAG),
        'c': 'c — WebView2 sert un fichier local sur https://{0}/'.format(HOTE),
        'd': 'd — postMessage aller-retour (page → hôte → page → hôte)',
        # Ce qui est vérifié : le gestionnaire voit la sentinelle sur une
        # requête de la page, Contains/GetHeader/SetHeader fonctionnent, et
        # la requête porte la nouvelle valeur après remplacement. L'hôte
        # répond lui-même à /echo : ce qui part réellement sur le réseau
        # n'est PAS observé.
        'e': 'e — WebResourceRequested remplace l\'en-tête {0}'.format(ENTETE),
    }

    def __init__(self):
        self.attendus = set(self.NOMS)
        self.coeur = None
        self.fenetre = None

    def rapporter(self, cle, erreur=None):
        if cle not in self.attendus:
            return
        self.attendus.discard(cle)
        rapporter('ÉCHEC' if erreur else 'OK', self.NOMS[cle], erreur or '')
        if not self.attendus and self.fenetre is not None:
            self.fenetre.Close()

    def ouvrir(self):
        from System import Action, TimeSpan
        from System.Windows import Window
        from System.Windows.Threading import DispatcherTimer
        self.fenetre = Window()
        self.fenetre.Title = '418 · Diagnostic WebView2'
        self.fenetre.Width, self.fenetre.Height = 420, 240
        self.fenetre.Closed += self._sur_fermeture
        self.fenetre.Show()
        self._action = Action

        try:
            self._route()
            fil = threading.Thread(target=self._ping)
            fil.daemon = True
            fil.start()
        except Exception as e:
            self.rapporter('b', '{0}'.format(e))

        try:
            vue = controle_webview(
                None, os.path.join(AppPaths().data_dir(), 'webview2'))
            self.vue = vue
            self.fenetre.Content = vue
            vue.CoreWebView2InitializationCompleted += self._sur_init
            vue.EnsureCoreWebView2Async()
        except Exception as e:
            for cle in 'cde':
                self.rapporter(cle, '{0}'.format(e))

        self.minuterie = DispatcherTimer()
        self.minuterie.Interval = TimeSpan.FromSeconds(DELAI_BANC)
        self.minuterie.Tick += lambda s, a: self.fenetre and self.fenetre.Close()
        self.minuterie.Start()

    def _route(self):
        api = routes.API(API_DIAG)

        @api.route('/ping/', methods=['GET'])
        def ping():                    # noqa: N802
            return routes.make_response(data={'pong': True})

    def _ping(self):
        """Fil de fond. Ne touche à aucun objet WPF : marshale le résultat."""
        erreur = None
        try:
            racine = routes418.base()
            if not racine:
                raise RuntimeError(routes418.ABSENT)
            corps = urlopen('{0}/{1}/ping/'.format(racine, API_DIAG),
                            timeout=DELAI_PING).read().decode('utf-8')
            if 'pong' not in corps:
                erreur = 'réponse inattendue : {0}'.format(corps[:200])
        except Exception as e:
            erreur = '{0}'.format(e)
        try:
            self.fenetre.Dispatcher.BeginInvoke(
                self._action(lambda: self.rapporter('b', erreur)))
        except Exception:
            _log.exception('retour du ping')

    def _sur_init(self, sender, args):
        try:
            if not args.IsSuccess:
                raise RuntimeError('{0}'.format(args.InitializationException))
            from Microsoft.Web.WebView2.Core import (
                CoreWebView2HostResourceAccessKind,
                CoreWebView2WebResourceContext)
            dossier = tempfile.mkdtemp(prefix='418-diag-')
            with open(os.path.join(dossier, 'diag.html'), 'wb') as f:
                f.write(PAGE.encode('utf-8'))
            coeur = self.vue.CoreWebView2
            self.coeur = coeur
            coeur.SetVirtualHostNameToFolderMapping(
                HOTE, dossier, CoreWebView2HostResourceAccessKind.Allow)
            coeur.AddWebResourceRequestedFilter(
                'https://{0}/echo*'.format(HOTE),
                CoreWebView2WebResourceContext.All)
            coeur.WebResourceRequested += self._sur_requete
            coeur.WebMessageReceived += self._sur_message
            coeur.Navigate('https://{0}/diag.html'.format(HOTE))
        except Exception as e:
            _log.exception('init WebView2')
            for cle in 'cde':
                self.rapporter(cle, '{0}'.format(e))

    def _sur_requete(self, sender, args):
        """Fil d'interface. Ne lève JAMAIS."""
        try:
            entetes = args.Request.Headers
            # `Contains` AVANT `GetHeader` : ce dernier lève sur un absent
            # (piège déjà payé dans harnais/signature.py).
            if not entetes.Contains(ENTETE):
                vu = '(en-tête absent)'
            elif entetes.GetHeader(ENTETE) != 'sentinelle':
                vu = '(pas de sentinelle : {0})'.format(
                    entetes.GetHeader(ENTETE))
            else:
                entetes.SetHeader(ENTETE, 'remplacee')
                vu = entetes.GetHeader(ENTETE)
            from System.IO import MemoryStream
            from System.Text import Encoding
            args.Response = self.coeur.Environment.CreateWebResourceResponse(
                MemoryStream(Encoding.UTF8.GetBytes(vu)), 200, 'OK',
                'Content-Type: text/plain; charset=utf-8')
        except Exception:
            _log.exception('interception de /echo')

    def _sur_message(self, sender, args):
        """Fil d'interface. Ne lève JAMAIS."""
        try:
            texte = args.TryGetWebMessageAsString() or ''
            if texte.startswith('prete:'):
                origine = texte[len('prete:'):]
                self.rapporter('c', None if origine == 'https://' + HOTE
                               else 'origine {0}'.format(origine))
                self.coeur.PostWebMessageAsString('ping-hote')
            elif texte == 'ack:ping-hote':
                self.rapporter('d')
            elif texte.startswith('entete:'):
                recu = texte[len('entete:'):]
                self.rapporter('e', None if recu == '200:remplacee'
                               else 'la page a reçu « {0} »'.format(recu))
        except Exception:
            _log.exception('message de la page')

    def _sur_fermeture(self, sender, args):
        self.fenetre = None            # plus de Close() : elle l'est déjà
        try:
            self.minuterie.Stop()
        except Exception:
            pass
        for cle in sorted(self.attendus):
            self.rapporter(cle, 'pas de réponse avant fermeture '
                                '({0} s max)'.format(DELAI_BANC))
        try:
            self.vue.Dispose()
        except Exception:
            pass
        rapporter('FIN', 'diagnostic terminé', 'détail dans data/418.log')


if __name__ == '__main__':
    _sortie.print_md('## Diagnostic OpenArchi')
    verifier('a — serveur de routes pyRevit et port', _serveur)
    verifier('f — DPAPI Protect / Unprotect (CurrentUser)', _dpapi)
    verifier('g — hmac.compare_digest', _hmac)
    try:
        comportement_revit()
    except Exception as e:
        rapporter('ÉCHEC', 'h / i — maquette jetable', '{0}'.format(e))
    try:
        Banc().ouvrir()
    except Exception as e:
        rapporter('ÉCHEC', 'b–e — fenêtre de diagnostic', '{0}'.format(e))
