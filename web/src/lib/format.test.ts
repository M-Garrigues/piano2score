import { describe, expect, it } from 'vitest'
import { checkFile, duration, isActive, progress } from './format'

const LIM = { max_seconds: 600, max_bytes: 300 * 2 ** 20, jobs_per_day: 5, result_hours: 48 }

describe('format', () => {
  it('durées', () => {
    expect(duration(95.4)).toBe('1 min 35 s')
    expect(duration(600)).toBe('10 min')
    expect(duration(42)).toBe('42 s')
  })

  it('contrôle du fichier avant envoi', () => {
    expect(checkFile('Prélude.MP3', 1000, 120, LIM)).toBeNull()
    expect(checkFile('video.mp4', 1000, null, LIM)).toBeNull()
    expect(checkFile('partition.pdf', 1000, null, LIM)).toMatch(/Format/)
    expect(checkFile('sansextension', 1000, null, LIM)).toMatch(/Format/)
    expect(checkFile('a.wav', 400 * 2 ** 20, null, LIM)).toMatch(/trop lourd \(400 Mo, maximum 300 Mo\)/)
    expect(checkFile('a.wav', 1000, 601, LIM)).toBeNull()
    expect(checkFile('a.wav', 1000, 700, LIM)).toMatch(/trop long \(11 min 40 s, maximum 10 min\)/)
  })

  it('avancement estimé, plafonné avant la fin', () => {
    expect(progress({ status: 'queued' })).toBeNull()
    expect(progress({ status: 'running', eta_seconds: 100, elapsed_seconds: 50 })).toBe(0.5)
    expect(progress({ status: 'running', eta_seconds: 100, elapsed_seconds: 500 })).toBe(0.97)
    expect(progress({ status: 'running', eta_seconds: null, elapsed_seconds: 5 })).toBeNull()
    expect(progress({ status: 'done' })).toBe(1)
  })

  it('états actifs', () => {
    expect(isActive('running')).toBe(true)
    expect(isActive('done')).toBe(false)
  })
})
