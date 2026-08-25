# Land & Storage Marketplace — MVP

A county-searchable directory where **landowners** list farmland and grain
storage and **farmers** post what they're looking for. Every submission is
captured as a marketing lead (→ GoHighLevel). Built to deploy on **Vercel +
Supabase** free tiers.

This is **Phase 1** of the plan: data model → directory → intake forms → lead
capture → deploy. Paid tiers (Stripe) and automated verification are scaffolded
but intentionally deferred — see [Roadmap](#roadmap).

```
marketplace/
├─ index.html            # directory grid + filters (county, acreage, storage type)
├─ submit-listing.html   # landowner intake form
├─ submit-request.html   # farmer intake form
├─ css/app.css
├─ js/
│  ├─ config.js          # ← put your Supabase keys here
│  ├─ constants.js       # storage types, tiers, formatting (mirrors the DB enums)
│  ├─ seed-data.js       # demo listings (used only when no backend configured)
│  ├─ data.js            # Supabase reads/writes, with demo fallback
│  ├─ leads.js           # fires each submission to the lead webhook
│  ├─ directory.js       # load / filter / sort / render the grid
│  └─ forms.js           # validate + submit both intake forms
├─ db/schema.sql         # Postgres tables, enums, indexes, RLS policies
├─ api/lead-webhook.js   # Vercel function: forwards leads to GoHighLevel
├─ vercel.json
└─ .env.example
```

## Run it now (no backend)

Open `index.html` through any static server — it renders live from
`js/seed-data.js` and the forms simulate a submit. This is **demo mode** and is
automatic whenever Supabase keys are blank.

```bash
# from the marketplace/ directory
python3 -m http.server 5173      # then visit http://localhost:5173
```

> ES modules require `http://` — opening the file with `file://` won't load the
> scripts.

## Go live

### 1. Database (Supabase)

1. Create a project at [supabase.com](https://supabase.com) (free tier).
2. Open **SQL Editor**, paste the contents of [`db/schema.sql`](db/schema.sql),
   and run it. This creates the `listings` and `requests` tables, enums,
   indexes, and row-level-security policies.
3. Grab **Project Settings → API** → `Project URL` and `anon public` key.

### 2. Wire the keys

Edit [`js/config.js`](js/config.js):

```js
SUPABASE_URL: 'https://YOUR-PROJECT.supabase.co',
SUPABASE_ANON_KEY: 'YOUR-ANON-KEY',
```

(The anon key is meant to be public — RLS is what protects your data. Prefer
not committing it? Inject `window.__ENV` from a small inline script at deploy
instead; `config.js` reads that first.)

The demo banner disappears and the directory now reads from your database.

### 3. Lead capture (GoHighLevel)

1. In GoHighLevel, create an **inbound webhook** (or a workflow with a webhook
   trigger) and copy its URL.
2. Set `GHL_WEBHOOK_URL` in your Vercel project's environment variables.
3. Every listing and request submission now POSTs to `api/lead-webhook.js`,
   which forwards a tagged contact (`landowner` / `farmer`, plus county and
   listing title) into GHL. Adjust the field mapping in that file to match your
   workflow's custom fields.

Lead capture is **non-blocking** — if the webhook is down, the listing still
saves.

### 4. Deploy (Vercel)

> **Set the Root Directory to `marketplace`.** This is the one setting that
> matters. The app lives in a subfolder and the repo root is an unrelated site
> with heavy build dependencies — if you deploy from the root you get a 404 (no
> `index.html` at the root) or a failed build (Vercel installs the root
> `package.json`). Pointing Vercel at `marketplace/` gives it a plain static
> site plus the `api/` function, and it works even before you add Supabase keys.

**Vercel dashboard:** New Project → import this repo →
**Root Directory → Edit → select `marketplace`** → Framework Preset **Other** →
Deploy. Add `GHL_WEBHOOK_URL` (and optionally your Supabase vars) under
**Settings → Environment Variables**.

**Vercel CLI:**

```bash
npm i -g vercel
cd marketplace          # run from inside the folder so it becomes the root
vercel
```

`api/lead-webhook.js` deploys automatically as a serverless function.

**Netlify:** set **Base directory** to `marketplace`, leave the build command
empty, set the publish directory to `.`, and move `api/lead-webhook.js` to
`netlify/functions/` (same env var).

#### If the deployed page is blank or 404s
- **404 at the root URL** → Root/Base Directory isn't set to `marketplace`.
- **Build failed** → same cause: Vercel is building the repo root. Set the root
  directory, or set Framework Preset to **Other** with an empty build command.
- **Grid is empty but page loads** → you added Supabase keys but the tables are
  empty or RLS isn't applied. Re-run `db/schema.sql`. With *no* keys the page
  shows the sample listings (demo mode), so an empty grid means it reached the
  database and found nothing live.

## Admin: moderation, tiers, verification

None of these are exposed to the public — RLS blocks anon updates. Do them from
the Supabase dashboard (or a script using the **service-role** key):

- **Manual review queue** — set `AUTO_PUBLISH: false` in `config.js`. New rows
  land as `status = 'pending'` and stay hidden until you flip them to `'live'`.
- **Verified badge** — check the listing's private `address` against a public
  tax record, then set `verified = true`. The ✓ Verified badge appears on the
  card. Keep this manual until volume forces automation.
- **Tiers** — set `tier` to `featured` or `premium` to float a listing to the
  top of the grid with a badge. Sort order lives in `js/directory.js`
  (`sortByTier`).

## Roadmap

- **Stripe Checkout** for Featured/Premium. Sequence this *after* you have
  listings to sell placement against. The `tier` column, badges, and
  tier-weighted sort are already in place, so this is a checkout flow + a
  webhook that flips `tier` — no schema change needed.
- **Automated verification** once manual review doesn't scale.
- **Saved searches / alerts** off the `requests` table to notify farmers when
  matching land is listed.

## Data model

Two tables, defined in [`db/schema.sql`](db/schema.sql). Highlights:

| field | listings | requests | notes |
|---|---|---|---|
| county / state | ✓ | ✓ | primary filter |
| acreage | ✓ | min/max | |
| storage_types | ✓ (array) | ✓ (array) | enum: grain_bin, flat_storage, bunker_silage, cold_storage, barn_shed, open_ground |
| price / budget | ✓ | ✓ | with unit: total / per_acre / per_month / per_bushel |
| contact_* | ✓ | ✓ | email required |
| tier | ✓ | ✓ | free / featured / premium — admin only |
| status | ✓ | ✓ | pending / live / archived / rejected |
| verified | ✓ | — | admin only, manual |

RLS lets the public **read** live rows and **insert** free/unverified rows only;
everything else needs the service role.
