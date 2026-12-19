import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App'

vi.mock('react-leaflet', () => ({
  CircleMarker: () => null,
  MapContainer: ({ children }: { children: React.ReactNode }) => <div aria-label="Map">{children}</div>,
  Marker: () => null,
  TileLayer: () => null,
}))

afterEach(() => { cleanup(); localStorage.clear() })

describe('BusSathi passenger experience', () => {
  it('shows nearby stops with a clear sample-data label', () => {
    render(<App />)
    expect(screen.getByText('Nearby stops')).toBeInTheDocument()
    expect(screen.getByText(/Not official transit data/)).toBeInTheDocument()
    expect(screen.getByText('KSRTC Bus Stand')).toBeInTheDocument()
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
})
