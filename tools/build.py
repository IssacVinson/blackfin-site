#!/usr/bin/env python3
"""Builds the static BlackFin site duplicate from tools/raw/*.html (captured from the live site on 2026-12-04)
plus the staged edits listed in PATCHES below. Usage:  python3 tools/build.py
Output goes to the repo root (index.html, experience/, about/, reserve/, cancel/, assets/site.css).
Default --base is empty so the site can be served from https://www.blackfinalaska.com."""
import argparse, copy, json, os, re, sys
from bs4 import BeautifulSoup, NavigableString

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--base', default='', help='URL path prefix, e.g. /blackfin-site for GitHub Pages project sites')
args = ap.parse_args()
BASE = args.base.rstrip('/')

# ---------------- configuration ----------------
FACEBOOK_URL = 'https://www.facebook.com/people/Blackfin-Alaska-LLC/61597231914480/'  # Public Facebook Page. Swap this one constant for footer, JSON-LD sameAs, config, and og:see_also.
INSTAGRAM_URL = ''  # live site links to "#"
VENMO_URL = 'https://venmo.com/u/BlackfinAlaska'
BOOKING_API = os.environ.get('BOOKING_API', 'https://blackfin-booking-preview.pages.dev')
CANONICAL_ORIGIN = 'https://www.blackfinalaska.com'
PAGES = {'home': '', 'experience': 'experience', 'about': 'about', 'reserve': 'reserve'}

MEDIA = {
    '/airo-assets/images/logo/horizontal': '/img/logo-horizontal.png',
    '/airo-assets/images/logo/favicon': '/img/logo-favicon-512.png',
    '/airo-assets/images/pages/home/experience-teaser': '/img/experience-teaser.png',
    '/airo-assets/images/pages/experience/alaska-glacier': '/img/alaska-glacier.jpg',
    '/airo-assets/images/pages/home/alaska-scenery': '/img/alaska-scenery.jpg',
    '/airo-assets/images/pages/home/orca-water': '/img/orca-water.jpg',
    '/airo-assets/videos/pages/home/hero-video': '/media/hero-video.mp4',
}
LINKS = {'/': '/', '/experience': '/experience/', '/about': '/about/', '/reserve': '/reserve/'}

def u(path):
    return BASE + path

def soup_of(name):
    return BeautifulSoup(open(os.path.join(ROOT, 'tools/raw', f'page-{name}.html'), encoding='utf-8').read(), 'html.parser')

def find_text(root, text, tags=('p', 'h1', 'h2', 'h3', 'span', 'a')):
    for t in root.find_all(tags):
        if t.get_text(strip=True) == text:
            return t
    raise SystemExit(f'text not found: {text!r}')

def set_text(tag, text):
    # keep tag, replace its text nodes
    for c in list(tag.children):
        if isinstance(c, NavigableString):
            c.extract()
    tag.insert(0, NavigableString(text))

def frag(html):
    return BeautifulSoup(html, 'html.parser')

# ---------------- staged edits (mirrors the unpublished Airo edits of Dec 4, 2026) ----------------
def patch_home(s):
    p = find_text(s.main, "Alaska's Ultimate Adventure. 20 minutes. One passenger. One machine built like an orca. This is BlackFin.")
    set_text(p, "$350 for an exhilarating 20-minute experience you'll never forget.")
    try:
        cal = find_text(s.main, "Petersburg, Alaska. Be there.")
        set_text(cal, "Petersburg, Alaska. Rides run 11 AM to 6 PM, Thursday through Sunday. Be there.")
    except SystemExit:
        pass

LEVELS_HTML = '''
<div class="w-full h-px bg-border"></div>
<section class="py-24 px-6 max-w-7xl mx-auto" id="levels">
  <div class="" style="opacity:0;transform:translateY(32px)">
    <p class="text-primary text-sm font-semibold tracking-widest uppercase mb-4">Ride Levels</p>
    <h2 class="font-heading text-4xl md:text-5xl font-black uppercase leading-none tracking-tight text-foreground mb-16 max-w-xl">Choose Your Level</h2>
  </div>
  <div class="grid grid-cols-1 md:grid-cols-3 gap-px bg-border">
    %s
  </div>
  <div class="" style="opacity:0;transform:translateY(32px)">
    <p class="text-muted-foreground text-lg leading-relaxed mt-10 max-w-2xl">Tell your pilot which level you want. Every ride is $350 for 20 minutes. Riders must be at least 9 years old; riders under 18 need a parent or guardian to sign the waiver. All three levels are open to every rider aged 9 or older. Rides run 11 AM to 6 PM, Thursday through Sunday, Alaska time, starting in May 2027.</p>
  </div>
</section>
'''
LEVEL_CARD = '''<div class="" style="opacity:0;transform:translateY(32px)"><div class="bg-background p-10 h-full flex flex-col gap-4 group hover:bg-secondary transition-colors duration-300"><div class="flex items-start justify-between"><span class="font-heading text-6xl font-black text-border group-hover:text-primary transition-colors duration-300 leading-none" style="white-space:pre-line">%s</span></div><h3 class="font-heading text-2xl font-bold uppercase tracking-tight text-foreground" style="white-space:pre-line">%s</h3><p class="text-muted-foreground leading-relaxed text-sm flex-1" style="white-space:pre-line">%s</p></div></div>'''
LEVELS = [
    ('01', 'Mild', 'Cruise around with the canopy open. Relaxed and scenic, great for first-timers and kids.'),
    ('02', 'Moderate', 'Faster speeds with the canopy closed, plus some topwater maneuvers.'),
    ('03', 'Extreme', 'All-out action: jumps, underwater runs and full-throttle topwater speed.'),
]

def patch_experience(s):
    # 1) phase 04: drop the closing sentence
    p = [x for x in s.main.find_all('p') if 'The footage speaks for itself.' in x.get_text()][0]
    set_text(p, p.get_text().replace(' The footage speaks for itself.', '').strip())
    assert p.get_text().endswith("Most passengers can't."), p.get_text()
    # 2) Choose Your Level section after the ride-phases section
    phases = [x for x in s.main.find_all('section') if 'Broken Down' in x.get_text()][0]
    cards = ''.join(LEVEL_CARD % c for c in LEVELS)
    new = frag(LEVELS_HTML % cards)
    prev = phases
    for el in [c for c in new.contents if getattr(c, 'name', None)]:
        prev.insert_after(el); prev = el
    for para in s.main.find_all('p'):
        if para.get_text().strip() == 'Opening May 2027. Inquire now to secure your spot.':
            set_text(para, 'Opening May 2027. Rides run 11 AM to 6 PM, Thursday through Sunday, Alaska time. Inquire now to secure your spot.')
            break

def patch_about(s):
    p = [x for x in s.main.find_all('p') if 'It dives, breaches, rolls, and launches' in x.get_text()][0]
    set_text(p, p.get_text().replace('breaches, rolls, and launches', 'breaches, and launches'))
    assert 'rolls' not in s.main.get_text()
    h2 = None
    for label in ('Seabreacher Y.', 'Seabreacher X.'):
        try:
            h2 = find_text(s.main, label, ('h2',))
            break
        except SystemExit:
            h2 = None
    if h2 is None:
        raise SystemExit('Seabreacher heading not found')
    set_text(h2, 'Seabreacher Y.')
    # Stats: Length 16 ft, Engine 300 HP Rotax; remove Weight (Issac: irrelevant).
    # Rebalance the remaining five: 2-col on small screens (last cell spans and is centered),
    # 3+2 centered on lg (1280).
    labels = {}
    for sp in s.main.find_all('span'):
        t = sp.get_text(strip=True)
        if t in ('Length', 'Weight', 'Engine', 'Top Speed', 'Dive Depth', 'Air Launch'):
            labels[t] = sp.find_parent('div')
    set_text(labels['Length'].find_all('span')[1], '16 ft')
    set_text(labels['Engine'].find_all('span')[1], '300 HP Rotax')
    grid = labels['Weight'].parent
    labels['Weight'].decompose()
    cls = [c for c in (grid.get('class') or []) if c != 'grid-cols-2']
    grid['class'] = cls + ['bf-stats', 'grid-cols-2', 'lg:grid-cols-6']
    cells = [c for c in grid.find_all('div', recursive=False)]
    assert len(cells) == 5, len(cells)
    for c in cells:
        extra = [x for x in ('lg:col-span-2',) if x not in (c.get('class') or [])]
        c['class'] = (c.get('class') or []) + extra
    d = labels['Dive Depth']
    if 'lg:col-start-2' not in (d.get('class') or []):
        d['class'] = (d.get('class') or []) + ['lg:col-start-2']
    last = labels['Air Launch']
    last['class'] = (last.get('class') or []) + ['col-span-2', 'items-center', 'text-center', 'lg:items-start', 'lg:text-left']

PAY_HTML = '''<div class="border border-border rounded-lg p-6 flex flex-col gap-4" id="payment-options">
  <h3 class="font-heading text-lg font-bold text-foreground uppercase tracking-wide">Payment Options</h3>
  <p class="text-muted-foreground leading-relaxed">Rides are $350 per passenger. Pick a time in the booking form below, sign the waiver, and pay by card or by Venmo (@BlackfinAlaska).</p>
  <p class="text-muted-foreground leading-relaxed mt-4">Cancel any time for a refund of your payment minus a $30 cancellation fee. If BlackFin cancels your ride for any reason, including weather or water conditions, you'll receive a full refund.</p>
  <div class="flex flex-col sm:flex-row gap-3 flex-wrap">
    <a href="{card}" class="bf-btn bf-btn-primary">Book &amp; pay by card</a>
    <a href="{venmo}" class="bf-btn bf-btn-secondary">Pay with Venmo</a>
  </div>
</div>'''

def patch_reserve(s):
    sec = s.main.find_all('section')[1]
    h2 = find_text(sec, 'Get On The List', ('h2',))
    set_text(h2, 'Book Your Ride')
    intro = h2.find_next('p')
    set_text(intro, "20-minute rides are $350 per passenger. Choose your level, pick an open time, sign the waiver and pay by card or Venmo to lock in your ride. Riders must be at least 9 years old; riders under 18 need a parent or guardian to sign the waiver. Rides run 11 AM to 6 PM, Thursday through Sunday, Alaska time. We open in May 2027.")
    grid = sec.find('div', class_='grid')
    right = grid.find('div', class_='lg:col-span-3')
    for c in list(right.children): c.extract()          # remove the inquiry form (it posted to GoDaddy's backend)
    right.append(frag(PAY_HTML.format(card=u('/reserve/?pay=card#book'), venmo=u('/reserve/?pay=venmo#book'))))
    wrapper = grid.parent
    faq = frag('''<div class="mt-16 max-w-2xl" id="faq">
  <h2 class="font-heading text-2xl font-bold text-foreground uppercase tracking-wide mb-4">FAQ</h2>
  <h3 class="font-heading text-lg font-bold text-foreground uppercase tracking-wide">Hours and days</h3>
  <p class="text-muted-foreground leading-relaxed mt-2 mb-6">Rides run 11 AM to 6 PM, Thursday through Sunday, Alaska time. The last 20-minute ride starts at 5:30 PM so it finishes by 6 PM. We open in May 2027.</p>
  <h3 class="font-heading text-lg font-bold text-foreground uppercase tracking-wide">Cancellations and refunds</h3>
  <p class="text-muted-foreground leading-relaxed mt-2">Cancel any time for a refund of your payment minus a $30 cancellation fee. If BlackFin cancels your ride for any reason, including weather or water conditions, you\'ll receive a full refund.</p>
</div>''')
    booking = frag('<div class="mt-16" id="book"><div id="bf-booking" data-booking-root></div></div>')
    # Widget sits directly under the payment options so "the form below" is accurate.
    wrapper.append(booking)
    wrapper.append(faq)

PATCHES = {'home': patch_home, 'experience': patch_experience, 'about': patch_about, 'reserve': patch_reserve}

OPENING_HOURS_SPEC = [{
    '@type': 'OpeningHoursSpecification',
    'dayOfWeek': ['Thursday', 'Friday', 'Saturday', 'Sunday'],
    'opens': '11:00',
    'closes': '18:00',
}]

HOST_RE = re.compile(r'https?://(?:www\.)?(?:blackfinalaska|blackfinpetersburg)\.com(?::\d+)?')

def page_canonical(name):
    slug = PAGES[name]
    return CANONICAL_ORIGIN + (f'/{slug}/' if slug else '/')

def rewrite_host(text):
    return HOST_RE.sub(CANONICAL_ORIGIN, text or '')


def attach_facebook_metadata(head):
    """Point JSON-LD sameAs and og:see_also at FACEBOOK_URL (the public Page address)."""
    if not FACEBOOK_URL:
        return
    added = False
    for script in head.find_all('script', attrs={'type': 'application/ld+json'}):
        if not script.string:
            continue
        try:
            data = json.loads(script.string)
        except Exception:
            continue
        changed = False

        def add_sameas(node):
            nonlocal changed, added
            if not isinstance(node, dict):
                return
            typ = node.get('@type')
            types = typ if isinstance(typ, list) else [typ]
            if any(t in ('Organization', 'TouristAttraction', 'LocalBusiness') for t in types):
                sa = node.get('sameAs')
                if isinstance(sa, str):
                    sa = [sa]
                sa = [FACEBOOK_URL if 'facebook.com' in str(u) else u for u in (sa or [])]
                if FACEBOOK_URL not in sa:
                    sa.append(FACEBOOK_URL)
                node['sameAs'] = sa
                if not node.get('openingHoursSpecification'):
                    node['openingHoursSpecification'] = OPENING_HOURS_SPEC
                changed = True
                added = True

        def walk(obj):
            if isinstance(obj, dict):
                add_sameas(obj)
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for item in obj:
                    walk(item)

        walk(data)
        if changed:
            script.string = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    if not added:
        org = {
            '@context': 'https://schema.org',
            '@type': ['Organization', 'LocalBusiness'],
            '@id': CANONICAL_ORIGIN + '/#organization',
            'name': 'BlackFin',
            'url': CANONICAL_ORIGIN + '/',
            'sameAs': [FACEBOOK_URL],
            'openingHoursSpecification': OPENING_HOURS_SPEC,
        }
        head.append(frag('<script type="application/ld+json">' + json.dumps(org, ensure_ascii=False, separators=(',', ':')) + '</script>'))
    if not head.find('meta', attrs={'property': 'og:see_also'}):
        head.append(frag(f'<meta property="og:see_also" content="{FACEBOOK_URL}">'))
    # rel=me is the HTML equivalent of sameAs for the Page URL
    if not any((el.get('href') == FACEBOOK_URL) and el.get('rel') == ['me'] for el in head.find_all('link')):
        me = frag(f'<link rel="me" href="{FACEBOOK_URL}">').find('link')
        me['rel'] = ['me']
        head.append(me)

def rewrite_public_urls(head, name):
    canon = page_canonical(name)
    for el in head.find_all('meta'):
        content = el.get('content')
        if not content:
            continue
        prop = el.get('property') or el.get('name') or ''
        if prop in ('og:url', 'twitter:url'):
            el['content'] = canon
        else:
            el['content'] = rewrite_host(content)
    for script in head.find_all('script', attrs={'type': 'application/ld+json'}):
        if script.string:
            script.string = rewrite_host(script.string)
    for link in list(head.find_all('link', rel='canonical')):
        link.decompose()
    head.append(frag(f'<link rel="canonical" href="{canon}">'))
    if not head.find('meta', attrs={'property': 'og:image'}):
        head.append(frag(f'<meta property="og:image" content="{CANONICAL_ORIGIN}/og-image.png">'))
    if not head.find('meta', attrs={'name': 'twitter:image'}):
        head.append(frag(f'<meta name="twitter:image" content="{CANONICAL_ORIGIN}/og-image.png">'))
    attach_facebook_metadata(head)

def write_cancel_page():
    src = open(os.path.join(ROOT, 'tools/cancel.html'), encoding='utf-8').read()
    src = src.replace('{{BASE}}', BASE).replace('{{CANONICAL}}', CANONICAL_ORIGIN).replace('{{FACEBOOK}}', FACEBOOK_URL)
    d = os.path.join(ROOT, 'cancel')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(src)
    # cancel.js is a static asset in assets/; copy from tools if needed
    js_src = os.path.join(ROOT, 'tools/cancel.js')
    js_dst = os.path.join(ROOT, 'assets/cancel.js')
    open(js_dst, 'w', encoding='utf-8').write(open(js_src, encoding='utf-8').read())

def write_domain_files():
    open(os.path.join(ROOT, 'CNAME'), 'w', encoding='utf-8').write('www.blackfinalaska.com\n')
    open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write(
        'User-agent: *\nAllow: /\n\nSitemap: ' + CANONICAL_ORIGIN + '/sitemap.xml\n'
    )
    slugs = ['', 'experience/', 'about/', 'reserve/', 'cancel/']
    urls = ''.join(f'  <url><loc>{CANONICAL_ORIGIN}/{slug}</loc></url>\n' for slug in slugs)
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n'
    )

# ---------------- shared transforms ----------------

MENU_ICON_X = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-x" data-icon-close hidden><path d="M18 6 6 18"></path><path d="m6 6 12 12"></path></svg>'

def build_page(name):
    raw = soup_of(name)
    out = BeautifulSoup('<!doctype html><html lang="en"><head></head><body></body></html>', 'html.parser')
    head, body = out.head, out.body
    # --- head: copy meta/og/twitter/title/ld+json, then force the production canonical host
    for el in raw.head.find_all(['title', 'meta', 'link', 'script']):
        if el.name == 'meta' and (el.get('charset') or el.get('name') in ('viewport',)):
            head.append(copy.copy(el)); continue
        if el.name == 'meta' and el.get('name') == 'referrer': continue
        if el.name == 'meta' and el.get('name') == 'robots': continue
        if el.name == 'meta':
            head.append(copy.copy(el)); continue
        if el.name == 'title':
            head.append(copy.copy(el)); continue
        if el.name == 'link' and el.get('rel') == ['canonical']:
            continue
        if el.name == 'script' and el.get('type') == 'application/ld+json':
            head.append(copy.copy(el)); continue
    pg = PAGES[name]
    rewrite_public_urls(head, name)
    head.append(frag(f'<link rel="icon" type="image/png" href="{u("/img/logo-favicon-512.png")}">'))
    head.append(frag(f'<link rel="apple-touch-icon" href="{u("/img/apple-touch-icon.png")}">'))
    head.append(frag(f'<link rel="preload" as="image" href="{u("/img/logo-horizontal.png")}">'))
    head.append(frag(f'<link rel="stylesheet" href="{u("/assets/site.css")}">'))
    head.append(frag(f'<link rel="stylesheet" href="{u("/assets/extras.css")}">'))
    if name == 'reserve':
        head.append(frag(f'<link rel="stylesheet" href="{u("/booking/booking.css")}">'))
    head.append(frag('<script>document.documentElement.classList.add("js")</script>'))

    # --- body
    app = raw.body.find('div', id='app')
    app = copy.copy(app)
    for el in app.find_all(['script', 'link']): el.decompose()
    for c in app.find_all(string=lambda t: isinstance(t, type(raw.new_string('')) ) and False): pass
    PATCHES[name](app)

    # media + links
    for el in app.find_all(True):
        for attr in ('src', 'href'):
            v = el.get(attr)
            if not v: continue
            if v in MEDIA: el[attr] = u(MEDIA[v])
            elif v in LINKS: el[attr] = u(LINKS[v])
        if el.has_attr('data-discover'): del el['data-discover']
        st = el.get('style')
        if st:
            m = re.fullmatch(r'(white-space:pre-line;)?(font-family:var\(--font-heading\);)?opacity:0(;transform:translateY\((\d+)px\))?', st)
            if m:
                pre = (m.group(1) or '') + (m.group(2) or '')
                if pre: el['style'] = pre.rstrip(';')
                else: del el['style']
                el['data-reveal'] = m.group(4) or '0'
    # footer/contact fixes (live has placeholder hrefs)
    for a in app.find_all('a'):
        if a.get('href') == 'mailto:email@blackfinalaska.com': a['href'] = 'mailto:info@blackfinalaska.com'
        if a.get('href') == 'tel:9070000000': a['href'] = 'tel:+19075180035'
        if a.get('aria-label') == 'BlackFin on Facebook' and FACEBOOK_URL:
            a['href'] = FACEBOOK_URL
            a['target'] = '_blank'
            a['rel'] = 'noopener noreferrer'
            if a.has_attr('data-todo'):
                del a['data-todo']
        if a.get('aria-label') == 'BlackFin on Instagram' and INSTAGRAM_URL:
            a['href'] = INSTAGRAM_URL; a['target'] = '_blank'; a['rel'] = 'noopener noreferrer'
    # countdown spans
    cd = [sp for sp in app.find_all('span') if 'tabular-nums' in (sp.get('class') or [])]
    for sp, k in zip(cd, ['days', 'hours', 'minutes', 'seconds']): sp['data-countdown'] = k
    # video
    for v in app.find_all('video'):
        v['autoplay'] = ''; v['muted'] = ''; v['loop'] = ''; v['playsinline'] = ''; v['preload'] = 'auto'
    # header: active nav stays; add mobile menu panel
    header = app.find('header')
    btn = header.find('button', attrs={'aria-label': 'Toggle menu'})
    btn['aria-expanded'] = 'false'; btn['data-menu-toggle'] = ''
    svg = btn.find('svg'); svg['data-icon-open'] = ''
    btn.append(frag(MENU_ICON_X))
    links = [('Home', '/'), ('The Experience', '/experience/'), ('About', '/about/')]
    menu = '<div data-mobile-menu hidden class="md:hidden bg-background/98 backdrop-blur-md border-t border-border px-6 py-6 flex flex-col gap-5">' + \
        ''.join(f'<a href="{u(h)}" class="text-base font-medium tracking-widest uppercase text-muted-foreground hover:text-foreground transition-colors">{t}</a>' for t, h in links) + \
        f'<a href="{u("/reserve/")}" class="mt-2 px-5 py-3 text-sm font-semibold tracking-widest uppercase bg-primary text-primary-foreground text-center hover:bg-foreground transition-all duration-200">Reserve Your Ride</a></div>'
    header.append(frag(menu))
    body.append(app)
    body.append(frag(f'<script src="{u("/assets/config.js")}"></script>'))
    body.append(frag(f'<script src="{u("/assets/site.js")}" defer></script>'))
    if name == 'reserve':
        body.append(frag(f'<script src="{u("/booking/booking.js")}" defer></script>'))
        body.append(frag(f'<script src="{u("/assets/reserve.js")}" defer></script>'))
    html = '<!doctype html>\n' + str(out.html).replace('<!DOCTYPE html>', '')
    html = html.replace('<html lang="en">', '<html lang="en">', 1)
    d = os.path.join(ROOT, pg) if pg else ROOT
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html)
    return html

# CSS: live bundle with Google Fonts @import replaced by self-hosted @font-face
css = open(os.path.join(ROOT, 'tools/raw/live-index.css'), encoding='utf-8').read()
css = re.sub(r'^@import"[^"]*";', '@import url("./fonts.css");', css)
assert 'fonts.googleapis' not in css
open(os.path.join(ROOT, 'assets/site.css'), 'w', encoding='utf-8').write(css)

# runtime config (edit values here, not in the HTML)
open(os.path.join(ROOT, 'assets/config.js'), 'w').write(f'''// Runtime config for the static site. Regenerated by tools/build.py.
window.BLACKFIN_SITE = {{
  bookingApi: "{BOOKING_API}",   // booking backend (Cloudflare Pages). Switch to the production Worker when going fully live.
  countdownTarget: "2027-05-01T00:00:00",
  facebookUrl: "{FACEBOOK_URL}",
}};
''')


def assert_clean_output():
    bad = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in ('.git', 'node_modules', 'tools', 'site-src')]
        for fn in filenames:
            if not fn.endswith(('.html', '.js', '.xml', '.txt', '.md')):
                continue
            path = os.path.join(dirpath, fn)
            # keep tools/ out; already skipped via dirnames, but README is ok
            text = open(path, encoding='utf-8').read()
            if '\u2014' in text or ('&' + 'mdash;') in text.lower() or ('&#' + '8212;') in text or ('&#x' + '2014;') in text.lower():
                bad.append((path, 'em-dash'))
            if 'facebook.com/profile.' + 'php' in text:
                bad.append((path, 'old-facebook-profile-url'))
    if bad:
        raise SystemExit('build produced forbidden strings: ' + ', '.join(f'{p} ({w})' for p, w in bad))

for n in PAGES:
    build_page(n)
write_cancel_page()
write_domain_files()
assert_clean_output()
print('built', list(PAGES) + ['cancel'], 'base=', repr(BASE), 'canonical=', CANONICAL_ORIGIN, 'facebook=', FACEBOOK_URL)
