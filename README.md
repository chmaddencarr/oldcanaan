# Old Canaan Building Materials

A static site for the materials of traditional New England building. Pages are HTML files. Netlify publishes the repository as it stands; there is no build step. New entries are drafted as data, turned into that same HTML by a script, and published only when the pull request is merged.

Chris Carr, Architect, writes the entries. The contact address used on the pages is chris@girardhouse.com.

## Weekly flow

One entry each Monday. Nothing goes live until it is merged.

1. Copy `drafts/entry.example.json` to `drafts/<slug>.json`. Remove `"example": true`. Write the entry. The next subjects are in `drafts/queue.md`.
2. Check the draft, then build the page:

```bash
python3 scripts/check_entries.py drafts/<slug>.json
python3 scripts/build_entry.py drafts/<slug>.json
```

3. Commit the draft, the generated page, and the list updates on a branch. Open a pull request. Netlify's deploy preview is the review copy.
4. Approve by merging. That is the publication.

`python3 scripts/build_entry.py drafts/<slug>.json --dry-run` prints the files it would touch and writes nothing.

The draft needs:

- `title`, `slug`, `category`, `publishDate` (`YYYY-MM-DD`; the archive has used Mondays)
- `subtitle`, `description`
- `photo.src` (a file already in `/images/`), `photo.alt`, `photo.caption`
- `opening`
- `sections.character`, `sections.whatItIs`, `sections.howItBehaves`, `sections.whyItsRight`, `sections.howToGetIt`
- `standard` — the Old Canaan Standard, one paragraph
- `faqs` — exactly three questions and answers, using the same numbers as the body and the Standard

`category` is one of `stone-gravel`, `wood-exteriors`, `metal-details`, `paints-finishes`, `landscape`, `roofing`, `interior`.

Optional: `archiveTitle`, `navTitle` (the short name used in the previous/next links), `whyLabel`, `related` (three entries; otherwise the three latest in the same category are used), `suppliers` (names only; the Suppliers page is not edited), `showOnHome` (see below). Leave `number` out and the next number in that category is assigned.

The builder appends. The publish date has to be later than the latest entry already in the archive. It does not insert a page into the middle of the chronology.

## What the builder changes

- Writes `category/slug.html` in the current entry template, including Article and FAQ structured data.
- Adds the row to that category on the Archive page and updates the count.
- Updates the category count on The Standard. The sample specifications on that page are left as they are.
- Adds the URL to `sitemap.xml`.
- Points the previous entry's "next" link at the new page. The new page's next link is The Archive.
- Updates the "Browse all N entries" count on the home page.
- Saves `content/entries/category/slug.json` and refreshes `content/index.json`.

The home page's featured entry and the eight "From the Archive" links are a curated set, not the latest eight Mondays. A new entry is not added there unless the draft sets `"showOnHome": true`, which puts it at the top of that list and drops the last item.

`llms.txt` is a short brief and a handful of key entries, not the catalog. The builder does not change it. Add a line there by hand when an entry should be one of those.

The Suppliers page is a short list maintained by hand. Name a supplier in the entry's `suppliers` field so the record has it; the page itself is not rewritten.

## The entry record

`content/index.json` is the catalog: number, title, slug, category, publish date, photo, and URL for all 146 entries.

`content/entries/<category>/<slug>.json` is the full text: the sections, the Standard, the FAQs, supplier names found in the page, the photo, and the previous and next links. It was read off the published HTML. Entries on the current template can be rendered back to that HTML. Older entries, from the first months of the archive, use earlier page markup; their text is in the JSON, and their HTML is left as it was written.

```bash
python3 scripts/extract_entries.py
```

rebuilds both from the HTML. Run it after a hand edit to a published page so the record stays even with the page.

```bash
python3 scripts/test_render.py
```

checks that the generator reproduces every current-template page from its JSON, and checks the spec and link logic.

## Consistency check

```bash
python3 scripts/check_entries.py
```

reads the published pages and reports:

- a measurement in the Standard or the FAQs that the other text does not support (inches, ounces, feet, years, and the same kind of unit)
- a lead photograph used on more than one entry
- an entry with no lead photograph
- an internal link or image that does not point at a file in the site

It exits with a failure code when it finds any of these. The archive already has reused photographs, entries without a lead photograph, and some spec disagreements. The report is the list, not a claim that the archive is clean.

One broken link is already in the archive: `paints-finishes/exterior-masonry-paint.html` points at `/paints-finishes/painted-brick.html`. The painted-brick entry is at `/wood-exteriors/painted-brick.html`.

## Analytics

The site loads no third-party analytics until `js/analytics-config.js` is filled in. Every page includes that file and `js/analytics.js`. With the empty values, the script returns immediately and does not request a tracker.

To turn it on, edit `js/analytics-config.js`:

- `provider`: `"plausible"` or `"fathom"`
- `siteId`: for Plausible, the domain you added there (for example `oldcanaan.com`); for Fathom, the site code from the Fathom site settings
- `scriptSrc`: leave empty unless the script is hosted somewhere other than that provider's default

There is no account id in the repository. Create the site in Plausible or Fathom, then put the id they give you in that file and deploy.

## Contact

Page footers use chris@girardhouse.com. That is the address on the About page, on the entry pages, and on Archive, The Standard, and Suppliers. `llms.txt` also lists hello@oldcanaan.com. The home page Contact link, and the same dead link on the pea-gravel entry, now use chris@girardhouse.com.
