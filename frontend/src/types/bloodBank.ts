export const BLOOD_GROUPS = [
  'A+',
  'A-',
  'B+',
  'B-',
  'AB+',
  'AB-',
  'O+',
  'O-',
] as const;

export type BloodGroup = (typeof BLOOD_GROUPS)[number];

export const SEARCH_RADII = [5, 10, 25] as const;
export type SearchRadius = (typeof SEARCH_RADII)[number];

export const DEFAULT_SEARCH_RADIUS: SearchRadius = 10;

export const PUBLIC_DISCLAIMER =
  'Blood availability is subject to change. Please contact the blood bank directly to confirm stock availability before travelling.';

export const NATIONAL_EMERGENCY_NUMBER = '112';

export interface BloodBank {
  id: number;
  name: string;
  address: string;
  phone: string;
  latitude: number;
  longitude: number;
  is_active: boolean;
  stock_last_updated_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface BloodStockItem {
  blood_group: BloodGroup;
  units_available: number;
  updated_at: string;
}

export interface BankStockOverview {
  blood_bank: {
    id: number;
    name: string;
    address: string;
    phone: string;
    is_active: boolean;
    stock_last_updated_at: string | null;
  };
  stocks: BloodStockItem[];
}

export interface StockUpdateEntry {
  blood_group: BloodGroup;
  units_available: number;
}

export interface StockUpdateLogItem {
  id: number;
  blood_bank_id: number;
  updated_by_user_id: number;
  updated_by_username: string;
  old_values: Record<BloodGroup, number>;
  new_values: Record<BloodGroup, number>;
  updated_at: string;
}

export interface ResolvedLocation {
  source: 'gps' | 'geocoded';
  query?: string;
  display_name: string;
  latitude: number;
  longitude: number;
}

export interface SearchResultBank {
  id: number;
  name: string;
  address: string;
  phone: string;
  latitude: number;
  longitude: number;
  distance_km: number;
  blood_group: BloodGroup;
  units_available: number;
  stock_last_updated_at: string | null;
  freshness_status: 'FRESH' | 'MAY_BE_OUTDATED';
  is_outdated: boolean;
  outdated_warning: string | null;
  directions_url: string;
}

export interface SearchBloodBanksParams {
  blood_group: BloodGroup;
  radius_km: SearchRadius;
  lat?: number;
  lng?: number;
  location?: string;
}

export interface SearchBloodBanksResponse {
  blood_group: BloodGroup;
  radius_km: SearchRadius;
  resolved_location: ResolvedLocation;
  disclaimer: string;
  emergency_number: string;
  total_results: number;
  results: SearchResultBank[];
}

export interface CreateBloodBankPayload {
  name: string;
  address: string;
  phone: string;
  latitude: number;
  longitude: number;
}

export interface UpdateBloodBankPayload extends CreateBloodBankPayload {
  is_active: boolean;
}
