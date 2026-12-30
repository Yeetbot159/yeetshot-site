"""What players reported that the README does not say yet. It counts only while the README still has the row below, word for word:
once that row is changed there, the README is right again and this file does nothing."""
import re

SINCE = "30 December 2026"
ROW = "| Kokiri Forest and everything after it | **Open.** Two causes were found in players' logs."
I = "https://github.com/Yeetbot159/Yeetshot/issues/"
NEW = f"""| Kokiri Forest | **Works, roughly.** New in 4.1.1: players load a save, walk around, explore and talk to people, on a Series X and on a Series S. One Series S run went on for 24 minutes. It can still slow down a lot, or stop when the memory is full ([36]({I}36), [37]({I}37), [38]({I}38)) |
| Great Deku Tree | **Open.** The game crashes on the way there ([31]({I}31)) |
| Lost Woods | **Open.** The game crashes when you go in. Full memory is the main suspect, not proven ([37]({I}37)) |"""


def add(readme):
    """The README with the new rows, and whether they were needed."""
    lines = readme.split("\n")
    for i, line in enumerate(lines):
        if line.startswith(ROW):
            lines[i] = NEW
            return "\n".join(lines), True
    return readme, False
