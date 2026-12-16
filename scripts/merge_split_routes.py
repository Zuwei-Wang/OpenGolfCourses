"""Merge routes that were split only because pars/strokeIndex differ per tee.

A group merges when route names differ only by tee colour / gender / marker
words and hole counts match. Tee-level pars/strokeIndex overrides preserve
the differences. Distinct layouts (different base names) never merge.
"""
import collections, glob, json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
STRIP = {
    'white','yellow','red','blue','black','green','gold','purple','orange',
    'silver','bronze','copper','pink','teal','grey','gray','men','women',
    'mens','womens','ladies','gents','gentlemen','male','female','marker',
    'markers','colour','color','dark','light','tee','tees','unlabelled',
    'unlabeled','championship','medal','competition','members','visitor',
    'visitors','main','18','9','holes','hole',
    'as','published','by','thegrint','vpar','golfshake','hole19','card',
    'scorecard','official','website','layout','version','new','old',
    'current','former','original','revised','temp','temporary','par','pinto',
}
# words that distinguish real layouts even if everything else matches
KEEP = {'east','west','north','south','old','new','championship','resort',
        'links','parkland','heathland','academy','junior','par','short'}

COLORS = {'white','yellow','red','blue','black','green','gold','purple',
          'orange','silver','bronze','copper','pink','teal','grey','gray'}

def base_name(name):
    # drop parenthetical tee/gender/par descriptors: "(Women)", "(White tees)",
    # "(par 71)", "(18 holes)" etc. keep other parentheticals as words
    def _paren(m):
        inner = m.group(1).lower()
        if re.search(r'\b(men|women|ladies|gents|tee|tees|par|holes?|card|scorecard|white|yellow|red|blue|black|green|gold|purple|orange|silver|bronze)\b', inner):
            return ' '
        return ' ' + inner + ' '
    name = re.sub(r'\(([^)]*)\)', _paren, name)
    name = name.replace("'", '').replace('\u2019', '')
    words = re.findall(r"[a-z0-9']+", name.lower())
    kept = []
    for i, w in enumerate(words):
        # '<colour> course' names a layout, not a tee
        if w in COLORS and i + 1 < len(words) and words[i+1] == 'course':
            kept.append(w); continue
        if w == 'course' and i and words[i-1] in COLORS:
            kept.append(w); continue
        if w.isdigit():
            continue
        if w not in STRIP or w in KEEP:
            kept.append(w)
    return ' '.join(kept)

def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

dry = '--dry' in sys.argv
merged_clubs = merged_routes = 0
examples = []
for club_dir in sorted(glob.glob(f'{ROOT}/*/*/*/*')):
    files = [p for p in glob.glob(club_dir + '/*.json')
             if not p.endswith('club.json')]
    if len(files) < 2:
        continue
    routes = [(p, json.load(open(p))) for p in sorted(files)]
    groups = collections.defaultdict(list)
    for p, r in routes:
        groups[(base_name(r['name']), len(r['pars']))].append((p, r))
    for (base, n), group in groups.items():
        if len(group) < 2:
            continue
        # colour-pair names (Red/Blue, Blue/Green...) are 9-hole loop
        # combinations, not tee splits: never merge across different pairs
        pair_sets = [frozenset(w for w in re.findall(r"[a-z]+", r['name'].lower())
                               if w in COLORS) for _, r in group]
        if all('/' in r['name'] for _, r in group) and len(set(pair_sets)) > 1:
            continue
        # numbers that distinguish layouts (No.1 vs No.2, Holes 1-9 vs
        # 10-18, Winter 2 vs 3): never merge across different small numbers;
        # par totals (>36) may differ freely
        small = [tuple(sorted(int(x) for x in re.findall(r'\d+', r['name'])
                              if int(x) <= 36)) for _, r in group]
        if len(set(small)) > 1:
            continue
        # only merge if at least one route name actually carried a tee word
        if all(base_name(r['name']) == ' '.join(
                re.findall(r"[a-z0-9']+", r['name'].lower()))
               for _, r in group):
            continue
        # choose route pars/SI: most common pars, SI from a route matching it
        pars_counter = collections.Counter(tuple(r['pars']) for _, r in group)
        route_pars = list(pars_counter.most_common(1)[0][0])
        si_candidates = [r['strokeIndex'] for _, r in group
                         if r['pars'] == route_pars and r['strokeIndex']]
        route_si = si_candidates[0] if si_candidates else []
        tees, seen_ids = [], set()
        for _, r in group:
            for tee in r['tees']:
                tee = dict(tee)
                if r['pars'] != route_pars:
                    tee['pars'] = r['pars']
                eff_si = tee.get('strokeIndex', r['strokeIndex'])
                if eff_si and eff_si != route_si:
                    tee['strokeIndex'] = eff_si
                elif 'strokeIndex' in tee and tee['strokeIndex'] == route_si:
                    del tee['strokeIndex']
                if tee['id'] in seen_ids:
                    suffix = slug(r['name'].split('-')[-1]) or 'alt'
                    tee['id'] = f"{tee['id']}-{suffix}"
                    i = 2
                    while tee['id'] in seen_ids:
                        tee['id'] = f"{tee['id']}-{i}"; i += 1
                seen_ids.add(tee['id'])
                tees.append(tee)
        # merged route identity: base name or club-derived
        club = json.load(open(club_dir + '/club.json'))
        name = base.title() if base else club['name']
        # prefer a human route name: strip tee words from longest name
        for cand in sorted((r['name'] for _, r in group), key=len, reverse=True) if base else []:
            cleaned = re.sub(r'\s*[-–—]\s*[^-–—]*$', '', cand).strip()
            if cleaned and base_name(cleaned) == base and cleaned.lower() != base:
                name = cleaned; break
        name = re.sub(r"\s*[-–—]\s*(par|men|women|ladies|womens|mens)\b.*$", '', name, flags=re.I).strip()
        name = re.sub(r"\s+par$", '', name, flags=re.I).strip() or club['name']
        name = re.sub(r"\b(men's|women's|mens|womens|ladies|men|women)\s*", '', name, flags=re.I)
        name = re.sub(r'\s{2,}', ' ', name).strip(' -–—·') or club['name']
        route_id = club['id'] + ('-' + slug(base) if base else '-course')
        # avoid clashing with a route outside the group
        other_ids = {r['id'] for p, r in routes if (p, r) not in group}
        if route_id in other_ids:
            route_id += '-merged'
        # dedupe same tee recorded on several split routes
        # catalog requires unique (tee name, rating group): merge same-name
        # tees, keeping first rating per group; conflicting setups keep the
        # first-seen yards/pars for that tee name
        deduped = {}
        for tee in tees:
            key = tee['name'].strip().casefold()
            if key in deduped and tuple(deduped[key]['yards']) != tuple(tee['yards']):
                # same tee name, different setup: keep both, suffix the name
                base_name_tee = tee['name']
                i = 2
                while f"{base_name_tee} (alt {i})".casefold() in deduped:
                    i += 1
                tee = dict(tee)
                tee['name'] = f"{base_name_tee} (alt {i})"
                tee['id'] = tee['id'] + f"-alt{i}"
                key = tee['name'].casefold()
            if key in deduped:
                have = {r.get('group') for r in deduped[key]['ratings']}
                for r in tee['ratings']:
                    if r.get('group') not in have:
                        deduped[key]['ratings'].append(r)
                        have.add(r.get('group'))
            else:
                deduped[key] = tee
        tees = list(deduped.values())
        merged = {'id': route_id, 'name': name, 'pars': route_pars,
                  'strokeIndex': route_si, 'tees': tees}
        if any(r.get('isShortCourse') for _, r in group):
            merged['isShortCourse'] = all(
                r.get('isShortCourse', all(p == 3 for p in r['pars']))
                for _, r in group)
        merged_clubs += 1
        merged_routes += len(group) - 1
        if True:
            examples.append((club['name'], [r['name'] for _, r in group], name))
        if not dry:
            for p, _ in group:
                os.remove(p)
            with open(os.path.join(club_dir, route_id + '.json'), 'w') as f:
                json.dump(merged, f, indent=2, ensure_ascii=False)
                f.write('\n')

print(f'groups merged: {merged_clubs}, routes removed: {merged_routes}')
for club, names, name in examples:
    print(club, names, '->', name)
