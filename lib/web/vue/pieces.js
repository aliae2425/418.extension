// Les pièces jointes : ce qu'on glisse sur le volet ou qu'on colle au Ctrl+V.
//
// Deux sorts, et ils ne voyagent pas pareil :
//
//   - une IMAGE ou un PDF part au modèle tel quel, lu ici en base64 ;
//   - tout le reste part en CHEMIN local, demandé à l'hôte : le modèle agit
//     dessus avec ses outils (`revit_lier_dwg`, `revit_executer_code`…). La
//     page ne voit que le nom d'un fichier, jamais où il est.
//
// Le haut du fichier est pur et s'éprouve sous Node ; `lireImage` touche au
// DOM (FileReader, canvas) et ne tourne que dans le volet.

// Au-delà, l'image est réduite : le côté long coûte des jetons sans rien
// apprendre de plus au modèle — c'est la borne qu'Anthropic recommande.
export const COTE_MAX = 1568;
export const IMAGES_MAX = 10;
export const OCTETS_MAX = 20 * 1024 * 1024;

// Les formats que les trois fournisseurs LISENT eux-mêmes. Un BMP ou un TIFF
// n'en est pas : il part en chemin, comme un DWG. Le PDF voyage comme une
// image — en base64, avec le message — et chaque fournisseur en fait son bloc
// document : texte ET rendu de chaque page, plans compris.
export const PDF = 'application/pdf';
const MEDIAS = {
  png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg',
  gif: 'image/gif', webp: 'image/webp', pdf: PDF,
};
const ACCEPTES = new Set(Object.values(MEDIAS));

// Le type MIME d'image accepté, ou `''`. Un fichier lâché depuis
// l'Explorateur arrive parfois SANS type : l'extension tranche alors.
export function mediaImage(fichier) {
  const type = (fichier?.type || '').toLowerCase();
  if (ACCEPTES.has(type)) return type;
  const ext = /\.([^.\\/]+)$/.exec(fichier?.name || '')?.[1]?.toLowerCase();
  return MEDIAS[ext] || '';
}

// Les dimensions après réduction, proportions gardées. Inchangées sous la
// borne : on n'agrandit jamais.
export function echelle(largeur, hauteur, max = COTE_MAX) {
  const long = Math.max(largeur, hauteur);
  if (long <= max) return { largeur, hauteur };
  const k = max / long;
  return {
    largeur: Math.max(1, Math.round(largeur * k)),
    hauteur: Math.max(1, Math.round(hauteur * k)),
  };
}

// Sépare images et fichiers, et applique les bornes. `deja` : les images
// déjà en attente pour ce message. Les refus sont des phrases prêtes à dire.
export function trier(fichiers, deja = 0) {
  const images = [];
  const autres = [];
  const refus = [];
  for (const fichier of fichiers || []) {
    const media = mediaImage(fichier);
    if (!media) {
      autres.push(fichier);
    } else if (fichier.size > OCTETS_MAX) {
      refus.push(`« ${fichier.name} » : plus de 20 Mo, refusé.`);
    } else if (deja + images.length >= IMAGES_MAX) {
      refus.push(`« ${fichier.name} » : ${IMAGES_MAX} images ou PDF par message au plus.`);
    } else {
      images.push({ fichier, media });
    }
  }
  return { images, autres, refus };
}

// Le texte qui accompagne les chemins. Le modèle le lit tel quel : il doit
// dire d'où viennent ces chemins et qu'ils sont locaux.
export function texteJoints(chemins) {
  if (!chemins?.length) return '';
  return ['Fichiers joints (chemins locaux) :', ...chemins.map((c) => `- ${c}`)]
    .join('\n');
}

// Le texte du message tel qu'il part au modèle.
export function composer(texte, chemins) {
  return [texte, texteJoints(chemins)].filter(Boolean).join('\n\n');
}

// --- le DOM -------------------------------------------------------------------

// `{ nom, media, donnees, vignette }` — `donnees` en base64 nu, `vignette` en
// URL `data:` pour l'affichage (la CSP n'admet pas `blob:`).
export async function lireImage(fichier, media) {
  const url = await new Promise((ok, ko) => {
    const lecteur = new FileReader();
    lecteur.onload = () => ok(lecteur.result);
    lecteur.onerror = () => ko(new Error('lecture impossible'));
    lecteur.readAsDataURL(fichier);
  });
  // Un PDF part tel quel : pas de vignette, son nom suffit à l'écran.
  if (media === PDF) {
    return { nom: fichier.name || 'document.pdf', media, donnees: url.slice(url.indexOf(',') + 1), vignette: '' };
  }
  const img = new Image();
  await new Promise((ok, ko) => {
    img.onload = ok;
    img.onerror = () => ko(new Error('image illisible'));
    img.src = url;
  });
  let type = media;
  let donnees = url.slice(url.indexOf(',') + 1);
  const cible = echelle(img.naturalWidth, img.naturalHeight);
  if (cible.largeur !== img.naturalWidth || cible.hauteur !== img.naturalHeight) {
    const toile = document.createElement('canvas');
    toile.width = cible.largeur;
    toile.height = cible.hauteur;
    toile.getContext('2d').drawImage(img, 0, 0, cible.largeur, cible.hauteur);
    // Le canvas ne sait sortir ni GIF ni (partout) WebP : PNG, sauf la photo
    // qui reste en JPEG pour ne pas tripler de poids.
    type = media === 'image/jpeg' ? 'image/jpeg' : 'image/png';
    const reduite = toile.toDataURL(type, 0.9);
    donnees = reduite.slice(reduite.indexOf(',') + 1);
  }
  return {
    nom: fichier.name || 'image collée',
    media: type,
    donnees,
    vignette: `data:${type};base64,${donnees}`,
  };
}
