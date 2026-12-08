// Ce qu'un outil a le droit de faire, et qui en décide.
//
// Une carte nom d'outil → effet, effet ∈ autoriser | demander | refuser. Un
// outil absent de la carte part sans rien demander. Les réponses « toujours »
// et « jamais » réécrivent l'entrée : la dernière réponse gagne.
//
// Le modèle (effets, réponses une_fois / toujours / jamais) vient d'opencode
// (https://github.com/anomalyco/opencode), MIT, Copyright (c) 2025 opencode —
// `core/src/policy.ts`. Voir vendor/opencode-LICENSE. Leur moteur de motifs
// glob n'est pas repris : on ne règle que des noms exacts.

export const AUTORISER = 'autoriser';
export const DEMANDER = 'demander';
export const REFUSER = 'refuser';

// Réponses possibles à une demande d'accord, reprises telles quelles
// (`once` / `always` / `reject`).
export const UNE_FOIS = 'une_fois';
export const TOUJOURS = 'toujours';
export const JAMAIS = 'jamais';

// Le jeu de départ, dérivé du catalogue : tout ce qui n'est pas irréversible
// part sans rien demander, le reste demande.
//
// On NE lit pas une configuration sur disque : personne n'en a écrit une, et
// un fichier de réglages pour des valeurs que rien ne change est du décor.
// Les règles vivent en mémoire de session et se modifient par « toujours »
// ou « jamais ».
export function reglesDepuisCatalogue(catalogue) {
  return new Map(catalogue.filter((o) => o.irreversible).map((o) => [o.nom, DEMANDER]));
}

export function effet(regles, action) {
  return regles.get(action) ?? AUTORISER;
}

// Traduit la réponse de l'architecte en décision, et au besoin en règle.
//
// `une_fois` ne retient rien : c'est ce qui distingue « vas-y » de « vas-y et
// ne me redemande plus ». Confondre les deux, c'est ouvrir en grand sur un
// clic distrait.
export function appliquerReponse(regles, action, reponse) {
  if (reponse === TOUJOURS) {
    regles.set(action, AUTORISER);
    return true;
  }
  if (reponse === JAMAIS) {
    regles.set(action, REFUSER);
    return false;
  }
  return reponse === UNE_FOIS;
}
