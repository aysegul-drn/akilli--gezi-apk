'use client';

import { useCallback, useEffect, useRef, useState, type KeyboardEvent } from 'react';

import { messages } from '@/i18n/tr';
import { getAudioStreamUrl, type AudioLocale } from '@/lib/api/audioGuides';
import {
  clearPlaybackPosition,
  formatAudioTime,
  getPreferredPreload,
  loadPlaybackPosition,
  savePlaybackPosition,
} from '@/lib/audio/playbackStorage';

const copy = messages.audioGuide;
const playerCopy = messages.audioGuide.player;

const PLAYBACK_RATES = [0.75, 1, 1.25, 1.5, 2] as const;
const SEEK_STEP_SECONDS = 10;

export interface AudioPlayerProps {
  poiId: number;
  poiName: string;
  locale: AudioLocale;
  durationHintSeconds?: number | null;
  autoPlay?: boolean;
  onLocaleChange?: (locale: AudioLocale) => void;
}

/**
 * HTTP Range (206) destekli özel ses oynatıcı bileşeni.
 *
 * - Mobil öncelikli, en az 44px dokunma hedefleri ve marka paleti.
 * - Klavye kısayolları (Boşluk, Sol/Sağ ok) ve tam ARIA etiketleri.
 * - Düşük bant genişliğinde `preload="none"` stratejisi ve arabelleğe alma göstergesi.
 * - Oynatma konumunu (poiId, locale) bazında hatırlar.
 */
export function AudioPlayer({
  poiId,
  poiName,
  locale,
  durationHintSeconds = null,
  autoPlay = false,
  onLocaleChange,
}: AudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [preload] = useState<'none' | 'metadata'>(() => getPreferredPreload());
  const [playing, setPlaying] = useState(false);
  const [buffering, setBuffering] = useState(false);
  const [resumedAt, setResumedAt] = useState<number | null>(() =>
    loadPlaybackPosition(poiId, locale),
  );
  const [currentTime, setCurrentTime] = useState<number>(() => resumedAt ?? 0);
  const [duration, setDuration] = useState(durationHintSeconds ?? 0);
  const [playbackRate, setPlaybackRate] = useState<number>(1);
  const [error, setError] = useState<string | null>(null);

  const streamUrl = getAudioStreamUrl(poiId, locale);

  // İsteğe bağlı otomatik oynatma (ör. yakın durak önerisinden "Dinle" seçildiğinde).
  useEffect(() => {
    if (!autoPlay) return;
    const el = audioRef.current;
    if (!el) return;
    void el.play().catch(() => {
      setBuffering(false);
      setPlaying(false);
    });
  }, [autoPlay, streamUrl]);

  const togglePlay = useCallback(async () => {
    const el = audioRef.current;
    if (!el) return;
    setError(null);
    if (el.paused) {
      setBuffering(true);
      try {
        await el.play();
      } catch {
        setBuffering(false);
        setPlaying(false);
        setError(playerCopy.error);
      }
    } else {
      el.pause();
    }
  }, []);

  const seekBy = useCallback(
    (deltaSeconds: number) => {
      const el = audioRef.current;
      if (!el) return;
      const maxTime = Number.isFinite(el.duration) && el.duration > 0 ? el.duration : duration;
      const next = Math.max(0, Math.min(maxTime || 0, el.currentTime + deltaSeconds));
      el.currentTime = next;
      setCurrentTime(next);
      savePlaybackPosition(poiId, locale, next, maxTime);
    },
    [duration, locale, poiId],
  );

  const handleSeekSlider = (nextTime: number) => {
    const el = audioRef.current;
    if (!el) return;
    el.currentTime = nextTime;
    setCurrentTime(nextTime);
    savePlaybackPosition(poiId, locale, nextTime, duration);
  };

  const handleRateChange = (rate: number) => {
    setPlaybackRate(rate);
    if (audioRef.current) {
      audioRef.current.playbackRate = rate;
    }
  };

  const handleRetry = () => {
    const el = audioRef.current;
    if (!el) return;
    setError(null);
    setBuffering(true);
    el.load();
    void el.play().catch(() => {
      setBuffering(false);
      setError(playerCopy.error);
    });
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const target = event.target as HTMLElement | null;
    if (target && (target.tagName === 'SELECT' || target.tagName === 'INPUT')) {
      return;
    }
    if (event.key === ' ') {
      event.preventDefault();
      void togglePlay();
    } else if (event.key === 'ArrowLeft') {
      event.preventDefault();
      seekBy(-SEEK_STEP_SECONDS);
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      seekBy(SEEK_STEP_SECONDS);
    }
  };

  const effectiveDuration = duration > 0 ? duration : 0;
  const formattedCurrent = formatAudioTime(currentTime);
  const formattedTotal = formatAudioTime(effectiveDuration);

  return (
    <div
      role="region"
      aria-label={playerCopy.regionLabel(poiName)}
      tabIndex={0}
      onKeyDown={handleKeyDown}
      className="flex flex-col gap-3 rounded-xl border border-forest/15 bg-white p-3 shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest"
    >
      <audio
        ref={audioRef}
        src={streamUrl}
        preload={preload}
        crossOrigin="use-credentials"
        onLoadedMetadata={(e) => {
          const el = e.currentTarget;
          el.playbackRate = playbackRate;
          if (Number.isFinite(el.duration) && el.duration > 0) {
            setDuration(el.duration);
            const saved = loadPlaybackPosition(poiId, locale);
            if (saved !== null && saved < el.duration - 2) {
              el.currentTime = saved;
              setCurrentTime(saved);
              setResumedAt(saved);
            }
          }
        }}
        onPlay={() => {
          setPlaying(true);
          setError(null);
        }}
        onPause={() => {
          setPlaying(false);
          setBuffering(false);
          if (audioRef.current) {
            savePlaybackPosition(poiId, locale, audioRef.current.currentTime, duration);
          }
        }}
        onWaiting={() => setBuffering(true)}
        onStalled={() => setBuffering(true)}
        onCanPlay={() => setBuffering(false)}
        onPlaying={() => setBuffering(false)}
        onTimeUpdate={(e) => {
          const t = e.currentTarget.currentTime;
          setCurrentTime(t);
          savePlaybackPosition(poiId, locale, t, duration);
        }}
        onEnded={() => {
          setPlaying(false);
          setBuffering(false);
          setCurrentTime(0);
          setResumedAt(null);
          clearPlaybackPosition(poiId, locale);
        }}
        onError={() => {
          setPlaying(false);
          setBuffering(false);
          setError(playerCopy.error);
        }}
      />

      {/* İlerleme çubuğu ve süre bilgisi */}
      <div className="flex flex-col gap-1">
        <input
          type="range"
          min={0}
          max={effectiveDuration || 100}
          step={1}
          value={Math.min(currentTime, effectiveDuration || 100)}
          disabled={effectiveDuration === 0}
          aria-label={playerCopy.progressLabel}
          aria-valuemin={0}
          aria-valuemax={Math.round(effectiveDuration)}
          aria-valuenow={Math.round(currentTime)}
          aria-valuetext={playerCopy.progressValue(formattedCurrent, formattedTotal)}
          onChange={(e) => handleSeekSlider(Number(e.target.value))}
          className="h-3 w-full cursor-pointer accent-forest disabled:cursor-not-allowed disabled:opacity-50"
        />
        <div className="flex items-center justify-between text-xs font-medium text-earth">
          <span>{formattedCurrent}</span>
          <span>{formattedTotal}</span>
        </div>
      </div>

      {/* Ana kontroller: en az 44px dokunma alanları */}
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => void togglePlay()}
          aria-label={playing ? playerCopy.pause : playerCopy.play}
          className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg bg-forest px-3 text-xs font-semibold text-cream transition hover:bg-forest/90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest"
        >
          {playing ? playerCopy.pause : playerCopy.play}
        </button>

        <button
          type="button"
          onClick={() => seekBy(-SEEK_STEP_SECONDS)}
          aria-label={playerCopy.seekBack}
          className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg border border-forest/25 bg-cream px-2.5 text-xs font-semibold text-forest transition hover:bg-forest/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest"
        >
          -10s
        </button>

        <button
          type="button"
          onClick={() => seekBy(SEEK_STEP_SECONDS)}
          aria-label={playerCopy.seekForward}
          className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg border border-forest/25 bg-cream px-2.5 text-xs font-semibold text-forest transition hover:bg-forest/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest"
        >
          +10s
        </button>

        <label className="sr-only" htmlFor={`player-speed-${poiId}`}>
          {playerCopy.speedLabel}
        </label>
        <select
          id={`player-speed-${poiId}`}
          aria-label={playerCopy.speedLabel}
          value={playbackRate}
          onChange={(e) => handleRateChange(Number(e.target.value))}
          className="min-h-[44px] rounded-lg border border-forest/25 bg-cream px-2 text-xs font-medium text-forest focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest"
        >
          {PLAYBACK_RATES.map((rate) => (
            <option key={rate} value={rate}>
              {rate}x
            </option>
          ))}
        </select>

        {onLocaleChange ? (
          <>
            <label className="sr-only" htmlFor={`player-locale-${poiId}`}>
              {copy.localeLabel}
            </label>
            <select
              id={`player-locale-${poiId}`}
              aria-label={copy.localeLabel}
              value={locale}
              onChange={(e) => onLocaleChange(e.target.value as AudioLocale)}
              className="min-h-[44px] rounded-lg border border-forest/25 bg-cream px-2 text-xs font-medium text-forest focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest"
            >
              <option value="tr">{copy.locales.tr}</option>
              <option value="en">{copy.locales.en}</option>
            </select>
          </>
        ) : null}
      </div>

      {/* Durum bildirimleri (buffering, kaldığı yerden devam, düşük bant genişliği, hata) */}
      {buffering ? (
        <p
          role="status"
          aria-live="polite"
          className="flex items-center gap-2 text-xs font-medium text-forest"
        >
          <span
            aria-hidden="true"
            className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-leaf border-t-transparent"
          />
          {playerCopy.buffering}
        </p>
      ) : null}

      {resumedAt !== null && !playing && !error ? (
        <p className="text-xs text-earth">{playerCopy.resumedFrom(formatAudioTime(resumedAt))}</p>
      ) : null}

      {preload === 'none' ? (
        <p className="text-xs text-earth">{playerCopy.lowBandwidthNote}</p>
      ) : null}

      {error ? (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-earth/10 px-3 py-2"
        >
          <p className="text-xs font-medium text-earth">{error}</p>
          <button
            type="button"
            onClick={handleRetry}
            className="min-h-[44px] rounded-md bg-earth px-3 text-xs font-semibold text-cream transition hover:bg-earth/90"
          >
            {messages.common.retry}
          </button>
        </div>
      ) : null}

      <p className="sr-only">{playerCopy.keyboardHint}</p>
    </div>
  );
}

export default AudioPlayer;
