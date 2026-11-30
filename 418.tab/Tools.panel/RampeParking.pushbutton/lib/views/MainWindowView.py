# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os

try:
    from ui.base.BaseWindow import BaseWindow
except Exception:
    from lib.ui.base.BaseWindow import BaseWindow

try:
    from ui.helpers.webview import controle_webview
except Exception:
    from lib.ui.helpers.webview import controle_webview

_XAML = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'GUI', 'Views', 'MainWindow.xaml')


class MainWindowView(BaseWindow):
    """Fenêtre à deux colonnes : contraintes lues à gauche, calculateur web
    embarqué à droite.

    Pas de rail : l'outil n'a qu'un écran. `RailWindow` demanderait des
    onglets qui n'existent pas.
    """

    def __init__(self, view_model, dossier_donnees):
        super(MainWindowView, self).__init__(_XAML, view_model)
        self._dossier_donnees = dossier_donnees
        self._navigateur = None

    def _load(self):
        super(MainWindowView, self)._load()
        if self._window is None:
            return
        self._monte_navigateur()
        self._cable('EnvoyerButton', self._envoyer)
        self._cable('NavigateurButton', self._ouvrir_navigateur)

    def _cable(self, nom, callback):
        bouton = self._window.FindName(nom)
        if bouton is not None:
            bouton.Click += lambda sender, args: callback()

    def _monte_navigateur(self):
        hote = self._window.FindName('WebHost')
        if hote is None:
            return
        try:
            self._navigateur = controle_webview(self._vm.UrlToolbox,
                                                self._dossier_donnees)
            hote.Child = self._navigateur
        except Exception as erreur:
            message = self._window.FindName('WebHostMessage')
            if message is not None:
                message.Text = (
                    u'Calculateur non affichable ici : {}\n\n'
                    u'Utilisez « Ouvrir dans le navigateur ».'.format(erreur))

    def _envoyer(self):
        """Rejoue l'URL avec les valeurs courantes.

        On ne navigue pas à chaque frappe : chaque navigation recharge la page
        et ferait perdre les tronçons que l'utilisateur vient d'y ajuster.
        """
        if self._navigateur is None:
            self._ouvrir_navigateur()
            return
        from System import Uri
        self._navigateur.Source = Uri(self._vm.UrlToolbox)

    def _ouvrir_navigateur(self):
        os.startfile(self._vm.UrlToolbox)
