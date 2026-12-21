import { useEffect, useState } from 'react'
import { CircleMarker, MapContainer, Marker, TileLayer } from 'react-leaflet'
import L from 'leaflet'
import { motion } from 'framer-motion'
import { ArrowDownUp, ArrowRight, Bike, Bookmark, BusFront, Check, ChevronDown, Clock3, Compass, Globe2, LocateFixed, MapPin, Moon, Navigation, Search, ShieldCheck, SlidersHorizontal, Sparkles, Sun, UserRound, Volume2, Wallet, X } from 'lucide-react'
import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import 'leaflet/dist/leaflet.css'
import './App.css'
import './bussathi.css'
import { availableLanguages } from './i18n'
import { useTranslation } from 'react-i18next'
import CrowdBadge from './CrowdBadge'
import AssistantChat from './AssistantChat'
import VoiceInputButton from './VoiceInputButton'

type Stop = { id: number; name: string; name_en?: string; name_kn?: string; name_hi?: string; lat: number; lon: number; distance_km?: number; walk_minutes?: number; wheelchair_accessible?: boolean }
type Route = { id: number; short_name: string; long_name: string; long_name_en?: string; long_name_kn?: string; long_name_hi?: string; colour: string; frequency_minutes: number; first_departure: string; last_departure: string; stops: Stop[]; fare: number }
type Tab = 'Home' | 'Plan' | 'Routes' | 'Saved' | 'Profile'
type Option = { route_id: number; route: string; colour: string; duration_minutes: number; fare: number; transfers: number; walking_minutes: number; crowd_level?: string; crowd_confidence?: number; crowd_score?: number; crowd_source?: string; crowd_explanation?: string; show_crowd?: boolean }
type Eta = { predicted_arrival: string; source: string; explanation: string }
type Departure = { route_id: number; route: string; colour: string; scheduled_at: string; predicted_in_minutes: number; source: string; status: string; sample_data: boolean; crowd_level?: string; crowd_confidence?: number; crowd_source?: string; crowd_explanation?: string; show_crowd?: boolean }
const API = import.meta.env.VITE_API_BASE_URL || '/api/v1'
const center: [number, number] = [14.4644, 75.9218]
const names = ['KSRTC Bus Stand', 'City Bus Stand', 'Railway Station', 'PJ Extension', 'Bapuji Institute', 'Vidyanagar', 'Shamanur Road', 'District Hospital', 'Market Circle', 'Hadadi Road', 'Clock Tower', 'Avaragere Road']
const sampleStops: Stop[] = names.map((name, i) => ({ id: i + 1, name, name_en: name, name_kn: name, name_hi: name, lat: center[0] + ((i % 5) - 2) * 0.006, lon: center[1] + ((i % 7) - 3) * 0.007, distance_km: 0.2 + i * 0.11, walk_minutes: 3 + i }))
const specs: [string, string, string, number[]][] = [['1', 'KSRTC Stand – Vidyanagar', '#0fb5a6', [0, 1, 2, 3, 4, 5]], ['2', 'City Bus Stand – Shamanur', '#ff7a3d', [1, 10, 8, 6, 9]], ['3', 'Railway Station – Hadadi Road', '#7c6cf2', [2, 3, 4, 5, 9]], ['4', 'KSRTC Stand – Bapuji Campus', '#4da8ff', [0, 1, 4, 5, 6]], ['5', 'PJ Extension – Avaragere', '#e85d9e', [3, 2, 7, 8, 11]], ['6', 'City Bus Stand – BIET', '#77a63b', [1, 10, 7, 3, 4, 5]], ['7', 'Railway Station – Anekonda', '#d39414', [2, 3, 8, 6, 11]], ['8', 'KSRTC Stand – S.S. Layout', '#198a91', [0, 1, 7, 9, 5]]]
const sampleRoutes: Route[] = specs.map(([short_name, long_name, colour, indexes], i) => ({ id: i + 1, short_name, long_name, long_name_en: long_name, colour, frequency_minutes: 15 + i % 3 * 5, first_departure: '06:00', last_departure: '21:00', stops: indexes.map((index) => sampleStops[index]), fare: 10 + i }))
type Saved = { stops: number[]; routes: number[]; saveStop: (id: number) => void; saveRoute: (id: number) => void }
const useSaved = create<Saved>()(persist((set) => ({ stops: [], routes: [], saveStop: (id) => set((s) => ({ stops: s.stops.includes(id) ? s.stops.filter((n) => n !== id) : [...s.stops, id] })), saveRoute: (id) => set((s) => ({ routes: s.routes.includes(id) ? s.routes.filter((n) => n !== id) : [...s.routes, id] })) }), { name: 'bussathi-saved' }))
const stopIcon = L.divIcon({ className: 'marker-host', html: '<span class="stop-marker"><i></i></span>', iconSize: [28, 36], iconAnchor: [14, 33] })
const distanceKm = (a: number, b: number, c: number, d: number) => {
  const radians = (value: number) => value * Math.PI / 180
  const deltaLat = radians(c - a)
  const deltaLon = radians(d - b)
  const value = Math.sin(deltaLat / 2) ** 2 + Math.cos(radians(a)) * Math.cos(radians(c)) * Math.sin(deltaLon / 2) ** 2
  return 6371 * 2 * Math.atan2(Math.sqrt(value), Math.sqrt(1 - value))
}
const normalizeSearch = (value: string) => value.normalize('NFKD').toLocaleLowerCase().replace(/[^\p{L}\p{N}]+/gu, '').replace(/a$/, '')

function App() {
  const { t, i18n } = useTranslation()
  const language = i18n.resolvedLanguage ?? 'en'
  const setLanguage = (value: string) => { void i18n.changeLanguage(value); localStorage.setItem('bussathi-language', value) }
  const displayStop = (stop: Stop | undefined) => {
    if (!stop) return ''
    const english = stop.name_en || stop.name
    const localized = language === 'kn' ? stop.name_kn : language === 'hi' ? stop.name_hi : english
    if (localized && localized !== english) return localized
    const key = english.toLowerCase().replace(/[^a-z0-9]/g, '')
    return language === 'en' ? english : t(`placeNames.${key}`, { defaultValue: english })
  }
  const displayRoute = (route: Route | undefined) => {
    if (!route) return ''
    const english = route.long_name_en || route.long_name
    const localized = language === 'kn' ? route.long_name_kn : language === 'hi' ? route.long_name_hi : english
    return localized && localized !== english ? localized : language === 'en' ? english : t(`routeNames.route${route.short_name}`, { defaultValue: english })
  }
  const chooseStopFromVoice = (value: string, setter: (id: number) => void) => {
    const query = normalizeSearch(value)
    const match = stops.find((stop) => [stop.name, stop.name_en, stop.name_kn, stop.name_hi].some((name) => name && (normalizeSearch(name).includes(query) || query.includes(normalizeSearch(name)))))
    if (match) setter(match.id)
    else setSearch(value)
  }
  const speakItinerary = (option: Option) => {
    if (!('speechSynthesis' in window)) return
    const text = `${t('plan.walkTo', { minutes: 4, stop: displayStop(stops.find((stop) => stop.id === from)) })}. ${t('plan.board', { route: option.route })}. ${t('plan.arrive', { stop: displayStop(stops.find((stop) => stop.id === to)) })}. ${t('common.scheduled')}.`
    const speech = new SpeechSynthesisUtterance(text)
    speech.lang = language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    window.speechSynthesis.speak(speech)
  }
  const [tab, setTab] = useState<Tab>('Home')
  const [stops, setStops] = useState(sampleStops)
  const [routes, setRoutes] = useState(sampleRoutes)
  const [offline, setOffline] = useState(true)
  const [userLocation, setUserLocation] = useState<[number, number] | null>(null)
  const [search, setSearch] = useState('')
  const [selectedStop, setSelectedStop] = useState<number | null>(null)
  const [routeId, setRouteId] = useState<number | null>(null)
  const [from, setFrom] = useState(1)
  const [to, setTo] = useState(6)
  const [preference, setPreference] = useState('Fastest')
  const [options, setOptions] = useState<Option[]>([])
  const [expanded, setExpanded] = useState<number | null>(null)
  const [etaByRoute, setEtaByRoute] = useState<Record<number, Eta>>({})
  const [etaLoading, setEtaLoading] = useState<number | null>(null)
  const [departures, setDepartures] = useState<{ stopId: number; items: Departure[]; message?: string } | null>(null)
  const [departureLoading, setDepartureLoading] = useState<number | null>(null)
  const [dark, setDark] = useState(localStorage.getItem('bussathi-theme') === 'dark')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)
  const [ratedOptions, setRatedOptions] = useState<number[]>([])
  const saved = useSaved()
  useEffect(() => {
    setStops((current) => current.map((stop) => ({ ...stop, name: displayStop(stop) })))
    setRoutes((current) => current.map((route) => ({ ...route, long_name: displayRoute(route), stops: route.stops.map((stop) => ({ ...stop, name: displayStop(stop) })) })))
  }, [language])
  useEffect(() => { Promise.all([fetch(`${API}/routes`), fetch(`${API}/stops/nearby?lat=14.4644&lon=75.9218&radius=5`)]).then(async ([r, s]) => { if (!r.ok || !s.ok) throw new Error('offline'); const fetchedRoutes = await r.json() as Route[]; const fetchedStops = await s.json() as Stop[]; setRoutes(fetchedRoutes.map((route) => ({ ...route, long_name: displayRoute(route), stops: route.stops.map((stop) => ({ ...stop, name: displayStop(stop) })) }))); setStops(fetchedStops.map((stop) => ({ ...stop, name: displayStop(stop) }))); setOffline(false) }).catch(() => setOffline(true)) }, [language])
  const currentRoute = routes.find((r) => r.id === routeId)
  const [crowdByStop, setCrowdByStop] = useState<Record<number, Option>>({})
  useEffect(() => {
    if (!currentRoute) { setCrowdByStop({}); return }
    Promise.all(currentRoute.stops.map(async (stop) => {
      try {
        const response = await fetch(`${API}/crowd-level?route_id=${currentRoute.id}&stop_id=${stop.id}`)
        return response.ok ? [stop.id, await response.json() as Option] as const : null
      } catch { return null }
    })).then((items) => setCrowdByStop(Object.fromEntries(items.filter((item): item is readonly [number, Option] => item !== null))))
  }, [currentRoute?.id])
  const filteredRoutes = routes.filter((r) => [r.short_name, r.long_name_en, r.long_name_kn, r.long_name_hi].some((value) => value && normalizeSearch(value).includes(normalizeSearch(search))))
  const changeTab = (next: Tab) => { setTab(next); setRouteId(null); setExpanded(null) }
  const locate = () => {
    if (!navigator.geolocation) { setNotice(t('home.locationUnavailable')); return }
    setNotice(t('home.locationRequesting'))
    navigator.geolocation.getCurrentPosition((position) => {
      const { latitude, longitude } = position.coords
      setUserLocation([latitude, longitude])
      setNotice(t('home.locationAccuracy', { accuracy: Math.round(position.coords.accuracy) }))
      fetch(`${API}/stops/nearby?lat=${latitude}&lon=${longitude}&radius=5`)
        .then((response) => response.ok ? response.json() as Promise<Stop[]> : Promise.reject())
        .then(setStops)
        .catch(() => setStops(sampleStops.map((stop) => {
          const distance = distanceKm(latitude, longitude, stop.lat, stop.lon)
          return { ...stop, distance_km: distance, walk_minutes: Math.max(1, Math.round(distance * 12)) }
        }).sort((a, b) => (a.distance_km ?? 0) - (b.distance_km ?? 0))))
    }, () => setNotice(t('home.locationDenied')), { timeout: 8000 })
  }
  const plan = async () => {
    setEtaByRoute({})
    setEtaLoading(null)
    setLoading(true)
    try { const result = await fetch(`${API}/plan?from_stop=${from}&to_stop=${to}&preference=${preference.toLowerCase().replace(' ', '_')}`); if (!result.ok) throw new Error(); setOptions((await result.json() as { options: Option[] }).options) }
    catch { const found = routes.flatMap((r) => { const a = r.stops.findIndex((s) => s.id === from); const b = r.stops.findIndex((s) => s.id === to); if (a < 0 || b < 0) return []; const hops = Math.abs(b - a); return [{ route_id: r.id, route: r.short_name, colour: r.colour, duration_minutes: 8 * hops + 8, fare: Math.round(r.fare * Math.max(hops, 1) / 5), transfers: 0, walking_minutes: 4 }] }).sort((a, b) => preference === 'Cheapest' ? a.fare - b.fare : a.duration_minutes - b.duration_minutes); setOptions(found.slice(0, 4)) }
    finally { setLoading(false) }
  }
  const selectStop = async (stopId: number) => {
    setSelectedStop(stopId)
    setDepartureLoading(stopId)
    try {
      const response = await fetch(`${API}/stops/${stopId}/departures`)
      if (!response.ok) throw new Error('Departures unavailable')
      const result = await response.json() as { departures: Departure[] }
      setDepartures({ stopId, items: result.departures })
    } catch {
      setDepartures({ stopId, items: [], message: 'Sample departures unavailable while offline. No live arrival data is connected.' })
    } finally { setDepartureLoading(null) }
  }
  const toggleOption = async (option: Option) => {
    if (expanded === option.route_id) { setExpanded(null); return }
    setExpanded(option.route_id)
    if (etaByRoute[option.route_id]) return
    setEtaLoading(option.route_id)
    try {
      const response = await fetch(`${API}/predict/eta?route_id=${option.route_id}&stop_id=${to}`)
      if (!response.ok) throw new Error('ETA unavailable')
      const eta = await response.json() as Eta
      setEtaByRoute((current) => ({ ...current, [option.route_id]: eta }))
    } catch {
      setEtaByRoute((current) => ({ ...current, [option.route_id]: { predicted_arrival: '', source: 'unavailable', explanation: 'Schedule estimate unavailable. All displayed times remain illustrative sample data.' } }))
    } finally { setEtaLoading(null) }
  }
  const submitCrowdRating = async (option: Option, rating: string) => {
    const response = await fetch(`${API}/crowd-reports`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ route_id: option.route_id, stop_id: to, rating }) }).catch(() => null)
    if (response?.ok) setRatedOptions((current) => [...new Set([...current, option.route_id])])
  }
  const nav: { name: Tab; icon: typeof Compass }[] = [{ name: 'Home', icon: Compass }, { name: 'Plan', icon: Navigation }, { name: 'Routes', icon: BusFront }, { name: 'Saved', icon: Bookmark }, { name: 'Profile', icon: UserRound }]

  return <div className={`app-shell ${dark ? 'dark' : ''}`} lang={language}>
    <header className="topbar"><button className="brand" onClick={() => changeTab('Home')}><span className="brand-mark"><BusFront size={20} /></span><span>bus<span className="brand-accent">sathi</span><small>{t('common.tagline')}</small></span></button><div className="topbar-right"><VoiceInputButton language={language} onTranscript={(text) => { setSearch(text); changeTab('Routes') }} /><label className="top-language" aria-label={t('profile.language')}><Globe2 size={16} /><select className="language-select" value={language} onChange={(event) => setLanguage(event.target.value)} aria-label={t('profile.language')}>{availableLanguages.map((code) => <option value={code} key={code}>{i18n.t('meta.languageName', { lng: code })}</option>)}</select></label><span className={`connection ${offline ? 'is-offline' : ''}`}><i />{offline ? t('common.sampleMode') : t('common.sampleSchedules')}</span><button className="avatar" onClick={() => changeTab('Profile')} aria-label={t('nav.profile')}>R</button></div></header>
    <div className="layout"><aside className="sidebar"><div className="city-picker"><span className="city-icon"><MapPin size={17} /></span><span><b>Davanagere</b><small>Karnataka, India</small></span><ChevronDown size={16} /></div><nav aria-label={t('common.mainNavigation')}>{nav.map(({ name, icon: Icon }) => <button key={name} className={`nav-link ${tab === name ? 'active' : ''}`} onClick={() => changeTab(name)}><Icon size={19} /><span>{t(`nav.${name.toLowerCase()}`)}</span></button>)}</nav><div className="sidebar-bottom"><div className="help-card"><Sparkles size={18} /><b>{t('sidebar.moving')}</b><p>{t('sidebar.help')}</p><span className="sdg-chip">{t('sidebar.sdg')}</span></div><div className="sidebar-footer"><ShieldCheck size={14} /> {t('sidebar.privacy')}</div></div></aside>
      <main className="main-content"><div className="mobile-welcome"><div><span className="eyebrow">{t('home.eyebrow')}</span><h1>{t('home.title')}</h1></div><button className="icon-btn" onClick={locate} aria-label={t('common.locate')}><LocateFixed size={20} /></button></div><>
        {tab === 'Home' && <motion.section key="home" className="home-view" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}><div className="welcome-language"><span>{t('profile.language')}</span>{availableLanguages.map((code) => <button key={code} className={language === code ? 'selected' : ''} onClick={() => setLanguage(code)}>{i18n.t('meta.languageName', { lng: code })}</button>)}</div><div className="home-heading"><div><span className="eyebrow">{t('home.eyebrow')}</span><h1>{t('home.title')}</h1><p>{t('home.subtitle')}</p></div><button className="location-button" onClick={locate}><LocateFixed size={17} /> {t('common.location')}</button></div><div className="home-grid"><div className="map-card"><div className="map-search"><Search size={18} /><input placeholder={t('home.searchPlaceholder')} aria-label={t('common.search')} value={search} onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && changeTab('Routes')} /><VoiceInputButton language={language} onTranscript={(text) => setSearch(text)} /><button onClick={() => changeTab('Routes')} aria-label={t('common.search')}>↵</button></div><MapContainer key={userLocation?.join(',') ?? 'davanagere'} center={userLocation ?? center} zoom={14} scrollWheelZoom={false} zoomControl={false} className="map-canvas" aria-label={t('home.sampleRoutesSub')}><TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url={import.meta.env.VITE_OSM_TILE_URL || 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'} />{stops.map((s) => <Marker key={s.id} position={[s.lat, s.lon]} icon={stopIcon} eventHandlers={{ click: () => setSelectedStop(s.id) }} />)}{userLocation && <CircleMarker center={userLocation} radius={8} pathOptions={{ color: '#ffffff', weight: 3, fillColor: '#4da8ff', fillOpacity: 1 }} />}</MapContainer><div className="map-chip"><span className="pulse-dot" /> {userLocation ? t('home.yourLocation') : t('home.sampleNote')}</div><button className="map-locate" onClick={locate} aria-label={t('common.locate')}><LocateFixed size={18} /></button></div><section className="nearby-panel"><div className="section-title"><div><span className="eyebrow">{t('home.around')}</span><h2>{t('home.nearby')}</h2></div><button className="text-button" onClick={() => changeTab('Routes')}>{t('home.explore')} <ArrowRight size={14} /></button></div><div className="quick-chips"><button onClick={() => { setFrom(1); changeTab('Plan') }}>⌂ &nbsp;{t('home.home')}</button><button onClick={() => { setFrom(5); changeTab('Plan') }}>▦ &nbsp;{t('home.work')}</button><button onClick={() => changeTab('Saved')}><Bookmark size={14} /> {t('home.saved')}</button></div>{notice && <div className="inline-message">{notice}<button onClick={() => setNotice('')} aria-label={t('common.dismiss')}><X size={14} /></button></div>}<div className="stops-list">{stops.slice(0, 5).map((s, i) => <article key={s.id} className={`stop-row ${selectedStop === s.id ? 'selected' : ''}`} onClick={() => void selectStop(s.id)}><span className={`stop-glyph glyph-${i % 4}`}><BusFront size={17} /></span><div className="stop-info"><b>{s.name}</b><small><MapPin size={12} /> {t('home.walkDistance', { minutes: s.walk_minutes ?? 4, distance: s.distance_km?.toFixed(1) ?? '0.4' })}</small></div><div className="next-bus"><b>{5 + i * 3}<small> {t('plan.walk')}</small></b><span>{t('home.routeNumber', { number: i + 1 })}</span></div><button className={`save-stop ${saved.stops.includes(s.id) ? 'saved' : ''}`} aria-label={t('home.saveStop')} onClick={(e) => { e.stopPropagation(); saved.saveStop(s.id) }}><Bookmark size={16} fill={saved.stops.includes(s.id) ? 'currentColor' : 'none'} /></button></article>)}</div>{selectedStop !== null && <div className="departures-panel"><b>{t('home.departures')} · {stops.find((stop) => stop.id === selectedStop)?.name}</b>{departureLoading === selectedStop ? <small>{t('home.loadingDepartures')}</small> : departures?.stopId === selectedStop ? departures.message ? <small>{departures.message}</small> : departures.items.length ? departures.items.slice(0, 3).map((departure) => <span key={`${departure.route_id}-${departure.scheduled_at}`}><i style={{ background: departure.colour }} /> {t('home.routeNumber', { number: departure.route })} · {departure.scheduled_at} <small>({t('common.scheduled')})</small><CrowdBadge crowd={departure} /></span>) : <small>{t('home.noDepartures')}</small> : <small>{t('home.chooseStop')}</small>}</div>}<div className="sample-note"><span>i</span> {t('home.sampleNote')}</div></section></div><div className="feature-row"><div className="feature-banner"><span className="banner-icon"><Sparkles size={21} /></span><div><b>{t('home.planBanner')}</b><span>{t('home.planSub')}</span></div><button className="primary-button" onClick={() => changeTab('Plan')} aria-label={t('plan.title')}><ArrowRight size={19} /></button><div className="banner-decoration" /></div><div className="weather-card"><BusFront size={21} /><div><b>{routes.length} {t('home.sampleRoutes')}</b><small>{t('home.sampleRoutesSub')}</small></div></div></div></motion.section>}
        {tab === 'Plan' && <motion.section key="plan" className="page-view" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}><div className="page-header"><span className="eyebrow">{t('plan.eyebrow')}</span><h1>{t('plan.title')}</h1><p>{t('plan.subtitle')}</p></div><div className="planner-card"><div className="planner-fields"><label className="place-field"><span className="field-dot origin-dot" /><span>{t('plan.from')}</span><select value={from} onChange={(e) => setFrom(Number(e.target.value))}>{stops.map((s) => <option key={s.id} value={s.id}>{displayStop(s)}</option>)}</select><VoiceInputButton language={language} onTranscript={(text) => chooseStopFromVoice(text, setFrom)} /></label><button className="swap-button" onClick={() => { setFrom(to); setTo(from) }} aria-label={t('common.back')}><ArrowDownUp size={17} /></button><label className="place-field"><span className="field-dot destination-dot" /><span>{t('plan.to')}</span><select value={to} onChange={(e) => setTo(Number(e.target.value))}>{stops.map((s) => <option key={s.id} value={s.id}>{displayStop(s)}</option>)}</select><VoiceInputButton language={language} onTranscript={(text) => chooseStopFromVoice(text, setTo)} /></label></div><div className="plan-controls"><div className="depart-control"><Clock3 size={16} /><span>{t('plan.depart')}</span><select aria-label={t('plan.depart')}><option>{t('plan.now')}</option><option>{t('plan.in30')}</option><option>{t('plan.tomorrow')}</option></select></div><div className="preference-control"><span><SlidersHorizontal size={15} /> {t('plan.prefer')}</span><div>{[['Fastest', 'fastest'], ['Cheapest', 'cheapest'], ['Less walking', 'lessWalking'], ['Less crowded', 'lessCrowded']].map(([value, key]) => <button key={value} className={preference === value ? 'chosen' : ''} onClick={() => setPreference(value)}>{t(`plan.${key}`)}</button>)}</div></div></div><button className="primary-button plan-submit" onClick={plan} disabled={loading}>{loading ? t('plan.finding') : <><Search size={17} /> {t('plan.find')}</>}</button></div><div className="results-heading"><div><span className="eyebrow">{t('plan.results')}</span><h2>{options.length ? t('plan.ways', { count: options.length }) : t('plan.options')}</h2></div><span className="result-note"><Sparkles size={14} /> {t('plan.smart')}</span></div>{options.length ? <div className="options-list">{options.map((o, i) => <article className={`option-card ${i === 0 ? 'recommended' : ''}`} key={o.route_id}><div className="option-top"><div className="option-time"><b>{o.duration_minutes}<small> min</small></b><span>{i === 0 ? t('plan.best') : t('plan.alternative')}</span></div><div className="route-line"><span className="route-badge" style={{ background: o.colour }}>BUS {o.route}</span><div className="segment-line"><i style={{ background: o.colour }} /><i /></div><span className="transfer-label">{o.transfers ? `${o.transfers} ${t('plan.change')}` : t('plan.direct')}</span></div><button className="option-arrow" onClick={() => toggleOption(o)} aria-label={t('plan.itinerary')}><ArrowRight size={18} /></button></div><div className="option-meta"><span><Wallet size={15} /> ₹{o.fare} <small>{t('plan.sampleFare')}</small></span><span><Bike size={15} /> {o.walking_minutes} {t('plan.walk')}</span><span><Clock3 size={15} /> {t('plan.sampleSchedule')}</span><CrowdBadge crowd={o} /></div>{expanded === o.route_id && <div className="itinerary"><p>{t('plan.walkTo', { minutes: 4, stop: displayStop(stops.find((s) => s.id === from)) })}</p><p>{t('plan.board', { route: o.route })}</p><p>{t('plan.arrive', { stop: displayStop(stops.find((s) => s.id === to)) })}</p>{etaLoading === o.route_id ? <small>{t('common.loading')}</small> : <small>{etaByRoute[o.route_id]?.predicted_arrival ? `${t('common.estimated')}: ${new Intl.DateTimeFormat(language, { hour: '2-digit', minute: '2-digit' }).format(new Date(etaByRoute[o.route_id].predicted_arrival))} · ${etaByRoute[o.route_id].source}` : etaByRoute[o.route_id]?.explanation ?? t('plan.sampleSchedule')}</small>}<button className="voice-button" hidden={!('speechSynthesis' in window)} onClick={() => speakItinerary(o)} aria-label={t('plan.itinerary')}><Volume2 size={16} /></button></div>}</article>)}</div> : <div className="empty-results"><div className="empty-icon"><Navigation size={24} /></div><h3>{t('plan.ready')}</h3><p>{t('plan.empty')}</p></div>}<div className="honesty-banner"><ShieldCheck size={17} /><span>{t('plan.honesty')}</span></div></motion.section>}
        {tab === 'Routes' && <motion.section key="routes" className="page-view" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}><div className="page-header"><span className="eyebrow">{t('routes.eyebrow')}</span><h1>{currentRoute ? t('routes.routeTitle', { number: currentRoute.short_name }) : t('routes.title')}</h1><p>{currentRoute ? displayRoute(currentRoute) : t('routes.subtitle')}</p></div>{currentRoute ? <><button className="back-link" onClick={() => setRouteId(null)}>← {t('routes.all')}</button><div className="route-detail-card"><div className="route-detail-head" style={{ background: `linear-gradient(125deg, ${currentRoute.colour}, ${currentRoute.colour}bb)` }}><span className="route-number-large">{currentRoute.short_name}</span><div><span>{t('routes.detail')}</span><h2>{displayRoute(currentRoute)}</h2><p>{t('routes.frequency', { minutes: currentRoute.frequency_minutes })} · {currentRoute.first_departure}–{currentRoute.last_departure}</p></div><button className="white-icon" onClick={() => saved.saveRoute(currentRoute.id)} aria-label={t('common.saveRoute')}><Bookmark /></button></div><div className="route-stops">{currentRoute.stops.map((s, i) => <div className="route-stop-line" key={`${s.id}-${i}`}><span className="route-stop-dot" style={{ borderColor: currentRoute.colour }} /><div><b>{s.name}</b><small>{i === 0 ? t('routes.first') : t('routes.minutesFromStart', { minutes: 8 * i })} · {s.wheelchair_accessible ? t('routes.stepFree') : t('routes.accessUnknown')}</small></div><span className="stop-time">{new Intl.DateTimeFormat(language, { hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(2026, 0, 1, 6, Math.floor(i * currentRoute.frequency_minutes / 60), (i * currentRoute.frequency_minutes) % 60))}</span></div>)}</div><div className="route-foot"><span><Wallet size={16} /> {t('routes.fromFare', { fare: new Intl.NumberFormat(language, { maximumFractionDigits: 0 }).format(currentRoute.fare) })}</span><span><Clock3 size={16} /> {t('plan.sampleSchedule')}</span></div></div></> : <><div className="route-search"><Search size={18} /><input placeholder={t('routes.search')} aria-label={t('routes.search')} value={search} onChange={(e) => setSearch(e.target.value)} /><SlidersHorizontal size={17} /></div><div className="route-count">{filteredRoutes.length} {t('routes.count')} <span>· Davanagere</span></div><div className="route-list">{filteredRoutes.map((r) => <button className="route-card" key={r.id} onClick={() => setRouteId(r.id)}><span className="route-square" style={{ background: r.colour }}>{r.short_name}</span><span className="route-card-text"><b>{displayRoute(r)}</b><small>{r.stops[0]?.name} <ArrowRight size={11} /> {r.stops.at(-1)?.name}</small></span><span className="frequency"><b>{r.frequency_minutes}</b><small>{t('common.minutes')}</small></span><ChevronDown className="route-chevron" size={17} /></button>)}</div><div className="sample-note page-note"><span>i</span> {t('routes.sampleNote')}</div></>}</motion.section>}
        {tab === 'Saved' && <motion.section key="saved" className="page-view" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}><div className="page-header"><span className="eyebrow">{t('saved.eyebrow')}</span><h1>{t('saved.title')}</h1><p>{t('saved.subtitle')}</p></div>{!saved.stops.length && !saved.routes.length ? <div className="empty-results"><div className="empty-icon"><Bookmark size={24} /></div><h3>{t('saved.emptyTitle')}</h3><p>{t('saved.empty')}</p><button className="primary-button" onClick={() => changeTab('Home')}>{t('saved.explore')}</button></div> : <>{saved.stops.map((id) => { const s = stops.find((item) => item.id === id); return s && <button className="saved-item" key={id} onClick={() => saved.saveStop(id)}><MapPin size={18} /><b>{s.name}</b><X size={16} /></button> })}{saved.routes.map((id) => { const r = routes.find((item) => item.id === id); return r && <button className="saved-item" key={id} onClick={() => { setRouteId(id); setTab('Routes') }}><span className="mini-route" style={{ background: r.colour }}>{r.short_name}</span><b>{r.long_name}</b><ArrowRight size={16} /></button> })}</>}</motion.section>}
        {tab === 'Profile' && <motion.section key="profile" className="page-view" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}><div className="page-header"><span className="eyebrow">{t('profile.eyebrow')}</span><h1>{t('profile.title')}</h1><p>{t('profile.subtitle')}</p></div><div className="profile-card"><div className="profile-avatar">R</div><div><h2>Riya Sharma</h2><p>{t('profile.guest')}</p></div><span className="guest-pill">{t('profile.guestTag')}</span></div><div className="settings-card"><h3>{t('profile.appearance')}</h3><button className="setting-row" onClick={() => { const value = !dark; setDark(value); localStorage.setItem('bussathi-theme', value ? 'dark' : 'light') }}><span className="setting-icon">{dark ? <Moon size={18} /> : <Sun size={18} />}</span><span><b>{t('profile.dark')}</b><small>{t('profile.darkHint')}</small></span><span className={`toggle ${dark ? 'on' : ''}`}><i /></span></button><h3>{t('profile.language')}</h3><div className="language-options">{availableLanguages.map((code) => <button className={language === code ? 'selected' : ''} key={code} onClick={() => setLanguage(code)}>{i18n.t('meta.languageName', { lng: code })}{language === code && <Check size={15} />}</button>)}</div><p className="language-hint">{t('profile.languageHint')}</p><h3>{t('profile.about')}</h3><div className="privacy-row"><ShieldCheck size={18} /><span><b>{t('profile.privacy')}</b><small>{t('profile.privacyHint')}</small></span></div></div></motion.section>}
      </>{tab === 'Home' && <section className="welcome-language"><span>{t('profile.language')}</span>{availableLanguages.map((code) => <button key={code} className={language === code ? 'selected' : ''} onClick={() => setLanguage(code)}>{i18n.t('meta.languageName', { lng: code })}</button>)}{departures?.items.map((departure) => <div className="crowd-row" key={`crowd-${departure.route_id}`}><span>{t('home.routeNumber', { number: departure.route })}</span><CrowdBadge crowd={departure} /></div>)}</section>}{tab === 'Routes' && currentRoute && <section className="settings-card crowd-route-list"><h3>{t('routes.crowd')}</h3><p>{t('common.crowdEstimate')}</p>{currentRoute.stops.map((stop) => <div className="crowd-row" key={stop.id}><span>{stop.name}</span><CrowdBadge crowd={crowdByStop[stop.id]} /></div>)}</section>}{tab === 'Plan' && options.map((option) => <section className="settings-card crowd-rating" key={`rating-${option.route_id}`}><h3>{t('ratings.title')}</h3>{ratedOptions.includes(option.route_id) ? <p>{t('ratings.thanks')}</p> : <div className="language-options">{[['Empty', 'empty'], ['Seats available', 'seats'], ['Standing', 'standing'], ['Packed', 'packed']].map(([value, key]) => <button key={value} onClick={() => void submitCrowdRating(option, value)}>{t(`ratings.${key}`)}</button>)}</div>}</section>)}</main><nav className="mobile-nav" aria-label={t('common.mobileNavigation')}>{nav.map(({ name, icon: Icon }) => <button key={name} className={tab === name ? 'active' : ''} onClick={() => changeTab(name)}><Icon size={20} /><span>{t(`nav.${name.toLowerCase()}`)}</span></button>)}</nav><AssistantChat language={language} onOpenCard={(card) => { if (card.type === 'trip') { const data = card.data as { from_stop?: number; to_stop?: number }; if (data.from_stop) setFrom(data.from_stop); if (data.to_stop) setTo(data.to_stop); setTab('Plan') } else if (card.type === 'departures') { setTab('Home') } else if (card.type === 'fare' || card.type === 'alert' || card.type === 'crowd') { setTab('Routes') } }} /></div>
  </div>
}
export default App
