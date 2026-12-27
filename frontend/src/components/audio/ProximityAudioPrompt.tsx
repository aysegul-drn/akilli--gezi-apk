'use client';

import { useEffect, useState } from 'react';

import { messages } from '@/i18n/tr';
import type { CorridorPoi } from '@/lib/api/pois';

const proximityCopy = messages.audioGuide.player.proximity;

const PROXIMITY_THRESHOLD_METERS = 150;
const EARTH_RADIUS_METERS = 6_371_000;

function haversineMeters(lat1: number, lng1: number, lat2: number, lng2: number): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return 2 * EARTH_RADIUS_METERS * Math.asin(Math.min(1, Math.sqrt(a)));
}

interface NearbyMatch {
  poi: CorridorPoi;
  distanceMeters: number;
}

interface ProximityAudioPromptProps {
  pois: CorridorPoi[];
  onSelectPoi: (poiId: number) => void;
}

/**
 * İsteğe bağlı yakın durak sesli rehber önerisi.
 * Kullanıcı açıkça etkinleştirmediği sürece konum izni istemez.
 */
export function ProximityAudioPrompt({ pois, onSelectPoi }: ProximityAudioPromptProps) {
  const [enabled, setEnabled] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [nearby, setNearby] = useState<NearbyMatch | null>(null);
  const [dismissedIds, setDismissedIds] = useState<number[]>([]);

  useEffect(() => {
    if (!enabled || typeof navigator === 'undefined' || !navigator.geolocation) {
      return;
    }

    const watchId = navigator.geolocation.watchPosition(
      (position) => {
        setStatusMessage(null);
        const { latitude, longitude } = position.coords;
        let closest: NearbyMatch | null = null;
        for (const poi of pois) {
          if (dismissedIds.includes(poi.id)) continue;
          const dist = haversineMeters(latitude, longitude, poi.location.lat, poi.location.lng);
          if (dist <= PROXIMITY_THRESHOLD_METERS && (!closest || dist < closest.distanceMeters)) {
            closest = { poi, distanceMeters: dist };
          }
        }
        setNearby(closest);
      },
      () => {
        setStatusMessage(proximityCopy.denied);
        setEnabled(false);
      },
      { enableHighAccuracy: false, maximumAge: 10_000, timeout: 10_000 },
    );

    return () => {
      navigator.geolocation.clearWatch(watchId);
    };
  }, [enabled, pois, dismissedIds]);

  const handleToggle = (checked: boolean) => {
    if (checked && (typeof navigator === 'undefined' || !navigator.geolocation)) {
      setStatusMessage(proximityCopy.unsupported);
      setEnabled(false);
      return;
    }
    setStatusMessage(null);
    if (!checked) {
      setNearby(null);
    }
    setEnabled(checked);
  };

  return (
    <div className="flex flex-col gap-2 rounded-lg border border-forest/15 bg-cream px-3 py-2.5">
      <label className="flex min-h-[44px] cursor-pointer items-center gap-2.5 text-xs font-medium text-forest">
        <input
          type="checkbox"
          checked={enabled}
          onChange={(e) => handleToggle(e.target.checked)}
          className="h-4 w-4 accent-forest"
        />
        <span>{proximityCopy.toggleLabel}</span>
      </label>

      {statusMessage ? (
        <p role="status" className="text-xs text-earth">
          {statusMessage}
        </p>
      ) : null}

      {nearby ? (
        <div
          role="status"
          aria-live="polite"
          className="flex flex-col gap-2 rounded-lg bg-forest p-3 text-cream"
        >
          <p className="text-xs font-medium">
            {proximityCopy.suggestion(nearby.poi.name, nearby.distanceMeters)}
          </p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => {
                onSelectPoi(nearby.poi.id);
                setDismissedIds((prev) => [...prev, nearby.poi.id]);
                setNearby(null);
              }}
              className="min-h-[44px] rounded-md bg-leaf px-3 text-xs font-semibold text-forest transition hover:bg-leaf/90"
            >
              {proximityCopy.listen}
            </button>
            <button
              type="button"
              onClick={() => {
                setDismissedIds((prev) => [...prev, nearby.poi.id]);
                setNearby(null);
              }}
              className="min-h-[44px] rounded-md border border-cream/40 px-3 text-xs font-medium text-cream transition hover:bg-cream/10"
            >
              {proximityCopy.dismiss}
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
