#!/usr/bin/env python3
"""LEARNED_RULES.md 섹션 찾아 읽기 (2026-12-17 신설).

CLAUDE.md 가 LEARNED_RULES 전체(433KB)를 임포트하던 걸 핵심본(docs/RULES_CORE.md)으로 바꿨다.
나머지는 필요할 때 이 스크립트로 해당 섹션만 꺼내 읽는다.

  python3 scripts/rules.py 20-3          # §20-3 본문 (하위 ###·#### 포함)
  python3 scripts/rules.py 7-1-0 20-8-2  # 여러 개
  python3 scripts/rules.py --toc         # 목차 (줄번호 · 제목)
  python3 scripts/rules.py --grep 기프트카드   # 그 단어가 들어간 섹션 목록
  python3 scripts/rules.py --toc 20      # §20 아래 목차만
"""
import os, re, sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "LEARNED_RULES.md")
HEAD = re.compile(r"^(#{2,4})\s+(.*)$")
SID = re.compile(r"(?<![\w-])(\d+(?:-[0-9A-Z∞]+)*|0-∞)\.")


def load():
    lines = open(PATH, encoding="utf-8").read().split("\n")
    heads = []
    for i, ln in enumerate(lines):
        m = HEAD.match(ln)
        if not m:
            continue
        sid = SID.search(m.group(2))
        heads.append((i, len(m.group(1)), sid.group(1) if sid else "", m.group(2)))
    return lines, heads


def section(lines, heads, k):
    i, lvl, sid, title = heads[k]
    end = len(lines)
    for j, l2, _, _ in heads[k + 1:]:
        if l2 <= lvl:
            end = j
            break
    return "\n".join(lines[i:end]).rstrip()


def main(argv):
    lines, heads = load()
    if not argv:
        print(__doc__)
        return
    if argv[0] == "--toc":
        pre = argv[1] if len(argv) > 1 else ""
        for i, lvl, sid, title in heads:
            if pre and not (sid == pre or sid.startswith(pre + "-")):
                continue
            print(f"{i+1:5d} {'  '*(lvl-2)}{title[:90]}")
        return
    if argv[0] == "--grep":
        w = " ".join(argv[1:])
        for k, (i, lvl, sid, title) in enumerate(heads):
            # 하위 섹션 제외한 자기 본문만 검색
            end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
            n = sum(w in l for l in lines[i:end])
            if n:
                print(f"§{sid or '?':10s} ({n}) {title[:80]}")
        return
    for q in argv:
        q = q.lstrip("§")
        hits = [k for k, h in enumerate(heads) if h[2] == q]
        if not hits:
            print(f"[없음] §{q} — `--toc` 또는 `--grep` 으로 찾아보세요", file=sys.stderr)
            continue
        for k in hits:
            print(section(lines, heads, k))
            print()


if __name__ == "__main__":
    main(sys.argv[1:])
