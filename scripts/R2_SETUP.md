# R2_SETUP — héberger les vidéos pour Buffer (15 min, une seule fois)

> **Pourquoi :** Buffer n'accepte pas un fichier vidéo local dans son API :
> il lui faut une **URL publique**. Cloudflare R2 offre 10 Go gratuits et
> ne facture pas la sortie. On y dépose la vidéo, Buffer la télécharge.
>
> **Ce que tu fais ici :** créer le compte + le bucket + les clés.
> **Ce que je fais ensuite :** `scripts/upload_r2.py` envoie le fichier et me
> rend l'URL publique, que je donne à Buffer.

---

## 1. Créer le compte et activer R2

1. Va sur **dash.cloudflare.com** → crée un compte (gratuit).
2. Dans le menu de gauche : **R2 Object Storage** → *Enable R2*.
   - R2 demande une carte bancaire **même pour l'offre gratuite** (anti-abus).
   - Le palier gratuit : 10 Go stockés, 1 million d'écritures/mois, sortie gratuite.
   - On restera très en dessous : une vidéo fait ~13 Mo.

## 2. Créer le bucket

1. **R2 → Create bucket** → nom : `quantix-videos` → région *Automatic*.
2. Ouvre le bucket → onglet **Settings**.
3. Section **Public access** → *Connect a public URL* (ou *Allow Access* sur
   `r2.dev`). Cloudflare te donne une URL du type :
   ```
   https://pub-xxxxxxxxxxxxxxxx.r2.dev
   ```
   **Copie-la** : c'est `R2_PUBLIC_BASE`.

> Le `r2.dev` public est parfait pour tester. Pour la production, un domaine
> perso branché sur le bucket est plus « propre » (et plus rapide), mais pas
> obligatoire.

## 3. Créer les clés API

1. **R2 → Manage R2 API Tokens → Create API token**.
2. Permission : **Object Read & Write**, portée : **ce bucket uniquement**.
3. Cloudflare affiche une seule fois :
   - **Access Key ID** → `R2_ACCESS_KEY_ID`
   - **Secret Access Key** → `R2_SECRET_ACCESS_KEY`
4. Le **Account ID** est visible en haut à droite du tableau de bord R2
   (ou dans *Overview → Account ID*) → `R2_ACCOUNT_ID`.

## 4. Remplir le `.env`

Copie `.env.example` en `.env` à la racine, puis renseigne les 5 valeurs :

```dotenv
R2_ACCOUNT_ID=abcdef0123456789
R2_ACCESS_KEY_ID=xxxxxxxxxxxxxxxxxxxxxxxx
R2_SECRET_ACCESS_KEY=yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy
R2_BUCKET=quantix-videos
R2_PUBLIC_BASE=https://pub-xxxxxxxxxxxxxxxx.r2.dev
```

## 5. Tester

```powershell
py scripts\upload_r2.py --file 03-exports\003_eva_v1.mp4
```

Si tu vois `HTTP 200 — envoi termine` puis une URL, c'est bon : cette URL peut
être programmée dans Buffer.

---

## Dépannage

| Message | Cause | Solution |
|---|---|---|
| `HTTP 403 SignatureDoesNotMatch` | clé secrète ou Account ID faux | revérifier le `.env`, régénérer le token |
| `HTTP 404 NoSuchBucket` | nom de bucket différent | mettre le nom exact dans `R2_BUCKET` |
| `HTTP 400` | objet trop gros ou chemin invalide | garder des noms sans espaces/accents |
| URL publique renvoie 404 | bucket non public | réactiver *Public access* dans Settings |

## Sécurité

- Le `.env` contient un secret : ne jamais le partager ni le publier.
- Le token peut être révoqué à tout moment dans Cloudflare (Manage API Tokens).
- Ce token ne donne accès qu'à **ce bucket**, pas à tout le compte.
