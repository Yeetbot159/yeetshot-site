#!/usr/bin/env python3
"""Builds the YeetShot site into ./public. Edit data.json, then run: python3 build.py"""
import hashlib, json, os, pathlib, re, shutil, html, urllib.request

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "public"
D = json.loads((ROOT / "data.json").read_text())
REPO = "https://github.com/Yeetbot159/Yeetshot"
RELEASES = REPO + "/releases"


def newest(releases, prefix, file):
    """Version of the newest published release with this tag prefix that holds the file."""
    found = [r for r in releases if r["tag_name"].startswith(prefix) and not r["draft"] and not r["prerelease"]
             and any(a["name"] == file for a in r["assets"])]
    if not found:
        raise LookupError(f"no {prefix} release with {file}")
    return max(found, key=lambda r: r["published_at"])["tag_name"][len(prefix):]


try:  # GitHub knows the newest version; data.json is the fallback when it cannot be read
    req = urllib.request.Request("https://api.github.com/repos/Yeetbot159/Yeetshot/releases?per_page=100")
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=20) as r:
        D["xbox_stable"] = newest(json.load(r), "xbox-v", "Longshot.msix")
    print("Version read from GitHub:", D["xbox_stable"])
except Exception as e:
    if os.environ.get("CI"):  # never publish the fallback, it may be older than the live site
        raise
    print("GitHub could not be read, using the version in data.json:", e)

V = D["xbox_stable"]
DL = f"{RELEASES}/download/xbox-v{V}/Longshot.msix"
NIGHTLY = RELEASES + "/tag/xbox-nightly"
NOTICE = ("YeetShot is an unofficial fan project, not affiliated with or endorsed by Nintendo or Microsoft. "
          "The Legend of Zelda and Ocarina of Time are trademarks of Nintendo. Xbox is a trademark of Microsoft.")
ONE_LINE = "Ocarina of Time on Xbox Series X|S in Developer Mode, built on your console from your own copy of the game."
META = "Experimental, unofficial port of Ocarina of Time to Xbox Series X|S in Developer Mode. Built on the console from your own copy. No game files included."


CSS_V = hashlib.sha256((ROOT / "assets/site.css").read_bytes()).hexdigest()[:8]  # new address when the styles change


def table(head, rows):
    """Table that stacks into labelled blocks on a phone."""
    h = "".join(f"<th scope='col'>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td data-label='{html.escape(l, True)}'>{c}</td>" for l, c in zip(head, r)) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def status_table():
    return table(["On the console", "State"], [[s["item"], f"<strong>{s['label']}.</strong> {s['detail']}"] for s in D["status"]])


def page(path, title, body, depth):
    base = "../" * depth
    nav = "".join(f"<a href='{base}{p}/'{' aria-current=page' if path.startswith(p) else ''}>{n}</a>" for p, n in [("install", "Install"), ("status", "Status"), ("help", "Help"), ("how-it-works", "How it works")])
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
<link rel="icon" href="{base}assets/icon.png" type="image/png">
<link rel="apple-touch-icon" href="{base}assets/icon.png">
<link rel="stylesheet" href="{base}assets/site.css?v={CSS_V}">
{canonical}{ld}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header><div class="bar"><a class="brand" href="{base or './'}"><img src="{base}assets/logo-small.png" alt="" width="40" height="40">YeetShot</a><nav aria-label="Main">{nav}<a href="{REPO}">GitHub</a><a class="btn" href="{DL}">Download</a></nav></div></header>
<main id="main">
{body}
</main>
<footer>
<p>{NOTICE}</p>
<p>Based on <a href="https://git.magicbean.dev/MagicBeanDev/Longshot">Longshot</a> by the Magic Bean team, itself a fork of <a href="https://github.com/NotRexed/Hookshot">Hookshot</a> by NotRexed. Free software under the GPL-3.0-or-later; one part is noncommercial.</p>
<p><a href="{REPO}">GitHub</a> · <a href="{base}launcher/">Launcher</a> · <a href="{base}releases/">Releases</a> · <a href="{base}credits/">Credits and licence</a></p>
</footer>
</body>
</html>
"""
    if path == "404.html":  # served from any address, so use root-relative links
        doc = re.sub(r'''(?<=[ <])(href|src)=(["'])(?!https?:|#|/)(?:\./)?''', r'\1=\2/', doc)
    f = OUT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(doc)


JOURNEY = "".join(f"<li class='{j['state'].split()[0].lower()}'><span>{j['step']}</span><b>{j['state']}</b></li>" for j in D["journey"])
home = f"""
<section class="hero">
<div class="hero-text">
<p class="tag">Test build {V} · free and open source</p>
<h1>YeetShot</h1>
<p class="lead">{ONE_LINE}</p>
<p class="actions"><a class="btn big" href="{DL}">Download for Xbox</a> <a class="btn alt big" href="install/">Read the install guide</a></p>
<p class="notice"><strong>Test build.</strong> The picture can still go black at Kokiri Forest. <a href="status/">See what works</a></p>
</div>
<div class="shot" aria-hidden="true"><div class="float">
<svg class="chain" viewBox="0 0 619 619"><path d="M128 492L-900 1520"/><path d="M128 492L-900 1520"/></svg>
<img src="assets/logo.webp" alt="" width="619" height="619" fetchpriority="high">
</div></div>
</section>
<p class="small">The file is called <code>Longshot.msix</code>, and that is the right one: YeetShot is a fork of Longshot and kept the file name. <a href="{RELEASES}">All releases</a> · <a href="{NIGHTLY}">Try the nightly build</a> (for testers)</p>

<h2>How far it gets today</h2>
<ol class="journey">{JOURNEY}</ol>
<p>Checked {D['last_checked']}. <a href="status/">Read the full status</a></p>

<h2>How it goes</h2>
<ol class="steps"><li><h3>Install the app</h3><p>On your console in Developer Mode, from a phone or PC.</p></li><li><h3>Add your own game files</h3><p>On a USB drive that you plug into the console.</p></li><li><h3>Build and play</h3><p>Right on the console. The first build takes 20 minutes to 2 hours.</p></li></ol>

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

<section class="call">
<h2>Got a Dev Mode console? Help out</h2>
<p>Reports from real consoles are what this project needs most, also when something works. Tell us your console, the YeetShot version, how far you got, and add the logs.</p>
<p class="actions"><a class="btn" href="{NIGHTLY}">Try the nightly build</a> <a class="btn alt" href="{REPO}/issues">Report a problem</a> <a href="{REPO}">Contribute on GitHub</a></p>
</section>
"""
page("index.html", "YeetShot: Ocarina of Time on Xbox Series X|S (Developer Mode)", home, 0)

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
<h2>1. Install the app</h2>
<p><a class="btn" href="{DL}">Download Longshot.msix</a></p>
<p class="small">That is YeetShot's file: it kept Longshot's file name. About 240 MB.</p>
<ol>
<li>In <strong>Dev Home</strong> on the console, turn on <strong>Remote Access</strong>. It shows an address such as <code>https://&lt;console ip&gt;:11443</code>.</li>
<li>Open that address in the browser of your phone or PC. The browser warns about the certificate, which is the console's own.</li>
<li>Choose <strong>Add</strong>, pick <code>Longshot.msix</code>, and install it. Nothing else has to be added.</li>
<li>In Dev Home select <strong>YeetShot</strong>, press <strong>View</strong>, choose <strong>View details</strong>, and set <strong>App type</strong> to <strong>Game</strong>.</li>
</ol>
<div class="warn" role="note"><h3>Do not skip step 4: set App type to Game</h3><p>As an "App" YeetShot gets about 1 GB of memory, and the build and the game stop without a clear reason. As a "Game" it gets about 5 GB. From 4.0.46 on, the launcher tells you when it is set wrong.</p></div>
<h2>2. Put your game files on the drive</h2>
<pre>&lt;USB drive&gt;\\
  Longshot\\
    game\\
      romfs\\      the whole folder
      exefs\\      must hold the file "main"</pre>
<p>Plug the drive in and start YeetShot. The <strong>ROMFS folder</strong> and <strong>ExeFS folder</strong> rows show what it found. "Incomplete" means a file is missing, and the row says which.</p>
<h2>3. Optimise ROMFS (recommended)</h2>
<p>Press <strong>A</strong> on <strong>Optimise ROMFS</strong>. It makes a smaller copy with smaller textures and simpler models, and selects it. The picture is softer: that is the price of fitting in 5 GB. Your original folder is not changed.</p>
<h2>4. Build</h2>
<p>Press <strong>A</strong> on <strong>Build</strong>. The first build takes 20 minutes to 2 hours.</p>
<ul><li><strong>Keep YeetShot on the screen.</strong> The console pauses the build when you leave the app.</li><li>To stop it, press A on Build twice. What is compiled is kept, and the next Build goes on from there.</li></ul>
<h2>5. Play</h2>
<p>Press <strong>A</strong> on <strong>Play</strong>. The first start can take several minutes with sound and no picture. In the game, press <strong>View and Menu together</strong> for the game's own menu.</p>
<h2>Updating</h2>
<ol><li>Install the newer <code>Longshot.msix</code> over the old one, the same way.</li><li>Open the app and press <strong>Update</strong> on the Play tab. Only what changed is compiled.</li></ol>
<div class="warn" role="note"><p><strong>Do not uninstall YeetShot to update it.</strong> That deletes its settings and saves, and your built game if Build storage is Internal.</p></div>
<p>From 4.0.46 on, the launcher says when a newer version is out and shows a code to scan with a phone. It cannot install the update by itself.</p>
<h2>Saves</h2>
<p>Saves are in the app's own storage. From 4.0.46 on they are copied to <code>Longshot\\save-backups</code> on the USB drive when the launcher starts and when you press Play, if they have changed. The newest 15 copies stay. If the app has no saves, as after an uninstall, it puts the newest copy back.</p>
<p>Something wrong? Go to <a href="../help/">Help</a>.</p>
"""
page("install/index.html", "Install YeetShot", install, 1)

issues = ", ".join(f"<a href='{REPO}/issues/{n}'>issue {n}</a>" for n in D["open_issues"])
status = f"""
<h1>Where it stands</h1>
<p class="notice">This is a test build, not a finished port.</p>
<p>Last checked: <time datetime="{D['last_checked']}">{D['last_checked']}</time>. The source of truth is "Where it stands" in the <a href="{REPO}#readme">README</a>.</p>
{status_table()}
<h2>The open problem</h2>
<p>At Kokiri Forest the picture can go black or stand still while the sound goes on. Reports are in {issues}. Version 4.1.0 waits until someone confirms on a real console that the forest shows and stays. It has no date.</p>
<h2>Known limits</h2>
<ul>
<li>A Developer Mode app gets about 5 GB for processor and graphics together. The game was made for a machine with more.</li>
<li>The first start is slow, and new areas can stutter or show pieces late the first time, while the console makes the game's shaders.</li>
<li>A few of the game's largest shaders are more than the console's graphics driver can take, and are left out. Something can be missing from the picture.</li>
<li>Direct3D 12 does not answer the game's questions about what is hidden, so it draws more than it has to.</li>
<li>No DLSS, FSR, XeSS or ray tracing on the Xbox. Those belong to the Vulkan renderer on a PC.</li>
<li>Xbox One is not supported. The app is not in the Microsoft Store and does not run on a console in Retail mode.</li>
</ul>
"""
page("status/index.html", "YeetShot status: what works", status, 1)

problems = [
    ("The build or game stops for no reason, and the launcher shows about 1 GB", "Set <strong>App type</strong> to <strong>Game</strong> in Dev Home."),
    ('The folder rows say "Not selected"', "Check the folder layout, then press A on <strong>ROMFS folder</strong>."),
    ('"Incomplete" beside a folder', "Copy the folder again. The row says what is missing."),
    ("The build has not moved for hours", "You probably left the app, and the console paused it. Keep it on the screen, and press Build again if it closed."),
    ("The build failed", "Press Build again: what is compiled is kept. If it fails at the same place, report it with <code>build.log</code>."),
    ("Sound but no picture", "On a first start, wait a few minutes. If it stays, leave it running for another minute before you close it, so the log says how far it got."),
    ("The picture goes black or stands still at Kokiri Forest", "The known open problem. Use the optimised files and the default Graphics tab. Wait about 90 seconds before you close the app, so the log can say what it waited for. Then start it again and load the same place, up to four times: each start leaves out what the graphics driver stopped in. Then send the logs."),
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
    ("Stable or nightly?", "Stable for most people. The nightly has the newest fixes, and testers are asked to try it."),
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
<script>
(function(){{var box=document.getElementById('searchbox'),s=document.getElementById('s'),q=[].slice.call(document.querySelectorAll('.q'));box.hidden=false;
s.addEventListener('input',function(){{var t=s.value.trim().toLowerCase(),n=0;q.forEach(function(e){{var m=e.textContent.toLowerCase().indexOf(t)>-1;e.hidden=!m;e.open=!!t&&m;n+=m}});document.getElementById('none').hidden=n>0}})}})();
</script>
"""
page("help/index.html", "YeetShot help and troubleshooting", helpb, 1)

rows = [["Console", "The console and the memory it gives the app"], ["Mode", "Auto, Series S or Series X: the graphics settings the game starts with"],
        ["Renderer", "Direct3D 12, the only one in the releases"], ["ROMFS folder, ExeFS folder", "The game files to use"],
        ["Build storage", "External (USB), or Internal, which is deleted with the app"], ["Game language", "One of 16, or as set in the game"],
        ["Overlay", "Off, FPS, or FPS with CPU, GPU, RAM and VRAM"], ["Optimise ROMFS", "Makes the smaller copy"], ["Build / Update / Play", "Compile the game, bring it up to date, start it"]]
launcher = f"""
<h1>Launcher</h1>
<p><strong>LB / RB</strong> switch tabs, the <strong>D-pad</strong> moves, <strong>left / right</strong> change a value, <strong>A</strong> selects.</p>
<h2>Play tab</h2>
{table(["Row", "What it does"], rows)}
<h2>The two modes</h2>
{table(["Setting", "Series S", "Series X"], [["Quality preset", "Minimum", "Low"], ["3D drawn at (of output size)", "50 %", "75 %"], ["Frame rate cap", "60", "60"]])}
<p>The cap is a limit, not a promise. The output size is 1280x720 unless changed, and goes up to 2048x1152. <strong>Auto uses the Series S mode on a Series X too</strong> when the console gives the app 5 GB, as Developer Mode does.</p>
<h2>Graphics and Advanced tabs</h2>
<p>These hold memory and quality settings chosen for 5 GB. Leave them alone, or change one at a time; <strong>Y</strong> puts them back. <a href="{REPO}#the-launcher-row-by-row">Full list</a>.</p>
<h2>Languages</h2>
<p>English (US, UK), French (France, Canada), German, Italian, Spanish (Spain, Latin America), Portuguese (Brazil), Dutch, Polish, Russian, Japanese, Korean, Chinese (Simplified, Traditional).</p>
"""
page("launcher/index.html", "YeetShot launcher reference", launcher, 1)

how = """
<h1>How it works</h1>
<pre>your romfs + exefs
   -> longshot-builder      ARM code to C, C to x86-64
   -> longshot_game.dll     stays on your drive
   -> the YeetShot app      files, sound, controller, memory,
                            and Direct3D 12 for the picture</pre>
<ol>
<li><strong>The app holds no game.</strong> It carries the launcher, the renderer, and the tools that build the game.</li>
<li><strong>The builder</strong> translates the game's ARM code to C and compiles it for the console's processor. The result stays on your drive.</li>
<li><strong>The loader</strong> brings that file into the app, since Windows does not load a program library from a USB drive into a store-style app.</li>
<li><strong>The host</strong> stands in for the original console's system: files, saves, sound, controllers, threads and memory.</li>
<li><strong>The renderer</strong> replays the game's drawing on Direct3D 12, and translates the game's shaders on the console.</li>
</ol>
<h2>Why it is hard</h2>
<ul><li>5 GB for everything, on a game made for more.</li><li>The console's Direct3D 12 for apps is narrower than a PC's. It has no mesh shaders, which the game uses, so that work runs as compute shaders.</li><li>Some translated shaders are so large that the console's graphics driver stops or takes a minute on them. Much recent work is about making them smaller.</li></ul>
<h2>Where things are in the repository</h2>
""" + table(["Folder", "What it is"], [[f"<code>{a}</code>", b] for a, b in [("xbox/app", "The launcher"), ("xbox/loader", "Loads the built game into the app"), ("host, host/uwp", "The original console's system calls, and their Xbox side"), ("gpu/d3d12, gpu/vk", "The Direct3D 12 and Vulkan renderers"), ("builder", "longshot-builder, in Rust"), ("game", "The game's Rust side and its mods"), ("docs", "For players, mod makers and developers"), ("tests", "Checks that need no game files")]]) + f'<p><a href="{REPO}">Code and contributing on GitHub</a></p>'
page("how-it-works/index.html", "How YeetShot works", how, 1)

releases = f"""
<h1>Releases</h1>
<p>Downloads come only from the project's GitHub releases.</p>
<h2>Xbox, stable: {V}</h2>
<p><a class="btn" href="{DL}">Longshot.msix</a></p><p>Longshot.msix is all a console needs. <code>LongshotXbox.cer</code> is only for a Windows PC. <a href="{RELEASES}/tag/xbox-v{V}">Release notes</a></p>
<h2>Xbox, nightly</h2>
<p>The newest test build. It passed the automatic checks, and usually nobody has run it on a console yet. <a href="{NIGHTLY}">Nightly page</a></p>
<h2>Check a download on Windows</h2>
<pre>Get-FileHash .\\Longshot.msix -Algorithm SHA256</pre>
<p>Compare with <code>SHA256SUMS</code> on the release. <a href="{RELEASES}">All releases</a></p>
"""
page("releases/index.html", "YeetShot releases", releases, 1)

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
<p>This site uses no cookies, analytics or contact form. The web host may keep ordinary server logs.</p>
<h2>Trademarks</h2>
<p>{NOTICE}</p>
"""
page("credits/index.html", "YeetShot credits and licence", cred, 1)

page("404.html", "Page not found: YeetShot", "<h1>Page not found</h1><p>Try the <a href='install/'>install guide</a> or <a href='help/'>help</a>.</p>", 0)

(OUT / "assets").mkdir(parents=True, exist_ok=True)
shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
robots = "User-agent: *\nAllow: /\n"
if D.get("site_url"):
    urls = "".join(f"<url><loc>{D['site_url']}/{p}</loc></url>" for p in ["", "install/", "status/", "help/", "launcher/", "how-it-works/", "releases/", "credits/"])
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    robots += f"Sitemap: {D['site_url']}/sitemap.xml\n"
(OUT / "robots.txt").write_text(robots)
(OUT / ".htaccess").write_text("ErrorDocument 404 /404.html\nRedirectMatch 404 /\\.git\n")
print("Built", OUT)
