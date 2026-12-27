import { apiRequest } from './client';

export type ProviderCategory = 'hotel' | 'car_rental' | 'transit';
export type ProviderStatus = 'ok' | 'unavailable' | 'circuit_open';

export interface ExternalOption {
  id: string;
  category: ProviderCategory;
  provider: string;
  name: string;
  lat: number;
  lng: number;
  distance_m: number;
  price_try: number | null;
  rating: number | null;
  address: string | null;
  details: Record<string, string | number | boolean>;
  external_url: string | null;
}

export interface ProviderSectionResult {
  category: ProviderCategory;
  provider: string;
  status: ProviderStatus;
  cached: boolean;
  items: ExternalOption[];
  error_code: string | null;
}

export interface UnifiedRouteOptionsResponse {
  lat: number;
  lng: number;
  radius_m: number;
  sections: ProviderSectionResult[];
  total_items: number;
}

export interface RouteOptionsParams {
  lat: number;
  lng: number;
  radius_m?: number;
  categories?: ProviderCategory[];
}

export async function fetchRouteOptions(
  params: RouteOptionsParams,
): Promise<UnifiedRouteOptionsResponse> {
  const search = new URLSearchParams({
    lat: params.lat.toFixed(5),
    lng: params.lng.toFixed(5),
    radius_m: String(params.radius_m ?? 2500),
  });
  if (params.categories) {
    for (const cat of params.categories) {
      search.append('categories', cat);
    }
  }
  const data = await apiRequest(`/api/v1/integrations/route-options?${search.toString()}`);
  return data as UnifiedRouteOptionsResponse;
}
