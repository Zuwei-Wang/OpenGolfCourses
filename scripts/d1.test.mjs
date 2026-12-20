import { test } from 'node:test'
import assert from 'node:assert/strict'
import { DatabaseSync } from 'node:sqlite'
import { build, plan, source } from './d1.mjs'
import { importSQL, publish } from './publish-d1.mjs'

function fixture() {
  const db = new DatabaseSync(':memory:')
  db.exec(`
    PRAGMA foreign_keys=ON;
    CREATE TABLE clubs(row_id INTEGER PRIMARY KEY,id TEXT UNIQUE,name,address,country,region,
      city_id,latitude,longitude,precision,route_count,updated_at,etag,fingerprint);
    CREATE TABLE details(club_id TEXT PRIMARY KEY REFERENCES clubs(id) ON DELETE CASCADE,
      payload TEXT CHECK(json_extract(payload,'$.id')=club_id));
    CREATE VIRTUAL TABLE club_search USING fts5(terms);
    CREATE TABLE catalog(singleton INTEGER PRIMARY KEY,status,countries,regions);
  `)
  const api = async (path, data) => {
    if (!path) return { name: 'opengolfcourses-prod', uuid: 'local', file_size: 0 }
    assert.equal(path, '/query')
    return [{ success: true, results: db.prepare(data.sql).all(...data.params) }]
  }
  return { db, api }
}

function sample(commit, lines) {
  return build(commit, lines, { gb: { clubs: lines.length, routes: lines.length } }, '2026-01-01T00:00:00Z')
}

function line(id, name) {
  const c = { id, name, address: "O'Neil", cityId: 'x', city: { en: 'X' }, code: 'gb',
    region: 'eng', routes: [{ name: 'Nine' }], updatedAt: '2026-01-01' }
  return JSON.stringify([JSON.stringify(c), {}, {}, null, null])
}

test('all committed clubs round-trip and a second run skips the upload', async () => {
  const { db, api } = fixture()
  const snapshot = source()
  db.exec(plan(snapshot, new Map(), []).sql)
  assert.equal(await publish(api, snapshot, 'local'), 'Already synchronized')
  const coverage = JSON.parse(db.prepare('SELECT payload FROM catalog_coverage').get().payload)
  assert.ok(Number.isFinite(Date.parse(coverage.updatedAt)))
  assert.equal(coverage.revision, JSON.parse(snapshot.meta[0]).commit)
  assert.equal(Object.values(coverage.countries).reduce((n, c) => n + c.clubs, 0), snapshot.records.size)
  db.exec('DROP TABLE catalog_coverage')
  const apply = async (_, sql) => db.exec(sql)
  assert.match(await publish(api, snapshot, 'local', apply), /changed clubs: 0/)
  assert.equal(db.prepare('SELECT payload FROM catalog_coverage').get().payload, snapshot.coverage)
  for (const row of db.prepare('SELECT * FROM details').iterate()) {
    assert.equal(row.payload, snapshot.records.get(row.club_id).payload)
  }
  db.close()
})

test('update, insert, remove, search and retry with SQL punctuation', async () => {
  const { db, api } = fixture()
  const first = sample('one', [line('a','Old'), line('b','Remove'), line('c','Keep')])
  db.exec(plan(first, new Map(), []).sql)
  const next = sample('two', [line('a',"东海湾'); DROP TABLE clubs; --"), line('c','Keep'), line('d','New')])
  const apply = async (_, sql) => db.exec(sql)
  await assert.rejects(publish(api, next, 'wrong', apply), /Wrong D1/)
  await assert.rejects(publish(api, next, 'local', async () => {}), /verification failed/)
  assert.match(await publish(api, next, 'local', apply), /changed clubs: 2, deleted: 1/)
  assert.equal(db.prepare("SELECT count(*) n FROM club_search WHERE terms MATCH '海湾'").get().n, 1)
  assert.equal(db.prepare('SELECT payload FROM catalog_coverage').get().payload, next.coverage)
  assert.equal(db.prepare("SELECT count(*) n FROM club_search WHERE terms MATCH 'old OR remove'").get().n, 0)
  assert.equal(await publish(api, next, 'local'), 'Already synchronized')
  db.close()
})

test('reject incomplete, duplicate and oversized input', () => {
  assert.throws(() => sample('x', []), /empty/)
  assert.throws(() => sample('x', [line('a','A'), line('a','B')]), /Duplicate/)
  assert.throws(() => plan(sample('x',[line('a','大'.repeat(35000))]),new Map(),[]), /budget/)
})

test('upload requires a matching ETag, including for Unicode data', async () => {
  let etag
  const api = async (_, job) => {
    if (job.action === 'init') {
      etag = job.etag
      return { upload_url: 'mock', filename: 'delta' }
    }
    assert.deepEqual(job, { action: 'ingest', filename: 'delta', etag })
    return { status: 'complete', success: true }
  }
  await assert.rejects(importSQL(api, '海', async () => new Response()), /integrity/)
  await importSQL(api, '海', async (_, options) => {
    assert.equal(options.body.length, 3)
    return new Response(null, { headers: { etag: '"' + etag + '"' } })
  })
})
