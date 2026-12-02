---
name: project-order-watch-routine
description: 네이버+크로켓 신규 주문을 Aside 로 30분/1시간 폴링 → 네이버 발주확인 + Todoist 기입 + 사장님 DM (06:30~01:00, 02~06시 휴지)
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

**2026-12-02 사장님 지시로 범위 확대 — "발주확인, todoist까지 함".** 루틴이 이제 ① 네이버 `신규주문` 건을
Aside 로 **발주확인**(엑셀 다운로드 뒤에, 네이버만 — 크로켓은 조회만) ② 신규분을 **Todoist** 에 기입한다.
Todoist 는 미완료 `사야할 제품들`·`수취인별 주문` 부모가 **한 쌍만 있을 때** 그 밑에 붙이고, 없거나 여러 쌍이면
넣지 않고 DM 으로 묻는다(부모 신규 생성 = 출고일 판단이라 안 함). 재고 있는 품목은 `📦` 표기만, 네스프레소는
`수취인별 주문` 에만 넣고 DM 에 확인 요청([[feedback_nespresso_stock_vs_purchase_check]]).

🚫 여전히 하지 않는 것: 발송처리·취소·송장입력 · **출고일 판단**([[feedback_shipment_basis_packed_recipients]]) ·
Todoist cross off · 재고 차감 · 정산·장부 기입.

**Why:** 30분 간격이면 저녁~새벽 유입을 거의 실시간으로 잡고, 02~06시를 비워 불필요한 실행을 줄인다.
출고일·Todoist 배치 배정을 루틴이 건드리지 않는 건 2026-11-30 *"니멋대로 12/4 12/1 판단하지마"* 지적 때문이다 —
그 지적은 지금도 유효해서, Todoist 기입이 추가된 뒤에도 **어느 부모에 넣을지는 추정하지 않는다.**
