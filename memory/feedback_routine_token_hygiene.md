---
name: feedback_routine_token_hygiene
description: 자동 작업(스케줄)은 smartstore-addnew 폴더에서 돌리지 말 것 — LEARNED_RULES 433KB 자동 임포트로 회당 수백만 토큰
metadata:
  type: feedback
---

**스케줄 작업은 가벼운 폴더에서 돌린다.** `smartstore-addnew/CLAUDE.md` 가 `docs/LEARNED_RULES.md`(433KB)를
임포트해서, 이 폴더에서 시작한 세션은 **턴마다 약 15만 토큰을 다시 읽는다.** 루틴은 대개 자기 절차서만 있으면 된다.

| 작업 | 폴더 |
|---|---|
| 신규 주문 감시 3종 | `/Volumes/External/claude/order-watch` (2026-12-11 이전, 회당 463만→90만) |
| 영수증 폴러 | **`/Volumes/External/claude/profit-expense-tracker`** 가 맞다 — 절차가 전부 그 폴더 스크립트·CLAUDE.md(43KB) 기준 |
| 배송·영수증 감시 같은 1회성 작업 | `order-watch` 처럼 가벼운 폴더, 절차서에 필요한 규칙을 인라인 |

**Why:** 2026-12-14~17 집계 — 총 8.1억 토큰 중 영수증 폴러 1.66억(26회, 회당 640만), 월마트 영수증 감시
0.78억(54회), 주문 감시 0.83억(92회, 회당 90만). 같은 폴러류라도 폴더 하나 차이로 회당 7배. 95%가 캐시 재읽기.

**How to apply:**
- 새 스케줄 작업을 만들 때 폴더부터 정한다. 판단이 필요해 LEARNED_RULES 전체가 꼭 필요한 작업(신규 SKU 자동파일럿·SEO 리프레시)만 이 폴더.
- 작업 폴더는 내가 못 바꾼다(update_scheduled_task 에 없음) — 사장님이 작업 페이지 Edit 에서 바꾼다.
- 1회성 감시는 **끝나면 바로 끈다**. 월마트 감시는 영수증이 12/12 에 이미 장부에 들어왔는데 12/16 까지 30분마다 돌았다.
- 스케줄 설명(cron)이 의도와 맞는지 확인. 자동파일럿이 설명은 "화·목" 인데 cron 은 매일(`0 23 * * *`)이었다 → 12/17 `0 23 * * 2,4` 로 수정.
- `pending_receipts.py --quiet`(세션 시작·매 프롬프트 훅)는 12/17 부터 요약만 출력(56KB → 1.3KB). 상세는 `--quiet` 없이.
