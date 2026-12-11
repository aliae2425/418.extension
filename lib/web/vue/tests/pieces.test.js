// node --test "lib/web/**/tests/*.test.js"
//
// Le haut pur de `pieces.js` : quel fichier part en image, lequel en chemin,
// et ce que le modèle lit. `lireImage` touche au canvas et n'est pas éprouvé
// ici.

import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  mediaImage, echelle, trier, texteJoints, composer,
  COTE_MAX, IMAGES_MAX, OCTETS_MAX,
} from '../pieces.js';

const f = (name, type = '', size = 10) => ({ name, type, size });

test('le type MIME tranche quand il est la', () => {
  assert.equal(mediaImage(f('x', 'image/png')), 'image/png');
  assert.equal(mediaImage(f('x.png', 'image/bmp')), 'image/png');
});

test('sans type, l’extension tranche — casse ignoree', () => {
  assert.equal(mediaImage(f('Plan.JPG')), 'image/jpeg');
  assert.equal(mediaImage(f('a.jpeg')), 'image/jpeg');
  assert.equal(mediaImage(f('a.webp')), 'image/webp');
  assert.equal(mediaImage(f('a.gif')), 'image/gif');
});

test('ce qui n’est pas une image acceptee part en chemin', () => {
  assert.equal(mediaImage(f('plan.dwg')), '');
  assert.equal(mediaImage(f('scan.tiff', 'image/tiff')), '');
  assert.equal(mediaImage(f('sans_extension')), '');
});

test('l’echelle borne le cote long et garde les proportions', () => {
  assert.deepEqual(echelle(3136, 1000), { largeur: COTE_MAX, hauteur: 500 });
  assert.deepEqual(echelle(1000, 4704), { largeur: 333, hauteur: COTE_MAX });
  assert.deepEqual(echelle(800, 600), { largeur: 800, hauteur: 600 });
});

test('trier separe images et fichiers', () => {
  const { images, autres, refus } = trier([f('a.png'), f('b.dwg'), f('c.pdf')]);
  assert.deepEqual(images.map((i) => i.media), ['image/png', 'application/pdf']);
  assert.deepEqual(autres.map((x) => x.name), ['b.dwg']);
  assert.deepEqual(refus, []);
});

test('une image de plus de 20 Mo est refusee, en francais', () => {
  const { images, refus } = trier([f('gros.png', 'image/png', OCTETS_MAX + 1)]);
  assert.equal(images.length, 0);
  assert.match(refus[0], /« gros\.png ».*20 Mo/);
});

test('pas plus de 10 images par message, deja attachees comprises', () => {
  const { images, refus } = trier([f('a.png'), f('b.png'), f('c.png')], IMAGES_MAX - 2);
  assert.equal(images.length, 2);
  assert.match(refus[0], /« c\.png ».*10 images/);
});

test('le texte des chemins dit qu’ils sont locaux', () => {
  assert.equal(texteJoints([]), '');
  assert.equal(texteJoints(['C:\\p\\plan.dwg', 'D:\\x.pdf']),
    'Fichiers joints (chemins locaux) :\n- C:\\p\\plan.dwg\n- D:\\x.pdf');
});

test('composer colle le texte et les chemins, sans ligne vide de trop', () => {
  assert.equal(composer('lie ce plan', []), 'lie ce plan');
  assert.equal(composer('', ['C:\\a.dwg']), 'Fichiers joints (chemins locaux) :\n- C:\\a.dwg');
  assert.equal(composer('lie', ['C:\\a.dwg']),
    'lie\n\nFichiers joints (chemins locaux) :\n- C:\\a.dwg');
});

test('un PDF est lu, pas passé en chemin', () => {
  const { images, autres } = trier([{ name: 'plan.pdf', type: '', size: 10 }]);
  assert.equal(images[0].media, 'application/pdf');
  assert.equal(autres.length, 0);
});
