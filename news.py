"""The README has one row for "Kokiri Forest and everything after it". The sites show that as three places: the forest, with the
README's own words, and the two places after it where the game crashes. Once the README has other rows, or its row no longer says
"Open", this file does nothing."""

SINCE = "30 December 2026"
ROW = "| Kokiri Forest and everything after it | **Open.** "
I = "https://github.com/Yeetbot159/Yeetshot/issues/"
AFTER = f"""| Great Deku Tree | **Open.** The game crashes on the way there, and nobody has got inside on a console yet ([31]({I}31)) |
| Lost Woods | **Open.** The game crashes when you go in. Full memory is the main suspect, not proven ([37]({I}37)) |"""


def add(readme):
    """The README with the three rows, and whether they were needed."""
    lines = readme.split("\n")
    if any(x.startswith(("| Great Deku Tree", "| Lost Woods")) for x in lines):
        return readme, False
    for i, line in enumerate(lines):
        if line.startswith(ROW):
            lines[i] = "| Kokiri Forest | **Works, roughly.** " + line[len(ROW):] + "\n" + AFTER
            return "\n".join(lines), True
    return readme, False
