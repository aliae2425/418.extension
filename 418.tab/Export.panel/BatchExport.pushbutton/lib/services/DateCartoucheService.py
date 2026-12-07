# -*- coding: utf-8 -*-
# Date du cartouche : lecture avant export, mise à jour à la date du jour.
#
# Logique pure testable hors Revit : tout accès à l'API passe par `DB`
# (None hors Revit, remplaçable par un double dans les tests).

from __future__ import unicode_literals

try:
    from Autodesk.Revit import DB  # type: ignore
except Exception:
    DB = None  # type: ignore

try:
    from core.transaction import revit_transaction
except Exception:
    try:
        from lib.core.transaction import revit_transaction
    except Exception:
        revit_transaction = None  # type: ignore


def _texte(parametre):
    """Valeur affichée d'un paramètre, sans espaces autour ('' si vide)."""
    try:
        return (parametre.AsString() or parametre.AsValueString() or u'').strip()
    except Exception:
        return u''


class DateCartoucheService(object):
    """Repère les feuilles dont la date du cartouche n'est pas `valeur`, et
    les met à jour. Ne lève jamais pour une feuille isolée."""

    def parametres_texte(self, doc):
        """Noms triés des paramètres d'instance texte et modifiables portés
        par les cartouches posés dans `doc`. [] hors Revit ou en cas d'erreur."""
        noms = set()
        try:
            cartouches = (DB.FilteredElementCollector(doc)
                          .OfCategory(DB.BuiltInCategory.OST_TitleBlocks)
                          .WhereElementIsNotElementType())
            for cartouche in cartouches:
                for p in cartouche.Parameters:
                    try:
                        if (p.StorageType == DB.StorageType.String
                                and not p.IsReadOnly):
                            noms.add(p.Definition.Name)
                    except Exception:
                        pass
        except Exception:
            pass
        return sorted(noms, key=lambda n: n.lower())

    def lire_date(self, feuille, nom_param):
        """Paramètre de date de `feuille`, ou None.

        `nom_param` vide -> « Date d'émission de la feuille » (intégré).
        Sinon, cherché sur la feuille puis sur son ou ses cartouches."""
        try:
            if not nom_param:
                return feuille.get_Parameter(DB.BuiltInParameter.SHEET_ISSUE_DATE)
            p = feuille.LookupParameter(nom_param)
            if p is not None:
                return p
            cartouches = (DB.FilteredElementCollector(feuille.Document, feuille.Id)
                          .OfCategory(DB.BuiltInCategory.OST_TitleBlocks)
                          .WhereElementIsNotElementType())
            for cartouche in cartouches:
                p = cartouche.LookupParameter(nom_param)
                if p is not None:
                    return p
        except Exception:
            pass
        return None

    def feuilles_a_mettre_a_jour(self, feuilles, nom_param, valeur):
        """[(feuille, parametre, actuelle)] des feuilles dont la date diffère
        de `valeur`. Les feuilles sans le paramètre sont ignorées."""
        cible = (valeur or u'').strip()
        out = []
        for feuille in feuilles:
            p = self.lire_date(feuille, nom_param)
            if p is None:
                continue
            actuelle = _texte(p)
            if actuelle != cible:
                out.append((feuille, p, actuelle))
        return out

    def mettre_a_jour(self, doc, items, valeur):
        """Écrit `valeur` dans chaque paramètre, en UNE transaction.

        Sautés : paramètre en lecture seule, non texte, ou élément tenu par
        un autre utilisateur (partage de projet). Rend `(maj, sautees)`."""
        if revit_transaction is None:
            return 0, len(items)
        maj = 0
        with revit_transaction(doc, u'Mise à jour des dates du cartouche'):
            for _feuille, p, _actuelle in items:
                try:
                    if p.IsReadOnly or p.StorageType != DB.StorageType.String:
                        continue
                    if doc.IsWorkshared and (
                            DB.WorksharingUtils.GetCheckoutStatus(doc, p.Element.Id)
                            == DB.CheckoutStatus.OwnedByOtherUser):
                        continue
                    if p.Set(valeur) is not False:
                        maj += 1
                except Exception:
                    pass
        return maj, len(items) - maj
