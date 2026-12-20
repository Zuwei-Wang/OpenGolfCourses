import { test } from 'node:test'
import assert from 'node:assert/strict'
import worker from './worker.mjs'

test('one read on a miss, no read on a hit, no caching errors or query variants', async t => {
  const store = new Map()
  globalThis.caches = { default: {
    match: key => store.get(key.url)?.clone(),
    put: (key, response) => store.set(key.url, response)
  } }
  t.after(() => { delete globalThis.caches })
  let reads = 0
  const env = { DB: { prepare(sql) {
    assert.match(sql, /FROM catalog_coverage WHERE singleton=1$/)
    return { first(field) {
      assert.equal(field, 'payload')
      return ++reads === 1 ? null : '{"countries":{}}'
    } }
  } } }
  const get = (path, method = 'GET') => worker.fetch(
    new Request('https://example.org' + path, { method }), env, { waitUntil() {} })
  assert.equal((await get('/other')).status, 404)
  assert.equal((await get('/api/coverage', 'POST')).status, 405)
  assert.equal(reads, 0)
  assert.equal((await get('/api/coverage')).status, 503)
  assert.equal(store.size, 0)
  const response = await get('/api/coverage')
  assert.match(response.headers.get('cache-control'), /s-maxage=300/)
  assert.deepEqual(await response.json(), { countries: {} })
  store.values().next().value.headers.set('Cache-Control', 'public, max-age=14400')
  const hit = await get('/api/coverage?x=1')
  assert.equal(hit.headers.get('cache-control'), 'public, max-age=60, s-maxage=300')
  assert.deepEqual(await hit.json(), { countries: {} })
  assert.equal(reads, 2)
})

test('Simplified Chinese covers English labels, metrics and placeholders', async () => {
  const { readFile } = await import('node:fs/promises')
  const locale = async code => JSON.parse(await readFile(
    new URL('./public/locales/' + code + '.json', import.meta.url), 'utf8'))
  const en = await locale('en')
  const zh = await locale('zh-Hans')
  function check(original, translation, key) {
    if (typeof original === 'string') {
      assert.ok(translation?.trim(), key)
      const slots = text => (text.match(/\{\w+\}/g) || []).sort()
      assert.deepEqual(slots(translation), slots(original), key)
      return
    }
    for (const [name, value] of Object.entries(original)) {
      check(value, translation[name], key + '.' + name)
    }
  }
  check(en, zh, 'zh-Hans')
  check(en.units, zh.countedUnits, 'countedUnits')
})
