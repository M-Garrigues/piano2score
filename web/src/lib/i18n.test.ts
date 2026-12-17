import { describe, expect, it } from 'vitest'
import { DICTS, detect, type Dict } from './i18n.svelte'

/** Chemins des feuilles d'un dictionnaire, avec leur type (string, function, nombre d'éléments). */
function shape(o: unknown, path = ''): string[] {
  if (Array.isArray(o)) return [`${path}[${o.length}]`, ...o.flatMap((v, i) => shape(v, `${path}[${i}]`))]
  if (o && typeof o === 'object')
    return Object.entries(o).flatMap(([k, v]) => shape(v, path ? `${path}.${k}` : k))
  return [`${path}:${typeof o}`]
}

describe('i18n', () => {
  it('détection : choix mémorisé, puis première langue fr ou en du navigateur, sinon en', () => {
    expect(detect(['fr-FR', 'en-US'], null)).toBe('fr')
    expect(detect(['en-US', 'fr'], null)).toBe('en')
    expect(detect(['de-DE', 'fr-CH'], null)).toBe('fr')
    expect(detect(['FR'], null)).toBe('fr')
    expect(detect(['de-DE', 'ja'], null)).toBe('en')
    expect(detect([], null)).toBe('en')
    expect(detect(['fr-FR'], 'en')).toBe('en')
    expect(detect(['en-GB'], 'fr')).toBe('fr')
    expect(detect(['en-GB'], 'de')).toBe('en') // valeur mémorisée inconnue ignorée
  })

  it('dictionnaires complets et de même forme', () => {
    expect(shape(DICTS.en)).toEqual(shape(DICTS.fr))
    for (const d of Object.values(DICTS) as Dict[])
      for (const leaf of shape(d)) expect(leaf).not.toMatch(/:(undefined|object)$/)
  })

  it('aucune chaîne vide, rien de non traduit par erreur', () => {
    const strings = (d: Dict) =>
      shape(d)
        .filter((l) => l.endsWith(':string'))
        .map((l) => l.replace(/:string$/, ''))
    const get = (d: unknown, path: string) =>
      path.split(/\.|\[|\]/).filter(Boolean).reduce((o: any, k) => o[k], d) as string
    const same = strings(DICTS.fr).filter((p) => get(DICTS.fr, p) === get(DICTS.en, p))
    expect(same.sort()).toEqual(['home.composerPlaceholder', 'home.formats'])
    for (const p of strings(DICTS.en)) expect(get(DICTS.en, p).trim()).not.toBe('')
  })

  it('pas de nom ni d’email personnel dans les mentions légales', () => {
    for (const d of Object.values(DICTS) as Dict[]) {
      const text = JSON.stringify(d.legal)
      expect(text).toMatch(/Optrail \(optrail\.eu\)/)
      expect(text).not.toMatch(/@/)
    }
  })
})
