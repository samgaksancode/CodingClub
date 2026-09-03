# 코딩동아리 작품 포털

학생들이 만든 프로그램(웹 게임·시뮬레이터, 파이썬 게임)을 한 페이지에서 모아 실행할 수 있는 포털입니다.

공개 주소: **https://samgaksancode.github.io/CodingClub/**

## 구조

| 경로 | 내용 |
| :--- | :--- |
| `index.html` | 포털 메인 (카드 목록 · 필터 · 검색) |
| `view.html` | 웹/WASM 프로그램 실행 화면 (`view.html?app=<slug>`) |
| `code.html` | 파이썬 소스 보기 + 다운로드 (`code.html?file=<slug>`) |
| `data/programs.js` | 프로그램 목록 데이터 — **새 작품은 여기에 추가** |
| `assets/` | 포털 CSS · JS |
| `web/` | 완결형 HTML 프로그램 |
| `py/` | 파이썬 원본 소스 |
| `apps/` | 파이썬을 웹으로 빌드한 결과물(pygbag/WASM) |
| `build-src/` | pygbag 빌드용 원본(비공개, git 제외) |

## 프로그램 목록 (파일명 ↔ 제작자)

| slug | 제작자 | 제목 | 형식 |
| :--- | :--- | :--- | :--- |
| `gangchanyeong` | 강찬영 | 병맛 날라차기: 우주 끝까지! | 웹 |
| `gwonhyeonwoo` | 권현우 | ARK: Dinosaur Survival 3D | 웹 |
| `gwonhyeonwoo-fpschess` | 권현우 | 3D FPS 체스 (FPS Chess Arena) | 웹 |
| `gwonhyeonwoo-rps` | 권현우 | 가위바위보 생태계 배틀 시뮬레이션 | 웹 |
| `gwonhyeonwoo-brawl` | 권현우 | 3인칭 브롤 스타즈 3D (Brawl Stars 3D) | 웹 |
| `kimbaul` | 김바울 | 3D 섬 생존 게임: 3일간의 사투 | 웹 |
| `kimseongmin-battleground` | 김성민 | 배틀그라운드 2D | 웹 |
| `kimseongmin-blackjack` | 김성민 | 블랙잭 게임 | 웹 |
| `kimchaein` | 김채인 | Data CEO: Rhythm Data Matrix | 웹 |
| `kimhyeonjun` | 김현준 | 소방차 긴급출동 주행 시뮬레이터 Pro | 웹 |
| `shineunchan` | 신은찬 | 열차 제동 마스터 - 리얼 물리 에디션 | 웹 |
| `yunyerin` | 윤예린 | 카페인 반감기 예측 프로그램 | 웹 |
| `leejeonghoon` | 이정훈 | CYBER RHYTHM - 4Key Rhythm Game | 웹 |
| `inyonghee` | 인용희 | 반짝반짝 숲의 비밀 대전 | 웹 |
| `jeondojun` | 전도준 | PROJECT: ESCAPE - 파이썬 코딩 탈출 게임 | 웹 |
| `jeoningyu` | 전인규 | 2D Spaceflight Simulator | 웹 |
| `parkjihoon` | 박지훈 | 프런트오피스: 리드 더 리그 | 웹 |
| `team-rhythm` | 정세윤·송태하·박지훈·이정훈 | Cyber Beat Rhythm Game | 웹 |
| `chess` | 공용 | 체스 완전판 - Ultimate Chess Engine | 웹 |
| `hongseongho` | 홍성호 | 수박게임 (Watermelon Game) | 웹 |
| `songjiwoo` | 송지우 | 2D 건축 설계 시뮬레이터 | 파이썬(WASM) |
| `leeyewon-tetris` | 이예원 | 테트리스 - 1P / 2P 배틀 | 웹 |
| `leehyeonseung` | 이현승 | 외교 방탈출: Diplomatic Breach | 파이썬(WASM) |
| `leeyewon-rlcar` | 이예원 | 강화학습 자동차 시뮬레이터 | 파이썬(소스만) |

> 로마자 slug 는 임시 표기입니다. 바꾸려면 `data/programs.js` 의 `slug`·`path` 와
> `web/`·`py/`·`apps/` 안의 파일 이름을 함께 수정하세요.

## 로컬에서 미리보기

`fetch` 기반 소스 보기와 상대경로 때문에 파일을 직접 여는 대신 로컬 서버로 확인합니다.

```bash
cd 코딩동아리
python -m http.server 8000
```

브라우저에서 `http://localhost:8000` 접속.

## 새 작품 추가하기

1. 파일을 형식에 맞는 폴더에 넣습니다. (`web/새이름.html` 또는 `py/새이름.py`)
2. `data/programs.js` 배열에 항목을 하나 추가합니다.
3. commit → push 하면 포털에 자동 반영됩니다.

## 파이썬 → 웹(WASM) 다시 빌드하기

```bash
pip install pygbag
# build-src/<slug>/main.py 를 진입점으로 준비 (한글 폰트 TTF 동봉, 메인 루프 async 처리)
python -m pygbag --build build-src/<slug>
# 산출물 build-src/<slug>/build/web/* 를 apps/<slug>/ 로 복사
```

## 저작권

각 프로그램의 저작권은 이를 제작한 학생에게 있습니다. 교육 목적의 동아리 결과물 모음입니다.
