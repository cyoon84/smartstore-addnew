#!/usr/bin/env python3
"""정산에는 반영됐는데 재고 차감이 빠진 로트를 찾는다.

왜 — 출고(정산 COGS 기입)와 재고 차감이 다른 시점에 일어나서, 정산 md 는 "재고 148행에서
4개 썼다" 고 적혀 있는데 재고 엑셀의 판매수량은 0 으로 남는 일이 생긴다. 그러면 이미 나간
물건을 있는 재고로 보고 다음 주문에 또 쓴다(2026-12-10 리츠 148행, ₩9,312어치).

읽기만 한다 — 재고 엑셀을 고치지 않는다. 플래그를 보고 사람이 판단한다(§0-∞).

사용:
    python3 scripts/check_inventory_sync.py
    python3 scripts/check_inventory_sync.py --since 2026-11-01   # 그 날짜 이후 정산만
"""
from __future__ import annotations

import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV_GLOB = os.path.join(ROOT, "output/inventory/재고관리_*.xlsx")
SETTLE_GLOB = os.path.join(ROOT, "output/settlement/정산_*.md")

# 정산 md 에서 로트를 가리키는 표현: "재고 148행", "(재고 142행 2 @₩1,004)", "재고관리 157행"
LOT_REF = re.compile(r"재고(?:관리)?\s*(\d{1,4})\s*행")

# 🔑 같은 "재고 N행" 표현이 두 가지로 쓰인다. 이걸 안 가르면 오탐이 5/7 로 나온다(2026-12-10 실측).
#   ① 등록 — "전량 재고 126행 신설", "남는 1개는 재고 131행", "미도착으로 등록" → 쓴 게 아니다
#   ② 소비 — "한관희 … (재고 153행 ₩17,758)" → COGS 로 나갔으니 판매수량이 올라야 한다
REGISTER_CUE = re.compile(r"신설|등록|남는|남은|되돌|선례|미도착|전환|잔여|개는|개를")
# 재고 전환 대기 표현 — 다른 배치 수요를 안 세서 잉여로 잘못 보는 경우가 있다
PENDING = re.compile(r"재고\s*전환\s*대상|수취인\s*미정|잉여")


def latest_inventory() -> str:
    files = [f for f in glob.glob(INV_GLOB) if not os.path.basename(f).startswith("~$")]
    if not files:
        sys.exit(f"재고 파일이 없다: {INV_GLOB}")
    return max(files, key=os.path.getmtime)


def load_inventory(path: str):
    import openpyxl
    ws = openpyxl.load_workbook(path).active
    hdr = [c.value for c in ws[1]]
    col = {h: i + 1 for i, h in enumerate(hdr) if h}
    rows = {}
    for r in range(2, ws.max_row + 1):
        name = ws.cell(r, col["상품명"]).value
        if not name:
            continue
        cur_raw = ws.cell(r, col["현재고"]).value
        rows[r] = {
            "상품명": str(name),
            "매입처": str(ws.cell(r, col["매입처"]).value or ""),
            "사입": ws.cell(r, col["사입수량"]).value or 0,
            "판매": ws.cell(r, col["판매수량"]).value or 0,
            "단가": ws.cell(r, col["사입단가(₩)"]).value or 0,
            "메모": str(ws.cell(r, col["메모"]).value or ""),
            "현재고칸": cur_raw,
        }
    return rows


def main(argv: list[str]) -> int:
    since = None
    if "--since" in argv:
        since = argv[argv.index("--since") + 1]

    inv_path = latest_inventory()
    inv = load_inventory(inv_path)

    # 정산 md 가 참조한 로트를 모은다
    refs: dict[int, set[str]] = {}
    for f in sorted(glob.glob(SETTLE_GLOB)):
        base = os.path.basename(f)
        if since and re.search(r"(\d{4}-\d{2}-\d{2})", base):
            if re.search(r"(\d{4}-\d{2}-\d{2})", base).group(1) < since:
                continue
        text = open(f, encoding="utf-8").read()
        for m in LOT_REF.finditer(text):
            # 그 참조가 들어있는 줄만 본다 — 등록 문구면 소비로 세지 않는다.
            ls = text.rfind("\n", 0, m.start()) + 1
            le = text.find("\n", m.end())
            line = text[ls: le if le != -1 else len(text)]
            if REGISTER_CUE.search(line):
                continue
            refs.setdefault(int(m.group(1)), set()).add(base)

    print(f"재고 파일: {os.path.basename(inv_path)} ({len(inv)}행)")
    print(f"정산에서 참조된 로트: {len(refs)}개\n")

    # ① 정산은 썼는데 판매수량이 0 — 가장 위험하다(없는 재고를 또 쓴다)
    bad = []
    for r, files in sorted(refs.items()):
        row = inv.get(r)
        if not row:
            continue
        if (row["판매"] or 0) == 0 and (row["사입"] or 0) > 0:
            bad.append((r, row, files))

    if bad:
        print("🚨 정산이 이 로트를 썼는데 재고 판매수량이 0 — 차감 누락 의심")
        for r, row, files in bad:
            loss = (row["사입"] or 0) * (row["단가"] or 0)
            print(f"  {r}행 | {row['상품명'][:40]}")
            print(f"        {row['매입처'][:46]} | 사입 {row['사입']} · 판매 0 · 개당 ₩{row['단가']:,} (최대 ₩{loss:,})")
            print(f"        참조: {', '.join(sorted(files))}")
    else:
        print("✅ 차감 누락 의심 없음")

    # ② 현재고 칸이 수식이 아니라 숫자 — 사람이 박아둔 옛 실사값일 수 있다(§19)
    hard = [(r, row) for r, row in inv.items()
            if isinstance(row["현재고칸"], (int, float))
            and (row["사입"] or 0) - (row["판매"] or 0) != row["현재고칸"]]
    if hard:
        print("\n⚠️ 현재고 칸이 숫자인데 사입−판매와 안 맞는다 (옛 하드코딩 의심)")
        for r, row in hard:
            print(f"  {r}행 | {row['상품명'][:40]} | 칸 {row['현재고칸']} vs 사입−판매 {(row['사입'] or 0) - (row['판매'] or 0)}")

    # ③ 잔여가 남은 로트 — 다음 주문에 쓸 수 있는 실재고
    live = [(r, row) for r, row in inv.items() if (row["사입"] or 0) - (row["판매"] or 0) > 0]
    print(f"\n📦 잔여 있는 로트 {len(live)}개")
    for r, row in sorted(live):
        qty = (row["사입"] or 0) - (row["판매"] or 0)
        tag = " · 수취인 미정" if PENDING.search(row["메모"]) else ""
        print(f"  {r}행 | {row['상품명'][:44]:44s} | {qty}개 @₩{row['단가']:,}{tag}")

    print("\n🔑 잉여를 세기 전에 그 SKU 의 **다른 배치 수요까지** 확인할 것 — "
          "한 배치만 보고 잉여로 잡았다가 다른 수취인분이었던 적이 있다(2026-12-10 오레오 메이플).")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
