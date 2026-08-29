
import pygame
import json
import os


# ============================================================
# 초기 설정
# ============================================================

pygame.init()

WIDTH = 1200
HEIGHT = 750

screen = pygame.display.set_mode(
    (WIDTH, HEIGHT)
)

pygame.display.set_caption(
    "2D 건축 설계 시뮬레이터"
)

clock = pygame.time.Clock()


# ============================================================
# 색상
# ============================================================

WHITE = (248, 248, 248)

GRID_COLOR = (220, 220, 220)

DARK_1 = (40, 40, 40)
DARK_2 = (50, 50, 50)
DARK_3 = (60, 60, 60)
DARK_4 = (70, 70, 70)
DARK_5 = (80, 80, 80)
DARK_6 = (90, 90, 90)

BLACK = (20, 20, 20)

PREVIEW_COLOR = (130, 130, 130)


# ============================================================
# 건축 영역
# ============================================================

BUILD_X = 300
BUILD_Y = 50

BUILD_WIDTH = 850
BUILD_HEIGHT = 650

GROUND_Y = BUILD_Y + BUILD_HEIGHT - 30


# ============================================================
# 격자
# ============================================================

GRID_SIZE = 25


# ============================================================
# 블록 종류
# ============================================================

BLOCK_TYPES = {

    1: {
        "name": "작은 블록",
        "width": 50,
        "height": 50,
        "color": DARK_1
    },

    2: {
        "name": "가로 벽",
        "width": 100,
        "height": 50,
        "color": DARK_2
    },

    3: {
        "name": "세로 벽",
        "width": 50,
        "height": 100,
        "color": DARK_3
    },

    4: {
        "name": "바닥",
        "width": 150,
        "height": 25,
        "color": DARK_4
    },

    5: {
        "name": "긴 벽",
        "width": 200,
        "height": 50,
        "color": DARK_5
    },

    6: {
        "name": "높은 기둥",
        "width": 50,
        "height": 150,
        "color": DARK_6
    }
}


# ============================================================
# 블록 클래스
# ============================================================

class Block:

    def __init__(
        self,
        block_type,
        x,
        y
    ):

        self.block_type = block_type

        data = BLOCK_TYPES[
            block_type
        ]

        self.width = data["width"]

        self.height = data["height"]

        self.color = data["color"]

        self.x = x

        self.y = y

        self.rotation = 0

        self.dragging = False

        self.offset_x = 0

        self.offset_y = 0


    # --------------------------------------------------------
    # 사각형 가져오기
    # --------------------------------------------------------

    def get_rect(self):

        return pygame.Rect(
            int(self.x),
            int(self.y),
            int(self.width),
            int(self.height)
        )


    # --------------------------------------------------------
    # 회전
    # --------------------------------------------------------

    def rotate(self):

        old_width = self.width

        self.width = self.height

        self.height = old_width

        self.rotation += 90

        if self.rotation >= 360:

            self.rotation = 0


    # --------------------------------------------------------
    # 그리기
    # --------------------------------------------------------

    def draw(self):

        rect = self.get_rect()

        pygame.draw.rect(
            screen,
            self.color,
            rect
        )

        pygame.draw.rect(
            screen,
            BLACK,
            rect,
            2
        )


        # 블록 번호 표시

        font = pygame.font.SysFont(
            "arial",
            18
        )

        text = font.render(
            str(self.block_type),
            True,
            WHITE
        )

        text_rect = text.get_rect(
            center=rect.center
        )

        screen.blit(
            text,
            text_rect
        )


# ============================================================
# 블록 목록
# ============================================================

blocks = []


# ============================================================
# 현재 드래그 블록
# ============================================================

dragged_block = None


# ============================================================
# 폰트
# ============================================================

font_title = pygame.font.SysFont(
    "arial",
    28,
    bold=True
)

font = pygame.font.SysFont(
    "arial",
    18
)

font_small = pygame.font.SysFont(
    "arial",
    15
)


# ============================================================
# UI
# ============================================================

def draw_ui():

    # 제목

    title = font_title.render(
        "2D ARCHITECTURE SIMULATOR",
        True,
        BLACK
    )

    screen.blit(
        title,
        (30, 25)
    )


    # 안내

    instructions = [

        "1~6 : 블록 생성",

        "마우스 왼쪽 드래그 : 블록 이동",

        "R : 블록 회전",

        "우클릭 : 블록 삭제",

        "F5 : 저장",

        "F9 : 불러오기"

    ]


    y = 100

    for text in instructions:

        surface = font.render(
            text,
            True,
            BLACK
        )

        screen.blit(
            surface,
            (30, y)
        )

        y += 35


    # 블록 종류 표시

    y = 350

    label = font.render(
        "블록 종류",
        True,
        BLACK
    )

    screen.blit(
        label,
        (30, y)
    )

    y += 35


    for number in range(1, 7):

        data = BLOCK_TYPES[number]

        pygame.draw.rect(
            screen,
            data["color"],
            (30, y, 35, 35)
        )

        pygame.draw.rect(
            screen,
            BLACK,
            (30, y, 35, 35),
            2
        )

        text = font_small.render(
            f"{number} : {data['name']}",
            True,
            BLACK
        )

        screen.blit(
            text,
            (75, y + 8)
        )

        y += 45


# ============================================================
# 건축 영역 그리기
# ============================================================

def draw_building_area():

    # 건축 영역

    pygame.draw.rect(
        screen,
        (255, 255, 255),
        (
            BUILD_X,
            BUILD_Y,
            BUILD_WIDTH,
            BUILD_HEIGHT
        )
    )


    # 테두리

    pygame.draw.rect(
        screen,
        (150, 150, 150),
        (
            BUILD_X,
            BUILD_Y,
            BUILD_WIDTH,
            BUILD_HEIGHT
        ),
        2
    )


    # 격자

    x = BUILD_X

    while x <= BUILD_X + BUILD_WIDTH:

        pygame.draw.line(
            screen,
            GRID_COLOR,
            (x, BUILD_Y),
            (
                x,
                BUILD_Y + BUILD_HEIGHT
            )
        )

        x += GRID_SIZE


    y = BUILD_Y

    while y <= BUILD_Y + BUILD_HEIGHT:

        pygame.draw.line(
            screen,
            GRID_COLOR,
            (BUILD_X, y),
            (
                BUILD_X + BUILD_WIDTH,
                y
            )
        )

        y += GRID_SIZE


    # 바닥선

    pygame.draw.line(
        screen,
        BLACK,
        (
            BUILD_X,
            GROUND_Y
        ),
        (
            BUILD_X + BUILD_WIDTH,
            GROUND_Y
        ),
        4
    )


# ============================================================
# 그리드에 맞추기
# ============================================================

def snap(value):

    return round(
        value / GRID_SIZE
    ) * GRID_SIZE


# ============================================================
# 블록 위치 제한
# ============================================================

def keep_inside_building(
    block
):

    if block.x < BUILD_X:

        block.x = BUILD_X


    if block.y < BUILD_Y:

        block.y = BUILD_Y


    if (
        block.x + block.width
        > BUILD_X + BUILD_WIDTH
    ):

        block.x = (
            BUILD_X
            + BUILD_WIDTH
            - block.width
        )


    if (
        block.y + block.height
        > GROUND_Y
    ):

        block.y = (
            GROUND_Y
            - block.height
        )


# ============================================================
# 다른 블록 위에 놓기
# ============================================================

def find_stack_position(
    block
):

    # 먼저 바닥에 놓을 수 있는 위치

    target_y = (
        GROUND_Y
        - block.height
    )


    # 블록과 겹치는 다른 블록 찾기

    for other in blocks:

        if other == block:

            continue

        # 가로 범위가 겹치는지

        if (
            block.x + block.width
            > other.x
            and
            block.x
            < other.x + other.width
        ):

            # 블록 위에 놓을 수 있는지

            possible_y = (
                other.y
                - block.height
            )

            # 가장 높은 위치 선택

            if possible_y < target_y:

                target_y = possible_y


    return target_y


# ============================================================
# 블록 생성
# ============================================================

def create_block(
    block_type
):

    data = BLOCK_TYPES[
        block_type
    ]

    x = (
        BUILD_X
        + BUILD_WIDTH // 2
        - data["width"] // 2
    )

    y = (
        GROUND_Y
        - data["height"]
    )

    block = Block(
        block_type,
        x,
        y
    )

    blocks.append(
        block
    )

    return block


# ============================================================
# 마우스가 블록 위에 있는지
# ============================================================

def get_block_at(
    mouse_pos
):

    # 뒤쪽 블록부터 검사

    for block in reversed(
        blocks
    ):

        if block.get_rect().collidepoint(
            mouse_pos
        ):

            return block

    return None


# ============================================================
# 저장
# ============================================================

SAVE_FILE = "building_save.json"


def save_building():

    data = []

    for block in blocks:

        data.append({

            "type": block.block_type,

            "x": block.x,

            "y": block.y,

            "width": block.width,

            "height": block.height,

            "rotation": block.rotation

        })


    try:

        with open(
            SAVE_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                data,
                file,
                indent=4
            )

        print(
            "건물을 저장했습니다."
        )

    except Exception as error:

        print(
            "저장 오류:",
            error
        )


# ============================================================
# 불러오기
# ============================================================

def load_building():

    if not os.path.exists(
        SAVE_FILE
    ):

        print(
            "저장 파일이 없습니다."
        )

        return


    try:

        with open(
            SAVE_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(
                file
            )


        blocks.clear()


        for item in data:

            block = Block(

                item["type"],

                item["x"],

                item["y"]

            )

            block.width = item[
                "width"
            ]

            block.height = item[
                "height"
            ]

            block.rotation = item[
                "rotation"
            ]

            blocks.append(
                block
            )


        print(
            "건물을 불러왔습니다."
        )


    except Exception as error:

        print(
            "불러오기 오류:",
            error
        )


# ============================================================
# 메인 루프
# ============================================================

running = True


while running:

    # --------------------------------------------------------
    # 이벤트
    # --------------------------------------------------------

    for event in pygame.event.get():

        # 종료

        if event.type == pygame.QUIT:

            running = False


        # ----------------------------------------------------
        # 키보드
        # ----------------------------------------------------

        elif event.type == pygame.KEYDOWN:

            # 숫자키 → 블록 생성

            if event.key == pygame.K_1:

                create_block(1)

            elif event.key == pygame.K_2:

                create_block(2)

            elif event.key == pygame.K_3:

                create_block(3)

            elif event.key == pygame.K_4:

                create_block(4)

            elif event.key == pygame.K_5:

                create_block(5)

            elif event.key == pygame.K_6:

                create_block(6)


            # R → 회전

            elif event.key == pygame.K_r:

                if dragged_block is not None:

                    dragged_block.rotate()


            # F5 → 저장

            elif event.key == pygame.K_F5:

                save_building()


            # F9 → 불러오기

            elif event.key == pygame.K_F9:

                load_building()


        # ----------------------------------------------------
        # 마우스 누름
        # ----------------------------------------------------

        elif event.type == pygame.MOUSEBUTTONDOWN:

            mouse_pos = pygame.mouse.get_pos()


            # 왼쪽 버튼
            if event.button == 1:

                block = get_block_at(
                    mouse_pos
                )

                if block is not None:

                    dragged_block = block

                    block.dragging = True

                    block.offset_x = (
                        mouse_pos[0]
                        - block.x
                    )

                    block.offset_y = (
                        mouse_pos[1]
                        - block.y
                    )


            # 오른쪽 버튼
            elif event.button == 3:

                block = get_block_at(
                    mouse_pos
                )

                if block is not None:

                    blocks.remove(
                        block
                    )


        # ----------------------------------------------------
        # 마우스 이동
        # ----------------------------------------------------

        elif event.type == pygame.MOUSEMOTION:

            if (
                dragged_block
                is not None
            ):

                mouse_x, mouse_y = (
                    pygame.mouse.get_pos()
                )

                dragged_block.x = (
                    mouse_x
                    - dragged_block.offset_x
                )

                dragged_block.y = (
                    mouse_y
                    - dragged_block.offset_y
                )

                # 격자에 맞추기

                dragged_block.x = snap(
                    dragged_block.x
                )

                dragged_block.y = snap(
                    dragged_block.y
                )

                keep_inside_building(
                    dragged_block
                )


        # ----------------------------------------------------
        # 마우스 놓기
        # ----------------------------------------------------

        elif event.type == pygame.MOUSEBUTTONUP:

            if event.button == 1:

                if dragged_block is not None:

                    # 다른 블록 위에 맞추기

                    dragged_block.y = (
                        find_stack_position(
                            dragged_block
                        )
                    )

                    # 격자 정렬

                    dragged_block.x = snap(
                        dragged_block.x
                    )

                    dragged_block.y = snap(
                        dragged_block.y
                    )

                    keep_inside_building(
                        dragged_block
                    )

                    dragged_block.dragging = False

                    dragged_block = None


    # ========================================================
    # 화면
    # ========================================================

    screen.fill(
        WHITE
    )


    # 건축 영역

    draw_building_area()


    # UI

    draw_ui()


    # 블록

    for block in blocks:

        block.draw()


    # 현재 드래그 중인 블록 강조

    if dragged_block is not None:

        rect = dragged_block.get_rect()

        pygame.draw.rect(
            screen,
            PREVIEW_COLOR,
            rect,
            4
        )


    # ========================================================
    # 화면 업데이트
    # ========================================================

    pygame.display.flip()

    clock.tick(60)


# ============================================================
# 종료
# ============================================================

pygame.quit()

