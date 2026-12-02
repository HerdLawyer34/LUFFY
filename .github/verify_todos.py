# -*- coding: utf-8 -*-
# Read-only verification: compare TODO comments in the two changed source
# files against the corresponding README checklist entries.
import collections
import re
import sys

PATHS = [
    "luffy/deepscaler/utils.py",
    "luffy/verl/verl/protocol.py",
]
TITLE = "### \U0001F4DD Complete TODO List"
ENTRY_RE = re.compile(
    r'^- \[ \] \*\*(?P<path>[^*]+):(?P<line>\d+)\*\* - (?P<msg>.*)$'
)


def extract_source(path):
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if not re.search(r"#\s*TODO\b", line):
                continue
            hash_idx = line.find("#")
            comment = line[hash_idx + 1:]
            todo_idx = comment.find("TODO")
            rest = comment[todo_idx + 4:]
            rest = rest.strip()
            if rest.startswith(":"):
                rest = rest[1:].lstrip()
            rest = rest.strip()
            out.append((i, rest))
    return out


def main():
    with open("README.md", "r", encoding="utf-8") as f:
        readme_lines = f.read().splitlines()

    readme = collections.defaultdict(list)
    ordered_paths = []
    title_count = 0
    for ln in readme_lines:
        if ln.strip() == TITLE:
            title_count += 1
        m = ENTRY_RE.match(ln)
        if not m:
            continue
        p = m.group("path")
        readme[p].append((int(m.group("line")), m.group("msg")))
        if not ordered_paths or ordered_paths[-1] != p:
            ordered_paths.append(p)

    ok = True
    for p in PATHS:
        src = extract_source(p)
        doc = readme.get(p, [])
        print("=== %s : source=%d readme=%d" % (p, len(src), len(doc)))
        if len(src) != len(doc):
            ok = False
        for idx in range(max(len(src), len(doc))):
            s = src[idx] if idx < len(src) else None
            d = doc[idx] if idx < len(doc) else None
            match = (s == d)
            if not match:
                ok = False
            print("%s SRC=%r DOC=%r" % ("OK  " if match else "DIFF", s, d))
        nums = [n for n, _ in doc]
        if nums != sorted(nums) or len(nums) != len(set(nums)):
            ok = False
            print("ORDER/DUP FAIL for", p)

    sorted_ok = ordered_paths == sorted(ordered_paths)
    print("global path group order sorted:", sorted_ok)
    print("title exact occurrences:", title_count)
    print("total README entries:", sum(len(v) for v in readme.values()))
    if not sorted_ok or title_count != 1:
        ok = False

    print("VERIFY_OK" if ok else "VERIFY_FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
