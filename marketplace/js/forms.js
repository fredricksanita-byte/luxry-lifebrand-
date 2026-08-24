// Intake forms: validate, write to the database, and fire the lead webhook.
// One module drives both the listing form and the request form; the page tells
// it which kind via data-form on the <form> element.

import { createListing, createRequest } from './data.js';
import { captureLead } from './leads.js';
import { STORAGE_TYPES } from './constants.js';

const form = document.querySelector('form[data-form]');
if (form) initForm(form);

function initForm(form) {
  const kind = form.dataset.form; // 'listing' | 'request'
  const box = form.querySelector('[data-storage-boxes]');
  if (box) {
    box.innerHTML = STORAGE_TYPES.map((s) => `
      <label class="check">
        <input type="checkbox" name="storage_types" value="${s.value}" />
        <span>${s.label}</span>
      </label>`).join('');
  }

  const status = form.querySelector('[data-status]');
  const submitBtn = form.querySelector('button[type="submit"]');

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    status.textContent = '';
    status.className = 'form-status';

    const fd = new FormData(form);
    const storage_types = fd.getAll('storage_types');
    const record = buildRecord(kind, fd, storage_types);

    const err = validate(kind, record);
    if (err) {
      status.textContent = err;
      status.classList.add('is-error');
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'Submitting…';
    try {
      if (kind === 'listing') await createListing(record);
      else await createRequest(record);

      // Non-blocking lead capture into GoHighLevel.
      captureLead(kind, record);

      form.reset();
      if (box) box.querySelectorAll('input:checked').forEach((i) => (i.checked = false));
      status.textContent = kind === 'listing'
        ? 'Thanks — your listing is in. It will appear in the directory shortly.'
        : "Thanks — your request is in. We'll match you with land as it's listed.";
      status.classList.add('is-success');
    } catch (ex) {
      console.error(ex);
      status.textContent = `Something went wrong: ${ex.message || ex}. Please try again.`;
      status.classList.add('is-error');
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = kind === 'listing' ? 'Post listing' : 'Post request';
    }
  });
}

function num(v) {
  if (v === null || v === undefined || String(v).trim() === '') return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

function buildRecord(kind, fd, storage_types) {
  const common = {
    title: (fd.get('title') || '').trim(),
    county: (fd.get('county') || '').trim(),
    state: (fd.get('state') || '').trim(),
    storage_types,
    description: (fd.get('description') || '').trim(),
    contact_name: (fd.get('contact_name') || '').trim(),
    contact_email: (fd.get('contact_email') || '').trim(),
    contact_phone: (fd.get('contact_phone') || '').trim(),
  };
  if (kind === 'listing') {
    return {
      ...common,
      acreage: num(fd.get('acreage')),
      price: num(fd.get('price')),
      price_unit: fd.get('price_unit') || 'total',
      address: (fd.get('address') || '').trim(),
    };
  }
  return {
    ...common,
    acreage_min: num(fd.get('acreage_min')),
    acreage_max: num(fd.get('acreage_max')),
    budget: num(fd.get('budget')),
    budget_unit: fd.get('budget_unit') || 'total',
  };
}

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

function validate(kind, r) {
  if (r.title.length < 3) return 'Please add a short title (at least 3 characters).';
  if (r.county.length < 2) return 'Please enter a county.';
  if (!EMAIL_RE.test(r.contact_email)) return 'Please enter a valid contact email.';
  if (kind === 'request' && r.acreage_min != null && r.acreage_max != null
      && r.acreage_min > r.acreage_max) {
    return 'Minimum acreage can’t be greater than maximum.';
  }
  return null;
}
