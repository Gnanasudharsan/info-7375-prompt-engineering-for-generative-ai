"""A link is a claim: for every row '| claim | [label](path) | `text` |' in packet/*.md, open the target and confirm it exists and contains the text."""
import re, sys
from pathlib import Path
row = re.compile(r"^\|\s*(?P<claim>[^|]+?)\s*\|\s*\[[^\]]+\]\((?P<path>[^)]+)\)\s*\|\s*`(?P<text>[^`]+)`\s*\|\s*$")
bad = total = 0
for doc in sorted(Path("packet").glob("*.md")):
    for line in doc.read_text().splitlines():
        m = row.match(line)
        if not m: continue
        total += 1; target = (doc.parent / m["path"]).resolve()
        if not target.exists(): status = "BROKEN (target missing)"
        elif m["text"] not in target.read_text(errors="replace"): status = "BROKEN (target does not say it)"
        else: status = "ok"
        bad += status != "ok"
        print(f"{status:<32} {doc.name:<26} {m['claim'][:55]:<55} -> {m['path']}")
print(f"\n{total} links checked, {bad} broken"); sys.exit(1 if bad else 0)
