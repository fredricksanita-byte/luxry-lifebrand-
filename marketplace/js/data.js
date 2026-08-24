// Data access layer. Talks to Supabase when configured; otherwise serves the
// bundled seed data so every page works with no backend. The rest of the app
// imports only from here and never touches the network directly.

import { CONFIG, IS_DEMO } from './config.js';
import { SEED_LISTINGS } from './seed-data.js';

let _client = null;

// Lazily create the Supabase client. Imported from the CDN so there's no build
// step; swap for a bundled dependency if you add one.
async function client() {
  if (IS_DEMO) return null;
  if (_client) return _client;
  const { createClient } = await import('https://esm.sh/@supabase/supabase-js@2');
  _client = createClient(CONFIG.SUPABASE_URL, CONFIG.SUPABASE_ANON_KEY);
  return _client;
}

// ---- Reads ------------------------------------------------------------------

export async function fetchListings() {
  const db = await client();
  if (!db) {
    // Demo: shallow copy so callers can sort/filter freely.
    return { data: SEED_LISTINGS.map((r) => ({ ...r })), demo: true };
  }
  const { data, error } = await db
    .from('listings')
    .select('*')
    .eq('status', 'live')
    .order('created_at', { ascending: false });
  if (error) throw error;
  return { data: data || [], demo: false };
}

// ---- Writes -----------------------------------------------------------------

// Insert a landowner listing. Returns the created row (or a fake one in demo).
export async function createListing(record) {
  const payload = {
    ...record,
    tier: 'free',
    verified: false,
    status: CONFIG.AUTO_PUBLISH ? 'live' : 'pending',
  };
  const db = await client();
  if (!db) {
    return { ...payload, id: `demo-${Date.now()}`, created_at: new Date().toISOString() };
  }
  const { data, error } = await db.from('listings').insert(payload).select().single();
  if (error) throw error;
  return data;
}

// Insert a farmer request.
export async function createRequest(record) {
  const payload = {
    ...record,
    tier: 'free',
    status: CONFIG.AUTO_PUBLISH ? 'live' : 'pending',
  };
  const db = await client();
  if (!db) {
    return { ...payload, id: `demo-${Date.now()}`, created_at: new Date().toISOString() };
  }
  const { data, error } = await db.from('requests').insert(payload).select().single();
  if (error) throw error;
  return data;
}
