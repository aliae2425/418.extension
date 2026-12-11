// Ce que les trois fournisseurs partagent : la lecture SSE, le JSON qui ne
// lève pas, et le message d'erreur tiré du corps.

// Découpe un flux SSE en évènements JSON. Les lignes arrivent coupées
// n'importe où : un `data:` peut être scindé entre deux morceaux réseau,
// d'où le tampon. Les lignes `event:` sont ignorées : le type est déjà dans
// la charge.
export async function* evenements(corpsFlux) {
  const lecteur = corpsFlux.getReader();
  const decodeur = new TextDecoder();
  let tampon = '';
  try {
    for (;;) {
      const { value, done } = await lecteur.read();
      if (done) break;
      tampon += decodeur.decode(value, { stream: true });
      const lignes = tampon.split('\n');
      tampon = lignes.pop() ?? '';          // la dernière est peut-être tronquée
      for (const ligne of lignes) {
        const charge = utile(ligne);
        if (charge) yield charge;
      }
    }
    const reste = utile(tampon);
    if (reste) yield reste;
  } finally {
    lecteur.releaseLock?.();
  }
}

function utile(ligne) {
  const nu = ligne.trim();
  if (!nu.startsWith('data:')) return null;
  const charge = nu.slice(5).trim();
  if (!charge || charge === '[DONE]') return null;
  return json(charge, null);
}

export function json(brut, defaut = {}) {
  try {
    const lu = JSON.parse(brut || '');
    return lu ?? defaut;
  } catch {
    // Un modèle qui bafouille son JSON ne doit pas faire échouer le tour :
    // l'outil est appelé sans argument et dira lui-même ce qui manque.
    return defaut;
  }
}

// Une image de notre forme interne en URL `data:` — OpenAI et le backend
// Responses la prennent ainsi ; Anthropic, lui, veut les morceaux à part.
export const urlDonnees = (image) => `data:${image.media};base64,${image.donnees}`;

// Le message d'erreur est logé à trois endroits selon l'endpoint. Sans ce
// tri, l'architecte reçoit un corps JSON brut ou juste un code nu.
export async function messageErreur(reponse) {
  let corpsTexte = '';
  try {
    corpsTexte = await reponse.text();
  } catch {
    corpsTexte = '';
  }
  const lu = json(corpsTexte, null);
  return lu?.error?.message || lu?.error_description
    || (typeof lu?.error === 'string' ? lu.error : '') || lu?.detail || '';
}
