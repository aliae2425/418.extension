// node --test lib/web/harnais/tests/

import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as perm from '../permissions.js';

const CATALOGUE = [
  { nom: 'revit_etat', irreversible: false },
  { nom: 'revit_vues', irreversible: false },
  { nom: 'revit_synchroniser', irreversible: true },
  { nom: 'revit_executer_code', irreversible: true },
];

test('le catalogue fait demander les irréversibles, et eux seuls', () => {
  const r = perm.reglesDepuisCatalogue(CATALOGUE);
  assert.equal(perm.effet(r, 'revit_etat'), perm.AUTORISER);
  assert.equal(perm.effet(r, 'revit_vues'), perm.AUTORISER);
  assert.equal(perm.effet(r, 'revit_synchroniser'), perm.DEMANDER);
  assert.equal(perm.effet(r, 'revit_executer_code'), perm.DEMANDER);
});

test('« une fois » autorise sans rien retenir', () => {
  // Ce qui distingue « vas-y » de « vas-y et ne me redemande plus ».
  const r = perm.reglesDepuisCatalogue(CATALOGUE);
  assert.equal(perm.appliquerReponse(r, 'revit_synchroniser', perm.UNE_FOIS), true);
  assert.equal(perm.effet(r, 'revit_synchroniser'), perm.DEMANDER);
});

test('« toujours » autorise et retient', () => {
  const r = perm.reglesDepuisCatalogue(CATALOGUE);
  assert.equal(perm.appliquerReponse(r, 'revit_synchroniser', perm.TOUJOURS), true);
  assert.equal(perm.effet(r, 'revit_synchroniser'), perm.AUTORISER);
});

test('« jamais » refuse et retient', () => {
  const r = perm.reglesDepuisCatalogue(CATALOGUE);
  assert.equal(perm.appliquerReponse(r, 'revit_executer_code', perm.JAMAIS), false);
  assert.equal(perm.effet(r, 'revit_executer_code'), perm.REFUSER);
});

test('une réponse inconnue vaut refus', () => {
  // Le silence et le charabia ne valent pas accord. Jamais.
  const r = perm.reglesDepuisCatalogue(CATALOGUE);
  assert.equal(perm.appliquerReponse(r, 'revit_synchroniser', undefined), false);
  assert.equal(perm.appliquerReponse(r, 'revit_synchroniser', 'oui'), false);
  assert.equal(perm.effet(r, 'revit_synchroniser'), perm.DEMANDER);
});

test('« jamais » puis « toujours » : le dernier gagne', () => {
  // Voulu : un refus n'est pas définitif, l'architecte peut revenir dessus.
  const r = perm.reglesDepuisCatalogue(CATALOGUE);
  perm.appliquerReponse(r, 'revit_synchroniser', perm.JAMAIS);
  perm.appliquerReponse(r, 'revit_synchroniser', perm.TOUJOURS);
  assert.equal(perm.effet(r, 'revit_synchroniser'), perm.AUTORISER);
});
