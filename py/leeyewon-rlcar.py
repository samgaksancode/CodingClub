#1. 수정전(제대로 작동, 학습은 잘 안됩니다
#2. 수정후(실행되는지 확인을 못했습니다




import pygame
import pymunk
import random
import math
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import collections
import multiprocessing as mp
import time
import sys
import os


from collections import deque




# ==========================================
# 1. Dueling Q-Network
# ==========================================
class DuelingQNetwork(nn.Module):
    def __init__(self, input_dim, output_dim):
        super(DuelingQNetwork, self).__init__()


        self.feature = nn.Sequential(
            nn.Linear(input_dim, 512),
            nn.ReLU(),
            nn.Linear(512, 512),
            nn.ReLU()
        )


        # V(s): 상태 가치
        self.value_stream = nn.Sequential(
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, 1)
        )


        # A(s, a): 행동 이점
        self.advantage_stream = nn.Sequential(
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, output_dim)
        )


    def forward(self, x):
        features = self.feature(x)
        values = self.value_stream(features)
        advantages = self.advantage_stream(features)


        # Q(s, a) = V(s) + (A(s, a) - mean(A(s, a)))
        q_values = values + (advantages - advantages.mean(dim=-1, keepdim=True))
        return q_values




# ==========================================
# 2. 물리적 겹침 및 허공 검사 (Action Masking)
# ==========================================
def check_overlap(x_idx, angle, placed_blocks):
    """
    배치하려는 블록(x_idx, angle)이 기존 설치된 블록들과 물리적으로 겹치는지 검사합니다.
    """
    # 예시: 각도에 따른 블록 점유 폭/높이 간이 계산 (실제 블록 크기에 맞게 조정 가능)
    block_width = 3 if angle in [0, 180] else 5
    block_height = 5 if angle in [0, 180] else 3


    new_left = x_idx - block_width // 2
    new_right = x_idx + block_width // 2


    for placed in placed_blocks:
        p_x, p_angle, p_y = placed['x'], placed['angle'], placed['y']
        p_width = 3 if p_angle in [0, 180] else 5
        p_height = 5 if p_angle in [0, 180] else 3


        p_left = p_x - p_width // 2
        p_right = p_x + p_width // 2


        # X축 범위가 겹치고 Y축 높이 영역도 중복되는지 판정
        if not (new_right < p_left or new_left > p_right):
            # 설치 예상 Y 높이와 기존 블록 높이 충돌 검사
            if abs(p_y - (placed_blocks[-1]['y'] if placed_blocks else 0)) < block_height:
                return True # 겹침 발생


    return False # 안전함




def get_action_mask(state_heights, placed_blocks, total_actions, mode="CLASSIC", num_angle=8, num_blocks=9):
    """
    1) 허공 낙하 차단
    2) 기존 블록과의 겹침 차단
    두 가지 조건이 모두 클리어된 안전한 선택지만 True로 마스킹합니다.
    """
    mask = np.zeros(total_actions, dtype=bool)


    # 현재 탑이 위치한 범위 확인
    occupied_indices = [i for i, h in enumerate(state_heights[:40]) if h > 0]
    if not occupied_indices:
        valid_x_min, valid_x_max = 15, 25 # 초기엔 중앙 15~25 인덱스만 허용
    else:
        valid_x_min = max(0, min(occupied_indices) - 3)
        valid_x_max = min(39, max(occupied_indices) + 3)


    for act_idx in range(total_actions):
        # Action index 해독
        if mode == "ENGINEER":
            x_idx = act_idx // (num_angle * num_blocks)
            rem = act_idx % (num_angle * num_blocks)
            angle_idx = rem // num_blocks
        else:
            x_idx = act_idx // num_angle
            angle_idx = act_idx % num_angle


        # 1차 검사: 허공에 떨어뜨리는 X 위치 제외
        if not (valid_x_min <= x_idx <= valid_x_max):
            continue


        # 2차 검사: 기존 블록과 위치/각도가 겹치는지 검사
        angle_deg = angle_idx * 45
        if check_overlap(x_idx, angle_deg, placed_blocks):
            continue # 겹치면 선택지에서 제외


        # 두 조건을 모두 통과한 안전한 행동만 활성화
        mask[act_idx] = True


    return mask




# ==========================================
# 3. 행동 선택 함수 (완전 검증된 마스크 적용)
# ==========================================
def select_action(state, placed_blocks, net, eps, total_actions, mode="CLASSIC", device="cpu"):
    state_heights = state[:40]
    mask = get_action_mask(state_heights, placed_blocks, total_actions, mode=mode)


    # 안전한 선택지가 없으면 전체 개방 (예외 처리)
    valid_actions = np.where(mask)[0]
    if len(valid_actions) == 0:
        valid_actions = np.arange(total_actions)


    if random.random() < eps:
        # 겹치지 않는 유효 행동 중에서만 무작위 선택
        return random.choice(valid_actions)
    else:
        with torch.no_grad():
            state_t = torch.FloatTensor(state).unsqueeze(0).to(device)
            q_values = net(state_t).squeeze(0).cpu().numpy()


            # 겹치거나 유효하지 않은 행동은 Q-value를 -inf로 만들어 선택 완전 차단
            q_values[~mask] = -1e9
            return int(np.argmax(q_values))




# ==========================================
# 4. Double DQN 학습 함수
# ==========================================
def train_step(q_net, target_q_net, optimizer, memory, batch_size, discount_factor, loss_fn, device="cpu"):
    if len(memory) < batch_size:
        return 0.0


    minibatch = random.sample(memory, batch_size)


    states = torch.FloatTensor([m[0] for m in minibatch]).to(device)
    actions = torch.LongTensor([m[1] for m in minibatch]).unsqueeze(1).to(device)
    rewards = torch.FloatTensor([m[2] for m in minibatch]).to(device)
    next_states = torch.FloatTensor([m[3] for m in minibatch]).to(device)
    dones = torch.FloatTensor([m[4] for m in minibatch]).to(device)


    # Double DQN Target 계산
    with torch.no_grad():
        next_actions = q_net(next_states).argmax(dim=1, keepdim=True)
        max_next_q = target_q_net(next_states).gather(1, next_actions).squeeze(1)
        target_q = rewards + (1 - dones) * discount_factor * max_next_q


    current_q = q_net(states).gather(1, actions).squeeze(1)


    loss = loss_fn(current_q, target_q)


    optimizer.zero_grad()
    loss.backward()
    torch.nn.utils.clip_grad_norm_(q_net.parameters(), max_norm=1.0)
    optimizer.step()


    return loss.item()


# 화면 및 물리 엔진 기본 설정
WIDTH, HEIGHT = 1200, 800
FPS = 60
MODEL_FILENAME = "gravity_stack_ai.pth"


# ==============================================================================
# [프로그램 1] 물리 환경 및 개선된 보상 엔진
# ==============================================================================
class PhysicsGameEnv:
    def __init__(self, headless=True):
        self.headless = headless
        pygame.init()


        if self.headless:
            self.screen = pygame.Surface((WIDTH, HEIGHT))
        else:
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
            pygame.display.set_caption("Gravity Stack: Sandbox Self-Learning Monitor")


        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("malgungothic", 18, bold=True)


        self.SHAPE_LIST = ["rect", "square", "big_sq", "diamond", "hexagon", "trapezoid", "small_rect", "pentagon", "parallelo"]
        self.SHAPE_DATA = {
            "rect": (100, 210, 255), "square": (255, 220, 100), "big_sq": (255, 100, 100),
            "diamond": (180, 130, 255), "hexagon": (120, 230, 150), "trapezoid": (255, 160, 100),
            "small_rect": (150, 150, 170), "pentagon": (100, 180, 180), "parallelo": (230, 130, 180)
        }


        self.game_mode = "CLASSIC"
        self.floor_y = HEIGHT - 100


        self.cam_x, self.cam_y = 0, 0
        self.zoom, self.target_zoom = 1.0, 1.0


    def reset(self, game_mode="CLASSIC"):
        self.game_mode = game_mode
        self.space = pymunk.Space()
        self.space.gravity = (0, 900)


        self.floor_limit = 1000 
        self.floor_body = pymunk.Body(body_type=pymunk.Body.STATIC)
        self.floor_body.position = (WIDTH/2, self.floor_y)
        self.floor_shape = pymunk.Segment(self.floor_body, (-self.floor_limit, 0), (self.floor_limit, 0), 20)
        self.floor_shape.friction = 1.0
        self.space.add(self.floor_body, self.floor_shape)


        self.blocks = []
        self.current_score = 0
        self.next_type = random.choice(self.SHAPE_LIST)


        self.cam_x, self.cam_y = 0, 0
        self.zoom, self.target_zoom = 0.8, 0.8 


        return self._get_state()


    def _get_state(self):
        start_x, end_x = -400, 1600 
        intervals = 40
        step_size = (end_x - start_x) // intervals
        heightmap = [self.floor_y] * intervals


        cluster = self.find_grounded_cluster()
        for body in cluster:
            bx = body.position.x
            by = body.position.y
            if start_x <= bx < end_x:
                idx = int((bx - start_x) // step_size)
                if 0 <= idx < intervals:
                    if by < heightmap[idx]:
                        heightmap[idx] = by


        state_heights = [max(0, int(self.floor_y - h)) for h in heightmap]


        block_one_hot = [0.0] * len(self.SHAPE_LIST)
        if self.next_type in self.SHAPE_LIST:
            block_idx = self.SHAPE_LIST.index(self.next_type)
            block_one_hot[block_idx] = 1.0


        return np.array(state_heights + block_one_hot, dtype=np.float32)


    def world_to_screen(self, pos):
        return ((pos[0] + self.cam_x - WIDTH/2) * self.zoom + WIDTH/2, 
                (pos[1] + self.cam_y - HEIGHT/2) * self.zoom + HEIGHT/2)


    def step(self, action, current_episode=0, current_epsilon=1.0, is_infinite=False):
        x_idx, angle_idx, block_idx = action


        target_x = -400 + (x_idx * 50) + 25 
        target_angle = angle_idx * (math.pi / 4) 


        if self.game_mode == "ENGINEER":
            block_type = self.SHAPE_LIST[block_idx]
        else:
            block_type = self.next_type
            self.next_type = random.choice(self.SHAPE_LIST)


        vertices = self.get_vertices(block_type)


        temp_body = pymunk.Body(body_type=pymunk.Body.STATIC)
        temp_body.position = (target_x, 100)
        temp_body.angle = target_angle
        temp_shape = pymunk.Poly(temp_body, vertices)


        is_overlapping = False
        for _, existing_shape, _ in self.blocks:
            if temp_shape.cache_bb().intersects(existing_shape.cache_bb()):
                is_overlapping = True
                break


        # 1. 완화된 중첩(Overlap) 패널티
        if is_overlapping:
            reward = -5.0
            done = True
            return self._get_state(), reward, done


        new_body = pymunk.Body(1.2, pymunk.moment_for_poly(1.2, vertices))
        new_body.position = (target_x, 100)
        new_body.angle = target_angle
        new_shape = pymunk.Poly(new_body, vertices)
        new_shape.friction = 0.9
        self.space.add(new_body, new_shape)
        self.blocks.append((new_body, new_shape, self.SHAPE_DATA[block_type]))


        done = False
        peak_score = self.current_score


        if self.headless:
            for _ in range(30): 
                self.space.step(2.5 / FPS)
                current_mid_score = self.calculate_score()
                if current_mid_score > peak_score:
                    peak_score = current_mid_score
                for body, _, _ in self.blocks:
                    if body.position.y > self.floor_y + 150:
                        done = True
                        break
                if done: break
        else:
            for _ in range(200):
                self.space.step(1 / FPS)
                current_mid_score = self.calculate_score()
                if current_mid_score > peak_score:
                    peak_score = current_mid_score


                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        pygame.quit()
                        sys.exit()


                pygame.event.pump()
                keys = pygame.key.get_pressed()


                cam_speed = 20 / self.zoom
                if keys[pygame.K_w]: self.cam_y += cam_speed
                if keys[pygame.K_s]: self.cam_y -= cam_speed
                if keys[pygame.K_a]: self.cam_x += cam_speed
                if keys[pygame.K_d]: self.cam_x -= cam_speed


                self.target_zoom = 0.3 if (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) else 0.8
                self.zoom += (self.target_zoom - self.zoom) * 0.1


                self._render_scene(current_episode, current_epsilon, is_infinite)
                self.clock.tick(FPS)


                for body, _, _ in self.blocks:
                    if body.position.y > self.floor_y + 150:
                        done = True
                        break
                if done: break


        final_score = self.calculate_score()


        # 2. 개편된 Step-Level Dense Reward 계산
        reward = 0.0


        # (A) 높이 상승 보상
        height_gain = max(0, final_score - self.current_score)
        reward += height_gain * 10.0


        # (B) 타워 안착 성공 여부 보상 (기초 학습 유도)
        grounded_cluster = self.find_grounded_cluster()
        if new_body in grounded_cluster:
            reward += 2.0
        else:
            reward -= 3.0  # 타워 밖 낙하


        # (C) 중심축 정렬 보상 (중심 맵 600px 기준 편차 관리)
        center_dev = abs(new_body.position.x - 600) / 100.0
        reward -= center_dev * 0.5


        # (D) 타워 붕괴 패널티
        height_loss = max(0, peak_score - final_score)
        if height_loss > 0:
            reward -= height_loss * 15.0


        # (E) 종료 상태 패널티
        if done:
            reward -= 10.0


        self.current_score = final_score
        return self._get_state(), reward, done


    def _render_scene(self, current_episode, current_epsilon, is_infinite=False):
        self.screen.fill((230, 232, 240))


        f_start = self.world_to_screen((-400, self.floor_y))
        f_end = self.world_to_screen((1600, self.floor_y))
        pygame.draw.line(self.screen, (50, 52, 65), f_start, f_end, max(1, int(20 * self.zoom)))


        cluster = self.find_grounded_cluster()
        for body, shape, color in self.blocks:
            ps = [self.world_to_screen(v.rotated(body.angle) + body.position) for v in shape.get_vertices()]
            pygame.draw.polygon(self.screen, color, ps)
            edge_color = (0, 255, 180) if body in cluster else (50, 50, 60)
            pygame.draw.polygon(self.screen, edge_color, ps, max(1, int(2.5 * self.zoom)))


        pygame.draw.rect(self.screen, (255, 255, 255), (10, 10, 560, 145), border_radius=8)
        pygame.draw.rect(self.screen, (190, 195, 210), (10, 10, 560, 145), width=2, border_radius=8)


        if is_infinite:
            status_tag = f"👑 [자율 정석 발명 완수] 진화형 AI 명예의 전당"
        else:
            status_tag = f"📊 [{self.game_mode} Sandbox] Episode: {current_episode:,} / 100,000"


        lines = [
            status_tag,
            f"📐 현재 탑 최고도: {self.calculate_score()}m  (Exploration: {current_epsilon:.2%})",
            f"🔮 AI가 시각 인지 중인 자재: {self.next_type.upper() if self.game_mode == 'CLASSIC' else 'AI 실시간 선택'}",
            f"🎮 카메라 핸들링: [W,A,S,D] 드래그 가능 | [Shift] 축소 부스터"
        ]


        for i, line in enumerate(lines):
            text_surface = self.font.render(line, True, (50, 50, 60))
            self.screen.blit(text_surface, (25, 18 + (i * 24)))


        pygame.display.flip()


    def get_vertices(self, shape_type, size=1.4):
        s = size
        if shape_type == "rect": return [(-80*s, -20*s), (80*s, -20*s), (80*s, 20*s), (-80*s, 20*s)]
        if shape_type == "square": return [(-35*s, -35*s), (35*s, -35*s), (35*s, 35*s), (-35*s, 35*s)]
        if shape_type == "big_sq": return [(-60*s, -60*s), (60*s, -60*s), (60*s, 60*s), (-60*s, 60*s)]
        if shape_type == "diamond": return [(0, -55*s), (45*s, 0), (0, 55*s), (-45*s, 0)]
        if shape_type == "hexagon": return [(math.cos(math.radians(i*60))*50*s, math.sin(math.radians(i*60))*50*s) for i in range(6)]
        if shape_type == "trapezoid": return [(-35*s, -30*s), (35*s, -30*s), (65*s, 30*s), (-65*s, 30*s)]
        if shape_type == "small_rect": return [(-45*s, -15*s), (45*s, -15*s), (45*s, 15*s), (-45*s, 15*s)]
        if shape_type == "pentagon": return [(math.cos(math.radians(i*72-90))*45*s, math.sin(math.radians(i*72-90))*45*s) for i in range(5)]
        if shape_type == "parallelo": return [(-55*s, -25*s), (25*s, -25*s), (55*s, 25*s), (-25*s, 25*s)]
        return [(-30*s,-30*s), (30*s,-30*s), (30*s,30*s), (-30*s,30*s)]


    def find_grounded_cluster(self):
        if not self.blocks: return []
        bodies = [b[0] for b in self.blocks]
        adj = {body: [] for body in bodies}
        for i in range(len(self.blocks)):
            for j in range(i + 1, len(self.blocks)):
                if self.blocks[i][1].cache_bb().intersects(self.blocks[j][1].cache_bb()):
                    b1, b2 = self.blocks[i][0], self.blocks[j][0]
                    adj[b1].append(b2); adj[b2].append(b1)
        grounded_seeds = []
        for body, shape, _ in self.blocks:
            if shape.cache_bb().intersects(self.floor_shape.cache_bb()):
                grounded_seeds.append(body)
        if not grounded_seeds: return []
        visited = set()
        stack = list(grounded_seeds)
        while stack:
            curr = stack.pop()
            if curr not in visited:
                visited.add(curr)
                for neighbor in adj.get(curr, []):
                    if neighbor not in visited: stack.append(neighbor)
        return list(visited)


    def calculate_score(self):
        cluster = self.find_grounded_cluster()
        if not cluster: return 0
        highest_y = min([b.position.y for b in cluster])
        return max(0, int((self.floor_y - highest_y) / 10))




# ==============================================================================
# [프로그램 2] 신경망 엔진 및 Target-Network 병행 학습 루프
# ==============================================================================
class QNetwork(nn.Module):
    def __init__(self, input_dim, output_dim):
        super(QNetwork, self).__init__()
        self.fc = nn.Sequential(
            nn.Linear(input_dim, 512), 
            nn.ReLU(),
            nn.Linear(512, 512),
            nn.ReLU(),
            nn.Linear(512, output_dim)
        )
    def forward(self, x):
        return self.fc(x)


NUM_X = 40
NUM_ANGLE = 8  
NUM_BLOCKS = 9


def index_to_action(action_idx, mode="CLASSIC"):
    if mode == "ENGINEER":
        x_idx = action_idx // (NUM_ANGLE * NUM_BLOCKS)
        rem = action_idx % (NUM_ANGLE * NUM_BLOCKS)
        angle_idx = rem // NUM_BLOCKS
        block_idx = rem % NUM_BLOCKS
        return [x_idx, angle_idx, block_idx]
    else:
        x_idx = action_idx // NUM_ANGLE
        angle_idx = action_idx % NUM_ANGLE
        return [x_idx, angle_idx, 0]


def environment_worker(worker_id, task_queue, result_queue, game_mode):
    env = PhysicsGameEnv(headless=True)
    total_actions = (NUM_X * NUM_ANGLE * NUM_BLOCKS) if game_mode == "ENGINEER" else (NUM_X * NUM_ANGLE)


    while True:
        task = task_queue.get()
        if task is None: 
            break
        cmd, epi_num, eps, q_net_state = task
        local_net = QNetwork(input_dim=49, output_dim=total_actions)
        if q_net_state is not None:
            local_net.load_state_dict(q_net_state)


        state = env.reset(game_mode=game_mode)
        done = False
        episode_data = []


        while not done:
            if random.random() < eps:
                action_idx = random.randint(0, total_actions - 1)
            else:
                with torch.no_grad():
                    state_t = torch.FloatTensor(state).unsqueeze(0)
                    q_values = local_net(state_t)
                    action_idx = torch.argmax(q_values).item()


            action = index_to_action(action_idx, mode=game_mode)
            next_state, reward, done = env.step(action)
            episode_data.append((state, action_idx, reward, next_state, done))
            state = next_state


        final_score = env.current_score
        result_queue.put((episode_data, final_score))


def train_ai():
    print("="*50)
    print(" 🏛️  GRAVITY STACK AI SYSTEM v6.4 (Stable Target-Q Turbo)")
    print("="*50)
    print(" [1] CLASSIC 모드  (확장 평지에서 자재를 보고 정석 독학)")
    print(" [2] ENGINEER 모드 (확장 평지에서 자재 직접 골라 피라미드 독학)")
    print("-"*50)


    user_choice = input(" 👉 원하시는 모드의 번호를 입력하세요 (1 또는 2): ").strip()
    if user_choice == "2":
        selected_mode = "ENGINEER"
        total_actions = NUM_X * NUM_ANGLE * NUM_BLOCKS 
    else:
        selected_mode = "CLASSIC"
        total_actions = NUM_X * NUM_ANGLE             


    q_net = QNetwork(input_dim=49, output_dim=total_actions)
    target_q_net = QNetwork(input_dim=49, output_dim=total_actions)
    target_q_net.load_state_dict(q_net.state_dict())
    target_q_net.eval()


    if os.path.exists(MODEL_FILENAME):
        load_choice = input(f"💾 기존 모델 파일('{MODEL_FILENAME}')을 발견했습니다. 불러오시겠습니까? (y/n): ").strip().lower()
        if load_choice == 'y':
            q_net.load_state_dict(torch.load(MODEL_FILENAME))
            target_q_net.load_state_dict(q_net.state_dict())
            print("✅ 저장된 모델을 불러왔습니다!")


    NUM_WORKERS = 8  
    episodes = 100000           
    print(f"\n🚀 [{selected_mode} Sandbox] 8코어 멀티프로세싱 안정화 프로세스 가동.")


    MONITOR_TARGETS = [1, 100, 1000, 5000, 20000, 50000, 100000]


    discount_factor = 0.99
    epsilon = 0.9
    epsilon_decay = 0.99994    
    min_epsilon = 0.015  


    optimizer = optim.Adam(q_net.parameters(), lr=0.0003)
    loss_fn = nn.MSELoss()
    memory = collections.deque(maxlen=30000) 


    task_queues = [mp.Queue() for _ in range(NUM_WORKERS)]
    result_queue = mp.Queue()


    processes = []
    for w_id in range(NUM_WORKERS):
        p = mp.Process(target=environment_worker, args=(w_id, task_queues[w_id], result_queue, selected_mode))
        p.start()
        processes.append(p)


    recent_scores = []
    max_score_overall = 0
    epi_counter = 1
    train_step_count = 0
    start_time = time.time()


    try:
        for w_id in range(NUM_WORKERS):
            while epi_counter in MONITOR_TARGETS:
                epi_counter += 1
            task_queues[w_id].put(("RUN", epi_counter, epsilon, q_net.state_dict()))
            epi_counter += 1


        current_tracked_epi = 1


        while current_tracked_epi <= episodes:


            if current_tracked_epi in MONITOR_TARGETS:
                torch.save(q_net.state_dict(), MODEL_FILENAME)


                if current_tracked_epi == 100000:
                    print(f"\n🏆 🎉 [ 👑 대자연의 승리: 100,000판 피라미드 독학 완수! ] 🎉 🏆")
                    monitor_env = PhysicsGameEnv(headless=False)
                    show_count = 1


                    while True:
                        print(f"🎬 자율 진화형 AI 무한 빌딩 매치 #{show_count}번째 판...")
                        m_state = monitor_env.reset(game_mode=selected_mode)
                        m_done = False
                        while not m_done:
                            with torch.no_grad():
                                state_t = torch.FloatTensor(m_state).unsqueeze(0)
                                m_act_idx = torch.argmax(q_net(state_t)).item()
                            action = index_to_action(m_act_idx, mode=selected_mode)
                            m_state, _, m_done = monitor_env.step(action, current_episode=100000, current_epsilon=epsilon, is_infinite=True)


                        print(f"💥 #{show_count}번째 자율 타워 마감 (최종 스코어: {monitor_env.current_score}m)\n")
                        time.sleep(3)
                        show_count += 1


                print(f"\n📺 ────────── [ 🎪 {selected_mode} Sandbox 단계 : {current_tracked_epi:,}번째 판 ] ──────────")
                monitor_env = PhysicsGameEnv(headless=False)
                m_state = monitor_env.reset(game_mode=selected_mode)
                m_done = False
                while not m_done:
                    if random.random() < epsilon and current_tracked_epi <= 100:
                        m_act_idx = random.randint(0, total_actions - 1)
                    else:
                        with torch.no_grad():
                            state_t = torch.FloatTensor(m_state).unsqueeze(0)
                            m_act_idx = torch.argmax(q_net(state_t)).item()
                    action = index_to_action(m_act_idx, mode=selected_mode)
                    m_state, _, m_done = monitor_env.step(action, current_episode=current_tracked_epi, current_epsilon=epsilon)


                final_score = monitor_env.current_score
                recent_scores.append(final_score)
                if final_score > max_score_overall:
                    max_score_overall = final_score
                pygame.quit()


                current_tracked_epi += 1
                continue


            episode_data, final_score = result_queue.get()
            for trans in episode_data:
                memory.append(trans)
            recent_scores.append(final_score)
            if final_score > max_score_overall:
                max_score_overall = final_score


            if current_tracked_epi % 100 == 0 and len(recent_scores) > 0:
                avg_score = sum(recent_scores) / len(recent_scores)
                elapsed = time.time() - start_time
                print(f"📈 [판수: {current_tracked_epi:6,} / 100,000] 평균높이: {avg_score:4.1f}m | 최고기록: {max_score_overall:3}m | 탐색율: {epsilon:.2%} | 시간: {elapsed:.1f}초")
                recent_scores = []


            # 배치 가이딩 및 Target-Q 주기적 동기화
            if len(memory) > 128:
                minibatch = random.sample(memory, 128)
                states_b = torch.FloatTensor([m[0] for m in minibatch])
                actions_b = torch.LongTensor([m[1] for m in minibatch]).unsqueeze(1)
                rewards_b = torch.FloatTensor([m[2] for m in minibatch])
                next_states_b = torch.FloatTensor([m[3] for m in minibatch])
                dones_b = torch.FloatTensor([m[4] for m in minibatch])


                current_q = q_net(states_b).gather(1, actions_b).squeeze()
                with torch.no_grad():
                    max_next_q = torch.max(target_q_net(next_states_b), dim=1)[0]
                    target_q = rewards_b + (1 - dones_b) * discount_factor * max_next_q


                loss = loss_fn(current_q, target_q)
                optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(q_net.parameters(), max_norm=1.0)
                optimizer.step()


                train_step_count += 1
                if train_step_count % 300 == 0:
                    target_q_net.load_state_dict(q_net.state_dict())


            epsilon = max(min_epsilon, epsilon * epsilon_decay)


            if epi_counter <= episodes:
                while epi_counter in MONITOR_TARGETS:
                    epi_counter += 1
                if epi_counter <= episodes:
                    for w_id in range(NUM_WORKERS):
                        if task_queues[w_id].empty():
                            task_queues[w_id].put(("RUN", epi_counter, epsilon, q_net.state_dict()))
                            break
                    epi_counter += 1


            current_tracked_epi += 1


    finally:
        torch.save(q_net.state_dict(), MODEL_FILENAME)
        print(f"\n💾 최종 모델 저장 완료: '{MODEL_FILENAME}'")
        for w_id in range(NUM_WORKERS):
            task_queues[w_id].put(None)
        for p in processes:
            p.join()
        print("✅ 자원 해제 완료.")


if __name__ == "__main__":
    mp.freeze_support()
    train_ai()
—-----------------------------------------------------------------------




import pygame
import pymunk
import random
import math
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import collections
import multiprocessing as mp
import time
import sys
import os


from collections import deque




# ==========================================
# 1. Dueling Q-Network
# ==========================================
class DuelingQNetwork(nn.Module):
    def __init__(self, input_dim, output_dim):
        super(DuelingQNetwork, self).__init__()


        self.feature = nn.Sequential(
            nn.Linear(input_dim, 512),
            nn.ReLU(),
            nn.Linear(512, 512),
            nn.ReLU()
        )


        # V(s): 상태 가치
        self.value_stream = nn.Sequential(
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, 1)
        )


        # A(s, a): 행동 이점
        self.advantage_stream = nn.Sequential(
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, output_dim)
        )


    def forward(self, x):
        features = self.feature(x)
        values = self.value_stream(features)
        advantages = self.advantage_stream(features)


        q_values = values + (advantages - advantages.mean(dim=-1, keepdim=True))
        return q_values




# ==========================================
# 2. 물리적 겹침 및 Action Masking (범위 확장)
# ==========================================
def check_overlap(x_idx, angle, placed_blocks):
    """
    배치하려는 블록(x_idx, angle)이 기존 설치된 블록들과 물리적으로 겹치는지 검사합니다.
    """
    block_width = 3 if angle in [0, 180] else 5
    block_height = 5 if angle in [0, 180] else 3


    new_left = x_idx - block_width // 2
    new_right = x_idx + block_width // 2


    for placed in placed_blocks:
        p_x, p_angle, p_y = placed['x'], placed['angle'], placed['y']
        p_width = 3 if p_angle in [0, 180] else 5
        p_height = 5 if p_angle in [0, 180] else 3


        p_left = p_x - p_width // 2
        p_right = p_x + p_width // 2


        if not (new_right < p_left or new_left > p_right):
            if abs(p_y - (placed_blocks[-1]['y'] if placed_blocks else 0)) < block_height:
                return True


    return False




def get_action_mask(state_heights, placed_blocks, total_actions, mode="CLASSIC", num_angle=8, num_blocks=9):
    """
    1) Action Masking 범위를 기존 3에서 9로 확장 (8~10 수준 반영)
    2) 기존 블록과의 물리적 겹침 검사
    """
    mask = np.zeros(total_actions, dtype=bool)


    occupied_indices = [i for i, h in enumerate(state_heights[:40]) if h > 0]
    if not occupied_indices:
        valid_x_min, valid_x_max = 15, 25
    else:
        search_margin = 9  # Action Masking 탐색 확장 범위
        valid_x_min = max(0, min(occupied_indices) - search_margin)
        valid_x_max = min(39, max(occupied_indices) + search_margin)


    for act_idx in range(total_actions):
        if mode == "ENGINEER":
            x_idx = act_idx // (num_angle * num_blocks)
            rem = act_idx % (num_angle * num_blocks)
            angle_idx = rem // num_blocks
        else:
            x_idx = act_idx // num_angle
            angle_idx = act_idx % num_angle


        if not (valid_x_min <= x_idx <= valid_x_max):
            continue


        angle_deg = angle_idx * 45
        if check_overlap(x_idx, angle_deg, placed_blocks):
            continue


        mask[act_idx] = True


    return mask




def select_action(state, placed_blocks, net, eps, total_actions, mode="CLASSIC", device="cpu"):
    state_heights = state[:40]
    mask = get_action_mask(state_heights, placed_blocks, total_actions, mode=mode)


    valid_actions = np.where(mask)[0]
    if len(valid_actions) == 0:
        valid_actions = np.arange(total_actions)


    if random.random() < eps:
        return random.choice(valid_actions)
    else:
        with torch.no_grad():
            state_t = torch.FloatTensor(state).unsqueeze(0).to(device)
            q_values = net(state_t).squeeze(0).cpu().numpy()
            q_values[~mask] = -1e9
            return int(np.argmax(q_values))




# 화면 및 물리 엔진 기본 설정
WIDTH, HEIGHT = 1200, 800
FPS = 60
MODEL_FILENAME = "gravity_stack_ai.pth"


# ==============================================================================
# [프로그램 1] 물리 환경 및 지진 보상 엔진
# ==============================================================================
class PhysicsGameEnv:
    def __init__(self, headless=True):
        self.headless = headless
        pygame.init()


        if self.headless:
            self.screen = pygame.Surface((WIDTH, HEIGHT))
        else:
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
            pygame.display.set_caption("Gravity Stack: Sandbox Self-Learning Monitor")


        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("malgungothic", 18, bold=True)


        self.SHAPE_LIST = ["rect", "square", "big_sq", "diamond", "hexagon", "trapezoid", "small_rect", "pentagon", "parallelo"]
        self.SHAPE_DATA = {
            "rect": (100, 210, 255), "square": (255, 220, 100), "big_sq": (255, 100, 100),
            "diamond": (180, 130, 255), "hexagon": (120, 230, 150), "trapezoid": (255, 160, 100),
            "small_rect": (150, 150, 170), "pentagon": (100, 180, 180), "parallelo": (230, 130, 180)
        }


        self.game_mode = "CLASSIC"
        self.floor_y = HEIGHT - 100


        self.cam_x, self.cam_y = 0, 0
        self.zoom, self.target_zoom = 1.0, 1.0


    def reset(self, game_mode="CLASSIC"):
        self.game_mode = game_mode
        self.space = pymunk.Space()
        self.space.gravity = (0, 900)


        self.floor_limit = 1000 
        self.floor_body = pymunk.Body(body_type=pymunk.Body.KINEMATIC) # 진동 부여를 위해 KINEMATIC 변경
        self.floor_body.position = (WIDTH/2, self.floor_y)
        self.floor_shape = pymunk.Segment(self.floor_body, (-self.floor_limit, 0), (self.floor_limit, 0), 20)
        self.floor_shape.friction = 1.0
        self.space.add(self.floor_body, self.floor_shape)


        self.blocks = []
        self.current_score = 0
        self.next_type = random.choice(self.SHAPE_LIST)


        self.cam_x, self.cam_y = 0, 0
        self.zoom, self.target_zoom = 0.8, 0.8 


        return self._get_state()


    def _get_state(self):
        start_x, end_x = -400, 1600 
        intervals = 40
        step_size = (end_x - start_x) // intervals
        heightmap = [self.floor_y] * intervals


        cluster = self.find_grounded_cluster()
        for body in cluster:
            bx = body.position.x
            by = body.position.y
            if start_x <= bx < end_x:
                idx = int((bx - start_x) // step_size)
                if 0 <= idx < intervals:
                    if by < heightmap[idx]:
                        heightmap[idx] = by


        state_heights = [max(0, int(self.floor_y - h)) for h in heightmap]


        block_one_hot = [0.0] * len(self.SHAPE_LIST)
        if self.next_type in self.SHAPE_LIST:
            block_idx = self.SHAPE_LIST.index(self.next_type)
            block_one_hot[block_idx] = 1.0


        return np.array(state_heights + block_one_hot, dtype=np.float32)


    def world_to_screen(self, pos):
        return ((pos[0] + self.cam_x - WIDTH/2) * self.zoom + WIDTH/2, 
                (pos[1] + self.cam_y - HEIGHT/2) * self.zoom + HEIGHT/2)


    def apply_earthquake_test(self, duration_steps=40, magnitude=120.0):
        """
        지면을 진동시켜 내진성을 테스트합니다.
        타워가 무너지지 않고 견딘 시간만큼 보상을 제공합니다.
        """
        initial_score = self.calculate_score()
        if initial_score <= 0:
            return 0.0


        survived_steps = 0
        for step_idx in range(duration_steps):
            # 지면에 좌우 왕복 속도 적용 (지진 진동)
            vel_x = magnitude if (step_idx % 4 < 2) else -magnitude
            self.floor_body.velocity = (vel_x, 0)
            
            self.space.step(1.0 / FPS)
            
            # 높이 유지 판정 (초기 높이의 80% 이상 유지 시 성공)
            current_score = self.calculate_score()
            if current_score >= initial_score * 0.8:
                survived_steps += 1
            else:
                break
                
        # 지진 종료 후 지면 원상 복구
        self.floor_body.velocity = (0, 0)
        
        # 지속 보상: 오랫동안 견딜수록 비례 보상
        return survived_steps * 0.4


    def step(self, action, current_episode=0, current_epsilon=1.0, is_infinite=False):
        x_idx, angle_idx, block_idx = action


        target_x = -400 + (x_idx * 50) + 25 
        target_angle = angle_idx * (math.pi / 4) 


        if self.game_mode == "ENGINEER":
            block_type = self.SHAPE_LIST[block_idx]
        else:
            block_type = self.next_type
            self.next_type = random.choice(self.SHAPE_LIST)


        vertices = self.get_vertices(block_type)


        temp_body = pymunk.Body(body_type=pymunk.Body.STATIC)
        temp_body.position = (target_x, 100)
        temp_body.angle = target_angle
        temp_shape = pymunk.Poly(temp_body, vertices)


        is_overlapping = False
        for _, existing_shape, _ in self.blocks:
            if temp_shape.cache_bb().intersects(existing_shape.cache_bb()):
                is_overlapping = True
                break


        if is_overlapping:
            reward = -5.0
            done = True
            return self._get_state(), reward, done


        new_body = pymunk.Body(1.2, pymunk.moment_for_poly(1.2, vertices))
        new_body.position = (target_x, 100)
        new_body.angle = target_angle
        new_shape = pymunk.Poly(new_body, vertices)
        new_shape.friction = 0.9
        self.space.add(new_body, new_shape)
        self.blocks.append((new_body, new_shape, self.SHAPE_DATA[block_type]))


        done = False
        peak_score = self.current_score


        if self.headless:
            for _ in range(30): 
                self.space.step(2.5 / FPS)
                current_mid_score = self.calculate_score()
                if current_mid_score > peak_score:
                    peak_score = current_mid_score
                for body, _, _ in self.blocks:
                    if body.position.y > self.floor_y + 150:
                        done = True
                        break
                if done: break
        else:
            for _ in range(200):
                self.space.step(1 / FPS)
                current_mid_score = self.calculate_score()
                if current_mid_score > peak_score:
                    peak_score = current_mid_score


                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        pygame.quit()
                        sys.exit()


                pygame.event.pump()
                keys = pygame.key.get_pressed()


                cam_speed = 20 / self.zoom
                if keys[pygame.K_w]: self.cam_y += cam_speed
                if keys[pygame.K_s]: self.cam_y -= cam_speed
                if keys[pygame.K_a]: self.cam_x += cam_speed
                if keys[pygame.K_d]: self.cam_x -= cam_speed


                self.target_zoom = 0.3 if (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) else 0.8
                self.zoom += (self.target_zoom - self.zoom) * 0.1


                self._render_scene(current_episode, current_epsilon, is_infinite)
                self.clock.tick(FPS)


                for body, _, _ in self.blocks:
                    if body.position.y > self.floor_y + 150:
                        done = True
                        break
                if done: break


        final_score = self.calculate_score()
        reward = 0.0


        # (A) 높이 상승 보상
        height_gain = max(0, final_score - self.current_score)
        reward += height_gain * 10.0


        # (B) 타워 안착 성공 보상
        grounded_cluster = self.find_grounded_cluster()
        if new_body in grounded_cluster:
            reward += 2.0
        else:
            reward -= 3.0


        # (C) 중심축 정렬 보상
        center_dev = abs(new_body.position.x - 600) / 100.0
        reward -= center_dev * 0.5


        # (D) 지진 시뮬레이션 및 내진 지속 보상
        if final_score > 3 and not done:
            eq_reward = self.apply_earthquake_test(duration_steps=30, magnitude=100.0)
            reward += eq_reward


        # (E) 지진 후 타워 붕괴 패널티
        post_eq_score = self.calculate_score()
        height_loss = max(0, peak_score - post_eq_score)
        if height_loss > 0:
            reward -= height_loss * 15.0


        # (F) 종료 상태 패널티
        if done:
            reward -= 10.0


        self.current_score = post_eq_score
        return self._get_state(), reward, done


    def _render_scene(self, current_episode, current_epsilon, is_infinite=False):
        self.screen.fill((230, 232, 240))


        f_start = self.world_to_screen((-400, self.floor_y))
        f_end = self.world_to_screen((1600, self.floor_y))
        pygame.draw.line(self.screen, (50, 52, 65), f_start, f_end, max(1, int(20 * self.zoom)))


        cluster = self.find_grounded_cluster()
        for body, shape, color in self.blocks:
            ps = [self.world_to_screen(v.rotated(body.angle) + body.position) for v in shape.get_vertices()]
            pygame.draw.polygon(self.screen, color, ps)
            edge_color = (0, 255, 180) if body in cluster else (50, 50, 60)
            pygame.draw.polygon(self.screen, edge_color, ps, max(1, int(2.5 * self.zoom)))


        pygame.draw.rect(self.screen, (255, 255, 255), (10, 10, 560, 145), border_radius=8)
        pygame.draw.rect(self.screen, (190, 195, 210), (10, 10, 560, 145), width=2, border_radius=8)


        if is_infinite:
            status_tag = f"👑 [자율 정석 발명 완수] 진화형 AI 명예의 전당"
        else:
            status_tag = f"📊 [{self.game_mode} Sandbox] Episode: {current_episode:,} / 100,000"


        lines = [
            status_tag,
            f"📐 현재 탑 최고도: {self.calculate_score()}m  (Exploration: {current_epsilon:.2%})",
            f"🔮 AI가 시각 인지 중인 자재: {self.next_type.upper() if self.game_mode == 'CLASSIC' else 'AI 실시간 선택'}",
            f"🎮 카메라 핸들링: [W,A,S,D] 드래그 가능 | [Shift] 축소 부스터"
        ]


        for i, line in enumerate(lines):
            text_surface = self.font.render(line, True, (50, 50, 60))
            self.screen.blit(text_surface, (25, 18 + (i * 24)))


        pygame.display.flip()


    def get_vertices(self, shape_type, size=1.4):
        s = size
        if shape_type == "rect": return [(-80*s, -20*s), (80*s, -20*s), (80*s, 20*s), (-80*s, 20*s)]
        if shape_type == "square": return [(-35*s, -35*s), (35*s, -35*s), (35*s, 35*s), (-35*s, 35*s)]
        if shape_type == "big_sq": return [(-60*s, -60*s), (60*s, -60*s), (60*s, 60*s), (-60*s, 60*s)]
        if shape_type == "diamond": return [(0, -55*s), (45*s, 0), (0, 55*s), (-45*s, 0)]
        if shape_type == "hexagon": return [(math.cos(math.radians(i*60))*50*s, math.sin(math.radians(i*60))*50*s) for i in range(6)]
        if shape_type == "trapezoid": return [(-35*s, -30*s), (35*s, -30*s), (65*s, 30*s), (-65*s, 30*s)]
        if shape_type == "small_rect": return [(-45*s, -15*s), (45*s, -15*s), (45*s, 15*s), (-45*s, 15*s)]
        if shape_type == "pentagon": return [(math.cos(math.radians(i*72-90))*45*s, math.sin(math.radians(i*72-90))*45*s) for i in range(5)]
        if shape_type == "parallelo": return [(-55*s, -25*s), (25*s, -25*s), (55*s, 25*s), (-25*s, 25*s)]
        return [(-30*s,-30*s), (30*s,-30*s), (30*s,30*s), (-30*s,30*s)]


    def find_grounded_cluster(self):
        if not self.blocks: return []
        bodies = [b[0] for b in self.blocks]
        adj = {body: [] for body in bodies}
        for i in range(len(self.blocks)):
            for j in range(i + 1, len(self.blocks)):
                if self.blocks[i][1].cache_bb().intersects(self.blocks[j][1].cache_bb()):
                    b1, b2 = self.blocks[i][0], self.blocks[j][0]
                    adj[b1].append(b2); adj[b2].append(b1)
        grounded_seeds = []
        for body, shape, _ in self.blocks:
            if shape.cache_bb().intersects(self.floor_shape.cache_bb()):
                grounded_seeds.append(body)
        if not grounded_seeds: return []
        visited = set()
        stack = list(grounded_seeds)
        while stack:
            curr = stack.pop()
            if curr not in visited:
                visited.add(curr)
                for neighbor in adj.get(curr, []):
                    if neighbor not in visited: stack.append(neighbor)
        return list(visited)


    def calculate_score(self):
        cluster = self.find_grounded_cluster()
        if not cluster: return 0
        highest_y = min([b.position.y for b in cluster])
        return max(0, int((self.floor_y - highest_y) / 10))




# ==============================================================================
# [프로그램 2] 신경망 및 학습 루프
# ==============================================================================
class QNetwork(nn.Module):
    def __init__(self, input_dim, output_dim):
        super(QNetwork, self).__init__()
        self.fc = nn.Sequential(
            nn.Linear(input_dim, 512), 
            nn.ReLU(),
            nn.Linear(512, 512),
            nn.ReLU(),
            nn.Linear(512, output_dim)
        )
    def forward(self, x):
        return self.fc(x)


NUM_X = 40
NUM_ANGLE = 8  
NUM_BLOCKS = 9


def index_to_action(action_idx, mode="CLASSIC"):
    if mode == "ENGINEER":
        x_idx = action_idx // (NUM_ANGLE * NUM_BLOCKS)
        rem = action_idx % (NUM_ANGLE * NUM_BLOCKS)
        angle_idx = rem // NUM_BLOCKS
        block_idx = rem % NUM_BLOCKS
        return [x_idx, angle_idx, block_idx]
    else:
        x_idx = action_idx // NUM_ANGLE
        angle_idx = action_idx % NUM_ANGLE
        return [x_idx, angle_idx, 0]


def environment_worker(worker_id, task_queue, result_queue, game_mode):
    env = PhysicsGameEnv(headless=True)
    total_actions = (NUM_X * NUM_ANGLE * NUM_BLOCKS) if game_mode == "ENGINEER" else (NUM_X * NUM_ANGLE)


    while True:
        task = task_queue.get()
        if task is None: 
            break
        cmd, epi_num, eps, q_net_state = task
        local_net = QNetwork(input_dim=49, output_dim=total_actions)
        if q_net_state is not None:
            local_net.load_state_dict(q_net_state)


        state = env.reset(game_mode=game_mode)
        done = False
        episode_data = []


        while not done:
            if random.random() < eps:
                action_idx = random.randint(0, total_actions - 1)
            else:
                with torch.no_grad():
                    state_t = torch.FloatTensor(state).unsqueeze(0)
                    q_values = local_net(state_t)
                    action_idx = torch.argmax(q_values).item()


            action = index_to_action(action_idx, mode=game_mode)
            next_state, reward, done = env.step(action)
            episode_data.append((state, action_idx, reward, next_state, done))
            state = next_state


        final_score = env.current_score
        result_queue.put((episode_data, final_score))


def train_ai():
    print("="*50)
    print(" 🏛️  GRAVITY STACK AI SYSTEM v6.5 (Earthquake Resistant)")
    print("="*50)
    print(" [1] CLASSIC 모드  (확장 평지에서 자재를 보고 정석 독학)")
    print(" [2] ENGINEER 모드 (확장 평지에서 자재 직접 골라 피라미드 독학)")
    print("-"*50)


    user_choice = input(" 👉 원하시는 모드의 번호를 입력하세요 (1 또는 2): ").strip()
    if user_choice == "2":
        selected_mode = "ENGINEER"
        total_actions = NUM_X * NUM_ANGLE * NUM_BLOCKS 
    else:
        selected_mode = "CLASSIC"
        total_actions = NUM_X * NUM_ANGLE             


    q_net = QNetwork(input_dim=49, output_dim=total_actions)
    target_q_net = QNetwork(input_dim=49, output_dim=total_actions)
    target_q_net.load_state_dict(q_net.state_dict())
    target_q_net.eval()


    if os.path.exists(MODEL_FILENAME):
        load_choice = input(f"💾 기존 모델 파일('{MODEL_FILENAME}')을 발견했습니다. 불러오시겠습니까? (y/n): ").strip().lower()
        if load_choice == 'y':
            q_net.load_state_dict(torch.load(MODEL_FILENAME))
            target_q_net.load_state_dict(q_net.state_dict())
            print("✅ 저장된 모델을 불러왔습니다!")


    NUM_WORKERS = 8  
    episodes = 100000           
    print(f"\n🚀 [{selected_mode} Sandbox] 8코어 멀티프로세싱 안정화 프로세스 가동.")


    MONITOR_TARGETS = [1, 100, 1000, 5000, 20000, 50000, 100000]


    discount_factor = 0.99
    epsilon = 0.9
    epsilon_decay = 0.99994    
    min_epsilon = 0.015  


    optimizer = optim.Adam(q_net.parameters(), lr=0.0003)
    loss_fn = nn.MSELoss()
    memory = collections.deque(maxlen=30000) 


    task_queues = [mp.Queue() for _ in range(NUM_WORKERS)]
    result_queue = mp.Queue()


    processes = []
    for w_id in range(NUM_WORKERS):
        p = mp.Process(target=environment_worker, args=(w_id, task_queues[w_id], result_queue, selected_mode))
        p.start()
        processes.append(p)


    recent_scores = []
    max_score_overall = 0
    epi_counter = 1
    train_step_count = 0
    start_time = time.time()


    try:
        for w_id in range(NUM_WORKERS):
            while epi_counter in MONITOR_TARGETS:
                epi_counter += 1
            task_queues[w_id].put(("RUN", epi_counter, epsilon, q_net.state_dict()))
            epi_counter += 1


        current_tracked_epi = 1


        while current_tracked_epi <= episodes:


            if current_tracked_epi in MONITOR_TARGETS:
                torch.save(q_net.state_dict(), MODEL_FILENAME)


                if current_tracked_epi == 100000:
                    print(f"\n🏆 🎉 [ 👑 대자연의 승리: 100,000판 내진 타워 독학 완수! ] 🎉 🏆")
                    monitor_env = PhysicsGameEnv(headless=False)
                    show_count = 1


                    while True:
                        print(f"🎬 자율 진화형 AI 무한 빌딩 매치 #{show_count}번째 판...")
                        m_state = monitor_env.reset(game_mode=selected_mode)
                        m_done = False
                        while not m_done:
                            with torch.no_grad():
                                state_t = torch.FloatTensor(m_state).unsqueeze(0)
                                m_act_idx = torch.argmax(q_net(state_t)).item()
                            action = index_to_action(m_act_idx, mode=selected_mode)
                            m_state, _, m_done = monitor_env.step(action, current_episode=100000, current_epsilon=epsilon, is_infinite=True)


                        print(f"💥 #{show_count}번째 자율 타워 마감 (최종 스코어: {monitor_env.current_score}m)\n")
                        time.sleep(3)
                        show_count += 1


                print(f"\n📺 ────────── [ 🎪 {selected_mode} Sandbox 단계 : {current_tracked_epi:,}번째 판 ] ──────────")
                monitor_env = PhysicsGameEnv(headless=False)
                m_state = monitor_env.reset(game_mode=selected_mode)
                m_done = False
                while not m_done:
                    if random.random() < epsilon and current_tracked_epi <= 100:
                        m_act_idx = random.randint(0, total_actions - 1)
                    else:
                        with torch.no_grad():
                            state_t = torch.FloatTensor(m_state).unsqueeze(0)
                            m_act_idx = torch.argmax(q_net(state_t)).item()
                    action = index_to_action(m_act_idx, mode=selected_mode)
                    m_state, _, m_done = monitor_env.step(action, current_episode=current_tracked_epi, current_epsilon=epsilon)


                final_score = monitor_env.current_score
                recent_scores.append(final_score)
                if final_score > max_score_overall:
                    max_score_overall = final_score
                pygame.quit()


                current_tracked_epi += 1
                continue


            episode_data, final_score = result_queue.get()
            for trans in episode_data:
                memory.append(trans)
            recent_scores.append(final_score)
            if final_score > max_score_overall:
                max_score_overall = final_score


            if current_tracked_epi % 100 == 0 and len(recent_scores) > 0:
                avg_score = sum(recent_scores) / len(recent_scores)
                elapsed = time.time() - start_time
                print(f"📈 [판수: {current_tracked_epi:6,} / 100,000] 평균높이: {avg_score:4.1f}m | 최고기록: {max_score_overall:3}m | 탐색율: {epsilon:.2%} | 시간: {elapsed:.1f}초")
                recent_scores = []


            if len(memory) > 128:
                minibatch = random.sample(memory, 128)
                states_b = torch.FloatTensor([m[0] for m in minibatch])
                actions_b = torch.LongTensor([m[1] for m in minibatch]).unsqueeze(1)
                rewards_b = torch.FloatTensor([m[2] for m in minibatch])
                next_states_b = torch.FloatTensor([m[3] for m in minibatch])
                dones_b = torch.FloatTensor([m[4] for m in minibatch])


                current_q = q_net(states_b).gather(1, actions_b).squeeze()
                with torch.no_grad():
                    max_next_q = torch.max(target_q_net(next_states_b), dim=1)[0]
                    target_q = rewards_b + (1 - dones_b) * discount_factor * max_next_q


                loss = loss_fn(current_q, target_q)
                optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(q_net.parameters(), max_norm=1.0)
                optimizer.step()


                train_step_count += 1
                if train_step_count % 300 == 0:
                    target_q_net.load_state_dict(q_net.state_dict())


            epsilon = max(min_epsilon, epsilon * epsilon_decay)


            if epi_counter <= episodes:
                while epi_counter in MONITOR_TARGETS:
                    epi_counter += 1
                if epi_counter <= episodes:
                    for w_id in range(NUM_WORKERS):
                        if task_queues[w_id].empty():
                            task_queues[w_id].put(("RUN", epi_counter, epsilon, q_net.state_dict()))
                            break
                    epi_counter += 1


            current_tracked_epi += 1


    finally:
        torch.save(q_net.state_dict(), MODEL_FILENAME)
        print(f"\n💾 최종 모델 저장 완료: '{MODEL_FILENAME}'")
        for w_id in range(NUM_WORKERS):
            task_queues[w_id].put(None)
        for p in processes:
            p.join()
        print("✅ 자원 해제 완료.")


if __name__ == "__main__":
    mp.freeze_support()
    train_ai()