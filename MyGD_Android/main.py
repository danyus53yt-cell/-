import os
import socket
import threading
import pygame

pygame.init()
pygame.mixer.init()

W, H, FPS, TS = 900, 600, 60, 40
GY, CY = H - 100, 60
NET_PORT = 5555

screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.FULLSCREEN) if "ANDROID_ARGUMENT" in os.environ else pygame.display.set_mode((W, H))
pygame.display.set_caption("My Geometry Dash")
clock = pygame.time.Clock()

f_big = pygame.font.SysFont("arial", 40, bold=True)
f_med = pygame.font.SysFont("arial", 22, bold=True)
f_sm = pygame.font.SysFont("arial", 16, bold=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RES_DIR = os.path.join(BASE_DIR, "Resourses")
os.makedirs(RES_DIR, exist_ok=True)
SAVE_FILE = os.path.join(RES_DIR, "save.txt")

def load_custom_png():
    for name in ("player.png", "cube.png", "icon.png"):
        p = os.path.join(RES_DIR, name)
        if os.path.exists(p):
            img = pygame.image.load(p).convert_alpha()
            pygame.display.set_icon(img)
            return pygame.transform.smoothscale(img, (TS, TS))
    for fn in os.listdir(RES_DIR):
        low = fn.lower()
        if low.endswith(".png") and low not in ("spike.png", "block.png", "bg.png"):
            img = pygame.image.load(os.path.join(RES_DIR, fn)).convert_alpha()
            pygame.display.set_icon(img)
            return pygame.transform.smoothscale(img, (TS, TS))
    return None

def load_img(fn, sz, col, spike=False):
    p = os.path.join(RES_DIR, fn)
    if os.path.exists(p):
        return pygame.transform.smoothscale(pygame.image.load(p).convert_alpha(), sz)
    s = pygame.Surface(sz, pygame.SRCALPHA)
    w, h = sz
    if spike:
        pygame.draw.polygon(s, col, ((0, h), (w // 2, 0), (w, h)))
    else:
        s.fill(col)
        pygame.draw.rect(s, (255, 255, 255), (0, 0, w, h), 2)
    return s

custom_png = load_custom_png()
bg_img = load_img("bg.png", (W, H), (20, 20, 45))
sp_img = load_img("spike.png", (TS, TS), (255, 50, 50), True)
bl_img = load_img("block.png", (TS, TS), (50, 150, 255))
mus_p = os.path.join(RES_DIR, "music.mp3")
if os.path.exists(mus_p):
    pygame.mixer.music.load(mus_p)

SHOP_STATE = {"coins": 15, "skin": 0, "color": 0, "unlocked": {0, 1}}
SAVED_LEVELS = dict()

SKIN_NAMES = ("Мой PNG", "Классика", "Крипер", "Амогус", "Кот", "Ниндзя")
SKIN_PRICES = (0, 0, 5, 10, 12, 15)
PALETTE = (
    ("Жёлтый", (255, 220, 0)),
    ("Голубой", (0, 210, 255)),
    ("Зелёный", (50, 230, 90)),
    ("Розовый", (255, 90, 180)),
    ("Красный", (255, 60, 60)),
    ("Фиолет", (170, 80, 255)),
)

def load_all_saves():
    SAVED_LEVELS.clear()
    if not os.path.exists(SAVE_FILE):
        return
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
        if len(lines) >= 4:
            SHOP_STATE["coins"] = int(lines[0])
            SHOP_STATE["skin"] = int(lines[1])
            SHOP_STATE["color"] = int(lines[2])
            unl = set()
            for x in lines[3].split(","):
                if x.strip().isdigit():
                    unl.add(int(x.strip()))
            if unl:
                SHOP_STATE["unlocked"] = unl
        for line in lines[4:]:
            if line.startswith("LVL:"):
                parts = line.split(":", 2)
                if len(parts) == 3:
                    grid = dict()
                    if parts[2]:
                        for item in parts[2].split(";"):
                            p = item.split(",")
                            if len(p) == 4:
                                grid[(int(p[0]), int(p[1]))] = (p[2], int(p[3]))
                    SAVED_LEVELS[parts[1]] = grid
    except Exception:
        pass

def write_all_saves():
    unl = ",".join(str(x) for x in sorted(SHOP_STATE["unlocked"]))
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        f.write(f"{SHOP_STATE['coins']}\n{SHOP_STATE['skin']}\n{SHOP_STATE['color']}\n{unl}\n")
        for lvl_name, grid in SAVED_LEVELS.items():
            items_str = list()
            for (c, r), val in grid.items():
                k, rot = val if isinstance(val, tuple) else (val, 0)
                items_str.append(f"{c},{r},{k},{rot}")
            f.write(f"LVL:{lvl_name}:{';'.join(items_str)}\n")

load_all_saves()

def build_cube_surf(skin_idx, col_idx):
    col = PALETTE[col_idx][1]
    if skin_idx == 0 and custom_png is not None:
        s = custom_png.copy()
        if col_idx != 0:
            tint = pygame.Surface((TS, TS), pygame.SRCALPHA)
            tint.fill((col[0], col[1], col[2], 70))
            s.blit(tint, (0, 0))
        return s

    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    if skin_idx == 4:
        pygame.draw.polygon(s, col, ((2, 14), (10, 2), (18, 12)))
        pygame.draw.polygon(s, col, ((38, 14), (30, 2), (22, 12)))
        pygame.draw.rect(s, col, (0, 10, TS, 30), border_radius=6)
        pygame.draw.rect(s, (255, 255, 255), (0, 10, TS, 30), 2, border_radius=6)
        pygame.draw.circle(s, (20, 20, 30), (12, 22), 3)
        pygame.draw.circle(s, (20, 20, 30), (28, 22), 3)
        pygame.draw.polygon(s, (255, 130, 160), ((17, 26), (23, 26), (20, 30)))
        return s

    s.fill(col)
    pygame.draw.rect(s, (255, 255, 255), (0, 0, TS, TS), 2)
    if skin_idx in (0, 1):
        pygame.draw.rect(s, (20, 20, 40), (8, 10, 8, 8))
        pygame.draw.rect(s, (20, 20, 40), (24, 10, 8, 8))
        pygame.draw.rect(s, (20, 20, 40), (10, 25, 20, 5))
    elif skin_idx == 2:
        pygame.draw.rect(s, (15, 15, 15), (7, 8, 9, 9))
        pygame.draw.rect(s, (15, 15, 15), (24, 8, 9, 9))
        pygame.draw.rect(s, (15, 15, 15), (15, 17, 10, 8))
        pygame.draw.rect(s, (15, 15, 15), (11, 22, 18, 10))
    elif skin_idx == 3:
        pygame.draw.rect(s, (140, 220, 255), (12, 8, 24, 13), border_radius=5)
        pygame.draw.rect(s, (255, 255, 255), (15, 10, 12, 4), border_radius=2)
        pygame.draw.rect(s, (20, 20, 35), (12, 8, 24, 13), 2, border_radius=5)
    elif skin_idx == 5:
        pygame.draw.rect(s, (25, 25, 35), (0, 0, TS, TS))
        pygame.draw.rect(s, col, (2, 10, 36, 10))
        pygame.draw.rect(s, (255, 255, 255), (9, 13, 7, 4))
        pygame.draw.rect(s, (255, 255, 255), (24, 13, 7, 4))
    return s

p_img = build_cube_surf(SHOP_STATE["skin"], SHOP_STATE["color"])
LVL_1 = (
    "                                                                                                    F ",
    "                                                M                                                   F ",
    "                                                B B B                                               F ",
    "                        B       O           B   B B B                     B B         M             F ",
    "        S       S       B   S   B       P   B   B B B       S S       B   B B   S S         S       F ",
)

LVL_2 = (
    "          H                                                 C                                       F ",
    "          H         B B B               B B                 C                                       F ",
    "          H           M                 B B                 C           B B                         F ",
    "          H                                         B B     C       O   B B         M               F ",
    "          H   B B               B B                 B B     C   B B B   B B         S               F ",
    "      S   H   B B       S       B B         S               C   B B B   B B     B B B       S       F ",
)

LVL_3 = (
    "          W >                                               < C                                     F ",
    "          W >     B B         B B                           < C                                     F ",
    "          W >     B B    M    B B         B B               < C                 O                   F ",
    "          W >                             B B               < C             B B B                   F ",
    "          W >   B B         B B                             < C     P     B B B B         M         F ",
    "      S   W >   B B         B B           S                 < C S   B   B B B B B       S S         F ",
)

LVL_4 = (
    "      H                     R   S   S   B B B       U                   W >               < C       F ",
    "      H     B B             R           B B B       U       B B         W >     B B       < C       F ",
    "      H     B B     S       R     M                 U       B B         W >     B B   M   < C       F ",
    "      H                     R                       U                   W >               < C       F ",
    "      H           B B B     R       B B B           U   S       S       W >   B B         < C   O   F ",
    "  S   H   S       B B B     R   S   B B B   S   S   U   B B   B B   S   W >   B B     S   < C B B B F ",
)

LEVELS = (
    ("1. Классика", (50, 140, 220), LVL_1),
    ("2. Кораблик", (220, 80, 140), LVL_2),
    ("3. Tidal Wave", (0, 190, 170), LVL_3),
    ("4. Bloodbath (Hard)", (210, 35, 45), LVL_4),
)

PORTALS = {"C": "cube", "H": "ship", "W": "wave", "R": "ball", "U": "ufo"}
P_COLS = {
    "C": (0, 220, 100),
    "H": (255, 100, 180),
    "W": (0, 210, 255),
    "R": (255, 60, 60),
    "U": (255, 150, 0),
    ">": (255, 140, 0),
    "<": (80, 160, 255),
}

class GameObj:
    def __init__(self, col, row, kind, rot=0):
        self.kind = kind
        self.rot = rot
        self.used = False
        self.x = float(450 + col * TS)
        self.y = float(GY - (row + 1) * TS)
        if kind == "S":
            if rot == 180:
                self.rect = pygame.Rect(int(self.x + 10), int(self.y), TS - 20, TS - 10)
            elif rot == 90:
                self.rect = pygame.Rect(int(self.x), int(self.y + 10), TS - 10, TS - 20)
            elif rot == 270:
                self.rect = pygame.Rect(int(self.x + 10), int(self.y + 10), TS - 10, TS - 20)
            else:
                self.rect = pygame.Rect(int(self.x + 10), int(self.y + 10), TS - 20, TS - 10)
        elif kind == "P":
            if rot == 180:
                self.rect = pygame.Rect(int(self.x + 4), int(self.y), TS - 8, 12)
            else:
                self.rect = pygame.Rect(int(self.x + 4), int(self.y + TS - 12), TS - 8, 12)
        else:
            self.rect = pygame.Rect(int(self.x), int(self.y), TS, TS)

    def move(self, dx):
        self.x += dx
        off = 0 if (self.kind == "S" and self.rot == 90) else 10 if self.kind == "S" else 4 if self.kind == "P" else 0
        self.rect.x = round(self.x + off)

def draw_obj(surf, kind, x, y, used=False, rot=0):
    if used and kind == "M":
        return
    if rot != 0 and (kind in ("B", "S", "P", "F") or kind in P_COLS):
        tmp = pygame.Surface((TS, TS), pygame.SRCALPHA)
        draw_obj(tmp, kind, 0, 0, used, 0)
        surf.blit(pygame.transform.rotate(tmp, rot), (x, y))
        return
    if kind == "B":
        surf.blit(bl_img, (x, y))
    elif kind == "S":
        surf.blit(sp_img, (x, y))
    elif kind == "O":
        pygame.draw.circle(surf, (255, 230, 0), (x + 20, y + 20), 14)
        pygame.draw.circle(surf, (255, 255, 255), (x + 20, y + 20), 16, 2)
    elif kind == "M":
        pygame.draw.circle(surf, (255, 200, 0), (x + 20, y + 20), 15)
        pygame.draw.circle(surf, (255, 255, 180), (x + 20, y + 20), 11, 2)
    elif kind == "P":
        pygame.draw.rect(surf, (255, 190, 0), (x + 4, y + 30, 32, 10), border_radius=4)
    elif kind == "F":
        pygame.draw.rect(surf, (80, 255, 120), (x + 10, y, 20, TS))
        pygame.draw.rect(surf, (255, 255, 255), (x + 10, y, 20, TS), 2)
    elif kind in P_COLS:
        pygame.draw.ellipse(surf, P_COLS.get(kind, (255, 255, 255)), (x + 6, y, 28, TS))
        pygame.draw.ellipse(surf, (255, 255, 255), (x + 6, y, 28, TS), 2)
        lbl = kind * 2 if kind in (">", "<") else kind
        t = f_sm.render(lbl, True, (0, 0, 0))
        surf.blit(t, (x + 20 - t.get_width() // 2, y + 20 - t.get_height() // 2))
class Player:
    def __init__(self):
        self.x, self.y = 160.0, float(GY - TS)
        self.rect = pygame.Rect(160, GY - TS, TS, TS)
        self.mode, self.vy, self.gd, self.ground, self.ang = "cube", 0.0, 1, False, 0.0
        self.trail = list()

    def update(self, objs, dt, tap, hold, spd):
        if tap:
            for o in objs:
                if o.kind == "O" and not o.used and self.rect.inflate(18, 18).colliderect(o.rect):
                    o.used, self.vy, self.ground, tap = True, -880.0 * self.gd, False, False
                    break

        if self.mode == "cube" and hold and self.ground:
            self.vy, self.ground = -900.0 * self.gd, False
        elif self.mode == "ball" and tap and self.ground:
            self.gd *= -1
            self.vy, self.ground = 260.0 * self.gd, False
        elif self.mode == "ufo" and tap:
            self.vy, self.ground = -620.0 * self.gd, False

        old_y = self.y
        if self.mode == "cube":
            self.vy += 3240.0 * self.gd * dt
            self.y += self.vy * dt
        elif self.mode == "ship":
            accel = (-1400.0 if hold else 1300.0) * self.gd
            self.vy = max(-420.0, min(420.0, self.vy + accel * dt))
            self.y += self.vy * dt
            self.ang = -self.vy * 0.08
        elif self.mode == "ball":
            self.vy += 2800.0 * self.gd * dt
            self.y += self.vy * dt
            self.ang = (self.ang - 480.0 * self.gd * dt) % 360
        elif self.mode == "ufo":
            self.vy += 2500.0 * self.gd * dt
            self.y += self.vy * dt
            self.ang = -self.vy * 0.03
        elif self.mode == "wave":
            self.vy = spd * (-1 if hold else 1) * self.gd
            self.y += self.vy * dt
            self.ang = 35 if hold else -35
            self.trail.append((float(self.rect.centerx), float(self.rect.centery)))

        self.trail = [(tx - spd * dt, ty) for tx, ty in self.trail if tx - spd * dt > -20]
        self.rect.y, self.ground = round(self.y), False

        if self.rect.bottom >= GY:
            self.rect.bottom, self.y = GY, float(GY - TS)
            if self.vy > 0:
                self.vy = 0.0
            if self.gd == 1:
                self.ground = True
        if self.rect.top <= CY:
            self.rect.top, self.y = CY, float(CY)
            if self.vy < 0:
                self.vy = 0.0
            if self.gd == -1:
                self.ground = True

        for o in objs:
            if not self.rect.colliderect(o.rect):
                continue
            if o.kind == "S":
                return "dead"
            if o.kind == "F":
                return "win"
            if o.kind == "M" and not o.used:
                o.used = True
                SHOP_STATE["coins"] += 1
                write_all_saves()
            elif o.kind == "P":
                self.vy, self.ground = -1150.0 * self.gd, False
            elif o.kind in PORTALS and self.mode != PORTALS[o.kind]:
                self.mode, self.gd = PORTALS[o.kind], 1
                self.trail.clear()
            elif o.kind == "B":
                if self.mode == "wave":
                    return "dead"
                if self.mode in ("ship", "ufo"):
                    if (old_y + TS) <= o.rect.top + 18:
                        self.rect.bottom, self.y = o.rect.top, float(o.rect.top - TS)
                        if self.vy > 0:
                            self.vy = 0.0
                    elif old_y >= o.rect.bottom - 18:
                        self.rect.top, self.y = o.rect.bottom, float(o.rect.bottom)
                        if self.vy < 0:
                            self.vy = 0.0
                    else:
                        return "dead"
                else:
                    if self.gd == 1 and self.vy >= 0 and (old_y + TS) <= o.rect.top + 14:
                        self.rect.bottom, self.y, self.vy, self.ground = o.rect.top, float(o.rect.top - TS), 0.0, True
                    elif self.gd == -1 and self.vy <= 0 and old_y >= o.rect.bottom - 14:
                        self.rect.top, self.y, self.vy, self.ground = o.rect.bottom, float(o.rect.bottom), 0.0, True
                    else:
                        return "dead"

        if self.mode == "cube":
            self.ang = (self.ang - 360.0 * self.gd * dt) % 360 if not self.ground else round(self.ang / 90) * 90
        return "alive"

    def draw(self, surf):
        if self.mode == "wave" and len(self.trail) > 1:
            pygame.draw.lines(surf, (0, 230, 255), False, self.trail, 5)
        s = pygame.Surface((TS, TS), pygame.SRCALPHA)
        if self.mode == "cube":
            s = p_img
        elif self.mode == "ship":
            pygame.draw.polygon(s, (255, 100, 180), ((4, 24), (36, 24), (28, 36), (10, 36)))
            s.blit(pygame.transform.smoothscale(p_img, (20, 20)), (10, 6))
        elif self.mode == "ball":
            pygame.draw.circle(s, (255, 70, 70), (20, 20), 18)
            pygame.draw.circle(s, (255, 255, 255), (20, 20), 18, 3)
            pygame.draw.line(s, (255, 255, 255), (4, 20), (36, 20), 3)
        elif self.mode == "ufo":
            pygame.draw.arc(s, (150, 240, 255), (8, 4, 24, 24), 0, 3.14, 3)
            pygame.draw.ellipse(s, (255, 150, 0), (2, 18, 36, 14))
        elif self.mode == "wave":
            pygame.draw.polygon(s, (0, 230, 255), ((6, 10), (36, 20), (6, 30)))
            pygame.draw.polygon(s, (255, 255, 255), ((6, 10), (36, 20), (6, 30)), 2)
        rot = pygame.transform.rotate(s, self.ang)
        surf.blit(rot, rot.get_rect(center=self.rect.center))
def draw_btn(surf, r, txt, col, mp):
    hov = r.collidepoint(mp)
    cr, cg, cb = col
    c = (min(255, cr + 35), min(255, cg + 35), min(255, cb + 35)) if hov else col
    pygame.draw.rect(surf, c, r, border_radius=10)
    pygame.draw.rect(surf, (255, 255, 255), r, 2, border_radius=10)
    t = f_med.render(txt, True, (255, 255, 255))
    surf.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
    return hov

def open_shop():
    global p_img
    while True:
        clock.tick(FPS)
        mp = pygame.mouse.get_pos()
        b_back = pygame.Rect(30, 25, 130, 45)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "quit"
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                return "menu"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if b_back.collidepoint(mp):
                    return "menu"
                for i in range(len(SKIN_NAMES)):
                    r = pygame.Rect(75 + i * 128, 220, 114, 130)
                    if r.collidepoint(mp):
                        if i in SHOP_STATE["unlocked"]:
                            SHOP_STATE["skin"] = i
                            p_img = build_cube_surf(i, SHOP_STATE["color"])
                            write_all_saves()
                        elif SHOP_STATE["coins"] >= SKIN_PRICES[i]:
                            SHOP_STATE["coins"] -= SKIN_PRICES[i]
                            SHOP_STATE["unlocked"].add(i)
                            SHOP_STATE["skin"] = i
                            p_img = build_cube_surf(i, SHOP_STATE["color"])
                            write_all_saves()
                for i in range(len(PALETTE)):
                    r = pygame.Rect(140 + i * 105, 420, 85, 70)
                    if r.collidepoint(mp):
                        SHOP_STATE["color"] = i
                        p_img = build_cube_surf(SHOP_STATE["skin"], i)
                        write_all_saves()

        screen.blit(bg_img, (0, 0))
        draw_btn(screen, b_back, "Назад", (90, 90, 120), mp)
        title = f_big.render("ГАРАЖ И МАГАЗИН", True, (255, 220, 0))
        screen.blit(title, (W // 2 - title.get_width() // 2, 25))
        c_txt = f_med.render(f"Монеты: {SHOP_STATE['coins']}", True, (255, 230, 80))
        screen.blit(c_txt, (W - 210, 32))
        screen.blit(pygame.transform.smoothscale(p_img, (72, 72)), (W // 2 - 36, 105))

        for i, name in enumerate(SKIN_NAMES):
            r = pygame.Rect(75 + i * 128, 220, 114, 130)
            is_sel = SHOP_STATE["skin"] == i
            unlocked = i in SHOP_STATE["unlocked"]
            box_c = (60, 160, 90) if is_sel else (45, 45, 75) if unlocked else (70, 45, 55)
            pygame.draw.rect(screen, box_c, r, border_radius=10)
            pygame.draw.rect(screen, (255, 255, 255), r, 3 if is_sel else 1, border_radius=10)
            screen.blit(build_cube_surf(i, SHOP_STATE["color"]), (r.centerx - TS // 2, r.y + 18))
            lbl = f_sm.render(name, True, (255, 255, 255))
            screen.blit(lbl, (r.centerx - lbl.get_width() // 2, r.y + 70))
            st_str = "ВЫБРАН" if is_sel else "ОТКРЫТ" if unlocked else f"{SKIN_PRICES[i]} мон."
            st_lbl = f_sm.render(st_str, True, (255, 230, 100))
            screen.blit(st_lbl, (r.centerx - st_lbl.get_width() // 2, r.y + 98))

        for i, (cname, cval) in enumerate(PALETTE):
            r = pygame.Rect(140 + i * 105, 420, 85, 70)
            pygame.draw.rect(screen, cval, r, border_radius=10)
            if SHOP_STATE["color"] == i:
                pygame.draw.rect(screen, (255, 255, 255), r, 4, border_radius=10)
            lbl = f_sm.render(cname, True, (255, 255, 255))
            screen.blit(lbl, (r.centerx - lbl.get_width() // 2, r.bottom + 8))
        pygame.display.flip()

def play_lvl(lvl_map):
    def reset():
        if len(lvl_map) > 0 and isinstance(lvl_map[0], GameObj):
            objs = tuple(GameObj((int(o.x) - 450) // TS, (GY - int(o.y)) // TS - 1, o.kind, o.rot) for o in lvl_map)
        else:
            objs = tuple(GameObj(c, r, ch) for r, row in enumerate(reversed(lvl_map)) for c, ch in enumerate(row) if ch != " ")
        return Player(), objs, max((o.x for o in objs), default=800.0), 0.0, 360.0, 260.0

    pl, objs, max_x, trav, spd, att_x = reset()
    attempt, st, mouse_hold = 1, "run", False
    if os.path.exists(mus_p):
        pygame.mixer.music.play(-1)

    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        mp, tap = pygame.mouse.get_pos(), False
        b_res, b_rst, b_mnu = pygame.Rect(W // 2 - 130, 220, 260, 50), pygame.Rect(W // 2 - 130, 290, 260, 50), pygame.Rect(W // 2 - 130, 360, 260, 50)
        b_pau = pygame.Rect(W - 55, 12, 40, 36)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.mixer.music.stop()
                return "quit"
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_ESCAPE, pygame.K_p) and st in ("run", "pause"):
                    st = "pause" if st == "run" else "run"
                    mouse_hold = False
                    pygame.mixer.music.pause() if st == "pause" else pygame.mixer.music.unpause()
                elif e.key in (pygame.K_SPACE, pygame.K_UP):
                    tap = True
            if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                mouse_hold = False
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if st == "run":
                    if b_pau.collidepoint(mp):
                        st = "pause"
                        mouse_hold = False
                        pygame.mixer.music.pause()
                    else:
                        tap, mouse_hold = True, True
                else:
                    if st == "pause" and b_res.collidepoint(mp):
                        st = "run"
                        pygame.mixer.music.unpause()
                    elif b_rst.collidepoint(mp):
                        pl, objs, max_x, trav, spd, att_x = reset()
                        attempt += 1
                        mouse_hold, st = False, "run"
                        if os.path.exists(mus_p):
                            pygame.mixer.music.play(-1)
                    elif b_mnu.collidepoint(mp):
                        pygame.mixer.music.stop()
                        return "menu"

        if st == "run":
            ks = pygame.key.get_pressed()
            hold = ks[pygame.K_SPACE] or ks[pygame.K_UP] or mouse_hold
            trav += spd * dt
            att_x -= spd * dt
            for o in objs:
                o.move(-spd * dt)
                if pl.rect.colliderect(o.rect):
                    if o.kind == ">":
                        spd = 520.0
                    elif o.kind == "<":
                        spd = 360.0
            res = pl.update(objs, dt, tap, hold, spd)
            if res == "dead":
                pl, objs, max_x, trav, spd, att_x = reset()
                attempt += 1
                mouse_hold = False
            elif res == "win":
                SHOP_STATE["coins"] += 5
                write_all_saves()
                mouse_hold, st = False, "win"
                pygame.mixer.music.stop()

        screen.blit(bg_img, (0, 0))
        pygame.draw.rect(screen, (25, 25, 50), (0, GY, W, H - GY))
        pygame.draw.rect(screen, (25, 25, 50), (0, 0, W, CY))
        pygame.draw.line(screen, (255, 255, 255), (0, GY), (W, GY), 3)
        pygame.draw.line(screen, (255, 255, 255), (0, CY), (W, CY), 2)
        if att_x > -300:
            screen.blit(f_big.render(f"Attempt {attempt}", True, (255, 255, 255)), (round(att_x), GY - 180))
        for o in objs:
            if -TS <= o.x <= W:
                draw_obj(screen, o.kind, round(o.x), round(o.y), o.used, o.rot)
        pl.draw(screen)

        prg = min(1.0, trav / max(1.0, max_x))
        pygame.draw.rect(screen, (50, 50, 80), (W // 2 - 150, 20, 300, 16), border_radius=8)
        pygame.draw.rect(screen, (80, 230, 120), (W // 2 - 150, 20, int(300 * prg), 16), border_radius=8)
        screen.blit(f_sm.render(f"{int(prg * 100)}% | {pl.mode.upper()} | Попытка: {attempt}", True, (255, 255, 255)), (20, 18))
        draw_btn(screen, b_pau, "||", (70, 70, 100), mp)

        if st in ("pause", "win"):
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 170))
            screen.blit(ov, (0, 0))
            t = f_big.render("ПАУЗА" if st == "pause" else "ПОБЕДА! (+5 монет)", True, (255, 255, 255))
            screen.blit(t, (W // 2 - t.get_width() // 2, 130))
            if st == "pause":
                draw_btn(screen, b_res, "Продолжить", (50, 160, 90), mp)
            draw_btn(screen, b_rst, "Заново", (60, 120, 200), mp)
            draw_btn(screen, b_mnu, "В меню", (180, 60, 60), mp)
        pygame.display.flip()
EDITOR_ITEMS = (
    ("B", "Блок"), ("S", "Шип"), ("O", "Орб"), ("P", "Батут"), ("M", "Монетка"),
    ("C", "Портал: Куб"), ("H", "Портал: Корабль"), ("R", "Портал: Шар"),
    ("U", "Портал: УФО"), ("W", "Портал: Волна"), (">", "Ускорение >>"),
    ("<", "Норма <<"), ("F", "Финиш"),
)

def build_custom_objs(grid):
    return tuple(GameObj(c, r, *(val if isinstance(val, tuple) else (val, 0))) for (c, r), val in grid.items())

def edit_specific_level(lvl_name):
    grid = dict(SAVED_LEVELS.get(lvl_name, {(25, r): ("F", 0) for r in range(8)}))
    cx, sel, cur_rot, rows_cnt = 0, 0, 0, (GY - CY) // TS
    erase_mode = False

    while True:
        clock.tick(FPS)
        mp = pygame.mouse.get_pos()
        mx, my = mp
        lc, _, rc = pygame.mouse.get_pressed()

        b_back = pygame.Rect(10, 10, 80, 40)
        b_rot = pygame.Rect(98, 10, 105, 40)
        b_item = pygame.Rect(211, 10, 175, 40)
        b_erase = pygame.Rect(394, 10, 105, 40)
        b_play = pygame.Rect(W - 115, 10, 105, 40)

        b_left = pygame.Rect(20, GY + 20, 120, 60)
        b_right = pygame.Rect(160, GY + 20, 120, 60)
        b_clear = pygame.Rect(W - 140, GY + 20, 120, 60)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                SAVED_LEVELS[lvl_name] = dict(grid)
                write_all_saves()
                return "quit"
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    SAVED_LEVELS[lvl_name] = dict(grid)
                    write_all_saves()
                    return "saved_menu"
                if e.key == pygame.K_r:
                    cur_rot = (cur_rot + 90) % 360
                if e.key == pygame.K_RETURN:
                    SAVED_LEVELS[lvl_name] = dict(grid)
                    write_all_saves()
                    if play_lvl(build_custom_objs(grid)) == "quit":
                        return "quit"
            if e.type == pygame.MOUSEWHEEL:
                sel = (sel - e.y) % len(EDITOR_ITEMS)
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if b_back.collidepoint(mp):
                    SAVED_LEVELS[lvl_name] = dict(grid)
                    write_all_saves()
                    return "saved_menu"
                if b_rot.collidepoint(mp):
                    cur_rot = (cur_rot + 90) % 360
                if b_item.collidepoint(mp):
                    sel = (sel + 1) % len(EDITOR_ITEMS)
                    erase_mode = False
                if b_erase.collidepoint(mp):
                    erase_mode = not erase_mode
                if b_clear.collidepoint(mp):
                    grid = {(25, r): ("F", 0) for r in range(8)}
                    SAVED_LEVELS[lvl_name] = dict(grid)
                    write_all_saves()
                if b_play.collidepoint(mp):
                    SAVED_LEVELS[lvl_name] = dict(grid)
                    write_all_saves()
                    if play_lvl(build_custom_objs(grid)) == "quit":
                        return "quit"

        ks = pygame.key.get_pressed()
        move_r = ks[pygame.K_d] or ks[pygame.K_RIGHT] or (lc and b_right.collidepoint(mp))
        move_l = ks[pygame.K_a] or ks[pygame.K_LEFT] or (lc and b_left.collidepoint(mp))
        cx = max(0, cx + (12 if move_r else -12 if move_l else 0))

        cur_k, cur_name = EDITOR_ITEMS[sel]
        if CY <= my < GY:
            col, row = (mx + cx) // TS, (GY - my) // TS
            if 0 <= row < rows_cnt and col >= 0:
                if lc:
                    if erase_mode:
                        grid.pop((col, row), None)
                    else:
                        grid[(col, row)] = (cur_k, cur_rot)
                elif rc:
                    grid.pop((col, row), None)

        screen.blit(bg_img, (0, 0))
        for c in range(cx // TS, cx // TS + W // TS + 2):
            pygame.draw.line(screen, (45, 45, 75), (c * TS - cx, CY), (c * TS - cx, GY))
        for r in range(rows_cnt + 1):
            pygame.draw.line(screen, (45, 45, 75), (0, GY - r * TS), (W, GY - r * TS))
        pygame.draw.rect(screen, (25, 25, 50), (0, GY, W, H - GY))
        pygame.draw.line(screen, (255, 255, 255), (0, GY), (W, GY), 3)

        for (c, r), val in grid.items():
            k, rot = val if isinstance(val, tuple) else (val, 0)
            if -TS <= c * TS - cx <= W:
                draw_obj(screen, k, c * TS - cx, GY - (r + 1) * TS, False, rot)

        pygame.draw.rect(screen, (15, 15, 30), (0, 0, W, CY))
        draw_btn(screen, b_back, "Назад", (90, 90, 120), mp)
        draw_btn(screen, b_rot, f"Пов: {cur_rot}", (60, 120, 210), mp)
        draw_btn(screen, b_item, cur_name, (120, 80, 190), mp)
        draw_btn(screen, b_erase, "Ластик" if erase_mode else "Кисть", (210, 70, 70) if erase_mode else (50, 150, 110), mp)
        draw_btn(screen, b_play, "ИГРАТЬ", (40, 170, 90), mp)
        draw_obj(screen, cur_k, 515, 10, False, cur_rot)

        draw_btn(screen, b_left, "<< Влево", (70, 80, 110), mp)
        draw_btn(screen, b_right, "Вправо >>", (70, 80, 110), mp)
        draw_btn(screen, b_clear, "Сброс", (170, 55, 55), mp)
        pygame.display.flip()

def open_editor():
    scroll = 0
    while True:
        clock.tick(FPS)
        mp = pygame.mouse.get_pos()
        saved_names = sorted(SAVED_LEVELS.keys())
        b_back, b_new = pygame.Rect(30, 25, 130, 45), pygame.Rect(W - 210, H - 75, 180, 55)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "quit"
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                return "menu"
            if e.type == pygame.MOUSEWHEEL:
                scroll = max(0, min(max(0, len(saved_names) - 5), scroll - e.y))
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if b_back.collidepoint(mp):
                    return "menu"
                if b_new.collidepoint(mp):
                    num = 1
                    while f"Уровень_{num}" in SAVED_LEVELS:
                        num += 1
                    new_name = f"Уровень_{num}"
                    SAVED_LEVELS[new_name] = {(25, r): ("F", 0) for r in range(8)}
                    write_all_saves()
                    if edit_specific_level(new_name) == "quit":
                        return "quit"
                for idx, name in enumerate(saved_names[scroll:scroll + 5]):
                    y_pos = 120 + idx * 75
                    if pygame.Rect(100, y_pos, 380, 58).collidepoint(mp):
                        if play_lvl(build_custom_objs(SAVED_LEVELS[name])) == "quit":
                            return "quit"
                    elif pygame.Rect(495, y_pos, 220, 58).collidepoint(mp):
                        if edit_specific_level(name) == "quit":
                            return "quit"
                    elif pygame.Rect(730, y_pos, 70, 58).collidepoint(mp):
                        SAVED_LEVELS.pop(name, None)
                        write_all_saves()
                        scroll = max(0, scroll - 1)
                        break

        screen.blit(bg_img, (0, 0))
        draw_btn(screen, b_back, "Меню", (90, 90, 120), mp)
        t = f_big.render("МОИ УРОВНИ", True, (255, 220, 0))
        screen.blit(t, (W // 2 - t.get_width() // 2, 25))
        if not saved_names:
            et = f_med.render("Пока нет уровней. Нажми '+ Новый' в правом нижнем углу!", True, (200, 210, 230))
            screen.blit(et, (W // 2 - et.get_width() // 2, 260))
        else:
            for idx, name in enumerate(saved_names[scroll:scroll + 5]):
                y_pos = 120 + idx * 75
                draw_btn(screen, pygame.Rect(100, y_pos, 380, 58), f"Играть: {name}", (50, 140, 220), mp)
                draw_btn(screen, pygame.Rect(495, y_pos, 220, 58), "Редактировать", (220, 140, 40), mp)
                draw_btn(screen, pygame.Rect(730, y_pos, 70, 58), "X", (190, 55, 55), mp)
        draw_btn(screen, b_new, "+ Новый", (40, 180, 95), mp)
        pygame.display.flip()
def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def play_net_game(conn, lvl_idx):
    lvl_map = LEVELS[lvl_idx][2]
    p2_img = build_cube_surf(1, 4)

    def reset():
        objs = tuple(GameObj(c, r, ch) for r, row in enumerate(reversed(lvl_map)) for c, ch in enumerate(row) if ch != " ")
        return Player(), objs, max((o.x for o in objs), default=800.0), 0.0, 360.0, 260.0

    pl, objs, max_x, trav, spd, att_x = reset()
    attempt, mouse_hold, st, result_text = 1, False, "run", ""
    peer = {"trav": 0.0, "y": float(GY - TS), "ang": 0.0, "pct": 0, "win": 0, "alive": True}
    lock = threading.Lock()

    def recv_loop():
        buf = ""
        while peer["alive"]:
            try:
                data = conn.recv(1024).decode("utf-8")
                if not data:
                    peer["alive"] = False
                    break
                buf += data
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    parts = line.split(",")
                    if len(parts) == 5:
                        with lock:
                            peer["trav"] = float(parts[0])
                            peer["y"] = float(parts[1])
                            peer["ang"] = float(parts[2])
                            peer["pct"] = int(parts[3])
                            peer["win"] = int(parts[4])
            except Exception:
                peer["alive"] = False
                break

    threading.Thread(target=recv_loop, daemon=True).start()
    if os.path.exists(mus_p):
        pygame.mixer.music.play(-1)

    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        mp, tap = pygame.mouse.get_pos(), False
        b_mnu, b_exit = pygame.Rect(W // 2 - 130, 320, 260, 50), pygame.Rect(W - 115, 12, 100, 36)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                peer["alive"] = False
                conn.close()
                pygame.mixer.music.stop()
                return "quit"
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    peer["alive"] = False
                    conn.close()
                    pygame.mixer.music.stop()
                    return "menu"
                if e.key in (pygame.K_SPACE, pygame.K_UP):
                    tap = True
            if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                mouse_hold = False
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if b_exit.collidepoint(mp) or (st == "end" and b_mnu.collidepoint(mp)):
                    peer["alive"] = False
                    conn.close()
                    pygame.mixer.music.stop()
                    return "menu"
                tap, mouse_hold = True, True

        if st == "run":
            ks = pygame.key.get_pressed()
            hold = ks[pygame.K_SPACE] or ks[pygame.K_UP] or mouse_hold
            trav += spd * dt
            att_x -= spd * dt
            for o in objs:
                o.move(-spd * dt)
                if pl.rect.colliderect(o.rect):
                    if o.kind == ">":
                        spd = 520.0
                    elif o.kind == "<":
                        spd = 360.0
            res = pl.update(objs, dt, tap, hold, spd)
            if res == "dead":
                pl, objs, max_x, trav, spd, att_x = reset()
                attempt += 1
                mouse_hold = False
            elif res == "win":
                SHOP_STATE["coins"] += 5
                write_all_saves()
                st, result_text = "end", "ТЫ ПОБЕДИЛ! (+5 монет)"
                pygame.mixer.music.stop()

            prg = min(100, int((trav / max(1.0, max_x)) * 100))
            msg = f"{trav:.1f},{pl.y:.1f},{pl.ang:.1f},{prg},{1 if st == 'end' else 0}\n"
            try:
                conn.sendall(msg.encode("utf-8"))
            except Exception:
                peer["alive"] = False
            with lock:
                if peer["win"] == 1 and st == "run":
                    st, result_text = "end", "ДРУГ ФИНИШИРОВАЛ ПЕРВЫМ!"
                    pygame.mixer.music.stop()
        screen.blit(bg_img, (0, 0))
        pygame.draw.rect(screen, (25, 25, 50), (0, GY, W, H - GY))
        pygame.draw.rect(screen, (25, 25, 50), (0, 0, W, CY))
        pygame.draw.line(screen, (255, 255, 255), (0, GY), (W, GY), 3)
        pygame.draw.line(screen, (255, 255, 255), (0, CY), (W, CY), 2)
        if att_x > -300:
            screen.blit(f_big.render(f"Attempt {attempt}", True, (255, 255, 255)), (round(att_x), GY - 180))
        for o in objs:
            if -TS <= o.x <= W:
                draw_obj(screen, o.kind, round(o.x), round(o.y), o.used, o.rot)

        with lock:
            p_trav, p_y, p_ang, p_pct = peer["trav"], peer["y"], peer["ang"], peer["pct"]
        ghost_x = 160.0 + (p_trav - trav)
        if -TS <= ghost_x <= W:
            ghost = pygame.transform.rotate(p2_img, p_ang)
            ghost.set_alpha(150)
            g_rect = ghost.get_rect(center=(round(ghost_x + TS // 2), round(p_y + TS // 2)))
            screen.blit(ghost, g_rect)
            tag = f_sm.render("Друг", True, (255, 140, 140))
            screen.blit(tag, (g_rect.centerx - tag.get_width() // 2, g_rect.top - 20))

        pl.draw(screen)
        my_prg = min(1.0, trav / max(1.0, max_x))
        pygame.draw.rect(screen, (50, 50, 80), (W // 2 - 150, 20, 300, 16), border_radius=8)
        pygame.draw.rect(screen, (80, 230, 120), (W // 2 - 150, 20, int(300 * my_prg), 16), border_radius=8)
        info_str = f"Ты: {int(my_prg * 100)}% | Друг: {p_pct}% | Попытка: {attempt}" if peer["alive"] else "Друг отключился!"
        screen.blit(f_sm.render(info_str, True, (255, 255, 255)), (20, 18))
        draw_btn(screen, b_exit, "Выйти", (180, 60, 60), mp)

        if st == "end":
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 175))
            screen.blit(ov, (0, 0))
            t = f_big.render(result_text, True, (255, 230, 80))
            screen.blit(t, (W // 2 - t.get_width() // 2, 180))
            draw_btn(screen, b_mnu, "В меню", (180, 60, 60), mp)
        pygame.display.flip()

def host_lobby(lvl_idx):
    my_ip = get_local_ip()
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", NET_PORT))
    srv.listen(1)
    srv.setblocking(False)
    while True:
        clock.tick(FPS)
        mp = pygame.mouse.get_pos()
        b_back = pygame.Rect(30, 25, 130, 45)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                srv.close()
                return "quit"
            if (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE) or (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and b_back.collidepoint(mp)):
                srv.close()
                return "menu"
        try:
            conn, _ = srv.accept()
            conn.setblocking(True)
            conn.sendall(f"{lvl_idx}\n".encode("utf-8"))
            srv.close()
            return play_net_game(conn, lvl_idx)
        except BlockingIOError:
            pass
        screen.blit(bg_img, (0, 0))
        draw_btn(screen, b_back, "Отмена", (180, 60, 60), mp)
        t1 = f_big.render("ОЖИДАНИЕ ДРУГА...", True, (255, 220, 0))
        t2 = f_med.render(f"Скажи другу этот IP:  {my_ip}", True, (120, 255, 150))
        t3 = f_sm.render(f"Трасса: {LEVELS[lvl_idx][0]} (Порт {NET_PORT})", True, (200, 220, 255))
        screen.blit(t1, (W // 2 - t1.get_width() // 2, 190))
        screen.blit(t2, (W // 2 - t2.get_width() // 2, 270))
        screen.blit(t3, (W // 2 - t3.get_width() // 2, 330))
        pygame.display.flip()

def connect_to_host(ip_str):
    cli = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    cli.settimeout(3.0)
    cli.connect((ip_str.strip(), NET_PORT))
    cli.settimeout(None)
    data = cli.recv(64).decode("utf-8").strip()
    return play_net_game(cli, int(data) if data.isdigit() else 0)

def join_lobby():
    ip_text, status_msg = "127.0.0.1", "Введи IP друга и нажми Enter:"
    while True:
        clock.tick(FPS)
        mp = pygame.mouse.get_pos()
        b_back, b_conn = pygame.Rect(30, 25, 130, 45), pygame.Rect(W // 2 - 150, 350, 300, 55)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "quit"
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    return "menu"
                elif e.key == pygame.K_BACKSPACE:
                    ip_text = ip_text[:-1]
                elif e.key == pygame.K_RETURN:
                    try:
                        return connect_to_host(ip_text)
                    except Exception:
                        status_msg = "Не удалось подключиться! Проверь IP:"
                elif len(ip_text) < 20 and (e.unicode.isdigit() or e.unicode == "."):
                    ip_text += e.unicode
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if b_back.collidepoint(mp):
                    return "menu"
                if b_conn.collidepoint(mp):
                    try:
                        return connect_to_host(ip_text)
                    except Exception:
                        status_msg = "Не удалось подключиться! Проверь IP:"

        screen.blit(bg_img, (0, 0))
        draw_btn(screen, b_back, "Назад", (90, 90, 120), mp)
        t = f_big.render("ПОДКЛЮЧЕНИЕ ПО СЕТИ", True, (255, 220, 0))
        screen.blit(t, (W // 2 - t.get_width() // 2, 110))
        s_lbl = f_med.render(status_msg, True, (200, 230, 255))
        screen.blit(s_lbl, (W // 2 - s_lbl.get_width() // 2, 200))
        box = pygame.Rect(W // 2 - 180, 255, 360, 55)
        pygame.draw.rect(screen, (30, 35, 65), box, border_radius=10)
        pygame.draw.rect(screen, (255, 255, 255), box, 2, border_radius=10)
        ip_lbl = f_big.render(ip_text + "|", True, (120, 255, 150))
        screen.blit(ip_lbl, (box.centerx - ip_lbl.get_width() // 2, box.centery - ip_lbl.get_height() // 2))
        draw_btn(screen, b_conn, "ПОДКЛЮЧИТЬСЯ", (40, 175, 95), mp)
        pygame.display.flip()

def multiplayer_menu():
    sel_lvl = 0
    while True:
        clock.tick(FPS)
        mp = pygame.mouse.get_pos()
        b_back = pygame.Rect(30, 25, 130, 45)
        b_lvl = pygame.Rect(W // 2 - 210, 180, 420, 55)
        b_host = pygame.Rect(W // 2 - 210, 270, 420, 60)
        b_join = pygame.Rect(W // 2 - 210, 355, 420, 60)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "quit"
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                return "menu"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if b_back.collidepoint(mp):
                    return "menu"
                if b_lvl.collidepoint(mp):
                    sel_lvl = (sel_lvl + 1) % len(LEVELS)
                if b_host.collidepoint(mp):
                    if host_lobby(sel_lvl) == "quit":
                        return "quit"
                if b_join.collidepoint(mp):
                    if join_lobby() == "quit":
                        return "quit"
        screen.blit(bg_img, (0, 0))
        draw_btn(screen, b_back, "Меню", (90, 90, 120), mp)
        t = f_big.render("СЕТЕВАЯ ИГРА", True, (255, 220, 0))
        screen.blit(t, (W // 2 - t.get_width() // 2, 60))
        draw_btn(screen, b_lvl, f"Трасса: {LEVELS[sel_lvl][0]}", LEVELS[sel_lvl][1], mp)
        draw_btn(screen, b_host, "Создать комнату (Сервер)", (40, 175, 95), mp)
        draw_btn(screen, b_join, "Подключиться по IP (Клиент)", (50, 140, 220), mp)
        pygame.display.flip()

def main():
    while True:
        clock.tick(FPS)
        mp = pygame.mouse.get_pos()
        b_shop = pygame.Rect(W // 2 - 210, 435, 200, 50)
        b_edit = pygame.Rect(W // 2 + 10, 435, 200, 50)
        b_mult = pygame.Rect(W // 2 - 210, 500, 420, 55)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                return
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for i, (_, _, l_map) in enumerate(LEVELS):
                    if pygame.Rect(W // 2 - 210, 120 + i * 74, 420, 55).collidepoint(mp):
                        if play_lvl(l_map) == "quit":
                            pygame.quit()
                            return
                if b_shop.collidepoint(mp):
                    if open_shop() == "quit":
                        pygame.quit()
                        return
                if b_edit.collidepoint(mp):
                    if open_editor() == "quit":
                        pygame.quit()
                        return
                if b_mult.collidepoint(mp):
                    if multiplayer_menu() == "quit":
                        pygame.quit()
                        return
        screen.blit(bg_img, (0, 0))
        t = f_big.render("MY GEOMETRY DASH", True, (255, 220, 0))
        screen.blit(t, (W // 2 - t.get_width() // 2, 42))
        c_lbl = f_med.render(f"Монеты: {SHOP_STATE['coins']}", True, (255, 230, 80))
        screen.blit(c_lbl, (W - 210, 25))
        screen.blit(pygame.transform.smoothscale(p_img, (48, 48)), (30, 20))
        for i, (nm, col, _) in enumerate(LEVELS):
            draw_btn(screen, pygame.Rect(W // 2 - 210, 120 + i * 74, 420, 55), nm, col, mp)
        draw_btn(screen, b_shop, "ГАРАЖ", (150, 70, 210), mp)
        draw_btn(screen, b_edit, "РЕДАКТОР", (40, 175, 95), mp)
        draw_btn(screen, b_mult, "МУЛЬТИПЛЕЕР ПО СЕТИ", (230, 120, 30), mp)
        pygame.display.flip()

main()
