# CniScan – API 2 : guide d'intégration

L'API 2 lit une pièce d'identité (CNI, passeport, titre de séjour) et renvoie les informations trouvées.
**CniScan ne conserve rien** : les fichiers restent en mémoire le temps de la lecture, puis sont oubliés.

## Ce que vous recevez de CniScan

| Élément | Exemple |
|---|---|
| Adresse de l'API | `https://<backend-cniscan>/api2/extract` |
| Clé API (secrète) | `cs_live_...` |
| Documentation interactive | `https://<backend-cniscan>/api2/docs` |

La clé doit rester **côté serveur**. Ne la mettez jamais dans une page web ou une application mobile.

## Limites

| Limite | Valeur actuelle | Si elle est dépassée |
|---|---|---|
| Appels par minute, **par clé API** | 30 | Erreur `429`, réessayer après `Retry-After` secondes (60) |
| Taille d'un fichier (recto ou verso) | 10 Mo | Erreur `413` |
| Pages d'un PDF | 2 | Erreur `400` |
| Taille d'une image | 40 millions de pixels | Erreur `400` |
| Formats acceptés | JPEG, PNG, PDF | Erreur `400` |
| Temps de réponse | quelques secondes par scan ; prévoir un délai d'attente de 60 s côté client | — |

Besoin d'une limite plus haute ? Demandez-la à l'équipe CniScan.

## Appel

`POST /api2/extract` — envoi en `multipart/form-data`

| Champ | Obligatoire | Contenu |
|---|---|---|
| `recto` | oui | Photo JPEG/PNG ou PDF (2 pages max), 10 Mo max |
| `verso` | non | Verso de la pièce (conseillé pour les CNI : la bande MRZ y est souvent) |

En-tête obligatoire : `X-API-Key: <votre clé>`

### Exemple (Python)

```python
import requests

reponse = requests.post(
    "https://<backend-cniscan>/api2/extract",
    headers={"X-API-Key": "cs_live_..."},
    files={
        "recto": ("recto.jpg", open("recto.jpg", "rb"), "image/jpeg"),
        "verso": ("verso.jpg", open("verso.jpg", "rb"), "image/jpeg"),  # facultatif
    },
    timeout=60,
)
reponse.raise_for_status()
resultat = reponse.json()
nom = resultat["champs"]["nom"]["valeur"] if resultat["champs"]["nom"] else None
```

### Exemple (cURL)

```bash
curl -X POST "https://<backend-cniscan>/api2/extract" \
  -H "X-API-Key: cs_live_..." \
  -F "recto=@recto.jpg" -F "verso=@verso.jpg"
```

## Réponse (200)

```json
{
  "type_document": "passeport",
  "champs": {
    "nom":             { "valeur": "ERIKSSON",   "source": "mrz", "a_verifier": false },
    "prenoms":         { "valeur": "ANNA MARIA", "source": "mrz", "a_verifier": true },
    "numero":          { "valeur": "L898902C3",  "source": "mrz", "a_verifier": false },
    "nationalite":     { "valeur": "UTO",        "source": "mrz", "a_verifier": false },
    "pays_emission":   { "valeur": "UTO",        "source": "mrz", "a_verifier": false },
    "sexe":            { "valeur": "F",          "source": "mrz", "a_verifier": false },
    "date_naissance":  { "valeur": "1974-08-12", "source": "mrz", "a_verifier": false },
    "lieu_naissance":  null,
    "profession":      null,
    "date_delivrance": null,
    "date_expiration": { "valeur": "2012-04-15", "source": "mrz", "a_verifier": false }
  },
  "mrz_lue": true,
  "mrz_valide": true,
  "alertes": ["Le document est expiré.", "Champs non lus, à saisir : lieu_naissance."]
}
```

- `type_document` : `cni`, `passeport`, `carte_sejour`, `autre` ou `null`.
- Chaque champ vaut `null` s'il n'a pas été lu, sinon :
  - `valeur` : dates au format `AAAA-MM-JJ`, pays au format ISO à 3 lettres (`BFA`, `CIV`…), noms en majuscules ;
  - `source` : `mrz` (bande codée, vérifiée par ses chiffres de contrôle), `ia` (lecture de l'image) ou `regles` (lecture des CNI burkinabè) ;
  - `a_verifier` : `true` quand une personne doit contrôler la valeur.
- `alertes` : messages à afficher à l'utilisateur (document expiré, champs manquants, MRZ mal lue…).

## Erreurs

| Code | Signification | Que faire |
|---|---|---|
| 400 | Le fichier n'est pas une image JPEG/PNG ou un PDF valide | Renvoyer un bon fichier |
| 401 | Clé API manquante, invalide ou désactivée | Vérifier l'en-tête `X-API-Key` |
| 413 | Fichier trop lourd (10 Mo maximum) | Réduire la photo |
| 422 | Document illisible | Reprendre une photo plus nette |
| 429 | Trop de requêtes (30 par minute par défaut) | Attendre `Retry-After` secondes |
| 500 | Erreur interne | Réessayer plus tard |

Le corps d'une erreur est toujours `{"detail": "message lisible"}`.

---

## Côté CniScan (administration)

### Variables d'environnement (Render)

| Variable | Rôle | Par défaut |
|---|---|---|
| `GROQ_API_KEY` | Clé Groq (déjà utilisée par l'API 1) | — |
| `GROQ_MODELE_VISION` | Modèle Groq qui lit l'image | `qwen/qwen3.8-27b` |
| `API2_IA_ACTIVEE` | `false` pour couper l'IA (MRZ + règles seulement) | `true` |
| `API2_LIMITE_PAR_MINUTE` | Requêtes maximum par minute et par clé | `30` |
| `TESSERACT_CMD` | Chemin de Tesseract si non trouvé automatiquement | — |

### Modifier les limites

| Limite | Modifiable ? | Où et comment |
|---|---|---|
| Appels par minute et par clé (30) | **Oui, sans toucher au code** | Render → service backend → **Environment** → variable `API2_LIMITE_PAR_MINUTE` (ex. `60`) → **Save Changes**. Le service redémarre et la nouvelle limite s'applique à **toutes** les clés. |
| Activer / couper l'IA | **Oui, sans toucher au code** | Même endroit, variable `API2_IA_ACTIVEE` (`true` ou `false`). |
| Modèle d'IA utilisé | **Oui, sans toucher au code** | Même endroit, variable `GROQ_MODELE_VISION`. |
| Taille max d'un fichier (10 Mo) | Seulement dans le code | `BACKEND/app/api2/pretraitement.py`, constante `TAILLE_MAX`, puis redéploiement. |
| Pages max d'un PDF (2) | Seulement dans le code | Même fichier, constante `PAGES_PDF_MAX`. |
| Taille max d'une image (40 Mpx) | Seulement dans le code | Même fichier, constante `PIXELS_MAX`. |
| Délais internes (IA 30 s, OCR 30 s / 15 s) | Seulement dans le code | `BACKEND/app/api2/ia.py` (`timeout=30`) et `BACKEND/app/api2/ocr.py`. |

À savoir :
- La limite par minute est la **même pour tous les clients** : on ne peut pas encore donner une limite différente à chaque clé.
- Le compteur de la limite est gardé en mémoire : il repart à zéro à chaque redémarrage du serveur.
- Le compte Groq a aussi ses propres limites (requêtes par minute et par jour, selon l'offre). Si elles sont atteintes, l'IA ne répond plus et l'API 2 continue avec la MRZ et les règles seulement.

### Créer une clé pour un client

Dans le Shell de Render (ou en local, dans `BACKEND`) :

```bash
python scripts/creer_cle_api.py "Nom de la solution"
```

La clé n'est affichée qu'une fois. Le super admin peut aussi passer par l'API :
`POST /admin/cles-api` (créer), `GET /admin/cles-api` (liste et nombre d'appels),
`PUT /admin/cles-api/{id}/statut` avec `{"actif": false}` (couper une clé).

### Ce qui est enregistré

Seulement un compteur par appel : clé utilisée, API, code de réponse, durée. Aucune image, aucun nom, aucun numéro.
