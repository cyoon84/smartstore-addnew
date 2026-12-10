#!/usr/bin/env python3
"""영수증(PDF·이미지)에서 텍스트를 뽑고 금액을 검산한다.

왜 — 영수증을 이미지로 읽으면 건당 1,500~3,000 토큰이 든다. PDF 는 거의 다
텍스트 레이어가 있어서 추출하면 오독 없이 400 토큰대로 끝난다(보유 188건 중 187건).
사진 영수증은 macOS 내장 Vision OCR 로 뽑되, 열전사 영수증은 숫자를 틀리게 읽으므로
(실측: $370.07 → $310.07, 할인 -$4.00 → -$9.00) 반드시 검산 게이트를 통과해야 신뢰한다.

사용:
    python3 scripts/read_receipt.py <영수증경로> [...]
    python3 scripts/read_receipt.py <경로> --raw      # 검산 없이 원문만

출력:
    ── 파일명
    [추출] pdf-text | vision-ocr
    [검산] OK  품목합 185.92 = 소계 185.92 / 소계+세금 210.09 = 총액 210.09
      또는
    [검산] ⚠️ 불일치 — 총액: 소계+세금 370.07 ≠ 적힌 총액 310.07 (차 59.98)
           → OCR 오독 가능성. 원본 이미지를 직접 확인할 것.
    <본문>

검산이 ⚠️ 면 추출값을 그대로 쓰지 말고 원본을 눈으로 볼 것(§0-∞).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile

OCR_SWIFT = r'''
import Foundation
import Vision
import AppKit

let path = CommandLine.arguments[1]
guard let img = NSImage(contentsOfFile: path),
      let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    FileHandle.standardError.write("이미지 로드 실패\n".data(using: .utf8)!)
    exit(1)
}
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.usesLanguageCorrection = false
req.recognitionLanguages = ["en-US", "ko-KR"]
try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
for ob in (req.results ?? []) {
    if let c = ob.topCandidates(1).first { print(c.string) }
}
'''

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".tif", ".tiff", ".webp"}


# ---------------------------------------------------------------- 추출

def extract_pdf(path: str) -> str:
    """PDF 텍스트 레이어 추출. 레이어가 없으면 빈 문자열."""
    try:
        import pypdf
    except ImportError:
        sys.exit("pypdf 가 필요하다: python3 -m pip install pypdf")
    reader = pypdf.PdfReader(path)
    return "\n".join((pg.extract_text() or "") for pg in reader.pages)


def ocr_image(path: str) -> str:
    """macOS 내장 Vision OCR. 설치할 것 없음, 건당 2초."""
    with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as f:
        f.write(OCR_SWIFT)
        script = f.name
    try:
        r = subprocess.run(["swift", script, path], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            return ""
        return r.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""
    finally:
        os.unlink(script)


def pdf_pages_to_images(path: str) -> list[str]:
    """텍스트 레이어 없는 스캔 PDF → 페이지 PNG (macOS sips 사용)."""
    out = []
    tmpdir = tempfile.mkdtemp(prefix="receipt_pdf_")
    png = os.path.join(tmpdir, "page.png")
    r = subprocess.run(["sips", "-s", "format", "png", path, "--out", png],
                       capture_output=True, text=True)
    if r.returncode == 0 and os.path.exists(png):
        out.append(png)
    return out


def read_any(path: str) -> tuple[str, str]:
    """(본문, 추출방식) 을 돌려준다."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        txt = extract_pdf(path)
        if len(txt.strip()) > 100:
            return txt, "pdf-text"
        # 스캔 PDF — 이미지로 바꿔 OCR
        for png in pdf_pages_to_images(path):
            txt += ocr_image(png)
        return txt, "pdf-scan+vision-ocr"
    if ext in IMAGE_EXT:
        return ocr_image(path), "vision-ocr"
    with open(path, "r", errors="replace") as f:
        return f.read(), "plain-text"


# ---------------------------------------------------------------- 검산

MONEY = r"(-?\$?\s*\d{1,3}(?:,\d{3})*\.\d{2})"


def _num(s: str) -> float:
    return float(s.replace("$", "").replace(",", "").replace(" ", ""))


def _last(pattern: str, text: str):
    """마지막 매치를 쓴다 — 영수증은 합계를 아래에 또 적는 경우가 많다."""
    m = re.findall(pattern, text, re.I | re.M)
    return _num(m[-1]) if m else None


# 라벨과 금액 사이 — OCR 은 둘을 다른 줄로 뱉는 일이 흔하다(실측: SUBTOTAL\n345.90).
# 그래서 줄바꿈을 한 번까지 허용하되, 그 사이에 다른 숫자가 끼면 매치하지 않는다.
GAP = r"[^\d\-\n]*\n?[^\d\-\n]*"


# 배달 영수증(우버이츠 등)은 소계와 총액 사이에 수수료·할인 줄이 낀다.
# 부호를 살려 더해야 검산이 성립한다.
FEE_LABELS = (r"Delivery\s*Fee|Service\s*Fee|Small\s*Order\s*Fee|Bag\s*Fee|Tip|Gratuity|"
              r"Discount|Savings|Benefit|Promotion|Credit|Adjustment|"
              r"배달|수수료|할인|봉투")


def _labels_and_values_split(text: str) -> bool:
    """OCR 이 라벨만 몰아서 뱉고 값은 따로 뱉었는지 본다.

    Vision OCR 은 영수증 합계 블록을 'SUBTOTAL / TAX / TOTAL / 345.90 / 24.17 / 310.07'
    처럼 라벨 묶음 + 값 묶음으로 내놓는 일이 있다. 이러면 라벨-값 짝짓기가 불가능하므로
    숫자를 억지로 집지 말고 검산을 포기해야 한다(틀린 검산이 검산 없는 것보다 나쁘다).
    """
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for i, l in enumerate(lines):
        if re.fullmatch(r"\*{0,4}\s*(SUB\s*-?\s*TOTAL|TOTAL|TAX)\s*\*{0,4}", l, re.I):
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if not re.search(r"\d", l) and not re.search(r"\d", nxt):
                return True
    return False


def verify(text: str, how: str = "") -> list[str]:
    """OCR 오독을 잡기 위한 검산.

    🔑 검산의 목적은 OCR 이 숫자를 틀리게 읽었는지 잡는 것뿐이다.
    PDF 텍스트 레이어는 원문 글자를 그대로 꺼낸 것이라 오독이 구조적으로 불가능하므로
    산술 검산을 걸지 않는다 — 걸면 배달 영수증의 수수료 줄 때문에 거짓 경고만 난다.
    """
    if how == "pdf-text":
        return ["원문 추출(PDF 텍스트 레이어) — 오독 위험 없어 산술 검산 생략"]

    if _labels_and_values_split(text):
        return ["⚠️ 검산 불가 — OCR 이 라벨과 금액을 따로 뱉어 짝짓기가 안 된다. 원본을 직접 볼 것."]

    if re.search(FEE_LABELS, text, re.I):
        return ["⚠️ 검산 불가 — 수수료·할인 줄이 있어 '소계+세금=총액' 이 성립하지 않는다. 원본을 직접 볼 것."]

    notes = []
    sub = _last(r"(?:SUB\s*-?\s*TOTAL|Item\s+Subtotal|Sous-Total[^\n]*?Subtotal|소\s*계)" + GAP + MONEY, text)
    tax = _last(r"(?:TOTAL\s+TAX|\bTAX\b|\bHST\b|\bTaxes?\b)" + GAP + MONEY, text)
    # SUBTOTAL 안의 TOTAL 에 걸리지 않게 앞에 SUB 가 오는 경우를 제외한다.
    tot = _last(r"(?<!SUB)(?<!Sub)(?:\*{2,4}\s*)?\bTOTAL\b(?!\s*TAX)" + GAP + MONEY, text)

    if sub is None or tot is None:
        return [f"검산 생략 — 소계 {sub if sub is not None else '못 찾음'} / 총액 {tot if tot is not None else '못 찾음'}"]

    notes.append(f"읽은 값: 소계 {sub:.2f} / 세금 {tax or 0:.2f} / 총액 {tot:.2f}")
    expect = sub + (tax or 0)
    if abs(expect - tot) < 0.02:
        notes.append(f"OK — 소계+세금 {expect:.2f} = 총액 {tot:.2f}")
    else:
        notes.append(
            f"⚠️ 불일치 — 소계+세금 {expect:.2f} ≠ 적힌 총액 {tot:.2f} (차 {abs(expect - tot):.2f})"
            "\n       → OCR 오독 가능성. 원본을 직접 확인할 것(§0-∞)."
        )
    return notes


# ---------------------------------------------------------------- main

def main(argv: list[str]) -> int:
    raw = "--raw" in argv
    paths = [a for a in argv[1:] if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return 2

    for p in paths:
        if not os.path.exists(p):
            print(f"── {p}\n[오류] 파일 없음\n")
            continue
        text, how = read_any(p)
        print(f"── {os.path.basename(p)}")
        print(f"[추출] {how} · {len(text):,}자 ≈ {len(text) / 3.5:,.0f}토큰")
        if not raw:
            for n in verify(text, how):
                print(f"[검산] {n}")
        print()
        print(text.strip())
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
