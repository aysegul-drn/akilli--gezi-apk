import type { AudioLocale } from '@/lib/api/audioGuides';

const STORAGE_PREFIX = 'akilli-gezi:audio-pos';
const MIN_PERSIST_SECONDS = 2;

interface NetworkInformationLike {
  saveData?: boolean;
  effectiveType?: string;
}

interface NavigatorWithConnection extends Navigator {
  connection?: NetworkInformationLike;
}

function positionKey(poiId: number, locale: AudioLocale): string {
  return `${STORAGE_PREFIX}:${poiId}:${locale}`;
}

/** Oynatma konumunu (saniye) yerel depolamadan okur; hata durumunda null döner. */
export function loadPlaybackPosition(poiId: number, locale: AudioLocale): number | null {
  if (typeof window === 'undefined') return null;
  try {
    const raw = window.localStorage.getItem(positionKey(poiId, locale));
    if (!raw) return null;
    const value = Number(raw);
    if (!Number.isFinite(value) || value < MIN_PERSIST_SECONDS) return null;
    return value;
  } catch {
    return null;
  }
}

/** Oynatma konumunu yerel depolamaya yazar (sona çok yakınsa temizler). */
export function savePlaybackPosition(
  poiId: number,
  locale: AudioLocale,
  currentTime: number,
  duration: number,
): void {
  if (typeof window === 'undefined') return;
  try {
    if (
      !Number.isFinite(currentTime) ||
      currentTime < MIN_PERSIST_SECONDS ||
      (Number.isFinite(duration) && duration > 0 && duration - currentTime < 2)
    ) {
      window.localStorage.removeItem(positionKey(poiId, locale));
      return;
    }
    window.localStorage.setItem(positionKey(poiId, locale), String(Math.floor(currentTime)));
  } catch {
    // Gizli mod veya kota aşımı sessizce yok sayılır.
  }
}

/** Oynatma tamamlandığında kayıtlı konumu temizler. */
export function clearPlaybackPosition(poiId: number, locale: AudioLocale): void {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.removeItem(positionKey(poiId, locale));
  } catch {
    // Yok sayılır.
  }
}

/**
 * Düşük bant genişliği veya veri tasarrufu modunda `none`, aksi halde `metadata` döner.
 * Böylece mobil/yavaş bağlantılarda kullanıcı oynatmadan gereksiz veri indirilmez.
 */
export function getPreferredPreload(): 'none' | 'metadata' {
  if (typeof navigator === 'undefined') return 'metadata';
  const conn = (navigator as NavigatorWithConnection).connection;
  if (!conn) return 'metadata';
  if (conn.saveData) return 'none';
  if (
    conn.effectiveType === 'slow-2g' ||
    conn.effectiveType === '2g' ||
    conn.effectiveType === '3g'
  ) {
    return 'none';
  }
  return 'metadata';
}

/** Saniyeyi `d:ss` biçimine çevirir. */
export function formatAudioTime(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '0:00';
  const whole = Math.floor(seconds);
  const mins = Math.floor(whole / 60);
  const secs = whole % 60;
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}
