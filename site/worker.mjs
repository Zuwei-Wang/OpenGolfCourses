// Static assets take precedence. Only the summary endpoint needs D1.
const cacheControl = 'public, max-age=60, s-maxage=300'

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url)
    if (url.pathname !== '/api/coverage') return new Response(null, { status: 404 })
    if (request.method !== 'GET') return new Response(null, { status: 405, headers: { Allow: 'GET' } })

    const key = new Request(url.origin + url.pathname + '?format=2')
    const cache = caches.default
    const hit = await cache.match(key)
    if (hit) {
      // Zone browser TTL can override max-age on Cache API hits.
      const response = new Response(hit.body, hit)
      response.headers.set('Cache-Control', cacheControl)
      return response
    }

    try {
      const payload = await env.DB.prepare(
        'SELECT payload FROM catalog_coverage WHERE singleton=1'
      ).first('payload')
      if (payload) {
        const response = new Response(payload, {
          headers: {
            'Content-Type': 'application/json; charset=utf-8',
            'Cache-Control': cacheControl,
            'X-Content-Type-Options': 'nosniff'
          }
        })
        ctx.waitUntil(cache.put(key, response.clone()))
        return response
      }
    } catch {
      console.error('Coverage read failed')
    }
    return new Response(null, { status: 503, headers: { 'Cache-Control': 'no-store', 'Retry-After': '30' } })
  }
}
