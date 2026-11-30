# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os

try:
    from ui.base.RailWindow import RailWindow, Onglet
except Exception:
    from lib.ui.base.RailWindow import RailWindow, Onglet

_BOUTON = os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), '..', '..'))


class MainWindowView(RailWindow):
    """Fenêtre « Dupliquer les jeux de feuilles » : mêmes pages que
    « Dupliquer feuilles », la page Nommage y montre la ligne « Jeu »."""

    ONGLETS = (
        Onglet(u'selection', 'SelectionPage.xaml', 'SelectionVM',
               icone=u'IconSelection', tooltip=u'Sélection'),
        Onglet(u'params', 'DuplicationParamsPage.xaml', 'OptionsVM',
               icone=u'IconParametres', tooltip=u'Paramètres'),
        Onglet(u'options', 'DuplicationNommagePage.xaml', 'OptionsVM',
               icone=u'IconRenommer', tooltip=u'Nommage'),
    )
    SUIVANTS = (
        (u'selection', 'NextButton', u'params'),
        (u'params', 'NextToNommageButton', u'options'),
    )
    RUN = (u'options', 'RunButton')
    RADIOS = (u'params',
              ('RadioDuplicate', 'RadioDetailing', 'RadioDependent'),
              'OptionsVM', 'ViewDuplicateOption')

    def __init__(self, view_model, jeux_par_id):
        super(MainWindowView, self).__init__(_BOUTON, view_model, cible=jeux_par_id)
