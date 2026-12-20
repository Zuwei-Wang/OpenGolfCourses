// Build a deterministic delta without network access or credentials.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'

const sha = text => createHash('sha256').update(text).digest('hex')
const encode = JSON.stringify

export function build(commit, lines, stats, updatedAt) {
  const records = new Map(), countries = new Map(), regions = new Map()
  const status = { commit, clubs: lines.length, routes: 0, clubPoints: 0, postcodePoints: 0, unmapped: 0 }
  if (!lines.length) throw Error('Refusing empty catalog')
  for (const line of lines) {
    const [payload, country, region, postcode, centroid] = JSON.parse(line)
    const c = JSON.parse(payload)
    if (records.has(c.id)) throw Error('Duplicate club')
    const point = c.location ? [c.location.latitude, c.location.longitude] : centroid
    const precision = c.location ? 'club' : point ? 'postcode' : null
    const labels = [c.name, c.address, c.cityId, ...Object.values(c.city), ...Object.values(country),
      ...Object.values(region), c.district, postcode?.replaceAll(' ', ''), ...c.routes.map(r => r.name)]
    const text = labels.filter(Boolean).join(' ').normalize('NFKC')
    // Add searchable prefixes starting at each Han character.
    const tokens = [text]
    for (const [word] of text.matchAll(/\p{Script=Han}+/gu)) {
      const chars = [...word]
      for (let i = 0; i < chars.length; i++) tokens.push(chars.slice(i, i + 32).join(''))
    }
    // Key order and string encoding are part of the existing D1 fingerprint.
    const fields = { id: c.id, name: c.name, address: c.address, country: c.code, region: c.region,
      city: c.cityId, lat: point?.[0] ?? null, lon: point?.[1] ?? null, precision,
      routes: c.routes.length, updated: c.updatedAt, etag: '"' + sha(payload) + '"', terms: tokens.join(' ') }
    records.set(c.id, { fields, payload, fingerprint: sha(encode(fields)) })
    status.routes += fields.routes
    status[precision ? precision + 'Points' : 'unmapped']++
    const key = c.code + '/' + c.region
    if (!countries.has(c.code)) countries.set(c.code, { code: c.code, name: country, clubs: 0 })
    if (!regions.has(key)) regions.set(key, { country: c.code, code: c.region, name: region, clubs: 0 })
    countries.get(c.code).clubs++
    regions.get(key).clubs++
  }
  if (countries.size !== Object.keys(stats).length ||
      [...countries.values()].some(c => stats[c.code]?.clubs !== c.clubs) ||
      Object.values(stats).reduce((n, c) => n + c.routes, 0) !== status.routes) {
    throw Error('Coverage does not match catalog')
  }
  if (!Number.isFinite(Date.parse(updatedAt))) throw Error('Missing data update time')
  const coverage = encode({ revision: commit, updatedAt, countries: stats })
  return { records, coverage, meta: [status, [...countries.values()], [...regions.values()]].map(encode) }
}

export function source() {
  const [commit, ...lines] = execFileSync('python3', ['-m', 'scripts.d1_source'],
    { encoding: 'utf8', maxBuffer: 512 * 1024 * 1024, env: { PATH: process.env.PATH, PYTHONUTF8: '1' } })
    .trimEnd().split('\n')
  const { countries, updatedAt } = JSON.parse(lines.pop())
  return build(commit, lines, countries, updatedAt)
}

function literal(value) {
  if (value === null) return 'NULL'
  if (typeof value === 'number' && Number.isFinite(value)) return String(value)
  if (typeof value !== 'string' || value.includes('\0')) throw Error('Invalid SQL value')
  return "'" + value.replaceAll("'", "''") + "'"
}

export function plan({ records, meta, coverage }, current, previous, previousCoverage) {
  const changed = [...records.keys()].filter(id => current.get(id) !== records.get(id).fingerprint)
  const removed = [...current.keys()].filter(id => !records.has(id))
  const sql = []
  function add(statement) {
    if (Buffer.byteLength(statement) + 2 >= 100000) throw Error('D1 statement exceeds budget')
    sql.push(statement + ';\n')
  }
  if (changed.length || removed.length || meta.some((x, i) => previous[i] !== x)) {
    add('DELETE FROM catalog WHERE singleton=1')
    for (const id of [...removed, ...changed]) {
      const key = literal(id)
      if (current.has(id)) {
        add('DELETE FROM club_search WHERE rowid=(SELECT row_id FROM clubs WHERE id=' + key + ')')
        add('DELETE FROM clubs WHERE id=' + key)
      }
      if (!records.has(id)) continue
      const { fields, payload, fingerprint } = records.get(id)
      const { terms, ...summary } = fields
      add('INSERT INTO clubs(id,name,address,country,region,city_id,latitude,longitude,precision,route_count,updated_at,etag,fingerprint) VALUES (' +
        [...Object.values(summary), fingerprint].map(literal).join(',') + ')')
      add('INSERT INTO details VALUES (' + key + ',' + literal(payload) + ')')
      add('INSERT INTO club_search(rowid,terms) SELECT row_id,' + literal(terms) + ' FROM clubs WHERE id=' + key)
    }
    add('INSERT INTO catalog VALUES(1,' + meta.map(literal).join(',') + ')')
  }
  if (coverage !== previousCoverage) {
    add('CREATE TABLE IF NOT EXISTS catalog_coverage (singleton INTEGER PRIMARY KEY CHECK(singleton=1), payload TEXT NOT NULL)')
    add('INSERT OR REPLACE INTO catalog_coverage(singleton,payload) VALUES(1,' + literal(coverage) + ')')
  }
  return { changed: changed.length, removed: removed.length, sql: sql.join('') }
}
