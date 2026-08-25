// Demo listings used when Supabase is not configured, so the directory renders
// live immediately. Once your database has real rows this is never touched.
// Shape matches the `listings` table. Seeded for New Jersey — the Garden State:
// South Jersey produce & cropland, Pinelands cranberry/blueberry, and the
// Hunterdon/Warren/Sussex horse-and-hay country to the northwest.

export const SEED_LISTINGS = [
  {
    id: 'seed-1',
    title: 'Refrigerated produce packing & cold storage',
    county: 'Cumberland', state: 'NJ',
    acreage: 4,
    storage_types: ['cold_storage', 'flat_storage'],
    price: 2600, price_unit: 'per_month',
    description:
      'Refrigerated packing house near Vineland with dock-height doors, forced-air coolers, and dry flat storage overflow. Built for produce, peppers, and greens. Available for the growing season or year-round.',
    contact_name: 'Maurice River Packing', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'premium', status: 'live', verified: true,
    created_at: '2026-08-10T14:00:00Z',
  },
  {
    id: 'seed-2',
    title: '140 tillable acres — vegetable & grain rotation',
    county: 'Salem', state: 'NJ',
    acreage: 140,
    storage_types: ['open_ground'],
    price: 210, price_unit: 'per_acre',
    description:
      'Prime South Jersey ground, irrigated, in a vegetable/corn/soybean rotation. Farmland-preserved. Long-term operator preferred; soil and yield history available.',
    contact_name: 'Cohansey Farms', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'featured', status: 'live', verified: true,
    created_at: '2026-08-14T09:30:00Z',
  },
  {
    id: 'seed-3',
    title: 'Cranberry bog + Pinelands flat storage',
    county: 'Burlington', state: 'NJ',
    acreage: 60,
    storage_types: ['open_ground', 'flat_storage'],
    price: 4800, price_unit: 'total',
    description:
      'Working cranberry bogs with reservoir and pump house in the Pine Barrens, plus a dry pole-frame storage building. Suits a berry grower or a preservation-minded lease.',
    contact_name: 'Wading River Growers', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'featured', status: 'live', verified: false,
    created_at: '2026-08-16T17:45:00Z',
  },
  {
    id: 'seed-4',
    title: 'Horse farm — 35 ac pasture + bank barn',
    county: 'Hunterdon', state: 'NJ',
    acreage: 35,
    storage_types: ['barn_shed', 'open_ground'],
    price: 1900, price_unit: 'per_month',
    description:
      'Fenced, rolling pasture with a restored bank barn, run-in sheds, and a frost-free hydrant. Hay ground included. Would consider boarding, grazing, or hay.',
    contact_name: 'K. Vroom', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'free', status: 'live', verified: false,
    created_at: '2026-08-18T12:00:00Z',
  },
  {
    id: 'seed-5',
    title: 'Cold storage for peaches & tree fruit',
    county: 'Gloucester', state: 'NJ',
    acreage: 1.5,
    storage_types: ['cold_storage'],
    price: 1500, price_unit: 'per_month',
    description:
      'Refrigerated room sized for peaches, apples, or nursery stock. Loading dock and three-phase power. Available August through spring; seasonal terms welcome.',
    contact_name: 'Mullica Hill Orchards', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'free', status: 'live', verified: false,
    created_at: '2026-08-20T08:15:00Z',
  },
  {
    id: 'seed-6',
    title: 'Bunker silage pad + dairy ground',
    county: 'Warren', state: 'NJ',
    acreage: 22,
    storage_types: ['bunker_silage', 'open_ground'],
    price: 3200, price_unit: 'total',
    description:
      'Concrete bunker silage pad with push-up wall and adjacent tillable ground in the northwest hills. Suits a dairy or beef operation needing seasonal forage storage.',
    contact_name: 'Pequest Valley Dairy', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'free', status: 'live', verified: false,
    created_at: '2026-08-21T15:30:00Z',
  },
  {
    id: 'seed-7',
    title: '25 acres blueberry ground — Hammonton',
    county: 'Atlantic', state: 'NJ',
    acreage: 25,
    storage_types: ['open_ground'],
    price: 300, price_unit: 'per_acre',
    description:
      'Established highbush blueberry acreage in the blueberry capital, with drip irrigation and sandy loam. Turnkey for the coming season; flexible term.',
    contact_name: 'Blue Comet Farm', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'free', status: 'live', verified: false,
    created_at: '2026-08-22T10:00:00Z',
  },
  {
    id: 'seed-8',
    title: 'Machine shed + 30 acres equestrian pasture',
    county: 'Monmouth', state: 'NJ',
    acreage: 30,
    storage_types: ['barn_shed', 'open_ground'],
    price: 165, price_unit: 'per_acre',
    description:
      'Fenced pasture with a 50x100 pole shed for equipment or hay, plus rural water. Convenient to the Freehold horse country. Grazing or hay considered.',
    contact_name: 'D. Ambrose', contact_email: 'demo@example.com', contact_phone: '',
    tier: 'free', status: 'live', verified: false,
    created_at: '2026-08-23T15:30:00Z',
  },
];
