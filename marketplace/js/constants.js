// Shared vocabulary. Keep these enum values in lockstep with db/schema.sql.

export const STORAGE_TYPES = [
  { value: 'grain_bin',    label: 'Grain bins / silos' },
  { value: 'flat_storage', label: 'Flat / warehouse storage' },
  { value: 'bunker_silage',label: 'Bunker / silage' },
  { value: 'cold_storage', label: 'Cold storage' },
  { value: 'barn_shed',    label: 'Barn / machine shed' },
  { value: 'open_ground',  label: 'Open ground / cropland lease' },
];

export const STORAGE_LABEL = Object.fromEntries(
  STORAGE_TYPES.map((s) => [s.value, s.label])
);

export const PRICE_UNITS = [
  { value: 'total',      label: 'total' },
  { value: 'per_acre',   label: '/ acre' },
  { value: 'per_month',  label: '/ month' },
  { value: 'per_bushel', label: '/ bushel' },
];

export const PRICE_UNIT_LABEL = Object.fromEntries(
  PRICE_UNITS.map((u) => [u.value, u.label])
);

export const TIER_RANK = { premium: 3, featured: 2, free: 1 };

export const TIER_BADGE = {
  premium:  { label: 'Premium',  className: 'badge badge--premium' },
  featured: { label: 'Featured', className: 'badge badge--featured' },
};

export function money(value, unit) {
  if (value === null || value === undefined || value === '') return null;
  const n = Number(value);
  if (!Number.isFinite(n)) return null;
  const formatted = n.toLocaleString('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: n % 1 === 0 ? 0 : 2,
  });
  const suffix = unit && unit !== 'total' ? ` ${PRICE_UNIT_LABEL[unit] || ''}`.trimEnd() : '';
  return formatted + suffix;
}
