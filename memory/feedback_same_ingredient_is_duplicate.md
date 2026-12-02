---
name: feedback_same_ingredient_is_duplicate
description: 신규 SKU 중복판정 — 함량·용량만 다른 같은 성분/라인도 중복(HOLD), 증거란에 우리 상품번호 있으면 등록 금지
metadata:
  type: feedback
---
우리 스토어에 같은 성분·같은 라인 상품이 있으면 함량·용량·개수가 달라도 중복으로 본다 → 새로 등록하지 말고 HOLD, 사장님이 옵션추가/상세교체/별도등록을 정한다.

**Why:** 2026-12-01 자동파일럿이 웨버 NMN 500mg 90캡슐(13916189580)을 등록했는데 NMN 150mg 100정(11600120691)이 이미 있었다. Aside 가 증거란에 그 번호를 적고 "다른 함량 → 다른 제품"으로 GO, 메인도 증거란을 안 읽었다. 사장님이 새 상세를 기존 리스팅으로 옮기고 새 상품은 삭제.

**How to apply:** research.json 의 store_dup.evidence 를 반드시 읽고, 우리 상품번호가 하나라도 있으면 status 와 무관하게 HOLD. 자동파일럿 SKILL.md §1-3·§2-1 에 반영됨. [[feedback_new_sku_dedup_product_id]] [[project_weekly_new_sku_autopilot]]
