# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os


def controle_webview(url, dossier_donnees):
    """Un contrôle WebView2 prêt à naviguer, ou une exception explicite.

    Les assemblies `Microsoft.Web.WebView2.*` sont livrées AVEC Revit 2026 et
    déjà chargées dans le process (Revit s'en sert pour son écran d'accueil),
    et le runtime Edge WebView2 est présent sur toute machine Windows 11 à
    jour. Rien à embarquer dans le dépôt, rien à installer.

    WebView2 est un contrôle à HWND : la fenêtre hôte ne doit PAS avoir
    `AllowsTransparency="True"`, sinon il ne s'affiche pas (airspace).

    `url` à ``None`` : l'appelant navigue lui-même une fois le cœur prêt.
    """
    import clr
    try:
        clr.AddReference('Microsoft.Web.WebView2.Wpf')
        clr.AddReference('Microsoft.Web.WebView2.Core')
    except Exception:
        # Résolution par nom refusée : on va chercher les DLL dans le dossier
        # d'installation de Revit, sans coder en dur le numéro de version.
        from System import AppDomain
        for nom in ('Microsoft.Web.WebView2.Wpf.dll',
                    'Microsoft.Web.WebView2.Core.dll'):
            clr.AddReferenceToFileAndPath(os.path.join(
                AppDomain.CurrentDomain.BaseDirectory, nom))
    from Microsoft.Web.WebView2.Wpf import (WebView2,
                                            CoreWebView2CreationProperties)
    from System import Uri

    proprietes = CoreWebView2CreationProperties()
    # Sans dossier explicite, WebView2 écrit à côté de Revit.exe — dossier
    # non inscriptible pour un utilisateur standard, et l'initialisation
    # échoue alors sans message.
    proprietes.UserDataFolder = dossier_donnees
    vue = WebView2()
    vue.CreationProperties = proprietes
    vue.CoreWebView2InitializationCompleted += _liens_externes
    if url:
        vue.Source = Uri(url)
    return vue


def chemins_joints(objets):
    """Les chemins absolus des fichiers glissés sur la page, DANS L'ORDRE.

    `objets` : `args.AdditionalObjects` d'un `WebMessageReceived` — des
    `CoreWebView2File`, dont seul `.Path` nous intéresse. Un objet sans
    chemin rend `''` plutôt que de disparaître : la page apparie par rang.
    """
    return [getattr(o, 'Path', None) or '' for o in (objets if objets is not None else [])]


def _liens_externes(vue, args):
    """`target="_blank"` : le navigateur par défaut, pas une popup Edge."""
    if not args.IsSuccess:
        return

    def nouvelle_fenetre(sender, demande):
        demande.Handled = True
        if demande.Uri.startswith(('https://', 'http://')):
            from System.Diagnostics import Process, ProcessStartInfo
            info = ProcessStartInfo(demande.Uri)
            info.UseShellExecute = True   # .NET 8 : sinon pas d'URL
            Process.Start(info)

    vue.CoreWebView2.NewWindowRequested += nouvelle_fenetre
