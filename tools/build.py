#!/usr/bin/env python3
"""Builds the static BlackFin site duplicate from tools/raw/*.html (captured from the live site on 2026-12-04)
plus the staged edits listed in PATCHES below. Usage:  python3 tools/build.py [--base /blackfin-site]
Output goes to the repo root (index.html, experience/index.html, about/index.html, reserve/index.html, assets/site.css)."""
import argparse, copy, os, re, sys
from bs4 import BeautifulSoup, NavigableString, Comment

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--base', default='', help='URL path prefix, e.g. /blackfin-site for GitHub Pages project sites')
args = ap.parse_args()
BASE = args.base.rstrip('/')

# ---------------- configuration ----------------
FACEBOOK_URL = ''   # TODO(Issac): URL of the "Blackfin Alaska LLC" Facebook page. While empty the footer icon is inert, like the live site.
INSTAGRAM_URL = ''  # live site links to "#"
VENMO_URL = 'https://venmo.com/u/BlackfinAlaska'
BOOKING_API = os.environ.get('BOOKING_API', 'https://blackfin-booking-preview.pages.dev')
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
    <p class="text-muted-foreground text-lg leading-relaxed mt-10 max-w-2xl">Tell your pilot which level you want. Every ride is $350 for 20 minutes.</p>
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

def patch_about(s):
    p = [x for x in s.main.find_all('p') if 'It dives, breaches, rolls, and launches' in x.get_text()][0]
    set_text(p, p.get_text().replace('breaches, rolls, and launches', 'breaches, and launches'))
    assert 'rolls' not in s.main.get_text()
    h2 = find_text(s.main, 'Seabreacher X.', ('h2',))
    set_text(h2, 'Seabreacher Y.')  # approved staged heading
    # stat grid: remove LENGTH and ENGINE, mark WEIGHT as a placeholder
    labels = {}
    for sp in s.main.find_all('span'):
        t = sp.get_text(strip=True)
        if t in ('Length', 'Weight', 'Engine'):
            labels[t] = sp.find_parent('div')
    set_text(labels['Length'].find_all('span')[1], '16 ft'); set_text(labels['Engine'].find_all('span')[1], '300 HP Rotax')
    wd = labels['Weight']
    vals = wd.find_all('span')
    set_text(vals[1], 'TBD')
    wd['data-todo'] = 'WEIGHT: confirm the real machine weight with Tony. Placeholder only, do not invent.'
    wd.append(frag('<span class="text-xs text-primary uppercase tracking-widest" style="margin-top:2px">Placeholder: weight to be confirmed</span>'))
    wd.insert(0, Comment(' TODO: WEIGHT stat is a placeholder. The live site wrongly showed "55 mph" here. Fill in the real weight. '))
    # keep two-column grid: 4 stats remain

PAY_HTML = '''<div class="border border-border rounded-lg p-6 flex flex-col gap-4" id="payment-options">
  <h3 class="font-heading text-lg font-bold text-foreground uppercase tracking-wide">Payment Options</h3>
  <p class="text-muted-foreground leading-relaxed">Rides are $350 per passenger. Book a time below and pay by card at secure checkout. You can also pay by Venmo (@BlackfinAlaska).</p>
  <a href="%s" target="_blank" rel="noopener noreferrer" class="inline-flex items-center justify-center gap-3 px-6 py-3 bg-primary text-primary-foreground font-semibold text-sm tracking-widest uppercase transition-all duration-300 hover:bg-foreground hover:shadow-[0_0_30px_hsl(var(--primary)/0.6)] w-fit">Pay with Venmo</a>
</div>'''

def patch_reserve(s):
    sec = s.main.find_all('section')[1]
    h2 = find_text(sec, 'Get On The List', ('h2',))
    set_text(h2, 'Book Your Ride')
    intro = h2.find_next('p')
    set_text(intro, "20-minute rides are $350 per passenger. Choose your level, pick an open time, sign the waiver and pay by card to lock in your ride. Rides begin when we open in May 2027.")
    grid = sec.find('div', class_='grid')
    right = grid.find('div', class_='lg:col-span-3')
    for c in list(right.children): c.extract()          # remove the inquiry form (it posted to GoDaddy's backend)
    right.append(frag(PAY_HTML % VENMO_URL))
    wrapper = grid.parent
    booking = frag('<div class="mt-16" id="book"><div id="bf-booking" data-booking-root></div></div>')
    wrapper.append(booking)

PATCHES = {'home': patch_home, 'experience': patch_experience, 'about': patch_about, 'reserve': patch_reserve}

# ---------------- shared transforms ----------------
COOKIE = '''<div aria-describedby="cookie-banner-description" aria-label="Cookie consent banner" aria-live="polite" class="fixed bottom-0 left-0 right-0 z-50 bg-white border-t border-gray-200 shadow-lg" id="cookie-banner" role="alertdialog" hidden><div class="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8"><div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"><div class="flex-1"><h3 class="text-sm font-semibold text-gray-900 mb-1">Cookie Consent</h3><p class="text-sm text-gray-600" id="cookie-banner-description">We serve cookies. We use tools, such as cookies, to enable essential services and functionality on our site and to collect data on how visitors interact with our site, products and services. By clicking Accept, you agree to our use of these tools for advertising, analytics and support.</p></div><div class="flex items-center gap-3 flex-shrink-0"><button data-cookie="decline" class="inline-flex items-center justify-center gap-2 text-sm font-medium transition-colors bg-secondary text-secondary-foreground hover:bg-secondary/80 h-9 rounded-[var(--radius-button)] px-3 whitespace-nowrap">Decline</button><button data-cookie="accept" class="inline-flex items-center justify-center gap-2 text-sm font-medium transition-colors bg-primary text-primary-foreground hover:bg-primary/90 h-9 rounded-[var(--radius-button)] px-3 whitespace-nowrap">Accept</button></div></div></div></div>'''

MENU_ICON_X = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-x" data-icon-close hidden><path d="M18 6 6 18"></path><path d="m6 6 12 12"></path></svg>'

def build_page(name):
    raw = soup_of(name)
    out = BeautifulSoup('<!doctype html><html lang="en"><head></head><body></body></html>', 'html.parser')
    head, body = out.head, out.body
    # --- head: keep meta/og/twitter/title/canonical/ld+json verbatim
    for el in raw.head.find_all(['title', 'meta', 'link', 'script']):
        if el.name == 'meta' and (el.get('charset') or el.get('name') in ('viewport',)):
            head.append(copy.copy(el)); continue
        if el.name == 'meta' and el.get('name') == 'referrer': continue
        if el.name == 'meta':
            head.append(copy.copy(el)); continue
        if el.name == 'title':
            head.append(copy.copy(el)); continue
        if el.name == 'link' and el.get('rel') == ['canonical']:
            head.append(copy.copy(el)); continue
        if el.name == 'script' and el.get('type') == 'application/ld+json':
            head.append(copy.copy(el)); continue
    head.append(frag('<meta name="robots" content="noindex, nofollow">'))  # preview copy must not be indexed
    pg = PAGES[name]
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
        if a.get('aria-label') == 'BlackFin on Facebook':
            a['data-todo'] = 'Facebook page "Blackfin Alaska LLC": set FACEBOOK_URL in tools/build.py'
            if FACEBOOK_URL:
                a['href'] = FACEBOOK_URL; a['target'] = '_blank'; a['rel'] = 'noopener noreferrer'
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
    app.append(frag(COOKIE))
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
  bookingApi: "{BOOKING_API}",   // booking backend (Cloudflare). Change when Tony's production backend exists.
  countdownTarget: "2027-05-01T00:00:00",
  // TODO(Issac): Facebook page URL for "Blackfin Alaska LLC" lives in tools/build.py (FACEBOOK_URL).
}};
''')

for n in PAGES:
    build_page(n)
print('built', list(PAGES), 'base=', repr(BASE))
