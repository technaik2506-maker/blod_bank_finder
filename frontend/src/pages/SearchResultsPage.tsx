import { useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowLeft, MapPin, RefreshCw, Search } from 'lucide-react';
import { BloodBankCard } from '../components/search/BloodBankCard';
import { BloodBankMap } from '../components/search/BloodBankMap';
import { BloodGroupSelector } from '../components/search/BloodGroupSelector';
import { DisclaimerBanner } from '../components/search/DisclaimerBanner';
import { LocationInput } from '../components/search/LocationInput';
import { RadiusSelector } from '../components/search/RadiusSelector';
import { Button } from '../components/ui/Button';
import { EmptyState } from '../components/ui/EmptyState';
import { ErrorMessage } from '../components/ui/ErrorMessage';
import { LoadingSkeleton } from '../components/ui/LoadingSkeleton';
import { useBloodSearch } from '../hooks/useBloodSearch';
import { useGeolocation } from '../hooks/useGeolocation';
import { PublicLayout } from '../layouts/PublicLayout';
import { IS_MOCK_MODE } from '../services';
import {
  BLOOD_GROUPS,
  DEFAULT_SEARCH_RADIUS,
  SEARCH_RADII,
  type BloodGroup,
  type SearchRadius,
} from '../types/bloodBank';
import { isValidLocationQuery, sanitizeLocationQuery } from '../utils/formatters';

function parseBloodGroup(raw: string | null): BloodGroup {
  if (raw && (BLOOD_GROUPS as readonly string[]).includes(raw)) {
    return raw as BloodGroup;
  }
  return 'O+';
}

function parseRadius(raw: string | null): SearchRadius {
  const num = Number(raw);
  if ((SEARCH_RADII as readonly number[]).includes(num)) {
    return num as SearchRadius;
  }
  return DEFAULT_SEARCH_RADIUS;
}

export function SearchResultsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const {
    data,
    isLoading,
    error,
    selectedBankId,
    setSelectedBankId,
    executeSearch,
  } = useBloodSearch();
  const {
    isLocating,
    error: geoError,
    clearError: clearGeoError,
    requestLocation,
  } = useGeolocation();

  const initialGroup = parseBloodGroup(searchParams.get('blood_group'));
  const initialRadius = parseRadius(searchParams.get('radius_km'));
  const initialLocation = searchParams.get('location') || '';
  const initialLat = searchParams.get('lat');
  const initialLng = searchParams.get('lng');

  const [bloodGroup, setBloodGroup] = useState<BloodGroup>(initialGroup);
  const [radiusKm, setRadiusKm] = useState<SearchRadius>(initialRadius);
  const [locationText, setLocationText] = useState(initialLocation);
  const [gpsCoords, setGpsCoords] = useState<{ lat: number; lng: number } | null>(
    initialLat && initialLng && !Number.isNaN(Number(initialLat)) && !Number.isNaN(Number(initialLng))
      ? { lat: Number(initialLat), lng: Number(initialLng) }
      : null,
  );
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    const group = parseBloodGroup(searchParams.get('blood_group'));
    const radius = parseRadius(searchParams.get('radius_km'));
    const loc = searchParams.get('location');
    const latStr = searchParams.get('lat');
    const lngStr = searchParams.get('lng');

    setBloodGroup(group);
    setRadiusKm(radius);

    if (latStr && lngStr) {
      const lat = Number(latStr);
      const lng = Number(lngStr);
      if (!Number.isNaN(lat) && !Number.isNaN(lng)) {
        setGpsCoords({ lat, lng });
        setLocationText('');
        void executeSearch({ blood_group: group, radius_km: radius, lat, lng });
        return;
      }
    }

    if (loc) {
      setGpsCoords(null);
      setLocationText(loc);
      void executeSearch({ blood_group: group, radius_km: radius, location: loc });
    }
  }, [searchParams, executeSearch]);

  const handleUseMyLocation = async () => {
    setFormError(null);
    clearGeoError();
    const coords = await requestLocation();
    if (coords) {
      const next = new URLSearchParams();
      next.set('blood_group', bloodGroup);
      next.set('radius_km', String(radiusKm));
      next.set('lat', String(coords.lat));
      next.set('lng', String(coords.lng));
      setSearchParams(next);
    }
  };

  const handleSearchSubmit = (e: FormEvent) => {
    e.preventDefault();
    setFormError(null);

    const next = new URLSearchParams();
    next.set('blood_group', bloodGroup);
    next.set('radius_km', String(radiusKm));

    if (gpsCoords) {
      next.set('lat', String(gpsCoords.lat));
      next.set('lng', String(gpsCoords.lng));
      setSearchParams(next);
      return;
    }

    const cleaned = sanitizeLocationQuery(locationText);
    if (!isValidLocationQuery(cleaned)) {
      setFormError('Please enter a valid city or pincode, or use GPS.');
      return;
    }

    next.set('location', cleaned);
    setSearchParams(next);
  };

  const handleSelectBank = (bankId: number) => {
    setSelectedBankId(bankId);
    const el = document.getElementById(`bank-card-${bankId}`);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  };

  const hasQueryLocation = Boolean(
    searchParams.get('location') ||
      (searchParams.get('lat') && searchParams.get('lng')),
  );

  return (
    <PublicLayout>
      <div className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-brand-600"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Home
          </Link>
          {IS_MOCK_MODE && (
            <span className="rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-medium text-amber-800">
              Development Mock Mode
            </span>
          )}
        </div>

        {/* Refine Search Bar */}
        <form
          onSubmit={handleSearchSubmit}
          noValidate
          className="rounded-xl border border-slate-200 bg-white p-4 shadow-card sm:p-5"
        >
          <div className="grid gap-4 lg:grid-cols-12 lg:items-end">
            <div className="lg:col-span-5">
              <BloodGroupSelector
                value={bloodGroup}
                onChange={setBloodGroup}
                label="Blood Group"
              />
            </div>

            <div className="lg:col-span-3">
              <RadiusSelector
                value={radiusKm}
                onChange={setRadiusKm}
                label="Radius"
              />
            </div>

            <div className="lg:col-span-4">
              <LocationInput
                value={locationText}
                onChange={(val) => {
                  setLocationText(val);
                  if (formError) setFormError(null);
                  if (geoError) clearGeoError();
                }}
                onUseMyLocation={handleUseMyLocation}
                isLocating={isLocating}
                usingGpsLabel={
                  gpsCoords
                    ? `${gpsCoords.lat.toFixed(4)}, ${gpsCoords.lng.toFixed(4)}`
                    : null
                }
                onClearGps={() => setGpsCoords(null)}
                error={formError || geoError}
              />
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
            <p className="text-xs text-slate-500">
              {IS_MOCK_MODE ? (
                <>
                  Demo cities/pincodes: <strong>Pune</strong>, <strong>411001</strong>,{' '}
                  <strong>Mumbai</strong>, <strong>400001</strong>, <strong>Delhi</strong>
                </>
              ) : (
                'Enter a city or postal pincode, or use your current GPS location.'
              )}
            </p>
            <Button
              type="submit"
              isLoading={isLoading}
              leftIcon={<Search className="h-4 w-4" />}
            >
              Update Search
            </Button>
          </div>
        </form>

        {/* Prominent Disclaimer + Emergency 112 */}
        <DisclaimerBanner />

        {!hasQueryLocation && !isLoading && (
          <EmptyState
            title="Enter a location to search"
            description="Select a blood group, radius, and enter a city/pincode or use GPS above to view nearby blood banks."
          />
        )}

        {isLoading && (
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <LoadingSkeleton rows={3} variant="cards" />
            </div>
            <div className="lg:col-span-6">
              <div className="h-[420px] rounded-xl border border-slate-200 bg-slate-100 animate-pulse" />
            </div>
          </div>
        )}

        {!isLoading && error && (
          <ErrorMessage
            title="Search could not be completed"
            message={error}
            action={
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  const group = parseBloodGroup(searchParams.get('blood_group'));
                  const radius = parseRadius(searchParams.get('radius_km'));
                  const loc = searchParams.get('location');
                  const latStr = searchParams.get('lat');
                  const lngStr = searchParams.get('lng');
                  if (latStr && lngStr) {
                    const lat = Number(latStr);
                    const lng = Number(lngStr);
                    if (!Number.isNaN(lat) && !Number.isNaN(lng)) {
                      void executeSearch({ blood_group: group, radius_km: radius, lat, lng });
                      return;
                    }
                  }
                  if (loc) {
                    void executeSearch({ blood_group: group, radius_km: radius, location: loc });
                  }
                }}
                leftIcon={<RefreshCw className="h-4 w-4" />}
              >
                Retry
              </Button>
            }
          />
        )}

        {!isLoading && !error && data && (
          <>
            {/* Summary Strip */}
            <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3.5 shadow-card sm:flex-row sm:items-center sm:justify-between">
              <div className="flex flex-wrap items-center gap-2 text-sm text-slate-700">
                <span className="inline-flex items-center gap-1 rounded-md bg-brand-600 px-2.5 py-0.5 text-xs font-bold text-white">
                  {data.blood_group}
                </span>
                <span className="font-semibold text-slate-900">
                  {data.total_results} matching blood{' '}
                  {data.total_results === 1 ? 'bank' : 'banks'}
                </span>
                <span>within {data.radius_km} km</span>
              </div>
              <div className="flex items-center gap-1.5 text-xs text-slate-600">
                <MapPin className="h-3.5 w-3.5 shrink-0 text-brand-600" aria-hidden="true" />
                <span>Searched near: {data.resolved_location.display_name}</span>
              </div>
            </div>

            {data.results.length === 0 ? (
              <div className="grid gap-6 lg:grid-cols-12">
                <div className="lg:col-span-6">
                  <EmptyState
                    title={`No ${data.blood_group} stock found within ${data.radius_km} km`}
                    description="Try expanding your search radius to 25 km, checking another nearby city/pincode, or calling 112 in an emergency."
                    action={
                      data.radius_km < 25 ? (
                        <Button
                          variant="primary"
                          onClick={() => {
                            const next = new URLSearchParams(searchParams);
                            next.set('radius_km', '25');
                            setSearchParams(next);
                          }}
                        >
                          Expand Radius to 25 km
                        </Button>
                      ) : undefined
                    }
                  />
                </div>
                <div className="lg:col-span-6">
                  <BloodBankMap
                    searchLocation={data.resolved_location}
                    results={[]}
                    selectedBankId={null}
                    onSelectBank={() => {}}
                  />
                </div>
              </div>
            ) : (
              <div className="grid gap-6 lg:grid-cols-12 lg:items-start">
                <div className="space-y-4 lg:col-span-6">
                  {data.results.map((bank) => (
                    <BloodBankCard
                      key={bank.id}
                      bank={bank}
                      isSelected={bank.id === selectedBankId}
                      onSelect={handleSelectBank}
                    />
                  ))}
                </div>

                <div className="lg:sticky lg:top-20 lg:col-span-6">
                  <BloodBankMap
                    searchLocation={data.resolved_location}
                    results={data.results}
                    selectedBankId={selectedBankId}
                    onSelectBank={handleSelectBank}
                  />
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </PublicLayout>
  );
}
