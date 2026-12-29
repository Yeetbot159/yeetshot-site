# YeetShot website

Source of <https://yeetshot.com>.

- `data.json`: status table, "last checked" date and fallback version. Edit this when the project's README changes.
- `build.py`: page texts and layout. `python3 build.py` writes the site to `public/` and reads the newest version from GitHub. Needs only Python 3.
- `assets/`: styles, icon, share picture and font (Atkinson Hyperlegible Next, licence in `assets/fonts/OFL.txt`).

To publish, upload the contents of `public/` to the website's `public_html`.
