# YeetShot website

Source of <https://yeetshot.com>.

- `data.json`: status table, "last checked" date and fallback version. Edit this when the project's README changes.
- `build.py`: page texts and layout. `python3 build.py` writes the site to `public/` and reads the releases from GitHub. Needs only Python 3.
  It reads the stable and the nightly release, with their notes, sizes and checksums. `RELEASES_FILE=answer.json` uses a saved answer instead.
- `assets/`: styles, icon, share picture and font (Atkinson Hyperlegible Next, licence in `assets/fonts/OFL.txt`).

## Publishing

`.github/workflows/publish.yml` runs every hour and on each push to `main`. It builds the site and, when something changed,
commits the result to the `live` branch. Hostinger deploys that branch to yeetshot.com. Do not edit `live` by hand.
If GitHub's releases cannot be read, the run fails and the live site stays as it is.
