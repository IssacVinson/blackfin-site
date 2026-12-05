# BlackFin Alaska: static site duplicate (PREVIEW)

A coded, self-hosted duplicate of https://blackfinalaska.com (a GoDaddy Airo site), with the staged (unpublished) edits from Dec 4, 2026 and the custom booking system built in.
**This is a preview copy. It is not connected to the domain, DNS or GoDaddy, and is marked `noindex`.**

Preview URL: https://issacvinson.github.io/blackfin-site/

## What's here
- `index.html`, `experience/`, `about/`, `reserve/`: the four live pages (generated, see below).
- `assets/site.css`: the live site's compiled stylesheet (Tailwind), with Google Fonts replaced by self-hosted files in `assets/fonts/`.
- `assets/extras.css`, `assets/site.js`: small additions replacing the live site's React behaviour (reveal-on-scroll, sticky header, mobile menu, countdown).
- `img/`, `media/`: every image and the hero video, downloaded from the live site; plus the chrome logo assets (`logo-horizontal.png`, `logo-favicon-512.png`, `new-logo.jpg`) and `og-image.png`.
- `booking/`: the booking widget (copied from the `blackfin-booking` repo's `public/booking`). `/reserve/` mounts it natively.
- `tools/raw/`: the HTML and CSS captured from the live site on 2026-12-04. `tools/build.py` turns them into the pages and applies the staged edits.

## Rebuild
```
python3 tools/build.py --base /blackfin-site   # GitHub Pages project URL
python3 tools/build.py --base ""               # when serving from a domain root
```
Edit `tools/build.py` for content changes. Config values are at the top: `FACEBOOK_URL` (TODO), `VENMO_URL`, `BOOKING_API`.

## Staged edits included (not on the live site yet)
- Home hero subtext: "$350 for an exhilarating 20-minute experience you'll never forget."
- Experience: "Choose Your Level" (Mild, Moderate, Extreme) after the ride phases; "The footage speaks for itself." removed.
- About: "rolls" removed; heading is "Seabreacher Y."; Length 16 FT, Engine 300 HP Rotax, Top Speed 55+ MPH; Weight stat removed (irrelevant).
- Reserve: Payment Options card (Venmo @BlackfinAlaska), booking system in place of the inquiry form; riders must be at least 9, with a parent/guardian waiver for under 18.
- Footer Facebook icon links to the Blackfin Alaska LLC page.

## Known differences from live
See the report in the parent task. The live site's footer `mailto:`/`tel:` links pointed at placeholders (`email@blackfinalaska.com`, `9070000000`); the duplicate fixes them.
