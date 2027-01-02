#!/usr/bin/env python3
"""Builds the YeetShot site into ./public. Edit data.json, then run: python3 build.py"""
import base64, datetime, hashlib, json, os, pathlib, re, shutil, html, urllib.request
import docs, gitsite, news

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "public"
shutil.rmtree(OUT / "docs", ignore_errors=True)  # made anew at the end, and not for the website's own search
D = json.loads((ROOT / "data.json").read_text())
REPO = "https://github.com/Yeetbot159/Yeetshot"
RELEASES = REPO + "/releases"


def newest(releases, prefix, file):
    """The newest published release with this tag prefix that holds the file."""
    found = [r for r in releases if r["tag_name"].startswith(prefix) and not r["draft"] and not r["prerelease"]
             and any(a["name"] == file for a in r["assets"])]
    if not found:
        raise LookupError(f"no {prefix} release with {file}")
    return max(found, key=lambda r: r["published_at"])


def github(path, accept="application/vnd.github+json"):
    req = urllib.request.Request("https://api.github.com/repos/Yeetbot159/Yeetshot/" + path, headers={"Accept": accept})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode()


def read_releases():
    if os.environ.get("RELEASES_FILE"):  # a saved answer, to try the site without GitHub
        return json.loads(pathlib.Path(os.environ["RELEASES_FILE"]).read_text())
    found = []
    for n in range(1, 11):
        part = json.loads(github(f"releases?per_page=100&page={n}"))
        found += part
        if len(part) < 100:
            break
    return found


def read_readme():
    """The README's text and the day it last changed."""
    if os.environ.get("README_FILE"):
        return pathlib.Path(os.environ["README_FILE"]).read_text(), D["last_checked"]
    commit = json.loads(github("commits?path=README.md&per_page=1"))[0]
    return github("readme", "application/vnd.github.raw+json"), commit["commit"]["committer"]["date"][:10]


def read_status(readme):
    """The status table, the progress line and the known limits, from the README's "Where it stands"."""
    part = re.search(r"^## Where it stands\n(.*?)(?=^## )", readme, re.S | re.M)[1]
    rows = []
    for item, text in re.findall(r"^\| *(.+?) *\| *(.+?) *\|$", part, re.M)[2:]:
        plain = text.replace("*", "")
        label = "Works, roughly" if plain.startswith("Works, roughly") else "Works" if plain.startswith("Works") else "Open problem" if plain.startswith("Open") else "Reached once" if plain.startswith("Reached once") else "Reached" if plain.startswith("Reached") else "Not known" if plain.startswith("Nobody") else "See details"
        detail = re.sub(r"^(\*\*)?(Works, roughly|Works|Open|Reached once)\b[.:]?(\*\*)?[.:]?\s*", "", text)
        rows.append({"item": item, "label": label, "detail": detail[:1].upper() + detail[1:]})
    journey = []
    for step, word in [("Install", "installing"), ("Build on the console", "building"), ("Title and menus", "title screen"),
                       ("Opening movies", "opening"), ("Kokiri Forest", "kokiri"), ("Great Deku Tree", "deku tree"), ("Hyrule Field", "hyrule field"), ("Hyrule Castle", "hyrule castle"), ("Lost Woods", "lost woods"), ("The whole game", "whole game")]:
        row = next((x for x in rows if word in x["item"].lower()), None)
        if not row and word in ("deku tree", "hyrule field", "hyrule castle", "lost woods"):  # places with a row of their own only while there is something to say
            continue
        if not row:
            raise LookupError(f"the README's status table has no row about: {word}")
        journey.append({"step": step, "state": row["label"], "detail": row["detail"]})
    limits = part.split("**Known limits**")[1].split("\n\nWhat each version")[0]
    return {"status": rows, "journey": journey, "limits": limits}


def section(readme, title):
    """The text under one "## " heading of the README, or nothing when it is not there."""
    m = re.search(r"^## " + re.escape(title) + r"\n(.*?)(?=^## |\Z)", readme, re.S | re.M)
    return m[1] if m else ""


def read_commits():
    """Day, time and title of every commit of the last 14 days, newest first."""
    if os.environ.get("COMMITS_FILE"):
        raw = json.loads(pathlib.Path(os.environ["COMMITS_FILE"]).read_text())
    else:
        raw, since = [], (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=13)).strftime("%Y-%m-%dT00:00:00Z")
        for n in range(1, 21):
            part = json.loads(github(f"commits?since={since}&per_page=100&page={n}"))
            raw += part
            if len(part) < 100:
                break
    return [(c["commit"]["committer"]["date"], c["commit"]["message"].split("\n")[0]) for c in raw]


STABLE = NIGHTLY = None
DOCS = {}
NEWS = False
COMMITS = []
live = []
try:  # GitHub knows the newest of everything; data.json is a sample for when it cannot be read
    live = read_releases()
    STABLE = newest(live, "xbox-v", "Longshot.msix")
    NIGHTLY = next((r for r in live if r["tag_name"] == "xbox-nightly" and not r["draft"]), None)
    D["xbox_stable"] = STABLE["tag_name"][len("xbox-v"):]
    readme, D["last_checked"] = read_readme()
    readme, NEWS = news.add(readme)
    D.update(read_status(readme))
    COMMITS = read_commits()
    DOCS = {docs.README: readme} | {f: pathlib.Path(os.environ["DOCS_DIR"], f).read_text() if os.environ.get("DOCS_DIR") else github("contents/" + f, "application/vnd.github.raw+json") for f in docs.FILES}
    D["launcher"] = section(readme, "The launcher, row by row")
    print("Read from GitHub:", D["xbox_stable"], "and", NIGHTLY and NIGHTLY["name"])
except Exception as e:
    if os.environ.get("CI"):  # never publish the sample, it may be older than the live site
        raise
    print("GitHub could not be read, using data.json:", e)

mark = lambda label: "works" if label.startswith("Works") else "not" if label.startswith("Not") else "open"  # a new word in the README never gets a green tick
OPEN = [j for j in D["journey"] if j["state"] == "Open problem"]
HYRULE = any(j["step"] == "Hyrule Field" and j["state"] != "Open problem" for j in D["journey"])
_places = [("the " if j["step"].startswith(("Great", "Lost")) else "") + j["step"] for j in OPEN]
PLACES = " and ".join([", ".join(_places[:-1])] * (len(_places) > 1) + _places[-1:])
IN_GAME = any(j["step"] == "Kokiri Forest" and j["state"].startswith("Works") for j in D["journey"])
CASTLE = any(j["step"] == "Hyrule Castle" and j["state"] != "Open problem" for j in D["journey"])
DEKU = any(j["step"] == "Great Deku Tree" and j["state"].startswith("Works") for j in D["journey"])
WARNING = f"It can still crash, above all when the memory is full{' and in ' + PLACES if DEKU else ' and around ' + PLACES}." if OPEN else "This is not a finished port."
V = D["xbox_stable"]
_n = re.search(r"\d+(?:\.\d+){2,3}", (NIGHTLY or {}).get("name") or "")
NV = _n.group() if _n else ""
DL = f"{RELEASES}/download/xbox-v{V}/Longshot.msix"
CER = f"{RELEASES}/download/xbox-v{V}/LongshotXbox.cer"
NDL = f"{RELEASES}/download/xbox-nightly/Longshot.msix"
NCER = f"{RELEASES}/download/xbox-nightly/LongshotXbox.cer"
RECOMMEND_NIGHTLY = True  # set to False to recommend stable again, everywhere on both sites
_num = lambda v: [int(x) for x in v.split(".")]
PICK_NIGHTLY = RECOMMEND_NIGHTLY and bool(NV) and _num(NV) > _num(V)  # never an older nightly than the stable release
WHY = "New fixes land in the nightly first, and each console that tries them shows what really works. The more people play it, the sooner the next problem is found."


def pick(base):
    """The advice to take the nightly, while that is the advice."""
    return f"""<div class="pick"><p><strong>Right now, we suggest the nightly.</strong> {WHY}</p>
<p>It is newer and less tried, so it can break in new ways. <a href="{base}nightly/">Get the nightly</a>, then <a href="{base}help/">tell us how it went</a>.</p></div>""" if PICK_NIGHTLY else f"""<div class="pick"><p><strong>Right now, {V} has the newest fixes.</strong> It is newer than the last nightly, so take it.</p>
<p>After that, we suggest each new <a href="{base}nightly/">nightly</a>. {WHY} <a href="{base}help/">Tell us how it went</a>.</p></div>""" if RECOMMEND_NIGHTLY else ""


def asset(release, name):
    return next((a for a in (release or {}).get("assets", []) if a["name"] == name), {})


def when(release):
    """Day the files were made, such as 29 December 2026. A nightly keeps its first published_at, so ask the file."""
    t = asset(release, "Longshot.msix").get("updated_at")
    if not t:
        return ""
    d = datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))
    return f"<time datetime='{t}'>{d.day} {d:%B %Y}</time>"


def inline(t):
    """Escaped text with the few Markdown marks the release notes use."""
    out = []
    for i, part in enumerate(re.split(r"`([^`]+)`", t)):
        part = html.escape(part)
        if i % 2:
            out.append(f"<code>{part}</code>")
            continue
        part = re.sub(r"\[([^\]]+)\]\((https://[^\s)]+)\)", r"<a href='\2'>\1</a>", part)
        out.append(part)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", "".join(out))


def notes(md):
    """Release notes as one fold-out per heading. Everything is escaped, so no HTML gets through."""
    blocks, para = [["", []]], []   # [heading, [html]]
    items = []                      # [level, text] of the list being read

    def flush():
        nonlocal para, items
        if para:
            blocks[-1][1].append(f"<p>{inline(' '.join(para))}</p>")
        if items:
            h, depth = "", -1
            for level, text in items:
                level = min(level, depth + 1)
                h += "<ul><li>" if level > depth else "</li></ul>" * (depth - level) + "</li><li>"
                h, depth = h + inline(text), level
            blocks[-1][1].append(h + "</li></ul>" * (depth + 1))
        para, items = [], []

    for line in md.replace("\r", "").split("\n"):
        line = re.sub(r"^>\s?", "", line)  # a quoted block reads as plain text
        head, item = re.match(r"(#+)\s+(.*)", line), re.match(r"(\s*)(?:[-*]|\d+\.)\s+(.*)", line)
        if head:
            flush()
            if len(head[1]) == 1 and (len(blocks) > 1 or blocks[0][1]):
                break  # older releases carry the notes of every version before them
            if len(head[1]) > 1:
                blocks.append([head[2], []])
        elif item:
            if para:
                flush()
            items.append([len(item[1]) // 2, item[2]])
        elif not line.strip():
            flush()
        elif items:
            items[-1][1] += " " + line.strip()
        else:
            para.append(line.strip())
    flush()
    out = "".join(blocks[0][1])
    for i, (h, body) in enumerate(b for b in blocks[1:]):
        out += f"<details{' open' if i == 0 else ''}><summary>{inline(h)}</summary>{''.join(body)}</details>"
    return out


NOTICE = ("YeetShot is an unofficial fan project, not affiliated with or endorsed by Nintendo or Microsoft. "
          "The Legend of Zelda and Ocarina of Time are trademarks of Nintendo. Xbox is a trademark of Microsoft.")
KOFI = "https://ko-fi.com/yeetbot159"
DISCORD = "https://discord.gg/magicbean"
HEART = "M12 20.500C5 15.500 2.500 12 2.500 8.500a4.800 4.800 0 0 1 9.500-1.500 4.800 4.800 0 0 1 9.500 1.500c0 3.500-2.500 7-9.500 12z"
ONE_LINE = "Ocarina of Time on Xbox Series X|S in Developer Mode, built on your console from your own copy of the game."
META = "Experimental, unofficial port of Ocarina of Time to Xbox Series X|S in Developer Mode. Built on the console from your own copy. No game files included."


def ver(name):
    """Part of the file's address, so browsers fetch it again when it changes."""
    return hashlib.sha256((ROOT / "assets" / name).read_bytes()).hexdigest()[:8]


def count(release):
    return sum(a.get("download_count", 0) for a in (release or {}).get("assets", []) if a["name"].endswith(".msix"))


def stats(text):
    """Marks numbers that change all the time: only_stats.py looks for these marks."""
    return f"<!--stats-->{text}<!--/stats-->" if live else ""


XBOX = [r for r in live if not r["draft"] and "xbox" in r["tag_name"] and any(a["name"].endswith(".msix") for a in r["assets"])]
TOTAL = sum(map(count, XBOX))


def tiles():
    t = [(TOTAL, "downloads in all"), (count(STABLE), f"of stable {V}"), (count(NIGHTLY), "of the newest nightly")]
    return stats("<ul class='tiles'>" + "".join(f"<li><b>{n:,}</b><span>{x}</span></li>" for n, x in t) + "</ul>")


def version(tag):
    """4.0.46 from xbox-v4.0.46, and 4.0.38 from the older v4.0.38.0-xbox-5gb."""
    m = re.search(r"\d+\.\d+\.\d+", tag)
    return m[0] if m else tag


def chart():
    """Downloads of each version, newest first. A real table, so it reads without the bars."""
    done = sorted((r for r in XBOX if r is not NIGHTLY), key=lambda r: r["published_at"], reverse=True)
    rows = [(version(r["tag_name"]), count(r)) for r in done[:12]]
    top = max([n for _, n in rows] + [1])
    body = "".join(f"<tr title='{html.escape(v, True)}: {n:,} downloads'><th scope='row'>{html.escape(v)}</th><td><i style='width:{n / top * 100:.1f}%'></i><span>{n:,}</span></td></tr>" for v, n in rows)
    older = sum(count(r) for r in done[12:])
    more = f"<p class='small'>{len(done) - 12} older releases: {older:,} downloads together.</p>" if len(done) > 12 else ""
    return stats(f"<table class='bars'><caption>Downloads of the newest {len(rows)} releases</caption><thead><tr><th scope='col'>Version</th><th scope='col'>Downloads</th></tr></thead><tbody>{body}</tbody></table>{more}")


def table(head, rows):
    """Table that stacks into labelled blocks on a phone."""
    h = "".join(f"<th scope='col'>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td data-label='{html.escape(l, True)}'>{c}</td>" for l, c in zip(head, r)) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def readme_html(md):
    """Headings, tables and paragraphs of a README section. Links inside the README go to GitHub."""
    out = []
    for block in re.split(r"\n\s*\n", re.sub(r"\]\(#", f"]({REPO}#", md.strip())):
        lines = [x.strip() for x in block.split("\n")]
        if lines[0].startswith("#"):
            out.append(f"<h2>{inline(lines.pop(0).lstrip('# '))}</h2>")
        if lines and lines[0].startswith("|"):
            head, _, *rows = [[inline(c.strip()) for c in x.strip("|").split("|")] for x in lines]
            out.append(table(head, rows))
        elif lines:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "".join(out)


def status_table():
    return table(["On the console", "State"], [[inline(s["item"]), f"<strong class='pill {mark(s['label'])}'>{s['label']}</strong> {inline(s['detail'])}"] for s in D["status"]])


def page(path, title, body, depth, sub=""):
    base = "../" * depth
    if path != "index.html":  # the striped strip behind each page's heading
        body = re.sub(r"\s*<h1>(.*?)</h1>", lambda m: f"<div class='banner'><div><h1>{m[1]}</h1>{f'<p>{sub}</p>' if sub else ''}</div>"
                      f"<img src='{base}assets/logo.webp' alt='' width='619' height='619'></div>", body, count=1)
    nav = "".join(f"<a{' class=wide' if p == 'how-it-works' else ''} href='{base}{p}/'{' aria-current=page' if path.startswith(p) or p == 'releases' and path.startswith(('stable', 'nightly')) else ''}>{n}</a>" for p, n in [("install", "Install"), ("releases", "Downloads"), ("status", "Status"), ("help", "Help"), ("how-it-works", "How it works")])
    ld = ""
    if path == "index.html":
        ld = "<script type='application/ld+json'>" + json.dumps({
            "@context": "https://schema.org", "@type": "SoftwareApplication", "name": "YeetShot",
            "operatingSystem": "Xbox Series X|S (Developer Mode)", "softwareVersion": V,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}) + "</script>"
    canonical = ""
    if D.get("site_url"):
        url = f"{D['site_url']}/{path.replace('index.html', '')}"
        canonical = (f"<link rel='canonical' href='{url}'><meta property='og:url' content='{url}'>"
                     f"<meta property='og:image' content='{D['site_url']}/assets/share.png'><meta name='twitter:card' content='summary_large_image'>")
    if path == "404.html":
        canonical = "<meta name='robots' content='noindex'>"
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{META}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{META}">
<meta name="theme-color" content="#0b140f">
<script>
document.documentElement.dataset.theme = (() => {{ try {{ return localStorage.getItem("yeetshot-theme"); }} catch (e) {{}} }})() || (matchMedia("(prefers-color-scheme:light)").matches ? "light" : "dark");
</script>
<link rel="icon" href="{base}assets/icon.png" type="image/png">
<link rel="apple-touch-icon" href="{base}assets/icon.png">
<link rel="stylesheet" href="{base}assets/site.css?v={ver('site.css')}">
{canonical}{ld}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header><div class="bar"><a class="brand" href="{base or './'}"><img src="{base}assets/logo-small.png" alt="" width="40" height="40">YeetShot</a><nav aria-label="Main">{nav}<a class="wiki" href="{docs.URL}/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6C9 4 6 4 2.5 4.500v14C6 18 9 18 12 20c3-2 6-2 9.500-1.500v-14C18 4 15 4 12 6zM12 6v14"/><path class="leaf" d="M12 6c3-2 6-2 9.500-1.500v14C18 18 15 18 12 20z"/></svg>Wiki</a><a class="wide" href="{REPO}">GitHub</a></nav><div class="tools"><a class="love cup" href="{KOFI}"><img src="{base}assets/kofi.png" alt="Support me on Ko-fi" width="396" height="80"></a><button class="icon finder" type="button" aria-label="Search this site" title="Search (press /)"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="6.5"/><path d="M15 15l6 6"/></svg></button><button class="icon theme" type="button" aria-label="Light mode" aria-pressed="false" title="Light or dark"><svg viewBox="0 0 24 24" aria-hidden="true"><mask id="moon"><path fill="#fff" d="M0 0h24v24H0z"/><circle class="bite" cx="17" cy="7" r="6.5"/></mask><circle class="disc" cx="12" cy="12" r="5" mask="url(#moon)"/><path class="rays" d="M12 1.500v3M12 19.500v3M1.500 12h3M19.500 12h3M4.600 4.600l2.100 2.100M17.300 17.300l2.100 2.100M4.600 19.400l2.100-2.100M17.300 6.700l2.100-2.100"/></svg></button><a class="btn" href="{DL}">Download</a></div></div></header>
<main id="main">
{body}
</main>
<div class="reel" aria-hidden="true"><i></i></div>
<footer>
<p>{NOTICE}</p>
<p>Based on <a href="https://git.magicbean.dev/MagicBeanDev/Longshot">Longshot</a> by the Magic Bean team, itself a fork of <a href="https://github.com/NotRexed/Hookshot">Hookshot</a> by NotRexed. Free software under the GPL-3.0-or-later; one part is noncommercial.</p>
<p class="copy">© 2026 Yeetbot159, for YeetShot's own work and this website. Longshot and Hookshot belong to their authors.</p>
<p><a href="{docs.URL}/">Wiki</a> · <a href="{base}how-it-works/">How it works</a> · <a href="{REPO}">GitHub</a> · <a href="{gitsite.URL}/">Source backup</a> · <a href="{base}launcher/">Launcher</a> · <a href="{base}releases/">Downloads</a> · <a href="{base}stable/">Stable</a> · <a href="{base}nightly/">Nightly</a> · <a href="{base}credits/">Credits and licence</a> · <a href="{base}history/">Version history</a> · <a href="{base}stats/">Stats</a> · <a href="{base}range/">Target practice</a> · <a href="{DISCORD}">Discord: #dev-dx12</a> · <a href="{KOFI}">Support on Ko-fi</a></p>
</footer>
<script src="{base}assets/site.js?v={ver('site.js')}"></script>
</body>
</html>
"""
    if path == "404.html":  # served from any address, so use root-relative links
        doc = re.sub(r'''(?<=[ <])(href|src)=(["'])(?!https?:|#|/)(?:\./)?''', r'\1=\2/', doc)
    f = OUT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(doc)


def channels(base):
    """The two versions side by side."""
    def card(cls, name, version, text, msix, cer, path, date):
        return (f"<section class='chan {cls}'><p class='tag'>{name}</p><p class='ver'>{version or 'Newest test build'}</p>"
                f"<p class='small'>{date or '&nbsp;'}</p><p>{text}</p>"
                f"<p class='actions'><a class='btn' href='{msix}'>Longshot.msix</a> <a class='btn alt' href='{cer}'>Certificate</a></p>"
                f"<p><a href='{base}{path}/'>What is new in {name.lower()}</a></p></section>")
    st = card("st", "Stable", V, "More people have run this one. Take it if you want fewer surprises." if PICK_NIGHTLY else "For most people. The version to start with.", DL, CER, "stable", when(STABLE))
    ni = card("ni", "Nightly", NV, ("Our pick right now. " if PICK_NIGHTLY else "For testers. ") + "It has the newest fixes, and usually nobody has run it on a console yet.", NDL, NCER, "nightly", when(NIGHTLY))
    return pick(base) + "<div class='chans'>" + (ni + st if PICK_NIGHTLY else st + ni) + "</div>"


_files = [f"""<div><strong>{n}</strong><p>{t}</p><p class="actions"><a class="btn{'' if first else ' alt'}" href="{a}">Longshot.msix</a> <a class="btn alt" href="{c}">Certificate</a></p></div>"""
          for n, t, a, c, first in [(f"Stable {V}", "Fewer surprises" if PICK_NIGHTLY else "For most people", DL, CER, not PICK_NIGHTLY),
                                    (f"Nightly {NV}", "Our pick right now" if PICK_NIGHTLY else "For testers", NDL, NCER, PICK_NIGHTLY)]]
INSTALL_FILES = "\n".join(_files[::-1] if PICK_NIGHTLY else _files)
CERT = """<p>The <strong>certificate</strong> (<code>LongshotXbox.cer</code>) says who signed the app. <strong>A console does not need it</strong>: players
installed the app without it. It is there for a Windows PC, or if you are asked for one. Each release has its own, so take the
certificate and the app from the <strong>same</strong> release.</p>"""



# the owner's photos of their TV, cut down to the picture: (file, width, height, what it shows)
PHOTOS = [("hyrule-view", 479, 269, "Looking out over Hyrule Field"),
          ("hyrule-field", 479, 269, "Hyrule Field, towards the mountains"),
          ("kokiri", 1280, 720, "Kokiri Forest. The green squares and glowing shapes are bugs"),
          ("deku-green", 479, 269, "Inside the Great Deku Tree"),
          ("deku-torch", 473, 266, "Carrying a lit stick in the Great Deku Tree"),
          ("deku-hall", 1280, 720, "A blue-lit room, with the fairy near by"),
          ("deku-pit", 1280, 720, "Mist over water. The black silhouette is a bug")]
AT = {"Kokiri Forest": ["kokiri"], "Great Deku Tree": ["deku-green", "deku-torch"], "Hyrule Field": ["hyrule-view", "hyrule-field"]}

def shot(base, name, w, h, text):
    src = f"{base}assets/photos/{name}.jpg"
    return f'<a href="{src}"><img src="{src}" alt="{html.escape(text)}" width="{w}" height="{h}" loading="lazy"></a>'

def pics(base, step):
    """The photos from one stop of the map (inline, as they sit in its paragraph)."""
    row = "".join(shot(base, *p) for name in AT.get(step, []) for p in PHOTOS if p[0] == name)
    return f"<span class='pics'>{row}</span>" if row and base is not None else ""

def trail(base=None):
    """The way through the game as a map: a list on a phone, a winding path where there is room."""
    j = D["journey"]
    n, now = len(j), max([i for i, x in enumerate(j) if x["state"].startswith(("Works", "Reached"))], default=0)  # the furthest anyone got
    at = [(round(60 + i * 880 / (n - 1)), 150 if i % 2 else 60) for i in range(n)]
    way = lambda pts: f"M{pts[0][0]} {pts[0][1]}" + "".join(f"C{(a[0] + b[0]) // 2} {a[1]} {(a[0] + b[0]) // 2} {b[1]} {b[0]} {b[1]}" for a, b in zip(pts, pts[1:]))
    trees = "".join(f"<path d='M{x} {y}l{w} {h}h-{2 * w}z'/>" for x, y, w, h in [((i * 137 + 40) % 1000, 8 + (i * 71) % 190, 9 + i % 4 * 3, 34 + i % 3 * 12) for i in range(26)])
    stops = "".join(f"<li class='{mark(x['state'])}{' now' if i == now else ''}' style='--x:{at[i][0] / 10}%;--y:{at[i][1] / 16}rem'><button type='button' aria-pressed='{str(i == now).lower()}'>"
                    f"<span>{x['step']}</span><b>{x['state']}</b></button><div hidden>{inline(x.get('detail', ''))}{pics(base, x['step'])}</div></li>" for i, x in enumerate(j))
    svg = f"<svg viewBox='0 0 1000 260' preserveAspectRatio='none' aria-hidden='true'><g class='trees'>{trees}</g><path class='rest' d='{way(at[now:]) if now < n - 1 else ''}'/><path class='done' pathLength='1' d='{way(at[:now + 1])}'/></svg>"
    return f"<div class='trail'>{svg}<ol class='journey'>{stops}</ol><div class='mist' aria-hidden='true'></div></div><div class='stop' aria-live='polite'><h3>{j[now]['step']}</h3><p>{inline(j[now].get('detail', ''))}{pics(base, j[now]['step'])}</p></div>"


JOURNEY = trail()
SUPPORT = f"""<section class="call kofi">
<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.500C5 15.500 2.500 12 2.500 8.500a4.800 4.800 0 0 1 9.500-1.500 4.800 4.800 0 0 1 9.500 1.500c0 3.500-2.500 7-9.500 12z"/></svg>
<div><h2>Support YeetShot</h2>
<p>YeetShot is free. If you like the work, you can leave Yeetbot159 a tip. It buys no extra downloads or features.</p></div>
<a class="btn big" href="{KOFI}">Support on Ko-fi</a>
</section>"""
TALK = f"""<section class="call kofi talk">
<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 4h18v12H11l-5 4.500V16H3z"/></svg>
<div><h2>Talk about YeetShot</h2>
<p>The project is talked about in the channel <strong>#dev-dx12</strong> of the Magic Bean Discord, the server of the team behind Longshot. Join it, open that channel, and follow the server's rules. Share no game files there.</p></div>
<a class="btn big" href="{DISCORD}">Join the Discord</a>
</section>"""
SHELF = "<ul class='shelf'>" + "".join(f"<li><a href='{docs.URL}/{p}/'><span>{t}</span></a></li>" for p, t in [
    ("install", "Install guide"), ("launcher", "The launcher"), ("troubleshooting", "Fix a problem"), ("updating", "Updates and saves"),
    ("glossary", "Words explained"), ("how-it-works", "How it works"), ("xbox", "The Xbox side"), ("d3d12", "Direct3D 12")]) + "</ul>"
NEWSBOX = f"""<section class="news"><p class="tag">New</p><h2>{"We met Zelda" if CASTLE else "Out in Hyrule Field" if HYRULE else "Inside the Great Deku Tree" if DEKU else "We are in the game"}</h2>
<p>{"A player on a real Series X cleared the Great Deku Tree, crossed Hyrule Field and met Zelda at Hyrule Castle. The game closed during the talk, with the memory full. " if CASTLE else "A player has made it out of the forest to Hyrule Field on a real Series S. " if HYRULE else ""}{"Players have been inside the Great Deku Tree on a real Series X and a real Series S, and one has finished it." if DEKU else "Players now walk around in Kokiri Forest, explore, and talk to the people there, on a real Series X and a real Series S."}</p>
<p>{f"Not there yet: the game still crashes {'in' if DEKU else 'around'} {PLACES}, and it can close when the memory is full." if OPEN else ""} <a href="status/">What works, place by place</a></p></section>""" if IN_GAME else ""
home = f"""
<section class="hero">
<div class="lights" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>
<div class="hero-text">
<p class="tag">Test build {V} · free and open source</p>
<h1>YeetShot</h1>
<p class="lead">{ONE_LINE}</p>
<p class="actions"><a class="btn big" href="{NDL if PICK_NIGHTLY else DL}">{"Download the nightly" if PICK_NIGHTLY else "Download for Xbox"}</a> <a class="btn alt big" href="install/">Read the install guide</a></p>
<p class="notice"><strong>Test build.</strong> {WARNING} <a href="status/">See what works</a></p>
</div>
<div class="hero-art">
<div class="shot" aria-hidden="true"><div class="float">
<svg class="chain" viewBox="0 0 619 619"><path d="M128 492L-900 1520"/><path d="M128 492L-900 1520"/></svg>
<img src="assets/logo.webp" alt="" width="619" height="619" fetchpriority="high">
</div></div>
<a class="peek" href="photos/"><img src="assets/photos/hyrule-view.jpg" alt="Photo of a TV: looking out over Hyrule Field on an Xbox Series S" width="479" height="269"><span>Hyrule Field on a real Series S. See the photos</span></a>
</div>
</section>

{NEWSBOX}
<h2>How far it gets today</h2>
{trail('')}
<p>Press a stop to read about it. <a href="status/">Read the full status</a></p>

<h2>How it goes</h2>
<ol class="steps"><li><h3>Install the app</h3><p>On your console in Developer Mode, from a phone or PC.</p></li><li><h3>Add your own game files</h3><p>On a USB drive that you plug into the console.</p></li><li><h3>Build and play</h3><p>Right on the console. The first build takes 20 minutes to 2 hours.</p></li></ol>

<h2>Pick your version</h2>
{channels("")}
<p class="small">The file is called <code>Longshot.msix</code>, and that is the right one: YeetShot is a fork of Longshot and kept the file name. A console needs only that file, not the certificate.</p>

{tiles()}
<p><a href="stats/">More stats: commits today, downloads per version</a></p>

<h2>What you need</h2>
<ul class="need">
<li><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="2" width="10" height="20" rx="1.5"/><path d="M10 6h4"/></svg><span>An Xbox Series X or S in <strong>Developer Mode</strong></span></li>
<li><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="9" width="10" height="13" rx="2"/><path d="M9 9V2h6v7M11 5h2"/></svg><span>A USB drive formatted as <strong>NTFS</strong></span></li>
<li><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="2" width="14" height="20" rx="2"/><path d="M9 2v4h6V2M9 17h6"/></svg><span><strong>Your own copy</strong> of the game</span></li>
<li><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/></svg><span>A phone or PC on the <strong>same network</strong></span></li>
</ul>

<h2>What the app does</h2>
<div class="cards">
<section><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4l6 6-3 3-6-6zM12.500 8.500L3 18l3 3 9.500-9.500"/></svg><h3>Builds on the console</h3><p>The app compiles the game from your files. No PC build is needed.</p></section>
<section><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10"/></svg><h3>Native Direct3D 12</h3><p>The game's drawing is translated to the console's own graphics system. It is not an emulator running the original machine code.</p></section>
<section><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9h5V4M20 9h-5V4M4 15h5v5M20 15h-5v5"/></svg><h3>Made to fit 5 GB</h3><p><em>Optimise ROMFS</em> makes a smaller copy of your game files and never changes the original.</p></section>
<section><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3h13l4 4v14H4zM8 3v6h8V3M8 21v-7h9v7"/></svg><h3>Looks after your saves</h3><p>Saves are copied to your USB drive when they change, and the newest 15 copies are kept.</p></section>
<section><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9.500"/><path d="M2.500 12h19M12 2.500c-6 6-6 13 0 19 6-6 6-13 0-19"/></svg><h3>16 languages</h3><p>Choose the language of the game's text in the launcher.</p></section>
<section><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7h10c4 0 5 4 5 8 0 4-3 4-5 1H7c-2 3-5 3-5-1 0-4 1-8 5-8zM8 10v4M6 12h4M16 11v.01M18 13v.01"/></svg><h3>Settings from the sofa</h3><p>Everything in the launcher works with the controller.</p></section>
</div>

<h2>The wiki</h2>
<p>Every detail in one place, and it follows the project by itself. Take a book from the shelf.</p>
{SHELF}
<p class="actions"><a class="btn wiki" href="{docs.URL}/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6C9 4 6 4 2.5 4.500v14C6 18 9 18 12 20c3-2 6-2 9.500-1.500v-14C18 4 15 4 12 6zM12 6v14"/><path class="leaf" d="M12 6c3-2 6-2 9.500-1.500v14C18 18 15 18 12 20z"/></svg>Open the wiki</a></p>

<section class="call">
<h2>Got a Dev Mode console? Help out</h2>
<p>Reports from real consoles are what this project needs most, also when something works. Tell us your console, the YeetShot version, how far you got, and add the logs.</p>
<p class="actions"><a class="btn" href="nightly/">Try the nightly build</a> <a class="btn alt" href="{REPO}/issues">Report a problem</a> <a href="{REPO}">Contribute on GitHub</a></p>
</section>

{TALK}
{SUPPORT}
"""
page("index.html", "YeetShot: Ocarina of Time on Xbox Series X|S (Developer Mode)", home, 0)

def step(n, title, body):
    return (f"<section class='step' id='step-{n}'><h2><span class='num'>{n}</span>{title}</h2>{body}"
            f"<p class='done' hidden><label><input type='checkbox' data-step='{n}'> Done with step {n}</label></p></section>")


install = f"""
<h1>Install guide</h1>
<p class="notice">This is a test build, not a finished port. <a href="../status/">Read where it stands</a> before you spend an evening on it.</p>
<h2>What you need</h2>
<ul>
<li>An <strong>Xbox Series X or Series S in Developer Mode</strong>, set up with Microsoft's "Dev Mode Activation" app. Xbox One is not supported.</li>
<li>A phone or PC on the same network as the console.</li>
<li>The <code>romfs</code> and <code>exefs</code> folders from <strong>your own copy of the game</strong>: program <code>0400486024DEC000</code>, update <code>v131072</code>, build <code>e0f3ccfa</code>. Another version will not build.</li>
<li>A <strong>USB drive formatted as NTFS</strong> holding those folders. A first build needs about 4.6 GB free, a later one about 3.6 GB. Optimise ROMFS makes a second copy of <code>romfs</code>, so allow for that folder's size too.</li>
</ul>
<nav class="toc" aria-label="Steps"><a href="#step-1">1 Install</a><a href="#step-2">2 Game files</a><a href="#step-3">3 Optimise</a><a href="#step-4">4 Build</a><a href="#step-5">5 Play</a></nav>
""" + step(1, "Install the app", f"""
{pick("../")}
<div class="files">
{INSTALL_FILES}
</div>
<p class="small">Longshot.msix is YeetShot's file: it kept Longshot's file name. {f"About {asset(STABLE, 'Longshot.msix')['size'] / 1e6:.0f} MB." if asset(STABLE, 'Longshot.msix').get('size') else ""}</p>
<ol>
<li>In <strong>Dev Home</strong> on the console, turn on <strong>Remote Access</strong>. It shows an address such as <code>https://&lt;console ip&gt;:11443</code>.</li>
<li>Open that address in the browser of your phone or PC. The browser warns about the certificate, which is the console's own.</li>
<li>Choose <strong>Add</strong>, pick <code>Longshot.msix</code>, and install it. Nothing else has to be added.</li>
<li>In Dev Home select <strong>YeetShot</strong>, press <strong>View</strong>, choose <strong>View details</strong>, and set <strong>App type</strong> to <strong>Game</strong>.</li>
</ol>
<div class="warn" role="note"><h3>Do not skip this: set App type to Game</h3><p>As an "App" YeetShot gets about 1 GB of memory, and the build and the game stop without a clear reason. As a "Game" it gets about 5 GB. From 4.0.46 on, the launcher tells you when it is set wrong.</p></div>
<details><summary>Do I need the certificate?</summary>{CERT}</details>
""") + step(2, "Put your game files on the drive", """
<pre class="tree"><b>USB drive</b>
└─ <b>Longshot</b>
   └─ <b>game</b>
      ├─ <b>romfs</b>   <i>the whole folder</i>
      └─ <b>exefs</b>   <i>must hold the file "main"</i></pre>
<p>Plug the drive in and start YeetShot. The <strong>ROMFS folder</strong> and <strong>ExeFS folder</strong> rows show what it found. "Incomplete" means a file is missing, and the row says which.</p>
""") + step(3, "Optimise ROMFS (recommended)", """
<p>Press <kbd>A</kbd> on <strong>Optimise ROMFS</strong>. It makes a smaller copy with smaller textures and simpler models, and selects it. The picture is softer: that is the price of fitting in 5 GB. Your original folder is not changed.</p>
""") + step(4, "Build", """
<p>Press <kbd>A</kbd> on <strong>Build</strong>. The first build takes 20 minutes to 2 hours. Bored? <a href="../range/">Try target practice</a>.</p>
<ul><li><strong>Keep YeetShot on the screen.</strong> The console pauses the build when you leave the app.</li><li>To stop it, press <kbd>A</kbd> on Build twice. What is compiled is kept, and the next Build goes on from there.</li></ul>
""") + step(5, "Play", """
<p>Press <kbd>A</kbd> on <strong>Play</strong>. The first start can take several minutes with sound and no picture. In the game, press <kbd>View</kbd> and <kbd>Menu</kbd> together for the game's own menu.</p>
<p>From 4.1.0 on, you can press <kbd>A</kbd> on <strong>Precompile</strong> first. It makes the game's shaders before you play, which should mean fewer stops. It can take an hour or more, and up to about 3 GB of the console's own storage. Press <kbd>A</kbd> twice to stop: it goes on from there the next time.</p>
""") + """
<h2>Updating</h2>
<ol><li>Install the newer <code>Longshot.msix</code> over the old one, the same way.</li><li>Open the app and press <strong>Update</strong> on the Play tab. Only what changed is compiled.</li></ol>
<div class="warn" role="note"><p><strong>Do not uninstall YeetShot to update it.</strong> That deletes its settings and saves, and your built game if Build storage is Internal.</p></div>
<p>From 4.0.46 on, the launcher says when a newer version is out and shows a code to scan with a phone. It cannot install the update by itself.</p>
<h2>Saves</h2>
<p>Saves are in the app's own storage. From 4.0.46 on they are copied to <code>Longshot\\save-backups</code> on the USB drive when the launcher starts and when you press Play, if they have changed. The newest 15 copies stay. If the app has no saves, as after an uninstall, it puts the newest copy back.</p>
<p>Something wrong? Go to <a href="../help/">Help</a>. Want every detail? Read <a href="https://docs.yeetshot.com/">the wiki</a>.</p>
<script>
(function(){var k='yeetshot-steps',on=[],b=[].slice.call(document.querySelectorAll('[data-step]')),t=document.querySelectorAll('.toc a');
try{on=JSON.parse(localStorage.getItem(k))||[]}catch(e){}
function draw(){b.forEach(function(x,i){t[i].classList.toggle('ok',x.checked);x.closest('.step').classList.toggle('ok',x.checked)})}
b.forEach(function(x){x.closest('.done').hidden=false;x.checked=on.indexOf(x.dataset.step)>-1;x.addEventListener('change',function(){draw();
try{localStorage.setItem(k,JSON.stringify(b.filter(function(y){return y.checked}).map(function(y){return y.dataset.step})))}catch(e){}})});draw()})();
</script>
"""
page("install/index.html", "Install YeetShot", install, 1, "Five steps, from the download to the title screen. Easy to follow on a phone beside the TV.")

status = f"""
<h1>Where it stands</h1>
<p class="notice">This is a test build, not a finished port.</p>
<p>This page follows "Where it stands" in <a href="{REPO}#where-it-stands">the project's README</a>, last changed <time datetime="{D['last_checked']}">{D['last_checked']}</time>{f", with players' newest reports up to {news.SINCE}" if NEWS else ""}.</p>
{trail('../')}
<h2>In detail</h2>
{status_table()}
<p>Frame rates in a menu or a movie say nothing about the rest of the game.</p>
{f"<h2>Open problems</h2><ul>" + "".join(f"<li><strong>{x['step']}:</strong> {inline(x['detail'])}</li>" for x in OPEN) + "</ul><p>Got further, or stopped somewhere else? <a href='../help/'>Tell us</a>, with the logs.</p>" if OPEN else ""}
<h2>Known limits</h2>
{notes(D["limits"])}
<p>Xbox One is not supported, and the app does not run on a console in Retail mode.</p>
"""
page("status/index.html", "YeetShot status: what works", status, 1, "What players have reported from real consoles, and what is still open.")

problems = [
    ("The build or game stops for no reason, and the launcher shows about 1 GB", "Set <strong>App type</strong> to <strong>Game</strong> in Dev Home."),
    ('The folder rows say "Not selected"', "Check the folder layout, then press A on <strong>ROMFS folder</strong>."),
    ('"Incomplete" beside a folder', "Copy the folder again. The row says what is missing."),
    ("The build has not moved for hours", "You probably left the app, and the console paused it. Keep it on the screen, and press Build again if it closed."),
    ("The build failed", "Press Build again: what is compiled is kept. If it fails at the same place, report it with <code>build.log</code>."),
    ("Sound but no picture", "On a first start, wait a few minutes. If it stays, leave it running for another minute before you close it, so the log says how far it got."),
    ("The game crashes in the Lost Woods, or while the Great Deku Tree loads", "Known, and being worked on. Save before you go there, and press Precompile each time you open YeetShot. Use the optimised files and the default Graphics tab, and try the newest <a href='../nightly/'>nightly</a>. If it still stops, send the logs and the crash report."),
    ("The game slows down to almost nothing", "Mostly a sign that the memory is full. The newest version handles that better, so update first. Precompile before you play, and use the optimised files."),
    ("The picture goes black or stands still, and the sound goes on", "Wait about 90 seconds before you close the app, so the log can say what it waited for. Then start it again and load the same place, up to four times: each start leaves out what the graphics driver stopped in. Then send the logs."),
    ('"Graphics device lost"', "The console's graphics driver stopped. Close the app and start it again. The next start can leave out what it stopped in, so something may be missing from the picture. Please send the logs."),
    ("The controller does nothing in the game", "The game was built by a version before 4.0.40. Press Build again."),
]
faq = [
    ("Is it an emulator?", "No. The game's code is translated ahead of time and compiled into a native program. Parts of the shader translation come from emulator projects."),
    ("Does it work on a normal Xbox?", "No. It needs Developer Mode."),
    ("Does it work on Xbox One?", "No."),
    ("Is the game included?", "No. You need your own copy."),
    ("Where do I get the game files?", "From your own copy. The project does not provide them or say where to find them."),
    ("Is it finished?", "No. See the <a href='../status/'>status page</a>."),
    ("Why is the file called Longshot.msix?", "YeetShot is a fork of Longshot and kept the file name."),
    ("Stable or nightly?", f"The <a href='../nightly/'>nightly</a>, right now. {WHY} Want fewer surprises? Take <a href='../stable/'>stable</a>." if PICK_NIGHTLY else "<a href='../stable/'>Stable</a> for most people. The <a href='../nightly/'>nightly</a> has the newest fixes, and testers are asked to try it."),
    ("Do I need the certificate?", "Not on a console. LongshotXbox.cer is for a Windows PC. If you use it, take it from the same release as the app."),
    ("Can I uninstall it to update?", "No: install the new version over the old one."),
    ("Does it send anything about me?", "When the launcher looks for an update it asks GitHub for the newest release, and sends nothing about you or your game."),
]
items = "".join(f"<details class='q'><summary>{q}</summary><p>{a}</p></details>" for q, a in problems)
faqs = "".join(f"<details class='q'><summary>{q}</summary><p>{a}</p></details>" for q, a in faq)
helpb = f"""
<h1>Help</h1>
<div class="warn" role="note"><p><strong>Never run a command that somebody posts in an issue as a "fix".</strong> One such command, posted there, was malware.</p></div>
<p id="searchbox" hidden><label for="s">Search problems and questions</label><input id="s" type="search"></p>
<h2>Problems</h2>
{items}
<h2>Questions</h2>
{faqs}
<p id="none" hidden role="status">Nothing matches. Try other words, or report it.</p>
<h2>How to report</h2>
<p>Say which console (Series S or X), the YeetShot version and what you did. Attach these files from the <code>Longshot</code> folder of the USB drive (with Build storage on Internal, the game's log is in the app's own storage instead):</p>
<ul><li><code>launcher.log</code></li><li><code>longshot_log.txt</code> and <code>longshot_log_previous.txt</code></li><li><code>build.log</code>, for a build problem</li></ul>
<p>They hold no game files. They do name folders on your drive, so look through them first. <strong>Never attach game files or the built game.</strong></p>
<p><a class="btn" href="{REPO}/issues">Report a problem</a></p>
{TALK}
<script>
(function(){{var box=document.getElementById('searchbox'),s=document.getElementById('s'),q=[].slice.call(document.querySelectorAll('.q'));box.hidden=false;
s.addEventListener('input',function(){{var t=s.value.trim().toLowerCase(),n=0;q.forEach(function(e){{var m=e.textContent.toLowerCase().indexOf(t)>-1;e.hidden=!m;e.open=!!t&&m;n+=m}});document.getElementById('none').hidden=n>0}})}})();
</script>
"""
page("help/index.html", "YeetShot help and troubleshooting", helpb, 1, "Find your problem, or learn what to send.")

launcher = f"""
<h1>Launcher</h1>
{readme_html(D["launcher"]) if D.get("launcher") else f"<p><a href='{REPO}#the-launcher-row-by-row'>Read about every row in the README</a></p>"}
<p class="small">This page follows <a href="{REPO}#the-launcher-row-by-row">the project's README</a>. The frame rate cap is a limit, not a promise.</p>
<h2>Languages</h2>
<p>English (US, UK), French (France, Canada), German, Italian, Spanish (Spain, Latin America), Portuguese (Brazil), Dutch, Polish, Russian, Japanese, Korean, Chinese (Simplified, Traditional).</p>
"""
page("launcher/index.html", "YeetShot launcher reference", launcher, 1, "Every row of the launcher, and what it does.")

how = """
<h1>How it works</h1>
<ol class="flow"><li><b>Your game files</b><span>romfs + exefs, on your drive</span></li><li><b>longshot-builder</b><span>ARM code to C, C to x86-64</span></li><li><b>longshot_game.dll</b><span>stays on your drive</span></li><li><b>The YeetShot app</b><span>files, sound, controller, memory, and Direct3D 12 for the picture</span></li></ol>
<ol>
<li><strong>The app holds no game.</strong> It carries the launcher, the renderer, and the tools that build the game.</li>
<li><strong>The builder</strong> translates the game's ARM code to C and compiles it for the console's processor. The result stays on your drive.</li>
<li><strong>The loader</strong> brings that file into the app, since Windows does not load a program library from a USB drive into a store-style app.</li>
<li><strong>The host</strong> stands in for the original console's system: files, saves, sound, controllers, threads and memory.</li>
<li><strong>The renderer</strong> replays the game's drawing on Direct3D 12, and translates the game's shaders on the console.</li>
</ol>
<h2>Why it is hard</h2>
<ul><li>5 GB for everything, on a game made for more.</li><li>The console's Direct3D 12 for apps is narrower than a PC's. It has no mesh shaders, which the game uses, so that work runs as compute shaders.</li><li>Some translated shaders are so large that the console's graphics driver stops or takes a minute on them. Much recent work is about making them smaller.</li></ul>
<p><a href='https://docs.yeetshot.com/'>Read more in the wiki</a>, also for developers.</p>
<h2>Where things are in the repository</h2>
""" + table(["Folder", "What it is"], [[f"<code>{a}</code>", b] for a, b in [("xbox/app", "The launcher"), ("xbox/loader", "Loads the built game into the app"), ("host, host/uwp", "The original console's system calls, and their Xbox side"), ("gpu/d3d12, gpu/vk", "The Direct3D 12 and Vulkan renderers"), ("builder", "longshot-builder, in Rust"), ("game", "The game's Rust side and its mods"), ("docs", "For players, mod makers and developers"), ("tests", "Checks that need no game files")]]) + f'<p><a href="{REPO}">Code and contributing on GitHub</a></p>'
page("how-it-works/index.html", "How YeetShot works", how, 1, "From your own game files to a native Xbox program, on the console itself.")

releases = f"""
<h1>Downloads</h1>
<p>Not sure? Take {"the <strong>nightly</strong>" if PICK_NIGHTLY else "<strong>stable</strong>"}. All files come straight from the project's GitHub releases.</p>
{channels("../")}
<h2>Which file do I need?</h2>
{table(["File", "What it is for"], [["<code>Longshot.msix</code>", "The YeetShot app. This is all a console needs. It kept Longshot's file name."], ["<code>LongshotXbox.cer</code>", "The app's certificate, for a Windows PC. A console does not need it."], ["<code>SHA256SUMS</code>", "To check that a download arrived whole."]])}
<p><a class="btn alt" href="../install/">Read the install guide</a></p>
<h2>Download stats</h2>
{tiles()}
{chart()}
<p class="small">Counted by GitHub, for the Xbox app only. A download is not a player: updates and repeat downloads count too. The nightly's count starts again with each new nightly, so the total leaves out the nightlies before this one.</p>
<p><a href="{RELEASES}">All releases on GitHub</a>, older ones too. Or see <a href="../history/">the version history</a>.</p>
{SUPPORT}
"""
page("releases/index.html", "Download YeetShot: stable and nightly", releases, 1, "Two versions: the newest fixes, or fewer surprises." if PICK_NIGHTLY else "Two versions: one to use, one to test.")


def release_page(release, name, version, tag, msix, cer, intro):
    rows = []
    for file, link, what in [("Longshot.msix", msix, "The app, all a console needs"), ("LongshotXbox.cer", cer, "The certificate, for a Windows PC")]:
        a = asset(release, file)
        size = a.get("size", 0)
        size = f"{size / 1e6:.0f} MB" if size > 1e6 else f"{size} bytes" if size else "See GitHub"
        digest = (a.get("digest") or "").removeprefix("sha256:")
        rows.append([f"<a href='{link}'>{file}</a>", what, size, f"<code class='hash'>{digest}</code>" if digest else f"<a href='{RELEASES}/download/{tag}/SHA256SUMS'>SHA256SUMS</a>"])
    date = when(release)
    body = (release or {}).get("body") or ""
    return f"""
<h1>{name} {version}</h1>
{intro}
<p class="actions"><a class="btn big" href="{msix}">Download Longshot.msix</a> <a class="btn alt big" href="{cer}">Download the certificate</a></p>
<p class="small">{f"Files from {date}. " if date else ""}{stats(f"Downloaded {count(release):,} times. ")}<a href="{RELEASES}/tag/{tag}">See it on GitHub</a></p>
<h2>Install or update</h2>
<p>Add <code>Longshot.msix</code> in the console's Device Portal, over the version you have. <a href="../install/">The install guide</a> shows each step. <strong>Do not uninstall YeetShot first</strong>: that deletes its settings and saves.</p>
<h2>Files</h2>
{table(["File", "What it is", "Size", "SHA-256"], rows)}
{CERT}
<details><summary>Check a download on Windows</summary><p>Run this in the folder of the file. It should print the same SHA-256 as above:</p><pre>Get-FileHash .\\Longshot.msix -Algorithm SHA256</pre></details>
<h2>What is new</h2>
<div class="relnotes">{notes(body) if body else f"<p><a href='{RELEASES}/tag/{tag}'>Read the release notes on GitHub</a></p>"}</div>
"""


page("stable/index.html", f"YeetShot stable {V} for Xbox", release_page(STABLE, "Stable", V, f"xbox-v{V}", DL, CER,
     f'<p class="notice">Still a test build. {WARNING} <a href="../status/">See what works</a></p>' + pick("../")), 1, "The version with fewer surprises." if PICK_NIGHTLY else "The version for most people.")
page("nightly/index.html", "YeetShot nightly for Xbox", release_page(NIGHTLY, "Nightly", NV, "xbox-nightly", NDL, NCER,
     f"""<p class="notice"><strong>{"Our pick right now." if PICK_NIGHTLY else "For testers."}</strong> {WHY if PICK_NIGHTLY else ""} It passed the automatic checks, and usually nobody has run it on a console yet. Want the safer choice? Take <a href="../stable/">stable</a>.</p>
<p>{f"Right now the project needs to know one thing most: what happens around {PLACES}?" if OPEN else "Does it work for you?"} <a href="{REPO}/issues">Tell us either way</a>, with your console, the version{f" ({NV})" if NV else ""} and the logs. <a href="../help/">Which logs?</a></p>"""), 1, "The newest fixes, built automatically when the code changes.")

credits = [("NotRexed", "Hookshot, where all of this began, and the a64-kit tools"), ("The Longshot contributors (Magic Bean team)", "the recompiler, the Vulkan renderer, the mods and the in-game menu"),
           ("nyannoying", "the first Direct3D 12 renderer, written for Longshot"), ("Eden and Eglantine", "the shader recompiler"), ("suyu", "graphics decoders and the AArch64 translator"),
           ("EvilBoyce / evilmfkr", "the forest's foliage, light, water and fog"), ("Mesa", "<code>spirv_to_dxil</code>, which makes the console's shaders"), ("NuxsGit", "HookyMod, used by the ROMFS optimiser"),
           ("mstorsjo", "llvm-mingw, the compiler in the app"), ("The Xbox Emulation Hub", "the Developer Mode package arrangement")]
cl = "".join(f"<li><strong>{a}</strong>: {b}</li>" for a, b in credits)
cred = f"""
<h1>Credits and licence</h1>
<p>YeetShot is free software under the <strong>GNU General Public License, version 3 or later</strong>.</p>
<pre>Hookshot: Copyright (C) 2026 NotRexed and the Hookshot contributors
Longshot: Copyright (C) 2026 the Longshot contributors
YeetShot: Copyright (C) 2026 the YeetShot contributors</pre>
<p>The hookshot logo is Longshot's artwork, by the Longshot project.</p>
<p><strong>One part is not under the GPL.</strong> The HookyMod files used by the ROMFS optimiser are under the HookyMod Noncommercial License 1.0, included with the author's permission.</p>
<h2>Main credits</h2>
<ul>{cl}<li>Microsoft DirectX-Headers, SDL, Opus, zstd, zbic, seedds/nxnative, zortos293/Lichii, the EPD Wiki, sostenesfreitas/ocarina-recomp, MythosOfs/Orchid</li><li>Everyone who sent fixes, and every player who sent logs</li></ul>
<p>The complete list is in <a href="{REPO}#credits">the README's Credits</a>.</p>
<h2>Privacy</h2>
<p>This site uses no cookies, analytics or contact form. The ticks you set in the install guide, your best score in target practice, light or dark mode, and the wiki pages you have read stay in your own browser. The <a href="../stats/">stats page</a> asks GitHub for the newest commits, so GitHub sees that visit. The web host may keep ordinary server logs.</p>
<h2>Trademarks</h2>
<p>{NOTICE}</p>
"""
page("credits/index.html", "YeetShot credits and licence", cred, 1, "The people and projects behind it.")

page("photos/index.html", "Photos of YeetShot on an Xbox Series S", '<h1>Photos</h1><p>Photos of a TV, with the game running on a real Xbox Series S. '
     'It is still early: wrong colours, missing textures and crashes are being worked on.</p><div class="shots">'
     + "".join(f"<figure>{shot('../', *p)}<figcaption>{html.escape(p[3])}</figcaption></figure>" for p in PHOTOS)
     + "</div><p><a href='../status/'>See how far it gets</a></p>", 1, "The game, running on a real console.")
page("404.html", "Page not found: YeetShot", "<h1>Page not found</h1><p>The hook missed. Try the <a href='install/'>install guide</a> or <a href='help/'>help</a>, or practise your aim: <a href='range/'>target practice</a>.</p>", 0)

page("range/index.html", "Target practice - YeetShot", f"""
<h1>Target practice</h1>
<p>Hook as many targets as you can in 30 seconds. Gold gives 3 points, green gives 3 more seconds, and hits in a row multiply, up to 5 times.</p>
<div class="range"><canvas id="range" tabindex="0" aria-label="Target practice game. Left and right arrows aim, space fires."></canvas><button id="go" class="btn big" type="button" hidden>Start</button></div>
<p id="score" role="status"></p>
<p><button id="sound" class="mini" type="button" aria-pressed="false">Sound: off</button></p>
<p class="small">Mouse or touch: point and press. Keyboard: arrow keys aim, space fires. This is a little game of this website. It is not part of YeetShot and has nothing from the real game in it.</p>
<script src="../assets/range.js?v={ver('range.js')}"></script>
""", 1, "A break while your game builds.")


def history():
    """Every stable release, newest first, made from the releases themselves."""
    def row(r):
        day = datetime.date.fromisoformat(r["published_at"][:10])
        heads = re.findall(r"<summary>(.*?)</summary>", notes(r["body"] or ""))
        more = f" and {len(heads) - 4} more" if len(heads) > 4 else ""
        return (f"<li><time datetime='{day}'>{day.day} {day:%B %Y}</time><h3>{html.escape(version(r['tag_name']))}</h3>"
                + (f"<p>{' · '.join(re.sub('<[^>]*>', '', h) for h in heads[:4])}{more}</p>" if heads else "")
                + f"<p class='small'>{stats(f'{count(r):,} download{'s' * (count(r) != 1)} · ')}<a href='{html.escape(r['html_url'], True)}'>On GitHub</a></p></li>")
    done = sorted((r for r in XBOX if r is not NIGHTLY), key=lambda r: r["published_at"], reverse=True)
    if not done:
        return f"<p>See <a href='{RELEASES}'>the releases on GitHub</a>.</p>"
    old = f"<details><summary>{len(done) - 12} older releases</summary><ol class='tl'>{''.join(map(row, done[12:]))}</ol></details>" if len(done) > 12 else ""
    return f"<ol class='tl'>{''.join(map(row, done[:12]))}</ol>{old}"


def commit_chart():
    today = datetime.datetime.now(datetime.timezone.utc).date()
    days = [today - datetime.timedelta(days=n) for n in range(14)]
    n = {d: sum(c[0][:10] == str(d) for c in COMMITS) for d in days}
    top = max(list(n.values()) + [1])
    return ("<table class='bars'><caption>Commits per day, last 14 days (UTC)</caption><thead><tr><th scope='col'>Day</th><th scope='col'>Commits</th></tr></thead><tbody>"
            + "".join(f"<tr><th scope='row'>{d:%a} {d.day} {d:%b}</th><td><i style='width:{n[d] / top * 100:.1f}%'></i><span>{n[d]}</span></td></tr>" for d in days) + "</tbody></table>")


stat = f"""
<h1>Stats</h1>
<h2>Work on YeetShot</h2>
<ul class="tiles" id="work" data-week="{len([c for c in COMMITS if c[0][:10] > str((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=7)).date())])}">
<li hidden><b id="today">0</b><span>commits today</span></li><li><b>{len([c for c in COMMITS if c[0][:10] > str((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=7)).date())])}</b><span>commits in 7 days</span></li><li><b>{len([x for x in XBOX if x is not NIGHTLY])}</b><span>Xbox releases so far</span></li></ul>
<p id="newest" hidden></p>
{commit_chart() if COMMITS else ""}
<p class="small">"Today" is counted from midnight on your clock and read from GitHub when you open this page. The other numbers come from the site's last update. Commits cover the whole YeetShot repository. <a href="{REPO}/commits">See them on GitHub</a></p>
<h2>Downloads</h2>
{tiles()}
{chart()}
<p class="small">Counted by GitHub, for the Xbox app only. Updates and repeat downloads count too.</p>
"""
page("stats/index.html", "Stats: YeetShot", stat, 1, "Commits and downloads, straight from GitHub.")
page("history/index.html", "Version history: YeetShot", f"<h1>Version history</h1><p>Every release of the Xbox app, and what it was about. New here? <a href='../stable/'>Get {V}</a>.</p>{history()}", 1, "How YeetShot got here.")

page("git/index.html", "YeetShot source backup", gitsite.BODY, 1, "The whole repository, kept a second time.")

# what the quick search looks through: the headings of every page
index = []
for f in sorted(OUT.glob("**/index.html")):
    doc, where = f.read_text(), str(f.parent.relative_to(OUT)).replace(".", "")
    main, plain = doc[doc.index("<main"):doc.index("</main>")], lambda h: html.unescape(re.sub("<[^>]*>", "", h)).strip()
    name = plain(re.search(r"<h1>(.*?)</h1>", main)[1])
    index.append([name, where and where + "/", ""])
    if where != "history":
        index += [[plain(re.sub(r"<span class='num'>.*?</span>", "", h)), where and where + "/", name] for h in re.findall(r"<(?:h2|h3|summary)[^>]*>(.*?)</(?:h2|h3|summary)>", main)]
SEARCH = json.dumps(index, ensure_ascii=False)

(OUT / "assets").mkdir(parents=True, exist_ok=True)
shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
(OUT / "assets/search.json").write_text(SEARCH)
robots = "User-agent: *\nAllow: /\n"
if D.get("site_url"):
    urls = "".join(f"<url><loc>{D['site_url']}/{p}</loc></url>" for p in ["", "install/", "status/", "help/", "launcher/", "how-it-works/", "releases/", "stable/", "nightly/", "credits/", "history/", "stats/", "range/", "photos/"])
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    robots += f"Sitemap: {D['site_url']}/sitemap.xml\n"
(OUT / "robots.txt").write_text(robots)
(OUT / ".htaccess").write_text("ErrorDocument 404 /404.html\nRedirectMatch 404 /\\.git\n" + gitsite.HTACCESS)
(OUT / ".well-known").mkdir(exist_ok=True)  # shows Discord that this website is ours; public on purpose
(OUT / ".well-known/discord").write_text("dh=f7af67ad9a7cf811f204a53c5e4cb9b726b8fa63")
if DOCS:
    docs.build(OUT / "docs", ROOT / "assets", DOCS, REPO, NOTICE, ver, {"status": JOURNEY, "install": pick(D["site_url"] + "/")}, f"{WARNING} You need your own copy of the game.", NEWS and news.SINCE)
gitsite.build(OUT / "git", ROOT)

# What a browser may do with the pages: run only our own scripts (each inline one by its fingerprint), and never show them inside another site
inline = {base64.b64encode(hashlib.sha256(m.encode()).digest()).decode() for f in OUT.rglob("*.html") for m in re.findall(r"<script>(.*?)</script>", f.read_text(), re.S)}
POLICY = "; ".join(["default-src 'self'", "script-src 'self' " + " ".join(f"'sha256-{h}'" for h in sorted(inline)), "style-src 'self' 'unsafe-inline'", "img-src 'self' data:",
                    "connect-src 'self' https://api.github.com", "object-src 'none'", "base-uri 'none'", "form-action 'self'", "frame-ancestors 'none'", "upgrade-insecure-requests"])
HEADERS = "<IfModule mod_headers.c>\n" + "".join(f'Header always set {k} "{v}"\n' for k, v in {
    "Content-Security-Policy": POLICY, "Strict-Transport-Security": "max-age=15552000", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin", "Permissions-Policy": "camera=(), microphone=(), geolocation=()"}.items()) + "</IfModule>\n"
for f in [OUT / ".htaccess", OUT / "docs/.htaccess"]:
    if f.exists():
        f.write_text(f.read_text() + HEADERS)
print("Built", OUT)
