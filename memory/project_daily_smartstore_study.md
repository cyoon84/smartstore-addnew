---
name: project_daily_smartstore_study
description: 매일 저녁 구글/네이버에서 스마트스토어 SEO·상세페이지·정책 관련 최신 글을 검색·정독하고, 배운 점을 Slack 다이제스트로 보고하며 LEARNED_RULES 개선안을 제안하는 데일리 자동화 루틴
metadata:
  type: project
---

사용자 지시(2026-07-06): **"매일 저녁마다 구글/네이버에서 스마트스토어 관련 검색 후 공부하면서 개선해보자."**

**목적:** 네이버 스마트스토어 SEO·상세페이지·검색 알고리즘·등록 정책은 자주 바뀐다. 매일 저녁 최신 정보를 학습해 우리 워크플로(§5 상품명·§8/§10 태그·§15 카테고리·§17 상세)를 지속 개선한다.

**루틴 내용:**
1. 구글/네이버(+ WebSearch·insane-search·naver search MCP)에서 "스마트스토어 상위노출/상세페이지/SEO/네이버 AI 검색/등록 정책" 등 최신 글 검색.
2. 유용한 글 2~3편 정독 → 핵심 실행 포인트 추출.
3. **우리 현황과 대조** — 이미 하는 것 / 갭 판정.
4. **Slack `#new-item`에 다이제스트** — 오늘 배운 것 + 우리에게 적용할 구체 개선안 2~3개.
5. 저위험·명백 개선은 LEARNED_RULES/메모리에 바로 반영 제안(큰 변경은 사장님 확인 후).

**🔄 2026-12-11 변경 — 주 1회 앱 스케줄 작업으로 전환:** launchd 데일리 잡(`com.finchmart.smartstore-study`)은 CLI OAuth 만료로 11/18~12/11 24일간 매일 인증 실패(스크립트의 인증만료 감지 grep 이 `Failed to authenticate` 문구를 못 잡아 Slack 경보도 안 감). 사장님 지시로 앱 scheduled-task **`weekly-smartstore-study`(매주 일요일 21:00, 지난 7일치 글 대상)** 로 바꾸고 launchd plist 는 `.disabled` 로 해제.

**(구) 구현:** 기존 데일리 자동화(SEO 리프레시 launchd 17:00, [[project_seo_refresh_automation]])와 동일하게 **launchd 저녁 잡**으로 헤드리스 실행. 첫 학습 소스: [tokki-ai.com/blog](https://tokki-ai.com/blog) (6편 정독 완료 → §17-1 체류시간 설계 5요소 도출).

**연관:** [[feedback_detail_styled_deco_template]] · [[feedback_senior_copywriting_mindset]] · LEARNED_RULES §17-1.

**🚨 2026-11-16 추가 — 시즌 D-day 가 있으면 요일 로테이션을 깬다:** 수능(11/19) `수능선물` 태그 검증을 10/22(D-28)·10/31(D-19)·11/9(D-10) **세 번 연속** "다음 초콜릿/캔디 작업에서"로 미뤘다가, D-3(11/16)에야 겨우 처리했다 — 그 사이 로테이션이 상세/SEO/리뷰/구매대행 등 다른 주제만 돌아서 실제로 "다음 초콜릿/캔디 작업"이 한 번도 오지 않았다. **원인은 로테이션이 날짜 소멸형 작업(시즌 캘린더에 D-day 가 박힌 항목)을 전혀 우선하지 않는 구조**라는 점.

**규칙:** 스터디 시작 시 `project_seasonal_calendar_2026.md` 를 먼저 훑어 **D-7 이내로 좁혀진 미착수 항목**이 있으면, 그날의 §2 주제 선정을 그 항목으로 강제 전환한다(로테이션 순서 무시). 날짜가 지나면 검증 자체가 무의미해지는 항목(시즌 태그·행사 참여 신청 마감 등)은 "다음에"가 성립하지 않는다 — 로테이션은 상시 유효한 주제에만 쓴다.
