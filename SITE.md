# taji.jd8.co.kr — 타지역서비스 플레이스 등록 가입 안내

출장 영업·출장 시공 업종이 타지역서비스(070 번호 개통 + 플레이스 등록)에 가입하도록 안내하는 사이트.
Flask 가 요청 때 조합기(`compose.py`)로 페이지를 그린다. 파일로 만들지 않는다.

## FACTS — 본문에 쓸 수 있는 사실 (사용자 확인 2026-12-03)

- 타지역서비스 = 사무실 없는 지역의 070 번호(회선) 개통 → 쓰던 전화로 연결 → 그 번호로 플레이스 등록
- 요금 회선당 월 1,000원 · 무약정 · 100회선부터
- JD8 에서 가입하면 마케팅 서비스까지 함께 진행. 범위·세부 조건은 "상담에서 안내" (지어내지 않는다)
- 상담: 신청서(/apply) · 카톡 pf.kakao.com/_Izxnxgn/chat · 전화 1566-3046
- 쓰지 않는 말: 등록 승인·순위 보장, 근거 없는 숫자. "승인은 플랫폼 심사 기준", "실제로 갈 수 있는 지역만"은 항상 적는다
- 업종 사실(서비스·검색어·성수기·범위·고르는 기준)은 jd8.co.kr(web_Agency) `data/webdoc/industries.json` + `data/extra_industries.json`(14개 추가)
- 번호는 070 (지역 번호 02·031 아님 — 사용자 정정 2026-12-04). 업종 이름은 사용자가 준 41개 표기 그대로(커텐·폐기물·중고가전·화물·줄눈·페인트시공·방수시공 — build_data.py RENAME)

## 페이지

| 종류 | 주소 | 수 |
|---|---|---|
| 지역 × 업종 (키워드 페이지) | `/{지역}-{업종}-타지역서비스-플레이스-등록/` | 252 × 390 = 98,280 |
| 업종 허브 | `/업종/`, `/업종/{업종}/` | 341 |
| 지역 허브 | `/지역/`, `/지역/{시도}/`, `/지역/{시도}/{지역}/` | 270 |
| Q&A | `/qna/`, `/qna/{질문}/` | 13 |

- 키워드 = "{지역} {업종} 타지역서비스 플레이스 등록"(사용자 결정 2026-12-05). 업종은 브랜드·프랜차이즈 본사 포함 전부(사용자 결정 2026-12-05).
- 형식: composer-patterns §5-1~§5-4 (h1 수식어 · 핵심 요약 · 번호 절 6개 · FAQ 4개 · 관련 링크 3묶음).
- 나눠 열기: `.env` 의 `LAUNCH=YYYY-MM-DD` 부터 0·2·4·6일 뒤 네 번(주소 해시로 25%씩). 없으면 전부 열림. 허브·Q&A 는 처음부터 열림.
- 개정일: 본문·title 을 바꾼 날 `compose.py` 의 `UPDATED` 를 올린다.

## 점검

- 1단계(조합기): `python -I scripts/x_check.py 3000` — 전 페이지 h1·title·description 중복, 40자, 45~80자 + 표본 문단 길이·키워드 수·조사·같은 문장 비율
- 화면·주소: `python -I scripts/smoke.py`
- 2단계(check_all)는 빌드 폴더가 없는 Flask 사이트라 해당 없음 → 배포 뒤 `live_check.py taji.jd8.co.kr`

## 디자인 (2026-12-05 교체 — law_prj 와 같은 방식)

web.jd8.co.kr 디자인을 그대로 쓴다.
- `static/web.css` = jd8_web_prj 빌드 CSS(dist/jd8/_next/static/css/daa6f39405a2a842.css) 복사본, 파란색(#1f5cff) 그대로. 손대지 않는다.
- `static/taji.css` = `.theme-taji` 와 web.jd8 에 없는 것만: 메인 제목(바뀌는 업종명·형광펜), 지도·지역 칸·검색 예시 그림(`templates/_viz.html` 의 map·grid·flow).
- 템플릿은 web.jd8 마크업 클래스 그대로(hd·hero·page-hd·hd-cols·cols·body·side·sec·sh·tbl·faq·related·links·closing·ft·sticky·float·inq).
- web.jd8 CSS 를 바꾸면 이 복사본도 다시 복사한다.

## 운영

- 가입 상담 신청은 `leads.db` 에 쌓이고 관리자 화면 `/admin/`(admin.py, web.jd8·law 와 같은 화면 — 확인함·삭제·비밀번호 변경)에서 본다. 처음 비밀번호는 `.env` 의 `ADMIN_PW`, 화면에서 바꾸면 leads.db 값이 우선. 잊었을 때 `./venv/bin/python admin.py --set-pw`. 점검 `python -X utf8 scripts/test_admin.py`
- `.env` 의 `NAVER_VERIFY` = 네이버 서치어드바이저 소유 확인 태그 content 값(있으면 모든 페이지 head 에 넣는다)
- RSS(`/rss.xml`) = 열린 키워드 페이지 50개, 본문 전체
- 썸네일은 `/og/{주소}.webp` 를 처음 요청받을 때 그려 `static/og/` 에 둔다.
- 데이터 다시 만들기: `python -I scripts/build_data.py` (web_Agency 업종 데이터가 바뀌었을 때)
