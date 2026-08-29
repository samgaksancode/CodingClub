import pygame
import math
import sys

pygame.init()

WIDTH, HEIGHT = 1280, 720
FPS = 60
WORLD_W, WORLD_H = 2400, 1600

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("외교 방탈출: Diplomatic Breach")
clock = pygame.time.Clock()

FONT_SMALL = pygame.font.SysFont("malgungothic", 16)
FONT = pygame.font.SysFont("malgungothic", 20)
FONT_BOLD = pygame.font.SysFont("malgungothic", 22, bold=True)
FONT_BIG = pygame.font.SysFont("malgungothic", 42, bold=True)
FONT_HUGE = pygame.font.SysFont("malgungothic", 64, bold=True)

BLACK = (15, 17, 20)
WHITE = (240, 240, 245)
GRAY = (120, 125, 135)
DARK_GRAY = (40, 45, 50)
WALL = (65, 70, 80)
WALL_EDGE = (140, 150, 165)
FLOOR = (28, 32, 38)
PLAYER_COLOR = (80, 160, 255)
DOOR_LOCKED_COLOR = (220, 90, 90)
DOOR_UNLOCKED_COLOR = (90, 210, 120)
DESK_COLOR = (110, 85, 60)
EXIT_COLOR = (255, 200, 50)

QUESTIONS = [
    (1, "UN 본부가 위치한 세계의 도시는 어디인가?", ["1. 제네바", "2. 뉴욕", "3. 비엔나", "4. 파리"], 2),
    (2, "국제사법재판소(ICJ)가 위치한 네덜란드의 도시는?", ["1. 암스테르담", "2. 헤이그", "3. 로테르담", "4. 위트레흐트"], 2),
    (3, "국가 간 외교 관계에 관한 대표적인 국제 협약은?", ["1. 제네바 협약", "2. 빈 협약", "3. 교토 의정서", "4. 파리 협정"], 2),
    (4, "유엔 안전보장이사회 상임이사국이 아닌 나라는?", ["1. 프랑스", "2. 독일", "3. 중국", "4. 러시아"], 2),
    (5, "EU 집행위원회가 위치한 도시는?", ["1. 프랑크푸르트", "2. 스트라스부르", "3. 브뤼셀", "4. 룩셈부르크"], 3),
    (6, "외교관의 주재국 형사 재판관할권 면제는?", ["1. 외교적 면책특권", "2. 사법관할권 유예", "3. 영사 재판권", "4. 치외법권적 보호"], 1),
    (7, "세계무역기구(WTO) 본부가 위치한 도시는?", ["1. 워싱턴 D.C.", "2. 런던", "3. 제네바", "4. 로마"], 3),
    (8, "자국민 보호와 통상 업무를 담당하는 사람은?", ["1. 대사", "2. 영사", "3. 공사", "4. 무관"], 2),
    (9, "2015년 체결된 전 지구적 기후변화 대응 협약은?", ["1. 몬트리올 의정서", "2. 교토 의정서", "3. 파리 협정", "4. 런던 협약"], 3),
    (10, "외교관을 파견하기 전 주재국 동의를 받는 절차는?", ["1. 아그레망", "2. 크레덴셜", "3. 페르소나 논그라타", "4. 데마르셰"], 1),
    (11, "국제연합(UN)의 창설 연도는?", ["1. 1919년", "2. 1945년", "3. 1950년", "4. 1970년"], 2),
    (12, "ASEAN 본부가 위치한 국가는?", ["1. 인도네시아", "2. 태국", "3. 싱가포르", "4. 말레이시아"], 1),
    (13, "OECD 본부가 위치한 도시는?", ["1. 베를린", "2. 파리", "3. 로마", "4. 마드리드"], 2),
    (14, "[현관 암호 1번] NATO 본부가 있는 도시는?", ["1. 브뤼셀", "2. 런던", "3. 파리"], 1),
    (15, "[현관 암호 2번] ICC가 있는 곳은?", ["1. 파리", "2. 헤이그", "3. 뉴욕"], 2),
    (16, "[현관 암호 3번] UN의 최고 사법 기관은?", ["1. ICJ", "2. IMF", "3. WTO"], 1),
    (17, "[현관 암호 4번] 외교관 기피 인물 제도는?", ["1. 페르소나 논그라타", "2. 데탕트", "3. 베토"], 1),
    (18, "[현관 암호 5번] 냉전 완화를 뜻하는 용어는?", ["1. 비동맹", "2. 데탕트", "3. 봉쇄정책"], 2),
    (19, "[현관 암호 6번] 국제통화기금의 약칭은?", ["1. WB", "2. IMF", "3. WHO"], 2),
    (20, "[현관 암호 7번] 세계보건기구의 약칭은?", ["1. WHO", "2. WTO", "3. WIPO"], 1),
]
QUESTIONS = [{"id": i, "q": q, "options": o, "answer": a} for i, q, o, a in QUESTIONS]

def clamp(v, lo, hi): return max(lo, min(hi, v))
def distance(a, b): return math.hypot(a[0]-b[0], a[1]-b[1])
def normalize(x, y):
    d = math.hypot(x, y)
    return (x/d, y/d) if d else (0, 0)
def world_to_screen(pos): return int(pos[0]-camera[0]), int(pos[1]-camera[1])

def circle_rect_collision(x, y, r, rect):
    nx = clamp(x, rect.left, rect.right)
    ny = clamp(y, rect.top, rect.bottom)
    return (x-nx)**2 + (y-ny)**2 < r*r

def draw_text(surface, text, font, color, x, y, center=False):
    img = font.render(str(text), True, color)
    rect = img.get_rect()
    rect.center = (x, y) if center else rect.topleft
    if not center: rect.topleft = (x, y)
    surface.blit(img, rect)

walls, doors, desks = [], [], []

def add_wall(x, y, w, h): walls.append(pygame.Rect(x, y, w, h))

def create_map():
    walls.clear(); doors.clear(); desks.clear()
    for data in [(0,0,WORLD_W,40),(0,WORLD_H-40,WORLD_W,40),(0,0,40,WORLD_H),(WORLD_W-40,0,40,WORLD_H),
                 (400,40,40,500),(400,700,40,500),(900,40,40,400),(900,600,40,600),
                 (1400,200,40,800),(1900,40,40,500),(1900,700,40,500),
                 (440,500,460,40),(940,300,460,40),(940,900,460,40),(1440,600,460,40)]:
        add_wall(*data)
    door_data = [
        (370,250,30,60,1),(370,900,30,60,2),(650,470,60,30,3),(870,200,30,60,4),
        (870,750,30,60,5),(1150,270,60,30,6),(1150,870,60,30,7),(1370,400,30,60,8),
        (1370,800,30,60,9),(1650,170,60,30,10),(1650,570,60,30,11),
        (2100,300,30,60,12),(2100,900,30,60,13)]
    for x,y,w,h,qid in door_data:
        doors.append({"rect":pygame.Rect(x,y,w,h),"qid":qid,"is_open":False})
    for x,y,qid in [(200,200,14),(200,1300,15),(700,200,16),(700,1300,17),(1200,200,18),(1700,200,19),(1700,1300,20)]:
        desks.append({"rect":pygame.Rect(x,y,60,45),"qid":qid,"searched":False})

class Player:
    def __init__(self): self.reset()
    def reset(self): self.x,self.y,self.radius,self.speed,self.angle=100,100,18,240,0
    def collides(self,x,y):
        return any(circle_rect_collision(x,y,self.radius,r) for r in walls) or any(not d["is_open"] and circle_rect_collision(x,y,self.radius,d["rect"]) for d in doors)
    def update(self,dt):
        k=pygame.key.get_pressed()
        dx,dy=int(k[pygame.K_d])-int(k[pygame.K_a]),int(k[pygame.K_s])-int(k[pygame.K_w])
        dx,dy=normalize(dx,dy)
        nx=self.x+dx*self.speed*dt
        ny=self.y+dy*self.speed*dt
        if not self.collides(nx,self.y): self.x=nx
        if not self.collides(self.x,ny): self.y=ny
        mx,my=pygame.mouse.get_pos()
        self.angle=math.atan2(my-HEIGHT/2,mx-WIDTH/2)
    def draw(self,s):
        x,y=world_to_screen((self.x,self.y))
        pygame.draw.circle(s,PLAYER_COLOR,(x,y),self.radius)
        pygame.draw.circle(s,WHITE,(x,y),self.radius,2)
        pygame.draw.line(s,WHITE,(x,y),(x+math.cos(self.angle)*24,y+math.sin(self.angle)*24),3)

create_map()
player=Player()
camera=[0.0,0.0]
exit_rect=pygame.Rect(WORLD_W-180,WORLD_H-180,100,70)
active_quiz=None
quiz_target=None
quiz_kind=None
digits=["?"]*7
correct_password="1211221"
input_buffer=""
terminal=False
cleared=False
message="WASD 이동 | E 상호작용 | R 처음부터"
message_timer=300

def update_camera():
    camera[0]=clamp(camera[0]+(player.x-WIDTH/2-camera[0])*0.12,0,WORLD_W-WIDTH)
    camera[1]=clamp(camera[1]+(player.y-HEIGHT/2-camera[1])*0.12,0,WORLD_H-HEIGHT)

def get_question(qid): return next((q for q in QUESTIONS if q["id"]==qid),None)

def interact():
    global active_quiz,quiz_target,quiz_kind,terminal,message,message_timer
    for d in doors:
        if distance((player.x,player.y),d["rect"].center)<85:
            if d["is_open"]: message="이미 열린 문입니다."; message_timer=90
            else: active_quiz=get_question(d["qid"]); quiz_target=d; quiz_kind="door"
            return
    for d in desks:
        if distance((player.x,player.y),d["rect"].center)<95:
            if d["searched"]: message="이미 조사한 서류입니다."; message_timer=90
            else: active_quiz=get_question(d["qid"]); quiz_target=d; quiz_kind="desk"
            return
    if distance((player.x,player.y),exit_rect.center)<110:
        if "?" in digits: message="아직 모든 암호를 찾지 못했습니다."; message_timer=120
        else: terminal=True

def answer(n):
    global active_quiz,quiz_target,quiz_kind,message,message_timer
    if n==active_quiz["answer"]:
        if quiz_kind=="door": quiz_target["is_open"]=True; message="정답! 문이 열렸습니다."
        else:
            quiz_target["searched"]=True
            idx=active_quiz["id"]-14
            digits[idx]=str(active_quiz["answer"])
            message=f"정답! 암호 {idx+1}번째 숫자를 찾았습니다."
    else: message="틀렸습니다. 다시 도전하세요."
    message_timer=150
    active_quiz=quiz_target=quiz_kind=None

def reset_game():
    global active_quiz,quiz_target,quiz_kind,digits,input_buffer,terminal,cleared,message,message_timer
    create_map(); player.reset(); camera[0]=camera[1]=0
    active_quiz=quiz_target=quiz_kind=None
    digits=["?"]*7; input_buffer=""; terminal=False; cleared=False
    message="WASD 이동 | E 상호작용 | R 처음부터"; message_timer=300

def draw_world(s):
    s.fill(FLOOR)
    for x in range(int(camera[0]//80)*80,int(camera[0]+WIDTH)+80,80):
        pygame.draw.line(s,(35,40,48),(int(x-camera[0]),0),(int(x-camera[0]),HEIGHT))
    for y in range(int(camera[1]//80)*80,int(camera[1]+HEIGHT)+80,80):
        pygame.draw.line(s,(35,40,48),(0,int(y-camera[1])),(WIDTH,int(y-camera[1])))
    for w in walls:
        r=pygame.Rect(int(w.x-camera[0]),int(w.y-camera[1]),w.width,w.height)
        pygame.draw.rect(s,WALL,r); pygame.draw.rect(s,WALL_EDGE,r,2)
    for d in doors:
        a=d["rect"]; r=pygame.Rect(int(a.x-camera[0]),int(a.y-camera[1]),a.width,a.height)
        pygame.draw.rect(s,DOOR_UNLOCKED_COLOR if d["is_open"] else DOOR_LOCKED_COLOR,r)
        pygame.draw.rect(s,WHITE,r,2); draw_text(s,"OPEN" if d["is_open"] else d["qid"],FONT_SMALL,WHITE,r.centerx,r.centery,True)
    for d in desks:
        a=d["rect"]; r=pygame.Rect(int(a.x-camera[0]),int(a.y-camera[1]),a.width,a.height)
        pygame.draw.rect(s,GRAY if d["searched"] else DESK_COLOR,r); pygame.draw.rect(s,WHITE,r,1)
        draw_text(s,"서류",FONT_SMALL,WHITE,r.centerx,r.centery,True)
    r=pygame.Rect(int(exit_rect.x-camera[0]),int(exit_rect.y-camera[1]),exit_rect.width,exit_rect.height)
    pygame.draw.rect(s,EXIT_COLOR,r); pygame.draw.rect(s,WHITE,r,3)
    draw_text(s,"EXIT",FONT_BOLD,BLACK,r.centerx,r.centery,True)
    player.draw(s)

def draw_hud(s):
    draw_text(s,"WASD 이동 / E 상호작용",FONT_SMALL,WHITE,20,20)
    draw_text(s,"현관 암호: "+" ".join(digits),FONT_BOLD,WHITE,WIDTH-300,20)
    if message_timer>0:
        box=pygame.Rect(180,HEIGHT-70,WIDTH-360,45)
        pygame.draw.rect(s,DARK_GRAY,box); pygame.draw.rect(s,WHITE,box,1)
        draw_text(s,message,FONT,WHITE,box.centerx,box.centery,True)

def draw_quiz(s):
    ov=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); ov.fill((0,0,0,185)); s.blit(ov,(0,0))
    box=pygame.Rect(140,90,WIDTH-280,HEIGHT-180)
    pygame.draw.rect(s,(45,50,60),box); pygame.draw.rect(s,WHITE,box,3)
    draw_text(s,f"외교 문제 {active_quiz['id']}",FONT_BOLD,EXIT_COLOR,box.x+30,box.y+25)
    draw_text(s,active_quiz["q"],FONT_BOLD,WHITE,box.centerx,box.y+95,True)
    for i,opt in enumerate(active_quiz["options"]):
        r=pygame.Rect(box.x+70,box.y+160+i*70,box.width-140,50)
        pygame.draw.rect(s,(70,75,90),r); pygame.draw.rect(s,WHITE,r,1)
        draw_text(s,opt,FONT,WHITE,r.x+20,r.y+13)
    draw_text(s,"숫자 키로 답 선택 / ESC 취소",FONT_SMALL,GRAY,box.centerx,box.bottom-35,True)

def draw_terminal(s):
    ov=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); ov.fill((0,0,0,190)); s.blit(ov,(0,0))
    box=pygame.Rect(300,200,WIDTH-600,300)
    pygame.draw.rect(s,(45,50,60),box); pygame.draw.rect(s,EXIT_COLOR,box,3)
    draw_text(s,"현관 보안 시스템",FONT_BIG,EXIT_COLOR,box.centerx,box.y+55,True)
    draw_text(s,"7자리 암호를 입력하세요",FONT,WHITE,box.centerx,box.y+125,True)
    draw_text(s,input_buffer or "_",FONT_HUGE,WHITE,box.centerx,box.y+205,True)
    draw_text(s,"BACKSPACE 삭제 / ENTER 확인 / ESC 취소",FONT_SMALL,GRAY,box.centerx,box.bottom-30,True)

def draw_clear(s):
    ov=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); ov.fill((0,0,0,210)); s.blit(ov,(0,0))
    draw_text(s,"MISSION COMPLETE",FONT_HUGE,DOOR_UNLOCKED_COLOR,WIDTH//2,HEIGHT//2-70,True)
    draw_text(s,"외교 시설 탈출 성공",FONT_BIG,WHITE,WIDTH//2,HEIGHT//2+15,True)
    draw_text(s,"R 키를 눌러 다시 시작",FONT,GRAY,WIDTH//2,HEIGHT//2+85,True)

running=True
while running:
    dt=clock.tick(FPS)/1000.0
    for e in pygame.event.get():
        if e.type==pygame.QUIT: running=False
        elif e.type==pygame.KEYDOWN:
            if cleared:
                if e.key==pygame.K_r: reset_game()
                continue
            if active_quiz:
                if e.key in (pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4): answer(int(e.unicode))
                elif e.key==pygame.K_ESCAPE: active_quiz=quiz_target=quiz_kind=None
                continue
            if terminal:
                if e.key==pygame.K_ESCAPE: terminal=False
                elif e.key==pygame.K_BACKSPACE: input_buffer=input_buffer[:-1]
                elif e.key==pygame.K_RETURN:
                    if input_buffer==correct_password: cleared=True; terminal=False
                    else: message="암호가 틀렸습니다."; message_timer=150; terminal=False
                elif e.unicode.isdigit() and len(input_buffer)<7: input_buffer+=e.unicode
                continue
            if e.key==pygame.K_e: interact()
            elif e.key==pygame.K_r: reset_game()
    if not cleared and not active_quiz and not terminal: player.update(dt); update_camera()
    if message_timer>0: message_timer-=1
    draw_world(screen); draw_hud(screen)
    if active_quiz: draw_quiz(screen)
    if terminal: draw_terminal(screen)
    if cleared: draw_clear(screen)
    pygame.display.flip()

pygame.quit()
sys.exit()
