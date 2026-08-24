-- =============================================================================
-- Land & Storage Marketplace — Supabase / Postgres schema (v1)
-- =============================================================================
-- Two public-facing tables:
--   listings  — landowners advertising land / grain storage capacity
--   requests  — farmers looking for land / storage
--
-- Design notes
--   * `tier` drives sort order and badge display (free < featured < premium).
--   * `status` gives you an optional manual review queue. Set the default to
--     'live' for zero-friction v1, or 'pending' if you want to approve first.
--   * `verified` is flipped by hand after you check a public tax record against
--     the listing address. Never expose a write path to it from the public form.
--   * RLS: anyone may INSERT (public intake) and may SELECT only rows that are
--     live + not hidden. All updates/deletes require the service role (admin).
--
-- Apply with:  supabase db reset   (local)  or paste into the SQL editor.
-- =============================================================================

-- ---- Enums ------------------------------------------------------------------
do $$ begin
  create type listing_tier as enum ('free', 'featured', 'premium');
exception when duplicate_object then null; end $$;

do $$ begin
  create type listing_status as enum ('pending', 'live', 'archived', 'rejected');
exception when duplicate_object then null; end $$;

do $$ begin
  create type storage_type as enum (
    'grain_bin',        -- on-farm grain bins / silos
    'flat_storage',     -- flat / warehouse grain storage
    'bunker_silage',    -- bunker or pile silage
    'cold_storage',     -- refrigerated / cold storage
    'barn_shed',        -- barn, machine shed, pole building
    'open_ground'       -- bare ground / cropland lease, no structure
  );
exception when duplicate_object then null; end $$;

-- ---- Listings (landowner side) ---------------------------------------------
create table if not exists public.listings (
  id             uuid primary key default gen_random_uuid(),
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),

  -- Core searchable fields (per plan doc)
  title          text        not null check (char_length(title) between 3 and 120),
  county         text        not null check (char_length(county) between 2 and 80),
  state          text        not null default '' check (char_length(state) <= 40),
  acreage        numeric(10,2)        check (acreage is null or acreage >= 0),
  storage_types  storage_type[] not null default '{}',
  price          numeric(12,2)        check (price is null or price >= 0),
  price_unit     text        not null default 'total'   -- 'total' | 'per_acre' | 'per_month' | 'per_bushel'
                              check (price_unit in ('total','per_acre','per_month','per_bushel')),
  description    text        not null default '' check (char_length(description) <= 4000),
  address        text        not null default '' check (char_length(address) <= 240),

  -- Contact
  contact_name   text        not null default '' check (char_length(contact_name) <= 120),
  contact_email  text        not null check (contact_email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
  contact_phone  text        not null default '' check (char_length(contact_phone) <= 40),

  -- Monetization / moderation (admin-controlled)
  tier           listing_tier   not null default 'free',
  status         listing_status not null default 'live',
  verified       boolean        not null default false,
  featured_until timestamptz
);

-- ---- Requests (farmer side) -------------------------------------------------
create table if not exists public.requests (
  id             uuid primary key default gen_random_uuid(),
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),

  title          text        not null check (char_length(title) between 3 and 120),
  county         text        not null check (char_length(county) between 2 and 80),
  state          text        not null default '' check (char_length(state) <= 40),
  acreage_min    numeric(10,2)        check (acreage_min is null or acreage_min >= 0),
  acreage_max    numeric(10,2)        check (acreage_max is null or acreage_max >= 0),
  storage_types  storage_type[] not null default '{}',
  budget         numeric(12,2)        check (budget is null or budget >= 0),
  budget_unit    text        not null default 'total'
                              check (budget_unit in ('total','per_acre','per_month','per_bushel')),
  description    text        not null default '' check (char_length(description) <= 4000),

  contact_name   text        not null default '' check (char_length(contact_name) <= 120),
  contact_email  text        not null check (contact_email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
  contact_phone  text        not null default '' check (char_length(contact_phone) <= 40),

  tier           listing_tier   not null default 'free',
  status         listing_status not null default 'live'
);

-- ---- Indexes ----------------------------------------------------------------
create index if not exists listings_county_idx  on public.listings (lower(county));
create index if not exists listings_status_idx  on public.listings (status);
create index if not exists listings_sort_idx    on public.listings (tier, created_at desc);
create index if not exists listings_storage_idx on public.listings using gin (storage_types);

create index if not exists requests_county_idx  on public.requests (lower(county));
create index if not exists requests_status_idx  on public.requests (status);
create index if not exists requests_sort_idx    on public.requests (tier, created_at desc);
create index if not exists requests_storage_idx on public.requests using gin (storage_types);

-- ---- updated_at trigger -----------------------------------------------------
create or replace function public.touch_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end $$;

drop trigger if exists listings_touch on public.listings;
create trigger listings_touch before update on public.listings
  for each row execute function public.touch_updated_at();

drop trigger if exists requests_touch on public.requests;
create trigger requests_touch before update on public.requests
  for each row execute function public.touch_updated_at();

-- =============================================================================
-- Row Level Security
-- =============================================================================
alter table public.listings enable row level security;
alter table public.requests enable row level security;

-- Public can read only live rows.
drop policy if exists listings_public_read on public.listings;
create policy listings_public_read on public.listings
  for select using (status = 'live');

drop policy if exists requests_public_read on public.requests;
create policy requests_public_read on public.requests
  for select using (status = 'live');

-- Public can submit (INSERT). The WITH CHECK clause hard-caps what a public
-- submitter may set: no self-promotion to a paid tier, no self-verification,
-- and status pinned to the intake default. Admin (service role) bypasses RLS.
drop policy if exists listings_public_insert on public.listings;
create policy listings_public_insert on public.listings
  for insert with check (
    tier = 'free'
    and verified = false
    and status in ('live', 'pending')
  );

drop policy if exists requests_public_insert on public.requests;
create policy requests_public_insert on public.requests
  for insert with check (
    tier = 'free'
    and status in ('live', 'pending')
  );

-- Note: no public UPDATE/DELETE policies exist, so those are denied for the
-- anon/auth roles by default. Moderation, tier changes, and verification all
-- happen with the service-role key (server side or Supabase dashboard).
