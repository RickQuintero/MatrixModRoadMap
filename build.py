"""Build the Matrix Workshop website.

    python build.py

Reads content/*.json and static/, writes the finished site to public/.
Standard library only, so it runs anywhere Python 3.8+ runs (including Cloudflare Pages).
Every link is relative, so public/ also works opened straight from disk.
"""
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
STATIC = ROOT / "static"
OUT = ROOT / "public"

SITE = json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))
MODS = json.loads((CONTENT / "mods.json").read_text(encoding="utf-8"))
WIKI = json.loads((CONTENT / "wiki.json").read_text(encoding="utf-8"))
MOD_BY_SLUG = {m["slug"]: m for m in MODS}
CAT_BY_SLUG = {c["slug"]: c for c in WIKI["categories"]}
ENTRY_BY_SLUG = {e["slug"]: e for e in WIKI["entries"]}

STATUS = {
    "released": ("Released", "ok"),
    "development": ("In development", "warn"),
    "rebuilding": ("Rebuilding", "bad"),
    "planned": ("Planned", "mute"),
}
FEATURE_MARK = {"done": ("Done", "ok"), "partial": ("Partly done", "warn"), "planned": ("Planned", "mute")}
ISSUE_KIND = {"crash": ("Crash", "bad"), "bug": ("Bug", "warn"), "limitation": ("Not done yet", "mute")}
ISSUE_STATUS = {"investigating": "Investigating", "in-progress": "Being fixed", "planned": "Planned",
                "fix-ready": "Fixed in the next update", "fixed": "Fixed"}

e = html.escape
pages = []  # (path relative to OUT) for the sitemap


# ── Helpers ──────────────────────────────────────────────────────────────────

def up(depth):
    """Relative prefix from a page `depth` folders deep back to the site root."""
    return "../" * depth


def progress(mod):
    feats = mod["features"]
    if not feats:
        return 0, 0, 0
    score = sum(1 if f["status"] == "done" else 0.5 if f["status"] == "partial" else 0 for f in feats)
    done = sum(1 for f in feats if f["status"] == "done")
    return round(100 * score / len(feats)), done, len(feats)


def pill(label, tone):
    return f'<span class="pill pill--{tone}">{e(label)}</span>'


def status_pill(mod):
    label, tone = STATUS[mod["status"]]
    if mod["status"] in ("released", "development") and mod["version"]:
        label = f"{label}, v{mod['version']}"
    return pill(label, tone)


def bar(pct, label):
    return (f'<div class="bar" role="progressbar" aria-valuenow="{pct}" aria-valuemin="0" '
            f'aria-valuemax="100" aria-label="{e(label)}"><i style="width:{pct}%"></i></div>')


def ad(slot, d):
    """An ad slot. mode: placeholder (dashed box), off (nothing), adsense (real unit)."""
    ads = SITE["ads"]
    if ads["mode"] == "off":
        return ""
    if ads["mode"] == "adsense" and ads["adsense_client"] and ads["slots"].get(slot):
        return (f'<div class="ad ad--{slot}"><ins class="adsbygoogle" style="display:block" '
                f'data-ad-client="{e(ads["adsense_client"])}" data-ad-slot="{e(ads["slots"][slot])}" '
                f'data-ad-format="auto" data-full-width-responsive="true"></ins>'
                f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div>')
    if ads["mode"] == "placeholder":
        return f'<div class="ad ad--{slot} ad--placeholder" aria-hidden="true">Ad</div>'
    return ""  # AdSense not set up yet (or this slot has no unit): show nothing


def img(path, d):
    return f"{up(d)}static/img/{path}"


def cube(render, d, size=128):
    """A CSS 3D block built from the mod's own textures."""
    t = render.get("type")
    if t == "cube":
        side = render.get("side") or render.get("all")
        top = render.get("top") or render.get("all")
        front = render.get("front") or side
        glow_side = render.get("glow_side") or render.get("glow")
        glow_top = render.get("glow_top") or render.get("glow")

        def face(name, tex, glow):
            g = f'<i style="background-image:url({img(glow, d)})"></i>' if glow else ""
            return f'<div class="cube__face cube__face--{name}" style="background-image:url({img(tex, d)})">{g}</div>'

        faces = (face("top", top, glow_top) + face("front", front, glow_side) + face("back", side, glow_side)
                 + face("left", side, glow_side) + face("right", side, glow_side))
        return f'<div class="cube-wrap" style="--s:{size}px"><div class="cube">{faces}</div></div>'
    if t == "flat":
        return f'<div class="flat-wrap" style="--s:{size}px"><img class="flat" src="{img(render["img"], d)}" alt=""></div>'
    if t == "image":
        return f'<img class="render" src="{img(render["img"], d)}" alt="{e(render.get("alt", ""))}">'
    if t == "biome":
        return (f'<div class="biome-view" style="background:linear-gradient({e(render["sky"])},{e(render["fog"])})">'
                f'<span style="background-image:url({img(render["ground"], d)})"></span></div>')
    return ""


def icon(entry, d):
    """Small icon for lists: a mini cube, texture, sky swatch or category glyph."""
    r = entry.get("render", {})
    if r.get("type") in ("cube", "flat"):
        return cube(r, d, size=34)
    if r.get("type") == "image":
        return f'<img class="thumb" src="{img(r["img"], d)}" alt="">'
    if r.get("type") == "biome":
        return (f'<span class="swatch" style="background-image:linear-gradient({e(r["sky"])} 0 60%, transparent 60%),'
                f'url({img(r["ground"], d)})"></span>')
    glyph = {"commands": "&gt;_", "entities": "◉", "items": "⚒"}.get(entry["category"], "▢")
    return f'<span class="glyph">{glyph}</span>'


def entry_url(entry, d):
    return f'{up(d)}wiki/{entry["category"]}/{entry["slug"]}/'


def mod_url(mod, d):
    return f'{up(d)}mods/{mod["slug"]}/'


def download_button(mod, d, big=False):
    cls = "btn btn--primary" + (" btn--big" if big else "")
    link = mod.get("modrinth") or ""
    if link:
        return f'<a class="{cls}" href="{e(link)}" rel="noopener">Download on Modrinth</a>'
    if mod["status"] == "planned":
        return ""
    return f'<span class="{cls} btn--disabled" aria-disabled="true">Coming to Modrinth</span>'


# ── Layout ───────────────────────────────────────────────────────────────────

FONTS = ("https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600;700"
         "&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&family=JetBrains+Mono:wght@400;500&display=swap")


def layout(path, title, body, d, description="", active="", scripts=()):
    pages.append(path)
    full_title = f"{title} | {SITE['name']}" if title != SITE["name"] else f"{SITE['name']}: Matrix mods for Minecraft"
    desc = description or SITE["description"]
    canonical = SITE["url"].rstrip("/") + "/" + path.replace("index.html", "")
    adsense_head = ""
    if SITE["ads"]["mode"] == "adsense" and SITE["ads"]["adsense_client"]:
        adsense_head = (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
                        f'?client={e(SITE["ads"]["adsense_client"])}" crossorigin="anonymous"></script>')
    nav = "".join(
        f'<a href="{up(d)}{n["href"]}"{" aria-current=page" if n["label"] == active else ""}>{e(n["label"])}</a>'
        for n in SITE["nav"])
    modrinth = SITE["links"].get("modrinth")
    early = next((s for s in SITE.get("shop", []) if s["primary"]), None)
    if modrinth:
        nav_cta = f'<a class="btn btn--primary btn--small" href="{e(modrinth)}" rel="noopener">Get on Modrinth</a>'
    elif early:
        nav_cta = f'<a class="btn btn--primary btn--small" href="{e(early["url"])}" rel="noopener">Early Access</a>'
    else:
        nav_cta = f'<a class="btn btn--primary btn--small" href="{up(d)}mods/">Get the mods</a>'
    script_tags = "".join(f'<script src="{up(d)}static/js/{s}" defer></script>' for s in ("site.js", *scripts))
    footer_links = "".join(
        f'<a href="{e(SITE["links"][k])}" rel="noopener">{label}</a>'
        for k, label in (("youtube", "YouTube"), ("kofi", "Ko-fi"), ("github", "GitHub"), ("modrinth", "Modrinth"))
        if SITE["links"].get(k))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{e(canonical)}">
<meta name="theme-color" content="#000000">
<link rel="icon" href="{up(d)}static/img/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="{up(d)}static/css/site.css">
{adsense_head}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="topbar">
  <div class="wrap topbar__inner">
    <a class="logo" href="{up(d) or './'}">{e(SITE['logo_text'])}</a>
    <nav class="nav" aria-label="Main">{nav}</nav>
    {nav_cta}
    <details class="menu">
      <summary aria-label="Menu">Menu</summary>
      <nav class="menu__panel" aria-label="Main (mobile)">{nav}</nav>
    </details>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="footer">
  <div class="wrap footer__inner">
    <div>
      <a class="logo" href="{up(d) or './'}">{e(SITE['logo_text'])}</a>
      <p>Mods for Minecraft {e(SITE['minecraft'])} on {e(SITE['loader'])}, made by {e(SITE['author'])}.</p>
    </div>
    <nav class="footer__links" aria-label="Footer">
      {nav}{footer_links}<a href="{up(d)}privacy/">Privacy</a>
    </nav>
  </div>
  <p class="wrap footer__legal">{e(SITE['name'])} is a fan project. It is not affiliated with or endorsed by Warner Bros.
  Not an official Minecraft product; not approved by or associated with Mojang or Microsoft.
  Updated {e(SITE['updated'])}.</p>
</footer>
{script_tags}
</body>
</html>
"""


def write(path, text):
    out = OUT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")


# ── Shared blocks ────────────────────────────────────────────────────────────

def phase_card(mod, d):
    pct, done, total = progress(mod)
    meter = (f'{bar(pct, mod["short"] + " progress")}<p class="phase__count">{done} of {total} roadmap features done</p>'
             if total else "")
    return f"""<a class="phase phase--{mod['status']}" href="{mod_url(mod, d)}">
  <span class="phase__num" aria-hidden="true">{mod['phase']}</span>
  <span class="phase__name">Phase {mod['phase']}: {e(mod['phase_name'])}</span>
  <h3>{e(mod['name'])}</h3>
  {status_pill(mod)}
  <p>{e(mod['summary'])}</p>
  {meter}
</a>"""


def features_list(mod):
    items = []
    for f in mod["features"]:
        label, tone = FEATURE_MARK[f["status"]]
        note = f'<p>{e(f["note"])}</p>' if f["note"] else ""
        items.append(f'<li class="feat feat--{f["status"]}"><span class="feat__mark" aria-label="{label}"></span>'
                     f'<div><h4>{e(f["name"])} {pill(label, tone)}</h4>{note}</div></li>')
    return f'<ul class="feats">{"".join(items)}</ul>'


def issues_list(issues, mod_name=None):
    if not issues:
        return '<p class="muted">No known issues.</p>'
    out = []
    for i in issues:
        kind, tone = ISSUE_KIND[i["kind"]]
        prefix = f"{e(mod_name)}: " if mod_name else ""
        out.append(f'<li class="issue issue--{i["kind"]}">{pill(kind, tone)}<div><h4>{prefix}{e(i["title"])}</h4>'
                   f'<p>{e(i["detail"])}</p><p class="issue__status">{ISSUE_STATUS[i["status"]]}</p></div></li>')
    return f'<ul class="issues">{"".join(out)}</ul>'


def entry_card(entry, d, show_mod=True):
    mod = MOD_BY_SLUG[entry["mod"]]
    mod_line = f'<span class="card__mod">{e(mod["short"])}</span>' if show_mod else ""
    return (f'<a class="card" href="{entry_url(entry, d)}" data-search="{e((entry["name"] + " " + entry.get("id", "") + " " + mod["short"] + " " + entry["category"]).lower())}">'
            f'<span class="card__icon">{icon(entry, d)}</span>'
            f'<span class="card__text"><strong>{e(entry["name"])}</strong>{mod_line}'
            f'<span class="card__sum">{e(entry["summary"])}</span></span></a>')


# ── Pages ────────────────────────────────────────────────────────────────────

def video_card(v, heading="h3"):
    return (f'<article class="devlog"><div class="video" data-yt="{e(v["youtube_id"])}"><button type="button" class="video__play" '
            f'style="background-image:url(https://i.ytimg.com/vi/{e(v["youtube_id"])}/hqdefault.jpg)">'
            f'<span>Play {e(v["title"])}</span></button></div><{heading}>{e(v["title"])}</{heading}>'
            f'{"<time>" + e(v["date"]) + "</time>" if v["date"] else ""}'
            f'{"<p>" + e(v["summary"]) + "</p>" if v["summary"] else ""}</article>')


def countdown():
    """Counts down to the public release on the visitor's own clock; the date shows in their time zone."""
    r = SITE.get("release")
    if not r:
        return ""
    units = "".join(f'<div class="count__unit"><span class="count__num" data-unit="{u}">--</span>'
                    f'<span class="count__label">{u}</span></div>' for u in ("days", "hours", "minutes", "seconds"))
    return (f'<div class="count" data-release="{e(r["date"])}" data-after="{e(r["after"])}">'
            f'<p class="count__title">{e(r["label"])}: <time datetime="{e(r["date"])}">25 November 2026</time></p>'
            f'<div class="count__units" role="timer" aria-label="Time until the public release">{units}</div></div>')


def shop_card(item):
    cls = "btn btn--primary" if item["primary"] else "btn btn--ghost"
    return (f'<article class="shop{" shop--main" if item["primary"] else ""}">'
            f'<a class="shop__img" href="{e(item["url"])}" rel="noopener" tabindex="-1" aria-hidden="true">'
            f'<img src="{e(item["image"])}" alt="" loading="lazy" width="640" height="360"></a>'
            f'<div class="shop__body"><h3>{e(item["title"])}</h3><p>{e(item["summary"])}</p>'
            f'<a class="{cls}" href="{e(item["url"])}" rel="noopener">{e(item["button"])} on Ko-fi</a></div></article>')


def build_home():
    d = 0
    links = SITE["links"]
    early = next((s for s in SITE.get("shop", []) if s["primary"]), None)
    if links.get("modrinth"):
        primary = f'<a class="btn btn--primary btn--big" href="{e(links["modrinth"])}" rel="noopener">Download on Modrinth</a>'
    elif early:
        primary = f'<a class="btn btn--primary btn--big" href="{e(early["url"])}" rel="noopener">Get Early Access on Ko-fi</a>'
    else:
        primary = '<a class="btn btn--primary btn--big" href="mods/">Browse the mods</a>'
    vids = [v for v in SITE["devlogs"] if v["youtube_id"]]
    secondary = ('<a class="btn btn--ghost btn--big" href="#devlogs">Watch the devlogs</a>' if vids
                 else '<a class="btn btn--ghost btn--big" href="roadmap/">See the roadmap</a>')
    phases = "".join(phase_card(m, d) for m in sorted(MODS, key=lambda m: m["phase"]))
    shop = "".join(shop_card(s) for s in SITE.get("shop", []))
    shop_section = f"""
<section class="wrap section">
  <div class="section__head">
    <h2>Play it before everyone else</h2>
    <p>The mods go public on Modrinth on 25 November, free. Early Access on Ko-fi lets you play now and helps keep the project going.</p>
  </div>
  <div class="shops">{shop}</div>
</section>""" if shop else ""
    videos = (f'<div class="devlogs">{"".join(video_card(v) for v in vids)}</div>' if vids else
              '<div class="video video--empty"><p>Devlog videos will appear here.</p></div>')
    yt = links.get("youtube")
    channel = f'<p><a class="more" href="{e(yt)}" rel="noopener">More on the YouTube channel</a></p>' if yt else ""
    starters = ["commands-desert-of-the-real", "machine-cable", "brain-controller", "sentinel", "pod-farms", "superconductor"]
    start_cards = "".join(entry_card(ENTRY_BY_SLUG[s], d) for s in starters if s in ENTRY_BY_SLUG)
    open_issues = [(m, i) for m in MODS for i in m["issues"] if i["kind"] in ("crash", "bug") and i["status"] != "fixed"]
    issues = issues_list([i for _, i in open_issues][:3]) if open_issues else ""
    issues_section = f"""
<section class="wrap section">
  <div class="section__head">
    <h2>Known problems</h2>
    <p>Hit something broken? Check here first, then <a href="support/">report it</a>.</p>
  </div>
  {issues}
</section>""" if issues else ""
    body = f"""
<section class="hero">
  <canvas class="hero__rain" aria-hidden="true"></canvas>
  <div class="wrap hero__inner">
    <h1>Welcome to the<br> desert of the real.</h1>
    <p class="hero__lede">{e(SITE['description'])}</p>
    {countdown()}
    <div class="hero__cta">{primary}{secondary}</div>
    <p class="hero__meta">Built for Minecraft {e(SITE['minecraft'])} on {e(SITE['loader'])}.</p>
  </div>
</section>
{shop_section}
<section class="wrap section" id="devlogs">
  <div class="section__head">
    <h2>Devlogs</h2>
    <p>How the walking machines and the machine world are being built, one video at a time.</p>
  </div>
  {videos}
  {channel}
</section>
<div class="wrap">{ad("leaderboard", d)}</div>
<section class="wrap section">
  <div class="section__head">
    <h2>Four mods, one machine world</h2>
    <p>Each phase of the roadmap is its own mod. Install the ones you want; they're built to work together.</p>
  </div>
  <div class="phases">{phases}</div>
</section>
<section class="wrap section">
  <h2>Start with the wiki</h2>
  <div class="cards">{start_cards}</div>
  <p><a class="more" href="wiki/">Open the full wiki</a></p>
</section>
{issues_section}
"""
    write("index.html", layout("index.html", SITE["name"], body, d, scripts=("rain.js", "countdown.js")))


def build_mods_index():
    d = 1
    cards = "".join(phase_card(m, d) for m in sorted(MODS, key=lambda m: m["phase"]))
    body = f"""
<section class="wrap page-head">
  <h1>The mods</h1>
  <p class="lede">Four mods for Minecraft {e(SITE['minecraft'])} on {e(SITE['loader'])}, one for each phase of the roadmap.</p>
</section>
<section class="wrap section"><div class="phases">{cards}</div></section>
<div class="wrap">{ad("leaderboard", d)}</div>
"""
    write("mods/index.html", layout("mods/index.html", "Mods", body, d, active="Mods"))


def build_mod(mod):
    d = 2
    pct, done, total = progress(mod)
    title = (f'<h1 class="sr-only">{e(mod["name"])}</h1><img class="mod-hero__logo" src="{img(mod["logo"], d)}" alt="{e(mod["name"])}">'
             if mod["logo"] else f'<h1>{e(mod["name"])}</h1>')
    entries = [x for x in WIKI["entries"] if x["mod"] == mod["slug"]]
    wiki_block = ""
    if entries:
        groups = ""
        for c in WIKI["categories"]:
            items = [x for x in entries if x["category"] == c["slug"]]
            if items:
                groups += f'<h3>{e(c["name"])}</h3><div class="cards">{"".join(entry_card(x, d, show_mod=False) for x in items)}</div>'
        wiki_block = f'<section class="section"><h2>In the wiki</h2>{groups}</section>'
    reqs = "".join(f'<tr><th scope="row">{e(r["name"])}</th><td>{e(r["version"])}</td></tr>' for r in mod["requires"])
    req_block = f'<table class="facts">{reqs}</table>' if reqs else '<p class="muted">Not decided yet.</p>'
    log = "".join(
        f'<li><time>{e(c["date"]) or "Next update"}</time>{" " + pill("v" + c["version"], "ok") if c["version"] else ""}'
        f'<ul>{"".join(f"<li>{e(n)}</li>" for n in c["notes"])}</ul></li>' for c in mod["changelog"])
    log_block = f'<section class="section"><h2>Changelog</h2><ol class="changelog">{log}</ol></section>' if log else ""
    github = f'<a class="btn btn--ghost" href="{e(mod["github"])}" rel="noopener">Source on GitHub</a>' if mod["github"] else ""
    about = "".join(f"<p>{e(p)}</p>" for p in mod["about"])
    facts = [("Phase", f'{mod["phase"]}: {mod["phase_name"]}'), ("Mod ID", mod["mod_id"] or "Not decided"),
             ("Version", mod["version"] or "None yet"), ("Minecraft", SITE["minecraft"]), ("Loader", SITE["loader"])]
    fact_rows = "".join(f'<tr><th scope="row">{e(k)}</th><td>{e(v)}</td></tr>' for k, v in facts)
    body = f"""
<section class="mod-hero">
  <div class="mod-hero__cover" style="background-image:url({img(mod['cover_texture'], d)})"></div>
  <div class="wrap mod-hero__inner">
    <p class="crumbs"><a href="../">Mods</a> / Phase {mod['phase']}: {e(mod['phase_name'])}</p>
    {title}
    <p class="lede">{e(mod['summary'])}</p>
    <div class="mod-hero__row">{status_pill(mod)}{download_button(mod, d, big=True)}{github}</div>
  </div>
</section>
<div class="wrap with-rail">
  <div class="with-rail__main">
    <section class="section">
      <h2>Progress</h2>
      {bar(pct, mod['short'] + ' progress')}
      <p class="muted">{done} of {total} roadmap features done. Goal: {e(mod['goal'])}</p>
    </section>
    <section class="section prose">{about}</section>
    {ad("in_article", d)}
    <section class="section"><h2>Roadmap features</h2>{features_list(mod)}</section>
    {wiki_block}
    <section class="section"><h2>Known issues</h2>{issues_list(mod['issues'])}
      <p><a class="more" href="{up(d)}support/">Report a problem</a></p></section>
    {log_block}
  </div>
  <aside class="with-rail__aside">
    <div class="panel"><h2 class="panel__title">At a glance</h2><table class="facts">{fact_rows}</table></div>
    <div class="panel"><h2 class="panel__title">Requires</h2>{req_block}</div>
    {ad("rectangle", d)}
  </aside>
</div>
"""
    write(f"mods/{mod['slug']}/index.html",
          layout(f"mods/{mod['slug']}/index.html", mod["name"], body, d, description=mod["summary"], active="Mods"))


def build_wiki_index():
    d = 1
    cats = ""
    for c in WIKI["categories"]:
        n = sum(1 for x in WIKI["entries"] if x["category"] == c["slug"])
        cats += (f'<a class="cat" href="{c["slug"]}/"><strong>{e(c["name"])}</strong>'
                 f'<span>{n} page{"s" if n != 1 else ""}</span><span class="cat__blurb">{e(c["blurb"])}</span></a>')
    groups = ""
    for m in sorted(MODS, key=lambda m: m["phase"]):
        items = [x for x in WIKI["entries"] if x["mod"] == m["slug"]]
        if items:
            groups += (f'<div class="wiki-group" data-group><h2>{e(m["name"])}</h2>'
                       f'<div class="cards">{"".join(entry_card(x, d) for x in items)}</div></div>')
    body = f"""
<section class="wrap page-head">
  <h1>Wiki</h1>
  <p class="lede">Every block, biome, structure, entity and command from the Matrix mods, read straight from the mods' code.</p>
  <label class="search">
    <span class="sr-only">Search the wiki</span>
    <input type="search" id="wiki-search" placeholder="Search blocks, biomes, IDs…" autocomplete="off">
  </label>
  <p class="search__empty" hidden>Nothing matches that. Try a block name or an ID such as machine_cable.</p>
</section>
<section class="wrap section" id="wiki-cats"><div class="cats">{cats}</div></section>
<div class="wrap">{ad("leaderboard", d)}</div>
<section class="wrap section" id="wiki-all">{groups}</section>
"""
    write("wiki/index.html", layout("wiki/index.html", "Wiki", body, d, active="Wiki", scripts=("search.js",)))


def build_category(cat):
    d = 2
    items = [x for x in WIKI["entries"] if x["category"] == cat["slug"]]
    body = f"""
<section class="wrap page-head">
  <p class="crumbs"><a href="../">Wiki</a> / {e(cat['name'])}</p>
  <h1>{e(cat['name'])}</h1>
  <p class="lede">{e(cat['blurb'])}</p>
</section>
<section class="wrap section"><div class="cards">{"".join(entry_card(x, d) for x in items)}</div></section>
<div class="wrap">{ad("leaderboard", d)}</div>
"""
    write(f"wiki/{cat['slug']}/index.html",
          layout(f"wiki/{cat['slug']}/index.html", cat["name"], body, d, description=cat["blurb"], active="Wiki"))


def build_entry(entry):
    d = 3
    mod = MOD_BY_SLUG[entry["mod"]]
    cat = CAT_BY_SLUG[entry["category"]]
    notice = f'<p class="notice">{e(entry["notice"])}</p>' if entry.get("notice") else ""
    paras = "".join(f"<p>{p}</p>" for p in entry.get("body", []))  # body allows simple inline HTML
    cmds = ""
    if entry.get("commands"):
        rows = "".join(
            f'<li><div class="cmd"><code>{e(c["cmd"])}</code><button type="button" class="cmd__copy" '
            f'data-copy="{e(c["cmd"])}">Copy</button></div><p>{e(c["what"])}</p></li>' for c in entry["commands"])
        cmds = f'<ul class="cmds">{rows}</ul>'
    gallery = ""
    if entry.get("gallery"):
        gallery = ('<section class="section"><h2>Variants</h2><div class="gallery">' + "".join(
            f'<img src="{img(g, d)}" alt="" class="flat">' for g in entry["gallery"]) + "</div></section>")
    related = [ENTRY_BY_SLUG[s] for s in entry.get("related", []) if s in ENTRY_BY_SLUG]
    rel_block = (f'<section class="section"><h2>Related pages</h2><div class="cards">'
                 f'{"".join(entry_card(r, d) for r in related)}</div></section>') if related else ""
    facts = [("Mod", f'<a href="{mod_url(mod, d)}">{e(mod["short"])}</a>')]
    if entry.get("id"):
        facts.append(("ID", f'<code>{e(entry["id"])}</code>'))
    facts += [(e(k), e(v)) for k, v in entry.get("facts", [])]
    fact_rows = "".join(f'<tr><th scope="row">{k}</th><td>{v}</td></tr>' for k, v in facts)
    view = cube(entry.get("render", {}), d, size=120)
    view_block = f'<div class="infobox__view">{view}</div>' if view else ""
    body = f"""
<article class="wrap entry">
  <header class="page-head">
    <p class="crumbs"><a href="{up(d)}wiki/">Wiki</a> / <a href="../">{e(cat['name'])}</a></p>
    <h1>{e(entry['name'])}</h1>
    <p class="lede">{e(entry['summary'])}</p>
  </header>
  <div class="entry__grid">
    <div class="entry__main prose">
      {notice}
      {paras}
      {cmds}
      {ad("in_article", d)}
      {gallery}
      {rel_block}
      <p class="muted small">Something wrong on this page? <a href="{up(d)}support/">Tell us</a>.</p>
    </div>
    <aside class="infobox">
      {view_block}
      <table class="facts">{fact_rows}</table>
      {ad("rectangle", d)}
    </aside>
  </div>
</article>
"""
    path = f"wiki/{entry['category']}/{entry['slug']}/index.html"
    write(path, layout(path, entry["name"], body, d, description=entry["summary"], active="Wiki"))


def build_roadmap():
    d = 1
    total_score = sum(progress(m)[0] for m in MODS) / len(MODS)
    sections = ""
    for m in sorted(MODS, key=lambda m: m["phase"]):
        pct, done, total = progress(m)
        sections += f"""
<section class="road" id="phase-{m['phase']}">
  <div class="road__num" aria-hidden="true">{m['phase']}</div>
  <div class="road__body">
    <p class="road__phase">Phase {m['phase']}: {e(m['phase_name'])}</p>
    <h2><a href="{mod_url(m, d)}">{e(m['name'])}</a> {status_pill(m)}</h2>
    <p class="muted">Goal: {e(m['goal'])}</p>
    {bar(pct, m['short'] + ' progress')}
    <p class="muted small">{done} of {total} features done</p>
    {features_list(m)}
  </div>
</section>"""
    body = f"""
<section class="wrap page-head">
  <h1>Roadmap</h1>
  <p class="lede">The plan for the whole machine world, in four phases. A feature counts as done when it works in the current build; partly done counts as half.</p>
  {bar(round(total_score), 'Overall progress')}
  <p class="muted small">About {round(total_score)}% of the roadmap is done.</p>
</section>
<div class="wrap">{ad("leaderboard", d)}</div>
<div class="wrap roadmap">{sections}</div>
"""
    write("roadmap/index.html", layout("roadmap/index.html", "Roadmap", body, d, active="Roadmap"))


def build_devlogs():
    d = 1
    vids = [v for v in SITE["devlogs"] if v["youtube_id"]]
    if vids:
        cards = "".join(video_card(v, "h2") for v in vids)
        listing = f'<div class="devlogs">{cards}</div>'
    else:
        yt = SITE["links"].get("youtube")
        where = f'<a href="{e(yt)}" rel="noopener">on YouTube</a>' if yt else "on YouTube"
        listing = f'<p class="empty">Devlog videos will be listed here. You can watch them {where}.</p>'
    body = f"""
<section class="wrap page-head">
  <h1>Devlogs</h1>
  <p class="lede">Videos about how each mod is made, from the first prototype to release.</p>
</section>
<section class="wrap section">{listing}</section>
<div class="wrap">{ad("leaderboard", d)}</div>
"""
    write("devlogs/index.html", layout("devlogs/index.html", "Devlogs", body, d, active="Devlogs"))


def build_support():
    d = 1
    issues = "".join(
        f'<section class="section"><h2>{e(m["name"])}</h2>{issues_list(m["issues"])}</section>'
        for m in sorted(MODS, key=lambda m: m["phase"]) if m["issues"])
    gh = SITE["links"].get("github")
    kofi = SITE["links"].get("kofi")
    repos = [m for m in sorted(MODS, key=lambda m: m["phase"]) if m["github"]]
    where = ("Open an issue on the mod's GitHub page: " + ", ".join(
                 f'<a href="{e(m["github"].rstrip("/"))}/issues" rel="noopener">{e(m["name"])}</a>' for m in repos) + "."
             if repos else
             f'Open an issue on <a href="{e(gh)}" rel="noopener">GitHub</a>.' if gh else
             f'Leave a message on <a href="{e(kofi)}" rel="noopener">Ko-fi</a>.' if kofi else
             "Bug reports will open on GitHub when the source goes public.")
    kofi_block = (f'<section class="section panel"><h2>Support the project</h2><p>The mods are free and open source. '
                  f'If you want to help keep them going, you can <a href="{e(kofi)}" rel="noopener">buy me a coffee on Ko-fi</a>.</p></section>'
                  if kofi else "")
    body = f"""
<section class="wrap page-head">
  <h1>Report a bug</h1>
  <p class="lede">Crashed or found something broken? Check the known issues below first. If it isn't there, send a report.</p>
</section>
<div class="wrap with-rail">
  <div class="with-rail__main">
    <section class="section panel">
      <h2>How to send a good report</h2>
      <ol class="steps">
        <li>Say which mod and version you have, plus your NeoForge version. For Legs &amp; Coils, include your Sable version too.</li>
        <li>Describe what you did right before the problem, step by step.</li>
        <li>Upload your crash report or <code>logs/latest.log</code> to <a href="https://mclo.gs" rel="noopener">mclo.gs</a> and include the link.</li>
        <li>Say whether it happens in single player, on a server, or both.</li>
      </ol>
      <p>{where}</p>
    </section>
    {issues}
    {kofi_block}
  </div>
  <aside class="with-rail__aside">{ad("rectangle", d)}</aside>
</div>
"""
    write("support/index.html", layout("support/index.html", "Report a bug", body, d, active="Report a bug"))


def build_privacy():
    d = 1
    body = f"""
<section class="wrap page-head">
  <h1>Privacy</h1>
  <p class="lede">What this site collects, and why.</p>
</section>
<section class="wrap section prose">
  <p>{e(SITE['name'])} is a static website. It has no accounts, forms or comments, and it stores nothing about you on its own servers.</p>
  <h2>Fonts and videos</h2>
  <p>Fonts load from Google Fonts. Devlog videos load from YouTube only when you press play.</p>
  <h2>Advertising</h2>
  <p>This site may show ads from third-party ad networks such as Google AdSense. Those networks can use cookies to show ads based on your visits to this and other websites. You can turn off personalised ads in <a href="https://adssettings.google.com" rel="noopener">Google's ad settings</a>. Visitors from the EEA, the UK and Switzerland are asked for consent before ad cookies are used.</p>
  <h2>Hosting</h2>
  <p>The site is hosted on Cloudflare, which may log basic request data such as IP addresses to keep the site secure and running.</p>
  <p class="muted small">Last updated {e(SITE['updated'])}.</p>
</section>
"""
    write("privacy/index.html", layout("privacy/index.html", "Privacy", body, d,
                                       description=f"What the {SITE['name']} website collects, and why."))


def build_404():
    d = 0
    body = """
<section class="wrap page-head notfound">
  <h1>This page isn't in the Matrix.</h1>
  <p class="lede">The link may be old or mistyped. Try the <a href="/wiki/">wiki</a> or go back to the <a href="/">home page</a>.</p>
</section>
"""
    # 404 is served from any depth, so it uses root-absolute links instead of relative ones.
    page = layout("404.html", "Page not found", body, d).replace('href="static/', 'href="/static/') \
        .replace('src="static/', 'src="/static/').replace('href="mods/', 'href="/mods/') \
        .replace('href="wiki/', 'href="/wiki/').replace('href="roadmap/', 'href="/roadmap/') \
        .replace('href="devlogs/', 'href="/devlogs/').replace('href="support/', 'href="/support/') \
        .replace('href="privacy/', 'href="/privacy/').replace('href="./"', 'href="/"')
    pages.remove("404.html")
    write("404.html", page)


def build_meta_files():
    base = SITE["url"].rstrip("/")
    urls = "".join(f"<url><loc>{e(base + '/' + p.replace('index.html', ''))}</loc></url>" for p in pages)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n'
                         f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")


def main():
    # Empty public/ rather than deleting it, so an open terminal or server inside it doesn't block the build.
    OUT.mkdir(exist_ok=True)
    for child in OUT.iterdir():
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    shutil.copytree(STATIC, OUT / "static")
    if (STATIC / "ads.txt").exists():  # ad networks look for it at the site root
        shutil.copy2(STATIC / "ads.txt", OUT / "ads.txt")
    build_home()
    build_mods_index()
    for m in MODS:
        build_mod(m)
    build_wiki_index()
    for c in WIKI["categories"]:
        build_category(c)
    for x in WIKI["entries"]:
        build_entry(x)
    build_roadmap()
    build_devlogs()
    build_support()
    build_privacy()
    build_404()
    build_meta_files()
    print(f"[build] wrote {len(pages) + 1} pages to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
