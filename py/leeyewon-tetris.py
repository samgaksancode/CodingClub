# 테트리스
import pygame
import random
import sys


# --- 1. Pygame 초기화 및 화면 설정 ---
pygame.init()


info = pygame.display.Info()
SCREEN_WIDTH = info.current_w
SCREEN_HEIGHT = info.current_h


GRID_SIZE = 30
BOARD_WIDTH = 10
BOARD_HEIGHT = 22


BOARD_OFFSET_X = (SCREEN_WIDTH - BOARD_WIDTH * GRID_SIZE) // 2
BOARD_OFFSET_Y = (SCREEN_HEIGHT - BOARD_HEIGHT * GRID_SIZE) // 2


WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (50, 50, 50)
BLUE = (0, 0, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
CYAN = (0, 255, 255)


TETROMINO_COLORS = {
    'I': CYAN,
    'J': BLUE,
    'L': ORANGE,
    'O': YELLOW,
    'S': GREEN,
    'T': PURPLE,
    'Z': RED
}


FALL_SPEED = 500
FAST_FALL_SPEED = 50
KEY_REPEAT_DELAY = 180     
KEY_REPEAT_INTERVAL = 45   
LOCK_DELAY = 500           # 바닥 접촉 후 고정되기까지의 텀 (0.5초)


pygame.key.set_repeat(KEY_REPEAT_DELAY, KEY_REPEAT_INTERVAL)
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.NOFRAME)
pygame.display.set_caption("Pygame Tetris")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 30)
large_font = pygame.font.Font(None, 60)


# --- 2. 테트리미노 정의 ---
TETROMINOS = {
    'I': [[(0, 1), (1, 1), (2, 1), (3, 1)],
          [(1, 0), (1, 1), (1, 2), (1, 3)]],


    'J': [[(0, 0), (0, 1), (1, 1), (2, 1)],
          [(1, 0), (1, 1), (1, 2), (2, 0)],
          [(0, 1), (1, 1), (2, 1), (2, 2)],
          [(0, 2), (1, 0), (1, 1), (1, 2)]],


    'L': [[(0, 1), (1, 1), (2, 1), (2, 0)],
          [(1, 0), (1, 1), (1, 2), (2, 2)],
          [(0, 2), (0, 1), (1, 1), (2, 1)],
          [(0, 0), (1, 0), (1, 1), (1, 2)]],


    'O': [[(0, 0), (1, 0), (0, 1), (1, 1)]],


    'S': [[(1, 0), (2, 0), (0, 1), (1, 1)],
          [(0, 0), (0, 1), (1, 1), (1, 2)]],


    'T': [[(0, 1), (1, 1), (2, 1), (1, 0)],
          [(1, 0), (1, 1), (1, 2), (2, 1)],
          [(0, 1), (1, 1), (2, 1), (1, 2)],
          [(1, 0), (1, 1), (1, 2), (0, 1)]],


    'Z': [[(0, 0), (1, 0), (1, 1), (2, 1)],
          [(1, 0), (0, 1), (1, 1), (0, 2)]]
}


class Tetromino:
    def __init__(self, shape_name):
        super().__init__()
        self.shape_name = shape_name
        self.color = TETROMINO_COLORS[shape_name]
        self.rotations = TETROMINOS[shape_name]
        self.current_rotation = 0
        self.blocks = self.rotations[self.current_rotation]
        
        if shape_name == 'O':
            self.x = (BOARD_WIDTH // 2) - 1
        elif shape_name == 'I':
            self.x = (BOARD_WIDTH // 2) - 2
        else:
            self.x = (BOARD_WIDTH // 2) - 1


        self.y = 0


    def get_coords(self):
        return [(self.x + dx, self.y + dy) for dx, dy in self.blocks]


    def move(self, dx, dy):
        self.x += dx
        self.y += dy


    def rotate(self, board):
        next_rotation = (self.current_rotation + 1) % len(self.rotations)
        original_blocks = self.blocks
        original_x = self.x


        self.blocks = self.rotations[next_rotation]
        
        rotated = False
        if not board.is_valid_position(self):
            kick_offsets = [(0,0), (1,0), (-1,0), (0,1), (0,-1)]
            if self.shape_name == 'I':
                kick_offsets = [(0,0), (1,0), (-1,0), (2,0), (-2,0)] 


            for ox, oy in kick_offsets:
                self.x = original_x + ox
                self.y += oy
                if board.is_valid_position(self):
                    self.current_rotation = next_rotation
                    rotated = True
                    break
                self.y -= oy
            
            if not rotated:
                self.blocks = original_blocks
                self.x = original_x
        else:
            self.current_rotation = next_rotation
            rotated = True
            
        return rotated


    def get_ghost_y(self, board):
        temp_y = self.y
        while board.is_valid_position(self, 0, 1):
            self.y += 1
        ghost_y = self.y
        self.y = temp_y
        return ghost_y


# --- 3. 게임 보드 (Board) ---
class Board:
    def __init__(self):
        self.grid = [[0 for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]
        self.game_over = False
        self.score = 0
        self.level = 1
        self.lines_cleared = 0
        self.screen_shake_active = False
        self.screen_shake_timer = 0
        self.screen_shake_duration = 150
        self.screen_shake_intensity = 3


    def draw(self, surface):
        pygame.draw.rect(surface, GRAY, (BOARD_OFFSET_X, BOARD_OFFSET_Y,
                                         BOARD_WIDTH * GRID_SIZE, BOARD_HEIGHT * GRID_SIZE), 2)


        for row in range(BOARD_HEIGHT):
            for col in range(BOARD_WIDTH):
                pygame.draw.rect(surface, (100, 100, 100), (BOARD_OFFSET_X + col * GRID_SIZE, BOARD_OFFSET_Y + row * GRID_SIZE, GRID_SIZE, GRID_SIZE), 1)


        for row in range(BOARD_HEIGHT):
            for col in range(BOARD_WIDTH):
                if self.grid[row][col] != 0:
                    color = self.grid[row][col]
                    pygame.draw.rect(surface, color, (BOARD_OFFSET_X + col * GRID_SIZE, BOARD_OFFSET_Y + row * GRID_SIZE, GRID_SIZE, GRID_SIZE))
                    pygame.draw.rect(surface, BLACK, (BOARD_OFFSET_X + col * GRID_SIZE, BOARD_OFFSET_Y + row * GRID_SIZE, GRID_SIZE, GRID_SIZE), 1)


    def is_valid_position(self, tetromino, dx=0, dy=0):
        for x_offset, y_offset in tetromino.blocks: 
            new_x = tetromino.x + x_offset + dx
            new_y = tetromino.y + y_offset + dy


            if not (0 <= new_x < BOARD_WIDTH):
                return False
            if new_y >= BOARD_HEIGHT:
                return False
            if new_y < 0:
                continue


            if self.grid[new_y][new_x] != 0:
                return False
        return True


    def place_tetromino(self, tetromino):
        for x_offset, y_offset in tetromino.blocks:
            x, y = tetromino.x + x_offset, tetromino.y + y_offset
            if y < 0:
                self.game_over = True
                return
            self.grid[y][x] = tetromino.color
        
        self.clear_lines()


    def clear_lines(self):
        lines_to_clear = []
        for r in range(BOARD_HEIGHT):
            if all(self.grid[r][c] != 0 for c in range(BOARD_WIDTH)):
                lines_to_clear.append(r)
        
        if lines_to_clear:
            self.lines_cleared += len(lines_to_clear)
            self.screen_shake_active = True
            self.screen_shake_timer = self.screen_shake_duration


            new_grid = [[0 for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]
            current_row_in_new_grid = BOARD_HEIGHT - 1
            
            for r in reversed(range(BOARD_HEIGHT)):
                if r not in lines_to_clear:
                    new_grid[current_row_in_new_grid] = self.grid[r]
                    current_row_in_new_grid -= 1
            
            self.grid = new_grid


            if len(lines_to_clear) == 1:
                self.score += 100 * self.level
            elif len(lines_to_clear) == 2:
                self.score += 300 * self.level
            elif len(lines_to_clear) == 3:
                self.score += 500 * self.level
            elif len(lines_to_clear) == 4:
                self.score += 800 * self.level
            
            if self.lines_cleared >= self.level * 10:
                self.level += 1
                global FALL_SPEED
                FALL_SPEED = max(50, FALL_SPEED - 50) 


    def update_screen_shake(self, dt):
        if self.screen_shake_active:
            self.screen_shake_timer -= dt
            if self.screen_shake_timer <= 0:
                self.screen_shake_active = False


# --- 4. 게임 관리 (Game Manager) ---
class Game:
    def __init__(self):
        self.board = Board()
        self.bag = []


        self.current_tetromino = self.new_tetromino()
        self.next_tetromino = self.new_tetromino()
        self.fall_time = 0
        self.soft_dropping = False
        
        # 키 연속 입력 방지용 플래그
        self.space_pressed = False 
        self.up_pressed = False  # ★ 위쪽 방향키 플래그 추가


        self.is_grounded = False
        self.lock_delay_timer = 0


        self.hold_tetromino = None
        self.can_hold = True


    def new_tetromino(self):
        if not self.bag:
            self.bag = list(TETROMINOS.keys())
            random.shuffle(self.bag)
        
        shape_name = self.bag.pop()
        return Tetromino(shape_name)


    def handle_input(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.quit()
            sys.exit()


        if self.board.game_over:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                self.reset_game()
            return


        if event.type == pygame.KEYDOWN:
            action_performed = False


            if event.key == pygame.K_LEFT:
                if self.board.is_valid_position(self.current_tetromino, dx=-1):
                    self.current_tetromino.move(-1, 0)
                    action_performed = True
            elif event.key == pygame.K_RIGHT:
                if self.board.is_valid_position(self.current_tetromino, dx=1):
                    self.current_tetromino.move(1, 0)
                    action_performed = True
            elif event.key == pygame.K_UP:
                # ★ 위쪽 방향키 단발성 실행 처리
                if not self.up_pressed:
                    self.up_pressed = True
                    if self.current_tetromino.rotate(self.board):
                        action_performed = True
            elif event.key == pygame.K_DOWN:
                if self.board.is_valid_position(self.current_tetromino, dy=1):
                    self.current_tetromino.move(0, 1)
                    action_performed = True
                self.soft_dropping = True
            elif event.key == pygame.K_SPACE:
                if not self.space_pressed:
                    self.space_pressed = True
                    self.hard_drop()
            elif event.key == pygame.K_c:
                self.hold_current_tetromino()


            # 바닥에 닿은 상태에서 이동/회전에 성공하면 Lock Delay 타이머 리셋
            if action_performed and self.is_grounded:
                self.lock_delay_timer = 0
        
        elif event.type == pygame.KEYUP:
            if event.key == pygame.K_DOWN:
                self.soft_dropping = False
            elif event.key == pygame.K_SPACE:
                self.space_pressed = False
            elif event.key == pygame.K_UP:
                self.up_pressed = False  # ★ 위쪽 방향키를 떼면 플래그 리셋


    def update(self, dt):
        if self.board.game_over:
            return


        self.board.update_screen_shake(dt)


        self.is_grounded = not self.board.is_valid_position(self.current_tetromino, dy=1)
    
        if self.is_grounded:
            self.lock_delay_timer += dt
            if self.lock_delay_timer >= LOCK_DELAY:
                self.place_current_tetromino()
                self.lock_delay_timer = 0
        else:
            self.lock_delay_timer = 0
            
            self.fall_time += dt
            current_fall_speed = FAST_FALL_SPEED if self.soft_dropping else FALL_SPEED
            
            if self.fall_time >= current_fall_speed:
                self.fall_time = 0
                self.current_tetromino.move(0, 1)


    def place_current_tetromino(self):
        self.board.place_tetromino(self.current_tetromino)
        if self.board.game_over:
            return


        self.current_tetromino = self.next_tetromino
        self.next_tetromino = self.new_tetromino()
        self.can_hold = True
        self.fall_time = 0
        self.lock_delay_timer = 0
        
        if not self.board.is_valid_position(self.current_tetromino): 
            self.board.game_over = True


    def hard_drop(self):
        while self.board.is_valid_position(self.current_tetromino, dy=1):
            self.current_tetromino.move(0, 1)
        self.place_current_tetromino()


    def hold_current_tetromino(self):
        if not self.can_hold:
            return


        temp_tetromino = self.current_tetromino


        if self.hold_tetromino:
            self.current_tetromino = self.hold_tetromino
            self.hold_tetromino = temp_tetromino
        else:
            self.hold_tetromino = temp_tetromino
            self.current_tetromino = self.next_tetromino
            self.next_tetromino = self.new_tetromino()


        self.current_tetromino.x = (BOARD_WIDTH // 2) - 1
        if self.current_tetromino.shape_name == 'I':
            self.current_tetromino.x = (BOARD_WIDTH // 2) - 2
        self.current_tetromino.y = 0
        self.current_tetromino.current_rotation = 0
        self.current_tetromino.blocks = self.current_tetromino.rotations[0]


        self.hold_tetromino.x = (BOARD_WIDTH // 2) - 1
        if self.hold_tetromino.shape_name == 'I':
            self.hold_tetromino.x = (BOARD_WIDTH // 2) - 2
        self.hold_tetromino.y = 0
        self.hold_tetromino.current_rotation = 0
        self.hold_tetromino.blocks = self.hold_tetromino.rotations[0]


        self.can_hold = False
        self.fall_time = 0
        self.lock_delay_timer = 0


    def reset_game(self):
        self.board = Board()
        self.bag = []
        self.current_tetromino = self.new_tetromino()
        self.next_tetromino = self.new_tetromino()
        self.fall_time = 0
        self.lock_delay_timer = 0
        self.soft_dropping = False
        self.space_pressed = False
        self.up_pressed = False
        self.hold_tetromino = None
        self.can_hold = True
        
        global FALL_SPEED
        FALL_SPEED = 500


    def draw(self, surface):
        offset_x, offset_y = 0, 0
        if self.board.screen_shake_active and self.board.screen_shake_timer > 0:
            offset_x = random.randint(-self.board.screen_shake_intensity, self.board.screen_shake_intensity)
            offset_y = random.randint(-self.board.screen_shake_intensity, self.board.screen_shake_intensity)


        temp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        temp_surface.fill((0, 0, 0, 0))


        self.board.draw(temp_surface)


        if not self.board.game_over:
            ghost_y_offset = self.current_tetromino.get_ghost_y(self.board)
            
            orig_color = self.current_tetromino.color
            adjusted_color = (
                max(110, orig_color[0]),
                max(110, orig_color[1]),
                max(110, orig_color[2])
            )
            
            ghost_block_surface = pygame.Surface((GRID_SIZE, GRID_SIZE), pygame.SRCALPHA)
            pygame.draw.rect(ghost_block_surface, (*adjusted_color, 90), (0, 0, GRID_SIZE, GRID_SIZE))


            ghost_outline_color = (200, 200, 200)


            for dx, dy in self.current_tetromino.blocks:
                ghost_block_x = self.current_tetromino.x + dx
                ghost_block_y = ghost_y_offset + dy 


                if ghost_block_y >= 0:
                    screen_x = BOARD_OFFSET_X + ghost_block_x * GRID_SIZE
                    screen_y = BOARD_OFFSET_Y + ghost_block_y * GRID_SIZE
                    
                    temp_surface.blit(ghost_block_surface, (screen_x, screen_y))
                    pygame.draw.rect(temp_surface, ghost_outline_color, (screen_x, screen_y, GRID_SIZE, GRID_SIZE), 1) 
            
            for x, y in self.current_tetromino.get_coords():
                if y >= 0: 
                    block_x = BOARD_OFFSET_X + x * GRID_SIZE
                    block_y = BOARD_OFFSET_Y + y * GRID_SIZE
                    pygame.draw.rect(temp_surface, self.current_tetromino.color, (block_x, block_y, GRID_SIZE, GRID_SIZE))
                    pygame.draw.rect(temp_surface, BLACK, (block_x, block_y, GRID_SIZE, GRID_SIZE), 1)


        # NEXT 영역
        next_block_x = BOARD_OFFSET_X + (BOARD_WIDTH * GRID_SIZE) + 30
        next_block_y = BOARD_OFFSET_Y
        pygame.draw.rect(temp_surface, GRAY, (next_block_x - 10, next_block_y - 10, 100, 100), 2)
        next_text = font.render("NEXT", True, WHITE)
        temp_surface.blit(next_text, (next_block_x + 10, next_block_y - 35))


        for dx, dy in self.next_tetromino.blocks:
            block_x = next_block_x + dx * (GRID_SIZE // 1.5) 
            block_y = next_block_y + dy * (GRID_SIZE // 1.5)
            pygame.draw.rect(temp_surface, self.next_tetromino.color, (block_x, block_y, GRID_SIZE // 1.5, GRID_SIZE // 1.5))
            pygame.draw.rect(temp_surface, BLACK, (block_x, block_y, GRID_SIZE // 1.5, GRID_SIZE // 1.5), 1)


        # HOLD 영역
        hold_block_x = BOARD_OFFSET_X - 120
        hold_block_y = BOARD_OFFSET_Y
        pygame.draw.rect(temp_surface, GRAY, (hold_block_x - 10, hold_block_y - 10, 100, 100), 2)
        hold_text = font.render("HOLD", True, WHITE)
        temp_surface.blit(hold_text, (hold_block_x + 10, hold_block_y - 35))


        if self.hold_tetromino:
            for dx, dy in self.hold_tetromino.blocks:
                block_x = hold_block_x + dx * (GRID_SIZE // 1.5)
                block_y = hold_block_y + dy * (GRID_SIZE // 1.5)
                pygame.draw.rect(temp_surface, self.hold_tetromino.color, (block_x, block_y, GRID_SIZE // 1.5, GRID_SIZE // 1.5))
                pygame.draw.rect(temp_surface, BLACK, (block_x, block_y, GRID_SIZE // 1.5, GRID_SIZE // 1.5), 1)


        # 점수 정보
        score_text = font.render(f"Score: {self.board.score}", True, WHITE)
        level_text = font.render(f"Level: {self.board.level}", True, WHITE)
        lines_text = font.render(f"Lines: {self.board.lines_cleared}", True, WHITE)
        
        temp_surface.blit(score_text, (hold_block_x - 10, hold_block_y + 120))
        temp_surface.blit(level_text, (hold_block_x - 10, hold_block_y + 150))
        temp_surface.blit(lines_text, (hold_block_x - 10, hold_block_y + 180))


        if self.board.game_over:
            game_over_text = large_font.render("GAME OVER", True, RED)
            restart_text = font.render("Press 'R' to Restart", True, WHITE)
            
            game_over_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30))
            restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
            
            temp_surface.blit(game_over_text, game_over_rect)
            temp_surface.blit(restart_text, restart_rect)


        surface.blit(temp_surface, (offset_x, offset_y))


# --- 5. 메인 게임 루프 ---
game = Game()
running = True


while running:
    dt = clock.tick(60) 


    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        game.handle_input(event)


    game.update(dt)


    screen.fill(BLACK)
    game.draw(screen)
    pygame.display.flip()


pygame.quit()