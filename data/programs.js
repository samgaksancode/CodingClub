/**
 * 코딩동아리 포털 프로그램 목록
 * 새 프로그램을 추가하려면 이 배열에 항목을 하나 추가하세요.
 *
 *  slug    : 파일 이름(확장자 제외). URL에 쓰임
 *  student : 화면에 표시할 제작자 이름
 *  title   : 프로그램 제목
 *  type    : "web"  = HTML 프로그램 (브라우저에서 바로 실행)
 *            "wasm" = 파이썬을 웹으로 빌드한 것 (브라우저에서 실행)
 *            "py"   = 파이썬 원본만 제공 (소스 보기 + 다운로드)
 *  path    : 실행/열람 대상 경로
 *  thumb   : 카드에 표시할 썸네일 이미지 경로 (플레이 화면 캡처)
 *  standalone : true면 포털 내장 플레이어 대신 새 탭에서 바로 실행 ("다른 자리에서 실행!")
 *  tags    : 필터·검색용 태그
 *  desc    : 한 줄 소개
 */
window.PROGRAMS = [
  {
    slug: "gangchanyeong",
    thumb: "assets/thumbs/gangchanyeong_play.jpg",
    student: "강찬영",
    title: "병맛 날라차기: 우주 끝까지!",
    type: "web",
    path: "web/gangchanyeong.html",
    tags: ["게임", "액션"],
    desc: "날아차기로 우주 끝까지 날아가는 병맛 액션 게임."
  },
  {
    slug: "gwonhyeonwoo",
    thumb: "assets/thumbs/gwonhyeonwoo_play.jpg",
    student: "권현우",
    title: "ARK: Dinosaur Survival 3D",
    type: "web",
    path: "web/gwonhyeonwoo.html",
    tags: ["게임", "3D", "생존"],
    desc: "공룡이 사는 섬에서 살아남는 3D 생존 게임."
  },
  {
    slug: "gwonhyeonwoo-fpschess",
    thumb: "assets/thumbs/gwonhyeonwoo-fpschess_play.jpg",
    student: "권현우",
    title: "3D FPS 체스 (FPS Chess Arena)",
    type: "web",
    path: "web/gwonhyeonwoo-fpschess.html",
    tags: ["게임", "3D", "보드"],
    desc: "1인칭 시점으로 상대 말을 조준해 쓰러뜨리는 3D FPS 체스."
  },
  {
    slug: "gwonhyeonwoo-rps",
    thumb: "assets/thumbs/gwonhyeonwoo-rps_play.jpg",
    student: "권현우",
    title: "가위바위보 생태계 배틀 시뮬레이션",
    type: "web",
    path: "web/gwonhyeonwoo-rps.html",
    tags: ["시뮬레이터", "게임"],
    desc: "가위·바위·보 개체가 서로 잡아먹으며 번지는 생태계 배틀 시뮬레이션."
  },
  {
    slug: "gwonhyeonwoo-brawl",
    thumb: "assets/thumbs/gwonhyeonwoo-brawl_play.jpg",
    student: "권현우",
    title: "3인칭 브롤 스타즈 3D (Brawl Stars 3D)",
    type: "web",
    path: "web/gwonhyeonwoo-brawl.html",
    tags: ["게임", "3D", "슈팅"],
    desc: "3인칭 시점의 3D 대전 슈팅 게임."
  },
  {
    slug: "kimbaul",
    thumb: "assets/thumbs/kimbaul_play.jpg",
    student: "김바울",
    title: "3D 섬 생존 게임: 3일간의 사투",
    type: "web",
    path: "web/kimbaul.html",
    tags: ["게임", "3D", "생존"],
    desc: "무인도에서 3일을 버티는 3D 생존 게임."
  },
  {
    slug: "kimseongmin-battleground",
    thumb: "assets/thumbs/kimseongmin-battleground_play.jpg",
    student: "김성민",
    title: "배틀그라운드 2D - Battle Royale",
    type: "web",
    path: "web/kimseongmin-battleground.html",
    tags: ["게임", "슈팅"],
    desc: "위에서 내려다보는 2D 배틀로얄 슈팅 게임."
  },
  {
    slug: "kimseongmin-blackjack",
    thumb: "assets/thumbs/kimseongmin-blackjack_play.jpg",
    student: "김성민",
    title: "블랙잭 게임",
    type: "web",
    path: "web/kimseongmin-blackjack.html",
    tags: ["게임", "카드"],
    desc: "딜러와 겨루는 클래식 블랙잭 카드 게임."
  },
  {
    slug: "kimchaein",
    thumb: "assets/thumbs/kimchaein_play.jpg",
    student: "김채인",
    title: "Data CEO: Rhythm Data Matrix",
    type: "web",
    path: "web/kimchaein.html",
    tags: ["게임", "리듬"],
    desc: "데이터를 지휘하는 사이버 리듬 게임."
  },
  {
    slug: "kimhyeonjun",
    thumb: "assets/thumbs/kimhyeonjun_play.jpg",
    student: "김현준",
    title: "소방차 긴급출동 주행 시뮬레이터 Pro",
    type: "web",
    path: "web/kimhyeonjun.html",
    tags: ["시뮬레이터", "운전"],
    desc: "119 소방차를 몰고 현장까지 달려가는 주행 시뮬레이터."
  },
  {
    slug: "shineunchan",
    thumb: "assets/thumbs/shineunchan_play.jpg",
    student: "신은찬",
    title: "열차 제동 마스터 - 리얼 물리 에디션",
    type: "web",
    path: "web/shineunchan.html",
    tags: ["시뮬레이터", "물리"],
    desc: "실제 물리를 반영한 열차 제동 훈련 시뮬레이터."
  },
  {
    slug: "yunyerin",
    thumb: "assets/thumbs/yunyerin_play.jpg",
    student: "윤예린",
    title: "체중 및 음료 맞춤형 카페인 반감기 예측 프로그램",
    type: "web",
    path: "web/yunyerin.html",
    tags: ["유틸리티", "그래프"],
    desc: "체중과 음료를 입력하면 체내 카페인 농도 변화를 그래프로 예측."
  },
  {
    slug: "leejeonghoon",
    thumb: "assets/thumbs/leejeonghoon_play.jpg",
    student: "이정훈",
    title: "CYBER RHYTHM - 4Key Rhythm Game",
    type: "web",
    path: "web/leejeonghoon.html",
    tags: ["게임", "리듬"],
    desc: "4키로 즐기는 사이버풍 리듬 게임."
  },
  {
    slug: "inyonghee",
    thumb: "assets/thumbs/inyonghee_play.jpg",
    student: "인용희",
    title: "반짝반짝 숲의 비밀 대전 (Shining Forest Fighter)",
    type: "web",
    path: "web/inyonghee.html",
    tags: ["게임", "대전"],
    desc: "숲을 배경으로 한 2인 대전 액션 게임."
  },
  {
    slug: "jeondojun",
    thumb: "assets/thumbs/jeondojun_play.jpg",
    student: "전도준",
    title: "PROJECT: ESCAPE - 파이썬 코딩 탈출 게임",
    type: "web",
    path: "web/jeondojun.html",
    tags: ["게임", "교육", "방탈출"],
    desc: "파이썬 코드를 풀어 방을 탈출하는 학습형 게임."
  },
  {
    slug: "jeoningyu",
    thumb: "assets/thumbs/jeoningyu_play.jpg",
    student: "전인규",
    title: "2D Spaceflight Simulator",
    type: "web",
    path: "web/jeoningyu.html",
    tags: ["시뮬레이터", "우주"],
    desc: "로켓을 발사하고 궤도에 올리는 2D 우주 비행 시뮬레이터."
  },
  {
    slug: "parkjihoon",
    thumb: "assets/thumbs/parkjihoon_play.jpg",
    student: "박지훈",
    title: "프런트오피스: 리드 더 리그",
    type: "web",
    path: "web/parkjihoon.html",
    tags: ["시뮬레이터", "경영", "야구"],
    desc: "세이버메트릭스·FA·마케팅으로 프로야구단을 운영하는 단장 경영 시뮬레이션."
  },
  {
    slug: "team-rhythm",
    thumb: "assets/thumbs/team-rhythm_play.jpg",
    student: "정세윤·송태하·박지훈·이정훈",
    title: "Cyber Beat Rhythm Game",
    type: "web",
    path: "web/team-rhythm.html",
    tags: ["게임", "리듬", "팀 프로젝트"],
    desc: "4인 팀이 함께 만든 사이버 비트 리듬 게임."
  },
  {
    slug: "chess",
    thumb: "assets/thumbs/chess_play.jpg",
    student: "공용",
    title: "체스 완전판 - Ultimate Chess Engine",
    type: "web",
    path: "web/chess.html",
    tags: ["게임", "보드"],
    desc: "AI 상대와 둘 수 있는 완전판 체스."
  },
  {
    slug: "hongseongho",
    thumb: "assets/thumbs/hongseongho_play.jpg",
    student: "홍성호",
    title: "수박게임 (Watermelon Game)",
    type: "web",
    path: "web/hongseongho.html",
    tags: ["게임", "물리", "퍼즐"],
    desc: "같은 과일을 합쳐 수박을 만드는 물리 퍼즐 게임."
  },
  {
    slug: "songjiwoo",
    thumb: "assets/thumbs/songjiwoo_menu.jpg",
    student: "송지우",
    title: "2D 건축 설계 시뮬레이터",
    type: "wasm",
    path: "apps/songjiwoo/index.html",
    standalone: true,
    tags: ["시뮬레이터", "파이썬", "건축"],
    desc: "벽과 방을 배치해 도면을 그리는 2D 건축 설계 도구. (pygame)"
  },
  {
    slug: "leeyewon-tetris",
    thumb: "assets/thumbs/leeyewon-tetris_play.jpg",
    student: "이예원",
    title: "테트리스 - 1P / 2P 배틀",
    type: "web",
    path: "web/leeyewon-tetris.html",
    tags: ["게임", "퍼즐"],
    desc: "1인·2인 배틀을 지원하는 클래식 테트리스. (파이썬 원작을 웹으로 이식)"
  },
  {
    slug: "leehyeonseung",
    thumb: "assets/thumbs/leehyeonseung_play.jpg",
    student: "이현승",
    title: "외교 방탈출: Diplomatic Breach",
    type: "web",
    path: "web/leehyeonseung.html",
    tags: ["게임", "방탈출"],
    desc: "대사관을 무대로 한 잠입·방탈출 어드벤처. (파이썬 원작을 웹으로 이식)"
  }
];
