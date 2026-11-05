# Matrix Workshop website

The landing page, roadmap and wiki for the Matrix mods (matrixworkshop.dev). A static site: content lives in
JSON files, and `build.py` turns them into plain HTML pages in `public/`. No server, no framework, no
dependencies beyond Python 3.8+.

```
python build.py                                            # build the site into public/
python -m http.server 8780 --directory public              # preview at http://localhost:8780
python tools/sync_textures.py                              # re-copy textures after a mod's art changes
```

## Where things live

```
content/
  site.json     site name, links (Modrinth, YouTube, Ko-fi, GitHub), ad settings, nav, devlog videos
  mods.json     the four mods: status, version, roadmap features, known issues, changelog
  wiki.json     wiki categories and every wiki page (blocks, items, biomes, structures, entities, commands)
static/
  css/site.css  all styling; the colour tokens are at the top
  js/           rain.js (home hero), search.js (wiki search), site.js (copy buttons, video embeds)
  img/          textures copied from the mods by tools/sync_textures.py, plus logos
build.py        the generator
public/         the built site (generated, not committed)
```

## Common edits

**Add a link** (Modrinth, YouTube, Ko-fi, GitHub): fill it in under `links` in `content/site.json`. Each mod
also has its own `modrinth` and `github` fields in `content/mods.json`. Empty links are hidden, and the download
buttons say "Coming to Modrinth" until a link exists.

**Tick off a roadmap feature**: in `content/mods.json`, set the feature's `status` to `done`, `partial` or
`planned`. Progress bars are calculated from these (partial counts as half), so never type a percentage.

**Add or close a known issue**: edit the mod's `issues` list. `kind` is `crash`, `bug` or `limitation`; `status`
is `investigating`, `in-progress`, `planned` or `fixed`. Remove an issue once the fix is released.

**Add a wiki page**: copy an entry in `content/wiki.json` and give it a new `slug`. The `render` field picks the
picture in the infobox:
- `{"type": "cube", "all": "dotr/ash_block.png"}` a 3D block; use `side`/`top`/`front` for different faces and
  `glow` (or `glow_side`/`glow_top`) for the emissive overlay
- `{"type": "flat", "img": "lnc/advanced_gyroscope.png"}` a flat image
- `{"type": "biome", "sky": "#330808", "fog": "#330808", "ground": "dotr/scorched_earth_block.png"}`
- `{"type": "none"}` no picture

`body` paragraphs may contain simple HTML (`<code>`, `<b>`, links). `notice` shows an amber warning box.
Use only textures from our own mods. Vanilla Minecraft textures belong to Mojang and can't be used.

**Add a devlog**: add `{ "title", "date", "youtube_id", "summary" }` to `devlogs` in `content/site.json`, newest
first. Only entries with a `youtube_id` are shown; the home page shows the first one. Videos load only when a
visitor presses play.

After any edit, run `python build.py` and bump `updated` in `content/site.json`.

## Publishing on Cloudflare Pages

1. Push this folder to a GitHub repository (it's `RickQuintero/MatrixModRoadMap`).
2. In Cloudflare: Workers & Pages → Create → Pages → connect the repository.
3. Production branch: the branch you want live (merge your work into it first). Build command `python build.py`,
   build output directory `public`. No environment variables needed.
4. Buy or move `matrixworkshop.dev` to Cloudflare (Domain Registration → Register), then add it under the Pages
   project's Custom domains tab. Add `www.matrixworkshop.dev` too; Cloudflare creates the DNS records for both.

Every push to the production branch rebuilds and publishes the site. `.dev` domains only work over HTTPS, which
Cloudflare handles automatically.

## Release countdown and Ko-fi links

`content/site.json`:

- `release.date`: when the countdown on the home page reaches zero (UTC, ISO format). Visitors see it in their own
  time zone. After that it shows `release.after` instead.
- `shop`: the Ko-fi cards under the hero. The one with `"primary": true` is also the hero's main button until
  `links.modrinth` is filled in; then the hero button becomes "Download on Modrinth".
- `devlogs`: YouTube videos, newest first. Only the video ID is needed (the part after `v=`).

## Turning on ads (Google AdSense)

The pages have ad slots: a banner under the home devlogs and on list pages, one inside each article, and a
300×250 box in the side column. `ads.mode` is `adsense`; until a publisher ID is set, nothing shows. Use
`placeholder` to see the slots as dashed boxes, or `off` to remove them.

1. Apply for AdSense with `https://matrixworkshop.dev` once the site is live.
   AdSense won't accept a `*.github.io` or `*.pages.dev` address.
2. Put your publisher ID (`ca-pub-…`) in `ads.adsense_client` and rebuild. That adds Google's script to every page,
   which is what AdSense checks during review, and turns on Auto ads if you enable them in AdSense.
3. Optional, after approval: create ad units and put their slot IDs in `ads.slots` (`leaderboard`, `rectangle`,
   `in_article`) for ads in those fixed places.
4. In AdSense, turn on Google's consent message for the EEA, UK and Switzerland (Privacy & messaging). The privacy
   page already describes ad cookies.
5. Save the `ads.txt` line AdSense gives you as `static/ads.txt`. The build puts it at the site root.
