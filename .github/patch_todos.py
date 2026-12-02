# -*- coding: utf-8 -*-
# One-shot patcher: updates only the TODO entry runs for the two files changed
# by the main..dev diff (luffy/deepscaler/utils.py and
# luffy/verl/verl/protocol.py). Every other README byte is preserved.
import difflib
import sys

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


def entry_prefix(path):
    return "- [ ] **" + path + ":"


def is_entry_for(line, path):
    return line.startswith(entry_prefix(path))


def count_all_entries(lines):
    return sum(1 for ln in lines if ln.startswith("- [ ] **"))


def count_path_entries(lines, path):
    pre = entry_prefix(path)
    return sum(1 for ln in lines if ln.startswith(pre))


def replace_path_run(lines, path, items):
    idxs = [i for i, ln in enumerate(lines) if is_entry_for(ln, path)]
    if not idxs:
        raise SystemExit("no entries found for " + path)
    first, last = idxs[0], idxs[-1]
    # Entries for one path must form one contiguous block.
    if list(range(first, last + 1)) != idxs:
        raise SystemExit("non-contiguous entry block for " + path)
    for i in range(first, last + 1):
        if not is_entry_for(lines[i], path):
            raise SystemExit("foreign line inside block for " + path)
    first_line = lines[first]
    if first_line.endswith("\r\n"):
        eol = "\r\n"
    elif first_line.endswith("\n"):
        eol = "\n"
    else:
        eol = "\n"
    block = "".join(
        "- [ ] **{}:{}** - {}{}".format(path, num, msg, eol)
        for num, msg in items
    )
    new_lines = lines[:first] + [block] + lines[last + 1:]
    # Note: block is a single string containing multiple lines; keep it as one
    # element is fine because we join without adding separators.
    return new_lines


def main():
    with open(README, "r", encoding="utf-8", newline="") as f:
        original = f.read()

    if TITLE not in original:
        raise SystemExit("required section title missing")
    if original.count(TITLE) != 1:
        raise SystemExit("section title is not unique")

    lines = original.splitlines(keepends=True)
    before_total = count_all_entries(lines)
    before_utils = count_path_entries(lines, UTILS_PATH)
    before_proto = count_path_entries(lines, PROTO_PATH)
    print("before: total=%d utils=%d proto=%d" % (before_total, before_utils, before_proto))
    assert before_total == 251, before_total
    assert before_utils == 16, before_utils
    assert before_proto == 13, before_proto

    lines = replace_path_run(lines, UTILS_PATH, UTILS_ITEMS)
    lines = replace_path_run(lines, PROTO_PATH, PROTO_ITEMS)

    after_text = "".join(lines)
    after_lines = after_text.splitlines(keepends=True)
    after_total = count_all_entries(after_lines)
    after_utils = count_path_entries(after_lines, UTILS_PATH)
    after_proto = count_path_entries(after_lines, PROTO_PATH)
    print("after: total=%d utils=%d proto=%d" % (after_total, after_utils, after_proto))
    assert after_total == 240, after_total
    assert after_utils == 11, after_utils
    assert after_proto == 7, after_proto
    assert TITLE in after_text
    # Title line byte-identical.
    orig_title_line = [ln for ln in original.splitlines() if TITLE in ln][0]
    new_title_line = [ln for ln in after_text.splitlines() if TITLE in ln][0]
    assert orig_title_line == new_title_line, (orig_title_line, new_title_line)

    diff = difflib.unified_diff(
        original.splitlines(),
        after_text.splitlines(),
        fromfile="README.md (before)",
        tofile="README.md (after)",
        n=2,
        lineterm="",
    )
    print("\n===== DIFF START =====")
    print("\n".join(diff))
    print("===== DIFF END =====\n")

    with open(README, "w", encoding="utf-8", newline="") as f:
        f.write(after_text)
    print("README.md written successfully")


if __name__ == "__main__":
    main()
