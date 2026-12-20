import { createHash } from 'node:crypto'
import { setTimeout as delay } from 'node:timers/promises'
import { plan, source } from './d1.mjs'

export async function importSQL(api, sql, upload = fetch) {
  // The D1 import protocol uses MD5 for upload integrity and deduplication.
  const etag = createHash('md5').update(sql).digest('hex')
  let job = await api('/import', { action: 'init', etag })
  if (job.upload_url) {
    const result = await upload(job.upload_url, { method: 'PUT', body: Buffer.from(sql), redirect: 'error' })
    if (!result.ok || result.headers.get('etag')?.replaceAll('"', '') !== etag) {
      throw Error('D1 upload integrity check failed')
    }
    job = await api('/import', { action: 'ingest', filename: job.filename, etag })
  }
  for (let i = 0; i < 180; i++) {
    if (!job.success || job.status === 'error') throw Error('D1 import failed')
    if (job.status === 'complete') return
    if (!job.at_bookmark) throw Error('Missing import bookmark')
    await delay(2000)
    job = await api('/import', { action: 'poll', current_bookmark: job.at_bookmark })
  }
  throw Error('Import still running. Check D1 before retrying.')
}

async function inspect(api, snapshot) {
  async function query(sql, params = []) {
    const [page] = await api('/query', { sql, params })
    if (!page.success) throw Error('D1 query failed')
    return page.results
  }
  const [meta] = await query('SELECT status,countries,regions FROM catalog WHERE singleton=1')
  if (!meta) throw Error('Expected an initialized catalog')
  const current = new Map()
  let cursor = ''
  for (;;) {
    const rows = await query('SELECT id,fingerprint FROM clubs WHERE id > ? ORDER BY id LIMIT 2000', [cursor])
    for (const row of rows) current.set(row.id, row.fingerprint)
    if (rows.length < 2000) break
    cursor = rows.at(-1).id
  }
  const [counts] = await query('SELECT (SELECT count(*) FROM details) AS details, (SELECT count(*) FROM club_search) AS terms')
  if (current.size !== counts.details || current.size !== counts.terms || current.size !== JSON.parse(meta.status).clubs) {
    throw Error('Inconsistent D1 catalog. Inspect before publishing.')
  }
  // Existing deployments acquire the summary table in their first import.
  const [table] = await query("SELECT name FROM sqlite_master WHERE type='table' AND name='catalog_coverage'")
  const [coverage] = table ? await query('SELECT payload FROM catalog_coverage WHERE singleton=1') : []
  return plan(snapshot, current, [meta.status, meta.countries, meta.regions], coverage?.payload)
}

export async function publish(api, snapshot, database, apply = importSQL) {
  const info = await api('')
  if (info.name !== 'opengolfcourses-prod' || info.uuid !== database) throw Error('Wrong D1 target')
  const delta = await inspect(api, snapshot)
  const bytes = Buffer.byteLength(delta.sql)
  if (!bytes) return 'Already synchronized'
  if (!Number.isFinite(info.file_size) || info.file_size + bytes * 2 >= 500_000_000) {
    throw Error('Review free database capacity before publishing')
  }
  await apply(api, delta.sql)
  if ((await inspect(api, snapshot)).sql) throw Error('D1 verification failed')
  return 'Verified changed clubs: ' + delta.changed + ', deleted: ' + delta.removed + ', SQL bytes: ' + bytes
}

if (import.meta.main) {
  const { CLOUDFLARE_ACCOUNT_ID: account, D1_DATABASE_ID: database, CLOUDFLARE_API_TOKEN: token,
    GITHUB_SHA: commit, GITHUB_REF: ref } = process.env
  if (!token || !/^[0-9a-f]{32}$/.test(account) || !/^[0-9a-f-]{36}$/.test(database) || ref !== 'refs/heads/main') {
    throw Error('Missing production configuration or wrong branch')
  }
  const snapshot = source()
  if (JSON.parse(snapshot.meta[0]).commit !== commit) throw Error('Wrong checkout')
  const api = async (path, data) => {
    const response = await fetch('https://api.cloudflare.com/client/v4/accounts/' + account + '/d1/database/' + database + path, {
      headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
      method: data ? 'POST' : 'GET', body: JSON.stringify(data), redirect: 'error', signal: AbortSignal.timeout(60000)
    })
    if (!response.ok) throw Error('D1 HTTP ' + response.status)
    const body = await response.json()
    if (!body.success) throw Error('D1 request failed')
    return body.result
  }
  console.log(await publish(api, snapshot, database))
}
