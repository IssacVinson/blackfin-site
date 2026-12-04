import json, sys
from playwright.sync_api import sync_playwright
pages = {'home':'/', 'experience':'/experience','about':'/about','reserve':'/reserve'}
base = sys.argv[1] if len(sys.argv)>1 else 'https://blackfinalaska.com'
prefix = sys.argv[2] if len(sys.argv)>2 else 'live'
outdir = sys.argv[3] if len(sys.argv)>3 else '/workspace/blackfin/qa'
reqs = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for w,h,tag in [(1280,800,'desktop'),(390,844,'mobile')]:
        ctx = b.new_context(viewport={'width':w,'height':h}, device_scale_factor=1)
        for name,path in pages.items():
            pg = ctx.new_page()
            pg.on('response', lambda r: reqs.setdefault(r.url, r.headers.get('content-type','')))
            pg.goto(base+path.lstrip('/') if base.endswith('/') else base+path, wait_until='load')
            pg.wait_for_timeout(3000)
            # scroll to trigger reveal animations
            H = pg.evaluate('document.documentElement.scrollHeight')
            y=0
            while y<H:
                pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(150); y+=h//2
            pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(500)
            pg.screenshot(path=f'{outdir}/{prefix}-{name}-{tag}.png', full_page=True)
            if tag=='desktop' and prefix=='live':
                open(f'live/{name}.rendered.html','w').write(pg.content())
            pg.close()
        ctx.close()
    b.close()
json.dump(reqs, open(f'{prefix}-requests.json','w'), indent=1)
print(len(reqs))
