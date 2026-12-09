import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Clock,
  MapPin,
  PhoneCall,
  Search,
  ShieldCheck,
  AlertTriangle,
} from 'lucide-react';
import { BloodGroupSelector } from '../components/search/BloodGroupSelector';
import { LocationInput } from '../components/search/LocationInput';
import { RadiusSelector } from '../components/search/RadiusSelector';
import { Button } from '../components/ui/Button';
import { useGeolocation } from '../hooks/useGeolocation';
import { IS_MOCK_MODE } from '../services';
import { PublicLayout } from '../layouts/PublicLayout';
import {
  DEFAULT_SEARCH_RADIUS,
  NATIONAL_EMERGENCY_NUMBER,
  PUBLIC_DISCLAIMER,
  type BloodGroup,
  type SearchRadius,
} from '../types/bloodBank';
import { isValidLocationQuery, sanitizeLocationQuery } from '../utils/formatters';

export function LandingPage() {
  const navigate = useNavigate();
  const { isLocating, error: geoError, clearError, requestLocation } = useGeolocation();

  const [bloodGroup, setBloodGroup] = useState<BloodGroup>('O+');
  const [radiusKm, setRadiusKm] = useState<SearchRadius>(DEFAULT_SEARCH_RADIUS);
  const [locationText, setLocationText] = useState('');
  const [gpsCoords, setGpsCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [locationError, setLocationError] = useState<string | null>(null);

  const handleUseMyLocation = async () => {
    setLocationError(null);
    clearError();
    const coords = await requestLocation();
    if (coords) {
      setGpsCoords(coords);
      setLocationText('');
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    setLocationError(null);

    const params = new URLSearchParams();
    params.set('blood_group', bloodGroup);
    params.set('radius_km', String(radiusKm));

    if (gpsCoords) {
      params.set('lat', String(gpsCoords.lat));
      params.set('lng', String(gpsCoords.lng));
      navigate(`/search?${params.toString()}`);
      return;
    }

    const cleaned = sanitizeLocationQuery(locationText);
    if (!isValidLocationQuery(cleaned)) {
      setLocationError(
        'Please enter a city or pincode (e.g., Pune or 411001), or click "Use my location".',
      );
      return;
    }

    params.set('location', cleaned);
    navigate(`/search?${params.toString()}`);
  };

  return (
    <PublicLayout>
      {/* Hero + Search Card */}
      <section className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 sm:py-14 lg:px-8">
          <div className="grid gap-10 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-5">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-brand-200 bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
                Public Blood Availability Locator
              </span>
              <h1 className="mt-4 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
                Find nearby blood banks with available stock when every minute counts.
              </h1>
              <p className="mt-4 text-base leading-relaxed text-slate-600">
                Select the required blood group, search by your current GPS
                location or city/pincode, compare distances on an interactive map,
                and call the blood bank directly to confirm units.
              </p>

              <div className="mt-6 flex flex-wrap items-center gap-3">
                <a
                  href={`tel:${NATIONAL_EMERGENCY_NUMBER}`}
                  className="inline-flex items-center gap-2 rounded-lg border border-brand-200 bg-brand-50 px-4 py-2.5 text-sm font-bold text-brand-700 hover:bg-brand-100"
                >
                  <PhoneCall className="h-4 w-4" aria-hidden="true" />
                  National Emergency Helpline: {NATIONAL_EMERGENCY_NUMBER}
                </a>
              </div>
              {IS_MOCK_MODE ? (
                <p className="mt-3 text-xs text-slate-500">
                  Demonstration mode active: try <strong>Pune</strong>,{' '}
                  <strong>411001</strong>, <strong>Mumbai</strong>, or{' '}
                  <strong>400001</strong>.
                </p>
              ) : (
                <p className="mt-3 text-xs text-slate-500">
                  Search by city, postal code, or browser GPS for real-time verified stock.
                </p>
              )}
            </div>

            <div className="lg:col-span-7">
              <form
                onSubmit={handleSubmit}
                noValidate
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-elevated sm:p-7"
              >
                <div className="mb-5 flex items-center justify-between border-b border-slate-100 pb-4">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900">
                      Search Available Blood Stock
                    </h2>
                    <p className="text-xs text-slate-500">
                      No login required for seekers
                    </p>
                  </div>
                </div>

                <div className="space-y-5">
                  <BloodGroupSelector
                    value={bloodGroup}
                    onChange={setBloodGroup}
                  />

                  <RadiusSelector value={radiusKm} onChange={setRadiusKm} />

                  <LocationInput
                    value={locationText}
                    onChange={(val) => {
                      setLocationText(val);
                      if (locationError) setLocationError(null);
                      if (geoError) clearError();
                    }}
                    onUseMyLocation={handleUseMyLocation}
                    isLocating={isLocating}
                    usingGpsLabel={
                      gpsCoords
                        ? `${gpsCoords.lat.toFixed(4)}, ${gpsCoords.lng.toFixed(4)}`
                        : null
                    }
                    onClearGps={() => setGpsCoords(null)}
                    error={locationError || geoError}
                  />

                  <Button
                    type="submit"
                    size="lg"
                    className="w-full"
                    leftIcon={<Search className="h-4 w-4" />}
                  >
                    Find Blood Banks
                  </Button>
                </div>
              </form>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-slate-900">
            How Blood Bank Finder Works
          </h2>
          <p className="mt-2 text-sm text-slate-600">
            Designed for clarity under urgent situations, connecting seekers to
            verified bank contacts in three straightforward steps.
          </p>
        </div>

        <div className="mt-8 grid gap-6 md:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-card">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
              <Search className="h-5 w-5" aria-hidden="true" />
            </div>
            <h3 className="mt-4 text-base font-semibold text-slate-900">
              1. Select Blood Group &amp; Radius
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Choose any of the eight blood groups (`A+` through `O-`) and search
              within 5 km, 10 km, or 25 km using GPS or a city/pincode.
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-card">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
              <MapPin className="h-5 w-5" aria-hidden="true" />
            </div>
            <h3 className="mt-4 text-base font-semibold text-slate-900">
              2. Compare Distance &amp; Freshness
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              View only active banks with available stock sorted by nearest
              geographical distance, complete with interactive map markers and
              24-hour freshness badges.
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-card">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
              <PhoneCall className="h-5 w-5" aria-hidden="true" />
            </div>
            <h3 className="mt-4 text-base font-semibold text-slate-900">
              3. Call First &amp; Get Directions
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Call the blood bank directly to reserve or confirm unit availability
              before travelling, then launch turn-by-turn map directions.
            </p>
          </div>
        </div>
      </section>

      {/* About, Stock Accuracy, and Emergency Reminder */}
      <section
        id="about"
        className="border-t border-slate-200 bg-white py-14"
      >
        <div className="mx-auto grid max-w-7xl gap-8 px-4 sm:px-6 lg:grid-cols-2 lg:px-8">
          <div className="rounded-xl border border-slate-200 bg-surface-canvas p-6">
            <div className="flex items-center gap-2.5 text-slate-900">
              <Clock className="h-5 w-5 text-brand-600" aria-hidden="true" />
              <h2 className="text-lg font-bold">Why Accurate Stock Updates Matter</h2>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              Blood inventory changes rapidly during surgeries and emergencies. Each
              registered blood bank has authorized staff responsible for updating
              unit counts for all eight blood groups. Any inventory record older
              than 24 hours is automatically flagged with{' '}
              <span className="font-semibold text-amber-800">MAY BE OUTDATED</span>{' '}
              so seekers can prioritize recently verified facilities.
            </p>
            <div className="mt-4 flex items-center gap-2 text-xs font-medium text-slate-700">
              <ShieldCheck className="h-4 w-4 text-emerald-600" aria-hidden="true" />
              <span>Bank-scoped staff access ensures accountable updates</span>
            </div>
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50/80 p-6">
            <div className="flex items-center gap-2.5 text-amber-950">
              <AlertTriangle className="h-5 w-5 text-amber-700" aria-hidden="true" />
              <h2 className="text-lg font-bold">
                Emergency &amp; Confirmation Reminder
              </h2>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-amber-950">
              {PUBLIC_DISCLAIMER}
            </p>
            <div className="mt-5 flex flex-wrap items-center gap-3">
              <a
                href={`tel:${NATIONAL_EMERGENCY_NUMBER}`}
                className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-700"
              >
                <PhoneCall className="h-4 w-4" aria-hidden="true" />
                Call National Emergency: {NATIONAL_EMERGENCY_NUMBER}
              </a>
            </div>
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
