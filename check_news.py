"""Run before publishing: the README row must be read, whatever its text says."""
import news
T = "| a | b |\n| Kokiri Forest and everything after it | **Open.** Any new words |\n| The whole game | x |"
out, on = news.add(T)
assert on and "| Kokiri Forest | **Works, roughly.** Any new words |" in out and "| Lost Woods |" in out
for same in (out, T.replace("**Open.**", "Works.")):
    assert news.add(same) == (same, False)
print("news ok")
