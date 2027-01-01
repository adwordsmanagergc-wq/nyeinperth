# NYE in Perth

An independent guide to Perth New Year's Eve: a live countdown, an events directory with filters, fireworks vantage points, a planning guide, and a paid **List your event** page ($450 + GST, or $1,950 + GST for Top 6).

## How it works

- `data/events.json`: every listing (name, venue, suburb, area, categories, price, inclusions, booking URL, `featured`).
- `src/style.css`, `src/main.js`: the design (shared with the other NYE city sites), the countdown, the fireworks animation, the hour-by-hour night story, the Leaflet vantage map, the directory filters, the listing form and the floating WhatsApp and email contact.
- `src/img/`: Wikimedia Commons photos resized to WebP at 960 and 1920 wide. Credits and licences live in `PHOTOS` in `build.py` and are printed in the footer.
- `build.py`: generates the full static site into `docs/`, with content-hashed CSS and JS URLs.

```bash
python3 build.py                     # rebuild docs/
cd docs && python3 -m http.server    # preview at http://localhost:8000
```

`build.py` generates:

- Home page: photo hero with countdown, area marquee, featured rail, "pick your kind of night", filterable directory, the night hour by hour, vantage points and FAQ
- Category landing pages: dinners, cruises, parties and family
- Fireworks vantage points page with a map
- About page
- Planning guide: times, transport, road closures and accessibility
- List-your-event page with the $450 + GST and $1,950 + GST Top 6 offers and a short intake form (email or WhatsApp)
- One SEO page per event, with `Event` schema
- `sitemap.xml`, `robots.txt`, `404.html` and the OG image (`src/og.jpg`, a screenshot of `docs/og.html` at 1200 x 630)

## Before going live: edit `CONFIG` in `build.py`

| Key | What to set |
| --- | --- |
| `site_url` | `https://nyeinperth.com` (used for canonical URLs, the sitemap and OG tags) |
| `contact_email` | `aj@metatapdigital.com`: the inbox for listing requests |
| `form_endpoint` | `https://formsubmit.co/ajax/aj@metatapdigital.com`: emails each listing request to that inbox |
| `payment_link` | A Stripe Payment Link for $450 + GST. After the form saves, the buyer is redirected here with their email prefilled |

The first submission triggers a one-time FormSubmit activation email to `aj@metatapdigital.com`. Click the link in it, and every request after that arrives as a formatted email. Until `payment_link` is set, submitters see a thank-you message and you send them an invoice.

## Adding a paid listing

Add an entry to `data/events.json`. Set `"featured": true` to put it in the "Featured this year" rail and pin it to the top with a badge, or `"priority": true` for a large priority spotlight on the home page. Then run `python3 build.py` and deploy.

## Deploying (Vercel)

`vercel.json` tells Vercel to serve the pre-built `docs/` folder. No build step runs, so always run `python3 build.py` and commit `docs/` before pushing.

1. On vercel.com, choose **Add New → Project**, import `adwordsmanagergc-wq/nyeinperth` and click **Deploy**. No settings need changing.
2. Under **Project → Settings → Domains**, add `nyeinperth.com` and `www.nyeinperth.com`, then set the DNS records Vercel shows at your registrar (usually an A record `76.76.21.21` for the apex and a CNAME `cname.vercel-dns.com` for `www`). `vercel.json` already redirects `www` to the apex.
3. Every push to the production branch redeploys the site automatically.

After launch, submit `https://nyeinperth.com/sitemap.xml` in Google Search Console.

To regenerate `og.png`, open `docs/og.html` at 1200×630 and screenshot it.

## Seasons and past events

The guide pages target `CONFIG["year"]` (2027). Every event without a `season` ran on `CONFIG["past_year"]` (2026) and is shown as a past event: a "Past event" badge, a thank you note, no booking button and no offer in the schema.

To list an event for the coming NYE, add `"season": 2027` to its entry in `data/events.json`, update its price, times and URL, then rebuild. It moves into "New Year's Eve 2027 events", with its Book button and offer schema back on.
