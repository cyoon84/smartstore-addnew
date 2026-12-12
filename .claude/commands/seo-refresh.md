---
description: 판매중 상품에서 SEO 비부합 2개를 골라 상품명·태그·상세를 재작성하고 Aside 로 실제 적용한 뒤 Slack 알림
argument-hint: [선택: 개수 N (기본 2), sample M (기본 12)]
---

스마트스토어(finchmart_ca) **판매중 상품 중 네이버 SEO 가이드에 안 맞는 것**을 매일 골라
상품명·태그·상세페이지를 새로 만들고 **Aside 로 스마트스토어에 실제 적용**한 뒤 Slack 으로 알린다. 입력(선택): $ARGUMENTS

너는 오케스트레이터다. 무거운 단계는 서브에이전트(`seo-auditor`·`product-extractor`·`listing-writer`)에
위임하고, 샘플링·선정·저장·Slack·로그는 직접 소유한다. 서브에이전트 spawn 불가 환경이면
각 에이전트 파일을 역할 플레이북으로 읽어 인라인 수행(graceful degradation).

## 파이프라인

1. **샘플 추출** — `python3 scripts/seo_pick.py --sample 12 --seed <오늘날짜YYYYMMDD>` 실행.
   최신 `guide/Product_*.csv`(판매중·전시중, 이미 처리한 건 제외)에서 12개 후보 JSON 을 받는다.

2. **SEO 감사** — 후보 각각을 `seo-auditor` 로 감사(Agent 툴, subagent_type: seo-auditor).
   입력: 후보의 title_ko·category·brand·attributes **+ is_group/group_product_id**. 반환: 판정 + 위반 항목 + 우선순위 점수.
   병렬로 돌려도 됨. **그룹상품(is_group=True)은 상품명 콤마-옵션 형식을 위반으로 보지 않는다**(seo-auditor 규칙).

3. **비부합 2개 선정** — 감사 결과에서 **위반 있는 것만** 우선순위 점수 내림차순 정렬 → 상위 **2개**(인자로 N 주면 N개).
   비부합이 2개 미만이면 `--sample` 키워 한 번 더 추출·감사. 그래도 없으면 "오늘은 비부합 없음" 보고하고 종료.

4. **🆕 Aside 1차 — 현재 상태 덤프 (2026-12-11, 사장님: "가이드만 주지 말고 실제로 바꿔")**
   나는 셀러센터·스토어 페이지에 접근이 막혀 있다(429). 그래서 재작성 전에 Aside 로 **지금 실제 등록 상태**를 받아온다.
   `aside session list` 가 에러면(앱 미실행·미로그인) Slack 에 "Aside 연결 안 됨 — SEO 리프레시 미실행" 보내고 종료.
   `aside exec --permission full-access --json --timeout 30m "<프롬프트>"` 한 번에 선정 상품 전부. 프롬프트에 넣을 것:
   - 작업 폴더 `/Volumes/External/claude/smartstore-addnew`, 먼저 `docs/ASIDE_PLAYBOOK.md` §9·§9-1 읽기
   - 상품번호 목록 + is_group/group_product_id
   - 상품마다 상품수정(그룹이면 그룹상품수정) 화면을 **열어보기만** 하고(저장 금지) 아래를
     `output/seo_refresh/<YYYYMMDD>/<상품번호>_before.json` 에 쓸 것:
     `{product_id, origin_no, status(판매중 여부), title, tags[], category, brand, is_group, group_id, editor_type, detail_html(전문)}`
     — `detail_html` 은 `/api/products/detail-contents/{originNo}` 또는 HTML 작성 textarea 원문 그대로.
   - 마지막 줄 `BEFORE_DUMPED: <상품번호들>` / 못 연 상품은 `BEFORE_FAILED: <번호> <사유>`
   판매중이 아니거나 덤프 실패한 상품은 이번 회차에서 빼고 감사 결과에서 다음 후보로 채운다(없으면 줄어든 채 진행).
   🔑 `_before.json` 이 **원복용 백업**이다. 절대 지우지 말 것.

5. **재생성 (메인)** — 선정된 상품 각각:
   a. 제품 사실은 `_before.json` 의 기존 상세 + CSV 필드 + 로컬 `output/new-item/` 산출물(있으면)에서 가져온다. 없는 사양은 비워둔다(§9).
   b. `listing-writer` 로 새 상품명·태그·detail.html 작성. **입력에 seo-auditor 위반 항목·개선 방향 + is_group + `_before.json` 의 기존 상세** 전달.
      - 🔴 **기존 상세의 이미지 URL(`shop-phinf.pstatic.net` 등)은 그대로 재사용**한다. 새 이미지를 만들거나 빼지 않는다.
      - 🔴 **그룹상품(is_group=True)**: 상품명 보존(new_title=old_title). 상세·태그만. 그룹 상세가 '공통 등록'이면 그룹 전체 상세가 바뀐다는 점을 등록정보에 적는다.
      - 🟠 **묶음(서로 다른 상품) 플래그**: 재생성·적용 안 함. Slack 에 "⚠️ 분리 필요(셀러 작업)".
      - 일반(단일)상품: 상품명도 새로 작성(§5, 50자 내외, 홍보성 단어 금지).
   c. 적용 전 자가검사: §18-2 금칙어 grep 0건 · 4바이트 이모지 중 국기 0건(§17-6) · em dash 0건 · 상품명 50자 내외 · 태그 10개 이내.
      걸리면 고치고, 못 고치면 그 상품은 적용 대상에서 뺀다.
   d. `output/seo_refresh/<YYYYMMDD>/` 에 저장: `<상품번호>_after.json`(`{product_id, new_title, tags[], detail_path, apply_title(bool), apply_tags(bool), apply_detail(bool)}`), `<slug>_seo_detail.html`, `<slug>_seo_등록정보.md`(전/후·위반사유).

6. **🆕 Aside 2차 — 실제 적용**
   `aside exec --permission full-access --json --timeout 45m "<프롬프트>"`. 프롬프트에 넣을 것:
   - `docs/ASIDE_PLAYBOOK.md` §9·§9-1 그대로 따를 것
   - 상품마다 `<상품번호>_after.json` 을 읽고 `apply_*` 가 true 인 것만 바꿀 것: 상품명 / 태그(검색설정, 자동완성 정확일치만 — 안 되는 태그는 건너뛰고 기록) / 상세(🚨 **에디터 유형을 'HTML 작성'(editorType NONE)으로 바꾼 뒤** textarea 에 `<slug>_seo_detail.html` 전문을 그대로 넣는다. 스마트에디터ONE 의 'HTML 변환' 으로 넣으면 inline style 이 빠져 피치 프레임·말풍선 라벨 디자인이 사라진다 — 2026-12-11 너즈 그룹에서 실제로 빠져서 재작업. 저장 후 `/api/products/detail-contents/{originNo}` 에 `style=` 가 남아 있는지 확인)
   - **그 외 설정(가격·옵션·배송·카테고리·브랜드·이미지·판매기간)은 절대 건드리지 말 것.** 저장 전 이 값들이 `_before.json` 과 같은지 확인.
   - 저장 → "상품수정이 완료되었습니다" 확인 → 구매자 페이지(`https://smartstore.naver.com/finchmart_ca/products/<번호>`)에서 상품명·상세 첫 화면 확인
   - 결과를 `output/seo_refresh/<YYYYMMDD>/<상품번호>_applied.json`(`{applied_title, applied_tags[], skipped_tags[], detail_replaced, saved, buyer_page_ok, note}`) 에 쓸 것
   - 막히면 그 상품은 저장하지 말고 멈춘 뒤 사유 기록. 마지막 줄 `APPLIED: <번호들>` / `APPLY_FAILED: <번호> <사유>`
   타임아웃이면 `aside session list` → `aside session resume <id>` 로 이어 받는다. 2회 연속 실패면 중단·보고.
   메인은 `_applied.json` 을 열어 실제로 저장됐는지 검산한다. **Aside 보고만 믿고 "적용 완료" 라고 쓰지 않는다.**

7. **로그 기록** — `output/seo_refresh/seo_refresh_log.csv` 에 행 추가 (없으면 헤더 생성):
   `date,product_id,old_title,new_title,violations,detail_path,applied`. applied = `yes`/`partial`/`no(<사유>)`.
   다음 실행에서 중복 선정 방지.

8. **Slack 알림** — `python3 scripts/slack_notify.py --text "<요약>"`:
   ```
   🔧 SEO 리프레시 (YYYY-MM-DD) — 적용 N건 / 실패 M건
   1) ✅ 적용됨 — https://smartstore.naver.com/finchmart_ca/products/<번호>
      [전] <old_title>
      [후] <new_title>
      위반: <핵심 사유 1~2개> · 태그 <적용 개수>/<후보 개수> · 상세 교체됨
   2) ❌ 적용 실패 — <사유> (산출물: output/seo_refresh/<날짜>/...)
   원복 필요하면 output/seo_refresh/<날짜>/<번호>_before.json 에 이전 상태가 있습니다.
   ```

## 규칙
- 부합 상품을 억지로 건드리지 않는다(seo-auditor 가 "부합" 판정하면 제외). 멀쩡한 걸 바꾸면 SEO 손해.
- 데이터 진실성(§9): 재추출 안 된 사양은 비워둠. 가짜 데이터·미검증 활용팁 금지.
- 상품명 §5, 태그 §8/§10, detail.html §7(베어 fragment) 규칙 그대로.
- 가격·발송·옵션·카테고리·이미지는 건드리지 않는다(상품명·태그·상세만 대상). Aside 에게도 같은 제한을 건다.
- 무인 실행이면 AskUserQuestion 금지 — 애매하면 그 상품은 적용하지 않고 Slack 에 사유를 남긴다.
- 진행 단계는 TodoWrite 로 기록.
