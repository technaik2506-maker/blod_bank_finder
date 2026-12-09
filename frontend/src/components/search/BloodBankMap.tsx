import { useEffect, useMemo, useRef } from 'react';
import L from 'leaflet';
import { MapContainer, Marker, Popup, TileLayer, useMap } from 'react-leaflet';
import { IS_MOCK_MODE } from '../../services';
import type { ResolvedLocation, SearchResultBank } from '../../types/bloodBank';

interface BloodBankMapProps {
  searchLocation: ResolvedLocation;
  results: SearchResultBank[];
  selectedBankId: number | null;
  onSelectBank: (bankId: number) => void;
}

function createSearchOriginIcon(): L.DivIcon {
  return L.divIcon({
    className: 'custom-search-origin-marker',
    html: `<div style="width:18px;height:18px;border-radius:9999px;background:#0F172A;border:3px solid #FFFFFF;box-shadow:0 2px 6px rgba(15,23,42,0.45);"></div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });
}

function createBankIcon(isSelected: boolean): L.DivIcon {
  const bg = isSelected ? '#991B1B' : '#DC2626';
  const size = isSelected ? 30 : 24;
  const ring = isSelected ? '0 0 0 4px rgba(220,38,38,0.28),' : '';
  return L.divIcon({
    className: 'custom-blood-bank-marker',
    html: `<div style="width:${size}px;height:${size}px;border-radius:9999px;background:${bg};border:2.5px solid #FFFFFF;box-shadow:${ring}0 2px 6px rgba(15,23,42,0.35);display:flex;align-items:center;justify-content:center;color:#FFFFFF;font-weight:700;font-size:12px;">+</div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -size / 2],
  });
}

function MapViewportSync({
  searchLocation,
  results,
  selectedBankId,
}: {
  searchLocation: ResolvedLocation;
  results: SearchResultBank[];
  selectedBankId: number | null;
}) {
  const map = useMap();

  useEffect(() => {
    if (selectedBankId !== null) {
      const target = results.find((r) => r.id === selectedBankId);
      if (target) {
        map.panTo([target.latitude, target.longitude], { animate: true });
        return;
      }
    }

    if (results.length > 0) {
      const bounds = L.latLngBounds([
        [searchLocation.latitude, searchLocation.longitude],
        ...results.map(
          (r) => [r.latitude, r.longitude] as [number, number],
        ),
      ]);
      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 14 });
    } else {
      map.setView([searchLocation.latitude, searchLocation.longitude], 12);
    }
  }, [map, searchLocation.latitude, searchLocation.longitude, results, selectedBankId]);

  return null;
}

export function BloodBankMap({
  searchLocation,
  results,
  selectedBankId,
  onSelectBank,
}: BloodBankMapProps) {
  const markerRefs = useRef<Record<number, L.Marker | null>>({});
  const originIcon = useMemo(() => createSearchOriginIcon(), []);

  useEffect(() => {
    if (selectedBankId !== null) {
      const marker = markerRefs.current[selectedBankId];
      if (marker) {
        marker.openPopup();
      }
    }
  }, [selectedBankId]);

  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-card">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-2.5">
        <span className="text-xs font-semibold uppercase tracking-wide text-slate-600">
          Interactive Map{IS_MOCK_MODE ? ' (Demo Coordinates)' : ''}
        </span>
        <span className="text-xs text-slate-500">
          Click any marker or card to focus
        </span>
      </div>

      <div className="h-[340px] w-full sm:h-[420px] lg:h-[560px]">
        <MapContainer
          center={[searchLocation.latitude, searchLocation.longitude]}
          zoom={12}
          className="h-full w-full"
          scrollWheelZoom={true}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <MapViewportSync
            searchLocation={searchLocation}
            results={results}
            selectedBankId={selectedBankId}
          />

          <Marker
            position={[searchLocation.latitude, searchLocation.longitude]}
            icon={originIcon}
          >
            <Popup>
              <div className="text-xs">
                <p className="font-semibold text-slate-900">Search Location</p>
                <p className="mt-0.5 text-slate-600">
                  {searchLocation.display_name}
                </p>
              </div>
            </Popup>
          </Marker>

          {results.map((bank) => (
            <Marker
              key={bank.id}
              position={[bank.latitude, bank.longitude]}
              icon={createBankIcon(bank.id === selectedBankId)}
              ref={(instance) => {
                markerRefs.current[bank.id] = instance;
              }}
              eventHandlers={{
                click: () => onSelectBank(bank.id),
              }}
            >
              <Popup>
                <div className="min-w-[200px] space-y-1.5 text-xs">
                  <p className="text-sm font-bold text-slate-900">{bank.name}</p>
                  <p className="text-slate-600">{bank.address}</p>
                  <div className="flex items-center justify-between border-t border-slate-100 pt-1.5 font-semibold">
                    <span className="text-brand-700">
                      {bank.blood_group}: {bank.units_available} units
                    </span>
                    <span className="text-slate-700">
                      {bank.distance_km.toFixed(1)} km
                    </span>
                  </div>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
    </div>
  );
}
