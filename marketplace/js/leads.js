// Fire every intake submission into the lead pipeline (→ GoHighLevel).
// This is deliberately best-effort and non-blocking: a webhook hiccup must
// never stop a listing/request from being saved. We POST to our own serverless
// function, which holds the real GHL webhook URL server-side.

import { CONFIG, IS_DEMO } from './config.js';

export async function captureLead(kind, record) {
  const lead = {
    kind, // 'listing' | 'request'
    name: record.contact_name || '',
    email: record.contact_email || '',
    phone: record.contact_phone || '',
    county: record.county || '',
    state: record.state || '',
    title: record.title || '',
    source: 'land-storage-directory',
    submitted_at: new Date().toISOString(),
  };

  if (IS_DEMO) {
    console.info('[demo] lead captured (not sent):', lead);
    return { ok: true, demo: true };
  }

  try {
    const res = await fetch(CONFIG.LEAD_WEBHOOK_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(lead),
      keepalive: true,
    });
    return { ok: res.ok };
  } catch (err) {
    console.warn('lead capture failed (non-fatal):', err);
    return { ok: false, error: String(err) };
  }
}
