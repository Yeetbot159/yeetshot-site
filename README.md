# YeetShot website

Source of <https://yeetshot.com>.

- `build.py`: page texts and layout. `python3 build.py` writes the site to `public/`. Needs only Python 3. From GitHub it reads:
  - the stable and nightly releases: version, notes, sizes, checksums, download counts
  - "Where it stands" in the YeetShot README: the status table, the progress line and the known limits
- `data.json`: the site's address, and sample data for a build without GitHub. Not used for the published status.
- `only_stats.py`: tells whether only the download numbers changed.
- `assets/site.js`: the small animations. `assets/range.js`: the target practice game. The pages work without both.
- `assets/`: styles, icon, share picture and font (Atkinson Hyperlegible Next, licence in `assets/fonts/OFL.txt`).

## Publishing

`.github/workflows/publish.yml` runs every 15 minutes and on each push to `main`. It builds the site and, when something changed,
commits the result to the `live` branch. Hostinger deploys that branch to yeetshot.com. Do not edit `live` by hand.
Download numbers alone are published every 3 hours. If the releases or the README's status table cannot be read, the run fails and the live site stays as it is.

## Wiki (docs.yeetshot.com, and wiki.yeetshot.com leads there)

`docs.py` makes `public/docs` from the Markdown of the YeetShot repository; the subdomain serves that folder. The list at the top of `docs.py`
says which page comes from which file and heading. A page whose heading is renamed is left out, with a warning in the Publish run.
To build: `pip install -r requirements.txt`.

`news.py` splits the README's row "Kokiri Forest and everything after it" into three places. The forest keeps the README's own words. It switches itself off once the README has rows for those places.

## git.yeetshot.com

A copy of the YeetShot repository on the web host. `backup/update.sh` makes it, started by a cron job on the host every 10 minutes; the copy is in `~/yeetshot-backup` there, outside the website's folder, and nothing in it is ever deleted. `gitsite.py` and `assets/git.js` are the page in front of it. The address is a second name of the main site (the hosting plan allows two subdomains, docs and wiki), sent to the folder `git` by the rules in `.htaccess`.
