"""The documentation, https://docs.yeetshot.com: pages made from the Markdown of the YeetShot repository.
build.py calls build(). It writes public/docs, which the subdomain serves as its own root."""
import html, json, posixpath, re, shutil
from markdown_it import MarkdownIt

URL = "https://docs.yeetshot.com"
SITE = "https://yeetshot.com"
README = "README.md"
# address, title, what it is about, file in the repository, headings of that file (none: the whole file)
GROUPS = [
    ("Play", [
        ("status", "Where it stands", "What works on a console, what is open, and the known limits.", README, ["Where it stands"]),
        ("install", "Install guide", "From the download to the title screen, in five steps.", README, ["Install on an Xbox"]),
        ("launcher", "The launcher", "Every row of every tab, and the two modes.", README, ["The launcher, row by row"]),
        ("updating", "Updates and saves", "Update without losing anything, and where your saves are.", README, ["Updating", "Your saves"]),
        ("troubleshooting", "Fix a problem", "What you see, what to do, and what to send in a report.", README, ["When something goes wrong"]),
        ("glossary", "Words explained", "ROMFS, ExeFS, FSR and the other words, in plain English.", None, []),
    ]),
    ("Understand", [
        ("how-it-works", "How it works", "From your own game files to a program the console runs.", README, ["How it works"]),
        ("repository", "What is in the repository", "Which folder holds what.", README, ["What is in this repository"]),
    ]),
    ("Develop", [
        ("contributing", "Contributing", "What helps, and the one rule without exceptions.", README, ["Contributing"]),
        ("building", "Build from source", "Make the Xbox package yourself.", README, ["Building from source"]),
        ("xbox", "The Xbox side", "The app, the loader, the host layer, the probe and the logs.", "xbox/README.md", []),
        ("d3d12", "The Direct3D 12 renderer", "How the game's drawing gets onto the console.", "docs/d3d12.md", []),
        ("d3d12-memory", "Direct3D 12: memory and visibility", "Living within 5 GB, and the game's visibility work.", "docs/d3d12-memory-and-visibility.md", []),
    ]),
]
ALIAS = {"docs/user/xbox-install.md": "install"}  # files whose content another page already has
FILES = sorted({p[3] for _, ps in GROUPS for p in ps if p[3] and p[3] != README})
# a file that ever says such things stays on GitHub alone
NEVER = re.compile(r"prod\.keys|title\.keys|\.(nsp|xci|nca|nsz)\b|nxdump|lockpick|hactool", re.I)
WORDS = [
    ("App type", "A setting in Dev Home. It must be <strong>Game</strong> for YeetShot: as an App it gets about 1 GB of memory, as a Game about 5 GB."),
    ("Build", "Compiling the game on the console, from your own files. The first build takes 20 minutes to 2 hours."),
    ("Dev Home", "The app a console in Developer Mode starts with. It lists the installed apps, and turns Remote Access on."),
    ("Developer Mode", "Microsoft's mode for trying your own apps on an Xbox. YeetShot needs it, and does not run in Retail mode."),
    ("Device Portal", "The console's own web page, opened from a phone or PC on the same network. You install the app there."),
    ("Direct3D 12", "The console's graphics system. YeetShot translates the game's drawing to it."),
    ("ExeFS", "The part of your own game files that holds the game's code. Its folder must have the file <code>main</code>."),
    ("Frame generation", "A made frame between each two of the game's. Motion looks smoother, but the game runs no faster and buttons answer a little later."),
    ("FSR", "AMD's upscalers. They draw a smaller picture up to full size."),
    ("Longshot.msix", "The YeetShot app. YeetShot is a fork of Longshot and kept the file name."),
    ("Nightly", "The newest test build, made by itself when the code changed. Usually nobody has run it on a console yet."),
    ("Optimise ROMFS", "Makes a smaller copy of your files, so that the game fits in 5 GB. Your original folder is not changed."),
    ("Precompile", "Makes the shaders before you play. New in 4.1.0."),
    ("ROMFS", "The part of your own game files that holds pictures, models, sounds and texts."),
    ("Shader", "A small program for the graphics chip. The game has thousands, and the console makes them once."),
    ("Stable", "The newest release that is not a nightly. The name is about the choice of download: every version is still a test build."),
]


def slug(text):
    """The anchor GitHub gives a heading."""
    return re.sub(r"[^\w\- ]", "", text.lower().strip()).replace(" ", "-")


def cut(md, titles):
    """The page's part of a file, with its headings one level up when it is a part."""
    md = re.sub(r"<!--.*?-->", "", md.replace("\r", ""), flags=re.S)
    if not titles:
        return re.sub(r"\A.*?^# [^\n]*\n", "", md, count=1, flags=re.S | re.M)
    parts = []
    for t in titles:
        m = re.search(r"^## " + re.escape(t) + r"\n(.*?)(?=^## |\Z)", md, re.S | re.M)
        if not m:
            return ""
        parts.append((f"## {t}\n" if len(titles) > 1 else "") + (m[1] if len(titles) > 1 else re.sub(r"^#(##+ )", r"\1", m[1], flags=re.M)))
    return "\n".join(parts)


def build(out, assets, sources, repo, notice, ver):
    """sources: each file's Markdown, by its path in the repository."""
    md = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
    text, groups = {}, []
    for name, pages in GROUPS:
        keep = []
        for p in pages:
            text[p[0]] = cut(sources.get(p[3], ""), p[4]) if p[3] else ""
            if p[3] and (not text[p[0]].strip() or NEVER.search(text[p[0]])):
                print(f"::warning::docs: {p[0]} left out: {'its heading or file is gone' if not text[p[0]].strip() else 'its text is not for the website'}")
                continue
            keep.append(p)
        groups.append((name, keep))
    pages = [p for _, ps in groups for p in ps]

    where = {}  # (file, anchor) -> address on this site
    parsed = {}
    for p in pages:
        if not p[3]:
            continue
        for t in p[4]:
            where[p[3], slug(t)] = p[0] + "/" + ("#" + slug(t) if len(p[4]) > 1 else "")
        if not p[4]:
            where[p[3], ""] = p[0] + "/"
        tokens, seen = md.parse(text[p[0]]), {}
        for i, t in enumerate(tokens):
            if t.type == "heading_open":
                s = slug("".join(c.content for c in tokens[i + 1].children if c.type in ("text", "code_inline")))
                seen[s] = seen.get(s, -1) + 1
                s += f"-{seen[s]}" if seen[s] else ""
                t.attrSet("id", s)
                where[p[3], s] = f"{p[0]}/#{s}"
        parsed[p[0]] = tokens
    for f, page in ALIAS.items():
        where[f, ""] = page + "/"

    def link(href, file):
        if re.match(r"[a-z]+:", href):
            return href
        path, _, anchor = href.partition("#")
        path = posixpath.normpath(posixpath.join(posixpath.dirname(file), path)) if path else file
        here = where.get((path, anchor))
        return "../" + here if here else f"{repo}/blob/HEAD/{path}" + ("#" + anchor if anchor else "")

    def render(p):
        head, col = [], 0
        for i, t in enumerate(parsed[p[0]]):
            if t.type == "thead_open":
                head = []
            elif t.type == "th_open":
                head.append("".join(c.content for c in parsed[p[0]][i + 1].children or [] if c.type in ("text", "code_inline")))
                t.attrSet("scope", "col")
            elif t.type == "tr_open":
                col = 0
            elif t.type == "td_open":
                t.attrSet("data-label", head[col] if col < len(head) else "")
                col += 1
            for c in t.children or []:
                if c.type == "link_open":
                    c.attrSet("href", link(c.attrGet("href"), p[3]))
                elif c.type == "image":  # pictures stay in the repository
                    c.type, c.content, c.children = "text", c.content, None
        body = md.renderer.render(parsed[p[0]], md.options, {})
        return re.sub(r"<blockquote>\s*<p>\[!(\w+)\]\s*(.*?)</blockquote>", lambda m: f"<div class='warn' role='note'><p><strong class='tag'>{m[1].capitalize()}</strong></p><p>{m[2]}</div>", body, flags=re.S)

    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(assets, out / "assets", ignore=shutil.ignore_patterns("range.js"))
    template = (assets.parent / "docs.html").read_text()
    index = [["Documentation", "", ""]]

    def write(path, title, about, body, edit="", onpage="", current=""):
        base = "" if path in ("", "404.html") else "../"
        nav = "".join(f"<h2>{g}</h2><ul>" + "".join(f"<li><a href='{base}{q[0]}/'{' aria-current=page' if q[0] == current else ''}>{q[1]}</a></li>" for q in ps) + "</ul>" for g, ps in groups)
        url = f"{URL}/{path}"
        meta = "<meta name='robots' content='noindex'>" if path == "404.html" else f"<link rel='canonical' href='{url}'><meta property='og:url' content='{url}'><meta property='og:image' content='{URL}/assets/share.png'><meta name='twitter:card' content='summary_large_image'>"
        full = "YeetShot documentation" if not path else f"{title} · YeetShot docs"
        doc = template
        for k, v in {"title": html.escape(full), "about": html.escape(about, True), "meta": meta, "nav": nav, "body": body, "edit": edit, "onpage": onpage, "notice": notice,
                     "repo": repo, "site": SITE, "css": ver("site.css"), "docscss": ver("docs.css"), "js": ver("site.js"), "base": base, "home": base or "./"}.items():
            doc = doc.replace("{{" + k + "}}", v)
        if path == "404.html":  # served from any address
            doc = re.sub(r'''(?<=[ <])(href|src)=(["'])(?!https?:|#|/)(?:\./)?''', r'\1=\2/', doc)
        f = out / (path if path.endswith(".html") else path + "index.html")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(doc)

    plain = lambda h: html.unescape(re.sub("<[^>]*>", "", h)).strip()
    for n, p in enumerate(pages):
        if p[3]:
            body = render(p)
            edit = f"<p class='small'>This page follows <a href='{repo}/blob/HEAD/{p[3]}'>{p[3]}</a>. See a mistake? <a href='{repo}/edit/xbox-series-5gb/{p[3]}'>Suggest a change on GitHub</a></p>"
        else:
            body = "<dl class='words'>" + "".join(f"<dt id='{slug(w)}'>{w}</dt><dd>{x}</dd>" for w, x in WORDS) + "</dl>"
            edit = f"<p class='small'>A word missing? <a href='{repo}/issues'>Say so on GitHub</a></p>"
        if p[0] == "troubleshooting":
            body = "<div class='warn' role='note'><p><strong>Never run a command that somebody posts in an issue as a \"fix\".</strong> One such command, posted there, was malware.</p></div>" + body
        heads = re.findall(r"<h2 id=\"([^\"]*)\">(.*?)</h2>", body)
        onpage = "<nav class='onpage' aria-label='On this page'><h2>On this page</h2><ul>" + "".join(f"<li><a href='#{i}'>{plain(h)}</a></li>" for i, h in heads) + "</ul></nav>" if len(heads) > 1 else ""
        turn = "".join(f"<a class='{c}' href='../{q[0]}/'><small>{w}</small>{q[1]}</a>" for c, w, q in [("prev", "Before", pages[n - 1] if n else None), ("next", "Next", pages[n + 1] if n + 1 < len(pages) else None)] if q)
        write(p[0] + "/", p[1], p[2], f"<h1>{p[1]}</h1><p class='lead'>{p[2]}</p>{body}", edit + f"<nav class='turn' aria-label='Pages'>{turn}</nav>", onpage, p[0])
        index.append([p[1], p[0] + "/", ""])
        found = re.findall(r"<h[23][^>]*>(.*?)</h[23]>", body) + re.findall(r"<dt[^>]*>(.*?)</dt>", body) + re.findall(r"<tr>\s*<td[^>]*><strong>(.*?)</strong>", body)
        index += [[plain(h), p[0] + "/", p[1]] for h in found]

    cards = "".join(f"<h2>{g}</h2><div class='cards'>" + "".join(f"<section><h3><a href='{q[0]}/'>{q[1]}</a></h3><p>{q[2]}</p></section>" for q in ps) + "</div>" for g, ps in groups)
    write("", "Documentation", "How to install, use and understand YeetShot, the experimental Xbox Series X|S port. Follows the project's own repository.",
          f"<h1>YeetShot documentation</h1><p class='lead'>How to install it, use it and understand it. New here? Start with the <a href='install/'>install guide</a>.</p><p class='notice'><strong>Test build, not a finished port.</strong> You need your own copy of the game. <a href='status/'>See where it stands</a></p>{cards}")
    write("404.html", "Page not found", "Page not found", "<h1>Page not found</h1><p>The hook missed. Pick a page from the list, or press <kbd>/</kbd> to search.</p>")
    (out / "assets/search.json").write_text(json.dumps(index, ensure_ascii=False))
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n")
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{URL}/{p}</loc></url>" for p in [""] + [q[0] + "/" for q in pages]) + "</urlset>")
    (out / ".htaccess").write_text("ErrorDocument 404 /404.html\nRewriteEngine On\nRewriteCond %{HTTP:X-Forwarded-Proto} =http\nRewriteRule ^(.*)$ https://docs.yeetshot.com/$1 [R=301,L]\n")
    print("Built", len(pages), "pages of documentation")
