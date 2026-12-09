import type { BloodBank } from '../types/bloodBank';

/**
 * Deterministic demonstration blood banks (Pune & Mumbai regions for city/pincode & GPS mock testing).
 * All entries are clearly marked as demonstration records and do NOT represent live availability.
 */
const now = Date.now();
const hoursAgo = (h: number) => new Date(now - h * 60 * 60 * 1000).toISOString();

export const INITIAL_MOCK_BLOOD_BANKS: BloodBank[] = [
  {
    id: 1,
    name: 'Civic Care Central Blood Bank (Demo)',
    address: '14 Health Avenue, Shivajinagar, Pune, Maharashtra 411005',
    phone: '+91-20-5550101',
    latitude: 18.5308,
    longitude: 73.8475,
    is_active: true,
    stock_last_updated_at: hoursAgo(2),
    created_at: hoursAgo(720),
    updated_at: hoursAgo(2),
  },
  {
    id: 2,
    name: 'Mercy Cross Regional Blood Centre (Demo)',
    address: '88 Residency Road, Camp, Pune, Maharashtra 411001',
    phone: '+91-20-5550102',
    latitude: 18.5167,
    longitude: 73.8794,
    is_active: true,
    stock_last_updated_at: hoursAgo(6),
    created_at: hoursAgo(680),
    updated_at: hoursAgo(6),
  },
  {
    id: 3,
    name: 'Westside Community Blood Bank (Demo)',
    address: '204 Paud Road, Kothrud, Pune, Maharashtra 411038',
    phone: '+91-20-5550103',
    latitude: 18.5074,
    longitude: 73.8077,
    is_active: true,
    stock_last_updated_at: hoursAgo(30), // > 24h to demonstrate "MAY BE OUTDATED"
    created_at: hoursAgo(600),
    updated_at: hoursAgo(30),
  },
  {
    id: 4,
    name: 'Northgate Medical Blood Hub (Demo)',
    address: '45 Airport Road, Viman Nagar, Pune, Maharashtra 411014',
    phone: '+91-20-5550104',
    latitude: 18.5679,
    longitude: 73.9143,
    is_active: true,
    stock_last_updated_at: hoursAgo(1),
    created_at: hoursAgo(500),
    updated_at: hoursAgo(1),
  },
  {
    id: 5,
    name: 'Pimpri Valley Blood Trust (Demo)',
    address: '19 Industrial Estate Road, Pimpri, Pune, Maharashtra 411018',
    phone: '+91-20-5550105',
    latitude: 18.6298,
    longitude: 73.7997,
    is_active: true,
    stock_last_updated_at: hoursAgo(42), // > 24h outdated
    created_at: hoursAgo(450),
    updated_at: hoursAgo(42),
  },
  {
    id: 6,
    name: 'Southfield Inactive Blood Unit (Demo)',
    address: '77 Katraj Bypass, Katraj, Pune, Maharashtra 411046',
    phone: '+91-20-5550106',
    latitude: 18.4529,
    longitude: 73.8652,
    is_active: false, // Inactive bank: excluded from public search
    stock_last_updated_at: hoursAgo(5),
    created_at: hoursAgo(400),
    updated_at: hoursAgo(12),
  },
  {
    id: 7,
    name: 'Harbor City Blood Bank (Demo)',
    address: '302 Marine Drive Annex, Fort, Mumbai, Maharashtra 400001',
    phone: '+91-22-5550201',
    latitude: 18.9322,
    longitude: 72.8335,
    is_active: true,
    stock_last_updated_at: hoursAgo(3),
    created_at: hoursAgo(350),
    updated_at: hoursAgo(3),
  },
  {
    id: 8,
    name: 'Metro Central Blood Services (Demo)',
    address: '12 Linking Road, Bandra West, Mumbai, Maharashtra 400050',
    phone: '+91-22-5550202',
    latitude: 19.0607,
    longitude: 72.8362,
    is_active: true,
    stock_last_updated_at: hoursAgo(27), // > 24h outdated
    created_at: hoursAgo(320),
    updated_at: hoursAgo(27),
  },
];

export interface MockGeocodedPlace {
  aliases: string[];
  display_name: string;
  latitude: number;
  longitude: number;
}

export const MOCK_GEOCODED_LOCATIONS: MockGeocodedPlace[] = [
  {
    aliases: ['pune', '411001', '411004', '411005', 'shivajinagar'],
    display_name: 'Pune, Maharashtra, 411001, India (Demo Location)',
    latitude: 18.5204,
    longitude: 73.8567,
  },
  {
    aliases: ['kothrud', '411038'],
    display_name: 'Kothrud, Pune, Maharashtra, 411038, India (Demo Location)',
    latitude: 18.5074,
    longitude: 73.8077,
  },
  {
    aliases: ['pimpri', '411018', 'pcmc'],
    display_name: 'Pimpri-Chinchwad, Maharashtra, 411018, India (Demo Location)',
    latitude: 18.6298,
    longitude: 73.7997,
  },
  {
    aliases: ['mumbai', '400001', 'fort'],
    display_name: 'Mumbai, Maharashtra, 400001, India (Demo Location)',
    latitude: 18.9388,
    longitude: 72.8354,
  },
  {
    aliases: ['bandra', '400050'],
    display_name: 'Bandra West, Mumbai, Maharashtra, 400050, India (Demo Location)',
    latitude: 19.0596,
    longitude: 72.8295,
  },
  {
    aliases: ['delhi', 'new delhi', '110001'],
    display_name: 'New Delhi, Delhi, 110001, India (Demo Location)',
    latitude: 28.6139,
    longitude: 77.209,
  },
];
