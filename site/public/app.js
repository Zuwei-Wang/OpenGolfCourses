const root = document.getElementById('dashboard'),
  q = (s) => root.querySelector(s)
async function load(path, cache = 'default') {
  const response = await fetch(path, { cache, signal: AbortSignal.timeout(12000) })
  if (!response.ok) throw Error(String(response.status))
  return response.json()
}
const picker = q('#language')
const url = new URL(location.href)
const preference = 'ogc.language'
let saved
try {
  saved = localStorage.getItem(preference)
} catch {
  // The URL still works when browser storage is disabled.
}
const requested = url.searchParams.get('lang') || saved
const languages = new Map()
const bundles = ['en', 'zh-Hans'].map(code => load('/locales/' + code + '.json'))
for (const result of await Promise.allSettled(bundles)) {
  if (result.status !== 'fulfilled') continue
  const language = result.value
  languages.set(language.locale, language)
  const option = new Option(language.languageName, language.locale)
  option.lang = language.locale
  picker.add(option)
}

let selected = 'all_ready'
let missing = false
let data, benchmark
function translate(t) {
  document.documentElement.lang = t.locale
  document.title = t.title + ' · ' + t.brand
  picker.setAttribute('aria-label', t.language)
  picker.value = t.locale
  picker.hidden = languages.size < 2
  root.querySelectorAll('[data-key]').forEach((el) => (el.textContent = t[el.dataset.key]))
  if (data && benchmark) {
    for (const id of ['#segments', '#legend', '#metrics']) q(id).replaceChildren()
    q('details').querySelectorAll('p').forEach(p => p.remove())
    show(data, benchmark, t)
  } else {
    const retry = document.createElement('button')
    retry.textContent = t.retry
    retry.onclick = () => location.reload()
    q('#notice').replaceChildren(t.error, ' ', retry)
  }
}

function show(data, benchmark, t) {
  const date = new Intl.DateTimeFormat(t.locale, { dateStyle: 'medium', timeZone: 'UTC' })
  const timestamp = new Intl.DateTimeFormat(t.locale, {
    dateStyle: 'medium', timeStyle: 'short', hourCycle: 'h23', timeZone: 'UTC'
  })
  const format = (template, args) => template.replace(/{(\w+)}/g, (_, k) => args[k])
  const region = new Intl.DisplayNames(t.locale, { type: 'region' }),
    num = new Intl.NumberFormat(t.locale).format
  const percent = new Intl.NumberFormat(t.locale, {
    style: 'percent',
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  })
  const name = (code) => region.of(code.toUpperCase())
  const flag = (code) =>
    Array.from(code.toUpperCase(), (s) => String.fromCodePoint(s.codePointAt(0) + 127397)).join('')
  const countries = Object.entries(data.countries).sort((a, b) => b[1].clubs - a[1].clubs)
  const total = { countries: countries.length }
  for (const [, row] of countries)
    for (const [key, n] of Object.entries(row)) total[key] = (total[key] || 0) + n
  const metrics = {
    all_ready: 'clubs',
    rated_clubs: 'clubs',
    ready_tees: 'tees',
    with_rating: 'tees',
    indexed: 'routes',
    yards: 'tees',
    club: 'clubs',
    groups: 'ratings',
    twice: 'nines',
  }
  const countedUnits = t.countedUnits || t.units
  const pct = (n, d) => (d ? percent.format(n / d) : '—')
  const bar = (n, d) =>
    '<span class="track"><i style="width:' + (d ? (100 * n) / d : 0) + '%"></i></span>'
  q('#rev').dateTime = data.updatedAt
  q('#rev').textContent = format(t.updated, { time: timestamp.format(new Date(data.updatedAt)) + ' UTC' })
  q('#estimate').textContent = pct(total.clubs, benchmark.facilities)
  q('#benchmark').textContent = format(t.benchmark, {
    count: num(total.clubs), base: num(benchmark.facilities)
  })
  q('#source').href = benchmark.url
  q('#source').textContent = format(t.source, {
    publisher: benchmark.publisher, date: date.format(new Date(benchmark.asOf))
  })
  const groups = [
    [t.all, total.all_ready],
    [t.some, total.rated_clubs - total.all_ready],
    [t.none, total.clubs - total.rated_clubs]
  ]
  for (const [label, count] of groups) {
    const segment = document.createElement('span')
    segment.style.width = (100 * count) / total.clubs + '%'
    q('#segments').append(segment)
    const row = document.createElement('div')
    row.innerHTML = `<span>${label}</span><b>${num(count)}</b><span>${pct(count, total.clubs)}</span>`
    q('#legend').append(row)
  }
  q('#tot').innerHTML = ['clubs', 'routes', 'tees', 'countries']
    .map((k) => '<span><b>' + num(total[k] || 0) + '</b>' + countedUnits[k] + '</span>')
    .join('')
  q('footer').textContent = countries
    .filter(([, c]) => c.postcode)
    .map(([code, c]) => format(t.fallback, { country: name(code), count: num(c.postcode) }))
    .join(' ')
  for (const note of t.notes) {
    const p = document.createElement('p')
    p.textContent = note
    q('details').append(p)
  }
  const buttons = Object.entries(metrics).map(([key, unit]) => {
    const el = document.createElement('button'),
      n = total[key] || 0,
      d = total[unit] || 0
    el.className = 'metric'
    el.innerHTML = `<span class="flex label">${t.metrics[key]}<span class="check"></span></span>
      <span class="flex"><strong>${pct(n, d)}</strong>
      <small>${num(n)} / ${num(d)} ${countedUnits[unit]}</small></span>${bar(n, d)}`
    el.onclick = () => {
      selected = key
      render()
    }
    q('#metrics').append(el)
    return [key, el]
  })
  function render() {
    buttons.forEach(([key, el]) => {
      el.setAttribute('aria-pressed', key === selected)
      el.querySelector('.check').textContent = key === selected ? '✓' : ''
    })
    q('#complete').setAttribute('aria-pressed', !missing)
    q('#missing').setAttribute('aria-pressed', missing)
    const unit = metrics[selected]
    q('#sub').textContent = format(t.gap, {
      metric: t.metrics[selected],
      count: num((total[unit] || 0) - (total[selected] || 0)),
      unit: countedUnits[unit],
    })
    const heading = `<div class="line"><span>${t.country}</span>
      <span>${t.units.clubs}</span><span>${t.units.routes}</span>
      <span class="mh">${missing ? t.missing : t.coverage}</span>
      <span>${missing ? t.missing : t.complete} / ${t.total}</span></div>`
    const rows = countries.map(([code, c]) => {
      const d = c[unit] || 0
      const v = c[selected] || 0
      const n = missing ? d - v : v
      return `<div class="line">
        <span class="country"><i aria-hidden="true">${flag(code)}</i>${name(code)}</span>
        <span class="ct" data-unit=" ${countedUnits.clubs}">${num(c.clubs)}</span>
        <span class="rt" data-unit=" ${countedUnits.routes}">${num(c.routes)}</span>
        <span class="measure">${bar(n, d)}<b>${pct(n, d)}</b></span>
        <span class="end">${num(n)} / ${num(d)}</span></div>`
    })
    q('#rows').innerHTML = heading + rows.join('')
  }

  q('#complete').onclick = () => {
    missing = false
    render()
  }
  q('#missing').onclick = () => {
    missing = true
    render()
  }
  render()
  q('main').hidden = false
  q('#notice').hidden = true
}
try {
  const results = await Promise.all([load('/api/coverage', 'no-store'), load('/benchmark.json')])
  data = results[0]
  benchmark = results[1]
} catch {
  // Render the retry action in the selected language.
}
if (languages.size) {
  translate(languages.get(requested) || languages.values().next().value)
  picker.onchange = () => {
    const code = picker.value
    translate(languages.get(code))
    url.searchParams.set('lang', code)
    history.replaceState(null, '', url)
    try {
      localStorage.setItem(preference, code)
    } catch {
      // Keep the selection in the URL.
    }
  }
} else {
  const retry = document.createElement('button')
  retry.textContent = '↻'
  retry.onclick = () => location.reload()
  q('#notice').replaceChildren(retry)
}
