# -*- coding: utf-8 -*-
"""Script de démarrage de l'extension 418 (exécuté par pyRevit au lancement).

Deux rôles :

- enregistrer les panneaux ancrables — l'API Revit n'accepte
  ``RegisterDockablePane`` que pendant OnStartup, impossible de le faire
  paresseusement depuis un bouton ;
- démarrer le serveur MCP vendorisé (``vendor/mcp-server-for-revit``).

Les deux appartiennent au harnais, qui est en bêta. Or `is_beta` ne couvre que
la construction du ruban : pyRevit exécute ce script quoi qu'il arrive. D'où la
garde explicite sur `load_beta` ci-dessous — sans elle, « Load Beta Tools »
décoché laisserait quand même tourner le serveur MCP.

Hors bêta : la fenêtre « Nouveautés », une fois par version.
"""
from __future__ import unicode_literals
import os
import sys

from pyrevit.userconfig import user_config

# pyRevit met déjà 418.extension/lib sur sys.path pour les scripts de bouton ;
# on le garantit ici, le contexte de démarrage n'offrant pas la même certitude.
_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib')
if _LIB not in sys.path:
    sys.path.append(_LIB)


# --- Nouveautés, une fois par version ---------------------------------------
# Rien ne doit casser le démarrage pour ça : toute erreur est journalisée
# (un print se perd ici) puis avalée. On attend le premier Idling — Revit a
# alors fini de démarrer et sa fenêtre principale existe. Un « Reload » rejoue
# ce bloc sans effet : la version est déjà marquée vue.
def _nouveautes_au_premier_idling():
    from pyrevit import HOST_APP
    from core.journal import journal
    from core.UserConfig import UserConfig
    from core import nouveautes

    log = journal('nouveautes')
    uiapp = HOST_APP.uiapp
    if uiapp is None:
        log.warning('pas de UIApplication au démarrage : fenêtre non affichée')
        return

    def _sur_idling(sender, args):
        try:
            uiapp.Idling -= _sur_idling
            version = nouveautes.lire_version()
            cfg = UserConfig(nouveautes.NAMESPACE)
            if not nouveautes.a_afficher(version, cfg):
                return
            # Marquée AVANT d'ouvrir : un plantage de la fenêtre ne doit pas
            # la faire revenir à chaque lancement.
            nouveautes.marquer_vue(version, cfg)
            from ui.Nouveautes import Nouveautes
            Nouveautes(version).ouvrir()
        except Exception:
            log.exception('fenêtre Nouveautés')

    uiapp.Idling += _sur_idling


try:
    _nouveautes_au_premier_idling()
except Exception:
    try:
        from core.journal import journal
        journal('nouveautes').exception('abonnement Idling')
    except Exception:
        pass

# Clé absente tant que « Load Beta Tools » n'a jamais été coché : l'accès par
# attribut lève alors et fait échouer tout le démarrage de l'extension.
if user_config.core.get_option('load_beta', default_value=False):
    from pyrevit import forms

    from ui.OpenArchiPanel import OpenArchiPanel

    if not forms.is_registered_dockable_panel(OpenArchiPanel):
        try:
            forms.register_dockable_panel(OpenArchiPanel, default_visible=False)
        except Exception as e:
            # Un « Reload » pyRevit rejoue ce script hors OnStartup : Revit
            # refuse alors l'enregistrement. Un redémarrage de Revit suffit.
            print('OpenArchi: enregistrement du panneau impossible '
                  '(redémarrez Revit): {}'.format(e))

    # --- Serveur MCP (upstream vendorisé, NE JAMAIS éditer vendor/) ---------
    # Le dossier porte un tiret : non importable en package, d'où le sys.path.
    # On exécute leur startup.py tel quel plutôt que de recopier leur liste de
    # routes — un `git subtree pull` ne doit rien casser ici.
    _MCP = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'vendor', 'mcp-server-for-revit')
    if _MCP not in sys.path:
        sys.path.append(_MCP)

    try:
        with open(os.path.join(_MCP, 'startup.py')) as _f:
            exec(_f.read(), {'__name__': 'revit_mcp_startup'})
    except Exception as e:
        print('418: serveur MCP non démarré: {}'.format(e))

    # --- Routes propres à 418 ----------------------------------------------
    # Ce qui manque au serveur vendorisé s'ajoute sous notre propre API, jamais
    # dans vendor/ (miroir git subtree : toute édition part en conflit au
    # prochain pull). Enregistrer une route ne fait qu'inscrire une fonction
    # dans le routeur global — aucune socket, aucun fil, aucun WPF.
    try:
        from core.api418 import enregistrer as _enregistrer_418
        if _enregistrer_418() is not None:
            print('418: routes /418/ enregistrées')
    except Exception as e:
        print('418: routes propres non enregistrées: {}'.format(e))

# 418 ne DÉMARRE aucun serveur : le chat se branche sur celui de pyRevit
# (port découvert, cf. lib/core/routes418.py). L'essai d'en lancer un a coûté
# deux plantages de Revit. Ne rien relancer ici sans relire ce module.
