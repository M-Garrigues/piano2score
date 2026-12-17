import { describe, expect, it } from 'vitest'
import { ApiError, errorMessage } from './api'

describe('errorMessage', () => {
  it('explique chaque plafond du jour', () => {
    expect(errorMessage(new ApiError(429, 'quota_exceeded'), 'fr')).toMatch(/Reviens demain/)
    expect(errorMessage(new ApiError(429, 'ip_quota_exceeded'), 'fr')).toMatch(/ce réseau/)
    expect(errorMessage(new ApiError(429, 'service_busy'), 'fr')).toMatch(/tous visiteurs confondus/)
    expect(errorMessage(new ApiError(403, 'bot_check_failed'), 'fr')).toMatch(/anti-robot/)
  })
  it('en anglais', () => {
    expect(errorMessage(new ApiError(429, 'service_busy'), 'en')).toMatch(/across all visitors/)
    expect(errorMessage(new ApiError(422, 'invalid_input', 'title'), 'en')).toMatch(/Title too long/)
    expect(errorMessage(new ApiError(422, 'invalid_input', 'zzz'), 'en')).toBe('Invalid input.')
  })
  it('retombe sur un message générique', () => {
    expect(errorMessage(new ApiError(500, 'inconnu'), 'fr')).toMatch(/de notre côté/)
    expect(errorMessage(new Error('x'), 'fr')).toMatch(/de notre côté/)
  })
})
