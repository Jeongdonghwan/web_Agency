# law.jd8.co.kr — 법률·전문직 사무소 홈페이지 제작 안내

변호사·법무사·세무사·회생 분야 사무소가 홈페이지 제작을 상담 신청하도록 안내하는 사이트. web.jd8.co.kr(jd8_web_prj)을 기준으로 법률 쪽만 따로 낸 것.
web.jd8 의 법률 페이지(시·도 단위, 약 6,500쪽)는 그대로 두고, 이 사이트는 시·군·구 단위·법률 전용 문장으로 새로 만든다 (사용자 결정 2026-12-05).

## FACTS (본문에 쓸 수 있는 사실 — web.jd8 과 같은 상품)
- 홈페이지 30만원부터, 평균 7일
- 지역 페이지는 지역 수 × 분야 수에 따라 따로 견적
- 페이지는 사무소 도메인에 올라가 계약이 끝나도 남음
- 네이버·구글 사이트맵 등록, 수집 확인
- 검색 순위는 보장하지 않음
- 분야별 광고 기준은 data/industries.json 의 regulated 문장만 쓴다 (새로 지어내지 않는다). 최종 확인은 사무소 몫이라고 적는다
- 상담: 신청서(/apply → leads.db) · 카톡 채널 · 전화 1566-3046

## 페이지
| 주소 | 내용 | 수 |
|---|---|---|
| `/<지역>-<분야>-<키워드>/` | 키워드 페이지 (키워드 3종: 홈페이지 제작 · 마케팅 · 랜딩페이지 제작) | 252 × 28 × 3 = 21,168 |
| `/분야/`, `/분야/<분야>/` | 분야 허브 | 1 + 28 |
| `/지역/`, `/지역/<시도>/`, `/지역/<시도>/<지역>/` | 지역 허브 | 1 + 17 + 252 |
| `/qna/`, `/qna/<질문>/` | Q&A | 1 + 12 |

분야 28개 = jd8_web_prj `data/industries-all.json` 의 법률·전문직 18 + 회생·채무 10 (`scripts/build_data.py`, 묶음 4개: 변호사 / 법무·등기·공증 / 세무·회계·노무 / 회생·파산).
지역 = taji_prj 에서 만든 `data/regions.json` (17 시·도, 252 시·군·구).

## 형식
programmatic-seo composer-patterns §5-1~§5-4 그대로: h1 = 키워드 + 수식어, title 40자 이하, description 45~80자, 핵심 요약 + 정보 칸 4,
번호 절 6개 × 한 문단 200~260자, FAQ 4 + FAQPage, 관련 링크 3묶음, 날짜는 UPDATED 하나(`compose.py`).

## 점검
- 1단계(조합기): `python -I scripts/x_check.py 3000`
- 화면·주소: `python -I scripts/smoke.py`
- 2단계 check_all: Flask 라 빌드 폴더가 없어 해당 없음 / 3단계 live_check: 배포 뒤

## 디자인 (2026-12-05 사용자 지시로 교체)

web.jd8.co.kr 디자인을 그대로 쓴다 — "web 기반으로 디자인만 법률 쪽으로". 
- `static/web.css` = jd8_web_prj 빌드 CSS 복사본(파란색 5개만 남색으로 치환), `static/law.css` = 법률 색 변수(남색 #1d3a6b + 금색 강조).
- 템플릿은 web.jd8 마크업 클래스 그대로(hd·page-hd·hd-cols·serp·sec·sh·tbl·faq·related·links·side·closing·ft·sticky·float·inq).
- web.jd8 CSS 를 바꾸면 이 복사본도 다시 복사하고 같은 치환을 한다.

## 운영
- 로컬: `python app.py` (5089) / 서버: gunicorn app:app
- `.env`: NAVER_VERIFY(네이버 서치어드바이저 소유 확인 태그의 content 값), SITE_URL, LAUNCH(오픈일 — 7일 안 4번 나눠 엶, 없으면 전부 열림), ADMIN_PW(관리자 /admin/ 처음 비밀번호 — 화면에서 바꾸면 leads.db 값이 우선)
- 관리자 화면: admin.py (web.jd8 server/inquiry.py 와 같은 화면). 비밀번호 잊었을 때 `./venv/bin/python admin.py --set-pw`. 점검 `python -X utf8 scripts/test_admin.py`
- 미배포. GitHub 저장소·DNS(law.jd8.co.kr)·서버 설정 전.
