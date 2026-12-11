# OpenArchi

Un chat dans Revit, qui voit la maquette et peut y toucher.

Le bouton **Chat** ouvre un volet ancrable. On y parle en français, le modèle
répond, et il dispose des **57 outils** de `lib/rvt` pour lire le projet
ouvert — ou le modifier.

L'interface est une page web servie à un WebView2 ; le moteur de conversation
y tourne aussi. Côté Revit, Python n'est qu'un hôte. L'architecture est
décrite dans [CLAUDE.md](../../CLAUDE.md), section « Le harnais ».

---

## Prise en main

1. **pyRevit → onglet 418 → OpenArchi → Chat** ouvre le volet. Il s'ancre où
   vous le posez et y reste.
2. Tapez `/connect` — le navigateur s'ouvre, vous vous connectez à ChatGPT,
   et le volet reprend la main tout seul.
3. Posez une question : *« sur quelle vue je suis ? »*

Le pied du volet dit en permanence **qui répond** et **sur quels outils** —
par exemple `gpt-5.6-terra · abonnement · 57 outils Revit, dont 4 irréversibles`.

**Pour que les outils marchent** : « Routes » coché dans les réglages pyRevit,
et un projet ouvert. Sinon le pied affiche `maquette muette` et le modèle
répond sans rien voir.

---

## Les commandes

Tapez `/` : la liste s'ouvre et se filtre à la frappe. **Tab** complète.

| commande | effet |
|---|---|
| `/connect` | **ouvre le choix du fournisseur** — abonnement ChatGPT ou clé API |
| `/connect <clé>` | poser une clé sans l'assistant (`sk-ant-…` va chez Anthropic) |
| `/model` | **l'arbre des connexions ouvertes** et de leurs modèles |
| `/model <nom>` | imposer un modèle à la main, sur la connexion active |
| `/logout` | tout fermer : session **et** clés |
| `/logout <fournisseur>` | n'en fermer qu'une — les autres tiennent |
| `/nouveau`, `/clear` | nouvelle conversation : fil et contexte vidés, connexions gardées |

En bas à droite, la jauge affiche le contexte compté par le fournisseur (jetons d'entrée, cache compris, plus la dernière sortie). Avant la première réponse, c'est une estimation, préfixée de `≈`. À 1 M, la conversation est résumée par le modèle avant de repartir.
| `/aide` | lister les commandes |

**Entrée** envoie · **Maj+Entrée** saute une ligne · **↑ ↓** rappellent ce qui
a déjà été envoyé · **Échap** ferme la liste.

`/connect` et `/model` ouvrent un **menu** au même endroit : ↑ ↓ pour choisir,
**Entrée** pour prendre, et la frappe le filtre.

La clé se tape dans une **modale**, pas dans le fil : affichée en clair elle
y resterait, et `↑` la rappellerait. Si vous tapez quand même
`/connect sk-…` à la main, elle est masquée à l'écran et tenue hors de
l'historique.

## Plusieurs fournisseurs à la fois

Rien ne vous oblige à choisir. Poser une clé Anthropic **n'éteint pas** la
session ChatGPT : les deux restent ouvertes, et `/model` est l'aiguillage.

```
/model
  ▸ Anthropic · Clé API                      10 modèles
  ▾ OpenAI · ChatGPT Plus / Pro   en cours    3 modèles
      GPT-5.6                     en cours
      …
```

**→** déplie, **←** replie, **↑ ↓** parcourent, **Entrée** prend. Choisir un
modèle d'une autre maison y bascule — sans rien fermer, et sans redemander de
clé.

Dès que vous **tapez**, l'arbre s'aplatit et chaque ligne dit d'où elle vient :
un en-tête ne porte aucun des mots qu'on cherche, le laisser replié cacherait
la réponse.

Deux choses sont retenues d'une session à l'autre : **la connexion active** et
**le modèle de chaque connexion**. Un modèle est propre à sa connexion — passer
chez Anthropic en gardant `gpt-5.6` ferait répondre un 404.

Ce qu'on y voit vient de **[418.cloud](https://cloud.418.archi/api.json)**, le
catalogue des fournisseurs et modèles qu'on sait employer. Y ajouter une
entrée suffit à la voir apparaître ici ; l'en retirer suffit à la faire
disparaître — rien à redéployer côté volet.

Il est lu dans cet ordre : **cache local**, puis **instantané embarqué**
(`lib/web/catalogue.json`), puis le **service**, tiré en fond et jamais
attendu. D'où un `/connect` qui marche au premier lancement et sur un poste
sans Internet.

Sur une **clé**, `/model` demande la liste à l'API : elle sait ce que *cette*
clé peut appeler, là où le catalogue décrit ce qui existe. Sur l'**abonnement**,
le catalogue est la seule source — le backend Codex n'expose ni route, ni
config, ni cache.

Trois voies aujourd'hui :

| | |
|---|---|
| **OpenAI · ChatGPT Plus / Pro** | votre abonnement — ne coûte rien au jeton |
| **OpenAI · Clé API** | facturée à l'usage |
| **Anthropic · Clé API** | facturée à l'usage |

Si l'abonnement et une clé existent, l'abonnement gagne : il ne coûte rien.

**Anthropic en clé seulement.** L'abonnement Claude Pro/Max n'est pas proposé :
Anthropic l'interdit explicitement, et opencode a retiré ses greffons pour
cette raison. On ne bâtit pas sur une porte que l'éditeur a écrit qu'il
fermerait.

`/connect sk-ant-…` va chez Anthropic, `/connect sk-…` chez OpenAI — mais le
préfixe n'est qu'une heuristique : passer par l'assistant est la voie sûre.

**Ni la clé ni le jeton n'entrent dans la page.** Ils vivent dans
`%LOCALAPPDATA%\418.extension\auth.json`, hors du dépôt : une copie de
l'extension n'emporte pas votre session.

---

## Les outils

Le modèle les appelle seul quand il en a besoin. Chaque appel apparaît dans le
fil sous forme de carte — **repliée par défaut**, cliquez pour voir la sortie.

Trois familles, et la différence n'est pas cosmétique :

| famille | ce que ça veut dire |
|---|---|
| **lecture** | sans effet sur le projet |
| **écriture** | `Ctrl+Z` les défait |
| **irréversible** | aucun retour arrière — 4 outils |

Les irréversibles — `revit_executer_code`, `revit_synchroniser`,
`revit_enregistrer`, `revit_exporter` — **demandent votre accord dans le fil**,
avec *Refuser* / *Accorder* / *Toujours*. Refuser est le premier au clavier :
le geste sûr doit être le plus facile.

Pas de réponse = refus. Pas d'interface pour demander = refus aussi.
**Et le verrou est côté serveur** : les routes `/418/` exigent un jeton de
session, donc le contourner en n'utilisant pas le volet ne marche pas non plus.

La couverture outil par outil est dans
[`lib/rvt/COUVERTURE.md`](../../lib/rvt/COUVERTURE.md).

### Bornes

- **5 tours d'outils** par message, puis le modèle doit répondre en texte.
- Sortie d'outil **tronquée à 6 000 caractères** avant renvoi.

---

## Le volet

**Texte en flux** — la réponse arrive mot à mot. Pendant l'attente, une bulle
« réfléchit… » avec le temps écoulé en dessous ; le temps reste affiché une
fois la réponse là.

**Markdown rendu** — gras, listes, code, tableaux. Les tableaux défilent dans
leur coin quand le volet est étroit.

**Raisonnement replié** — ce que le modèle se dit à lui-même, quand il
l'expose, apparaît dans un bloc à dérouler.

**Stop** interrompt en cours de route, y compris pendant un appel d'outil.

### Pièces jointes

**Glissez des fichiers sur le volet** : ils s'attachent au prochain message,
listés au-dessus de la saisie — un **×** retire chacun. **Ctrl+V** d'une
capture d'écran dans la saisie fait de même pour une image.

Le modèle ne les reçoit pas tous pareil :

| | ce qui part |
|---|---|
| **image** — png, jpg, gif, webp | l'image elle-même : le modèle la **voit**. Réduite à 1 568 px de côté long au-delà. Glissée depuis le disque, son chemin part aussi |
| **tout le reste** — dwg, pdf, ifc, xlsx… | son **chemin local**, en texte (« Fichiers joints (chemins locaux) : … »). Le modèle agit dessus avec ses outils, `revit_lier_dwg` par exemple — il ne lit pas le contenu |

Les images restent dans la conversation, mais seules celles des **3 derniers
messages** repartent à chaque tour ; les plus anciennes deviennent une ligne
« [image retirée de l'historique : …] ».

**Bornes** : 10 images par message, 20 Mo par image. Au-delà, le volet le dit
et n'attache pas. Un fichier dont l'hôte ne rend pas le chemin (runtime
WebView2 trop ancien, page hors Revit) est refusé avec un message — collez
alors son chemin à la main.

---

## Quand ça ne va pas

- **F12** ouvre les DevTools : console, réseau, inspecteur. C'est le premier
  endroit à regarder pour tout ce qui est web.
- `data/418.log` porte le côté Python — montage du volet, appels d'outils,
  OAuth. Cherchez `openarchi.volet`, `openarchi.outils`, `openarchi.oauth`.
- **Port 1455 occupé** à la connexion : un `codex login` ou un opencode tourne
  déjà. Fermez-le et refaites `/connect`.

---

## Pas encore là

- **56 outils sur 57 n'ont jamais tourné dans Revit** — c'est le risque n°1,
  pas une formalité ;
- la conversation ne survit pas à un rechargement de la page ;
- pas de coloration syntaxique dans les blocs de code.
