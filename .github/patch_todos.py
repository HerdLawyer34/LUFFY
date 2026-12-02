# -*- coding: utf-8 -*-
# Idempotent one-shot patcher for the README "Complete TODO List" section.
# It only rewrites the contiguous entry blocks for the two .py files changed
# by the main..dev diff. Every other README line is preserved byte-for-byte.
import collections
import difflib
import re

README = "README.md"
TITLE = "### \U0001F4DD Complete TODO List"

UTILS_PATH = "luffy/deepscaler/utils.py"
PROTO_PATH = "luffy/verl/verl/protocol.py"

UTILS_ITEMS = [
    (45, "Add logging for API calls and errors"),
    (46, "Support batch processing for multiple prompts"),
    (47, "Add timeout configuration for API calls"),
    (107, "Implement Vertex AI initialization and authentication"),
    (108, "Configure safety settings for content generation"),
    (109, "Set up GenerativeModel with proper system instructions"),
    (110, "Implement retry logic with exponential backoff"),
    (111, "Add comprehensive error handling for API access issues"),
    (112, "Handle rate limiting and quota management"),
    (113, "Implement response validation and text extraction"),
    (114, "Add support for different generation configurations"),
]

PROTO_ITEMS = [
    (114, "Optimize memory usage during tensor reshaping"),
    (115, "Add support for different tensor types and shapes"),
    (136, "Optimize tensor view operations for performance"),
    (137, "Add error handling for invalid batch dimensions"),
    (169, "(zhangchi.usc1992) add consistency check"),
    (265, "we can actually lift this restriction if needed"),
    (351, "(zhangchi.usc1992) whether to copy"),
]

ENTRY_RE = re.compile(
    r'^- \[ \] \*\*(?P<path>[^*]+):(?P<line>\d+)\*\* - (?P<msg>.*)$'
)


def parse_entries(lines):
    entries = []
    nonstd = []
    for idx, raw in enumerate(lines):
        body = raw.rstrip("\r\n")
        m = ENTRY_RE.match(body)
        if m:
            entries.append((idx, m.group("path"), int(m.group("line")), m.group("msg")))
        elif body.startswith("- [ ]") or body.startswith("- [x]"):
            nonstd.append((idx, body))
    return entries, nonstd


def prefix_for(path):
    return "- [ ] **" + path + ":"


def path_indices(lines, path):
    pre = prefix_for(path)
    return [i for i, ln in enumerate(lines) if ln.startswith(pre)]


def render_block(path, items, eol):
    return [
        "- [ ] **{}:{}** - {}{}".format(path, num, msg, eol)
        for num, msg in items
    ]


def replace_run(lines, path, items):
    idxs = path_indices(lines, path)
    if not idxs:
        raise SystemExit("no entries found for " + path)
    first, last = idxs[0], idxs[-1]
    if list(range(first, last + 1)) != idxs:
        raise SystemExit("non-contiguous block for " + path)
    pre = prefix_for(path)
    for i in range(first, last + 1):
        if not lines[i].startswith(pre):
            raise SystemExit("foreign line inside block for " + path)
    eol = "\r\n" if lines[first].endswith("\r\n") else "\n"
    block = render_block(path, items, eol)
    return lines[:first] + block + lines[last + 1:]


def current_block(lines, path):
    out = []
    for i in path_indices(lines, path):
        m = ENTRY_RE.match(lines[i].rstrip("\r\n"))
        if m:
            out.append((int(m.group("line")), m.group("msg")))
    return out


def main():
    with open(README, "r", encoding="utf-8", newline="") as f:
        original = f.read()

    if TITLE not in original:
        raise SystemExit("required section title missing")
    if original.count(TITLE) != 1:
        raise SystemExit("section title not unique")

    orig_lines = original.splitlines(keepends=True)
    entries, nonstd = parse_entries(orig_lines)
    print("strict entries:", len(entries))
    print("non-standard checkbox lines:", len(nonstd))
    for idx, body in nonstd[:50]:
        print("  NONSTD L%d: %r" % (idx + 1, body))

    groups = collections.Counter(p for _, p, _, _ in entries)
    print("path groups (%d):" % len(groups))
    for p in sorted(groups):
        print("  GROUP %3d  %s" % (groups[p], p))

    before_utils = groups.get(UTILS_PATH, 0)
    before_proto = groups.get(PROTO_PATH, 0)
    print("before utils=%d proto=%d total=%d" %
          (before_utils, before_proto, len(entries)))

    desired_utils = list(UTILS_ITEMS)
    desired_proto = list(PROTO_ITEMS)
    already_utils = current_block(orig_lines, UTILS_PATH) == desired_utils
    already_proto = current_block(orig_lines, PROTO_PATH) == desired_proto
    print("idempotency: utils_done=%s proto_done=%s" %
          (already_utils, already_proto))

    if already_utils and already_proto:
        print("README already in desired state; no write needed")
        return

    assert before_utils == 16, "expected 16 utils entries, got %d" % before_utils
    assert before_proto == 13, "expected 13 proto entries, got %d" % before_proto

    new_lines = list(orig_lines)
    new_lines = replace_run(new_lines, UTILS_PATH, UTILS_ITEMS)
    new_lines = replace_run(new_lines, PROTO_PATH, PROTO_ITEMS)

    after_text = "".join(new_lines)
    after_lines = after_text.splitlines(keepends=True)
    after_entries, after_nonstd = parse_entries(after_lines)
    after_groups = collections.Counter(p for _, p, _, _ in after_entries)
    print("after utils=%d proto=%d total=%d" %
          (after_groups.get(UTILS_PATH, 0),
           after_groups.get(PROTO_PATH, 0),
           len(after_entries)))

    assert after_groups.get(UTILS_PATH) == 11
    assert after_groups.get(PROTO_PATH) == 7
    assert len(after_entries) == len(entries) - 11
    assert len(after_nonstd) == len(nonstd)

    for path in (UTILS_PATH, PROTO_PATH):
        nums = [ln for _, p, ln, _ in after_entries if p == path]
        assert nums == sorted(nums), path
        assert len(nums) == len(set(nums)), ("dup lines", path)

    def other_paths(parsed):
        return [p for _, p, _, _ in parsed if p not in (UTILS_PATH, PROTO_PATH)]
    assert other_paths(entries) == other_paths(after_entries)

    orig_title = [ln for ln in original.splitlines() if TITLE in ln][0]
    new_title = [ln for ln in after_text.splitlines() if TITLE in ln][0]
    assert orig_title == new_title

    diff = list(difflib.unified_diff(
        original.splitlines(), after_text.splitlines(),
        fromfile="before", tofile="after", n=1, lineterm=""))
    targets = (UTILS_PATH, PROTO_PATH)
    changed = 0
    for d in diff:
        if (d.startswith("-") and not d.startswith("---")) or \
           (d.startswith("+") and not d.startswith("+++")):
            changed += 1
            assert any(t in d for t in targets), "unexpected changed line: " + d
    print("changed diff lines:", changed)
    print("\n===== DIFF =====")
    print("\n".join(diff))
    print("===== END DIFF =====\n")

    with open(README, "w", encoding="utf-8", newline="") as f:
        f.write(after_text)
    print("README.md written")


if __name__ == "__main__":
    main()
