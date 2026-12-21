import { readdir, readFile } from 'node:fs/promises'
import { join } from 'node:path'

const dir = new URL('../src/locales/', import.meta.url)
const files = (await readdir(dir)).filter((name) => name.endsWith('.json'))
const parsed = await Promise.all(files.map(async (name) => [name, JSON.parse(await readFile(new URL(name, dir), 'utf8'))]))
const flatten = (value, prefix = '', result = new Set()) => {
  for (const [key, child] of Object.entries(value)) {
    if (key === 'reviewed') continue
    const path = prefix ? `${prefix}.${key}` : key
    if (child && typeof child === 'object' && !Array.isArray(child)) flatten(child, path, result)
    else result.add(path)
  }
  return result
}
const [baseName, base] = parsed.find(([name]) => name === 'en.json') ?? []
if (!baseName) throw new Error('Missing required English locale: en.json')
const expected = flatten(base.translation)
const errors = []
for (const [name, value] of parsed) {
  const actual = flatten(value.translation)
  for (const key of expected) if (!actual.has(key)) errors.push(`${name} is missing ${key}`)
}
if (errors.length) {
  console.error(`Translation validation failed:\n${errors.join('\n')}`)
  process.exitCode = 1
} else {
  console.log(`Validated ${expected.size} translation keys in ${files.length} locale files.`)
}
