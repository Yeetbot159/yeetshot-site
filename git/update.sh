#!/bin/bash
# Keeps git.yeetshot.com a copy of the YeetShot repository. A cron job on the web host runs it.
# Nothing is ever deleted here: a branch or tag that goes away on GitHub stays, and when history is rewritten there,
# the old commits stay under refs/backup/.
set -u
web=$(cd "$(dirname "$0")" && pwd)
home=${BACKUP_HOME:-$HOME/yeetshot-backup}
from=${BACKUP_FROM:-https://github.com/Yeetbot159/yeetshot.git}
repo=$home/yeetshot.git
export GIT_TERMINAL_PROMPT=0
mkdir -p "$home"
exec 9> "$home/lock"
flock -n 9 || { echo "still running"; exit 0; }

if [ ! -d "$repo" ]; then
  rm -rf "$repo.new"
  git init -q --bare "$repo.new" && git -C "$repo.new" symbolic-ref HEAD refs/heads/xbox-series-5gb && mv "$repo.new" "$repo" || exit 1
  git -C "$repo" config gc.pruneExpire never
  git -C "$repo" config gc.auto 0
fi
g() { git -C "$repo" "$@"; }

# into a side room first, so that what is there is not overwritten before it is looked at
if g fetch -q --no-tags --prune "$from" '+refs/heads/*:refs/incoming/heads/*' '+refs/tags/*:refs/incoming/tags/*'; then
  # (a file, not <( ): the web host's shell has no /dev/fd)
  g for-each-ref --format='%(objectname) %(refname)' refs/incoming > "$home/incoming"
  while read -r new ref; do
    to=refs/${ref#refs/incoming/}
    old=$(g rev-parse -q --verify "$to") || old=
    [ "$old" = "$new" ] && continue
    if [ -n "$old" ] && ! g merge-base --is-ancestor "$old" "$new" 2>/dev/null; then
      g update-ref "refs/backup/$(date -u +%Y%m%d-%H%M%S)/${to#refs/}" "$old"
    fi
    g update-ref "$to" "$new"
  done < "$home/incoming"
  date -u +%Y-%m-%dT%H:%M:%SZ > "$home/checked"
  result=ok
else
  result=failed
fi

[ "$(find "$repo/objects/pack" -name '*.pack' | wc -l)" -gt 40 ] && g -c pack.threads=1 -c pack.windowMemory=64m repack -q -d -l --geometric=2
# (the side room is not for visitors)
g update-server-info && grep -v 'refs/incoming/' "$repo/info/refs" > "$repo/info/refs.new" && mv "$repo/info/refs.new" "$repo/info/refs"

# the page's own numbers, one per line: name, tab, value
if head=$(g rev-parse -q --verify HEAD); then
  if [ "$(cat "$home/zipped" 2>/dev/null)" != "$head" ] || [ ! -s "$home/yeetshot.zip" ]; then
    g archive --format=zip --prefix=yeetshot/ -o "$home/new.zip" "$head" && mv "$home/new.zip" "$home/yeetshot.zip" && echo "$head" > "$home/zipped"
  fi
  # the second copy, on CodeFloe: how many commits it is behind this one ("ahead" when it has something this one has not)
  there=$(timeout 20 git ls-remote "${BACKUP_SECOND:-https://codefloe.com/Yeetbot159/Yeetshot.git}" refs/heads/xbox-series-5gb 2>/dev/null | cut -f1)
  codefloe=unknown
  if [ -n "$there" ]; then codefloe=$(g rev-list --count "$there..$head" 2>/dev/null) || codefloe=ahead; fi
  {
    printf 'checked\t%s\nresult\t%s\n' "$(cat "$home/checked" 2>/dev/null)" "$result"
    printf 'commits\t%s\n' "$(g rev-list --count HEAD)"
    printf 'branches\t%s\n' "$(g for-each-ref refs/heads | wc -l)"
    printf 'tags\t%s\n' "$(g for-each-ref refs/tags | wc -l)"
    printf 'size\t%s\n' "$(du -sk "$repo" | cut -f1)"
    printf 'zip\t%s\n' "$(du -k "$home/yeetshot.zip" | cut -f1)"
    printf 'codefloe\t%s\n' "$codefloe"
    g log -12 --format='commit%x09%h%x09%cI%x09%s' HEAD
    g for-each-ref --sort=-committerdate --format='branch%09%(refname:short)%09%(committerdate:iso-strict)' refs/heads
  } > "$home/status.txt.new" && mv "$home/status.txt.new" "$home/status.txt"
fi

# only these three are for visitors; the rest stays outside the website's folder (the site is published with the same links)
for x in yeetshot.git yeetshot.zip status.txt; do
  [ -e "$web/$x" ] || ln -sfn "$home/$x" "$web/$x"
done
echo "$result $(git -C "$repo" rev-parse --short HEAD) $(du -sh "$home" | cut -f1)"
