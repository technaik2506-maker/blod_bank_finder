import { useCallback, useState } from 'react';

export interface Coordinates {
  lat: number;
  lng: number;
}

export interface UseGeolocationResult {
  isLocating: boolean;
  error: string | null;
  clearError: () => void;
  requestLocation: () => Promise<Coordinates | null>;
}

export function useGeolocation(): UseGeolocationResult {
  const [isLocating, setIsLocating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const clearError = useCallback(() => setError(null), []);

  const requestLocation = useCallback((): Promise<Coordinates | null> => {
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setError(
        'Geolocation is not supported by your browser. Please enter your city or pincode instead.',
      );
      return Promise.resolve(null);
    }

    setIsLocating(true);
    setError(null);

    return new Promise((resolve) => {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setIsLocating(false);
          resolve({
            lat: Number(position.coords.latitude.toFixed(5)),
            lng: Number(position.coords.longitude.toFixed(5)),
          });
        },
        (geoError) => {
          setIsLocating(false);
          switch (geoError.code) {
            case geoError.PERMISSION_DENIED:
              setError(
                'Location permission was denied. Please enter your city or pincode manually.',
              );
              break;
            case geoError.POSITION_UNAVAILABLE:
              setError(
                'Your location could not be determined. Please enter your city or pincode manually.',
              );
              break;
            case geoError.TIMEOUT:
              setError(
                'Location request timed out. Please try again or enter your city or pincode.',
              );
              break;
            default:
              setError(
                'Unable to access GPS location. Please enter your city or pincode.',
              );
          }
          resolve(null);
        },
        {
          enableHighAccuracy: false,
          timeout: 10000,
          maximumAge: 60000,
        },
      );
    });
  }, []);

  return {
    isLocating,
    error,
    clearError,
    requestLocation,
  };
}
