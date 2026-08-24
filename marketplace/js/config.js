// -----------------------------------------------------------------------------
// Runtime configuration.
//
// These are PUBLIC values (the Supabase anon key is safe to ship to the browser
// — row-level security is what protects your data, not this key). Set them by
// editing this file, or at deploy time inject a global before this loads:
//
//   <script>window.__ENV = { SUPABASE_URL: "...", SUPABASE_ANON_KEY: "..." }</script>
//
// If SUPABASE_URL is left blank the app runs in DEMO mode: the directory renders
// from local seed data and forms simulate a submit. That's why this page works
// live with zero backend — wire the keys in when your Supabase project is ready.
// -----------------------------------------------------------------------------
const ENV = (typeof window !== 'undefined' && window.__ENV) || {};

export const CONFIG = {
  SUPABASE_URL: ENV.SUPABASE_URL || '',
  SUPABASE_ANON_KEY: ENV.SUPABASE_ANON_KEY || '',

  // Where the intake forms POST lead data so it can be forwarded to
  // GoHighLevel. Defaults to the bundled serverless function. You can also set
  // it to a GHL inbound webhook URL directly, but the function keeps the URL
  // server-side and lets you add retries/mapping.
  LEAD_WEBHOOK_URL: ENV.LEAD_WEBHOOK_URL || '/api/lead-webhook',

  // Set false to require manual approval: new submissions land as `pending`
  // and won't show in the directory until you flip them to `live`.
  AUTO_PUBLISH: ENV.AUTO_PUBLISH !== undefined ? ENV.AUTO_PUBLISH : true,
};

export const IS_DEMO = !CONFIG.SUPABASE_URL || !CONFIG.SUPABASE_ANON_KEY;
