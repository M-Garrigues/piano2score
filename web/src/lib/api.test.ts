import { describe, expect, it } from 'vitest'
import { ApiError, errorMessage } from './api'

describe('errorMessage', () => {
  it('explique chaque plafond du jour', () => {
    expect(errorMessage(new ApiError(429, 'quota_exceeded'))).toMatch(/Reviens demain/)
    expect(errorMessage(new ApiError(429, 'ip_quota_exceeded'))).toMatch(/ce réseau/)
    expect(errorMessage(new ApiError(429, 'service_busy'))).toMatch(/tous visiteurs confondus/)
    expect(errorMessage(new ApiError(403, 'bot_check_failed'))).toMatch(/anti-robot/)
  })
  it('retombe sur un message générique', () => {
    expect(errorMessage(new ApiError(500, 'inconnu'))).toMatch(/de notre côté/)
    expect(errorMessage(new Error('x'))).toMatch(/de notre côté/)
  })
})
