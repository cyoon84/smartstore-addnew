#!/usr/bin/env python3
"""장부(COGS) 의 네스프레소 구매 ↔ 재고 시트 로트 대조.

LEARNED_RULES §23 — 네스프레소를 사면 **그 주문의 전 품목**을 그 자리에서 재고 로트로
등록해야 한다. 정산 COGS 에만 넣고 재고 행을 안 만들면 시트가 영원히 "재고 0" 으로 보이고,
실물은 집에 쌓인다(2026-10-29~11-26 볼드·NOLA 5건 누락 사고).

이 스크립트는 "장부에 네스프레소 구매가 있는 날짜인데 재고 시트에 그 날짜 로트가 하나도
없는" 건을 뽑는다. 캘거리 구매는 별도 갈래라 제외.

    python3 scripts/nespresso_lot_check.py [--days 90]
"""
import argparse, glob, os, re, sys
import pandas as pd

LEDGER = os.path.expanduser('/Volumes/External/claude/profit-expense-tracker/장부.xlsx')
INV_GLOB = '/Volumes/External/claude/smartstore-addnew/output/inventory/재고관리_*.xlsx'
CALGARY = re.compile(r'Calgary|캘거리|Chinook|Market Mall|Ayoung', re.I)
NESPRESSO = re.compile(r'nespresso|네스프레소', re.I)
# 스타벅스 버츄오 호환 캡슐 등은 네스프레소 본사 구매가 아니므로 제외
NOT_OURS = re.compile(r'Starbucks|스타벅스|Walmart|Canadian Tire|Metro|Amazon|Costco|Uber', re.I)


def latest_inventory():
    fs = [f for f in glob.glob(INV_GLOB) if not os.path.basename(f).startswith('~$')
          and '.bak' not in os.path.basename(f)]
    if not fs:
        sys.exit('재고 엑셀을 찾을 수 없습니다.')
    return max(fs, key=os.path.getmtime)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=90, help='최근 N일만 검사 (기본 90)')
    a = ap.parse_args()

    led = pd.read_excel(LEDGER, sheet_name='물건산거 (COGS)')
    dates = pd.to_datetime(led.iloc[:, 0], errors='coerce')
    cutoff = pd.Timestamp.now().normalize() - pd.Timedelta(days=a.days)

    buys = []
    for i, r in led.iterrows():
        d = dates[i]
        if pd.isna(d) or d < cutoff:
            continue
        blob = ' '.join(str(r.iloc[j]) for j in (1, 7))
        if not NESPRESSO.search(blob) or CALGARY.search(blob):
            continue
        if NOT_OURS.search(str(r.iloc[1])):
            continue
        buys.append((d.date(), i + 2, r.iloc[4], str(r.iloc[1])[:70]))

    inv_path = latest_inventory()
    inv = pd.read_excel(inv_path)
    lot_dates = set(
        pd.to_datetime(
            inv[inv['상품명'].astype(str).str.contains('네스프레소', na=False)]['사입일'],
            errors='coerce').dt.date.dropna())

    missing = [b for b in buys if b[0] not in lot_dates]
    print(f"재고 시트: {os.path.basename(inv_path)}")
    print(f"최근 {a.days}일 네스프레소 구매 {len(buys)}건 (캘거리 제외)")
    if not missing:
        print("✅ 전부 재고 로트로 등록돼 있습니다.")
        return 0
    print(f"\n🚨 재고 로트가 없는 구매 {len(missing)}건 — 산 수량 전부를 로트로 등록할 것:")
    for d, row, amt, m in missing:
        print(f"  · {d} | 장부 {row}행 | ${amt} | {m}")
    print("\n(산 수량 전부를 넣는다. '이번 출고에 쓸 만큼'만 넣으면 남는 분이 장부에서 사라진다.)")
    return 1


if __name__ == '__main__':
    sys.exit(main())
