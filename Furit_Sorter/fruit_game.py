# ========== Imports ==========
import colorsys
import json
import math
import os
import random
import sys

# ========== Paths and pygame ==========
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "libs"))
sys.path.insert(0, os.path.join(HERE, ".venv", "Lib", "site-packages"))
try:
    import pygame
except ImportError:
    print("pygame is not installed. Run install_pygame.py first.")
    sys.exit(1)

# ========== Asset check ==========
ASSETS = os.path.join(HERE, "assets")


def _ensure_assets():
    need = os.path.join(ASSETS, "xl_0.png")
    z = os.path.join(HERE, "assets.zip")
    if not os.path.exists(need) and os.path.exists(z):
        import zipfile
        print("Unpacking images...")
        with zipfile.ZipFile(z) as zf:
            zf.extractall(HERE)


_ensure_assets()
SAVE_FILE = os.path.join(HERE, "save.json")

# ========== Settings ==========
W, H = 960, 720
S = 2
FPS = 30
DT = 1.0 / FPS

with open(os.path.join(HERE, "levels.json"), encoding="utf-8") as f:
    LEVELS = json.load(f)
SHUFFLE_EVERY = [0, 28, 24, 20, 17, 14, 12, 10, 8, 7, 6]
NUM_FRUITS = 14
GOLD = 15
EXTRA_NEED = 1500
BONUS = 11

BUB_T = [4, 3.5, 1.6, 1.6, 2.8, 1.6, 3, 3.5, 7, 2.5, 3] + [2.5] * 14 + \
        [3, 2.5, 2.5, 3, 3, 2.5, 3, 2.5, 2.5, 2.5, 1.8, 1.8, 2, 2.5, 2.5, 2.8, 2.5, 3]
PRAISE_IDS = [3, 4, 5, 6, 36, 37, 38]
STREAK_IDS = [39, 40, 41, 42, 43]


# ========== Coordinates ==========
def sx(x):
    return int(W / 2 + x * S)


def sy(y):
    return int(H / 2 - y * S)


# ========== Images ==========
_img_cache = {}
_mask_cache = {}
_bright_cache = {}
_rot_cache = {}


def img(name, scale=1.0):
    key = (name, round(scale, 3))
    if key not in _img_cache:
        path = None
        for ext in ("png", "jpg"):
            p = os.path.join(ASSETS, name + "." + ext)
            if os.path.exists(p):
                path = p
                break
        if path is None:
            raise FileNotFoundError("Missing image: " + name)
        s = pygame.image.load(path).convert_alpha()
        if abs(scale - 1.0) > 0.001:
            s = pygame.transform.smoothscale(s, (max(1, int(s.get_width() * scale)), max(1, int(s.get_height() * scale))))
        _img_cache[key] = s
    return _img_cache[key]


def mask_of(name, scale):
    key = (name, round(scale, 3))
    if key not in _mask_cache:
        _mask_cache[key] = pygame.mask.from_surface(img(name, scale), 40)
    return _mask_cache[key]


def bright(name, scale, amount=70):
    key = (name, round(scale, 3), amount)
    if key not in _bright_cache:
        s = img(name, scale).copy()
        s.fill((amount, amount, amount, 0), special_flags=pygame.BLEND_RGBA_ADD)
        _bright_cache[key] = s
    return _bright_cache[key]


def rotten(name, scale):
    key = (name, round(scale, 3))
    if key not in _rot_cache:
        s = img(name, scale).copy()
        s.fill((120, 160, 70, 255), special_flags=pygame.BLEND_RGBA_MULT)
        _rot_cache[key] = s
    return _rot_cache[key]


def draw(screen, name, x, y, scale=1.0, alpha=255, surf=None):
    s = surf if surf is not None else img(name, scale)
    if alpha < 255:
        s = s.copy()
        s.set_alpha(max(0, int(alpha)))
    r = s.get_rect(center=(sx(x), sy(y)))
    screen.blit(s, r)
    return r


# ========== Sounds ==========
class Sounds:
    def __init__(self):
        self.ok = False
        self.snd = {}
        try:
            pygame.mixer.init()
            for n in ("Confirm", "Pop", "Oops", "Boing", "Yay", "Poof", "Ding", "Sparkle", "Power"):
                p = os.path.join(ASSETS, "snd_" + n + ".wav")
                if os.path.exists(p):
                    s = pygame.mixer.Sound(p)
                    s.set_volume(0.6)
                    self.snd[n] = s
            self.ok = True
        except Exception as e:
            print("Could not load sound:", e)

    def play(self, n):
        if self.ok and n in self.snd:
            self.snd[n].play()


# ========== Save data ==========
def load_save():
    data = {"unlocked": 1, "stars": [0] * 10, "best_sum": 0, "best_extra": 0}
    try:
        with open(SAVE_FILE, encoding="utf-8") as f:
            d = json.load(f)
        data.update(d)
        data["stars"] = (list(data["stars"]) + [0] * 10)[:10]
    except Exception:
        pass
    return data


def write_save(data):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass


# ========== Game objects ==========
class Fruit:
    scale = 1.2

    def __init__(self, game, x, ftype, is_rotten):
        self.g = game
        self.type = ftype
        self.x = x
        self.y = 118.0
        self.base_x = x
        self.phase = random.uniform(0, 360)
        self.held = False
        self.land = game.clock
        self.glide = None
        self.alpha = 0
        self.dead = False
        self.rotten = is_rotten
        self.penalized = False
        if is_rotten:
            game.on_rot_first()

    @property
    def name(self):
        return "fruit_%d" % self.type

    def hit(self, mx, my):
        s = img(self.name, self.scale)
        r = s.get_rect(center=(sx(self.x), sy(self.y)))
        if not r.collidepoint(mx, my):
            return False
        m = mask_of(self.name, self.scale)
        return bool(m.get_at((mx - r.x, my - r.y)))

    def update(self):
        g = self.g
        L = g.L
        if self.held:
            self.alpha = 255
            return
        if self.glide is not None:
            tgt, left = self.glide
            self.y += (tgt - self.y) / max(1, left)
            left -= 1
            self.glide = None if left <= 0 else (tgt, left)
            self.alpha = 255
            if self.glide is None:
                self.base_x = self.x
                self.phase = -self.y * 1.5
            return
        if self.y > -90:
            self.y -= L["speed"]
            if L["zig"]:
                self.x = self.base_x + 30 * math.sin(math.radians(self.y * 1.5 + self.phase))
            if self.y > 105:
                ghost = (self.y - 105) * 5
            elif L["fog"]:
                ghost = (self.y + 90) * 0.27
            else:
                ghost = 0
            self.alpha = 255 * (1 - min(100, ghost) / 100)
            self.land = g.clock
        else:
            self.alpha = 255
            if not self.penalized:
                late = g.clock - self.land > L["rottime"]
                if self.rotten or late:
                    if self.type == GOLD or g.level == BONUS:
                        self.dead = True
                        g.snd.play("Pop")
                    else:
                        self.rotten = True
                        self.penalized = True
                        if L["rotpen"] > 0:
                            g.score -= L["rotpen"]
                            g.add_popup(self.x, self.y + 30, "minus5")
                        g.combo = 0
                        g.mult = 1
                        g.mistakes += 1
                        g.on_rot_first()

    def draw(self, screen):
        s = img(self.name, self.scale)
        if self.rotten:
            s = rotten(self.name, self.scale)
        elif self.type == GOLD:
            b = int(18 * math.sin(math.radians(self.g.clock * 400)))
            if b > 0:
                s = bright(self.name, self.scale, b * 3)
        draw(screen, self.name, self.x, self.y, self.scale, self.alpha, surf=s)


class Bee:
    def __init__(self, game, dirk):
        self.g = game
        L = game.L
        self.bf = random.randint(85, 125) / 100.0
        spd = (L["speed"] + 0.8) * self.bf
        self.vert = 0
        self.base_y = random.randint(-40, 40)
        self.base_x = random.randint(-100, 150)
        if dirk == 1:
            self.name = "bee_right"
            self.x, self.y = -250.0, float(self.base_y)
            self.v = spd
            self.steps = math.ceil(540 / spd)
        elif dirk == 2:
            self.name = "bee_left"
            self.x, self.y = 250.0, float(self.base_y)
            self.v = -spd
            self.steps = math.ceil(540 / spd)
        else:
            self.name = "bee_right"
            self.vert = 1
            self.x, self.y = float(self.base_x), 125.0
            self.v = -spd
            self.steps = math.ceil(320 / spd)
        self.alpha = 255
        self.dead = False

    def update(self):
        if self.vert == 0:
            self.x += self.v
            self.y = self.base_y + 12 * math.sin(math.radians(self.x * 4))
            self.alpha = 255
        else:
            self.y += self.v
            self.x = self.base_x + 14 * math.sin(math.radians(self.y * 4))
            self.alpha = 255 * (1 - min(100, max(0, (self.y - 105) * 5)) / 100)
        self.steps -= 1
        if self.steps < 1:
            self.dead = True

    def hit(self, mx, my):
        s = img(self.name)
        r = s.get_rect(center=(sx(self.x), sy(self.y)))
        if not r.collidepoint(mx, my):
            return False
        return bool(mask_of(self.name, 1.0).get_at((mx - r.x, my - r.y)))

    def draw(self, screen):
        draw(screen, self.name, self.x, self.y, 1.0, self.alpha)


class PowerUp:
    def __init__(self, game):
        self.g = game
        self.ptype = random.randint(1, 3)
        if self.ptype == 3 and game.lives >= 3:
            self.ptype = random.randint(1, 2)
        self.x = random.uniform(-105, 160)
        self.y = 118.0
        self.land = game.clock
        self.alpha = 0
        self.dead = False

    @property
    def name(self):
        return "pu%d" % self.ptype

    def update(self):
        g = self.g
        if self.y > -75:
            self.y -= g.L["speed"] * 0.8
            self.alpha = 255 * (1 - min(100, max(0, (self.y - 105) * 5)) / 100)
            self.land = g.clock
        else:
            self.alpha = 255
            if g.clock - self.land > 4:
                self.dead = True

    def hit(self, mx, my):
        s = img(self.name)
        r = s.get_rect(center=(sx(self.x), sy(self.y)))
        return r.collidepoint(mx, my) and bool(mask_of(self.name, 1.0).get_at((mx - r.x, my - r.y)))

    def draw(self, screen):
        draw(screen, self.name, self.x, self.y, 1.0, self.alpha)


class Confetti:
    COLORS = [(255, 90, 90), (255, 200, 60), (90, 200, 120), (90, 160, 255), (230, 110, 230)]

    def __init__(self):
        self.x = random.uniform(-230, 230)
        self.y = random.uniform(180, 260)
        self.vy = random.uniform(2, 5)
        self.vx = random.uniform(-1, 1)
        self.c = random.choice(self.COLORS)
        self.w = random.randint(6, 12)

    def update(self):
        self.x += self.vx
        self.y -= self.vy
        return self.y > -190

    def draw(self, screen):
        pygame.draw.rect(screen, self.c, (sx(self.x), sy(self.y), self.w, self.w + 4))


# ========== Game ==========
class Game:
    TUT_DEMO = 3.0

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Fruit Sorting Kids")
        self.screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
        self.clk = pygame.time.Clock()
        self.snd = Sounds()
        self.font_big = pygame.font.Font(None, 64)
        self.font = pygame.font.Font(None, 40)
        self.font_small = pygame.font.Font(None, 28)
        self.save = load_save()
        self.state = "title"
        self.t = 0.0
        self.level = 1
        self.score = 0
        self.score_at_start = 0
        self.char_side = 1
        self.tut_done = False
        self.menu_said = False
        self.rot_seen = 0
        self.hop = 0.0
        self.pick = [1, 2, 3, 4, 5]
        self.order = [1, 2, 3, 4, 5]
        self.bubble_id = None
        self.bubble_left = 0.0
        self.pending_say = 0
        self.reset_play_vars()
        self.confetti = []
        self.result_stars = 0
        self.result_time = 0.0
        self.shown_stars = 0
        self.paused = False
        self.fail_timer = 0
        self.intro_timer = 0
        self.win_timer = 0
        self.extra_timer = 0
        self.tut_t = 0.0
        self.pause_buttons = []

    # ----- Helpers -----
    def reset_play_vars(self):
        self.clock = 0.0
        self.fruits = []
        self.bees = []
        self.powers = []
        self.pending = []
        self.popups = []
        self.booms = []
        self.lives = 3
        self.combo = 0
        self.mult = 1
        self.mistakes = 0
        self.eaten = 0
        self.corr_streak = 0
        self.wrong_streak = 0
        self.held = None
        self.glows = []
        self.spawn_cd = 1.0
        self.bee_cd = 2.0
        self.power_cd = 9999
        self.bee_burst_left = 0
        self.bee_burst_cd = 0.0
        self.bee_dir = 1
        self.last_shuffle = 0.0
        self.warn_left = 0
        self.freeze_left = 0.0
        self.bee_shield = 0.0
        self.time_warned = False
        self.quest_type = 0
        self.quest_count = 0
        self.quest_done = 0
        self.quest_complete = False
        self.trash_pulse = 0
        self.flash_left = 0

    @property
    def L(self):
        return LEVELS[self.level - 1]

    @property
    def target(self):
        return self.score_at_start + self.L["target"]

    @property
    def trash_x(self):
        return -self.char_side * 205

    def time_left(self):
        return self.L["time"] - int(self.clock)

    # ----- Speech bubbles -----
    def say(self, sid, force=False):
        if self.bubble_id is None:
            self.bubble_id = sid
            self.bubble_left = BUB_T[sid - 1]
        elif force:
            self.pending_say = sid

    def update_speech(self):
        if self.bubble_id is None:
            return
        self.bubble_left -= DT
        if self.bubble_left <= 0:
            if self.pending_say:
                self.bubble_id = self.pending_say
                self.bubble_left = BUB_T[self.bubble_id - 1]
                self.pending_say = 0
            else:
                self.bubble_id = None

    def clear_speech(self):
        self.bubble_id = None
        self.pending_say = 0
        self.bubble_left = 0

    def draw_bubble(self):
        if self.bubble_id is None:
            return
        name = "b%d" % self.bubble_id
        s = img(name)
        bx = min(205, 238 - s.get_width() / 4)
        by = 40 + s.get_height() / 4
        base = -92 if self.state == "menu" else -52
        draw(self.screen, name, self.char_side * bx, base + by)

    def on_rot_first(self):
        if self.rot_seen < 2 and self.bubble_id is None and self.level != BONUS:
            self.rot_seen += 1
            self.say(8)
            self.trash_pulse = 5 * int(0.36 * FPS)

    def add_popup(self, x, y, name):
        self.popups.append([x, y, name, 0])

    # ----- Level start -----
    def start_level(self, level, fresh_score=None):
        self.level = level
        if fresh_score is not None:
            self.score = fresh_score
        self.score_at_start = self.score
        self.reset_play_vars()
        self.clear_speech()
        pool = list(range(1, NUM_FRUITS + 1))
        random.shuffle(pool)
        self.pick = pool[:5]
        self.order = list(self.pick)
        if level > 1:
            self.shuffle_baskets()
        L = self.L
        self.quest_type = self.pick[(L["qtype"] - 1) % 5] if L["qtype"] > 0 else 0
        self.quest_count = L["qcount"]
        self.bee_dir = random.randint(1, 3)
        self.bee_cd = random.uniform(L["bmin"], L["bmax"]) if L["bmax"] > 0 else 999
        if L["pmax"] > 0:
            self.power_cd = random.uniform(L["pmin"], L["pmax"])
        self.state = "intro"
        self.intro_timer = 3 * FPS
        self.paused = False

    def after_intro(self):
        if self.level == 1 and not self.tut_done:
            self.state = "tutorial"
            self.tut_t = 0.0
            self.say(1)
        else:
            if self.level == BONUS:
                self.say(11)
            elif self.level > 1:
                self.say(33)
            self.state = "play"

    def shuffle_baskets(self):
        prev = list(self.order)
        for _ in range(200):
            new = list(self.order)
            random.shuffle(new)
            if new != prev and new != self.pick:
                self.order = new
                return

    # ----- Tutorial -----
    def tutorial_demo(self):
        return [(self.pick[0], 0, -60, -200), (self.pick[2], 2, 70, 0)]

    def update_tutorial(self):
        self.tut_t += DT
        self.update_speech()
        if self.tut_t >= self.TUT_DEMO * 2 + 0.3:
            self.tut_done = True
            self.say(9, force=True)
            self.state = "play"

    def draw_tutorial(self):
        self.draw_play(overlay=False)
        demos = self.tutorial_demo()
        idx = int(self.tut_t // self.TUT_DEMO)
        if idx < len(demos):
            lt = self.tut_t - idx * self.TUT_DEMO
            ftype, bidx, sx0, dx = demos[idx]
            if lt < 1.85:
                if lt < 0.85:
                    x, y = sx0, 125
                    hand_scale = 1.0 if lt < 0.6 else 0.82
                else:
                    p = (lt - 0.85) / 1.0
                    x = sx0 + (dx - sx0) * p
                    y = 125 - 235 * p
                    hand_scale = 0.82
                    nm = "basket_%d" % self.order[bidx]
                    draw(self.screen, nm, -200 + bidx * 100, -149, 1.0, surf=bright(nm, 1.0, 45))
                draw(self.screen, "fruit_%d" % ftype, x, y, 1.2)
                draw(self.screen, "hand", x + 8, y - 39, hand_scale)
            elif lt < 2.35:
                draw(self.screen, "plus10", dx, -85)
        self.draw_bubble()

    # ----- Spawning -----
    def spawn_fruit_wave(self):
        L = self.L
        nb = 1
        if random.randint(1, 100) <= L["fb"]:
            nb = random.randint(2, 3)
            if self.level < 5:
                nb = 2
        slot = random.randint(1, 3)
        for i in range(nb):
            self.pending.append([i * 0.12, slot])
            slot += 1
            if slot > 3:
                slot = 1
        extra = random.uniform(L["smin"], L["smax"]) * 0.6 * (nb - 1) if nb > 1 else 0
        self.spawn_cd = random.uniform(L["smin"], L["smax"]) + extra + 0.12 * nb

    def make_fruit(self, slot):
        L = self.L
        ftype = random.choice(self.pick)
        if random.randint(1, 100) <= L["gold"]:
            ftype = GOLD
        is_rot = ftype != GOLD and random.randint(1, 100) <= L["rotc"]
        x = -105 + (slot - 1) * 85 + random.uniform(0, 55)
        self.fruits.append(Fruit(self, x, ftype, is_rot))

    # ----- Main update -----
    def update_play(self):
        dt = DT
        if self.freeze_left > 0:
            self.freeze_left = max(0.0, self.freeze_left - dt)
        else:
            self.clock += dt
        if self.bee_shield > 0:
            self.bee_shield = max(0.0, self.bee_shield - dt)
        L = self.L
        sev = SHUFFLE_EVERY[self.level - 1]
        if sev > 0:
            if self.warn_left > 0:
                self.warn_left -= 1
                if self.warn_left == 0:
                    self.shuffle_baskets()
            elif self.clock - self.last_shuffle > sev:
                self.last_shuffle = self.clock
                self.warn_left = int(0.7 * FPS)
        self.spawn_cd -= dt
        if self.spawn_cd <= 0:
            self.spawn_fruit_wave()
        for p in self.pending:
            p[0] -= dt
        for p in [p for p in self.pending if p[0] <= 0]:
            self.make_fruit(p[1])
            self.pending.remove(p)
        if L["bmax"] > 0:
            if self.bee_burst_left > 0:
                self.bee_burst_cd -= dt
                if self.bee_burst_cd <= 0:
                    self.bee_dir += 1
                    if self.bee_dir > 2 + L["dir"]:
                        self.bee_dir = 1
                    self.bees.append(Bee(self, self.bee_dir))
                    self.bee_burst_left -= 1
                    self.bee_burst_cd = 0.3
                    if self.bee_burst_left == 0:
                        self.bee_cd = random.uniform(L["bmin"], L["bmax"])
            else:
                self.bee_cd -= dt
                if self.bee_cd <= 0:
                    if self.bee_shield > 0:
                        self.bee_cd = random.uniform(L["bmin"], L["bmax"])
                    else:
                        self.bee_burst_left = L["burst"]
                        self.bee_burst_cd = 0.0
        if L["pmax"] > 0:
            self.power_cd -= dt
            if self.power_cd <= 0:
                self.powers.append(PowerUp(self))
                self.power_cd = random.uniform(L["pmin"], L["pmax"])
        mx, my = pygame.mouse.get_pos()
        if self.held is not None:
            self.held.x = max(-235, min(235, (mx - W / 2) / S))
            self.held.y = max(-175, min(175, (H / 2 - my) / S))
        for f in self.fruits:
            f.update()
        self.fruits = [f for f in self.fruits if not f.dead]
        for b in self.bees:
            b.update()
        self.bees = [b for b in self.bees if not b.dead]
        for p in self.powers:
            p.update()
        self.powers = [p for p in self.powers if not p.dead]
        self.glows = [[x, kind, left - 1] for x, kind, left in self.glows if left > 1]
        self.popups = [[x, y + 2, n, k + 1] for x, y, n, k in self.popups if k < 16]
        self.booms = [[x, y, k + 1] for x, y, k in self.booms if k < 12]
        if self.flash_left > 0:
            self.flash_left -= 1
        if self.trash_pulse > 0:
            self.trash_pulse -= 1
        if self.time_left() < 11 and not self.time_warned and self.level != BONUS:
            self.time_warned = True
            self.say(29)
        self.update_speech()
        if self.time_left() < 1 or self.lives < 1 or self.score >= self.target:
            self.end_level()

    def end_level(self):
        self.held = None
        self.fruits = []
        self.bees = []
        self.powers = []
        self.pending = []
        self.clear_speech()
        if self.level == BONUS:
            self.save["best_extra"] = max(self.save.get("best_extra", 0), self.eaten)
            self.save["best_sum"] = self.save.get("best_sum", 0) + self.score
            write_save(self.save)
            self.snd.play("Yay")
            self.state = "extra_done"
            self.extra_timer = 7 * FPS
            return
        if self.lives > 0 and self.score >= self.target:
            tl = max(0, self.time_left())
            stars = 1
            if self.mistakes < 3:
                stars += 1
            if tl * 100 >= self.L["time"] * 40:
                stars += 1
            if self.quest_complete:
                stars += 1
            stars = min(3, stars)
            self.result_stars = stars
            gained = self.score - self.score_at_start
            self.save["best_sum"] = self.save.get("best_sum", 0) + gained
            if stars > self.save["stars"][self.level - 1]:
                self.save["stars"][self.level - 1] = stars
            if self.level < 10 and self.save["unlocked"] < self.level + 1:
                self.save["unlocked"] = self.level + 1
            write_save(self.save)
            self.snd.play("Yay")
            self.say(2, force=True)
            self.state = "result"
            self.result_time = 0.0
            self.shown_stars = 0
            self.confetti = []
        else:
            self.snd.play("Oops")
            self.state = "fail"
            self.fail_timer = int(2.5 * FPS)

    # ----- Mouse input -----
    def click_play(self, mx, my):
        pr = img("pausebtn").get_rect(center=(sx(212), sy(132))).inflate(30, 30)
        if pr.collidepoint(mx, my):
            if self.held is not None:
                self.held.held = False
                self.held = None
            self.paused = True
            return
        if self.held is not None:
            return
        for p in reversed(self.powers):
            if p.hit(mx, my):
                self.use_power(p)
                return
        for b in reversed(self.bees):
            if b.hit(mx, my):
                self.hit_bee(b)
                return
        for f in reversed(self.fruits):
            if f.glide is None and f.hit(mx, my):
                f.held = True
                self.held = f
                return

    def use_power(self, p):
        if p.ptype == 1:
            self.freeze_left = 5.0
        elif p.ptype == 2:
            self.bee_shield = 8.0
            self.bees = []
        else:
            if self.lives < 3:
                self.lives += 1
            else:
                self.score += 20
                self.add_popup(p.x, p.y + 30, "plus20")
        self.snd.play("Power")
        p.dead = True

    def hit_bee(self, b):
        self.booms.append([b.x, b.y, 0])
        self.flash_left = 8
        self.bees.remove(b)
        self.lives -= 1
        self.combo = 0
        self.mult = 1
        self.mistakes += 1
        self.snd.play("Poof")
        self.snd.play("Boing")
        if self.level != BONUS:
            self.say(30 if self.lives == 1 else 28)

    def release(self, pos=None):
        f = self.held
        if f is None:
            return
        if pos is not None:
            f.x = max(-235, min(235, (pos[0] - W / 2) / S))
            f.y = max(-175, min(175, (H / 2 - pos[1]) / S))
        self.held = None
        f.held = False
        f.land = self.clock
        f.base_x = f.x
        f.phase = -f.y * 1.5
        if f.y < -108:
            self.drop_basket(f)
        elif f.rotten and -100 < f.y < -8 and abs(f.x - self.trash_x) < 45:
            self.snd.play("Ding")
            self.trash_pulse = 3
            f.dead = True

    def drop_basket(self, f):
        n = 5
        sp = 400 / (n - 1)
        slot = int(math.floor((f.x + 200 + sp / 2) / sp)) + 1
        slot = max(1, min(n, slot))
        glow_x = -200 + (slot - 1) * sp
        if (not f.rotten) and (f.type == GOLD or self.order[slot - 1] == f.type):
            self.on_correct(f, glow_x)
        else:
            self.on_wrong(f, glow_x)

    def on_correct(self, f, glow_x):
        self.glows.append([glow_x, 0, 10])
        self.eaten += 1
        self.corr_streak += 1
        self.wrong_streak = 0
        if self.level < 3 and self.eaten < 5 and f.type < GOLD:
            self.say(11 + f.type)
        elif self.level < BONUS and self.corr_streak % 5 == 0:
            self.say(random.choice(STREAK_IDS))
        elif self.level < BONUS and self.eaten % 3 == 0:
            self.say(random.choice(PRAISE_IDS))
        if f.type == GOLD:
            pts = 30
            self.snd.play("Sparkle")
            self.say(31)
        else:
            self.combo += 1
            self.mult = 1
            if self.combo >= 4:
                self.mult = 2
            if self.combo >= 8:
                self.mult = 3
            if self.combo in (4, 8):
                self.say(35)
            pts = 10 * self.mult
            if f.type == self.quest_type and not self.quest_complete:
                self.quest_done += 1
                if self.quest_done >= self.quest_count:
                    self.quest_complete = True
                    self.score += 30
                    self.add_popup(-150, 70, "plus30")
                    self.snd.play("Sparkle")
                    self.say(32)
            self.snd.play("Confirm")
        if self.level == BONUS:
            pts = 1
        self.score += pts
        if self.level != BONUS:
            self.add_popup(f.x, f.y + 30, "plus%d" % pts)
        f.dead = True

    def on_wrong(self, f, glow_x):
        L = self.L
        self.glows.append([glow_x, 1, 10])
        self.combo = 0
        self.mult = 1
        self.mistakes += 1
        self.wrong_streak += 1
        self.corr_streak = 0
        if self.level < BONUS:
            if self.wrong_streak >= 2:
                self.say(random.choice([7, 26]), force=True)
                self.wrong_streak = 0
            else:
                self.say(27)
        if L["wrong"] > 0:
            self.score -= L["wrong"]
            self.add_popup(f.x, f.y + 30, "minus5")
        self.snd.play("Oops")
        f.glide = (0.0, int(0.4 * FPS))

    # ----- Drawing -----
    def draw_bg(self):
        self.screen.blit(img("bg"), (0, 0))

    def draw_text(self, text, x, y, font=None, color=(255, 255, 255), shadow=True):
        font = font or self.font
        if shadow:
            s = font.render(text, True, (60, 40, 20))
            self.screen.blit(s, s.get_rect(center=(sx(x) + 2, sy(y) + 2)))
        s = font.render(text, True, color)
        self.screen.blit(s, s.get_rect(center=(sx(x), sy(y))))

    def draw_heart(self, x, y, color):
        cx, cy = sx(x), sy(y)
        r = 9
        pygame.draw.circle(self.screen, color, (cx - r // 2 - 2, cy - 3), r)
        pygame.draw.circle(self.screen, color, (cx + r // 2 + 2, cy - 3), r)
        pygame.draw.polygon(self.screen, color, [(cx - 2 * r + 1, cy + 1), (cx + 2 * r - 1, cy + 1), (cx, cy + 2 * r + 2)])

    def draw_play(self, overlay=True):
        self.draw_bg()
        if self.level == BONUS:
            hue = (self.clock * 0.35) % 1.0
            r, g, b = colorsys.hsv_to_rgb(hue, 0.9, 1.0)
            tint = pygame.Surface((W, H), pygame.SRCALPHA)
            tint.fill((int(r * 255), int(g * 255), int(b * 255), 70))
            self.screen.blit(tint, (0, 0))
        if self.freeze_left > 0:
            self.screen.blit(img("freeze"), (0, 0))
        draw(self.screen, "sq_b" if self.char_side == 1 else "sq_a", self.char_side * 205, -52, 0.85)
        ts = 0.8
        if self.trash_pulse > 0 and (self.trash_pulse // 3) % 2 == 0:
            ts = 0.98
        draw(self.screen, "trash", self.trash_x, -55, ts)
        sp = 400 / 4
        for i in range(5):
            nm = "basket_%d" % self.order[i]
            x = -200 + i * sp
            if self.warn_left > 0 and (self.warn_left // 3) % 2 == 0:
                draw(self.screen, nm, x, -149, 1.0, surf=bright(nm, 1.0, 70))
            else:
                draw(self.screen, nm, x, -149, 1.0)
        for f in self.fruits:
            if f is not self.held:
                f.draw(self.screen)
        for p in self.powers:
            p.draw(self.screen)
        for b in self.bees:
            b.draw(self.screen)
        for x, kind, left in self.glows:
            nm = "glow_blue" if kind == 0 else "cross"
            y = -138 if kind == 0 else -120
            draw(self.screen, nm, x, y, 1.0, 255 * left / 10)
        if self.held is not None:
            self.held.draw(self.screen)
        for x, y, k in self.booms:
            draw(self.screen, "boom%d" % (min(5, k // 2) + 1), x, y, 0.85)
        for x, y, name, k in self.popups:
            draw(self.screen, name, x, y, 1.0, 255 * (1 - k / 16))
        if self.flash_left > 0:
            draw(self.screen, "flash", 0, 0, 1.0, 40 + 100 * self.flash_left / 8)
        self.draw_hud()
        if overlay:
            self.draw_bubble()

    def pill(self, rect, color=(90, 60, 30)):
        pygame.draw.rect(self.screen, (50, 30, 12), rect.inflate(6, 6), border_radius=14)
        pygame.draw.rect(self.screen, color, rect, border_radius=12)

    def text_px(self, text, cx, cy, font=None, color=(255, 255, 255)):
        font = font or self.font_small
        s = font.render(text, True, (40, 24, 8))
        self.screen.blit(s, s.get_rect(center=(cx + 2, cy + 2)))
        s = font.render(text, True, color)
        self.screen.blit(s, s.get_rect(center=(cx, cy)))

    def draw_hud(self):
        r1 = pygame.Rect(14, 12, 210, 44)
        r2 = pygame.Rect(14, 66, 210, 44)
        self.pill(r1)
        self.pill(r2)
        self.text_px("LEVEL %d" % self.level if self.level < BONUS else "BONUS!", r1.centerx, r1.centery, self.font, (255, 255, 255))
        self.text_px("Score: %d" % self.score, r2.centerx, r2.centery, self.font, (255, 235, 150))
        bx, bw, bh = 262, 250, 30
        if self.level != BONUS:
            gained = max(0, self.score - self.score_at_start)
            frac = min(1.0, gained / self.L["target"])
            r = pygame.Rect(bx, 14, bw, bh)
            self.pill(r)
            pygame.draw.rect(self.screen, (110, 200, 90), (r.x + 4, r.y + 4, int((bw - 8) * frac), bh - 8), border_radius=8)
            self.text_px("%d / %d" % (gained, self.L["target"]), r.centerx, r.centery)
        tl = max(0, self.time_left())
        tf = tl / self.L["time"]
        col = (80, 170, 240) if tf > 0.3 else (230, 80, 70)
        if self.freeze_left > 0:
            col = (150, 230, 255)
        r = pygame.Rect(bx, 60, bw, bh)
        self.pill(r)
        pygame.draw.rect(self.screen, col, (r.x + 4, r.y + 4, int((bw - 8) * tf), bh - 8), border_radius=8)
        self.text_px("%ds" % tl, r.centerx, r.centery)
        for i in range(3):
            hx = 600 + i * 50
            hy = 30
            cx, cy, rr = hx, hy, 9
            col_h = (230, 60, 80) if i < self.lives else (120, 110, 110)
            pygame.draw.circle(self.screen, col_h, (cx - rr // 2 - 2, cy - 3), rr)
            pygame.draw.circle(self.screen, col_h, (cx + rr // 2 + 2, cy - 3), rr)
            pygame.draw.polygon(self.screen, col_h, [(cx - 2 * rr + 1, cy + 1), (cx + 2 * rr - 1, cy + 1), (cx, cy + 2 * rr + 2)])
        if self.level != BONUS and self.quest_type > 0:
            draw(self.screen, "qf%d_%d_%d" % (self.quest_type, self.quest_count, min(self.quest_done, self.quest_count)), -198, 80, 0.8)
        if self.mult > 1 and self.level != BONUS:
            draw(self.screen, "x%d" % self.mult, -198, 38, 0.75)
        if self.freeze_left > 0:
            draw(self.screen, "pu1", 214, 50, 0.6)
        elif self.bee_shield > 0:
            draw(self.screen, "pu2", 214, 50, 0.6)
        draw(self.screen, "pausebtn", 212, 132)

    def draw_overlay_text_panel(self, lines, buttons):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 130))
        self.screen.blit(shade, (0, 0))
        pw, ph = 440, 500
        pygame.draw.rect(self.screen, (255, 244, 214), (W // 2 - pw // 2, H // 2 - ph // 2, pw, ph), border_radius=24)
        pygame.draw.rect(self.screen, (160, 100, 50), (W // 2 - pw // 2, H // 2 - ph // 2, pw, ph), 6, border_radius=24)
        for text, y in lines:
            self.draw_text(text, 0, y, self.font_big, (140, 80, 30), shadow=False)
        self.pause_buttons = []
        for text, y in buttons:
            r = pygame.Rect(0, 0, 320, 64)
            r.center = (W // 2, sy(y))
            pygame.draw.rect(self.screen, (120, 200, 100), r, border_radius=18)
            pygame.draw.rect(self.screen, (60, 120, 50), r, 4, border_radius=18)
            self.draw_text(text, 0, y, self.font, (255, 255, 255))
            self.pause_buttons.append((r, text))

    # ----- Screens -----
    def draw_title(self):
        self.draw_bg()
        self.screen.blit(img("title"), (0, 0))
        sc = 1.0 + 0.04 * math.sin(self.t * 5)
        draw(self.screen, "play", 0, -86, sc)

    def level_pos(self, n):
        k = n - 1
        return (k % 5) * 76 - 152, 28 - 86 * (k // 5)

    def extra_status(self):
        star_sum = sum(self.save["stars"])
        total = self.save.get("best_sum", 0)
        pp = min(total, EXTRA_NEED)
        prog = star_sum // 3 + (pp * 10) // EXTRA_NEED
        is_open = star_sum >= 30 and total >= EXTRA_NEED
        return prog, is_open

    def draw_menu(self):
        self.draw_bg()
        self.screen.blit(img("menu"), (0, 0))
        for n in range(1, 11):
            x, y = self.level_pos(n)
            if n > self.save["unlocked"]:
                draw(self.screen, "l%d" % n, x, y)
            else:
                draw(self.screen, "b%d_%d" % (n, self.save["stars"][n - 1]), x, y)
        prog, is_open = self.extra_status()
        if is_open:
            draw(self.screen, "xl_open", 0, -161, 1.0 + 0.02 * math.sin(self.t * 6))
        else:
            draw(self.screen, "xl_%d" % min(20, prog), 0, -161)
        s = self.font.render(str(self.save.get("best_sum", 0)), True, (110, 70, 30))
        self.screen.blit(s, s.get_rect(center=(sx(-92), sy(-161))))
        hop = 10 * math.sin(self.hop * math.pi) if self.hop > 0 else 0
        draw(self.screen, "sq_b" if self.char_side == 1 else "sq_a", self.char_side * 218, -104 + hop, 0.75)
        self.draw_bubble()

    def draw_result(self):
        self.draw_bg()
        self.screen.blit(img("res_%d" % self.shown_stars), (0, 0))
        for c in self.confetti:
            c.draw(self.screen)
        if self.result_time > 1.8 + 0.5 * self.result_stars:
            sc = 1.0 + 0.04 * math.sin(self.t * 8)
            draw(self.screen, "btn_replay", -70, -92, sc)
            draw(self.screen, "btn_next", 70, -92, sc)
        self.draw_bubble()

    def draw_extra_done(self):
        self.draw_bg()
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 110))
        self.screen.blit(shade, (0, 0))
        pw, ph = 520, 320
        pygame.draw.rect(self.screen, (255, 244, 214), (W // 2 - pw // 2, H // 2 - ph // 2, pw, ph), border_radius=28)
        pygame.draw.rect(self.screen, (160, 100, 50), (W // 2 - pw // 2, H // 2 - ph // 2, pw, ph), 6, border_radius=28)
        self.draw_text("TIME'S UP!", 0, 60, self.font_big, (200, 60, 60), shadow=False)
        self.draw_text("Eaten: %d" % self.eaten, 0, 5, self.font_big, (140, 80, 30), shadow=False)
        self.draw_text("Best: %d" % self.save.get("best_extra", 0), 0, -50, self.font, (140, 80, 30), shadow=False)

    def update_result(self):
        self.result_time += DT
        want = min(self.result_stars, int((self.result_time - 0.6) / 0.5) + 1) if self.result_time > 0.6 else 0
        while self.shown_stars < want:
            self.shown_stars += 1
            self.snd.play("Ding")
            if self.shown_stars == self.result_stars:
                for _ in range(120):
                    self.confetti.append(Confetti())
        self.confetti = [c for c in self.confetti if c.update()]
        self.update_speech()

    def click_result(self, mx, my):
        if self.result_time <= 1.8 + 0.5 * self.result_stars:
            return
        rr = img("btn_replay").get_rect(center=(sx(-70), sy(-92)))
        rn = img("btn_next").get_rect(center=(sx(70), sy(-92)))
        if rr.collidepoint(mx, my):
            self.snd.play("Confirm")
            self.score = self.score_at_start
            self.start_level(self.level)
        elif rn.collidepoint(mx, my):
            self.snd.play("Confirm")
            if self.level >= 10:
                self.clear_speech()
                self.state = "win"
                self.win_timer = 6 * FPS
                self.confetti = [Confetti() for _ in range(150)]
            else:
                self.start_level(self.level + 1)

    def click_menu(self, mx, my):
        cr = img("sq_b").get_rect(center=(sx(self.char_side * 218), sy(-104)))
        if cr.collidepoint(mx, my):
            self.char_side = -self.char_side
            self.hop = 1.0
            self.snd.play("Confirm")
            return
        prog, is_open = self.extra_status()
        er = img("xl_open").get_rect(center=(sx(0), sy(-161)))
        if er.collidepoint(mx, my):
            if is_open:
                self.snd.play("Confirm")
                self.start_level(BONUS, fresh_score=0)
            else:
                self.snd.play("Oops")
            return
        for n in range(1, 11):
            x, y = self.level_pos(n)
            r = img("b1_0").get_rect(center=(sx(x), sy(y)))
            if r.collidepoint(mx, my):
                if n > self.save["unlocked"]:
                    self.snd.play("Oops")
                else:
                    self.snd.play("Confirm")
                    self.start_level(n, fresh_score=0)
                return

    def go_menu(self):
        self.state = "menu"
        self.clear_speech()
        if not self.menu_said:
            self.menu_said = True
            self.say(10)

    # ----- Main loop -----
    def run(self):
        running = True
        while running:
            self.t += DT
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN:
                    if e.key in (pygame.K_ESCAPE, pygame.K_p) and self.state == "play":
                        self.paused = not self.paused
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    mx, my = e.pos
                    if self.state == "title":
                        r = img("play").get_rect(center=(sx(0), sy(-86)))
                        if r.collidepoint(mx, my):
                            self.snd.play("Confirm")
                            self.go_menu()
                    elif self.state == "menu":
                        self.click_menu(mx, my)
                    elif self.state == "play":
                        if self.paused:
                            for r, text in self.pause_buttons:
                                if r.collidepoint(mx, my):
                                    if text == "Resume":
                                        self.paused = False
                                    elif text == "Restart":
                                        self.score = self.score_at_start
                                        self.start_level(self.level)
                                    elif text == "Menu":
                                        self.paused = False
                                        self.go_menu()
                                    break
                        else:
                            self.click_play(mx, my)
                    elif self.state == "result":
                        self.click_result(mx, my)
                elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    if self.state == "play" and not self.paused:
                        self.release(e.pos)

            if self.state == "intro":
                self.draw_play(overlay=False)
                self.screen.blit(img("intro_%d" % self.level), (0, 0))
                self.intro_timer -= 1
                if self.intro_timer <= 0:
                    self.after_intro()
            elif self.state == "tutorial":
                self.update_tutorial()
                if self.state == "tutorial":
                    self.draw_tutorial()
                else:
                    self.draw_play()
            elif self.state == "play":
                if not self.paused:
                    self.update_play()
                if self.state == "play":
                    self.draw_play()
                    if self.paused:
                        self.draw_overlay_text_panel([("PAUSED", 70)], [("Resume", 15), ("Restart", -45), ("Menu", -105)])
            elif self.state == "fail":
                self.draw_play(overlay=False)
                self.screen.blit(img("retry"), (0, 0))
                self.fail_timer -= 1
                if self.fail_timer <= 0:
                    self.score = self.score_at_start
                    self.start_level(self.level)
            elif self.state == "extra_done":
                self.draw_extra_done()
                self.extra_timer -= 1
                if self.extra_timer <= 0:
                    self.go_menu()
            elif self.state == "result":
                self.update_result()
                self.draw_result()
            elif self.state == "win":
                self.draw_menu()
                pygame.draw.rect(self.screen, (60, 36, 14), (W // 2 - 300, H // 2 - 110, 600, 200), border_radius=24)
                self.draw_text("YOU WIN!", 0, 40, self.font_big, (255, 220, 60))
                self.draw_text("You finished all 10 levels!", 0, -10, self.font)
                self.confetti = [c for c in self.confetti if c.update()]
                for c in self.confetti:
                    c.draw(self.screen)
                self.win_timer -= 1
                if self.win_timer <= 0:
                    self.go_menu()
            elif self.state == "title":
                self.draw_title()
            elif self.state == "menu":
                self.update_speech()
                if self.hop > 0:
                    self.hop = max(0.0, self.hop - DT * 4)
                self.draw_menu()

            pygame.display.flip()
            self.clk.tick(FPS)
        pygame.quit()


# ========== Start ==========
if __name__ == "__main__":
    Game().run()
