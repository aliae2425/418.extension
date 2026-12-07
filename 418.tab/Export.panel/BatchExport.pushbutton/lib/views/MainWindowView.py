# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os

try:
    from ui.base.BaseWindow import BaseWindow
except Exception:
    BaseWindow = object

# Modale d'édition de la convention de nommage (feuilles/carnets). Double
# forme d'import (régime pyRevit vs régime tests standalone), cf. convention
# du projet (voir MainViewModel.py).
try:
    from viewmodels.NamingEditorViewModel import NamingEditorViewModel
except Exception:
    try:
        from lib.viewmodels.NamingEditorViewModel import NamingEditorViewModel
    except Exception:
        NamingEditorViewModel = None  # type: ignore

try:
    from views.NamingEditorView import NamingEditorView
except Exception:
    try:
        from lib.views.NamingEditorView import NamingEditorView
    except Exception:
        NamingEditorView = None  # type: ignore

try:
    from views.ExportDoneView import ExportDoneView
except Exception:
    try:
        from lib.views.ExportDoneView import ExportDoneView
    except Exception:
        ExportDoneView = None  # type: ignore

try:
    from views.ProfilNameView import ProfilNameView
except Exception:
    try:
        from lib.views.ProfilNameView import ProfilNameView
    except Exception:
        ProfilNameView = None  # type: ignore

try:
    from viewmodels.OrdreImpressionViewModel import OrdreImpressionViewModel
except Exception:
    try:
        from lib.viewmodels.OrdreImpressionViewModel import OrdreImpressionViewModel
    except Exception:
        OrdreImpressionViewModel = None  # type: ignore

try:
    from views.OrdreImpressionView import OrdreImpressionView
except Exception:
    try:
        from lib.views.OrdreImpressionView import OrdreImpressionView
    except Exception:
        OrdreImpressionView = None  # type: ignore

try:
    from services.ProfileService import NOM_DEFAUT
except Exception:
    try:
        from lib.services.ProfileService import NOM_DEFAUT
    except Exception:
        NOM_DEFAUT = u'Défaut'


def _xaml_path():
    here = os.path.dirname(os.path.abspath(__file__))
    button = os.path.abspath(os.path.join(here, '..', '..'))
    return os.path.join(button, 'GUI', 'Views', 'MainWindow.xaml')


def _pick_folder():
    """Ouvre un sélecteur de dossier. Retourne le chemin choisi, ou `None`
    (annulation ou sélecteur indisponible hors Revit).

    Ordre de repli : `pyrevit.forms.pick_folder` (intégration Revit), puis
    `System.Windows.Forms.FolderBrowserDialog` (WinForms brut). Chaque
    tentative est protégée : hors Revit/hors WPF, aucune ne doit lever.
    """
    try:
        from pyrevit import forms
        chemin = forms.pick_folder()
        if chemin:
            return chemin
    except Exception:
        pass

    try:
        from System.Windows.Forms import FolderBrowserDialog, DialogResult
        dlg = FolderBrowserDialog()
        if dlg.ShowDialog() == DialogResult.OK:
            return dlg.SelectedPath
    except Exception:
        pass

    return None


def _pick_file(save=False, defaut=u''):
    """Sélecteur de fichier `.json` (ouverture ou enregistrement).

    Même ordre de repli que `_pick_folder` : `pyrevit.forms` d'abord, puis
    WinForms brut. Retourne le chemin, ou `None` (annulation / hors Revit).
    """
    try:
        from pyrevit import forms
        chemin = (forms.save_file(file_ext='json', default_name=defaut)
                  if save else forms.pick_file(file_ext='json'))
        if chemin:
            return chemin
    except Exception:
        pass

    try:
        from System.Windows.Forms import (SaveFileDialog, OpenFileDialog,
                                          DialogResult)
        dlg = SaveFileDialog() if save else OpenFileDialog()
        dlg.Filter = 'Profil (*.json)|*.json'
        if save and defaut:
            dlg.FileName = defaut
        if dlg.ShowDialog() == DialogResult.OK:
            return dlg.FileName
    except Exception:
        pass

    return None


class MainWindowView(BaseWindow):
    def __init__(self, view_model):
        super(MainWindowView, self).__init__(_xaml_path(), view_model)
        self._vm = view_model

    def _load(self):
        super(MainWindowView, self)._load()
        self.wire_navigation()
        self.wire_export()
        self.wire_destination()
        self.wire_naming_editors()
        self.wire_profils()
        self.wire_bulk_selection()
        self.wire_ordre_manuel()
        self._vm._on_export_done_cb = self._show_export_done
        self._vm._confirmer_dates_cb = self._confirmer_dates
        try:
            self._vm.refresh_par_jeu()
        except Exception:
            pass
        try:
            self._vm.refresh_manuel()
        except Exception:
            pass
        page_jeux = self._mount_page('JeuxPage.xaml', 'JeuxPageHost')
        self.wire_ordre_jeux(page_jeux)

    # ------------------------------------------------------------------
    # Charge une page de GUI/Views/pages/ comme arbre séparé et l'insère dans
    # son ContentControl hôte du shell. Best-effort (silencieux) comme le
    # reste du câblage : hors Revit / si l'hôte manque, ne lève pas.
    # ------------------------------------------------------------------
    def _load_page(self, filename):
        from System.Windows.Markup import XamlReader
        from System.IO import FileStream, FileMode, FileAccess
        here = os.path.dirname(os.path.abspath(__file__))
        button = os.path.abspath(os.path.join(here, '..', '..'))
        path = os.path.join(button, 'GUI', 'Views', 'pages', filename)
        stream = FileStream(path, FileMode.Open, FileAccess.Read)
        try:
            return XamlReader.Load(stream)
        finally:
            try:
                stream.Close()
            except Exception:
                pass

    def _mount_page(self, filename, host_name):
        """La page partage le DataContext du shell (le MainViewModel) : son
        `{Binding Collections}` suit donc directement notify_property, sans
        VM intermédiaire ni pont de re-synchronisation.

        Rend la racine de la page, ou `None` : une page est un arbre XAML
        SÉPARÉ, donc `self._window.FindName` n'y atteint rien — tout câblage
        sur son contenu doit partir de cette racine."""
        if self._window is None:
            return None
        host = self._window.FindName(host_name)
        if host is None:
            return None
        try:
            page = self._load_page(filename)
            page.DataContext = self._vm
            host.Content = page
            return page
        except Exception:
            return None

    def _show_export_done(self, destination):
        if ExportDoneView is None:
            return
        try:
            view = ExportDoneView(destination, getattr(self._vm, 'DureeExport', None))
            view._load()
            if view._window is not None and self._window is not None:
                try:
                    view._window.Owner = self._window
                except Exception:
                    pass
            view.show()
        except Exception:
            pass

    def _confirmer_dates(self, items, valeur):
        """Dialogue « dates du cartouche » : `items` = feuilles dont la date
        diffère de `valeur` (dicts numero/nom/actuelle) -> 'maj' / 'ignorer'
        / 'annuler'. Sans pyRevit (hors Revit) : 'ignorer'."""
        try:
            from pyrevit import forms
        except Exception:
            return 'ignorer'
        n = len(items or [])
        lignes = [u'{} - {} : {}'.format(it.get('numero', u''), it.get('nom', u''),
                                         it.get('actuelle') or u'« vide »')
                  for it in (items or [])[:10]]
        if n > 10:
            lignes.append(u'… et {} autres'.format(n - 10))
        maj = u'Mettre à jour et exporter'
        ignorer = u'Exporter sans modifier'
        reponse = forms.alert(
            u'{} feuille(s) ne portent pas la date du jour ({}) :\n\n{}'.format(
                n, valeur, u'\n'.join(lignes)),
            title=u'Date du cartouche',
            options=[maj, ignorer, u'Annuler'])
        if reponse == maj:
            return 'maj'
        if reponse == ignorer:
            return 'ignorer'
        return 'annuler'

    def wire_export(self):
        if self._window is None:
            return
        btn = self._window.FindName('PrimaryActionButton')
        if btn is None:
            return
        vm = self._vm

        def _on_click(sender, args):
            try:
                vm.lancer_export()
            except Exception:
                pass
        try:
            btn.Click += _on_click
        except Exception:
            pass

    def wire_destination(self):
        if self._window is None:
            return
        btn = self._window.FindName('SecondaryActionButton')
        if btn is None:
            return
        vm = self._vm

        def _on_click(sender, args):
            try:
                chemin = _pick_folder()
            except Exception:
                chemin = None
            if not chemin:
                return
            try:
                vm.definir_destination(chemin)
            except Exception:
                pass
        try:
            btn.Click += _on_click
        except Exception:
            pass

    def wire_naming_editors(self):
        """Câble les 2 boutons de la carte « Nommage des fichiers » (page
        Paramètres) : chacun ouvre la modale NamingEditorView pour la
        convention correspondante ('sheet', 'set' ou 'date' -- format de la
        date du cartouche).

        Chaque bouton est optionnel (FindName peut renvoyer None) et le
        câblage entier est best-effort : si les classes modales n'ont pas pu
        être importées (hors Revit/WPF), les boutons restent simplement
        sans effet plutôt que de lever au chargement de la fenêtre.
        """
        if self._window is None:
            return
        mapping = (('EditSheetNamingButton', u'sheet'),
                   ('EditSetNamingButton', u'set'),
                   ('EditDateFormatButton', u'date'))
        for name, kind in mapping:
            btn = self._window.FindName(name)
            if btn is None:
                continue
            self._bind_naming_editor(btn, kind)

    def _bind_naming_editor(self, btn, kind):
        def _on_click(sender, args):
            try:
                self._open_naming_editor(kind)
            except Exception:
                pass
        try:
            btn.Click += _on_click
        except Exception:
            pass

    def _open_naming_editor(self, kind):
        """Instancie et affiche la modale NamingEditorView pour `kind`
        ('sheet' ou 'set'), câblée sur le même `naming_service` que le VM
        principal (mode jetons : plus besoin d'injecter une liste de
        paramètres disponibles, `NamingEditorViewModel` les tire directement
        de `naming_service.available_tokens()`).
        """
        if NamingEditorViewModel is None or NamingEditorView is None:
            return
        vm = self._vm

        ned_vm = NamingEditorViewModel(
            kind,
            naming_service=getattr(vm, '_naming_service', None),
        )
        view = NamingEditorView(ned_vm)

        # Forcer le chargement immédiat (plutôt que le chargement paresseux
        # de `show()`) afin de pouvoir fixer `Owner` avant l'affichage --
        # `show()` ne recharge pas si `_window` est déjà défini, donc cet
        # appel anticipé n'entraîne aucun double chargement.
        try:
            view._load()
            if view._window is not None and self._window is not None:
                view._window.Owner = self._window
        except Exception:
            pass

        view.show()

        # La modale est modale (ShowDialog) : au retour, rafraîchir l'aperçu
        # de la convention dans la page Réglages (le motif a pu changer).
        try:
            if hasattr(self._vm, 'refresh_patterns_apercu'):
                self._vm.refresh_patterns_apercu()
        except Exception:
            pass
        # Le motif a pu changer -> recalculer les aperçus par collection de la
        # page « par jeu » (NomProjete des feuilles pour 'sheet', titre de
        # carnet pour 'set').
        try:
            if hasattr(self._vm, 'refresh_par_jeu'):
                self._vm.refresh_par_jeu()
        except Exception:
            pass

    def wire_profils(self):
        """Câble les 4 boutons de la carte « Profils » (page Paramètres).

        La ComboBox n'est PAS câblée ici : elle est bindée (`Profils` /
        `ProfilActif` TwoWay) et le setter du VM applique le profil choisi.
        Seuls les boutons ont besoin de code — ils ouvrent un sélecteur de
        fichier ou demandent un nom.
        """
        if self._window is None:
            return
        vm = self._vm

        actions = (
            (u'EnregistrerProfilButton', self._enregistrer_profil),
            (u'ImporterProfilButton', self._importer_profil),
            (u'ExporterProfilButton', self._exporter_profil),
            (u'SupprimerProfilButton', lambda: vm.supprimer_profil()),
        )
        for btn_name, action in actions:
            btn = self._window.FindName(btn_name)
            if btn is None:
                continue
            self._bind_bulk_button(btn, action)

    def _enregistrer_profil(self):
        """Ouvre la modale de nommage (DA de l'outil) puis enregistre.

        Le nom proposé est le profil actif, sauf « Défaut » : il est
        réservé, le proposer serait proposer un nom que la modale refuse.
        """
        if ProfilNameView is None:
            return
        actif = getattr(self._vm, 'ProfilActif', u'') or u''
        view = ProfilNameView(defaut=(u'' if actif == NOM_DEFAUT else actif),
                              reserves=(NOM_DEFAUT,))
        try:
            view._load()
            if view._window is not None and self._window is not None:
                view._window.Owner = self._window
        except Exception:
            pass
        view.show()
        if view.Nom:
            self._vm.enregistrer_profil(view.Nom)

    def _importer_profil(self):
        chemin = _pick_file()
        if chemin:
            self._vm.importer_profil(chemin)

    def _exporter_profil(self):
        nom = getattr(self._vm, 'ProfilActif', u'') or u'profil'
        chemin = _pick_file(save=True, defaut=nom + u'.json')
        if chemin:
            self._vm.exporter_profil(chemin)

    def wire_bulk_selection(self):
        """Câble les boutons de colonne PDF/DWG et la sélection de lignes.

        - ToggleAllPdfButton / ToggleAllDwgButton (barre d'état) →
          vm.toggle_all_pdf() / toggle_all_dwg().
        - SheetListControl.PreviewMouseLeftButtonDown →
          sélection shift/ctrl via vm.handle_row_click().
        """
        if self._window is None:
            return
        vm = self._vm

        bulk_bindings = (
            (u'ToggleAllPdfButton', lambda: vm.toggle_all_pdf()),
            (u'ToggleAllDwgButton', lambda: vm.toggle_all_dwg()),
        )
        for btn_name, action in bulk_bindings:
            btn = self._window.FindName(btn_name)
            if btn is None:
                continue
            self._bind_bulk_button(btn, action)

        sheet_list = self._window.FindName(u'SheetListControl')
        if sheet_list is None:
            return

        def _on_row_click(sender, args):
            try:
                _handle_sheet_row_click(vm, args)
            except Exception:
                pass
        try:
            sheet_list.PreviewMouseLeftButtonDown += _on_row_click
        except Exception:
            pass

    @staticmethod
    def _bind_bulk_button(btn, action):
        def _handler(sender, args):
            try:
                action()
            except Exception:
                pass
        try:
            btn.Click += _handler
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Ordre d'impression (modale OrdreImpressionView)
    # ------------------------------------------------------------------

    def wire_ordre_jeux(self, page):
        """Câble les deux boutons de chaque carte de jeu (JeuxPage.xaml) :
        « éditer » (crayon, `OrdreButton`) et la pastille rouge de remise à
        zéro (`ReinitButton`).

        UN SEUL `AddHandler(Button.ClickEvent)` posé sur la racine de la
        page : par bubbling, il capte le clic de n'importe quel bouton généré
        par le DataTemplate — ces boutons-là n'ont pas de x:Name résoluble.
        Même câblage que les jetons de NamingEditorView.

        Les 3 badges sont des `ToggleButton`, écartés par le `isinstance`
        ci-dessous ; les deux `Button` sont aiguillés par leur nom.
        """
        if page is None:
            return
        try:
            from System.Windows.Controls import Button
            from System.Windows import RoutedEventHandler
        except Exception:
            return

        def _on_click(sender, args):
            try:
                btn = args.OriginalSource
            except Exception:
                return
            if btn is None or not isinstance(btn, Button):
                return
            try:
                nom = btn.Name
                collection = btn.DataContext
            except Exception:
                return
            if collection is None:
                return
            try:
                if nom == u'ReinitButton':
                    # Remise à zéro : ordre naturel, aucune feuille exclue.
                    self._vm.appliquer_ordre_jeu(
                        getattr(collection, 'Titre', u'') or u'', [], [])
                elif nom == u'OrdreButton':
                    self._open_ordre_jeu(collection)
            except Exception:
                pass

        try:
            page.AddHandler(Button.ClickEvent, RoutedEventHandler(_on_click))
        except Exception:
            pass

    def _open_ordre_jeu(self, collection):
        """Modale d'ordre pour UN jeu. `collection` est le CollectionItemVM
        de la carte : ses `Sheets` sont déjà dans l'ordre courant (naturel,
        ou réorganisé) — la modale part donc de ce que l'utilisateur voit."""
        titre = getattr(collection, 'Titre', u'') or u''
        feuilles = list(getattr(collection, 'Sheets', ()) or ())
        if not feuilles:
            return
        vm = self._ouvrir_modale_ordre(feuilles, titre)
        if vm is None:
            return
        try:
            self._vm.appliquer_ordre_jeu(titre, vm.Numeros, exclues=vm.Exclues)
        except Exception:
            pass
        # `appliquer_ordre_jeu` appelle `refresh_par_jeu()`, qui remplace les
        # CollectionItemVM : l'ItemsControl régénère ses cartes, donc les
        # boutons « éditer ». Le handler étant posé sur la RACINE de la page (et non
        # sur les boutons), il survit à cette régénération — rien à recâbler.

    def wire_ordre_manuel(self):
        if self._window is None:
            return
        btn = self._window.FindName(u'OrdreManuelButton')
        if btn is None:
            return
        self._bind_bulk_button(btn, self._open_ordre_manuel)

    def _open_ordre_manuel(self):
        """Modale d'ordre pour le PDF combiné du mode manuel.

        Porte sur les feuilles VISIBLES (`SheetsManuelFiltrees`) : c'est ce
        que l'utilisateur a sous les yeux, et `appliquer_ordre_manuel` repose
        ensuite ce sous-ensemble sur ses places dans la liste complète, sans
        déplacer les feuilles masquées par un filtre.
        """
        feuilles = list(getattr(self._vm, 'SheetsManuelFiltrees', ()) or ())
        if not feuilles:
            return
        vm = self._ouvrir_modale_ordre(feuilles, u'feuilles affichées')
        if vm is None:
            return
        try:
            self._vm.appliquer_ordre_manuel(vm.Feuilles)
        except Exception:
            pass

    def _ouvrir_modale_ordre(self, feuilles, sous_titre):
        """Ouvre la modale et rend son ViewModel si l'utilisateur a validé,
        `None` sinon (Annuler, croix, ou modale indisponible hors WPF)."""
        if OrdreImpressionViewModel is None or OrdreImpressionView is None:
            return None
        vm = OrdreImpressionViewModel(feuilles, sous_titre=sous_titre)
        view = OrdreImpressionView(vm)
        # Chargement immédiat pour pouvoir fixer Owner avant l'affichage ;
        # `show()` ne recharge pas si `_window` est déjà défini.
        try:
            view._load()
            if view._window is not None and self._window is not None:
                view._window.Owner = self._window
        except Exception:
            pass
        view.show()
        if not vm.Valide:
            # Les cases d'exclusion ont basculé les items de la carte :
            # Annuler / ✕ / Alt+F4 les remettent comme à l'ouverture.
            vm.restaurer()
            return None
        return vm

    def wire_navigation(self):
        if self._window is None:
            return
        mapping = (('NavAuto', u'auto'),
                   ('NavManual', u'manual'),
                   ('NavSettings', u'settings'))
        for name, mode in mapping:
            btn = self._window.FindName(name)
            if btn is None:
                continue
            self._bind_nav(btn, mode)

    def _bind_nav(self, btn, mode):
        vm = self._vm

        def _on_checked(sender, args):
            try:
                vm.set_mode(mode)
            except Exception:
                pass
        try:
            btn.Checked += _on_checked
        except Exception:
            pass


def _handle_sheet_row_click(vm, args):
    """Interprète un PreviewMouseLeftButtonDown sur le SheetListControl.

    Remonte l'arbre visuel depuis la source du clic jusqu'à trouver un
    DataContext de type ManualSheetVM (détection duck-type : présence de
    l'attribut ``ExportPdf``).  Si le clic est dans un CheckBox (toggles
    PDF/DWG), on sort sans modifier la sélection.  Sinon, on délègue à
    ``vm.handle_row_click(index, shift, ctrl)``.
    """
    try:
        from System.Windows.Media import VisualTreeHelper
        from System.Windows.Controls import CheckBox
        from System.Windows.Input import Keyboard, ModifierKeys
    except Exception:
        return

    source = args.OriginalSource
    row_vm = None
    current = source
    while current is not None:
        try:
            if isinstance(current, CheckBox):
                return   # clic dans un toggle PDF/DWG → ne pas interférer
        except Exception:
            pass
        try:
            dc = current.DataContext
            if dc is not None and hasattr(dc, u'ExportPdf'):
                row_vm = dc
                break
        except Exception:
            pass
        try:
            current = VisualTreeHelper.GetParent(current)
        except Exception:
            break

    if row_vm is None:
        return

    sheets = list(vm.SheetsManuelFiltrees)
    try:
        index = sheets.index(row_vm)
    except ValueError:
        return

    shift_down = int(Keyboard.Modifiers & ModifierKeys.Shift) != 0
    ctrl_down = int(Keyboard.Modifiers & ModifierKeys.Control) != 0

    vm.handle_row_click(index, shift=shift_down, ctrl=ctrl_down)
