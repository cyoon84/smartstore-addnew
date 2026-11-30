---
name: project-order-watch-routine
description: 네이버+크로켓 신규 주문을 Aside 로 30분/1시간 폴링하는 상설 루틴 (06:30~01:00, 02~06시 휴지)
metadata:
  type: project
---

주문이 캐나다 동부 **저녁 5시 ~ 다음날 오전 11시**에 몰려서, 그 구간을 놓치지 않게 상설 감시 루틴을 만들었다
(2026-11-30 사장님 지시). 절차 원본 = **`docs/ROUTINE_ORDER_CHECK.md`**.

| 구간(동부) | 주기 | 스케줄 작업 |
|---|---|---|
| 06:30 | 1회 | `order-watch-0630` |
| 07:00~22:30 | 30분 | `order-watch-day` |
| 23:00·00:00·01:00 | 1시간 | `order-watch-night` |
| 02:00~06:00 | 안 돎 | — |

**How to apply:** 조회는 **Aside 로만**(셀러센터 접근 차단, [[reference_smartstore_page_access_blocked]]). 신규 판정 키는
**주문번호**(네이버 `상품주문번호`·크로켓 `주문번호`), 상태는 `output/order_watch/seen_orders.json`. 신규가 있으면
사장님 Slack DM(`channel_id: U0B1TFC186Q`)만, 0건이면 무전송. 상품명은 원본 글자 그대로([[feedback_product_name_verbatim]]).

🚫 루틴이 하지 않는 것: Todoist 기입 · **출고일 판단**([[feedback_shipment_basis_packed_recipients]]) · 재고 차감 ·
정산·장부 기입 · 발주확인·발송처리 등 상태 변경.

**Why:** 30분 간격이면 저녁~새벽 유입을 거의 실시간으로 잡고, 02~06시를 비워 불필요한 실행을 줄인다.
출고일·Todoist 배치 배정을 루틴이 건드리지 않는 건 2026-11-30 *"니멋대로 12/4 12/1 판단하지마"* 지적 때문이다 —
신규 주문은 **알리는 것까지가 내 일**이다.
