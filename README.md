# BlackFin Alaska site

The static site for https://www.blackfinalaska.com, with the custom booking system built in. GitHub Pages serves this repo at the custom domain `www.blackfinalaska.com` (apex should redirect once DNS is in place).

The old project-pages preview at https://issacvinson.github.io/blackfin-site/ may still resolve until DNS cuts over.

## What's here
- `index.html`, `experience/`, `about/`, `reserve/`, `cancel/`: the public pages (generated, see below).
- `assets/site.css`: the live site's compiled stylesheet (Tailwind), with Google Fonts replaced by self-hosted files in `assets/fonts/`.
- `assets/extras.css`, `assets/site.js`: small additions replacing the live site's React behaviour (reveal-on-scroll, sticky header, mobile menu, countdown).
- `img/`, `media/`: every image and the hero video, downloaded from the live site; plus the chrome logo assets (`logo-horizontal.png`, `logo-favicon-512.png`, `new-logo.jpg`) and `og-image.png`.
- `booking/`: the booking widget (copied from the `blackfin-booking` repo's `public/booking`). `/reserve/` mounts it natively.
- `tools/raw/`: the HTML and CSS captured from the live site on 2026-12-04. `tools/build.py` turns them into the pages and applies the staged edits.

## Rebuild
```
python3 tools/build.py            # production layout at the domain root (https://www.blackfinalaska.com)
python3 tools/build.py --base /blackfin-site   # only if you need the old project-pages preview path
```
Edit `tools/build.py` for content changes. Config values are at the top: `FACEBOOK_URL` (the public Facebook Page address; footer, JSON-LD sameAs, og:see_also, and `assets/config.js` all read this one constant), `VENMO_URL`, `BOOKING_API`. Canonical host is `https://www.blackfinalaska.com`. The build writes `CNAME`, `robots.txt` and `sitemap.xml`.

## Staged edits included (not on the live site yet)
- Home hero subtext: "$350 for an exhilarating 20-minute experience you'll never forget."
- Experience: "Choose Your Level" (Mild, Moderate, Extreme) after the ride phases; "The footage speaks for itself." removed.
- About: "rolls" removed; heading is "Seabreacher Y."; Length 16 FT, Engine 300 HP Rotax, Top Speed 55+ MPH; Weight stat removed (irrelevant).
- Reserve: Payment Options card (Venmo @BlackfinAlaska), booking system in place of the inquiry form; riders must be at least 9, with a parent/guardian waiver for under 18. Cancellation policy: cancel any time for a refund of your payment minus a $30 cancellation fee; if BlackFin cancels, a full refund.
- `/cancel/`: customer cancel page (magic link or booking reference + email).
- Footer Facebook icon links to the Blackfin Alaska LLC page.

## Known differences from live
See the report in the parent task. The live site's footer `mailto:`/`tel:` links pointed at placeholders (`email@blackfinalaska.com`, `9070000000`); the duplicate fixes them.
