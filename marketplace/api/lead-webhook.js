// Vercel serverless function: receive an intake lead from the browser and
// forward it into GoHighLevel's inbound webhook to start the nurture sequence.
//
// Why server-side: keeps the GHL webhook URL out of the page source, lets you
// remap fields to whatever your GHL workflow expects, and gives you one place
// to add retries/logging. The browser only ever talks to this endpoint.
//
// Env vars (set in Vercel project settings):
//   GHL_WEBHOOK_URL  — your GoHighLevel inbound webhook / trigger URL (required)
//
// Deploys automatically at /api/lead-webhook on Vercel. No config needed.

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const target = process.env.GHL_WEBHOOK_URL;
  if (!target) {
    // Not configured yet — accept the lead so the form still succeeds, but make
    // it visible in logs that nothing was forwarded.
    console.warn('GHL_WEBHOOK_URL is not set — lead accepted but not forwarded.');
    return res.status(202).json({ ok: true, forwarded: false });
  }

  // Body may arrive parsed (Vercel) or as a raw string; handle both.
  let lead = req.body;
  if (typeof lead === 'string') {
    try { lead = JSON.parse(lead); } catch { lead = {}; }
  }
  lead = lead || {};

  // Map to a GHL-friendly contact shape. Adjust to match your workflow's
  // expected custom fields.
  const payload = {
    name: lead.name || '',
    email: lead.email || '',
    phone: lead.phone || '',
    source: lead.source || 'land-storage-directory',
    tags: [lead.kind === 'listing' ? 'landowner' : 'farmer', 'directory-lead'],
    customField: {
      lead_kind: lead.kind || '',
      county: lead.county || '',
      state: lead.state || '',
      listing_title: lead.title || '',
      submitted_at: lead.submitted_at || new Date().toISOString(),
    },
  };

  try {
    const r = await fetch(target, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!r.ok) {
      console.error('GHL forward failed:', r.status, await safeText(r));
      return res.status(502).json({ ok: false, forwarded: false, status: r.status });
    }
    return res.status(200).json({ ok: true, forwarded: true });
  } catch (err) {
    console.error('GHL forward error:', err);
    return res.status(502).json({ ok: false, forwarded: false, error: String(err) });
  }
}

async function safeText(r) {
  try { return await r.text(); } catch { return ''; }
}
