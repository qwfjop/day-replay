# 컴퓨팅탐색 기말 프로젝트

이 문서는 기말과제 폴더의 작업 규칙, 인수인계, 요청별 이력을 담는다. 작업을 이어갈 때 아래의 현재 상태와 최근 이력을 먼저 읽고 실제 파일 상태를 확인한다.

## 과제 안내

- [보고서 템플릿과 평가 기준](EC_final_2026_2.ipynb), [eTL 제출 공지 캡처](introduction.png)
- 자유 주제로 Streamlit 웹앱을 개발하고 배포한다. 사용자의 입력이나 선택에 따라 결과를 보여 주는 실용적인 기능을 구현한다. 앱에서 목적, 주요 기능, 사용법, 실행 결과를 설명한다.
- **제출 마감은 2026년 12월 13일(일) 23시 59분(한국 시간)**이다. eTL 강좌의 과제 메뉴에서 ‘기말 프로젝트’에 ZIP을 업로드하고, 배포 주소를 제출 댓글에 남긴다. 지연 제출은 하루 1점 감점이며, 공지상 미제출은 15주차 결석 처리된다.
- ZIP은 공지의 `이름_학번_프로그램명.zip` 형식으로 작성한다. 보고서는 템플릿을 사용한 `이름_학번_프로젝트명.ipynb`로 작성한다. ZIP에는 보고서, 실행용 소스(`.py` 또는 `.ipynb`), 실행에 필요한 데이터와 리소스를 넣는다.
- 보고서에는 공백 포함 500자 이내 요약, 실행 환경, 배포 링크, 전체 소스 코드, AI 활용 내역, 소감을 담는다. 소스가 여러 파일이면 파일명별로 셀을 나눈다. 진행 과정, 주요 기능과 실행 결과, 문제 해결 과정, 한계와 개선 방향을 설명하고 인용 자료를 참고문헌에 명시한다.
- 개별평가 15점은 배포·사용성과 보고서 완성도를 평가한다. 종합비교평가 15점은 구현 범위, 기능의 다양성과 연계성, 기술적 난이도를 함께 본다.

## 작업과 기록

- 사용자 요청, 질문, 결정, 정정을 처리할 때마다 답변 전에 이 문서의 이력 끝에 한 항목을 추가한다. 한국 날짜 기준으로 `REQ-YYYY-MM-DD-NNN`을 부여하고 관련 후속 요청에는 이전 ID를 적는다.
- 각 항목에 요청, 결과와 주요 결정, 변경 파일, 실제로 수행한 확인, 남은 작업을 간단히 적는다. 나중에 결정을 바꾸거나 결과를 정정하면 새 항목으로 기록한다. 최신 진행 상태가 바뀌면 인수인계도 갱신한다.
- 수업 수준에서 설명할 수 있는 Python 코드와 읽기 쉬운 제어 흐름을 우선한다. 근거가 있는 확인 결과를 기록하고, 로컬 실행과 배포 URL에서의 실행, eTL 제출 여부를 각각 확인한다.
- 보고서에 활용할 외부 자료와 생성형 AI 도움은 그때그때 기록한다. AI 답변을 과제에 활용하면 보고서에 질문과 답변의 활용 방식을 적는다. 전체 대화, 자격 증명, 개인정보를 작업 이력에 복사하지 않는다.
- Git 저장소에서 작업하게 되면 편집 전 작업 상태를 확인하고, 관련 커밋이 있으면 이력에 해시를 남긴다.

- 앱 구현을 완료하면 관련 파일만 커밋하고 배포용 공개 저장소 `qwfjop/day-replay`의 `main`에 푸시한다. 푸시 전에 변경 파일과 커밋 범위를 확인해 `secrets.toml`, API 키, 개인 위치 기록을 제외한다. 사용자가 로컬 작업만 요청한 경우에는 푸시하지 않는다. GitHub 푸시와 Streamlit 화면 확인은 구분해 기록한다.

## 현재 상태와 인수인계

2026년 12월 13일 기준 **Day Replay — 위치 기록 탐색기**는 GPX와 Google 지도 앱의 Android·iPhone 타임라인 JSON을 받는다. 지도와 타임라인에서 라디오를 선택하면 해당 위치로 이동하고, 브라우저의 시간축을 움직이면 지도에 그 시각의 위치가 표시된다. 지도에서 사각형이나 다각형을 그려 날짜별 위치 기록도 찾을 수 있다. 경로와 통계 및 내보내기에는 날짜의 전체 기록을 사용한다. 지도 리소스와 OpenLayers 라이선스는 app.py에 내장했다. 속도·활동, 날짜별 비교, 자주 방문한 장소, Markdown·CSV·GPX 내보내기도 제공한다.

이 폴더에서 `streamlit run app.py`로 실행한다(`base` 또는 `computing` Conda 환경 모두 동작). 필요한 경우 `python -m pip install -r requirements.txt`로 의존성을 설치한다. 홈에서 Finn의 91일(2026-09-01~11-30) **샘플 기록**을 바로 보거나 **내 위치 기록 올리기**를 선택한다. 앱의 안내와 분석 화면은 한국어로 제공한다. 배포 화면 확인, 보고서 작성, eTL 제출은 별도 작업으로 남아 있다.

지도와 타임라인은 선택한 날의 체류지를, 생활 패턴 요약·방문 장소와 군집 분석·반복 이동과 통학 경로·시간 사용 분석은 선택 기간의 군집 대표 좌표를 조회한다. 카카오 키가 있으면 카카오가 기본이며 업로드 파일은 동의를 받는다. 기존 OSM 선택지도 유지한다. 체류 구간당 최대 5개 GPS 표본을 뽑고 DBSCAN 기본 반경은 25m다. 실행 파일은 app.py 하나다. 분석 코드와 모델, 지도, 샘플과 역 데이터는 모두 내장했다. 왼쪽 메뉴에서 기본 3일, 11월 한 달, Finn의 석 달을 전환하고 샘플 장소명 자동 조회를 끌 수 있다.

이 Mac의 로컬 Nominatim 런타임과 한국 지도 데이터는 과제 폴더의 숨김 디렉터리 `.nominatim/`에 둔다. 로컬 검증에만 쓰므로 과제 ZIP과 배포 소스에서 제외한다. 재실행이 필요하면 과제 폴더에서 `sh .nominatim/start-day-replay.sh`를 실행하고 [로컬 Day Replay](http://127.0.0.1:8502)를 연다. PostgreSQL은 Unix 소켓, 역지오코딩 API와 이 Streamlit 인스턴스는 각각 루프백 8088과 8502에서 동작한다.

타임라인에서 체류 지점을 선택하면 조회된 장소명을 표시한다. 자주 방문한 장소는 이름이 확인된 체류 좌표를 DBSCAN(반경 100m, 최소 고유 좌표 3개)으로 묶어 집계한다.

기말과제 폴더 자체가 로컬 Git 저장소다. 사진 구현 전 시작점은 `before-commons-photos` 태그로 표시했다. `git log --oneline`으로 이후 체크포인트를 확인할 수 있다. 로컬 환경, 비밀 설정, 원본 GPX와 기본 타임라인 내보내기 파일은 Git에서 제외한다.

날짜 선택은 Streamlit 기본 선택 상자 세 개(연도·월·일)를 사용한다. 선택한 연도에 기록이 있는 월과 선택한 월에 기록이 있는 날짜만 표시한다. 분석 화면 간 날짜 선택을 유지하고, 영역 검색 결과에서 선택한 날짜로 이동한다. 타임라인 경로 구간은 구글 기록의 이동수단 또는 GPX 속도 기반 추정치를 아이콘과 텍스트로 표시한다. 이동 시간의 70%를 차지하는 유형이 없으면 혼합 이동, 판정할 기록이 없으면 미상으로 표시한다.

GeoLife 이동수단 분류 실험을 위해 `train_geolife_transport_model_colab.ipynb`를 추가했다. Colab T4에서 공식 GeoLife 데이터를 내려받아 사용자 단위로 평가하고 XGBoost JSON 가중치·메타데이터를 만들도록 구성했으며, 아직 노트북 실행·모델 학습·앱 통합은 하지 않았다. GeoLife 재배포 조건을 확인하기 전에는 모델 가중치를 공개 배포물에 넣지 않는다. 2026년 12월 12일 Colab 결과(사용자 단위 평가 정확도 60.4%, macro F1 0.44)를 `models/`에 넣고 `transport_model.py`로 앱에 연결했다(REQ-2026-12-12-066). 가중치 JSON은 REQ-2026-12-12-068에서 사용자 결정으로 Git과 배포에 포함했다. 이 Mac에서 xgboost를 쓰려면 `brew install libomp`가 필요하다.

## 요청 이력

### REQ-2026-11-27-001 — 기말과제 작업 이력 시작

- 요청은 Magnificent의 문서를 참고해 기말과제의 진행 이력과 작업에 필요한 정보를 `AGENTS.md`에 남기는 것이었다.
- Codex가 `AGENTS.md`를 작성하고 과제 요건, 기록 규칙, 현재 상태를 정리했다.
- 노트북 안내문과 eTL 공지 캡처를 대조했다. 현재 폴더에 Git 저장소가 없어 커밋은 없다. 프로젝트 주제 결정과 구현이 남아 있다.

### REQ-2026-11-27-002 — Magnificent 인수인계와 변경 기록 확인

- REQ-2026-11-27-001의 후속 요청으로 Magnificent의 관련 Markdown 파일을 찾아 읽었다.
- `HANDOFF.md`에서 현재 상태와 미확인 항목을, `CHANGELOG.md`에서 요청 ID와 확인 결과를 기록하는 방식을 참고했다. `docs/changelog.md`의 기술 이력 방식도 확인해 변경 사유와 후속 정정을 기록하는 데 반영했다.
- 이번 과제에서는 사용자가 지정한 `AGENTS.md` 한 곳에 위 내용을 기록했다.

### REQ-2026-11-27-003 — 다른 프로젝트용 AGENTS.md 템플릿 준비

- REQ-2026-11-27-001의 후속 요청으로 다른 프로젝트에 복사해 쓸 공용 템플릿을 만들었다.
- 과목 폴더에 [AGENTS.template.md](../AGENTS.template.md)를 추가했다. 작업 규칙, 인수인계, 요청 이력 양식을 담고 프로젝트별 항목은 채울 자리로 두었다.
- 템플릿을 임시 폴더에서 `AGENTS.md`로 복사해 확인하고, 링크와 요청 ID를 검사했다. 앱 실행 검증은 해당 사항이 없다.

### REQ-2026-11-27-004 — 주제 후보의 데이터 출처 조사

- 지하철 경로 안내에 쓸 실시간 열차 위치·지연 정보와 ETF 가이드의 ML 학습에 활용할 연준 문서를 조사했다. 사용자에게는 요청 언어에 맞춰 영어 또는 한국어로 답한다.
- 서울시 TOPIS의 [열차 위치](https://data.seoul.go.kr/dataList/OA-12601/A/1/datasetView.do)와 [역별 도착](https://data.seoul.go.kr/dataList/OA-12764/A/1/datasetView.do), 서울교통공사의 [운행 공지](https://data.seoul.go.kr/dataList/OA-22718/A/1/datasetView.do)와 [경로 검색](https://data.seoul.go.kr/dataList/OA-22724/A/1/datasetView.do)을 확인했다. 운행 공지는 지연·무정차 등 운영사 공지를 제공한다. 실시간 지하철 키의 기본 한도는 하루 1,000회다. 샘플 요청은 작업 환경의 DNS에서 막혀 실제 응답과 성균관대역 커버리지는 미확인이다.
- 연준의 [FEDS Notes](https://www.federalreserve.gov/econres/notes/feds-notes/), [Beige Book](https://www.federalreserve.gov/monetarypolicy/beige-book-archive.htm), [FOMC 문서](https://www.federalreserve.gov/monetarypolicy/materials/), [재사용 안내](https://www.federalreserve.gov/disclaimer.htm)를 확인했다. FEDS Notes는 BOK 이슈노트와 유사한 현안 분석이고, Beige Book은 정기 경기 요약이다. 수익률 예측을 평가하려면 별도 가격 데이터와 공개 시점 기준의 검증이 필요하다.
- `AGENTS.md`의 현재 상태와 이력을 갱신했다. 데이터 수집, 학습, 주제 확정은 아직 진행하지 않았다.

### REQ-2026-11-27-005 — 기말과제 할 일 정리

- 요청은 기말과제에서 해야 할 일을 정리하는 것이었다.
- 노트북 안내문, eTL 공지 캡처, 이 문서를 다시 읽고 할 일을 단계별로 정리해 답했다.
- 변경 파일은 이 문서뿐이다. 주제 확정, 구현, 배포, 보고서, 제출이 남아 있다.

### REQ-2026-11-27-006 — 주제 후보 조사 결과 요약

- REQ-2026-11-27-004의 후속 요청으로 지하철·ETF 조사 답변을 짧게 한국어로 정리했다.
- 새 조사나 API 호출은 하지 않았다. 변경 파일은 이 문서뿐이다. 주제 확정이 남아 있다.

### REQ-2026-11-27-007 — 주제를 지하철 경로 안내로 잠정 결정

- REQ-2026-11-27-006의 후속 요청이다. 사용자가 지하철 경로 안내를 주제로 정하고 [지금타 웹](https://jigumta.app/)의 기능을 최대한 구현하길 원했다. iOS 앱에는 더 자세한 기능이 있다고 했다.
- 웹 페이지 HTML을 받아 기능을 정리했다. 역 검색(초성)·즐겨찾기, 출발 시각 선택, GTX-A 비선호·출퇴근 환승 여유 옵션, 실시간 반영 경로와 예상 도착·신뢰도, 경로 비교·고정, 탑승 열차 라이브 추적(10초 갱신), 지연 반영 시간표, 급행 추월·빠른 환승 위치, 하차 알림, ETA 오차 실험 기록이 있다.
- Streamlit에서 푸시 하차 알림은 구현이 어렵다고 판단했다. iOS 앱 전용 기능은 아직 확인하지 않았다. 서울 열린데이터광장 API 키 발급이 필요하다.
- 변경 파일은 이 문서뿐이다.

### REQ-2026-11-27-008 — 받아올 API 정리

- REQ-2026-11-27-007의 후속 요청으로 필요한 API와 인증키를 정리했다.
- 실시간 지하철 인증키: 실시간 열차 위치(OA-12601), 실시간 도착(OA-12764). 발급에 위치기반 서비스 사업 신고필증 또는 '서울시 실시간 지하철 공공데이터 이용 신청서'가 필요하고 하루 1,000회 제한이다.
- 일반 인증키: 서울교통공사 지하철 알림정보(OA-22718), 최단경로이동정보(OA-22724), 역별 열차 시간표(OA-101), 노선별 지하철역(OA-15442). 서울교통공사 API가 일반 키로 호출되는지는 실제 호출로 확인하지 않았다.
- 변경 파일은 이 문서뿐이다.

### REQ-2026-12-11-001 — 실생활 웹 수집 프로젝트 후보 비교

- 일상에서 누구나 활용할 수 있고 수업의 웹 수집 기법을 보여 주는 주제를 비교해 달라는 요청이다. 주식 거래 예측은 모델 오류가 사용자에게 미칠 영향을 이유로 우선순위에서 내렸다.
- Superpowers 브레인스토밍을 적용했다. 강의 웹페이지에 직접 접속하지 못해 로컬 12주차·13주차 원본 노트북에서 정적 HTML 수집, BeautifulSoup, Selenium 브라우저 제어, Streamlit 연계를 확인했다.
- 주말 문화 일정 추천을 우선 제안하고, 생활용품 단위가격 비교와 지하철 지연·경로 안내도 비교했다. [서울시 문화행사 API](https://data.seoul.go.kr/dataList/OA-15486/A/1/datasetView.do), [국립중앙박물관 전시 목록](https://www.museum.go.kr/MUSEUM/contents/M0202010000.do?menuId=current), [서울문화포털 검색 화면](https://culture.seoul.go.kr/culture/culture/cultureEvent/list.do?menuNo=200110), [참가격 API](https://www.data.go.kr/data/15158701/openapi.do)의 공개 자료를 확인했다.
- 이 문서의 현재 상태와 이력을 갱신했다. 수집기 실행 및 API 응답은 미확인이고 최종 주제 선택이 남아 있다.

### REQ-2026-12-11-002 — 새로운 생활형 주제 제안

- REQ-2026-12-11-001의 후속 요청으로 일상에서 쓸 수 있는 창의적인 주제를 추가로 비교했다.
- 이사·정리 배출 계획, 여러 책을 한 번에 빌릴 도서관 찾기, 생활공구 대여 찾기, 조건별 공중화장실 찾기를 제안했다. 우선 후보는 수원시 배출 안내·수수료 표와 공공데이터를 결합하는 이사·정리 배출 계획이다.
- 수원시 신고 시스템과 수수료 표, 전국 배출정보·공중화장실 표준데이터, 도서관 정보나루 API 문서, 서울시 공공서비스예약 공구 대여 예시를 확인했다. 수집기와 API 호출은 실행하지 않았다. 변경 파일은 이 문서뿐이며 주제는 미정이다.

### REQ-2026-12-11-003 — jLog에서 파생할 기말 프로젝트 구상

- jLog를 바탕으로 기말 프로젝트를 발전시키는 방법을 물었다. jLog의 문서와 코드 구조를 확인해, 여러 출처의 데이터를 공통 이벤트로 바꾸어 시간순으로 표시하는 방식을 재사용할 수 있다고 판단했다.
- 별도 Streamlit 앱에서 공개 예약·행사의 접수 시작, 마감, 실제 이용일을 타임라인으로 보는 방식을 제안했다. [서울시 공공서비스예약 API](https://data.seoul.go.kr/dataList/OA-2271/A/1/datasetView.do) 문서에서 접수 시각 필드를 확인했다.
- 변경 파일은 이 문서뿐이다. jLog의 개인 데이터는 열지 않았고 수집기 실행은 미확인이다. 주제는 미정이다.

### REQ-2026-12-11-004 — Streamlit 파일 업로드 지원 확인

- [공식 문서](https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader)에서 `st.file_uploader`의 단일·복수 파일 업로드, 파일당 기본 200 MB 제한, 파일형 객체 반환을 확인했다.
- [저장 안내](https://docs.streamlit.io/knowledge-base/using-streamlit/where-file-uploader-store-when-deleted)에 따르면 배포 앱의 업로드 파일은 서버로 전송된다. jLog 기반 공개 데모에는 합성 또는 공개 샘플을 쓰는 방향을 제안했다. 변경 파일은 이 문서뿐이다.

### REQ-2026-12-11-005 — 사진·GPX 일일 타임라인과 외부 데이터 연계 검토

- 사용자가 사진 또는 GPX를 업로드해 하루 타임라인을 만드는 간단한 jLog를 제안하고 웹 수집·공공 API 활용과 OpenStreetMap 표시 가능성을 물었다.
- 업로드 데이터의 시각·위치를 정리해 타임라인과 지도에 표시하고, 선택적으로 주변 관광지의 공식 안내 또는 과거 날씨를 붙이는 방안을 제안했다. 위치와 시각이 일치하는 사진만 경로 위에 추정 표시하고, 위치가 없는 사진도 타임라인에 남긴다.
- [streamlit-folium](https://github.com/randyzwitch/streamlit-folium), [OSM 타일 정책](https://operations.osmfoundation.org/policies/tiles/), [관광공사 API](https://www.data.go.kr/data/15101578/openapi.do), [과거 날씨 API](https://open-meteo.com/en/docs/historical-weather-api) 문서를 확인했다. 변경 파일은 이 문서뿐이다. 구현·실행 및 주제 확정은 남아 있다.

### REQ-2026-12-11-006 — 로컬 Day Replay 구현 계획

- REQ-2026-12-11-005에 이어 Streamlit 구현을 요청했다. 사진·GPX 타임라인과 지도만 로컬 앱으로 구현하기로 정했다.
- 과제 폴더와 jLog 모델·파서 인터페이스를 확인하고 구현·검증 범위를 제시했다. 계획 모드에서는 파일을 편집하지 않았다.

### REQ-2026-12-11-007 — 로컬 Day Replay 구현 및 검증

- REQ-2026-12-11-006의 계획에 따라 `app.py`, `timeline.py`, `demo.py`, `test_timeline.py`, `requirements.txt`, `.gitignore`를 추가했다. 사진(EXIF)·GPX 시각을 서울 날짜로 정리하고, 촬영 GPS가 없으면 2분 안의 가장 가까운 GPX 지점에 추정으로 표시한다. 합성 샘플을 포함했다.
- Python 3.12에서 단위 테스트 4개, 의존성 확인, 구문 검사를 통과했다. Chrome에서 샘플, 사진만·GPX만·혼합 업로드, 손상된 사진 처리, 날짜와 미지정 날짜 전환, OpenStreetMap 타일·경로·선택 마커를 검증했다.
- localhost에서만 실행했다. 지도 배경을 가져오려면 인터넷이 필요하며, 실제 개인 자료나 배포 환경에서는 실행하지 않았다. 현재 작업 폴더는 Git 저장소가 아니므로 커밋은 없다.

### REQ-2026-12-11-008 — computing Conda 환경으로 실행 전환

- 기존 `computing` 환경과 Python 3.10.21을 확인했다. 기존 Streamlit·Pillow 버전을 그대로 사용하고 누락된 Folium, streamlit-folium, pillow-heif, defusedxml과 의존성을 설치했다.
- `requirements.txt`를 해당 환경의 버전으로 맞추고, `timeline.py`에서 ISO 8601 UTC 접미사 `Z`를 Python 3.10이 읽을 수 있는 `+00:00`으로 바꿨다.
- Conda 환경에서 단위 테스트 4개와 `pip check`를 통과했다. 기존 localhost 8501 서버를 Conda 실행으로 교체하고 Chrome에서 샘플, 지도 타일, 사진·GPX 업로드와 위치 매칭을 확인했다.

### REQ-2026-12-11-009 — Streamlit 실행 명령 단순화

- REQ-2026-12-11-008의 후속 질문이다. 자동 검증용으로 쓴 긴 실행 명령의 용도를 설명하고, 사용자 실행 방법을 `conda activate computing`과 `streamlit run app.py`로 정리했다.
- `computing` 환경에서 `streamlit` 실행 파일을 확인했다. 변경 파일은 이 문서뿐이다.

### REQ-2026-12-11-010 — 기존 jLog 기능 목록 확인

- 원본 jLog의 전체 기능을 묻는 요청이다. 현재 README, 브라우저 UI, 검색·지도·가져오기 코드를 읽어 입력 형식, 일간 타임라인, GPX 재생과 영역 검색, 통합 검색, 중복 제거 및 AVIF 변환 기능을 정리했다.
- jLog는 읽기 전용으로 확인했으며, 개인 데이터와 데이터베이스를 열거나 실행하지 않았다. 변경 파일은 이 문서뿐이다.

### REQ-2026-12-11-011 — 원본 jLog 브라우저 업로드 추가

- REQ-2026-12-11-010의 후속 요청으로, 사용자가 원본 jLog에 업로드 기능을 추가하는 것을 선택했다.
- 원본 jLog에 사진·영상, GPX, 카카오톡 CSV, 인스타그램 DM JSON, KB CSV 업로드를 추가했다. 기존 로컬 저장·인덱싱을 재사용하고 동일 파일 재업로드와 이름 충돌을 처리했다.
- 합성 데이터로 API 테스트 3개를 통과했고 Chrome에서 한국어 파일명, 중복 처리, 달력 갱신을 검증했다. 전체 테스트 54개 중 변경 전부터 있던 대화 묶기 실패 3개가 남아 있다. 원본 jLog의 개인 자료를 열거나 가져오지 않았고, Day Replay 앱은 편집하지 않았다.

### REQ-2026-12-11-012 — 기말 프로젝트 진행 현황 점검

- 기말 프로젝트의 현재 진행 상태를 묻는 요청이다.
- `기말과제` 폴더의 파일 목록, `AGENTS.md`, `EC_final_2026_2.ipynb`, `introduction.png`, `app.py`, `timeline.py`, `demo.py`, `test_timeline.py`, `requirements.txt`를 확인해 과제 요건과 평가 기준 대비 완료·미완료 항목을 정리했다. 앱이나 테스트는 새로 실행하지 않았다.
- 변경 파일은 이 문서뿐이다. 앱 내 개요·사용법 안내 보강, 기능 확장 여부 결정, 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-013 — Streamlit 동작 원리와 3년 뒤 날씨 API 지속성 설명

- REQ-2026-12-11-012의 후속 질문으로, Streamlit의 동작 방식과 3년 뒤 웹앱을 열었을 때도 날씨 데이터를 받아올 수 있는지 물었다.
- Streamlit의 서버 기반 실행·위젯 상호작용 시 전체 재실행(`st.session_state`, `@st.cache_data`)·임시 메모리 구조와 Streamlit Community Cloud의 12시간 비활성 휴면·GitHub 재빌드 방식을 설명했다.
- 3년 뒤 날씨 조회 가능성은 앱의 실시간 서버 호출 구조, Open-Meteo 같은 무인증키 과거 날씨 API(ERA5 약 5일 지연·최근 날짜는 Forecast API 보완)와 만료되는 공공 API 키의 차이, 3년 동안 발생할 수 있는 호스팅·의존성·API 변경 위험 및 예외 처리·폴백 설계로 나누어 정리했다.
- 변경 파일은 이 문서뿐이며 코드·테스트 실행은 하지 않았다.

### REQ-2026-12-11-014 — Streamlit 내 BeautifulSoup·Selenium 실행 가능성 비교

- REQ-2026-12-11-013의 후속 질문으로, Streamlit 앱 안에서 Selenium이나 BeautifulSoup을 직접 실행할 수 있는지, 아니면 데이터를 미리 수집해 넣어야 하는지 물었다.
- BeautifulSoup(`requests` + `beautifulsoup4`)은 순수 파이썬이라 Streamlit Community Cloud에서도 직접 실행 가능하며 `@st.cache_data`와 예외 처리·폴백을 두는 방식을 안내했다.
- Selenium은 `packages.txt`로 Chromium·드라이버를 설치하면 기술적으로 가능하지만, 무료 티어의 메모리 제한(OOM 위험), 느린 응답, 봇 차단·DOM 변경 위험 때문에 배포 앱 내 실시간 실행은 비권장이며, 필요하면 로컬(또는 자동화)에서 수집해 CSV/JSON으로 저장해 두는 방식을 권장했다.
- 변경 파일은 이 문서뿐이며 코드·테스트 실행은 하지 않았다.

### REQ-2026-12-11-015 — Day Replay에 추가할 API·BeautifulSoup 데이터 출처 제안

- REQ-2026-12-11-014의 후속 요청으로, API와 BeautifulSoup(`bs4`) 방식으로 Day Replay에 연동할 수 있는 데이터 출처를 물었다.
- 인증키 없이 안정적으로 쓸 수 있는 API 후보(Open-Meteo 과거·최근 날씨, OpenStreetMap Nominatim 역지오코딩, Open-Meteo 고도, Wikipedia Geosearch)와 정적 HTML을 `bs4`로 파싱할 수 있는 후보(위키백과 랜드마크 요약·정보상자, 위키여행 지역 안내)를 비교 제안했다.
- 마감 일정과 기능 연계성을 고려해 Open-Meteo 날씨 API + 주변 랜드마크 탐색 + 위키백과 `bs4` 요약 조합을 우선 추천했다.
- 변경 파일은 이 문서뿐이며 코드·테스트 실행은 하지 않았다.

### REQ-2026-12-11-016 — Leaflet(Folium) 대신 PyDeck CARTO 기반 지도로 교체

- REQ-2026-12-11-015의 후속 결정으로, 사용자는 외부 API·`bs4` 데이터 연계를 지금 추가하지 않기로 했고, Leaflet(`folium`·`streamlit-folium`) 대신 안정적인 OpenStreetMap 기반 지도 제공자로 교체하길 요청했다.
- `app.py`의 `show_map`을 Streamlit 기본 제공 `st.pydeck_chart`와 `pydeck`(`map_provider="carto"`, `map_style="road"`, `width="stretch"`)으로 교체해 경로(`PathLayer`)와 사진·단일 지점 마커(`ScatterplotLayer`) 및 툴팁을 렌더링하도록 변경했다.
- `requirements.txt`에서 `folium==0.20.0`, `streamlit-folium==0.26.2`를 제거하고 `pydeck==0.9.3`으로 맞췄다.
- `computing` Conda 환경(`python 3.10`)에서 `py_compile`, `unittest`(`test_timeline.py` 4개 통과), `streamlit.testing.v1.AppTest` 실행을 확인했다. 앱 내 개요·사용법 안내 보강, 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-017 — PyDeck 개념 설명

- REQ-2026-12-11-016의 후속 질문으로, `pydeck`이 무엇인지 물었다.
- `pydeck`이 WebGL 기반 오픈소스 지도 라이브러리 `deck.gl`의 파이썬 래퍼이며, Streamlit에 `st.pydeck_chart`로 기본 내장되어 별도 `folium`·`streamlit-folium` 없이 CARTO(OpenStreetMap 기반) 배경지도 위에 `PathLayer`와 `ScatterplotLayer`를 그린다는 점을 설명했다.
- 변경 파일은 이 문서뿐이며 코드·테스트 실행은 하지 않았다.

### REQ-2026-12-11-018 — 과거 프로젝트 주제 461건 티어별 순위 정리

- 사용자가 전달한 `/Users/ryujonghyeok/Downloads/2026-12-11T03-33_export.csv`의 과거 프로젝트 주제 461건을 최선부터 최악까지 20개씩 티어로 묶어 각 선정 사유를 정리해 달라는 요청이었다.
- Streamlit 상호작용 적합성, 실생활 실용성, 독창성·구체성, 데이터 확보 가능성 기준으로 461건 전체(인덱스 0~460)를 23개 티어(1~22티어 각 20건, 23티어 21건·하단 `미제출` 3건 포함)로 순위 매겨 아티팩트(`project_ideas_ranked.md`)로 작성하고 전체 누락·중복 없음을 검증했다.
- 기말과제 앱 코드나 테스트는 변경·실행하지 않았다.

### REQ-2026-12-11-019 — 빈 강의실 찾기(#267) 아이디어 변형 제안

- REQ-2026-12-11-018의 후속 요청으로, 1위로 선정된 `#267(서울대학교 빈 강의실 현황 파악)`의 데이터 수집·실용성 구조가 마음에 들지만 그대로 따라 할 수 없어 약간 변형할 아이디어를 물었다.
- '공공/시간표 데이터를 수집해 지금 바로 비어 있거나 이용 가능한 공간을 찾아 주는' 핵심 구조를 유지한 5가지 변형안(① SKKU 빈 강의실·공강 공간 찾기, ② 서울대 공강 시간·동선 기반 연속 빈 강의실/혼잡도 히트맵, ③ 서울시 공공서비스예약 실시간 예약 가능 공간·체육시설 찾기, ④ 도서관·열람실/심야 스터디 공간 운영시간·마감 카운트다운, ⑤ 오늘 바로 갈 수 있는 무료 전시·문화공간 지도)을 제안했다.
- 마감(12월 13일 23:59)을 고려해 로그인 없이 수집 가능한 출처를 먼저 확인하자고 안내했다. 변경 파일은 이 문서뿐이다.

### REQ-2026-12-11-020 — GPX 원시 데이터 기반 인사이트 기능 구상

- REQ-2026-12-11-019의 후속 요청으로, 외부 스크래핑 대신 GPX 원시 데이터에서 직접 인사이트를 뽑아내는 방향을 제안했다.
- 기존 `timeline.py`·`app.py`를 그대로 확장하면서 외부 API 의존성 없이 구현할 수 있는 GPX 인사이트(거리·이동/정지 시간·평균 속도·고도 상승량 KPI, 체류 지점(Stop) 자동 탐지, 시간별 속도/고도 그래프 및 이동 수단 구간 비율, 복수 GPX 업로드 및 날짜별 비교, 요약 CSV 다운로드)를 정리해 제안했다.
- 변경 파일은 이 문서뿐이며 코드·테스트 실행은 하지 않았다.

### REQ-2026-12-11-021 — GPX 인사이트의 실질적 활용 시나리오 정리

- REQ-2026-12-11-020의 후속 질문으로, GPX에서 뽑은 인사이트를 사용자가 실제로 무엇에 활용할 수 있는지 물었다.
- 단순 통계를 넘어 사용자 행동으로 이어지는 4가지 활용 시나리오(① 체류 지점·이동 구간·사진을 묶은 자동 여행/산책 일정표(Markdown/CSV) 생성, ② 통학·출퇴근 경로별 이동/대기 시간 비교 및 병목 구간 파악, ③ 일일 도보·활동 목표 대비 달성도 점검, ④ 집·기숙사 주변 시작/끝 구간 프라이버시 트림 후 공유용 GPX·요약 내보내기)를 제안했다.
- 현재 Day Replay 구조에 가장 자연스럽게 결합되는 방향으로 ①+④ 조합을 우선 추천했다. 변경 파일은 이 문서뿐이다.

### REQ-2026-12-11-022 — GPX·Google Timeline 업로드 시 개인정보·프라이버시 검토

- REQ-2026-12-11-021의 후속 질문으로, 사용자가 GPX나 Google Timeline JSON 파일을 업로드할 때 프라이버시가 어떻게 처리되는지 물었다.
- Streamlit의 `st.file_uploader`는 HTTPS로 서버의 임시 메모리(RAM)에 전달되며, 코드가 디스크·DB·로그에 저장하지 않으면 세션 종료 시 사라지지만 Streamlit Community Cloud 서버를 경유한다는 점을 설명했다.
- 실용적 보호 대책(합성 샘플 기본 제공, 업로더 상단 프라이버시 안내, 사진 미리보기 EXIF 제거 유지, 시작/끝 구간 프라이버시 트림, 세션 초기화 버튼, 민감 데이터는 로컬 실행 권장)과 보고서 '한계점 및 개선 방향'에 담을 WebAssembly(`stlite`) 기반 클라이언트 전용 처리 방향을 정리했다.
- 변경 파일은 이 문서뿐이며 코드·테스트 실행은 하지 않았다.

### REQ-2026-12-11-023 — 참고 Streamlit 앱(lck-insight) 분석 및 시사점 정리

- 사용자가 `https://lck-insight.streamlit.app/`을 브라우저로 살펴보고 인사이트를 정리해 달라고 요청했다.
- 브라우저 서브에이전트로 `https://lck-insight.streamlit.app`에 접속해 홈 개요·3단계 사용법·사이드바 다중 페이지(`st.navigation`)·상단 필터 바 + KPI 카드 + `st.tabs` + 행 수 표시 `st.expander` 구조, 예측 모델 근거/한계 설명, `.ics`·Excel·PDF 내보내기 도구를 확인했다.
- Day Replay에 바로 적용할 점(앱 개요·3단계 사용법·프라이버시 안내, 필터→KPI→탭→접이식 표 레이아웃, 체류 지점·일정표 Markdown/CSV 내보내기 같은 실용 도구, 계산 기준·한계 명시)을 정리했다. 변경 파일은 이 문서뿐이다.

### REQ-2026-12-11-024 — GPX·사진 데이터 분석기(Day Replay) 기능 구현

- REQ-2026-12-11-023의 후속 요청으로, 원시 GPX 데이터 중심의 인사이트·내보내기 기능을 갖춘 Day Replay 분석기를 구현했다.
- `timeline.py`에 `<ele>` 고도 파싱, 복수 GPX 로드, Haversine 거리, 프라이버시 트림(`trim_segments`), 체류 지점 탐지(`detect_stops`), 이동 수단 분류·일일 통계(`analyze_day`), Markdown 일정표(`build_markdown_log`), 체류 지점 CSV(`build_stops_csv`), 트림된 GPX 내보내기(`export_trimmed_gpx`)를 추가했다.
- `demo.py`를 2일치 합성 서울 산책(고도·체류 지점·이동 속도 변화·GPS 미포함 사진 매칭 포함)으로 보강했고, `app.py`에 앱 개요·3단계 사용법·방법론/프라이버시 안내, 상단 제어 바(복수 GPX·사진 업로드, 프라이버시 트림, 최소 체류 시간), 5개 KPI 카드, 4개 탭(Map & Timeline, Speed & Activity, Multi-Day Summary, Trip Log & Export)을 구현했다. `requirements.txt`에 `pandas==2.3.3`을 추가하고 `test_timeline.py`를 8개 테스트로 확장했다.
- `computing` Conda 환경(`python 3.10`)에서 `py_compile`, `unittest -v test_timeline.py`(8개 통과), `streamlit.testing.v1.AppTest`(초기 로드, 200 m 프라이버시 트림, 날짜 전환 모두 예외·경고 없음)을 확인했다. 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-025 — 파이썬 파일 3개 분리 이유 설명

- REQ-2026-12-11-024의 후속 질문으로, 수업에서는 파일이 1개였는데 왜 `.py` 파일이 3개인지 물었다.
- `app.py`(UI), `timeline.py`(파싱·분석·내보내기 로직), `demo.py`(합성 샘플 생성)로 역할을 나눈 이유(가독성·단위 테스트 용이성)와 보고서 템플릿(`EC_final_2026_2.ipynb`)에서 다중 파일(`4.1 main.py`, `4.2 analysis.py`)을 공식 안내하고 있음을 설명했다. 원하면 단일 파일로 합칠 수 있음도 안내했다.
- 변경 파일은 이 문서뿐이며 코드·테스트 실행은 하지 않았다.

### REQ-2026-12-11-026 — 앱 코드를 단일 파일(`app.py`)로 통합

- REQ-2026-12-11-025의 후속 요청으로, `timeline.py`, `demo.py`, `app.py`를 하나의 `app.py`로 합쳤다.
- `timeline.py`와 `demo.py`를 삭제하고 `test_timeline.py`가 `app`에서 직접 가져오도록 수정했다.
- `computing` Conda 환경(`python 3.10`)에서 `py_compile`, `unittest -v test_timeline.py`(8개 통과), `streamlit.testing.v1.AppTest`(초기 로드, 200 m 트림, 날짜 전환 모두 예외·경고 없음)을 확인했다. 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-027 — 사진 기능 및 Pillow·pillow-heif 의존성 전면 제거

- `(base)` 환경에서 `streamlit run app.py` 실행 시 `ModuleNotFoundError: No module named 'pillow_heif'`가 발생했고, 사용자가 사진 가져오기 관련 기능을 모두 제거해 달라고 요청했다.
- `app.py`에서 사진·EXIF·Pillow·`pillow_heif` 관련 코드와 UI를 모두 제거해 순수 GPX 활동 분석기(`Day Replay — GPX Activity Analyzer`)로 정리했다. `requirements.txt`를 `streamlit`, `pandas`, `pydeck`, `defusedxml` 4개로 간소화하고 `test_timeline.py`를 GPX 단위 테스트 6개로 맞췄다.
- `(base)`(`python 3.14`, `streamlit 1.58.0`)와 `computing`(`python 3.10`, `streamlit 1.65.0`) 환경 모두에서 `py_compile`, `unittest -v test_timeline.py`(6개 통과), `AppTest` 초기 로드 및 프라이버시 트림 동작을 확인했다(`computing`에서는 날짜 전환까지 통과). 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-028 — PyDeck 지도 보라색 덮임 버그 수정 및 홈+사이드바 내비게이션 개편

- 사용자가 지도가 보라색으로 덮여 보이지 않는 문제와, 홈 화면(샘플/업로드 선택) + 왼쪽 사이드바 분석 메뉴(`lck-insight` 스타일)로의 UI 개편을 요청했다.
- 원인 확인 결과 `pydeck`이 `radius_units="pixels"`·`width_units="pixels"`를 데이터 접근자 `"@@=pixels"`로 직렬화해 체류 지점 원이 지도 전체를 덮고 있었다. 이를 제거하고 미터 단위 값 + `radius_min_pixels`/`radius_max_pixels`·`width_min_pixels`/`width_max_pixels`로 수정했다.
- 단일 `app.py` 안에서 `st.navigation`과 `st.Page` 함수 기반으로 `Start(🏠 Home)`, `Analysis(🗺️ Map & Timeline, 📈 Speed & Activity, 📅 Multi-Day Summary)`, `Tools(📥 Trip Log & Export)` 사이드바 구조를 구현하고, 홈 화면에 샘플/GPX 업로드 선택과 기능 소개·3단계 사용법을 배치했다.
- `(base)`와 `computing` 환경 모두에서 `py_compile`, `unittest -v test_timeline.py`(6개 통과), `deck.to_json()`(`@@=pixels` 없음 확인), `AppTest` 홈 로드를 검증했다. 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-029 — 최신 AGENTS.md와 현재 구현 확인

- 사용자가 최신 `AGENTS.md`를 읽어 달라고 했다. 기말과제 문서의 REQ-2026-12-11-012~028을 읽고 현재 `app.py`, 의존성, 파일 목록을 확인했다.
- 이전 대화 요약에서 빠진 순수 GPX 분석기 전환, 사진 기능 제거, PyDeck 지도 수정, 내비게이션 개편을 확인했다. 과제 앱은 현재 단일 `app.py` 구조이며, 배포·보고서·ZIP·eTL 제출은 문서상 남아 있다.
- 원본 jLog의 안내 문서도 읽어 별도 프로젝트임을 확인했다. 변경 파일은 이 문서뿐이며 앱이나 테스트를 다시 실행하지 않았다.

### REQ-2026-12-11-030 — Day Replay 화면 한국어화

- 사용자가 과제 앱의 언어를 한국어로 바꿔 달라고 요청했다.
- `app.py`의 홈, 사이드바, 업로드 안내, 분석 설정, 지표, 지도 툴팁, 차트, 표, 내보내기 버튼, 오류 문구와 Markdown 이동 기록을 한국어로 작성했다. CSV 필드명과 GPX 형식은 기존 호환성을 위해 유지했다.
- `test_timeline.py`의 Markdown 제목 검사를 갱신했다. `base`와 `computing`에서 구문 검사, 단위 테스트 6개, AppTest로 홈과 분석·내보내기 화면 4개 및 업로더 제목을 확인했다.
- 실행 중인 로컬 앱을 Chrome에서 열어 홈의 업로드 제목, 사이드바로 이동한 화면 4개의 제목, CSV 내려받기 버튼을 확인했다.

### REQ-2026-12-11-031 — 거리 목표·고도 분석 제거 및 그래프 축 제한

- 사용자가 하루 이동 거리 목표와 고도 분석을 빼고, 그래프를 드래그할 때 속도·거리 등의 음수 영역이 보이지 않게 해 달라고 요청했다.
- 목표 설정·달성률과 고도 지표·차트·Markdown 요약을 제거했다. GPX 파일에 이미 있는 고도 값은 내보낼 때 보존한다. Altair로 속도·이동 유형별 시간·날짜별 거리 그래프의 세로축을 0부터 고정하고 속도 그래프의 확대·이동은 시간축에만 연결했다.
- `app.py`, `requirements.txt`, `test_timeline.py`를 갱신했다. `base`와 `computing`에서 구문 검사와 단위 테스트 6개가 통과했고, AppTest로 차트 3개의 축 설정과 기록점이 하나일 때의 0분 표시를 확인했다.
- Chrome에서 속도 그래프를 드래그·확대하고 이동 유형별 시간과 날짜별 거리 그래프가 표시되는 것을 확인했다.

### REQ-2026-12-11-032 — 체류 지점 주소·장소명 조회 API 조사

- 체류 지점의 좌표를 장소명으로 변환할 수 있는지 물었다. [카카오 로컬 API](https://developers.kakao.com/docs/ko/local/dev-guide)의 좌표→주소·건물명 조회와 반경 내 카테고리별 장소 검색을 확인했다.
- 국내 체류 지점 하나를 사용자가 선택해 조회하고, 건물명이나 주소와 거리순 주변 장소 후보를 구분해 보여 주는 방식을 제안했다. [공개 Nominatim 정책](https://operations.osmfoundation.org/policies/nominatim/)의 개인 정보 전송 제한도 확인했다.
- 공식 문서를 확인했다. 개인 좌표를 전송하거나 API를 호출하지 않았고, 변경 파일은 이 문서뿐이다.

### REQ-2026-12-11-033 — 무료 쿼터 확인 및 체류 지점 장소 확인 추가

- 카카오맵을 계정에서 최초로 활성화한 앱의 좌표→주소 변환 무료 쿼터가 하루 10만 건임을 확인했다. 네이버는 대표 계정에 무료량을 제공하며, 구글 운영용 Geocoding API는 결제 설정이 필요하다. [카카오 쿼터](https://developers.kakao.com/docs/ko/getting-started/quota) · [네이버 요금](https://www.ncloud.com/charge/price/ko) · [구글 결제 안내](https://developers.google.com/maps/documentation/geocoding/usage-and-billing)
- 체류 지점의 **장소 확인** 버튼을 추가했다. 클릭한 지점의 경도와 위도만 전송하며, 건물명·도로명 주소·지번 주소 순으로 첫 값을 표시한다. 무료용 키가 없으면 버튼이 비활성화된다. 응답은 화면에 표시하고 따로 저장하지 않는다.
- `app.py`, `test_timeline.py`, 이 문서를 수정했다. 두 Conda 환경에서 단위 테스트 7개와 모의 응답 AppTest를 통과했다. 키가 없을 때와 클릭 전에는 요청이 없고, 클릭 시 선택한 지점의 좌표만 한 번 전송되는 것을 확인했다. 실제 카카오 호출은 키 설정 후 확인할 수 있다.

### REQ-2026-12-11-034 — 샘플 기록에 공개 Nominatim 적용

- REQ-2026-12-11-033의 후속 요청으로 OpenStreetMap Nominatim을 먼저 시험해 달라고 했다. 공개 서비스의 개인 데이터 전송 제한에 맞춰 내장 샘플에서만 사용할 수 있게 했다. 선택한 지점의 이름 또는 전체 주소를 보여 주고 OpenStreetMap 출처를 표시한다.
- `app.py`, `test_timeline.py`, 이 문서를 수정했다. 두 Conda 환경에서 단위 테스트 8개를 통과했고, AppTest로 클릭 전 요청 없음, 샘플 주소 표시 및 개인 GPX의 공개 Nominatim 호출 차단을 확인했다.
- `computing`에서 합성 체류 지점 한 곳을 실제로 조회해 주변 장소로 '십이지상'이 반환되는 것을 확인했다.

### REQ-2026-12-11-035 — 체류 장소 날짜별 자동 조회 및 대기 표시

- 사용자가 업로드한 GPX에서도 날짜를 선택할 때마다 체류 장소를 자동 조회하고, 조회 중 회전 아이콘과 **데이터 받아오는 중.. (초당 1개)**를 표시해 달라고 요청했다.
- 선택 날짜의 체류 지점만 순차 조회하고 타임라인에 결과를 표시한다. 앱 재실행 시 같은 날짜와 조건의 결과를 재사용한다. 공개 Nominatim은 샘플 전용이다. 개인 GPX는 루프백 HTTP의 로컬 Nominatim 또는 사용자가 켠 카카오맵 조회를 사용한다.
- `app.py`와 이 문서를 수정했다. 두 Conda 환경에서 단위 테스트 8개와 AppTest로 날짜별 조회, 스피너 문구, 중복 요청 방지, 개인 GPX의 공개 조회 배제, 카카오 동의 흐름을 확인했다. 실제 개인 GPX의 제공자 연결은 설정이 필요하다.
- 실행 중인 로컬 앱을 브라우저로 열어 샘플의 장소명 표시, 장소 확인 버튼 제거, 날짜 전환을 확인했다.

### REQ-2026-12-11-036 — 이 Mac에 로컬 Nominatim 설치

- REQ-2026-12-11-035의 후속 요청으로 업로드 GPX가 실제로 로컬에서 역지오코딩되도록 설치를 요청했다. 개인 GPX의 최종 확인은 사용자가 직접 하기로 했다.
- `.nominatim/`에 별도 Conda 환경, PostgreSQL/PostGIS, Nominatim 5.3.3, 한국 OpenStreetMap 추출 데이터를 구성했다. Nominatim은 8088에서 루프백으로만 접속할 수 있으며 HTTP 접근 로그를 끈 상태다.
- 기존 앱을 유지하고 `computing` 환경에서 로컬 제공자 설정을 적용한 Day Replay를 8502에서 별도로 실행했다. 앱 소스는 수정하지 않았다.
- 로컬 API 상태가 OK를 반환했다. 브라우저에서 합성 GPX 두 개를 직접 업로드하고 날짜를 바꿔 타임라인에 십이지상과 여의도 이랜드크루즈가 표시되는 것을 확인했다. 개인 GPX는 작업에 사용하지 않았다.
- 한국 데이터 가져오기와 색인이 완료됐다. `nominatim admin --check-database` 및 색인 완료 후 Streamlit 상태 확인과 로컬 역지오코딩 요청을 통과했다.

### REQ-2026-12-11-037 — Streamlit 단독 배포에 대한 로컬 설치 영향 확인

- 과제 안내의 공개 Streamlit 주소 제출과 기능 동작 평가를 확인했다. 이 Mac의 루프백 Nominatim은 Streamlit Community Cloud에서 접속할 수 없으므로 제출 ZIP과 배포 소스에 포함할 필요가 없다.
- 별도 제공자 설정 없이도 업로드 GPX의 분석 기능과 샘플 장소 조회는 사용할 수 있다. 배포 앱에서도 업로드 GPX의 자동 장소 조회가 필요하면 기존 카카오맵 경로에 Streamlit Secrets의 키 설정과 사용자의 조회 동의가 필요하다.
- 이 문서만 변경했다. 이번 요청에서 웹 배포는 수행하지 않았다.

### REQ-2026-12-11-038 — 로컬 실행 명령 설명

- `sh .nominatim/start-day-replay.sh`의 용도를 질문했다. PostgreSQL, 로컬 Nominatim API, 로컬 조회가 설정된 Streamlit을 이 Mac에서 실행하는 테스트 명령이며 제출용 앱의 실행 명령은 `streamlit run app.py`라고 설명했다.
- 실행 스크립트를 읽어 동작을 확인했다. 이 요청으로 스크립트나 앱 코드는 변경하지 않았다.

### REQ-2026-12-11-039 — 제출용 앱의 GPX 자동 장소 조회

- 제출용 Streamlit에 GPX를 올리고 날짜를 선택하면 장소가 자동으로 표시되도록 요청했다. 로컬 실행 명령은 `streamlit run app.py`를 유지했다.
- 이 Mac에서는 기존 로컬 Nominatim 설치를 자동 인식한다. Cloud에서는 Secrets의 카카오 REST API 키를 읽고 방문자가 세션에서 한 번 켜면 날짜마다 해당 날짜의 체류 좌표를 조회한다. 공개 Nominatim은 운영 정책에 따라 샘플 전용이다.
- `app.py`, `.gitignore`, 이 문서를 수정했다. 단위 테스트 8개, 로컬 Nominatim 실조회, 배포 형태를 모사한 AppTest로 Secrets 연결과 동의 전후, 날짜 변경, 중복 조회 방지 및 화면 표시를 검증했다. 실제 카카오 요청은 배포 환경에 키를 설정한 뒤 확인해야 한다.

### REQ-2026-12-11-040 — 장소 조회를 Nominatim으로 통일

- 사용자가 조회 제공자는 Nominatim이라고 정정했다. `app.py`에서 카카오 연동과 UI를 제거하고 `test_timeline.py`의 해당 테스트를 전용 Nominatim HTTPS 테스트로 교체했다.
- 로컬은 기존 Nominatim, 배포 앱의 업로드 GPX는 운영자 전용 Nominatim을 사용한다. 공개 Nominatim은 샘플 전용이며, 전용 서버가 없으면 업로드 GPX의 분석 기능만 제공한다. 실행 명령은 `streamlit run app.py`다.
- 단위 테스트 8개, 로컬 실조회, 모의 전용 HTTPS 서버를 통한 Secrets 연결과 날짜별 자동 조회를 확인했다. 실제 배포 서버용 전용 Nominatim은 아직 연결하지 않았다.

### REQ-2026-12-11-041 — 전용 Nominatim 서버의 의미

- 전용 서버는 이 Mac에 설치한 것과 같은 Nominatim을 운영자가 관리하며 배포 앱이 접속할 수 있게 실행한 인스턴스라고 설명했다. 현재는 Mac 로컬 설치만 실행 중이며 제출용 서버는 연결하지 않았다.
- 앱과 서버 설정은 변경하지 않았다.

### REQ-2026-12-11-042 — Mac의 Nominatim 설치 확인

- `.nominatim/`의 전용 Conda 환경, PostgreSQL 데이터 디렉터리, 한국 지도 원본과 가져오기 완료 로그를 확인했다. API가 `127.0.0.1:8088`에서 리슨 중이었다. 설정은 변경하지 않았다.

### REQ-2026-12-11-043 — Nominatim 제출 여부 확인

- 제출 ZIP과 배포 저장소에서 Mac의 `.nominatim/`을 제외하고, 과제 안내에 따라 보고서 및 실행 소스 ZIP과 배포 앱 주소를 제출한다고 설명했다. 배포 앱의 업로드 GPX 장소 자동 조회에는 별도로 연결된 Nominatim이 필요하며 아직 연결되지 않았다.
- 제출 범위와 제외 설정을 확인했다. 이번 요청에서 배포나 제출 작업은 수행하지 않았다.

### REQ-2026-12-11-044 — 제출용 카카오 로컬 API 연동

- 사용자가 제출용 GPX 장소 조회에 카카오 API를 써보자고 요청했다. `app.py`에 REST API 연결을 복원했다. 키가 있으면 카카오맵을 우선 사용하고, 날짜 선택 시 체류 지점의 좌표로 건물명 또는 주소를 조회한다. 기존 로컬과 전용 Nominatim 경로는 유지했다.
- 모의 API AppTest로 Secrets, 동의 전후, 좌표만 전송, 날짜별 조회, 타임라인 표시, 동일 날짜의 중복 요청 방지를 확인했다. 로컬 Nominatim 실조회와 단위 테스트 8개도 통과했다. 카카오 실조회는 앱 REST API 키 설정이 필요하다.

### REQ-2026-12-11-045 — OpenStreetMap 장소 조회로 복귀 및 OwnTracks 조사

- 사용자가 OpenStreetMap을 쓰겠다고 정정하고 공개 Nominatim에 개인 GPX 좌표를 보낼 수 있는지, OwnTracks는 주소를 어떻게 찾는지 물었다. 공개 Nominatim의 개인정보 제한을 확인했고 OwnTracks 공식 문서에서 iOS의 Apple Maps, Google Play판 Android의 Google Play 서비스와 선택 가능한 OpenCage, Recorder의 지오코더 설정 및 캐시를 확인했다.
- `app.py`의 카카오 연동을 제거했다. 공개 Nominatim은 합성 샘플용, 로컬 또는 전용 Nominatim은 업로드 GPX용이다. 단위 테스트 8개, 로컬 Nominatim 실조회, 모의 전용 서버의 날짜 선택 AppTest를 통과했다.

### REQ-2026-12-11-046 — 개인정보 없는 채점용 GPX의 공개 Nominatim 조회

- 사용자가 채점용 GPX는 실제 개인 기록이 아니라고 설명했다. 배포 환경에서 파일을 올린 뒤 왼쪽 메뉴에서 **개인정보 없는 채점용 GPX**를 한 번 선택하면, 날짜를 바꿀 때 해당 날짜의 체류 좌표를 공개 Nominatim으로 조회한다. 다른 파일을 올리면 새로 확인한다.
- 공개 요청은 날짜별 첫 10곳, 단일 프로세스에서 요청 시작 간격 1.1초 이상, 캐시 24시간을 적용한다. 일반 기록에는 로컬 또는 전용 Nominatim을 사용한다. 키나 추가 설치 없이 `streamlit run app.py`로 실행할 수 있다.
- `app.py`, `test_timeline.py`, 이 문서를 수정했다. 단위 테스트 8개, 파일 교체 시 확인 초기화 AppTest, 로컬 제공자를 끈 Streamlit 브라우저의 합성 GPX 두 날짜 실조회를 통과했다. Streamlit Cloud에 아직 배포하지 않았다.

### REQ-2026-12-11-047 — Codex 작업 내역(REQ-029~046) 파악 및 요약

- 사용자가 Codex가 진행한 작업 내역을 파악해 달라고 요청했다.
- `AGENTS.md`(현재 상태와 REQ-2026-12-11-029~046), `requirements.txt`, 기말과제 폴더 파일 목록을 읽어 한국어화, 목표/고도 제거 및 Altair 0-기점 축 고정, 로컬·공개·전용 Nominatim 기반 체류 장소 자동 조회 구성을 정리했다.
- 변경 파일은 이 문서뿐이며 앱이나 테스트는 새로 실행하지 않았다. 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-048 — 비동기 백그라운드 장소명 조회 및 '자주 방문한 장소' 분석 페이지 구현

- REQ-2026-12-11-047의 후속 요청으로, 전체 UI를 막지 않고 `장소명을 가져오고 있습니다... (k/N)` 진행 문구를 표시하며 모든 날짜의 체류 지점 장소명을 조회한 뒤, 조회가 끝나면 가장 많이 방문한 장소 통계를 별도 사이드바 페이지에 보여 주도록 구현했다.
- `app.py`에 `coord_key`(소수점 4자리 중복 제거), 스레드 안전 24시간 공개 캐시(`lookup_nominatim_worker`), 백그라운드 작업 관리(`GeocodeJob`, `run_geocode_job`, `ensure_geocode_job`), 방문 집계(`aggregate_place_visits`)를 추가했다. 공개/전용 HTTPS Nominatim은 1.1초 간격, 로컬 루프백 Nominatim은 0.05초 간격을 적용하고 공개 조회의 30곳/10곳 상한을 제거했다.
- `지도와 타임라인`은 지도·지표·타임라인을 즉시 렌더링하고 `@st.fragment(run_every=1.5)`로 진행 문구와 장소명만 비동기 갱신하며, 선택한 날짜의 체류 지점을 우선 조회한다. 사이드바 `분석` 아래에 `🏆 자주 방문한 장소`(`page_visited_places`)를 추가해 조회 완료 후 최다 방문 장소·최장 체류 장소·고유 방문 장소 수 KPI, Altair 상위 10곳 막대 그래프, 전체 순위표를 표시한다.
- `test_timeline.py`에 3개 테스트(`coord_key`, `aggregate_place_visits`, `GeocodeJob` 우선순위·완료·취소)를 추가했다. `(base)`와 `computing` 두 Conda 환경에서 `py_compile`, `unittest -v test_timeline.py`(11/11 통과), `AppTest` 홈 로드를 검증했다. 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-049 — 자주 방문한 장소 그래프·표에 OpenStreetMap 바로가기 링크 연결

- REQ-2026-12-11-048의 후속 요청으로, **자주 방문한 장소**의 막대 그래프 항목이나 표의 장소명을 클릭하면 해당 장소의 OpenStreetMap URL로 이동하도록 구현했다.
- `app.py`에 `osm_place_url`을 추가해 `aggregate_place_visits` 결과에 대표 좌표 기준 `https://www.openstreetmap.org/?mlat=...&mlon=...#map=18/...` 링크(`지도 링크`)를 포함시켰다. Altair 막대 그래프에는 `href=alt.Href("지도 링크:N")`를 연결하고, 순위표는 장소명 자체가 클릭 가능한 Markdown 링크 표로 표시했다.
- `test_timeline.py`에 `지도 링크` 검증을 추가했고, `(base)`와 `computing` 두 Conda 환경에서 `py_compile`, `unittest -v test_timeline.py`(11/11 통과), Altair `href` 인코딩을 확인했다. 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-050 — 내장 샘플을 약 1,000개 기록점의 3일치 현실적 경로로 확장

- 사용자가 내장 샘플을 이동과 체류를 포함한 약 1,000개 위치 기록점으로 더 현실적으로 만들어 달라고 요청했다.
- `app.py`의 `sample_uploads()`를 고정 시드(`random.Random(42)`) 기반 보간 함수(`_interpolate_move`, `_interpolate_stay`)로 개편해 3일치 총 **1,019개** GPX 기록점(`2026-12-03` 333개·3.99 km·3곳 체류, `2026-12-04` 329개·10.07 km·2곳 체류·자전거 포함, `2026-12-05` 357개·5.60 km·3곳 체류)을 생성하도록 했다. 8회 체류가 5개 고유 장소(3회·2회·1회·1회·1회)로 묶여 **자주 방문한 장소** 순위가 바로 드러나며 공개 Nominatim 조회도 5건만 수행된다.
- `test_timeline.py`를 3일치·900~1,100개 기록점 및 자전거 구간 검증에 맞게 갱신했다. `(base)`와 `computing` 두 Conda 환경에서 `py_compile`, `unittest -v test_timeline.py`(11/11 통과)를 확인했다. 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-11-051 — 7개 실제 랜드마크 기반 약 10,000개 기록점 7일치 샘플 구성

- 사용자가 한강 중간 체류를 없애고 서울대 관정관, 성균관 명륜당, 광화문광장, 어린이대공원, IFC몰, 성심당, 국회의사당을 포함해 특정 장소에 자주 방문하는 약 10,000개 기록점의 현실적 샘플을 요청했다.
- 로컬 Nominatim으로 7개 실제 육상 좌표를 확인한 뒤 `app.py`의 `sample_uploads()`를 7일치(`2026-12-01`~`2026-12-07`, 10초 간격) 총 **10,003개** 기록점으로 개편했다. 총 18회 체류가 7개 고유 장소(서울대 관정관 5회, 성균관 명륜당 4회, 광화문광장 3회, IFC몰 2회, 국회의사당 2회, 어린이대공원 1회, 대전 성심당 1회)로 집계되며 전체 파싱·분석은 약 0.08초에 완료된다.
- `test_timeline.py`를 7일치·9,500~10,500개 기록점 기준으로 갱신했고, `(base)`와 `computing` 두 Conda 환경에서 `py_compile`, `unittest -v test_timeline.py`(11/11 통과)를 확인했다. 웹 배포, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-12-052 — 지도·시간축 탐색과 Google 타임라인 가져오기

- 사용자 요청에 따라 출발·도착 구간 숨기기를 삭제하고, 날짜의 전체 기록을 분석·내보내기에 사용한다. GPX와 현재 Google 지도 앱의 Android/iPhone 타임라인 JSON을 같은 업로더에서 처리한다. 구형 Takeout은 지원 범위에서 제외했다.
- 타임라인 선택에 맞춰 Leaflet 지도를 이동하며, 한국 시간축을 움직이면 브라우저에서 위치 점이 즉시 갱신된다. 사각형·다각형으로 전체 날짜를 검색하고 결과를 열면 해당 날짜와 첫 일치 기록점을 표시한다.
- Google의 명시적 방문은 자정 기준으로 날짜에 나누되 장소별 방문 횟수에서는 한 번으로 집계한다. 실제 경로가 없는 이동 끝점은 독립 표시한다. 강의 응용 아이디어는 정적 장소 정보 수집·과거 날씨·경로 겹침으로 정리했고 이번에는 탐색 기능을 구현했다.
- Google [내보내기 안내](https://support.google.com/maps/answer/6258979), [모바일 JSON 구조 예시](https://timelinemap.app/whats-in-the-file), [Streamlit 컴포넌트](https://docs.streamlit.io/develop/concepts/custom-components/components-v2), [Leaflet](https://leafletjs.com/)을 참고했다. OpenStreetMap 지도 타일을 사용한다.
- 단위 테스트 14개를 `base`와 `computing`에서 통과했다. Selenium으로 Android JSON 업로드, 체류 지점·경로 포커스, 두 영역 그리기, 검색 결과의 날짜 이동, 기록이 없는 시간의 점 숨김을 확인했다. 10,003점 샘플에서 시간축을 누른 채 드래그할 때 Streamlit WebSocket 요청이 발생하지 않았다. 자동 브라우저 확인 중 외부 타일은 차단했고 예제 JSON은 합성 데이터로 만들었다. Streamlit Cloud 배포와 제출은 하지 않았다.

### REQ-2026-12-12-053 — 영역 검색 계층·이동 유형 아이콘·장소 사진 제안

- 현재 날짜별 화면 안에 모든 날짜 대상의 영역 검색이 섞여 있는 구조를 확인했다. **날짜별 보기**와 **영역 검색**을 같은 수준으로 배치하고, 검색 결과 클릭 시 날짜별 지도의 위치와 시각을 여는 방향을 제안했다.
- 경로 구간의 Google 타임라인 이동 유형 또는 GPX 속도 기반 추정치를 아이콘과 텍스트로 표시하고, 혼합·판단 불가 상태를 구분하는 방향을 제안했다.
- Google Custom Search JSON API의 신규 가입 종료 및 Wikimedia Commons 라이선스 표시 요건을 확인했다. 선택한 공개 장소의 대표 사진을 Commons에서 확인해 표시하는 방안과 Google 이미지 검색 링크 방안을 제시했다. 이번 요청에서는 앱을 수정하지 않았다.

### REQ-2026-12-12-054 — Commons에 사진이 없을 때 BeautifulSoup 사용 가능성

- BeautifulSoup으로 공식 장소 페이지의 HTML에서 `og:image`, 운영시간, 공식 링크 등을 추출할 수 있다고 설명했다. 사진은 재사용 조건을 확인한 경우에 표시하고, 사진을 확인하지 못한 장소는 확인한 정보와 공식 페이지 링크를 보여 주는 방식을 제안했다.
- Open Graph와 Commons 문서를 확인했다. 앱 코드는 수정하지 않았다.

### REQ-2026-12-12-055 — Google 이미지 검색 결과의 BeautifulSoup 수집 검토

- Google `robots.txt`에서 `/search`와 `/imgres`의 자동 수집 제한을 확인했다. 제출용 앱에서는 Commons의 표시 가능한 사진을 사용하고, 사진이 없을 때 공개 장소에 대해 사용자가 직접 여는 Google 이미지 검색 링크를 제공하는 방향을 설명했다. 앱 코드는 변경하지 않았다.

### REQ-2026-12-12-056 — Bing·DuckDuckGo 이미지 검색 비교

- Bing 이미지 검색 쿼리 경로의 robots 제한과 Bing Search API 종료를 확인했다. DuckDuckGo는 루트 검색 URL을 허용하지만, 이미지 검색 결과를 제공하는 공식 공개 API는 확인하지 못했다. 두 서비스의 이미지 검색은 사용자가 직접 여는 링크로 활용할 수 있다고 설명했다.
- 앱 내부 자동 표시의 대안으로 이용 조건을 확인할 수 있는 Openverse 이미지 API를 안내했다. 장소별 검색 품질과 앱 코드에는 이번 요청에서 변경 사항이 없다.

### REQ-2026-12-12-057 — 공개 검색의 BeautifulSoup 적용과 작업 이력 확인

- DuckDuckGo 검색 화면과 별도로 로드되는 이미지 결과의 차이를 확인하고, SearXNG의 HTML·JSON 검색 인터페이스와 출처별 사용 조건을 설명했다.
- 공개 Commons의 광화문 사진 파일 설명 페이지가 robots 규칙상 허용되는지 확인하고, `computing` 환경의 BeautifulSoup으로 원본 사진 링크와 CC BY-SA 3.0 라이선스 링크를 실제 추출했다.
- 최근 사진 수집 질문이 각각 REQ-2026-12-12-053부터 이 항목까지 요약 기록되어 있음을 확인했다. 앱 코드는 변경하지 않았다.

### REQ-2026-12-12-058 — Wikimedia Commons 장소 사진 및 Git 초기화

- 사용자가 Commons 사진을 우선 구현하고 Git으로 되돌릴 수 있게 해 달라고 요청했다. 기말과제 폴더에 로컬 Git을 초기화하고 기존 상태를 `60f5087`로 커밋한 뒤 `before-commons-photos` 태그를 붙였다.
- 선택한 체류 지점의 Nominatim 연결 정보를 사용해 Commons 사진 한 장과 저작자·라이선스·원본을 표시한다. Commons 파일 또는 공개 장소 ID만 조회에 쓰며, 사진이 없으면 안내를 표시한다. Commons API의 HTML 저작자 필드는 BeautifulSoup으로 읽는다. Google 이미지 검색 등 다른 사진 공급원은 추가하지 않았다.
- 두 Conda 환경에서 단위 테스트 15개를 모두 통과했다. 브라우저에서 합성 기록의 광화문광장 체류 지점 선택 후 실제 Commons 이미지(500px), 저작자 표시 및 원본 링크를 확인했다. 배포나 외부 Git 원격 저장소 연결은 수행하지 않았다.

### REQ-2026-12-12-059 — 지도를 제목 바로 아래 오른쪽 열로 이동

- 사용자가 **지도와 타임라인** 제목 바로 아래에서 지도에 오른쪽 전체를 배정해 달라고 요청했다. 제목 아래를 두 열로 나누고 왼쪽에는 날짜·최소 체류 시간, 2×2 요약, 타임라인을 둔다. 오른쪽 열 전체에는 지도·지도 도구·시간축을 둔다.
- 관련 변경은 `app.py`와 `replay_map/style.css`다. 단위 테스트 15개를 통과했다. 브라우저로 1536px 화면에서 지도 상단이 요약 카드보다 위에 있는지, 390px 화면에서 지도가 가로로 잘리지 않는지와 체류 항목 선택을 확인했다.

### REQ-2026-12-12-060 — OpenLayers 지도와 월별 날짜 달력

- 사용자 요청을 반영해 Leaflet 라이브러리와 스타일을 제거하고 OpenLayers 10.11.0으로 교체했다. vendored JS·CSS·라이선스는 `replay_map/`에 포함했고, OpenStreetMap 배경 지도와 기존 지도·시간축 연동을 유지했다. [OpenLayers 배포 자료](https://openlayers.org/download/)
- 날짜 목록 대신 월별 달력을 열고 기록이 있는 날짜만 선택한다. 분석 화면을 바꿔도 날짜 선택을 유지하며, 영역 검색 결과는 해당 날짜로 이동한다. 시각 미상 기록은 별도 체크로 본다.
- 두 Conda 환경에서 단위 테스트 15개를 통과했다. 브라우저에서 월별 달력의 날짜 클릭, 페이지 간 선택 유지, 기록 없는 날짜 비활성화와 390px 모바일 격자를 확인했다. Selenium으로 OpenLayers의 체류 포커스, 시간축, 사각형·다각형 영역 검색 및 선택 결과의 날짜 이동을 검증했다.

### REQ-2026-12-12-061 — 경로 이동수단 아이콘과 표준 달력

- 경로 구간 라디오에 도보·자전거·자동차·버스·기차 등 이동수단 아이콘과 이름을 붙였다. Google 타임라인에서 확인되는 이동 유형은 해당 구간에 적용하고, GPX의 시각·거리로 추정한 값은 **추정**을 표시한다. 분류가 한 유형에 집중되지 않으면 **혼합 이동**, 판정 자료가 없으면 **이동수단 미상**으로 표시한다.
- 수제 달력 격자를 한국어 Flatpickr 달력으로 교체했다. 기록이 있는 날짜만 선택하고, 분석 화면 전환 및 영역 검색 결과에 선택 날짜를 반영한다. 달력 JS·CSS·MIT 라이선스는 `replay_map/`에 포함한다. [Flatpickr 설정 문서](https://flatpickr.js.org/options/)
- 두 Conda 환경에서 단위 테스트 16개를 통과했다. 브라우저에서 달력 선택·페이지 전환·390px 모바일 표시·혼합 이동 아이콘을 확인했고, Selenium으로 영역 검색 결과의 날짜 전환 및 지도 동작을 확인했다.

### REQ-2026-12-12-062 — Streamlit 기본 연·월·일 날짜 선택 상자

- 사용자는 달력 팝업 대신 Streamlit 목록에서 연도, 월, 일을 순서대로 고르는 방식이 가능한지 물었다. 선택한 연도에 기록이 있는 월만, 선택한 월에 기록이 있는 날짜만 보이는 기본 `st.selectbox` 세 개를 한 줄에 배치했다.
- 날짜 선택은 화면 간 유지하고, 기록 종류 변경 시 초기화하며, 영역 검색 결과의 날짜 이동과 날짜 미상 체크를 유지한다. 별도 JavaScript 달력 구성 요소와 Flatpickr 자산은 제거했다.
- 변경 파일은 `app.py`, `AGENTS.md`이며, `replay_map/calendar.js`와 Flatpickr 자산 3개를 삭제했다. `conda run -n computing python -m py_compile app.py`, `git diff --check`가 통과했고 런타임에서 달력 라이브러리 참조가 남지 않은 것을 확인했다. 브라우저 상호작용 확인은 하지 않았다.

### REQ-2026-12-12-063 — Colab T4 GeoLife 이동수단 분류 학습 노트북

- 사용자는 GeoLife를 가져와 Google Colab T4에서 학습하고 이동수단 분류 가중치를 얻을 수 있는 파일을 요청했다.
- `train_geolife_transport_model_colab.ipynb`를 추가했다. Microsoft 공식 GeoLife 1.3 다운로드, PLT/labels.txt 파싱, 1분 구간 속도·정지·가속도·방향·직진도 특징 생성, 사용자 단위 학습/평가 분리, CUDA XGBoost 학습, 성능 요약과 JSON 가중치/메타데이터 ZIP 다운로드를 구성했다. 이 모델은 현재 Streamlit 앱에 연결하지 않았다.
- 커밋 `f78edce`에 노트북과 기록을 저장했다. 노트북 JSON과 Python 코드 셀 구문을 검사하고 `git diff --check`를 확인했다. 실제 GeoLife 다운로드, Colab T4 실행, 학습 성능 및 가중치는 이 Mac에서 확인하지 않았다. 다음 단계는 사용자가 Colab에서 실행한 뒤 결과 가중치와 지표를 확인하는 것이다.
- GeoLife 공식 안내의 비상업 이용 및 파생물 재배포 제한을 노트북에 기록했다. 가중치의 재배포 가능 여부는 확정하지 않았으므로 공개 앱·제출 ZIP에 넣기 전 조건 확인이 필요하다.

### REQ-2026-12-12-064 — 현재 진행 상황 확인

- 사용자가 기말과제에서 지금 무엇을 하고 있는지 확인을 요청했다.
- 파일과 Git 로그를 읽었다. 주제는 지하철 경로 안내에서 'Day Replay — 위치 기록 탐색기'로 바뀌어 있었다(앱: `app.py`, 지도 `replay_map/`, Commons 사진 `commons_photo.py`). 최신 커밋은 deb9d3b이며 GeoLife 학습 노트북 추가가 마지막 작업이다.
- 미완료: 보고서(`EC_final_2026_2.ipynb`) 코드셀 0개로 미작성, 웹 배포 미완(배포 서버 연결 안 됨), eTL 제출 ZIP 없음, GeoLife 노트북 실행·모델 학습·앱 통합 미완. 마감은 내일 2026-12-13 23:59.
- 변경 파일은 이 문서뿐이다.

### REQ-2026-12-12-065 — Colab 의존성 충돌 및 CUDA 확인 수정

- 사용자가 Colab에서 requests 버전 고정에 따른 pip 충돌과 nvidia-smi 미설치 오류를 보여 주며 필요한 수정만 하고 추가 테스트는 생략해 달라고 요청했다.
- 노트북에서 requests 버전 고정을 제거하고, nvidia-smi 호출 대신 PyTorch CUDA 장치 확인과 XGBoost CUDA probe를 사용하도록 수정했다. 커밋 `0e97fef`에 저장했다.
- 사용자 요청에 따라 추가 테스트와 Colab 학습은 실행하지 않았다.

### REQ-2026-12-12-066 — GeoLife 모델 번들 반영과 이동수단 예측

- REQ-2026-12-12-063·065의 후속 요청으로 사용자가 Colab에서 받은 `geolife_transport_model_bundle.zip`을 반영해 예측하도록 요청했다.
- 번들 4개 파일을 `models/`에 두고 `transport_model.py`를 추가했다. 노트북과 같은 규칙(구간 1~300초, 250 km/h 이하, 1분 창, 창당 3구간 이상)으로 12개 특징을 만들고 XGBoost `multi:softprob` 결과의 argmax를 이동수단으로 쓴다.
- `app.py`의 `segment_transport`는 구글 이동수단 표시가 없는 GPX 경로에 모델 예측을 먼저 쓰고 '(AI 예측)'을 붙인다. 모델을 못 읽으면 기존 속도 규칙으로 돌아간다. '속도와 활동' 페이지에 'AI 이동수단 예측' 막대 그래프·표와 평가 지표 설명을 추가했다. `requirements.txt`에 `xgboost==2.1.4`를 추가했다.
- 확인: pyflakes 통과, `test_timeline` 16개 통과, 샘플 7일 예측 결과 12월 1~6일은 도보, KTX가 있는 12월 7일은 기차 144분·도보 89분으로 혼합 이동. 이 Mac에는 libomp가 없고 샌드박스에서 brew 설치가 막혀 Anaconda의 libomp를 `DYLD_FALLBACK_LIBRARY_PATH`로 지정해 검증했다. 브라우저 화면과 배포 환경 실행은 확인하지 않았다.
- 남은 일: 가중치 재배포 가능 여부 결정 전까지 가중치는 Git·배포에 넣지 않았다. 샘플의 체류 구간도 도보로 예측되는 한계가 있다.

### REQ-2026-12-12-067 — 배포 가능 여부와 로컬·배포 동작 일치

- 사용자는 제출이 배포 앱으로 이루어지므로 로컬과 배포 버전이 같아야 한다고 했다.
- 확인 결과 Git 원격 저장소와 배포 URL이 아직 없어 배포 버전은 없다. 로컬과 배포 코드는 같은 `app.py`지만 동작 차이가 두 가지 있었다. (1) `.nominatim/` 폴더가 있으면 로컬 Nominatim을 자동으로 써서 업로드 기록 장소명이 로컬에서만 나왔다. (2) 모델 가중치가 `.gitignore`에 있어 배포에서는 AI 예측이 빠진다.
- (1)은 `local_nominatim_endpoint`가 `NOMINATIM_LOCAL_REVERSE_URL` 환경 변수만 보도록 바꿔 기본 실행이 배포와 같게 했다. `.nominatim/start-day-replay.sh`는 이 변수를 직접 설정하므로 그대로 동작한다. Streamlit Community Cloud(Linux)에서 xgboost가 쓰는 OpenMP를 위해 `packages.txt`에 `libgomp1`을 넣었다.
- (2)는 GeoLife 재배포 조건과 관련된 사용자 결정으로 남겼다. pyflakes와 `test_timeline` 16개 통과. GitHub CLI는 `ryujonghyeok` 계정으로 로그인되어 있다.

### REQ-2026-12-12-068 — 모델 포함과 qwfjop 계정 배포

- 사용자가 모델 가중치를 넣고 GitHub `qwfjop` 계정으로 올리기로 정했다.
- `.gitignore`에서 `models/geolife_transport_xgb.json`을 빼고 커밋했다(17MB, GitHub 100MB 제한 이하).
- 이 Mac의 GitHub CLI에는 `ryujonghyeok` 계정만 로그인되어 있어 `qwfjop` 로그인이 필요하다. 저장소 생성·푸시와 Streamlit 배포는 아직 하지 않았다.

### REQ-2026-12-12-069 — qwfjop 공개 저장소에 올리기

- REQ-2026-12-12-068의 후속 요청으로 사용자가 `qwfjop` 로그인을 마치고 공개 저장소를 선택했다.
- 추적 파일에서 토큰·키 패턴과 원본 위치 기록이 없음을 확인한 뒤 [qwfjop/day-replay](https://github.com/qwfjop/day-replay)를 공개로 만들고 `main`을 푸시했다. 원격 `main`은 `269c513`이다.
- 남은 일: Streamlit Community Cloud에서 이 저장소의 `app.py`를 연결해 배포하고, 배포 URL에서 로컬과 같은지 확인한다.

### REQ-2026-12-12-070 — 배포 앱의 공개 Nominatim 장소명 실패

- 사용자가 [배포 앱](https://day-replay.streamlit.app/)의 '자주 방문한 장소'에서 "공개 Nominatim에서 일부 장소(7곳)를 불러오지 못했습니다"를 보고했다.
- 이 Mac에서 같은 요청은 200으로 응답했다. Streamlit Cloud는 여러 앱이 IP를 함께 써서 요청 제한·차단·시간 초과가 생기기 쉽다고 보고 세 가지를 고쳤다. User-Agent를 저장소 주소가 든 `DayReplay/1.0 (+https://github.com/qwfjop/day-replay)`로 바꾸고 Referer를 추가했다. 공개 요청 시간 제한을 5초에서 10초로 늘렸다. 실패하면 2초·4초 쉬고 최대 3번 시도한다.
- `test_timeline`의 User-Agent 기대값을 갱신했고 16개 모두 통과했다. 배포 서버의 실제 실패 원인(429/403/시간 초과)은 로그를 볼 수 없어 확인하지 못했다.

### REQ-2026-12-12-071 — 장소명 API 대화 정리와 배포 실패 해결안

- REQ-2026-12-12-070의 후속이다. 재시도 반영 뒤에도 배포 앱에서 7곳 모두 실패하고 "조회된 장소명이 없습니다"가 표시됐다. 전부 실패하므로 일시 제한보다 Streamlit Cloud 공유 IP에서의 차단(403) 가능성이 크다고 판단했다. 배포 로그는 확인하지 못했다.
- REQ-2026-12-11-032~046의 장소 API 결정(카카오 → Nominatim 통일 → 카카오 → OSM 복귀, 공개 Nominatim은 샘플·채점용 전용, 로컬·전용 Nominatim은 일반 업로드용)을 정리했다.
- 해결안으로 샘플 장소명 미리 저장, 방문자 브라우저에서 Nominatim 조회, Photon 대체, 카카오 로컬 API, 전용 Nominatim 서버를 비교해 제시했다. 코드는 바꾸지 않았다.

### REQ-2026-12-12-072 — 카카오 로컬 API 가격과 무료 사용량 확인

- REQ-2026-12-12-071의 후속 질문이다. [카카오 쿼터](https://developers.kakao.com/docs/ko/getting-started/quota)와 [유료 API 안내](https://developers.kakao.com/docs/ko/app-setting/paid-api)를 다시 확인했다.
- 카카오맵 REST API의 일간 무료 쿼터는 좌표로 주소 변환 100,000건, 카테고리·키워드 장소 검색 각 100,000건이다. 개발자 계정에서 처음 활성화한 앱에만 무료로 준다. 전체 API 월간 쿼터는 3,000,000건이다. 초과 요금은 좌표로 주소 변환 0.5원/건, 장소 검색 2원/건이다.
- 비즈월렛과 결제 카드를 연결하고 유료 API를 '사용 중'으로 켜야만 요금이 나간다. 켜지 않으면 쿼터를 넘긴 요청만 실패한다. 코드는 바꾸지 않았다.

### REQ-2026-12-12-073 — 카카오 로컬 API 연동 준비

- REQ-2026-12-12-072의 후속으로 사용자가 카카오 API 연동을 미리 해 두라고 요청했다.
- `app.py`에 `kakao_api_key`(환경 변수 또는 Secrets의 `KAKAO_REST_API_KEY`)와 `lookup_kakao`(좌표→주소 변환, 건물명 → 도로명 → 지번 순)를 추가했다. 키가 있으면 샘플은 바로, 업로드 기록은 왼쪽 메뉴의 체크박스를 켰을 때 카카오맵으로 조회한다. 키가 없으면 기존 Nominatim 동작 그대로다. 로컬은 `.streamlit/secrets.toml`(Git 제외), 배포는 Streamlit Secrets에 같은 키를 넣으면 같게 동작한다.
- 모의 응답 단위 테스트를 추가해 17개 모두 통과했다. 실제 카카오 호출은 키를 넣은 뒤 확인해야 한다. 카카오 결과에는 Wikidata·Commons 태그가 없어 장소 사진은 나오지 않는다.

### REQ-2026-12-12-074 — 카카오 키 설정 확인과 호출 줄이기

- 사용자가 로컬 `.streamlit/secrets.toml`에 키를 넣고 호출을 너무 많이 하지 말라고 했다. 키 값은 출력하지 않고 길이와 Git 제외만 확인했다.
- 실제 호출은 성균관 명륜당 좌표 1번만 했고 `성균관대학교`가 돌아왔다.
- `lookup_kakao_cached`를 추가해 같은 좌표(소수점 4자리)는 앱 프로세스가 살아 있는 동안 다시 호출하지 않는다. 기존 좌표 중복 제거와 함께 샘플은 앱이 켜질 때 7곳만 호출한다. 테스트 17개 통과. 배포 Secrets 설정 여부는 확인할 수 없다.

### REQ-2026-12-12-075 — 사이드바에서 장소명 제공자 선택

- 사용자가 배포 Secrets에도 카카오 키를 넣었고, 카카오와 기존 Nominatim을 모두 두고 사이드바에서 고르게 해 달라고 했다.
- 키가 있으면 사이드바에 '장소명 불러오기' 라디오(카카오맵 기본 / OpenStreetMap (Nominatim))를 표시한다. OSM을 고르면 기존 공개·로컬·전용 Nominatim 규칙 그대로다. 업로드 기록은 고른 제공자별 동의 체크박스를 켜야 조회한다. 제공자를 바꾸면 작업 키가 바뀌어 장소명을 다시 불러온다.
- pyflakes, 단위 테스트 17개 통과. AppTest로 라디오 표시·기본값을 확인했고, 제공자 선택 4가지 경우를 함수 단위로 확인했다. 이번 확인에서 실제 카카오·Nominatim 호출은 하지 않았다. 배포 화면은 확인하지 못했다.

### REQ-2026-12-12-076 — 속도와 활동을 지도와 타임라인에 통합, 이동수단은 AI만 사용

- 사용자가 언제·어디서·어떻게 이동했는지 한 화면에서 보이도록 '속도와 활동'을 '지도와 타임라인'에 합치고, 이동수단은 학습 모델만 쓰며 앱 안에서는 데이터셋 이름을 빼 달라고 했다(보고서에서 따로 설명).
- `segment_legs`/`day_legs`가 1분 창 예측에서 체류 시간과 겹치는 창을 빼고, 같은 수단이 2분 이내로 이어지면 묶고, 3분 미만 예측은 앞 구간에 붙인다. 속도 규칙 분류기(`classify_mode`, `MODE_LABELS`)를 지웠다. 기록점이 드물어 예측하지 못한 구글 경로만 구글이 기록한 이동수단을 보인다.
- 타임라인은 이동 구간마다 이동수단·시각·거리·평균 속도를 보이고, 고르면 지도가 그 구간을 강조한다. 지도 선과 시간 막대는 이동수단 색으로 칠하고 범례를 붙였다. 시간축을 움직이면 그 순간의 이동수단과 평균 속도를 보인다. 지도 아래 '이동 흐름'에 시간별 속도 막대 그래프와 이동수단별 시간 표를 두었다. '속도와 활동' 페이지와 메뉴를 지웠다. 모델 파일 이름을 `models/transport_*`로 바꿨다. Markdown 내보내기도 AI 기준이다.
- 확인: pyflakes, `node --check`, 단위 테스트 17개 통과. AppTest로 네 페이지를 예외 없이 그렸고 이동 구간 선택을 확인했다(네트워크는 가짜 응답). 브라우저에서 지도 색과 시간축 표시는 직접 보지 못했다. 합성 샘플의 20 km/h 내외 이동은 자전거로 예측된다.

### REQ-2026-12-12-077 — 카카오 장소 사진 누락 진단과 장소 군집화 검토

- KiroCrew 작업 맥락을 확인하기 위해 과제 기록과 최근 Git 이력을 읽었다. 카카오 좌표→주소 결과에는 앱에서 Commons 조회에 필요한 식별자가 채워지지 않아 사진 조회가 생략된다. 앱 코드를 읽어 확인했고 실제 API 호출은 하지 않았다.
- 장소명과 사진 식별자 조회를 분리하고, 방문 집계에는 캠퍼스 경계나 대표 장소 ID를 우선 적용하며 경계가 없으면 거리 기반 군집화를 검토하는 방향을 제안했다. 앱 코드는 수정하지 않았다.

### REQ-2026-12-12-078 — DBSCAN 방문 집계와 사진 표시 제거

- 자주 방문한 장소에서 이름이 확인된 체류 좌표를 DBSCAN으로 묶는다. 반경은 100m, 최소 고유 좌표는 2개이며, 고립 좌표는 개별로 집계한다. 그룹 이름은 가장 많이 방문한 세부 장소명을 사용한다.
- 타임라인의 Commons 사진 표시와 조회를 제거했다. 변경 파일은 app.py, requirements.txt, AGENTS.md이며 추가 테스트는 실행하지 않았다.

### REQ-2026-12-12-079 — 의존성과 배포 반영 상태 확인

- DBSCAN을 위한 scikit-learn>=1.6,<2 추가를 확인했다. 앱 소스와 의존성 변경은 로컬 작업 트리에 있으며 배포에는 아직 반영되지 않았다.

### REQ-2026-12-12-080 — 로컬과 Streamlit 제출용 소스 통합

- 사용자는 로컬과 Streamlit 배포에 같은 과제 소스를 사용하라고 요청했다. DBSCAN 집계와 사진 제거 변경을 배포에 사용하는 day-replay 저장소의 main에 반영한다.

### REQ-2026-12-12-081 — DBSCAN 적용 결과 표시

- 자주 방문한 장소 페이지 상단에 DBSCAN 집계 기준을 표시하고, 조회 완료 후 여러 좌표가 합쳐진 장소 수를 표시한다. 기존 DBSCAN은 화면에 별도 표시가 없었다. 배포 URL의 화면은 웹 도구에서 확인하지 못했다.

### REQ-2026-12-12-082 — 로컬 링크와 DBSCAN 점 유형 지도

- 자주 방문한 장소에 핵심점·경계점·노이즈를 파랑·주황·회색으로 표시하는 지도를 추가했다. 경계점이 생길 수 있도록 최소 고유 좌표를 3개로 조정했다.

### REQ-2026-12-12-083 — 실제 GPX 이동수단 진단과 군집 설명 설계

- 첨부 GPX를 로컬에서만 읽었다. 33,162점 모두 시각이 있고, 연속 쌍 중 30,665개는 1초 간격이다. 60초 초과 공백은 1,945개다.
- computing 환경에서 모델 로드가 실패했고 직접 import로 xgboost 미설치를 확인했다. 실제 배포 환경의 장애나 이동수단 정확도는 확인하지 않았다.
- 이동수단은 모델 로드 실패와 입력 부족을 구분해 안내하고, DBSCAN 군집에는 기존 조회 결과를 재사용해 대표명과 지역 및 방문 요약을 붙이는 안을 제안했다.

### REQ-2026-12-12-084 — XGBoost 설치, 실제 GPX 예측 확인 및 군집 카드

- computing에 XGBoost 2.1.4와 macOS 런타임 llvm-openmp를 설치했다. 업로드 GPX를 앱과 같은 경로로 로드해 최소 체류 4분 기준 도보 14, 지하철 11, 자동차 6, 기차 1구간을 확인했다. 실제 이동수단 정답과 비교하지 않았다.
- 타임라인에 미분류 시간과 사유를 표시했다. DBSCAN 지도 아래에 대표 장소명, 공급자가 반환한 시·구, 방문 횟수와 총 체류 시간 카드를 추가했다.
- 첨부 GPX는 외부로 보내지 않았다. 브라우저에서 카드 표시나 배포 반영은 확인하지 않았다.

### REQ-2026-12-12-085 — 화면 문구 다듬기

- 이동수단 결과와 예측하지 못한 이유, DBSCAN 지도와 카드 안내를 학생 과제 앱에 맞게 자연스러운 한국어로 정리했다.

### REQ-2026-12-13-086 — OpenStreetMap 길을 따라 움직이는 사흘치 샘플

- 사용자가 샘플을 바쁜 사흘로 줄이고, 매일 서울대(도서관·공학관·자연과학관)를 들르며, 이동수단에 맞게 지하철은 선로를, 걷기·달리기·자전거·버스는 인도와 도로를 따라 움직이고, DBSCAN에서도 의미 있는 군집이 생기며 장소명 조회가 20곳 안팎이 되도록 요청했다.
- `tools/extract_osm.py`로 `.nominatim/korea.osm.pbf`에서 서울 남부·도심의 도로, 2호선 선로, 역, 이름 있는 장소를 뽑고, `tools/make_sample_data.py`가 networkx 최단 경로 위에서 속도·정지(신호등, 버스 정류장, 역 정차)와 GPS 오차를 시뮬레이션해 `sample_data/day_replay_sample_2026-12-08~10.gpx`(10,901점)를 만든다. 앱의 `sample_uploads`는 이 파일만 읽고, 예전 직선 보간 생성 코드는 지웠다. 두 도구는 앱 실행에 필요하지 않다. 날짜별 씨앗은 체류가 쪼개지지 않고 예측이 잘 맞는 값으로 고정했다.
- 확인(외부 API 호출 없음): 체류 지점이 계획과 같게 10·10·9곳 나온다. 가짜 이름으로 돌린 DBSCAN은 고유 체류 좌표 26개, 군집 6개(집, 중앙·관정도서관, 500동, 301동·301동 식당, 샤로수길, 학생회관)와 노이즈 6개, 점 유형 핵심 18·경계 2·노이즈 6이다. AI 예측은 계획과 시간 기준 83.9% 일치한다. 달리기는 모델이 거의 배우지 못해 자전거로 나온다. 단위 테스트 17개 통과(샘플 날짜·지하철·버스 기준으로 갱신, 최소 점 3개에 맞게 DBSCAN 테스트 수정), AppTest로 네 페이지를 예외 없이 그렸다. 커밋에는 REQ-082~085의 미커밋 변경(미분류 구간 표, 지역 표시, DBSCAN 점 유형 지도)도 함께 들어간다.

### REQ-2026-12-13-087 — 현재 변경 사항 확인

- 로컬 main과 로컬에 기록된 origin/main이 모두 0ec0dbc이며 확인 당시 미커밋 변경이 없었다. 사흘치 샘플과 이전 DBSCAN·이동수단 UI 변경이 이 커밋에 포함된 것을 확인했다. 배포 화면은 확인하지 않았다.

### REQ-2026-12-13-088 — DBSCAN 설정과 여러 행정구역 표시

- 거리(25~2,000m)와 최소 점 수(2~15)를 조절하는 슬라이더를 추가했다. 기본값은 100m와 3개다. 장소명 조회 결과를 재사용해 지도와 방문 집계를 다시 계산한다.
- 군집 카드에 구성 좌표에서 확인된 시·구를 중복 없이 표시한다. 브라우저 확인과 배포는 하지 않았다.

### REQ-2026-12-13-089 — 앱 변경을 완료할 때 배포 브랜치 푸시

- 사용자가 로컬 앱 변경 시 커밋과 푸시를 기본으로 하도록 요청했다. 작업 규칙에 반영하고 보류 중인 DBSCAN 슬라이더 및 지역 표시와 함께 커밋한다.

### REQ-2026-12-13-090 — 지도에 DBSCAN 군집 테두리 표시

- DBSCAN 군집마다 점을 감싸는 반투명 볼록 다각형을 그린다. 핵심점·경계점·노이즈의 점 색상을 유지하며, 슬라이더에 맞춰 테두리도 다시 계산한다. 노이즈에는 테두리를 그리지 않는다.

### REQ-2026-12-13-091 — 장소 링크를 새 탭에서 열기

- 방문 순위표의 장소명과 방문 횟수 그래프 막대 링크를 새 탭에서 열도록 설정했다.

### REQ-2026-12-13-092 — 기말 평가 기준과 발전 방향 검토

- 평가 기준, 이전 과제 피드백, 앱과 샘플을 검토했다. 반복 이동 비교와 도착 시간 계획, 기억 단서 검색, 체류 시간 분석을 비교해 제안했다. 구현 전 아이디어 논의 단계다.

### REQ-2026-12-13-093 — 생활 패턴 분석 1단계 방향 선택

- 사용자는 C안을 선택했다. 장소 이름·분류, 장소 간 통행 지도와 시간 분석, 시간 배분 및 여러 주에 걸친 불규칙한 샘플을 우선한다. 체류 탐지와 모델 입력 조건을 확인하고 캠퍼스를 여러 군집에서 하나의 사용자 장소로 묶는 방식을 제안했다. 설계 논의 단계다.

### REQ-2026-12-13-094 — GPS 기록점만으로 분석

- 사용자는 일반적인 입력에 Google 방문 정보가 없다고 정정했다. 새 샘플과 분석의 필수 입력은 시각·위도·경도뿐이다. 체류와 이동을 추정하고, 긴 공백은 미확인으로 구분한다. 장소명 조회와 Google 방문 정보 없이도 군집과 사용자 지정 장소를 쓸 수 있어야 한다.

### REQ-2026-12-13-094 — GPS만으로 반복 이동과 시간 사용 분석

- 1dd8a6b 이후 배포 흐름에 따라 앱과 함께 mobility.py, sample_month.py를 배포한다. 세 가지 기존 도로 경로에서 28일간 시각과 좌표만 있는 불규칙한 샘플을 생성한다.
- 방문 장소와 이동 분석에서 DBSCAN 또는 HDBSCAN을 선택한다. 카카오 기본 조회와 업로드 동의 규칙을 유지하고 이름이 없으면 장소 번호를 붙인다. 같은 날 연속 체류 사이의 이동을 비교하고 10분 초과 공백은 제외한다. 시간 사용은 체류, 이동 추정, 기록 부족으로 표시한다.
- computing에서 28일 10,640점 파싱을 확인했다. 4분 체류 기준 DBSCAN 118건과 HDBSCAN 124건의 이동이 나왔다. 외부 조회와 배포 화면은 확인하지 않았다.

### REQ-2026-12-13-095 — 군집 입력 수 설명과 11월 샘플

- 4분 기준 기존 10,640점 → 체류 240구간 → 중복 제거한 중심 45점. 화면에 단계별 개수를 표시하고 지도와 타임라인의 배경 지도만 저채도로 변경했다.
- 2026년 11월 1~30일 샘플은 11,251점 → 256구간 → 47점. computing에서 test_timeline 17개 통과. 브라우저 색상은 미확인.

### REQ-2026-12-13-096 — Finn의 석 달과 균형 표본

- REQ-095 후속. 사용자는 1,000개 기준을 서로 다른 체류 중 GPS 표본으로 선택했다. AI로 91일 합성 일정과 표본 추출, 경유지 포함 비교, 월별 생활 반경과 시간 사용 분석을 구현했다. 좌표·시간만 들어 있는 25,678점에서 2분 기준 2,736개, 4분 기준 2,576개를 얻었다.
- tools/extract_osm.py로 한국 OSM PBF를 JSON으로 변환하고 tools/finn_routes.py에 JSON과 임시 폴더를 넘긴 뒤 tools/finn.py에 같은 폴더와 sample_data/finn.zip을 넘긴다. 네트워크 파일은 직접 만든 로컬 파일만 사용한다. 고정 시드 20260901. 도로·역·선로는 [OpenStreetMap 기여자](https://www.openstreetmap.org/copyright) 자료(ODbL)다. [서울대 건물 코드](https://eng.snu.ac.kr/communication/notice/notice?bbsidx=1384&fileidx=1615&md=preview#page=18)를 참고했다. 30동 등 일부 건물은 근사 위치다. 셔틀·철도는 합성 경로이며 실제 운행 기록이 아니다.
- app.py, mobility.py에서 체류와 이동을 분리하고 20분 미만 경유지 연결, 32점 거리 재표본화와 계층 군집 비교를 추가했다. 경로별 역 이름은 별도 역 위치와 관측점 사이 거리로 추정한다. 카카오 조회와 분리된다.
- computing 환경 test_finn 및 test_timeline 20개 통과. 외부 조회를 끈 AppTest로 분석 6화면 및 월별 전환 확인. 기본 아침 구간의 관악산역 인근 18건 중앙값 64.5분, 서울대입구역 인근 14건 56.4분. 실제 카카오 응답, 배포 브라우저, eTL 제출은 확인하지 않았다.

### REQ-2026-12-13-097 — UI 확인용 샘플 선택과 조회 중지

- REQ-096 후속. b1a4d8b의 Finn, 8f28bcc의 11월 생성기, 기존 12월 GPX 3개를 app.py와 sample_month.py에서 선택한다. 기본 3일, 자동 조회 기본 켜짐. 전환 시 이전 작업을 취소하고 날짜와 지도 상태를 구분한다.
- test_finn.py에 전환·조회 설정 유지·업로드 화면 복귀 검사를 추가했다. computing에서 21개 통과. 스레드를 모의 처리한 2분·25m DBSCAN 조회 대기열은 각각 3일 15개, 11월 15개, Finn 49개였다. 실제 API와 배포 화면은 확인하지 않았다.

### REQ-2026-12-13-098 — 샘플 로더 통합

- REQ-097 이후 import 문제로 november와 finn을 app.py에 옮기고 sample_month.py를 제거했다. computing에서 SamplePickerTest로 3일·1개월·3개월 전환과 샘플 복귀를 확인했다.

### REQ-2026-12-13-099 — 단일 실행 파일

- REQ-098 이후 mobility import 오류를 없애기 위해 mobility.py와 transport_model.py를 app.py에 통합했다. RESOURCES에 실행 자료를 압축해 담았다. 원본 자료는 개발용이며 변경 시 내장 자료도 갱신해야 한다. API 키는 넣지 않았다.
- computing에서 test_finn.py와 test_timeline.py 21개 통과. 별도 폴더에 app.py만 복사해 로컬 Streamlit 서버에서 초기 화면 10,901점 확인. AppTest로 분석 6화면, 3·30·91일 샘플 파싱, 첫 경로 모델 결과 13구간 확인. 실시간 API, 지도 타일의 브라우저 렌더링, 배포 화면은 미확인.

### REQ-2026-12-13-100 — Finn의 동대문디자인플라자 정기 방문

- REQ-099 단일 파일 유지. tools/finn_routes.py에 6호선을 추가하고 tools/finn.py에서 9·10·11월 6·4·6일에 기존 외출 후 DDP 일정을 넣었다. 합정에서 응암으로 우회하지 않도록 선로를 확인했다. 2호선 6회, 6호선과 도보 4회, 신당 환승 3회, 도로 기반 버스 모사 2회, 자전거 1회다.
- sample_data/finn.zip 및 app.py 내장 자료를 갱신했다. 변경일 16일, 총 26,105점. test_finn.py에 DDP 방문 검사를 추가했다. 재생성 일치, computing 테스트 22개 통과. 별도 폴더에서 Streamlit 서버 시작 및 외부 조회를 끈 AppTest 확인. 전체 기간 기본 설정 장소 1 → 장소 14는 아현역 부근 9회(중앙값 36.1분), 신당역 부근 7회(48.6분)로 묶였다. 실제 교통 통계가 아니며 카카오 응답·배포 화면은 미확인.

### REQ-2026-12-13-101 — 샘플 이동 보간

- 세 샘플의 이동 좌표 사이를 15초 간격으로 선형 보간한다. 10분 초과 공백과 20m 미만 이동은 유지하고 업로드에는 적용하지 않는다. computing에서 기존 테스트 22개 통과. 보간점은 실제 관측값이 아니므로 AI 예측의 신뢰도는 검증되지 않았다.

### REQ-2026-12-13-102 — 최근 변경 사항(REQ-052~101) 점검

- 사용자가 그동안 변경된 내용을 확인해 달라고 요청했다.
- `기말과제` 파일 목록, `git status`·`git log`(최신 커밋 `51df0a2`, `origin/main`과 동기화·작업 트리 깨끗함), `AGENTS.md`(현재 상태와 REQ-2026-12-12-052~REQ-2026-12-13-101)를 읽어 주요 변경 사항과 남은 제출 작업을 정리했다.
- 변경 파일은 이 문서뿐이며 앱·테스트·배포 화면은 새로 실행하지 않았다. 배포 앱 브라우저 최종 확인, 보고서(`EC_final_2026_2.ipynb`) 작성, 제출 ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-13-103 — 지도와 타임라인 Google Maps 타임라인(웹) 스타일 UI 개편

- 사용자가 **지도와 타임라인** 화면을 Google Maps 타임라인(웹 버전) 스타일로 개편해 달라고 요청했고, 계획 확인을 통해 다른 분석 페이지는 유지하고 월별 클릭 가능 막대 그래프와 1줄 요약 + 접이식 이동 흐름 구성을 확정했다.
- `app.py`에 `month_bar_data`, `month_bars_component`(`day_replay_month_bars`), `timeline_rail_component`(`day_replay_timeline`)를 추가했다. 왼쪽 패널 상단에 `최신일` 버튼·`⚙️` 최소 체류 시간 팝오버·연/월/일 선택·월별 일간 이동 거리 파란 막대(클릭 시 날짜 이동)·1줄 요약 지표를 두고, 아래에 스크롤 가능한 세로 레일 타임라인(체류 장소 카드 + 이동수단 색 레일 커넥터, 클릭 시 지도 포커스/해제)을 배치했다. 오른쪽에는 OpenLayers 지도를 바로 띄우고 아래에 접이식 `📈 이동 흐름`과 미분류 구간 표를 두었다.
- `test_timeline.py`에 `month_bar_data` 단위 테스트를 추가했다. `computing` 환경에서 `py_compile`, `unittest -v test_timeline.py test_finn.py`(23/23 통과), `AppTest.from_string`으로 `page_map_timeline` 예외 없음 확인 후 `qwfjop/day-replay`의 `main`에 푸시한다. 배포 화면 브라우저 확인, 보고서 작성, ZIP 패키징 및 eTL 제출이 남아 있다.

### REQ-2026-12-13-104 — 세로 시간축(gtl-list 왼쪽) 이동 및 타임라인 레일·이동 아이콘 원 제거

- REQ-2026-12-13-103의 후속 요청으로, `replay-time`을 세로 형태로 바꿔 `gtl-list` 왼쪽에 배치하고, `gtl-rail` 세로선과 이동 구간 아이콘(`gtl-badge`) 주변 원·테두리를 제거했다.
- `app.py`의 `timeline_rail_component`를 2열(`.gtl-shell`: 왼쪽 56px 세로 `.vtime` + 오른쪽 `.gtl-list`)로 구성해 00:00~24:00 세로 활동 띠와 슬라이더를 두고, 드래그 시 브라우저 `window` 커스텀 이벤트(`day-replay:time`)로 OpenLayers 지도 커서를 실시간 동기화하도록 연결했다. `.gtl-rail::before`와 `.gtl-item.is-move .gtl-badge`의 원·테두리를 제거해 체류 지점 배지와 깔끔한 이동 아이콘만 남겼다.
- `replay_map/app.js`에 `day-replay:time` 리스너를 추가하고 `replay_map/style.css`에서 지도 아래 중복 가로 슬라이더를 숨긴 뒤 두 파일을 `app.py`의 `RESOURCES`에 재압축 반영했다. `node --check`, `py_compile`, `unittest -v test_timeline.py test_finn.py`(23/23 통과), `AppTest`를 확인하고 `qwfjop/day-replay`의 `main`에 푸시한다.

### REQ-2026-12-13-105 — 군집 지도 색상(군집별)·모양(핵심·경계·노이즈) 구분 적용

- 사용자가 **방문 장소와 군집 분석** 지도에서 군집은 색으로 구분하고, 핵심점은 색이 채워진 원, 경계점은 테두리만 있는 원, 노이즈는 점선 원으로 표시하도록 요청했다.
- `app.py`의 `aggregate_place_visits`에서 각 체류 지점에 `role`(`core`/`border`/`noise`)을 기록하고, `show_cluster_map`에서 10색 군집 팔레트로 다각형 테두리와 점 색상을 맞췄다. 핵심점은 채운 원(`ScatterplotLayer`, `filled=True`), 경계점은 테두리 원(`ScatterplotLayer`, `filled=False, stroked=True`), 노이즈는 SVG 점선 원(`IconLayer`, `stroke-dasharray`)으로 렌더링하고 범례를 갱신했다.
- `computing` 환경에서 `py_compile`, `show_cluster_map` 레이어 JSON 검증, `unittest -v test_timeline.py test_finn.py`(23/23 통과)를 확인하고 `qwfjop/day-replay`의 `main`에 푸시한다.

### REQ-2026-12-13-106 — 타임라인 체류 배지 빨간 원 배경 제거

- REQ-2026-12-13-104의 후속 요청으로, `app.py`의 `.gtl-item.is-stop .gtl-badge`에서 빨간 원 배경과 그림자를 제거해 아이콘만 깔끔하게 표시하도록 수정했다.
- `py_compile` 확인 후 `qwfjop/day-replay`의 `main`에 푸시한다.

- `REQ-2026-12-13-107` | 2026-12-13 KST | Unified the vertical `.replay-time` scrubber (custom pointer-drag track with visible `.replay-thumb` indicator, colored activity bands, live `HH:MM` clock, and keyboard arrow support), `.gtl-list` timeline, and OpenLayers `.replay-map` into a single 3-column `day_replay_map` component (`replay_map/index.html`, `replay_map/style.css`, `replay_map/app.js`, re-bundled into `RESOURCES` in `app.py`) so dragging the vertical scrubber or clicking a timeline item directly drives `position(follow)` and moves the OpenLayers cursor dot in real time; removed redundant `timeline_rail_component()`.

- `REQ-2026-12-13-108` | 2026-12-13 KST | Content-hashed `route_map_component()` name (`day_replay_map_<sha1>`) and mount key (`route_map_<sha1>`) in `app.py` so Streamlit's v2 component frontend immediately unmounts any cached old Shadow DOM (with the legacy horizontal scrubber) and mounts the unified 3-column vertical `.replay-time` + `.gtl-list` + OpenLayers `.replay-map` component on hot reload.

- `REQ-2026-12-13-109` | 2026-12-13 KST | Converted `방문 장소와 군집 분석` (`_render_visited_places_body`) into a 2-column layout (`list_col` on the left with a scrollable `묶인 장소별 방문 기록` list and `map_col` on the right with `체류 지점 지도` at `height=520`) so the cluster map is no longer stretched horizontally.

- `REQ-2026-12-13-110` | 2026-12-13 KST | Synced the vertical `.replay-time` scrubber thumb with `.gtl-list` (Option A): added `endSecond` to timeline items in `app.py`, highlighted the active time-range item (`.is-active-time`), auto-scrolled `.gtl-list` so the active item aligns horizontally with `.replay-thumb`, added `padding-block: 220px` so early/late items also align, and re-bundled `RESOURCES` (`a9b72557`).

- `REQ-2026-12-13-111` | 2026-12-13 KST | Redesigned `방문 장소와 군집 분석` (`page_visited_places`) per user sketch: removed `분석 기간` selector, moved `최소 체류 시간`, `장소 묶기` controls, summary stats, and scrollable `묶인 장소별 방문 기록` into the left column, expanded `체류 지점 지도` to the full height of the right column (`height=780`), and tightened `show_cluster_map` initial zoom using 5th–95th percentile clustered points (`view_proportion=0.88`, `zoom + 1.2`, capped at `15.5`).

- `REQ-2026-12-13-112` | 2026-12-13 KST | Added smooth speed/spacing-aware dynamic zoom in/out and damped `requestAnimationFrame` camera follow while scrubbing `.replay-time` (cancelling automatically on manual map pan/wheel), switched `.gtl-list` auto-scroll to center the active item in the list viewport without top/bottom padding, and re-bundled `RESOURCES` (`e0a8ab2f`).

- `REQ-2026-12-13-113` | 2026-12-13 KST | Updated `방문 장소와 군집 분석` in `app.py`: set `이웃 거리 (m)` slider range to `100`–`5000` (step `100`, default `2000` m / 2 km) while preserving `PLACE_CLUSTER_RADIUS_M = 25` for backend defaults/tests, and updated `show_cluster_map` to fit all clustered points (`frame[frame["cluster"] >= 0]`) tightly with `view_proportion=0.88` and `min(view.zoom, 15.5)` without quantile trimming or zoom overshoot so every cluster remains visible.

- `REQ-2026-12-13-114` | 2026-12-13 KST | Synced `장소 묶기` settings (`cluster_method`, `cluster_radius_m`, `cluster_min_points`) via `st.session_state` (`_get_cluster_settings()`) so `반복 이동과 통학 경로` (and other analysis pages) reuse the exact values from `방문 장소와 군집 분석` instead of a duplicate expander, and converted `show_trips()` into a 2-column layout with the route controls/stats on the left and the `이동 경로 지도` (`height=640`, `view_proportion=0.88`) on the right.

- `REQ-2026-12-13-115` | 2026-12-13 KST | Polished awkward Korean phrasing (`기록점` → `위치` / `위치 기록` / `GPS 좌표` / `위치 개수` across `app.py` and `replay_map/app.js`) and added a programming/data-analysis familiarity selector on `page_home()` plus a synced `전문 용어 보기` sidebar toggle (`tech_mode`) that dynamically switches technical terms (`DBSCAN/HDBSCAN`, `핵심점/경계점/노이즈`, `Convex Hull`, `RMS`, `90백분위수`, `표본`) to plain everyday Korean when off; re-bundled `RESOURCES` (`1dc1f7a9`).

- `REQ-2026-12-13-116` | 2026-12-13 KST | Applied Plan A & B on cluster map (`최소 점 수` range `2..60` default `15`, live `core`/`border`/`noise` counts above map, Carto Positron Light basemap on cluster & commute maps, muted editorial palette, semi-transparent density-stacking core points without white rings, proper hull→core→border→noise layer order, and hover tooltips with place name & role) and extracted the 6,900-line `RESOURCES` bundle from `app.py` into `resources.py` (`from resources import RESOURCES`), reducing `app.py` from ~10,160 lines to ~3,260 lines while keeping `streamlit run app.py` 100% compatible.

- `REQ-2026-12-13-117` | 2026-12-13 KST | Shifted Finn's home trackpoints (14,576 points within 100m of `(37.5482, 126.9118)`) in `sample_data/finn.zip` and `resources.py` (`RESOURCES["finn.zip"]`) to `(37.55125, 126.91390)` so the #1 most visited home cluster reverse-geocodes as **`메세나폴리스 3동`** (apartment name in Hapjeong-dong) instead of `'상가'` / `'웅천섬유'`.

- `REQ-2026-12-13-118` | 2026-12-13 KST | Made each cluster card in `묶인 장소별 방문 기록` (`page_visited_places`) a full-width clickable button (`cluster-card-<key>`) that toggles `selected_cluster_key` in `st.session_state`, highlights the selected cluster hull on the right-side PyDeck map, zooms directly to that cluster (`view_proportion=0.72`, `zoom` clamped `11.0..15.5`, re-keyed `st.pydeck_chart(..., key=f"cluster-map-{selected_cluster}")`), and adds a `전체 군집 보기`/`전체 장소 보기` reset button.

### REQ-2026-12-13-119 — 이동 분석 개선과 보고서 초안

- app.py에 리소스를 다시 내장했다. 원본 위치로 체류와 통계를 계산하고 샘플 이동수단 예측 시에만 보간한다. 장소 범위는 100m·15점 기본, 건물별 25m·3점, 생활권별 2km·15점, 직접 설정을 제공한다.
- 화면 6개로 정리하고 경로별 가상 시간 비교, 출발 시각, 선택형 날씨 조회, 요일별 시간표를 추가했다. Finn 아침 32건 중 경로 1의 15건을 경로 2와 비교해 약 145분 절약을 추정했다. 23개 테스트 통과. 단독 app.py를 Chrome에서 실행해 홈, 비교, 시간, 생활 패턴을 확인했다. Open-Meteo 샘플 요청 성공. 보고서는 로컬 초안이며 인적 사항과 소감, 제출은 별도다.

### REQ-2026-12-13-120 — 자료 분리와 장소별 방문 내역
- 요청에 따라 기존 resources.py와 내장 자료의 일치를 확인한 뒤 import를 복원했다. 실행 시 두 파일을 같은 폴더에 둔다.
- 방문 장소 화면에서 지도 점·구역과 목록 버튼이 선택 상태를 공유한다. 최근 방문부터 날짜, 도착·출발, 체류 시간을 보여 준다.
- Chrome에서 별도 폴더의 3일 샘플로 지도 점, 전체 보기, 카드, HDBSCAN 전환을 확인했다. 보고서 초안은 두 파일의 코드 셀과 화면 사진 4장을 포함하며 이번 요청에 따라 Git에 포함한다.

### REQ-2026-12-13-121 — 장소별 방문과 세부 체류 구분
- 방문 장소 화면에서 같은 군집의 연속 체류를 묶는다. 최대 간격 30분, GPS 단절 10분, 다른 군집 체류와 연속 이탈 좌표를 확인한다.
- 지도 아래에서 방문별 상세 체류를 펼친다. 방문 일수, 방문 횟수와 체류 지점 수를 따로 표시한다. 사용자 요청으로 보고서 수정은 보류했다.

### REQ-2026-12-13-122 — 방문 장소 범위 선택
- 방문 장소의 군집 방식 선택과 접이식 설정을 네 개의 범위 버튼으로 바꿨다. 화면에서는 DBSCAN으로 분석하며 직접 설정에서만 거리와 최소 위치 수를 조정한다.

### REQ-2026-12-13-123 — 지도의 배경과 재방문 기준
- 지도와 타임라인의 OpenLayers 배경을 방문 장소와 같은 CARTO Positron 계열로 맞췄다.
- 군집 방문은 기록 전체를 시간순으로 처리한다. 날짜 변경이나 미분류 체류는 군집을 바꾸지 않으며 다른 군집에 들른 뒤 돌아올 때 새 방문으로 센다.

### REQ-2026-12-13-124 — VersaTiles Neutrino
- 지도와 타임라인, 방문 장소, 이동 경로 비교에 VersaTiles Neutrino(현행 별칭 Muted)를 적용했다. 세 화면이 resources.py의 동일한 스타일을 불러온다.
- OpenLayers용 스타일 어댑터와 라이선스를 resources.py에 포함했다. 타임라인의 스타일 로딩이 실패하면 OSM 기본 타일을 표시한다.

### REQ-2026-12-13-125 — 최종 제출용 앱 문구 다듬기 및 보고서 완성
- `app.py`의 어색한 번역 용어(`제곱평균제곱근`, `볼록 껍질`, `핵심점/경계점/노이즈`)를 영어 원어(`RMS`, `Convex Hull`, `Core/Border/Noise`, `Resampling`)로 정리했다(일반 모드는 쉬운 일상 표현 유지).
- `Day_Replay_보고서_초안.ipynb`를 학생 어조와 자연스러운 영어 기술 용어로 전면 다듬고, `AGENTS.md`의 모든 주요 질문·요구사항(461건 비교, 프라이버시, VersaTiles Neutrino, 비동기 Reverse Geocoding, Google Maps Timeline 세로 Scrubber·Shadow DOM 캐시 해결·동적 Zoom, DBSCAN 5점 표본 진단·4개 프리셋, XGBoost Interpolation 격리, 일반/전문 용어 모드, `resources.py` 분리, 메세나폴리스 샘플 조정)을 개발 과정·문제 해결·AI 질문 리스트(Antigravity + OpenAI Codex)·소감에 반영했다.
- 보고서의 `app.py`·`resources.py` 코드 셀을 최신 파일과 바이트 단위로 동기화하고 4장의 스크린샷 첨부를 보존했으며, eTL 제출용 파일명(`유종혁_202691750_Day_Replay.ipynb`) 사본을 함께 생성했다. 23개 단위 테스트와 4개 페이지×2모드 `AppTest`를 모두 통과했다.

### REQ-2026-12-13-126 — 제출 최종 UI·아이콘·가이드·출처 페이지 정리
- 첨부 아이콘 시트(5종)를 균일 분할해 `assets/icon_{bike,walk,bus,subway,stop}.png`로 저장하고 `resources.py`에 내장해 타임라인 목록과 범주에서 이모지 대신 표시하도록 적용했다.
- 홈 화면에 Google 지도 타임라인 5단계 내보내기 가이드 이미지(`assets/google_timeline_export.jpg`)와 OwnTracks 등 서드파티 GPX 앱 지원 안내를 추가하고, 샘플을 3개월 기록 1종으로 단일화하며 `Finn`, `ODbL`, `합성 경로와 역 위치`, `기록 품질`, `하루 평균 기록 범위`, `가장 가까운 위치` 문구를 제거했다.
- 장소명 조회를 카카오맵 로컬 API로 고정해 Nominatim UI를 제거했고, 지도·API 출처와 개인정보 안내는 별도 페이지(`ℹ️ 출처 및 안내`)로 분리했다.
- `지도와 타임라인`에서 범주(`.replay-legend`)를 지도 위로, 검색 도구 바(`.replay-search-bar`)를 지도 아래로 옮기고 하단을 2열(`이동 흐름` | `영역 검색 결과`)로 배치했다. 23개 단위 테스트, 7개 페이지 `AppTest`, 보고서 노트북 동기화를 모두 검증했다.

### REQ-2026-12-13-127 — Google 타임라인 내보내기 가이드 고해상도 이미지 교체
- 새로 업로드한 5단계 고해상도 스크린샷을 1→5 순서로 가로 병합(`2408×1024`)해 `assets/google_timeline_export.jpg` 및 `resources.py`에 교체 반영하고, 보고서 노트북(`Day_Replay_보고서_초안.ipynb`, `유종혁_202691750_Day_Replay.ipynb`)의 `resources.py` 셀도 동기화했다.

### REQ-2026-12-13-128 — 내보내기 가이드 고해상도 개별 그리드·기본 접힘 및 홈 정리
- 5장을 가로 1장으로 합쳤을 때 화면 폭에 맞춰 각 단계가 ~180px로 축소되던 해상도 문제를 해결하기 위해, 5장 원본을 개별 파일(`assets/google_timeline_step1..5.jpg`)로 분리해 `resources.py`에 내장하고 2행 3열 그리드로 표시했다(클릭 시 전체화면 확대 가능).
- `Google 지도 타임라인 내보내기 방법` expander를 기본 접힘(`expanded=False`)으로 변경하고, 파일을 업로드한 상태(`active_source != "sample"`)에서는 `"3개월 샘플로 통학 경로 비교하기"` 버튼을 숨겼다.
- `분석 기준과 개인정보 처리`에서 `"위치 기록이 드물어 예측할 수 없는 구글 경로는 구글이 기록한 이동수단을 보입니다."` 문구를 제거하고 보고서 노트북과 동기화했다.

### REQ-2026-12-13-129 — 타임라인 연속 중복 체류 장소 병합
- `_build_timeline_items()`에서 사이에 이동 구간(`leg`/`track`) 없이 같은 장소명 또는 반경 60m 이내로 연속된 체류 항목(`stop`)을 하나의 타임라인 항목으로 병합하도록 수정했다(예: 2026-09-05 `메세나폴리스 3동` `00:00–06:53` + `07:06–09:56` → `00:00–09:56` 596분).
- 보고서 노트북(`Day_Replay_보고서_초안.ipynb`, `유종혁_202691750_Day_Replay.ipynb`)의 `app.py` 셀을 동기화하고 23개 단위 테스트 통과를 확인했다.

### REQ-2026-12-13-130 — 방문 장소 기본값·표·DBSCAN 표기 안내 정리
- `방문 장소` 기본 분석 범위를 `생활권별`(2km, 15점)로, `최소 체류 시간 (분)` 슬라이더 범위를 `5~30분`(기본값 `10분`)으로 조정했다.
- 지도 상단의 기술적 점 표기 안내(`Core`/`Border`/`Noise`)를 `ℹ️ 출처 및 안내` 페이지의 `DBSCAN 지도 표기 안내` 섹션으로 옮기고 영문 DBSCAN 용어로 정리했다.
- `방문 횟수 상위 장소` 하단의 HTML 표를 Streamlit 기본 `st.dataframe` (`LinkColumn` 포함)으로 교체하고, `"여러 좌표를 묶은 장소"` 문구를 `"클러스터"`로 통일했다.
- 보고서 노트북 동기화 및 23개 단위 테스트·4개 페이지 `AppTest` 통과를 확인했다.

### REQ-2026-12-13-131 — 사용자 관점 분석 기반 전수 점검 및 최종 정리 (/goal)
- `app.py`에 남아 있던 Nominatim 관련 미사용 코드(`OSM_PROVIDER`, `NOMINATIM_REVERSE_URL`, `lookup_nominatim*`, `read_place_response`, `local/private_nominatim*`, `grading_gpx_checkbox_key`)를 완전히 제거하고 `run_geocode_job`을 카카오맵 전용으로 단순화했다(`test_timeline.py`도 카카오 기반으로 정리, 21/21 통과).
- 홈의 `"3개월 샘플로 통학 경로 비교하기"` 버튼(`open_demo`)이 새 슬라이더 범위(`5~30분`, 기본 `10분`)와 `생활권별`(2km, 15점)에 맞도록 수정했고, `지도와 타임라인` 상단 요약의 `체류 N곳`을 병합된 타임라인 체류 개수와 일치시켰다.
- 남아 있던 개발자용/어색한 표현(`중복을 뺀 표본`, `고유 표본`, `90백분위(분)` → `P90 (분)`, 5점 표본·직선 보간 설명 등)을 정리하고 홈의 중복 expander를 `ℹ️ 출처 및 안내` 페이지 링크로 교체했다.
- 전체 7개 페이지 × 2개 모드(일반/전문, 총 14회 `AppTest`) 예외 0건과 보고서 노트북 동기화를 검증했다.

### REQ-2026-12-13-132 — 사이드바 토글·현재 기록 캡션 제거 및 기술 용어 출처 페이지 단일화
- 사이드바에서 `샘플 장소명 자동 조회` 토글(항상 기본 켜짐 유지), `전문 용어 보기` 토글, `현재 기록 · 샘플 · 3개월 샘플 기록 (9~11월)` 캡션을 모두 제거했다.
- 메인 화면 전체에서 전문 용어를 배제(`is_tech_mode() -> False`)하고, `DBSCAN`, `Core/Border/Noise`, `Convex Hull`, `RMS`, `P90`, `XGBoost`, `Reverse Geocoding` 등 기술 용어 설명을 `ℹ️ 출처 및 안내` 페이지에만 모았다.
- `test_finn.py` 업데이트, 보고서 노트북 동기화, 21개 단위 테스트 및 7개 페이지 `AppTest` 통과를 확인했다.

- `REQ-2026-12-13-133` (2026-12-13 KST):
  - 요청: `이동 경로 비교` 표의 `경로 1, 2, 3, 4`에 지도 색상을 함께 표시하고, `경로는 어떻게 구분하나요?` 안내를 `출처 및 안내`로 이동하며, 실제 비가 온 날에 맞게 3개월 샘플의 이동 소요 시간을 조정해 시연 가능하게 수정.
  - 반영:
    - `app.py` `show_trips()`에서 경로 요약 표 표시용 복사본(`display_stats`)의 `경로` 열에 지도 팔레트(`palette`)와 동일한 색점(`🟠`, `🟢`, `🟣`, `🟤`)을 붙여 `🟠 경로 1` 형식으로 표시하고 안내 캡션 추가.
    - `show_trips()`의 `경로는 어떻게 구분하나요?` expander를 제거하고 `page_credits()`(`ℹ️ 출처 및 안내`)의 `분석 알고리즘 및 기술 용어 안내`로 이동.
    - `weather_panel()` 캡션에서 가상 이동 관련 문구를 제거하고 Open-Meteo 출처만 간결히 유지.
    - `sample_data/finn.zip` 및 `resources.py`(`RESOURCES["finn.zip"]`)에서 Open-Meteo 기준 2026년 9~11월 서울 강수일(1mm 이상 17일)의 이동 구간 간격을 1.22배로 조정(일별 타임스탬프 단조 증가 및 00:00:00~23:59:59 KST 유지).
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb`의 `app.py`/`resources.py` 셀 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), Open-Meteo 실데이터 기준 대표 통학 구간 강수일 5일 중앙값 `66.0분` vs 비강수일 27일 중앙값 `56.8분` (`+9.2분` 차이 확인), `AppTest` (`page_commute`, `page_credits` 예외 0건).

- `REQ-2026-12-13-134` (2026-12-13 KST):
  - 요청: `이동 경로 비교` 표의 색 표시를 이모지가 아닌 지도 RGB와 정확히 일치하는 원형 도형으로 바꾸고, 데이터가 충분한 구간만 비교(현 샘플 기준 집↔서울대, 집↔DDP만 노출).
  - 반영:
    - `app.py`에 6색 `ROUTE_PALETTE`와 `MIN_COMPARABLE_TRIPS = 10`, 표준 라이브러리(`struct`, `zlib`, `base64`) 기반 안티앨리어싱 32×32 RGBA 원형 PNG data URI 헬퍼 `_route_dot_uri()` 추가.
    - `show_trips()`에서 `(출발지, 도착지)`별 10회 이상 반복 구간만 필터링(10회 이상 구간이 없는 짧은 업로드 기록은 전체 구간 fallback + 안내 문구).
    - `show_trips()` 표 맨 앞에 `색` 열을 추가해 `st.column_config.ImageColumn("색", width="small")`로 지도 경로선과 동일한 RGB 원형 도형 표시, 지도 `PathLayer`도 동일 `ROUTE_PALETTE` 공유.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), 6색 PNG 픽셀 RGB 일치 확인, 3개월 샘플 10회 이상 필터 결과 4개 구간(54·52·24·22회) 확인, `AppTest` `page_commute` 예외 0건.

- `REQ-2026-12-13-135` (2026-12-13 KST):
  - 요청: `이동 경로 지도`의 파란 선(`선택한 이동`) 제거, 출발/도착 원형 마커에 `S`/`E` 라벨 추가, 경로 요약 표의 행을 클릭하면 해당 경로만 필터링, 그리고 `비가 온 날은 더 오래 걸렸을까?`에서 강수일이 3일로만 뜨는 원인 설명 및 개선.
  - 반영:
    - `app.py` `show_trips()`에서 파란 `active-path` `PathLayer`와 `지도에서 볼 이동` selectbox 제거.
    - 출발(초록)·도착(빨강) `ScatterplotLayer` 위에 흰색 굵은 `S`/`E` `TextLayer` 라벨 추가.
    - 경로 요약 표(`st.dataframe`)에 `on_select=choose_row`, `selection_mode="single-row"`를 연결해 행 클릭 시 `비교할 경로`와 지도가 해당 경로만 보여주도록 연동(해제 시 `전체`로 복귀).
    - `weather_panel(frame, fallback_frame=None)`의 최소 일수 기준을 3일(전체 날짜 6일)로 완화하고, 단일 경로 선택 시 강수일이 부족하면 해당 `출발지 → 도착지` 전체 구간 기준으로 자동 fallback 비교하도록 개선(`rainfall` timeout도 8초로 여유 확보).
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건.

- `REQ-2026-12-13-136` (2026-12-13 KST):
  - 요청: `이동 경로 지도`에서 `S`/`E` 라벨이 보이지 않는 문제 해결, `경로 4`/`경로 6`처럼 다른 목적지가 DDP 클러스터에 섞이는 과도한 클러스터링 개선, 그리고 `이동 경로 비교`에서 `분석 기간`·`최소 체류 시간` 컨트롤 제거.
  - 반영:
    - `app.py`에 표준 라이브러리(`struct`, `zlib`, `base64`) 기반 48×48 원형 배지 PNG 생성 헬퍼 `_endpoint_icon_uri()` 추가(초록 원 + 흰색 `S`, 빨강 원 + 흰색 `E`, 흰색 외곽선) 및 `show_trips()`의 `ScatterplotLayer`+`TextLayer`를 단일 `IconLayer`로 교체.
    - `page_visited_places()`에서 `이동 경로 비교`(`section == "반복 이동과 통학 경로"`) 분기를 분리해 `분석 기간`·`최소 체류 시간` 컨트롤을 제거하고, 전용 `DBSCAN (eps=800m, min_samples=5)` 설정을 적용해 서울대 캠퍼스는 하나로 묶으면서 DDP에 혜화·남산 등 타 목적지가 섞이지 않도록 개선(집↔서울대 52·54회, 집↔DDP 16·14회 순수 2개 경로).
    - `page_credits()`(`ℹ️ 출처 및 안내`)에 `이동 경로 비교`의 `DBSCAN (eps=800m, min_samples=5)` 기준 안내 반영.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `S`/`E` PNG 배지 픽셀 검증 통과, `AppTest` `page_commute` 예외 0건 및 `분석 기간`·`최소 체류 시간` 미노출 확인.

- `REQ-2026-12-13-137` (2026-12-13 KST):
  - 요청: `이동 경로 비교`에서 같은 도로(신림선)가 여러 경로로 쪼개지고 서로 다른 우회 경로(서울대입구 vs 낙성대 후문)가 하나로 섞이는 경로 클러스터링 문제를 근본적으로 개선.
  - 반영:
    - `app.py` `route_labels()`를 기존 등간격 인덱스 대응 RMS + Average-Linkage 방식에서 **양 끝 8% 트리밍 + 대칭 P75 점-선분 수직 거리(Point-to-Polyline Cross-Track Distance) + Complete-Linkage 계층 군집** 방식으로 교체(`_point_to_polyline_distances()` 추가).
    - `page_credits()`(`ℹ️ 출처 및 안내`)의 `경로 구분` 설명을 변경된 알고리즘에 맞게 업데이트.
    - `test_finn.py` `test_commute`를 개선된 경로 분리 결과에 맞게 갱신.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건 및 `메세나폴리스 3동 → 서울대학교` 3개 순수 경로(`경로 1` 27회 신림선, `경로 2` 18회 서울대입구, `경로 3` 7회 낙성대 후문) 분리 확인.

- `REQ-2026-12-13-138` (2026-12-13 KST):
  - 요청: 경로 클러스터링이 자동으로 깔끔하게 동작하므로 `이동 경로 비교`의 `같은 경로로 묶을 거리 (m)` 슬라이더 제거.
  - 반영: `app.py` `show_trips()`에서 슬라이더를 제거하고 `threshold = 500` 고정, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건 및 슬라이더 0개 확인.

- `REQ-2026-12-13-139` (2026-12-13 KST):
  - 요청: `이동 경로 비교`의 `다른 경로를 탔다면?`을 표 형태로 바꾸고, 지도 아래 영역(`다른 경로를 탔다면?`, 추천 출발 시각, 날씨 비교 등)은 full-width로 넓게 배치.
  - 반영:
    - `app.py` `compare_alternative()`를 2개 selectbox + 단일 metric 방식에서 5회 이상 이동한 모든 경로 조합(느린 경로 → 빠른 경로)을 한눈에 비교하는 full-width `st.dataframe` 표(`기존 경로`, `대체 경로`, `비교 횟수`, `총 예상 시간 차이`, `1회당 차이 (중간 50%)`, `30일 환산`, `1년 환산`, `비교 기준`)로 개편.
    - `show_trips()`에서 상단 2열에는 경로 요약 표·요약 지표(좌)와 지도(우)만 남기고, `compare_alternative`, `departure_plan`, `weather_panel`을 2열 바깥 full-width 영역으로 이동.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건 및 비교 표 3행 렌더링 확인.

- `REQ-2026-12-13-140` (2026-12-13 KST):
  - 요청: `이동 경로 비교`에서 `20분 미만의 경유지를 포함해 이동 연결` 체크박스를 제거하고, 표와 중복되는 아래 큰 지표(`이동 횟수`, `중앙값`, `최단 ~ 최장`)와 `비교할 경로` 드롭다운을 깔끔하게 통합 정리.
  - 반영:
    - `app.py` `_render_visited_places_body()`에서 20분 미만 경유지 연결을 항상 켜짐(`merge = True`)으로 고정하고 체크박스 제거(설명은 `ℹ️ 출처 및 안내`로 이동).
    - `show_trips()` 표에서 `P90 (분)` 대신 `최단 ~ 최장(분)` 열을 넣어 표 하나로 경로별 핵심 통계를 완결하고, 아래 중복 `st.metric` 3개와 `비교할 경로` 드롭다운 제거(경로 선택 시에만 `전체 경로 보기` 버튼 노출).
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건 및 표 열(`색`, `경로`, `횟수`, `중앙값(분)`, `최단 ~ 최장(분)`, `표준편차(분)`, `가까이 지난 역`)·중복 지표 제거 확인.

- `REQ-2026-12-13-141` (2026-12-13 KST):
  - 요청: `다른 경로를 탔다면?`을 표 대신 바로 클릭 선택(`segmented_control`) + 큰 글자 지표(`예상 절약 시간`, `30일 환산`, `1년 환산`) 스타일로 바꾸고 `비교 기준` 문구를 제거하며, `가까이 지난 역` 열과 번들된 지하철역 좌표 데이터(`stations.json`)도 완전히 제거.
  - 반영:
    - `app.py` `compare_alternative()`를 2열 `st.segmented_control` + 3열 큰 `st.metric`(`예상 절약 시간`, `30일 환산`, `1년 환산`) + 중간 50% 차이 문구로 개편(`비교 기준` 제거).
    - `app.py`에서 `station_hints()`와 `가까이 지난 역` 열/캡션 제거, `resources.py`에서 번들 `stations.json` 제거, `test_finn.py`에서 `station_hints` 검증 제거.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`)·Cell 19(`resources.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건 및 `stations.json` 미포함·`30일 환산`/`1년 환산` 지표 확인.

- `REQ-2026-12-13-142` (2026-12-13 KST):
  - 요청: 특정 경로가 선택되지 않았을 때 `선택한 구간(52회)에서 총 50.8시간을 보냈어요.` 문구가 어색하므로 자연스럽게 수정.
  - 반영: `app.py` `show_trips()`에서 전체 보기일 때는 `{출발지} → {도착지} 전체 이동({n}회)에서 총 {h}시간을 보냈어요.`, 특정 경로 선택 시에는 `{경로명}({n}회)에서 총 {h}시간을 보냈어요.`로 표시, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건.

- `REQ-2026-12-13-143` (2026-12-13 KST):
  - 요청: `방문 장소`의 `생활권별` 명칭을 `동네별`로 바꾸고 기본 클러스터링 기준과 `직접 설정` 기본값을 모두 `800m`, 최소 `15`개로 변경.
  - 반영: `app.py`에서 `생활권별` → `동네별 (800, 15)`, `_get_cluster_settings()`·`open_demo`·`직접 설정` 기본값을 모두 `800m`, `15`개로 통일, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_visited_places` 예외 0건 및 기본값(`800m`, `15`개) 확인.

- `REQ-2026-12-13-144` (2026-12-13 KST):
  - 요청: `지도와 타임라인` 페이지에서 상단(타임라인·지도)과 하단(`이동 흐름`·`영역 검색 결과`)의 좌우 열 경계선이 화면 너비에 관계없이 계속 일치하도록 정렬.
  - 반영:
    - `resources.py`(`RESOURCES["style.css"]`)의 `.replay-shell`을 고정 픽셀(`minmax(270px, 350px)`)에서 `64px minmax(220px, calc((100% - 16px) / 3 - 74px)) 1fr` + `.replay-map-pane` `margin-left: 6px`로 변경해 상단 좌·우 비율과 간격(`16px`)을 Streamlit `st.columns([1, 2], gap="medium")`과 픽셀 단위로 일치시킴.
    - `app.py` `page_map_timeline()`의 하단 2열을 `st.columns([1, 2], gap="medium")`으로 변경.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`)·Cell 19(`resources.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_map_timeline` 예외 0건 및 `style.css` 새 grid 규칙 확인.

### 샘플 이동수단과 XGBoost 예측 비교
- 현재 내장 91일 샘플 하나를 사용한다. 도구의 원래 이동 계획을 재생성하고, 동일한 일별 포인트 순서로 현재 GPX의 시각과 맞춰 샘플 이동수단 자료를 추가했다. 샘플 설정과 GPS만 사용한 AI 예측을 타임라인에서 전환할 수 있다.
- 원본 샘플은 3개 이상의 연속 위치 변화량을 갖는 1분 창이 없었다. 보간 후 2호선에서는 기차 2,399창과 지하철 3창, 서울 버스에서는 자전거 1,089창과 기차 680창을 확인했다. 3분 미만 구간을 앞 구간에 붙이는 기존 후처리가 짧은 지하철·버스 예측을 추가로 가렸다.
- 샘플 설정에서 지하철 208구간, 버스 104구간을 확인했다. 기차 6구간은 서울↔대전 왕복에만 있다. 보고서는 건드리지 않았다.

### 내장 샘플 GPS만 조정
- 사용자 요청에 따라 샘플 이동수단 선택을 되돌렸다. 기존 XGBoost와 후처리를 유지하고, 이동 중 GPS 간격을 주로 15초로 좁히면서 도로·선로 위 구간 안에서 속도 변화와 좌표 오차를 조정했다. 체류 표본과 날짜 범위는 유지했다.
- 이 샘플은 기존 분류기 동작을 보여 주는 합성 시연용 자료다. 분류기 성능을 평가할 때는 샘플 결과를 별도 검증 데이터의 결과로 사용하지 않는다.

- `REQ-2026-12-13-145` (2026-12-13 KST):
  - 요청: `assets/`에 새로 추가된 8개 아이콘(`walk`, `run`, `bike`, `bus`, `car`, `metro`, `train`, `place`)을 앱에 반영.
  - 반영:
    - 8개 2048×2048 원본 아이콘의 외부 흰 배경을 투명화·여백 정렬 후 64×64 RGBA `assets/icon_{walk,run,bike,bus,car,subway,train,stop}.png`로 변환해 저장하고 `resources.py`(`RESOURCES`)에 모두 번들.
    - `app.py` `MODE_ICON_FILES`에서 `run`→`icon_run.png`, `car`→`icon_car.png`, `train`→`icon_train.png` 등 7개 이동수단 각각에 전용 아이콘 연결.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`)·Cell 19(`resources.py`) 동기화.
  - 검증: 8개 아이콘 `icon_data_uri()` 64×64 RGBA 투명 배경·내용 픽셀 검증, `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_map_timeline` 예외 0건.

- `REQ-2026-12-13-146` (2026-12-13 KST):
  - 요청: 각 이동수단별 엑센트 컬러를 새 아이콘의 단일 색상에 맞춰 통일(및 직전 `resources.py` 편집 시 누락된 `neutrino.json`/`olms.js` 등 후속 키 복구).
  - 반영:
    - `resources.py`를 `3d87473` 기준으로 복구한 뒤 `RESOURCES = { ... }` 내부의 `icon_*.png` 8개만 교체·추가해 `finn.zip`, `neutrino.json`, `olms.js` 등 모든 리소스 키 보존 확인.
    - `app.py` `MODE_COLORS`를 각 새 아이콘에서 추출한 실제 색상으로 업데이트: `Walking=#5aae6f`, `Running=#a3e34e`, `Cycling=#4dcee3`, `Car=#ed4e4c`, `Bus=#35d13e`, `Subway=#00b2ff`, `Train=#ffc346`.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`)·Cell 19(`resources.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_map_timeline`·`page_commute` 예외 0건.

- `REQ-2026-12-13-147` (2026-12-13 KST):
  - 요청: 타임라인에서 새로 그린 아이콘들이 보이지 않고 기존 이모지/구 아이콘이 나오는 문제 수정.
  - 원인 및 반영:
    - `app.py` `MODE_ICON_FILES` 키가 소문자(`"walk"`, `"bike"` 등)로 되어 있어 대문자 `leg.mode`(`"Walking"`, `"Cycling"`, `"Subway"` 등)와 매칭되지 않아 이모지로 fallback되던 버그 수정(대문자 7개 + 소문자 별칭 모두 매핑).
    - `resources.py` 핫 리로드 가드에 새 아이콘 키(`icon_run.png`, `icon_car.png`, `icon_train.png`)를 추가하고, `icon_data_uri()`가 SHA-1 지문 기반으로 캐시되도록 변경해 구 아이콘 캐시가 남지 않도록 수정.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `MODE_COLORS` 7개 모드 전부 `mode_icon_url(mode)`가 64×64 RGBA PNG data URI 반환 확인, `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_map_timeline` 예외 0건.

- `REQ-2026-12-13-148` (2026-12-13 KST):
  - 요청: 색상이 겹치던 `walk`, `bike`, `bus` 새 아이콘과 엑센트 색상을 반영.
  - 반영:
    - `assets/walk.png`, `bike.png`, `bus.png`를 64×64 투명 RGBA `assets/icon_{walk,bike,bus}.png`로 재변환하고 `resources.py` 해당 3개 키 갱신.
    - `app.py` `MODE_COLORS` 업데이트: `Walking=#3c4e68`, `Cycling=#8631bb`, `Bus=#22511a`.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`)·Cell 19(`resources.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_map_timeline` 예외 0건.

- `REQ-2026-12-13-149` (2026-12-13 KST):
  - 요청: `이동 흐름`의 이모지를 새로 그린 커스텀 아이콘으로 교체, `메세나폴리스 3동 → 서울대학교`에서 낙성대 경로 1건이 청록색(`경로 2`)으로 잘못 묶인 문제 수정, 그리고 홈 화면의 분석 시작 버튼을 탭에 맞게 `3개월 샘플 기록으로 분석하기` / `내가 올린 기록으로 분석하기`(실제 업로드 기록 분석으로 이동)로 분리.
  - 반영:
    - `app.py` `render_motion()`에서 차트 범례·표의 이모지를 제거하고 표 맨 앞에 커스텀 아이콘 `ImageColumn` 추가.
    - `route_labels()`에 1-pass 중앙값 거리 기반 클러스터 재할당(Medoid refinement) 단계를 추가해 경계 경로(낙성대 1건)를 정확한 경로로 보정(`27 / 18 / 7` 100% 순도).
    - `page_home()`과 `main()`에서 `샘플 기록 사용` 탭에서는 `3개월 샘플 기록으로 분석하기`, `내 위치 기록 올리기` 탭에서는 `내가 올린 기록으로 분석하기`(업로드 완료 시 활성화되어 업로드 기록 그대로 `생활 패턴` 분석으로 이동)로 동작하도록 수정.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_home`·`page_map_timeline`·`page_commute` 예외 0건 및 `[27, 18, 7]` 순수 분리 확인.

- `REQ-2026-12-13-150` (2026-12-13 KST):
  - 요청: 홈 화면의 `통학 경로 비교와 생활 패턴을 바로 체험해 보세요.` 문구 제거.
  - 반영: `app.py` `page_home()` 캡션에서 해당 문구 삭제, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과).

- `REQ-2026-12-13-151` (2026-12-13 KST):
  - 요청: `요일과 시간대별 생활 패턴`을 `생활 패턴 비교`로 개편해 동네별 DBSCAN 클러스터 중 사용자가 원하는 개수만큼 의미 있는 장소(예: 집, 학교 등)를 자유롭게 선택하고, 나머지는 `기타`로 묶어 각 시간대별 평균 생활 패턴을 한눈에 볼 수 있게 개선.
  - 반영:
    - `app.py` `weekly_heatmap()`을 `생활 패턴 비교`로 개편: `st.multiselect`로 동네별 DBSCAN 클러스터 중 임의 개수(0~N개) 선택, 나머지는 `기타`·이동은 `이동`으로 분류.
    - 요일×시간대 대표 장소/활동 히트맵(색상=대표 구분, 투명도=비중, 툴팁=전체 구성) + `전체 / 평일 / 주말` 전환 가능한 0~23시 평균 비율 누적 막대 그래프 추가.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_budget` 예외 0건(기본 선택·1개·0개 선택 모두 정상 동작 확인).

- `REQ-2026-12-13-152` (2026-12-13 KST):
  - 요청: `이동 경로 비교` 표에 `평균(분)`을 추가하고 `최단(분)`·`최장(분)`을 분리해 표시하며, 요약 문구를 `평균적으로 제일 빨리 가는 경로는 경로 A(몇 분)이에요.`로 간결하게 변경.
  - 반영: `app.py` `route_stats()`에 `평균(분)`, `최단(분)`, `최장(분)` 추가, `show_trips()` 표 열 구성 및 평균 기준 요약 문구 변경, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건 및 표 열 확인.

- `REQ-2026-12-13-153` (2026-12-13 KST):
  - 요청: `시간 분석`에서 날짜×장소 거대 매트릭스 표와 `하루 평균 시간` 표 삭제.
  - 반영: `app.py` `show_budget()`에서 해당 캡션 및 표 2개 삭제, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_budget` 예외 0건.

- `REQ-2026-12-13-154` (2026-12-13 KST):
  - 요청: `다른 경로를 탔다면?`에서 `대체 경로`를 `비교 경로`로 바꾸고 `기존 경로`·`비교 경로` 모두 숫자 순서(`경로 1`, `경로 2`, `경로 3`, …)로 정렬.
  - 반영: `app.py` `compare_alternative()` 옵션 숫자순 정렬 및 `비교 경로` 라벨 적용, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건.

- `REQ-2026-12-13-155` (2026-12-13 KST):
  - 요청: `다른 경로를 탔다면?`에서 `21회 예상 절약 시간` 대신 `1회당 평균 절약/추가 시간`을 표시하고, `도착 목표`를 `다른 경로를 탔다면?`과 동일한 제목 스타일로 맞추며, `추천 출발 시각`을 강의 교안(`EC_chapter11.html`)의 `scikit-learn` `Ridge` 회귀로 시간대·출퇴근 혼잡도·요일을 반영해 예측하도록 고도화.
  - 반영:
    - `app.py` `compare_alternative()`에서 첫 번째 지표를 `1회당 평균 {절약/추가} 시간`(`{per_trip:.1f}분`)으로 교체(`30일 환산`, `1년 환산` 유지).
    - `departure_plan()`에 `st.subheader("도착 목표")`와 카드 컨테이너를 적용하고, `sklearn.linear_model.Ridge(alpha=1.0)`에 `sin/cos(시간)`, 출퇴근 혼잡 시간대, 주말 여부 특성을 학습해 목표 시각별 예상 소요 시간과 잔차 분위수 여유분을 반영한 추천 출발 시각 계산.
    - `page_credits()`에 `Ridge 회귀 (scikit-learn)` 설명 추가, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_commute` 예외 0건 및 새 지표(`1회당 평균 절약 시간`, `추천 출발 시각`, `예상 소요 시간`) 확인.

- `REQ-2026-12-13-156` (2026-12-13 KST):
  - 요청: `다른 경로를 탔다면?`에서 불필요한 `한 번당 차이의 중간 50%는 ...분이에요. 양수는 절약한 시간이에요.` 문장 삭제.
  - 반영: `app.py` `compare_alternative()`에서 해당 문장 제거, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과).

- `REQ-2026-12-13-157` (2026-12-13 KST):
  - 요청: `이동 경로 비교`의 상위 3개 경로 색상을 첨부한 신호등 색상(빨·초·노)으로 적용.
  - 반영: `app.py` `ROUTE_PALETTE` 앞 3색을 첨부 이미지에서 추출한 정확한 RGB(`#ff5c5f`, `#35c759`, `#fbc800`)로 교체(4개 이상 경로는 기존 보조 색 유지), 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과).

- `REQ-2026-12-13-158` (2026-12-13 KST):
  - 요청: `시간 분석`에서 `분석 기간`·`최소 체류 시간` 컨트롤 제거, 처음 로딩 시 주요 장소가 비어 있으면 차트를 그리지 않고 대기, 선택 목록을 방문 횟수 많은 클러스터순으로 정렬, 히트맵 y축 높이를 크게 늘려 `월~일` 모든 요일이 명확히 구분되게 개선.
  - 반영:
    - `app.py` `page_visited_places()`에 `section == "시간 사용 분석"` 분기를 추가해 `분석 기간`·`최소 체류 시간` 컨트롤을 제거하고 기존 설정을 그대로 사용.
    - `weekly_heatmap()`의 `st.multiselect` 기본값을 빈 리스트(`[]`)로 두고 미선택 시 안내 문구만 표시, 클러스터 옵션을 방문 횟수 내림차순으로 정렬, 히트맵 높이를 `360px`로 늘리고 `paddingInner=0.14`·`labelOverlap=False`로 7개 요일 모두 선명하게 표시.
    - `Day_Replay_보고서_초안.ipynb` 및 `유종혁_202691750_Day_Replay.ipynb` Cell 17(`app.py`) 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_budget` 예외 0건(빈 초기 상태 및 2개 장소 선택 상태 모두 확인).

- `REQ-2026-12-13-159` (2026-12-13 KST):
  - 요청: 웹사이트 상단 제목(`head title` 및 페이지 타이틀)에 있는 이모지 제거.
  - 반영: `app.py`에서 `st.title("🗺️ Day Replay")` → `st.title("Day Replay")`, `st.title("ℹ️ 출처 및 안내")` → `st.title("출처 및 안내")`, `st.set_page_config`의 `page_icon="🗺️"` 제거, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과).

- `REQ-2026-12-13-160` (2026-12-13 KST):
  - 요청: `시간 분석`에서 첫 번째 주요 장소를 선택했을 때 차트가 즉시 뜨지 않는 상태 동기화 버그 수정.
  - 반영: `app.py` `weekly_heatmap()`에서 옵션 목록 해시 기반 위젯 키 + `st.pills(..., selection_mode="multi")` 원클릭 선택(12개 초과 시 `st.multiselect`)으로 교체해 카카오 장소명 갱신·프래그먼트 전환 시에도 첫 클릭부터 즉시 차트가 그려지도록 수정, 보고서 노트북 2종 Cell 17 동기화.
  - 검증: `py_compile`, `unittest -v test_timeline.py test_finn.py` (21/21 통과), `AppTest` `page_budget` 예외 0건.

### REQ-2026-12-13-161
- **요청:** 홈 화면 상단 상태 배너에서 `현재 기록` 다음 구분자를 가운데점(`·`) 대신 콜론(`:`)으로 바꾸고, `샘플`을 `샘플 데이터`로 표시 (`현재 기록: 샘플 데이터 · 3개월 샘플 기록 (9~11월) · 91일 · 위치 기록 66,217개`).
- **변경:** `app.py`의 `active_dataset_label()`에서 샘플 접두사를 `"샘플 데이터 · "`로 변경하고, `page_home()`의 `st.success(...)` 문구를 `현재 기록: **{active_dataset_label()}** · ...`로 수정.
- **검증:** `py_compile app.py`, `unittest -v test_timeline.py test_finn.py` 21/21 통과, 보고서 노트북 동기화 완료.

### REQ-2026-12-13-162
- **요청:** 이동 경로 비교의 `평균적으로 제일 빨리 가는 경로는 **경로 2(52.1분)**이에요.` 문구에서 `**`가 그대로 노출되는 문제 수정(강조 표시 제거).
- **변경:** `app.py` 764행에서 `**` 강조 기호를 제거하여 `평균적으로 제일 빨리 가는 경로는 {fastest['경로']}({fastest['평균(분)']:.1f}분)이에요.`로 수정(CommonMark 규칙상 닫는 `**` 앞이 문장부호 `)`이고 뒤가 공백 없는 한글 조사 `이`일 때 닫는 강조로 인식되지 않는 문제 해결).
- **검증:** `py_compile app.py`, `unittest -v test_timeline.py test_finn.py` 21/21 통과, 보고서 노트북 동기화 완료.

### REQ-2026-12-13-163
- **요청:** 이동 경로 비교 페이지에서 `비가 온 날은 더 오래 걸렸을까?` 아래의 출발 시각 막대그래프와 개별 이동 표를 제거하고, 강수량 비교 결과 문구(`일별 소요 시간 중앙값 · ...`)를 해요체로 자연스럽게 다듬고 간단한 시각적 비교 자료 추가.
- **변경:** `app.py`의 `show_commute()`에서 출발 시각 막대그래프와 개별 이동 표를 제거. `weather_panel()`에서 비 온 날과 비 안 온 날의 소요 시간 차이를 해요체 문장으로 안내하고, 3열 지표 카드(`비 온 날`, `비 안 온 날`, `소요 시간 차이`)와 Altair 가로 막대그래프를 추가.
- **검증:** `py_compile app.py`, `unittest -v test_timeline.py test_finn.py` 21/21 통과, 보고서 노트북 동기화 완료.

### REQ-2026-12-13-164
- **요청:** 타임라인 상단 바에서 `최신일` 버튼과 `⚙️` 설정 팝오버를 제거하고, `최소 체류 시간 (분)` 슬라이더를 상단 바에 바로 노출.
- **변경:** `app.py`의 `page_timeline()` 상단 헤더를 3열(`top_title, top_cal, top_stop`)로 재구성하여 `최신일` 버튼과 `⚙️` 팝오버를 제거하고 `최소 체류 시간 (분)` 슬라이더를 우측 열에 직접 배치.
- **검증:** `py_compile app.py`, `unittest -v test_timeline.py test_finn.py` 21/21 통과, 보고서 노트북 동기화 완료.

### REQ-2026-12-13-165
- **요청:** 타임라인 페이지의 `타임라인` 제목을 상단 테두리 박스 밖으로 빼고 `생활 패턴`, `방문 장소`와 동일한 큰 제목(`st.title`)으로 변경.
- **변경:** `app.py`의 `page_timeline()`에서 `st.title("타임라인")`을 테두리 컨테이너 위에 배치하고, 박스 내부는 날짜 선택과 `최소 체류 시간 (분)` 슬라이더 2열로 정리.
- **검증:** `py_compile app.py`, `unittest -v test_timeline.py test_finn.py` 21/21 통과, 보고서 노트북 동기화 완료.

### 샘플 DDP 표시명
- 카카오 키워드 검색에서 동대문디자인플라자 명칭을 확인했다. 공식 위치와 샘플 군집 대표 좌표 모두 주소 조회에서 서울특별시 중구 을지로 281을 반환해 내장 샘플에만 주소별 표시명을 적용했다.

### REQ-2026-12-13-166
- **요청:** 이동 경로 비교 표 아래 안내 문구에서 `표의 행을 누르면`을 실제 조작 방식에 맞게 `표의 체크박스를 누르면`으로 수정.
- **변경:** `app.py` 797행·885행의 안내 캡션을 각각 `표의 체크박스를 누르면 오른쪽 지도에서 해당 경로만 볼 수 있어요. 색점은 지도의 경로 색과 같아요.` 및 `표의 체크박스나 지도의 선을 누르면 해당 경로만 골라 볼 수 있어요. 초록(S)은 출발, 빨강(E)은 도착이에요.`로 수정.
- **검증:** `py_compile app.py`, `unittest -v test_timeline.py test_finn.py` 21/21 통과, 보고서 노트북 동기화 완료.

### REQ-2026-12-13-167
- **요청:** 이동 경로 비교의 총 소요 시간 캡션에 전체 조회 기간 일수(`총 N일의 조회 기간 동안`)를 함께 표시.
- **변경:** `app.py`의 `show_trips()`에서 전체 이동 기록의 조회 기간 일수(`span_days`)를 계산하고, 하단 캡션을 `{scope_label}({len(frame)}회)에서 총 {span_days}일의 조회 기간 동안 {minutes.sum()/60:.1f}시간을 보냈어요.` 형식으로 수정.
- **검증:** `py_compile app.py`, `unittest -v test_timeline.py test_finn.py` 21/21 통과, 보고서 노트북 동기화 완료.

### REQ-2026-12-13-168
- **요청:** `출처 및 안내` 페이지의 `분석 알고리즘 및 기술 용어 안내`를 해요체 문장으로 풀어서 내부 구조와 동작 방식이 이해되도록 수정.
- **변경:** `app.py`의 `page_credits()`에서 DBSCAN(Core/Border/Noise/Convex Hull), RMS 생활 반경, Cross-Track Distance + 계층 군집 경로 구분, XGBoost 이동수단 예측, Ridge 회귀 & P90 출발 시각 추천, Reverse Geocoding의 내부 처리 흐름을 해요체 설명으로 전면 재작성.
- **검증:** `py_compile app.py`, `unittest -v test_timeline.py test_finn.py` 21/21 통과, 보고서 노트북 동기화 완료.

### REQ-2026-12-13-169
- **요청:** `출처 및 안내`의 `분석 알고리즘 및 기술 용어 안내`를 DBSCAN, Ridge 회귀, XGBoost 3가지로 압축하고, 각 알고리즘의 실제 파라미터(DBSCAN 건물별/주변 장소별/동네별/이동 경로 비교 조건, Ridge `alpha=1.0`, XGBoost 1분 구간 특성)를 친절한 해요체로 설명.
- **변경:** `app.py`의 `page_credits()`에서 RMS·경로 구분·P90 단독 항목·Reverse Geocoding을 정리하고, DBSCAN(`eps`/`min_samples` 프리셋 및 Core/Border/Noise/Convex Hull), Ridge 회귀(`alpha=1.0` 및 입력 특성), XGBoost(1분 구간 특성 추출 및 분류) 3개 항목으로 재구성.
- **검증:** `py_compile app.py`, `unittest -v test_timeline.py test_finn.py` 21/21 통과, 보고서 노트북 동기화 완료.
