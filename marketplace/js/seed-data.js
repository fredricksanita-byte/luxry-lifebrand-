// Demo listings used when Supabase is not configured, so the directory renders
// live immediately. Once your database has real rows this is never touched.
// Shape matches the `listings` table.

export const SEED_LISTINGS = [
  {
    id: 'seed-1',
    title: '18,000-bu grain bin site w/ dryer',
    county: 'McLean', state: 'IL',
    acreage: 3.5,
    storage_types: ['grain_bin', 'flat_storage'],
    price: 950, price_unit: 'per_month',
    description:
      'Two 9,000-bushel bins with aeration, a continuous-flow dryer, and a paved truck scale approach. Rail spur 4 miles. Available for the coming harvest season.',
    contact_name: 'R. Halvorsen', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'premium', status: 'live', verified: true,
    created_at: '2026-08-10T14:00:00Z',
  },
  {
    id: 'seed-2',
    title: '120 tillable acres — corn/bean rotation',
    county: 'Story', state: 'IA',
    acreage: 120,
    storage_types: ['open_ground'],
    price: 285, price_unit: 'per_acre',
    description:
      'Class A black dirt, tiled, cash-rent lease. Long-term operator preferred. Soil test data available on request.',
    contact_name: 'Prairie Land Co.', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'featured', status: 'live', verified: true,
    created_at: '2026-08-14T09:30:00Z',
  },
  {
    id: 'seed-3',
    title: 'Flat storage warehouse — 40,000 bu',
    county: 'Kossuth', state: 'IA',
    acreage: 2,
    storage_types: ['flat_storage', 'barn_shed'],
    price: 1400, price_unit: 'per_month',
    description:
      'Dry, insulated flat storage building with drive-through doors and a portable auger. Good for grain, beans, or equipment overflow.',
    contact_name: 'J. Wenzel', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'featured', status: 'live', verified: false,
    created_at: '2026-08-16T17:45:00Z',
  },
  {
    id: 'seed-4',
    title: 'Bunker silage pad + feedlot ground',
    county: 'Dodge', state: 'NE',
    acreage: 8,
    storage_types: ['bunker_silage', 'open_ground'],
    price: 2200, price_unit: 'total',
    description:
      'Concrete bunker silage pad with push-up wall, plus adjacent ground. Suits a dairy or cattle operation needing seasonal forage storage.',
    contact_name: 'Elkhorn Cattle', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'free', status: 'live', verified: false,
    created_at: '2026-08-18T12:00:00Z',
  },
  {
    id: 'seed-5',
    title: 'Cold storage — 6,000 sq ft, refrigerated',
    county: 'Kent', state: 'MI',
    acreage: 1.2,
    storage_types: ['cold_storage'],
    price: 1800, price_unit: 'per_month',
    description:
      'Refrigerated storage suited to produce, apples, or seed. Loading dock, three-phase power. Available October through spring.',
    contact_name: 'Ridge Orchards', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'free', status: 'live', verified: false,
    created_at: '2026-08-20T08:15:00Z',
  },
  {
    id: 'seed-6',
    title: 'Machine shed + 40 acres pasture',
    county: 'McLean', state: 'IL',
    acreage: 40,
    storage_types: ['barn_shed', 'open_ground'],
    price: 175, price_unit: 'per_acre',
    description:
      'Fenced pasture with a 60x100 pole shed. Rural water hookup. Flexible term, would consider grazing or hay.',
    contact_name: 'D. Ambrose', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'free', status: 'live', verified: false,
    created_at: '2026-08-21T15:30:00Z',
  },
];
