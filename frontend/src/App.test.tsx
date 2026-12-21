import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import CrowdBadge from './CrowdBadge'
import i18n from './i18n'

vi.mock('react-leaflet', () => ({
  CircleMarker: () => null,
  MapContainer: ({ children }: { children: React.ReactNode }) => <div aria-label="Map">{children}</div>,
  Marker: () => null,
  TileLayer: () => null,
}))

afterEach(() => { cleanup(); localStorage.clear(); void i18n.changeLanguage('en') })

describe('BusSathi passenger experience', () => {
  it('shows nearby stops with a clear sample-data label', () => {
    render(<App />)
    expect(screen.getByText('Nearby stops')).toBeInTheDocument()
    expect(screen.getAllByText(/Not official transit data/).length).toBeGreaterThan(0)
    expect(screen.getByText('KSRTC Bus Stand')).toBeInTheDocument()
    expect(screen.getByText('3 min walk · 0.2 km')).toBeInTheDocument()
    expect(screen.getByText('Route 1')).toBeInTheDocument()
  })

  it('switches to route search and filters the sample network', async () => {
    render(<App />)
    fireEvent.click(within(screen.getByRole('navigation', { name: 'Main navigation' })).getByRole('button', { name: 'Routes' }))
    expect(await screen.findByRole('heading', { name: 'Explore routes' })).toBeInTheDocument()
    fireEvent.change(screen.getByPlaceholderText('Search route number or destination'), { target: { value: 'Shamanur' } })
    expect(screen.getByText('City Bus Stand – Shamanur')).toBeInTheDocument()
  })

  it('persists dark appearance preference', async () => {
    render(<App />)
    fireEvent.click(within(screen.getByRole('navigation', { name: 'Main navigation' })).getByRole('button', { name: 'Profile' }))
    fireEvent.click(await screen.findByRole('button', { name: /Dark appearance/ }))
    expect(localStorage.getItem('bussathi-theme')).toBe('dark')
  })

  it('switches language immediately and remembers it after reload', () => {
    render(<App />)
    fireEvent.change(screen.getAllByRole('combobox', { name: 'Language' })[0], { target: { value: 'kn' } })
    expect(screen.getAllByRole('heading', { name: 'ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು, ರಿಯಾ?' }).length).toBeGreaterThan(0)
    expect(localStorage.getItem('bussathi-language')).toBe('kn')
  })

  it('translates the planner and includes the less-crowded preference', () => {
    render(<App />)
    fireEvent.change(screen.getAllByRole('combobox', { name: 'Language' })[0], { target: { value: 'hi' } })
    fireEvent.click(within(screen.getByRole('navigation', { name: 'मुख्य नेविगेशन' })).getByRole('button', { name: 'योजना' }))
    expect(screen.getByRole('heading', { name: 'अपनी यात्रा की योजना बनाएँ' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'कम भीड़' })).toBeInTheDocument()
  })

  it('labels crowd hints as estimates and hides low-confidence values', () => {
    const { rerender } = render(<CrowdBadge crowd={{ crowd_level: 'High', crowd_confidence: 0.8, show_crowd: true }} />)
    expect(screen.getByLabelText('High, Estimated')).toHaveAttribute('title', 'Estimated from past trips and passenger reports. Not live.')
    rerender(<CrowdBadge crowd={{ crowd_level: 'Low', crowd_confidence: 0.2, show_crowd: false }} />)
    expect(screen.queryByLabelText('Low, Estimated')).not.toBeInTheDocument()
  })
})
