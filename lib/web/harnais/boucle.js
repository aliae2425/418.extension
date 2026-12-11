// La boucle d'outils : tant que le modèle demande des outils, on recommence.
//
// Elle ne connaît ni fournisseur ni Revit. Trois choses lui sont injectées —
// un `modele`, des `outils`, un `demander` — et c'est ce qui permet de la
// faire tourner entièrement en mémoire, en millisecondes, sans Revit ouvert.
// Une boucle infinie, un irréversible qui passe, un dernier tour qui n'arrive
// jamais : tout ça se reproduit ici dans un test.
//
// Le découpage vient d'opencode : ce qui est VRAIMENT commun tient en trois
// choses — le catalogue, l'exécution d'un outil, et la règle du dernier tour.
// La forme du corps, la lecture des appels et le rangement des résultats
// appartiennent au protocole de chaque fournisseur et restent chez lui.
// `/v1/chat/completions` imbrique les outils sous « function », le backend
// Responses les pose à plat, et aucune abstraction ne rendra ces deux-là
// identiques sans mentir.

import * as p from './protocole.js';
import {
  AUTORISER, DEMANDER, REFUSER, appliquerReponse, effet as effetDe,
} from './permissions.js';

// Un modèle qui boucle brûle l'abonnement en silence. Le plafond n'est pas
// une précaution, c'est le garde-fou.
export const TOURS_MAX = 5;

export const REFUS = "refusé par l'architecte — ne pas réessayer sans une "
  + 'demande explicite de sa part';
export const SANS_INTERFACE = "aucune interface pour demander l'accord — "
  + 'outil irréversible refusé';

export class Interrompu extends Error {}

// Les images ne partent que pour les N derniers messages de l'architecte :
// une conversation qui traîne dix plans finirait en corps de plusieurs
// dizaines de Mo, renvoyés à CHAQUE tour. Plus anciennes, elles deviennent
// une ligne qui dit qu'elles ont existé — le modèle sait qu'il les a vues.
export const IMAGES_GARDEES = 3;

export function plafonnerImages(messages, garder = IMAGES_GARDEES) {
  let vus = 0;
  return messages.slice().reverse().map((m) => {
    if (m.role === 'utilisateur') vus += 1;
    if (vus <= garder || !m.images?.length) return m;
    const { images, ...reste } = m;
    const notes = images.map((i) => `[image retirée de l'historique : ${i.nom || 'image'}]`);
    return { ...reste, texte: [m.texte, ...notes].filter(Boolean).join('\n') };
  }).reverse();
}

// Au-delà, la conversation est résumée avant de repartir. Réglé haut exprès :
// on compacte le plus tard possible, un résumé perd toujours du détail.
export const LIMITE_CONTEXTE = 1_000_000;

// Une image coûte à peu près ça chez les deux fournisseurs, quelle que soit sa
// taille en base64 — compter ses octets ferait exploser l'estimation.
const JETONS_IMAGE = 1600;

// ponytail: ≈ 4 caractères par jeton, sans tokenizer. Assez pour une jauge
// et un seuil ; lire `usage` dans chaque fournisseur si la précision compte.
export function estimer(messages, catalogue = []) {
  let caracteres = JSON.stringify(catalogue).length;
  let images = 0;
  for (const m of plafonnerImages(messages)) {
    const { images: im = [], ...reste } = m;
    images += im.length;
    caracteres += JSON.stringify(reste).length;
  }
  return Math.ceil(caracteres / 4) + images * JETONS_IMAGE;
}

export const CONSIGNE_RESUME = 'Résume toute la conversation ci-dessus pour '
  + 'pouvoir la poursuivre sans elle : demandes de l\'architecte, décisions, '
  + 'ids et noms d\'éléments Revit en jeu, ce qui a été fait dans la maquette, '
  + 'ce qui reste à faire. Sois factuel et complet, sans préambule.';

// Remplace tout ce qui précède le dernier message par un résumé écrit par le
// modèle lui-même. Le dernier message — la demande en cours — reste intact.
export async function compacter(modele, messages, signal = null) {
  const dernier = messages[messages.length - 1];
  const avant = messages.slice(0, -1);
  const { texte } = await modele(
    plafonnerImages([...avant, { role: 'utilisateur', texte: CONSIGNE_RESUME }]),
    [], { signal, surTexte: () => {}, surRaisonnement: () => {} },
  );
  if (!texte) throw new Error('compactage : le modèle n\'a rien résumé');
  messages.splice(0, messages.length,
    { role: 'utilisateur', texte: `Résumé de la conversation précédente :\n${texte}` },
    dernier);
}

// Lance un tour de conversation et le mène jusqu'au texte.
//
//   modele(messages, catalogue, {signal, surTexte, surRaisonnement})
//       → { texte, appels: [{ id, nom, arguments }] }
//   outils : Map nom → { description, parametres, irreversible, executer }
//   demander(nom, args) → 'une_fois' | 'toujours' | 'jamais'
//
// Ne lève jamais : tout finit par un `tour.fini`, sinon l'interface reste
// bloquée sur « réfléchit… ».
export async function conduire({
  modele, outils, flux, regles, demander = null, signal = null,
  toursMax = TOURS_MAX, messages = [], limite = LIMITE_CONTEXTE,
  contexte = 0, surUsage = null,
}) {
  try {
    const catalogue = [...outils.values()].map(decrire);
    // `contexte` : ce que le fournisseur a COMPTÉ au tour d'avant. Il ne voit
    // pas encore le nouveau message, d'où le plus grand des deux.
    const plein = Math.max(contexte, estimer(messages, catalogue)) > limite;
    if (messages.length > 1 && plein) {
      flux.ouvrir(p.ETAPE, { texte: 'contexte plein — je compacte…' });
      await compacter(modele, messages, signal);
    }
    const { texte, affiche } = await boucler({
      modele, outils, flux, regles, demander, signal, toursMax, messages, surUsage,
    });
    if (texte && !affiche) ecrire(flux, p.TEXTE, texte);
    // La réponse DOIT entrer dans l'historique, même déjà affichée : sans
    // elle, le modèle ne voit aucune de ses propres réponses au tour suivant
    // et répète ce qu'il vient de dire. Invisible avec un faux modèle, fatal
    // avec un vrai.
    if (texte) messages.push({ role: 'assistant', texte });
    flux.fini();
  } catch (erreur) {
    if (erreur instanceof Interrompu || erreur?.name === 'AbortError') {
      flux.ouvrir(p.ETAPE, { texte: 'interrompu' });
      flux.fini('interrompu');
      return;
    }
    flux.ouvrir(p.ERREUR, { texte: String(erreur?.message || erreur) });
    flux.fini('erreur');
  }
}

async function boucler({
  modele, outils, flux, regles, demander, signal, toursMax, messages, surUsage,
}) {
  const catalogue = [...outils.values()].map(decrire);
  const demande = (cat) => interroger(modele, messages, cat, flux, signal, surUsage);
  for (let tour = 0; tour < toursMax; tour += 1) {
    const reponse = await demande(catalogue);
    if (!reponse.appels?.length) return reponse;
    messages.push({ role: 'assistant', appels: reponse.appels });
    for (const appel of reponse.appels) {
      messages.push(await executer({
        appel, outils, flux, regles, demander, signal,
      }));
    }
  }
  // Au plafond, un dernier tour SANS outils plutôt qu'une erreur : le modèle
  // a déjà tout lu, il lui reste à le dire. Lever ici laisserait l'architecte
  // devant une bulle vide après dix secondes d'attente.
  flux.ouvrir(p.ETAPE, { texte: 'je conclus…' });
  return demande([]);
}

// `{ texte, appels, affiche }` — `affiche` dit que le texte est déjà parti en
// flux, donc qu'il ne faut pas le repeindre, mais il reste rendu pour
// l'historique.
async function interroger(modele, messages, catalogue, flux, signal, surUsage) {
  verifier(signal);
  let bulle = null;
  let pensee = null;
  let coule = '';
  const reponse = await modele(plafonnerImages(messages), catalogue, {
    signal,
    // Les deltas arrivent ici et repartent aussitôt : la part ne naît qu'au
    // premier morceau, sinon une bulle vide clignoterait à chaque tour
    // d'outil.
    surTexte: (morceau) => {
      bulle = bulle || flux.ouvrir(p.TEXTE);
      coule += morceau;
      flux.ajouter(bulle, morceau);
    },
    surRaisonnement: (morceau) => {
      pensee = pensee || flux.ouvrir(p.RAISONNEMENT);
      flux.ajouter(pensee, morceau);
    },
  });
  verifier(signal);
  // Ce que le prochain envoi portera : tout ce qui est entré, plus ce qui
  // vient de sortir et rejoint l'historique.
  if (reponse?.usage) surUsage?.(reponse.usage.entree + reponse.usage.sortie);
  return {
    appels: reponse?.appels,
    texte: bulle ? coule : (reponse?.texte || ''),
    affiche: Boolean(bulle),
  };
}

async function executer({ appel, outils, flux, regles, demander, signal }) {
  const outil = outils.get(appel.nom);
  const effet = outil ? effetDe(regles, appel.nom) : AUTORISER;
  // L'état de DÉPART est celui qui sera vrai, pas `en_cours` corrigé juste
  // après : sinon un outil qui attend l'accord affiche « en cours… » une
  // fraction de seconde, pour une chose qui n'a pas démarré.
  const attend = effet === DEMANDER && Boolean(demander);
  const part = flux.ouvrir(p.OUTIL, {
    nom: appel.nom,
    arguments: appel.arguments || {},
    etat: attend ? p.ATTENTE_ACCORD : p.EN_COURS,
  });

  if (!outil) {
    return echouer(flux, part, appel, `outil inconnu : ${appel.nom}`);
  }

  const verdict = await accorder({ appel, flux, part, regles, demander, effet });
  if (verdict !== null) return verdict;

  try {
    verifier(signal);
    const sortie = await outil.executer(appel.arguments || {}, {
      signal,
      // Le pendant de leur `metadata({title})` : dire ce qui se passe
      // pendant que ça dure.
      etape: (phrase) => flux.ouvrir(p.ETAPE, { texte: phrase }),
    });
    const texte = typeof sortie === 'string' ? sortie : JSON.stringify(sortie);
    flux.changer(part, { etat: p.FAIT, sortie: texte });
    return { role: 'outil', id: appel.id, nom: appel.nom, sortie: texte };
  } catch (erreur) {
    if (erreur instanceof Interrompu || erreur?.name === 'AbortError') throw erreur;
    // Un outil qui casse ne fait pas échouer le tour : le modèle reçoit
    // l'erreur et peut corriger sa demande ou le dire.
    return echouer(flux, part, appel, String(erreur?.message || erreur));
  }
}

// `null` si l'outil peut partir, sinon le message d'outil à rendre au modèle.
async function accorder({ appel, flux, part, regles, demander, effet }) {
  if (effet === AUTORISER) return null;
  if (effet === REFUSER) return refuser(flux, part, appel, REFUS);

  // Pas de `demander` = personne pour répondre. Ouvrir en grand quand
  // personne ne peut répondre serait l'inverse exact de ce que ce verrou
  // existe pour faire.
  if (!demander) return refuser(flux, part, appel, SANS_INTERFACE);

  let reponse;
  try {
    reponse = await demander(appel.nom, appel.arguments || {});
  } catch {
    // Une confirmation qui casse vaut un refus, jamais un laissez-passer.
    reponse = null;
  }
  if (!appliquerReponse(regles, appel.nom, reponse)) {
    return refuser(flux, part, appel, REFUS);
  }
  flux.changer(part, { etat: p.EN_COURS });
  return null;
}

function refuser(flux, part, appel, motif) {
  flux.changer(part, { etat: p.REFUSE, sortie: motif });
  return {
    role: 'outil', id: appel.id, nom: appel.nom,
    sortie: JSON.stringify({ erreur: motif }),
  };
}

function echouer(flux, part, appel, motif) {
  flux.changer(part, { etat: p.ECHEC, sortie: motif });
  return {
    role: 'outil', id: appel.id, nom: appel.nom,
    sortie: JSON.stringify({ erreur: motif }),
  };
}

function decrire(outil) {
  return {
    nom: outil.nom,
    description: outil.description,
    parametres: outil.parametres || { type: 'object', properties: {} },
    irreversible: Boolean(outil.irreversible),
  };
}

function ecrire(flux, genre, texte) {
  flux.ajouter(flux.ouvrir(genre), texte);
}

function verifier(signal) {
  if (signal?.aborted) throw new Interrompu('interrompu');
}
