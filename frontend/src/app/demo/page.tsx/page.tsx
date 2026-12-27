'use client';

import { useMemo, useState } from 'react';
import Link from 'next/link';

type Kind = 'hotel' | 'car';
const hotels = [
  { name: 'Tarihi Yarımada Konaklama', city: 'İstanbul', stars: 4, price: 2850, score: '9.1', features: 'Kahvaltı dahil · Wi-Fi · Eski şehir' },
  { name: 'Kordon Deniz Oteli', city: 'İzmir', stars: 4, price: 2300, score: '8.8', features: 'Deniz manzarası · Wi-Fi · Otopark' },
  { name: 'Kapadokya Taş Evleri', city: 'Nevşehir', stars: 5, price: 3950, score: '9.5', features: 'Teras · Kahvaltı · Balon manzarası' },
  { name: 'Sahil Butik Otel', city: 'Antalya', stars: 3, price: 1950, score: '8.4', features: 'Plaja yakın · Havuz · Wi-Fi' },
];
const cars = [
  { name: 'Ekonomi · Fiat Egea', city: 'İstanbul', price: 1250, features: 'Otomatik · 5 kişi · Klima' },
  { name: 'Şehir · Renault Clio', city: 'İzmir', price: 1450, features: 'Otomatik · 5 kişi · Yakıt tasarruflu' },
  { name: 'SUV · Dacia Duster', city: 'Nevşehir', price: 2300, features: 'Otomatik · 5 kişi · Geniş bagaj' },
  { name: 'Konfor · Toyota Corolla', city: 'Antalya', price: 1900, features: 'Otomatik · 5 kişi · Klima' },
];

export default function DemoPage() {
  const [kind, setKind] = useState<Kind>('hotel');
  const [city, setCity] = useState('');
  const [notice, setNotice] = useState('');
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const hotelResults = useMemo(() => hotels.filter(x => !city || x.city.toLocaleLowerCase('tr').includes(city.toLocaleLowerCase('tr'))), [city]);
  const carResults = useMemo(() => cars.filter(x => !city || x.city.toLocaleLowerCase('tr').includes(city.toLocaleLowerCase('tr'))), [city]);
  const field = 'w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-slate-800 outline-none focus:border-emerald-600';
  const card = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';
  return <main className="min-h-screen bg-[#f5f7f4] px-4 py-8 text-slate-800 sm:px-8">
    <div className="mx-auto max-w-5xl">
      <Link href="/" className="text-sm font-semibold text-emerald-800">← Ana sayfa</Link>
      <div className="mt-5 rounded-3xl bg-emerald-950 p-6 text-white sm:p-9">
        <span className="rounded-full bg-white/15 px-3 py-1 text-xs font-bold tracking-wide">DEMO SÜRÜMÜ</span>
        <h1 className="mt-4 text-3xl font-bold sm:text-4xl">Konaklama ve ulaşım</h1>
        <p className="mt-2 max-w-2xl text-emerald-100">Seyahatin için örnek otel ve araç seçeneklerini keşfet. Bu ekrandaki fiyatlar ve yerler örnektir.</p>
      </div>
      <div className="mt-6 flex gap-3">
        <button onClick={() => { setKind('hotel'); setNotice(''); }} className={kind === 'hotel' ? 'rounded-xl bg-emerald-800 px-5 py-3 font-semibold text-white' : 'rounded-xl border border-slate-300 bg-white px-5 py-3 font-semibold'}>🏨 Oteller</button>
        <button onClick={() => { setKind('car'); setNotice(''); }} className={kind === 'car' ? 'rounded-xl bg-emerald-800 px-5 py-3 font-semibold text-white' : 'rounded-xl border border-slate-300 bg-white px-5 py-3 font-semibold'}>🚗 Araç kiralama</button>
      </div>
      <section className={card + ' mt-4'}>
        <h2 className="text-xl font-bold">{kind === 'hotel' ? 'Konaklama ara' : 'Kiralık araç ara'}</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          <label className="text-sm font-medium">Şehir<input className={field + ' mt-1'} value={city} onChange={e => setCity(e.target.value)} placeholder="Örn. İstanbul" /></label>
          <label className="text-sm font-medium">{kind === 'hotel' ? 'Giriş tarihi' : 'Alış tarihi'}<input className={field + ' mt-1'} type="date" value={start} onChange={e => setStart(e.target.value)} /></label>
          <label className="text-sm font-medium">{kind === 'hotel' ? 'Çıkış tarihi' : 'İade tarihi'}<input className={field + ' mt-1'} type="date" value={end} onChange={e => setEnd(e.target.value)} /></label>
        </div>
        <p className="mt-3 text-xs text-slate-500">Arama sonuçları tanıtım amaçlı demo verileridir; sağlayıcılardan canlı müsaitlik alınmaz.</p>
      </section>
      {notice && <div role="status" className="mt-4 rounded-xl border border-amber-300 bg-amber-50 p-4 font-medium text-amber-950">{notice}</div>}
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        {kind === 'hotel' ? hotelResults.map((x, i) => <article className={card} key={x.name}><div className="flex items-start justify-between gap-3"><div><p className="text-sm font-semibold text-emerald-800">{x.city} · {'★'.repeat(x.stars)}</p><h3 className="mt-1 text-lg font-bold">{x.name}</h3></div><span className="rounded-lg bg-emerald-50 px-2 py-1 text-sm font-bold text-emerald-900">{x.score} / 10</span></div><p className="mt-3 text-sm text-slate-600">{x.features}</p><div className="mt-5 flex items-end justify-between gap-2"><p><strong className="text-2xl">₺{x.price.toLocaleString('tr-TR')}</strong><span className="text-sm text-slate-500"> / gece</span></p><button onClick={() => setNotice('Demo: ' + x.name + ' için örnek seçim yapıldı. Gerçek rezervasyon oluşturulmadı ve ödeme alınmadı.')} className="rounded-xl bg-emerald-800 px-4 py-3 text-sm font-semibold text-white">Detay / seç</button></div></article>) : carResults.map(x => <article className={card} key={x.name}><p className="text-sm font-semibold text-emerald-800">{x.city} · Araç kiralama</p><h3 className="mt-1 text-lg font-bold">{x.name}</h3><p className="mt-3 text-sm text-slate-600">{x.features}</p><div className="mt-5 flex items-end justify-between gap-2"><p><strong className="text-2xl">₺{x.price.toLocaleString('tr-TR')}</strong><span className="text-sm text-slate-500"> / gün</span></p><button onClick={() => setNotice('Demo: ' + x.name + ' için örnek seçim yapıldı. Gerçek araç rezervasyonu oluşturulmadı ve ödeme alınmadı.')} className="rounded-xl bg-emerald-800 px-4 py-3 text-sm font-semibold text-white">Detay / seç</button></div></article>)}
      </div>
      {(kind === 'hotel' ? hotelResults.length : carResults.length) === 0 && <p className={card + ' mt-4'}>Bu şehir için demo sonucu bulunamadı. İstanbul, İzmir, Nevşehir veya Antalya deneyebilirsin.</p>}
      <p className="mt-6 text-center text-xs text-slate-500">Demo arayüzüdür. Canlı rezervasyon, müsaitlik doğrulaması veya ödeme yapılmaz.</p>
    </div>
  </main>;
}
