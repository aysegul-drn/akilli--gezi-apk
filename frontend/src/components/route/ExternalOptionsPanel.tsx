'use client';

import { useEffect, useState } from 'react';

import { Button } from '@/components/ui/Button';
import { messages } from '@/i18n/tr';
import { getErrorMessage } from '@/lib/api/errors';
import {
  fetchRouteOptions,
  type ExternalOption,
  type ProviderCategory,
  type ProviderSectionResult,
  type UnifiedRouteOptionsResponse,
} from '@/lib/api/integrations';

const copy = messages.route.integrations;
const distanceCopy = messages.route.corridor.distance;

type FilterTab = 'all' | ProviderCategory;

interface ExternalOptionsPanelProps {
  lat: number;
  lng: number;
}

const TABS: readonly FilterTab[] = ['all', 'hotel', 'car_rental', 'transit'];

function tabLabel(tab: FilterTab): string {
  if (tab === 'all') return copy.allTab;
  return copy.categories[tab];
}

function OptionCard({ item }: { item: ExternalOption }) {
  const lineCode = typeof item.details.line_code === 'string' ? item.details.line_code : null;
  const nextDep =
    typeof item.details.next_departure === 'string' ? item.details.next_departure : null;
  const headsign = typeof item.details.headsign === 'string' ? item.details.headsign : null;
  const vehicleTypes =
    typeof item.details.vehicle_types === 'string' ? item.details.vehicle_types : null;

  return (
    <article className="flex flex-col gap-1.5 rounded-xl bg-cream/80 p-3.5 ring-1 ring-forest/10">
      <div className="flex items-start justify-between gap-2">
        <div className="flex flex-col gap-0.5">
          <span className="inline-flex w-fit rounded-full bg-forest/10 px-2 py-0.5 text-xs font-medium text-forest">
            {copy.categories[item.category]}
          </span>
          <h3 className="text-sm font-semibold text-forest">{item.name}</h3>
        </div>
        <span className="shrink-0 text-xs font-medium text-earth">
          {distanceCopy(item.distance_m)}
        </span>
      </div>

      {item.address ? <p className="text-xs text-earth">{item.address}</p> : null}

      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-forest">
        {item.price_try !== null ? (
          <span className="font-semibold text-forest">{copy.pricePerDay(item.price_try)}</span>
        ) : null}
        {item.rating !== null ? <span>{copy.rating(item.rating)}</span> : null}
        {lineCode ? (
          <span className="rounded bg-accent/20 px-1.5 py-0.5 font-medium text-forest">
            {copy.lineLabel(lineCode)}
          </span>
        ) : null}
        {headsign ? <span className="text-earth">{headsign}</span> : null}
        {nextDep ? (
          <span className="font-medium text-forest">{copy.nextDeparture(nextDep)}</span>
        ) : null}
        {vehicleTypes ? <span className="text-earth">{vehicleTypes}</span> : null}
      </div>
    </article>
  );
}

function ProviderWarning({ section }: { section: ProviderSectionResult }) {
  if (section.status === 'ok') return null;
  const label = copy.categories[section.category];
  const message =
    section.status === 'circuit_open'
      ? copy.providerCircuitOpen(label)
      : copy.providerUnavailable(label);

  return (
    <p role="status" className="rounded-lg bg-earth/10 px-3 py-2 text-xs font-medium text-earth">
      {message}
    </p>
  );
}

export function ExternalOptionsPanel({ lat, lng }: ExternalOptionsPanelProps) {
  const [activeTab, setActiveTab] = useState<FilterTab>('all');
  const [data, setData] = useState<UnifiedRouteOptionsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryToken, setRetryToken] = useState(0);

  useEffect(() => {
    let cancelled = false;
    fetchRouteOptions({ lat, lng, radius_m: 2500 })
      .then((response) => {
        if (cancelled) return;
        setData(response);
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(getErrorMessage(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [lat, lng, retryToken]);

  const handleRetry = () => {
    setLoading(true);
    setError(null);
    setRetryToken((n) => n + 1);
  };

  const visibleSections =
    data?.sections.filter((section) => activeTab === 'all' || section.category === activeTab) ?? [];

  const visibleItems = visibleSections
    .flatMap((section) => section.items)
    .sort((a, b) => a.distance_m - b.distance_m);

  const failedSections = visibleSections.filter((section) => section.status !== 'ok');

  return (
    <div className="flex flex-col gap-3">
      <div role="tablist" aria-label={copy.heading} className="flex flex-wrap gap-1.5">
        {TABS.map((tab) => {
          const selected = activeTab === tab;
          return (
            <button
              key={tab}
              type="button"
              role="tab"
              aria-selected={selected}
              onClick={() => setActiveTab(tab)}
              className={`min-h-[44px] rounded-lg px-3 py-1.5 text-xs font-medium transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${
                selected ? 'bg-forest text-white' : 'bg-cream text-forest hover:bg-forest/10'
              }`}
            >
              {tabLabel(tab)}
            </button>
          );
        })}
      </div>

      {loading ? (
        <div aria-busy="true" aria-live="polite" className="flex flex-col gap-2">
          <div className="h-20 animate-pulse rounded-xl bg-forest/10" />
          <div className="h-20 animate-pulse rounded-xl bg-forest/10" />
          <span className="sr-only">{copy.loading}</span>
        </div>
      ) : error ? (
        <div role="alert" className="flex flex-col gap-2 rounded-xl bg-earth/10 p-3">
          <p className="text-xs font-medium text-earth">{error}</p>
          <Button variant="secondary" onClick={handleRetry} className="w-fit">
            {messages.common.retry}
          </Button>
        </div>
      ) : (
        <div className="flex flex-col gap-2.5">
          {failedSections.map((section) => (
            <ProviderWarning key={section.category} section={section} />
          ))}

          {visibleItems.length > 0 ? (
            <div className="flex flex-col gap-2">
              {visibleItems.map((item) => (
                <OptionCard key={item.id} item={item} />
              ))}
            </div>
          ) : (
            <p className="text-xs text-earth">{copy.empty}</p>
          )}
        </div>
      )}
    </div>
  );
}
