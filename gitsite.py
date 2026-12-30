"""git.yeetshot.com: the page in front of the backup of the repository. The backup itself is made on the web host by backup/update.sh."""
import re
import shutil

URL = "https://git.yeetshot.com"
FILES = ["yeetshot.git", "yeetshot.zip", "status.txt"]  # in ~/yeetshot-backup on the web host, four folders up from public_html/git
BODY = f"""
<h1>YeetShot source backup</h1>
<div class="files gits">
<div><strong>Get everything, with its history</strong><pre class="clone">git clone {URL}/yeetshot.git</pre><p class="actions"><button class="btn" type="button" id="copy" hidden>Copy the command</button></p></div>
<div><strong>Only the newest files</strong><p>The source code as one file, no Git needed.</p><p class="actions"><a class="btn" href="yeetshot.zip">Download the ZIP</a></p><p class="small" id="zip"></p></div>
</div>
<p class="notice" id="fresh" aria-live="polite">A copy of <a href="https://github.com/Yeetbot159/Yeetshot">the GitHub repository</a>, kept on another server and updated by itself.</p>
<ul class="tiles" id="nums" hidden></ul>
<h2>More copies</h2>
<div class="cards">
<section><h3><a href="https://codefloe.com/Yeetbot159/Yeetshot">CodeFloe</a></h3><p>A second full copy on another Git host. You can read the code there in your browser.</p><pre>git clone https://codefloe.com/Yeetbot159/Yeetshot.git</pre><p class="small" id="codefloe"></p></section>
<section><h3><a href="https://github.com/Yeetbot159/Yeetshot">GitHub</a></h3><p>The original. Changes, problems and releases go here first.</p><pre>git clone https://github.com/Yeetbot159/Yeetshot.git</pre></section>
</div>
<h2>Newest changes</h2>
<ul class="log" id="commits"><li>The list needs JavaScript. The backup does not: the command above works without it.</li></ul>
<h2>Branches</h2>
<ul class="log" id="branches"></ul>
<h2>What this is for</h2>
<ul>
<li><strong>GitHub is the home of the project.</strong> Problems, changes and the finished app all live <a href="https://github.com/Yeetbot159/Yeetshot">there</a>. Use this page or CodeFloe when GitHub is down, or when you want a second source.</li>
<li><strong>Nothing gets lost.</strong> Branches and tags that go away on GitHub stay here.</li>
<li><strong>Read only.</strong> You can clone from here, not push to it.</li>
<li><strong>Source code only.</strong> No app to install, no issues and no game files. The app is on <a href="../releases/">the downloads page</a>.</li>
</ul>
<h3>Already have a clone?</h3>
<pre>git remote add backup {URL}/yeetshot.git
git fetch backup</pre>
"""

# For the main site's .htaccess: git.yeetshot.com is a second name of the main site, because the hosting plan has no subdomain left
HTACCESS = """Options +FollowSymLinks
RewriteEngine On
RewriteCond %{HTTP_HOST} !^git\\. [NC]
RewriteRule ^git(?:/(.*))?$ https://git.yeetshot.com/$1 [R=301,L]
RewriteCond %{HTTP_HOST} ^git\\. [NC]
RewriteCond %{HTTPS} !=on
RewriteCond %{HTTP:X-Forwarded-Proto} !=https
RewriteRule ^(?!\\.well-known)(.*)$ https://git.yeetshot.com/$1 [R=301,L]
RewriteRule ^git/update\\.sh$ - [R=404,L]
RewriteCond %{HTTP_HOST} ^git\\. [NC]
RewriteRule ^yeetshot(\\.git)?/?$ https://git.yeetshot.com/ [R=302,L]
RewriteCond %{HTTP_HOST} ^git\\. [NC]
RewriteRule ^(assets/.+|status\\.txt|yeetshot\\.zip|yeetshot\\.git/.+|index\\.html)?$ git/$1 [L]
RewriteCond %{HTTP_HOST} ^git\\. [NC]
RewriteRule ^(?!git/|404\\.html|\\.well-known)(.+)$ https://yeetshot.com/$1 [R=302,L]
<IfModule mod_headers.c>
<FilesMatch "^(refs|HEAD|packs|status\\.txt|yeetshot\\.zip)$">
Header set Cache-Control "no-cache"
</FilesMatch>
</IfModule>
"""


def build(out, root):
    """Turns the page made with the main site's frame into one that stands at the root of its own address."""
    f = out / "index.html"
    s = f.read_text().replace("../assets/", "assets/").replace('"../', '"https://yeetshot.com/').replace("'../", "'https://yeetshot.com/")
    s = s.replace("https://yeetshot.com/git/", URL + "/")
    s = s.replace("</body>", '<script src="assets/git.js"></script>\n</body>')
    f.write_text(s)
    shutil.rmtree(out / "assets", ignore_errors=True)
    shutil.copytree(root / "assets", out / "assets", ignore=shutil.ignore_patterns("range.js", "docs.*"))
    shutil.copy(out.parent / "assets/search.json", out / "assets/search.json")
    shutil.copy(root / "backup/update.sh", out / "update.sh")
    for x in FILES:  # links, published with the site: each publish empties the folder on the host
        (out / x).unlink(missing_ok=True)
        (out / x).symlink_to("../../../../yeetshot-backup/" + x)
    left = re.findall(r"""(?:href|src)=["']\.\./[^"']*""", s)
    assert not left, left
