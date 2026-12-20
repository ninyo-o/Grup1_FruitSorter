# ========== Imports ==========
import json
import math
import os
import random
import sys
import zipfile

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
ASSET_VERSION = "3"


def ensure_assets():
    try:
        with open(os.path.join(ASSETS, "version.txt"), encoding="utf-8") as f:
            ready = f.read().strip() == ASSET_VERSION
    except OSError:
        ready = False
    zpath = os.path.join(HERE, "assets.zip")
    if not ready and os.path.exists(zpath):
        print("Unpacking assets...")
        with zipfile.ZipFile(zpath) as z:
            z.extractall(HERE)


ensure_assets()
with open(os.path.join(ASSETS, "sprites.json"), encoding="utf-8") as f:
    DATA = json.load(f)
COSTUMES = DATA["costumes"]
LISTS = DATA["lists"]
SAVE_FILE = os.path.join(HERE, "save.json")

# ========== Settings ==========
W, H = 960, 720
S = 2
FPS = 30
DT = 1.0 / FPS

with open(os.path.join(HERE, "levels.json"), encoding="utf-8") as f:
    LEVELS = json.load(f)
NUM_FRUITS = 14
GOLD = 15
BONUS = 11
EXTRA_NEED = 1500

FRUIT_COSTUMES = ["Strawberry", "Banana", "Orange", "Apple", "Watermelon", "Cherry",
                  "F7", "F8", "F9", "F10", "F11", "F12", "F13", "F14", "Golden"]
BASKET_COSTUMES = ["Strawberry", "Banana", "Orange", "Apple", "Watermelon",
                   "B6", "B7", "B8", "B9", "B10", "B11", "B12", "B13", "B14"]
SAY_TEXT = LISTS["SayText"]
BUB_X = LISTS["BubX"]
BUB_Y = LISTS["BubY"]
BUB_T = LISTS["BubT"]
PRAISE_IDS = LISTS["PraiseIds"]
STREAK_IDS = LISTS["StreakIds"]
WRONG_IDS = LISTS["WrongIds"]
MUSIC_VOL = LISTS["MusicVolMap"]
SFX_VOL = LISTS["SfxVolMap"]

START_LAYERS = ["RedFlash", "FreezeFx", "Basket", "Fruit", "Bee", "Heart", "ScoreDigit", "GameOverPanel",
                "LevelBadge", "ProgressBar", "TimeBar", "ScorePlaque", "HudDigit", "QuestHud", "ComboBadge",
                "PowerStatus", "PauseButton", "PowerUp", "Boom", "PointPop", "DemoFruit", "TutorialHand",
                "Banner", "ResultPanel", "ResultButton", "Confetti", "Character", "Bubble", "TrashCan",
                "GlowFx", "ExtraButton", "SignBoard", "TotalDigit", "TitleScreen", "PlayButton", "MenuPanel",
                "HomeButton", "LevelButton", "PausePanel", "MenuButton"]


# ========== Scratch helpers ==========
def sx(x):
    return W / 2 + x * S


def sy(y):
    return H / 2 - y * S


def stage_xy(pos):
    return (pos[0] - W / 2) / S, (H / 2 - pos[1]) / S


def rnd(a, b):
    lo, hi = min(a, b), max(a, b)
    if float(lo).is_integer() and float(hi).is_integer():
        return random.randint(int(lo), int(hi))
    return random.uniform(lo, hi)


def ssin(deg):
    return math.sin(math.radians(deg))


def hit_chance(percent):
    return not rnd(1, 100) > percent


# ========== Images ==========
_base = {}
_scaled = {}
_masks = {}
_fonts = {}


def load_png(rel):
    if rel not in _base:
        _base[rel] = pygame.image.load(os.path.join(ASSETS, "sprites", rel)).convert_alpha()
    return _base[rel]


def costume_surface(sprite, name, size=100, bright=0, variant=None):
    key = (sprite, name, round(size, 1), int(round(bright)), variant)
    if key in _scaled:
        return _scaled[key]
    rel, cx, cy = COSTUMES[sprite + "/" + name]
    if variant:
        rel = rel[:-4] + "_" + variant + ".png"
    surf = load_png(rel)
    k = size / 100.0
    if abs(k - 1) > 0.001:
        surf = pygame.transform.smoothscale(surf, (max(1, round(surf.get_width() * k)), max(1, round(surf.get_height() * k))))
    b = int(round(bright * 255 / 100))
    if b:
        surf = surf.copy()
        flag = pygame.BLEND_RGB_ADD if b > 0 else pygame.BLEND_RGB_SUB
        surf.fill((abs(b), abs(b), abs(b)), special_flags=flag)
    _scaled[key] = (surf, cx * k, cy * k)
    return _scaled[key]


def get_font(names, px, bold=True):
    key = (names, px, bold)
    if key not in _fonts:
        path = None
        for n in names.split(","):
            path = pygame.font.match_font(n.strip(), bold=bold)
            if path:
                break
        f = pygame.font.Font(path, px)
        if path is None:
            f.set_bold(bold)
        _fonts[key] = f
    return _fonts[key]


def digit_surface(ch, size):
    key = ("digit", ch, round(size, 1))
    if key not in _scaled:
        k = 2 * size / 100.0
        font = get_font("arial,liberationsans,dejavusans", max(6, round(40 * k)))
        glyph = font.render(ch, True, (74, 47, 23))
        cx = glyph.get_width() / 2
        cy = font.get_ascent() - 14 * k
        _scaled[key] = (glyph, cx, cy)
    return _scaled[key]


def panel_surface(name):
    key = ("panel", name)
    if key not in _scaled:
        base, cx, cy = costume_surface("GameOverPanel", name)
        surf = base.copy()
        title = {"win": "YOU WIN!", "time": "TIME'S UP!", "game over": "GAME OVER"}[name]
        label = "Eaten:" if name == "time" else "Score:"
        big = get_font("trebuchetms,arialroundedmtbold,arial,dejavusans", 92)
        small = get_font("trebuchetms,arialroundedmtbold,arial,dejavusans", 68)
        dark = big.render(title, True, (74, 47, 23))
        light = big.render(title, True, (255, 243, 214))
        base_y = cy - 38.8 * 2 - big.get_ascent()
        x0 = cx - 6 * 2 - dark.get_width() / 2
        for a in range(0, 360, 20):
            surf.blit(dark, (x0 + 7 * math.cos(math.radians(a)), base_y + 7 * math.sin(math.radians(a))))
        surf.blit(dark, (x0, base_y))
        surf.blit(light, (cx - 4 * 2 - light.get_width() / 2, base_y))
        lab = small.render(label, True, (63, 122, 74))
        surf.blit(lab, (cx - 109 * 2, cy + 46.2 * 2 - small.get_ascent()))
        _scaled[key] = (surf, cx, cy)
    return _scaled[key]


def surface_mask(key, surf):
    if key not in _masks:
        _masks[key] = pygame.mask.from_surface(surf, 10)
    return _masks[key]


class Look:
    __slots__ = ("sprite", "costume", "x", "y", "size", "ghost", "bright", "variant", "kind", "click")

    def __init__(self, sprite, costume, x, y, size=100, ghost=0, bright=0, variant=None, kind="costume", click=None):
        self.sprite = sprite
        self.costume = costume
        self.x = x
        self.y = y
        self.size = size
        self.ghost = ghost
        self.bright = bright
        self.variant = variant
        self.kind = kind
        self.click = click

    def surface(self):
        if self.kind == "digit":
            return digit_surface(self.costume, self.size), ("digit", self.costume, round(self.size, 1))
        if self.kind == "panel":
            return panel_surface(self.costume), ("panel", self.costume)
        key = (self.sprite, self.costume, round(self.size, 1), int(round(self.bright)), self.variant)
        return costume_surface(self.sprite, self.costume, self.size, self.bright, self.variant), key

    def draw(self, screen):
        if self.ghost >= 100:
            return
        (surf, cx, cy), _ = self.surface()
        if self.ghost > 0:
            surf = surf.copy()
            surf.set_alpha(round(255 * (1 - self.ghost / 100.0)))
        screen.blit(surf, (round(sx(self.x) - cx), round(sy(self.y) - cy)))

    def hit(self, mx, my):
        (surf, cx, cy), key = self.surface()
        lx = int(mx - (sx(self.x) - cx))
        ly = int(my - (sy(self.y) - cy))
        if 0 <= lx < surf.get_width() and 0 <= ly < surf.get_height():
            return bool(surface_mask(key, surf).get_at((lx, ly)))
        return False


# ========== Sounds ==========
class Audio:
    SFX = ("Confirm", "Pop", "Oops", "Boing", "Yay", "Poof", "Ding", "Sparkle", "Power")

    def __init__(self, save):
        self.ok = False
        self.sfx = {}
        self.voices = {}
        self.music_step = save.get("music_step", 3)
        self.sfx_step = save.get("sfx_step", 3)
        self.voice_mode = save.get("voice_mode", 1)
        try:
            pygame.mixer.init()
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(1)
            self.voice_channel = pygame.mixer.Channel(0)
            for n in self.SFX:
                p = os.path.join(ASSETS, "sounds", n + ".ogg")
                if os.path.exists(p):
                    self.sfx[n] = pygame.mixer.Sound(p)
            music = os.path.join(ASSETS, "sounds", "music.ogg")
            if os.path.exists(music):
                pygame.mixer.music.load(music)
                pygame.mixer.music.play(-1)
            self.ok = True
            self.apply_volume()
        except Exception as e:
            print("Could not start sound:", e)

    def apply_volume(self):
        if not self.ok:
            return
        for s in self.sfx.values():
            s.set_volume(SFX_VOL[self.sfx_step] / 100.0)
        pygame.mixer.music.set_volume(MUSIC_VOL[self.music_step] / 100.0)

    def play(self, name):
        if self.ok and name in self.sfx:
            self.sfx[name].play()

    def voice_sound(self, sid):
        key = (self.voice_mode, sid)
        if key not in self.voices:
            p = os.path.join(ASSETS, "voice", str(self.voice_mode), "%d.ogg" % sid)
            self.voices[key] = pygame.mixer.Sound(p) if os.path.exists(p) else None
        return self.voices[key]

    def speak(self, sid):
        if not self.ok:
            return 0.0
        snd = self.voice_sound(sid)
        if snd is None:
            return 0.0
        self.voice_channel.play(snd)
        return snd.get_length()


# ========== Save data ==========
def load_save():
    data = {"unlocked": 1, "stars": [0] * 10, "best_sum": 0, "best_extra": 0,
            "music_step": 3, "sfx_step": 3, "voice_mode": 1}
    try:
        with open(SAVE_FILE, encoding="utf-8") as f:
            data.update(json.load(f))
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
class Task:
    __slots__ = ("left", "fn", "tag", "cancelled")

    def __init__(self, left, fn, tag):
        self.left = left
        self.fn = fn
        self.tag = tag
        self.cancelled = False


class Fruit:
    def __init__(self, game, slot):
        g = game
        L = g.L
        self.g = g
        t = g.pick[rnd(1, L["nfruit"]) - 1]
        if hit_chance(L["gold"]):
            t = GOLD
        self.type = t
        self.rotten = hit_chance(L["rotc"]) and t != GOLD
        self.penalized = False
        self.held = False
        self.gliding = None
        self.dead = False
        self.land = g.clock
        self.color = 0
        self.bright = 0
        self.ghost = 100
        if self.rotten:
            self.color = 60
            self.bright = -25
            g.rot_first()
        self.x = -105 + (slot - 1) * 85 + rnd(0, 55)
        self.y = 118.0
        self.base_x = self.x
        self.phase = rnd(0, 360)

    def update(self):
        g = self.g
        L = g.L
        if self.gliding is not None:
            x0, y0, frame = self.gliding
            frame += 1
            p = min(1.0, frame / 12.0)
            self.y = y0 + (0 - y0) * p
            if p >= 1:
                self.gliding = None
                self.after_drop()
            else:
                self.gliding = (x0, y0, frame)
        elif not self.held and not g.paused:
            if self.y > -90:
                self.y -= L["speed"]
                if self.y > 105:
                    self.ghost = (self.y - 105) * 5
                elif L["fog"] == 0:
                    self.ghost = 0
                if L["zig"] == 1:
                    self.x = self.base_x + 30 * ssin(self.y * 1.5 + self.phase)
                if L["fog"] == 1:
                    self.ghost = (self.y + 90) * 0.27
                self.land = g.clock
            else:
                self.ghost = 0
                if not self.penalized:
                    if not self.rotten and g.clock - self.land > L["rottime"] - 1.5 and self.type != GOLD:
                        self.color = 60
                    if self.rotten or g.clock - self.land > L["rottime"]:
                        if self.type == GOLD or g.level == BONUS:
                            g.audio.play("Pop")
                            self.dead = True
                            return
                        self.rotten = True
                        self.penalized = True
                        self.color = 60
                        self.bright = -25
                        if L["rotpen"] > 0:
                            g.score -= L["rotpen"]
                            g.add_pop(self.x, self.y + 30, "minus%d" % L["rotpen"])
                        g.combo = 0
                        g.mult = 1
                        g.mistakes += 1
                        g.rot_first()
        if self.type == GOLD:
            self.bright = 18 * ssin(g.clock * 400)

    def grab(self):
        g = self.g
        if g.holding or g.game_over or g.paused or self.gliding is not None:
            return
        g.holding = self
        self.held = True
        if not self.rotten:
            self.color = 0
        self.ghost = 0

    def drop(self):
        g = self.g
        g.holding = None
        if self.y < -108:
            sp = 400 / (g.L["nbask"] - 1)
            slot = int(math.floor((self.x + 200 + sp / 2) / sp)) + 1
            slot = max(1, min(g.L["nbask"], slot))
            glow_x = -200 + (slot - 1) * sp
            if not self.rotten and (g.order[slot - 1] == self.type or self.type == GOLD):
                g.on_correct(self, glow_x)
                self.dead = True
                return
            g.on_wrong(self, glow_x)
            self.gliding = (self.x, self.y, 0)
            return
        if self.rotten and -100 < self.y < -8 and abs(self.x - g.trash_x) < 45:
            g.trash_ok()
            g.audio.play("Ding")
            self.dead = True
            return
        self.after_drop()

    def after_drop(self):
        self.land = self.g.clock
        self.base_x = self.x
        self.phase = -self.y * 1.5
        self.held = False

    def look(self):
        variant = None
        if self.type != GOLD and self.color:
            variant = "rot" if self.bright < 0 else "warn"
        bright = self.bright if self.type == GOLD else 0
        return Look("Fruit", FRUIT_COSTUMES[self.type - 1], self.x, self.y, 120, self.ghost, bright, variant,
                    click=self.grab)


class Bee:
    def __init__(self, game, dirk):
        self.g = game
        L = game.L
        self.ghost = 0
        bf = rnd(85, 125) / 100.0
        v = (L["speed"] + 0.8) * bf
        self.base_y = rnd(-40, 40)
        self.base_x = rnd(-100, 150)
        self.vert = False
        if dirk == 1:
            self.costume = "bee_right"
            self.x, self.y = -250.0, float(self.base_y)
            self.v = v
            self.steps = math.ceil(540 / v)
        elif dirk == 2:
            self.costume = "bee_left"
            self.x, self.y = 250.0, float(self.base_y)
            self.v = -v
            self.steps = math.ceil(540 / v)
        else:
            self.costume = "bee_right"
            self.vert = True
            self.x, self.y = float(self.base_x), 125.0
            self.ghost = 100
            self.v = -v
            self.steps = math.ceil(320 / v)
        self.dead = False

    def update(self):
        if self.g.paused:
            return
        if not self.vert:
            self.x += self.v
            self.y = self.base_y + 12 * ssin(self.x * 4)
        else:
            self.y += self.v
            self.x = self.base_x + 14 * ssin(self.y * 4)
            self.ghost = (self.y - 105) * 5 if self.y > 105 else 0
        self.steps -= 1
        if self.steps < 1:
            self.dead = True

    def clicked(self):
        g = self.g
        if g.game_over or g.paused:
            return
        g.lives -= 1
        g.combo = 0
        g.mult = 1
        g.mistakes += 1
        g.say(30 if g.lives == 1 else 28)
        g.boom(self.x, self.y)
        g.audio.play("Poof")
        g.audio.play("Boing")
        self.dead = True

    def look(self):
        return Look("Bee", self.costume, self.x, self.y, 100, self.ghost, click=self.clicked)


class PowerUp:
    def __init__(self, game):
        self.g = game
        self.ptype = rnd(1, 3)
        if self.ptype == 3 and game.lives >= 3:
            self.ptype = rnd(1, 2)
        self.x = rnd(-105, 160)
        self.y = 118.0
        self.land = game.clock
        self.ghost = 100
        self.dead = False

    def update(self):
        g = self.g
        if g.paused:
            return
        if self.y > -75:
            self.y -= g.L["speed"] * 0.8
            self.ghost = (self.y - 105) * 5 if self.y > 105 else 0
            self.land = g.clock
        elif g.clock - self.land > 4:
            self.dead = True

    def clicked(self):
        g = self.g
        if g.game_over or g.paused:
            return
        if self.ptype == 1:
            g.freeze_left = 5.0
        elif self.ptype == 2:
            g.bee_shield = 8.0
            g.bees = []
        elif g.lives < 3:
            g.lives += 1
        else:
            g.score += 20
            g.add_pop(self.x, self.y + 30, "plus20")
        g.audio.play("Power")
        self.dead = True

    def look(self):
        return Look("PowerUp", "pu%d" % self.ptype, self.x, self.y, 100, self.ghost, click=self.clicked)


class Confetti:
    def __init__(self):
        self.x = rnd(-230, 230)
        self.y = rnd(170, 230)
        self.c = rnd(1, 6)
        self.size = rnd(70, 130)
        self.fall = rnd(3, 6)
        self.drift = rnd(-20, 20) / 10.0

    def update(self):
        self.y -= self.fall
        self.x += self.drift
        self.c = self.c % 6 + 1
        return self.y >= -160

    def look(self):
        return Look("Confetti", "c%d" % self.c, self.x, self.y, self.size)


# ========== Game ==========
class Game:
    def __init__(self):
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        pygame.display.set_caption("Fruit Sorting Kids")
        self.screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
        self.clk = pygame.time.Clock()
        self.backdrop = pygame.image.load(os.path.join(ASSETS, "stage", "backdrop.jpg")).convert()
        self.bonus_frames = {}
        self.save = load_save()
        self.audio = Audio(self.save)
        self.layers = list(START_LAYERS)
        self.tasks = []
        self.clock = 0.0
        self.level = 1
        self.score = 0
        self.score_at_start = 0
        self.target = 0
        self.level_time = 0
        self.time = 0
        self.char_side = 1
        self.hop = 0
        self.hop_frames = []
        self.tut_done = False
        self.menu_said = False
        self.rot_seen = 0
        self.pick = [1, 2, 3, 4, 5]
        self.order = [1, 1, 1, 1, 1]
        self.basket_bright = [0, 0, 0, 0, 0]
        self.speaking = False
        self.speak_left = 0.0
        self.pending = 0
        self.bubble = None
        self.bubble_left = 0.0
        self.stage_color = 0
        self.stage_color_tick = 0
        self.reset_level_vars()
        self.show_title()

    # ----- Helpers -----
    def reset_level_vars(self):
        self.fruits = []
        self.bees = []
        self.powers = []
        self.pops = []
        self.confetti = []
        self.lives = 3
        self.combo = 0
        self.mult = 1
        self.mistakes = 0
        self.eaten = 0
        self.corr_streak = 0
        self.wrong_streak = 0
        self.quest_type = 0
        self.quest_count = 0
        self.quest_done = 0
        self.quest_complete = False
        self.freeze_left = 0.0
        self.bee_shield = 0.0
        self.holding = None
        self.game_over = True
        self.paused = False
        self.in_menu = False
        self.title_on = False
        self.state = "none"
        self.time_warned = False
        self.last_shuffle = 0.0
        self.banner = None
        self.panel = None
        self.panel_digits = False
        self.result_costume = None
        self.result_buttons = None
        self.result_choice = 0
        self.glow = None
        self.boom_anim = None
        self.flash = []
        self.trash_size = 80
        self.combo_size = []
        self.demo = None
        self.hand = None

    @property
    def L(self):
        return LEVELS[self.level - 1]

    @property
    def trash_x(self):
        return self.char_side * -205

    def after(self, seconds, fn, tag="fx"):
        self.tasks.append(Task(seconds, fn, tag))

    def cancel(self, *tags):
        for t in self.tasks:
            if t.tag in tags:
                t.cancelled = True
        self.tasks = [t for t in self.tasks if not t.cancelled]

    def run_tasks(self):
        due = []
        for t in self.tasks:
            t.left -= DT
            if t.left <= 1e-9:
                due.append(t)
        self.tasks = [t for t in self.tasks if t not in due]
        for t in due:
            if not t.cancelled:
                t.fn()

    def to_front(self, name):
        self.layers.remove(name)
        self.layers.append(name)

    def add_pop(self, x, y, name):
        self.pops.append([x, y, name, 0])
        self.to_front("PointPop")

    def boom(self, x, y):
        self.to_back("RedFlash")
        self.flash = [15 + 10 * i for i in range(9)]
        self.after(0.03, lambda: self.start_boom(x, y))

    def to_back(self, name):
        self.layers.remove(name)
        self.layers.insert(0, name)

    def start_boom(self, x, y):
        self.boom_anim = [x, y, 0.0]
        self.to_front("Boom")

    def glow_at(self, x, kind):
        self.glow = [x, "glow_blue" if kind == 1 else "cross", 0]
        self.to_front("GlowFx")

    def trash_ok(self):
        self.trash_size = 98
        self.after(0.08, lambda: setattr(self, "trash_size", 80))

    def trash_hint(self):
        for i in range(5):
            self.after(0.36 * i, lambda: setattr(self, "trash_size", 100))
            self.after(0.36 * i + 0.18, lambda: setattr(self, "trash_size", 80))

    def flash_basket(self, idx, value, on, off, times):
        for i in range(times):
            self.after((on + off) * i, lambda: self.set_bright(idx, value), "level")
            self.after((on + off) * i + on, lambda: self.set_bright(idx, 0), "level")

    def set_bright(self, idx, value):
        if idx is None:
            self.basket_bright = [value] * 5
        else:
            self.basket_bright[idx] = value

    def baskets_update(self):
        self.set_bright(None, 40)
        self.after(0.15, lambda: self.set_bright(None, 0), "level")

    def shuffle(self):
        prev = list(self.order)
        while True:
            i = 5
            for _ in range(4):
                j = rnd(1, i)
                self.order[i - 1], self.order[j - 1] = self.order[j - 1], self.order[i - 1]
                i -= 1
            if self.order != prev and self.order != self.pick:
                break

    # ----- Speech bubbles -----
    def say(self, sid, force=False):
        if not self.speaking:
            self.speaking = True
            self.say_run(sid)
        elif force:
            self.pending = sid

    def say_run(self, sid):
        by = -92 if self.in_menu else -52
        self.bubble = (sid, self.char_side * BUB_X[sid - 1], by + BUB_Y[sid - 1])
        self.bubble_left = BUB_T[sid - 1]
        self.to_front("Bubble")
        voice = self.audio.speak(sid)
        self.speak_left = max(voice, BUB_T[sid - 1]) + 0.05

    def update_speech(self):
        if self.bubble is not None:
            self.bubble_left -= DT
            if self.bubble_left <= 0:
                self.bubble = None
        if self.speaking:
            self.speak_left -= DT
            if self.speak_left <= 0:
                if self.pending > 0:
                    sid = self.pending
                    self.pending = 0
                    self.say_run(sid)
                else:
                    self.speaking = False

    def rot_first(self):
        if self.rot_seen < 2 and not self.speaking:
            self.rot_seen += 1
            self.say(8)
            self.trash_hint()

    def cycle_voice(self):
        self.audio.voice_mode = self.audio.voice_mode % 3 + 1
        self.save["voice_mode"] = self.audio.voice_mode
        write_save(self.save)
        self.say(3, force=True)

    # ----- Title and menu -----
    def show_title(self):
        self.cancel("level", "flow")
        self.in_menu = True
        self.game_over = True
        self.paused = False
        self.holding = None
        self.title_on = True
        self.state = "title"
        self.bubble = None
        self.banner = None
        self.panel = None
        self.panel_digits = False
        self.stage_color = 0
        self.to_front("TitleScreen")
        self.to_front("PlayButton")

    def show_menu(self):
        self.cancel("level", "flow")
        self.in_menu = True
        self.game_over = True
        self.paused = False
        self.holding = None
        self.title_on = False
        self.state = "menu"
        self.banner = None
        self.panel = None
        self.panel_digits = False
        self.result_costume = None
        self.result_buttons = None
        self.confetti = []
        self.stage_color = 0
        stars = self.save["stars"]
        self.star_sum = sum(stars)
        best = self.save["best_sum"]
        pp = min(best, EXTRA_NEED)
        self.extra_prog = int(math.floor(self.star_sum / 3) + math.floor(pp * 10 / EXTRA_NEED))
        self.extra_open = self.star_sum >= 30 and best >= EXTRA_NEED
        for name in ("MenuPanel", "HomeButton", "LevelButton", "ExtraButton", "SignBoard", "Character", "TotalDigit"):
            self.to_front(name)
        if not self.menu_said:
            self.menu_said = True
            self.after(0.12, lambda: self.say(10), "flow")

    def menu_close(self):
        self.in_menu = False

    def level_pos(self, n):
        k = n - 1
        return (k % 5) * 76 - 152, 28 - 86 * (k // 5)

    def click_level(self, n):
        if not self.in_menu:
            return
        if n > self.save["unlocked"]:
            self.audio.play("Oops")
            return
        self.level = n
        self.score = 0
        self.menu_close()
        self.start_level()

    def click_extra(self):
        if not self.in_menu:
            return
        if self.extra_open:
            self.level = BONUS
            self.score = 0
            self.menu_close()
            self.start_level()
        else:
            self.audio.play("Oops")

    def click_character(self):
        if not self.in_menu:
            return
        self.char_side = -self.char_side
        self.audio.play("Confirm")
        self.hop_frames = [5, 10, 15, 20, 25, 20, 15, 10, 5, 0]

    # ----- Level start -----
    def start_level(self):
        self.cancel("level", "flow")
        keep_score = self.score
        self.reset_level_vars()
        self.score = keep_score
        L = self.L
        self.state = "intro"
        self.level_time = L["time"]
        self.score_at_start = self.score
        self.target = self.score + L["target"]
        self.time = self.level_time
        self.quest_count = L["qcount"]
        self.quest_type = L["qtype"]
        self.banner = "intro_%d" % self.level
        self.to_front("Banner")
        self.after(3.0, self.after_intro, "flow")

    def after_intro(self):
        self.banner = None
        L = self.L
        pool = list(range(1, NUM_FRUITS + 1))
        for i in range(1, 6):
            j = rnd(i, 14)
            pool[i - 1], pool[j - 1] = pool[j - 1], pool[i - 1]
        self.pick = pool[:5]
        self.order = list(self.pick)
        self.quest_type = self.pick[L["qtype"] - 1] if L["qtype"] > 0 else 0
        if self.level > 1:
            self.shuffle()
        self.baskets_update()
        if self.level == BONUS:
            self.say(11)
        if self.level == 1 and not self.tut_done:
            self.say(1)
            self.start_tutorial()
        else:
            self.begin_play()

    def begin_play(self):
        L = self.L
        self.clock = 0.0
        self.last_shuffle = 0.0
        self.game_over = False
        self.time_warned = False
        self.wrong_streak = 0
        self.corr_streak = 0
        self.state = "play"
        if 1 < self.level < BONUS:
            self.say(33)
        self.after(rnd(L["smin"], L["smax"]), self.fruit_loop, "level")
        if L["bmax"] > 0:
            self.bee_dir = rnd(1, 3)
            self.after(rnd(L["bmin"], L["bmax"]), self.bee_loop, "level")
        if L["pmax"] > 0:
            self.after(rnd(L["pmin"], L["pmax"]), self.power_loop, "level")

    # ----- Tutorial -----
    def start_tutorial(self):
        self.state = "tutorial"
        self.to_front("TutorialHand")
        self.tutorial_step(0, 0, -60, -200)

    def tutorial_step(self, n, bidx, x0, x1):
        self.demo = [self.pick[bidx], x0, 125.0]
        self.hand = 100
        self.after(0.6, lambda: setattr(self, "hand", 82), "flow")

        def move():
            self.flash_basket(bidx, 45, 0.15, 0.1, 3)
            self.demo_move = [(x1 - x0) / 30.0, -235 / 30.0, 30]

        def done():
            self.demo = None
            self.hand = 100
            self.audio.play("Confirm")
            self.add_pop(x1, -85, "plus10")
            self.after(0.5, lambda: setattr(self, "hand", None), "flow")
            if n == 0:
                self.after(0.8, lambda: self.tutorial_step(1, 2, 70, 0), "flow")
            else:
                self.after(0.8, self.end_tutorial, "flow")

        self.demo_done = done
        self.after(0.85, move, "flow")

    def end_tutorial(self):
        self.hand = None
        self.demo = None
        self.tut_done = True
        self.say(9, force=True)
        self.begin_play()

    def update_tutorial(self):
        mv = getattr(self, "demo_move", None)
        if self.demo is not None and mv:
            self.demo[1] += mv[0]
            self.demo[2] += mv[1]
            mv[2] -= 1
            if mv[2] <= 0:
                self.demo_move = None
                self.demo_done()

    # ----- Spawning -----
    def fruit_loop(self):
        if self.game_over:
            return
        L = self.L
        delay = 0
        if not self.paused:
            nb = 1
            slot = rnd(1, 3)
            if hit_chance(L["fb"]):
                nb = rnd(2, 3)
                if self.level < 5:
                    nb = 2
            for i in range(nb):
                self.after(0.12 * i, lambda s=slot: self.spawn_fruit(s), "level")
                slot = slot % 3 + 1
            delay = 0.12 * nb
            if nb > 1:
                delay += rnd(L["smin"], L["smax"]) * 0.6 * (nb - 1)
        self.after(delay + rnd(L["smin"], L["smax"]), self.fruit_loop, "level")

    def spawn_fruit(self, slot):
        if not self.game_over:
            self.fruits.append(Fruit(self, slot))

    def bee_loop(self):
        if self.game_over:
            return
        L = self.L
        delay = 0
        if not self.paused and self.bee_shield <= 0:
            for i in range(L["burst"]):
                self.bee_dir += 1
                if self.bee_dir > 2 + L["dir"]:
                    self.bee_dir = 1
                self.after(0.3 * i, lambda d=self.bee_dir: self.spawn_bee(d), "level")
            delay = 0.3 * L["burst"]
        self.after(delay + rnd(L["bmin"], L["bmax"]), self.bee_loop, "level")

    def spawn_bee(self, d):
        if not self.game_over:
            self.bees.append(Bee(self, d))

    def power_loop(self):
        if self.game_over:
            return
        if not self.paused:
            self.powers.append(PowerUp(self))
        L = self.L
        self.after(rnd(L["pmin"], L["pmax"]), self.power_loop, "level")

    # ----- Main update -----
    def update_clock(self):
        if self.paused:
            return
        if self.freeze_left > 0:
            self.freeze_left = max(0.0, self.freeze_left - DT)
        else:
            self.clock += DT
        if self.bee_shield > 0:
            self.bee_shield = max(0.0, self.bee_shield - DT)

    def update_play(self):
        L = self.L
        self.time = self.level_time - int(math.floor(self.clock))
        if self.time < 11 and not self.time_warned:
            self.time_warned = True
            self.say(29)
        se = L["shuffle_every"]
        if se > 0 and self.clock - self.last_shuffle > se:
            self.last_shuffle = self.clock
            self.flash_basket(None, 45, 0.1, 0.1, 3)
            self.after(0.7, self.do_shuffle, "level")
        if self.time < 1 or self.lives < 1 or self.score >= self.target:
            self.end_level()
            return
        if self.level == BONUS:
            self.stage_color_tick += 1
            if self.stage_color_tick >= 2:
                self.stage_color_tick = 0
                self.stage_color = (self.stage_color + 7) % 200

    def do_shuffle(self):
        self.shuffle()
        self.baskets_update()

    def update_objects(self):
        if self.holding is not None:
            x, y = stage_xy(pygame.mouse.get_pos())
            self.holding.x = max(-240, min(240, x))
            self.holding.y = max(-180, min(180, y))
        for f in self.fruits:
            f.update()
        self.fruits = [f for f in self.fruits if not f.dead]
        for b in self.bees:
            b.update()
        self.bees = [b for b in self.bees if not b.dead]
        for p in self.powers:
            p.update()
        self.powers = [p for p in self.powers if not p.dead]

    def update_effects(self):
        self.pops = [[x, y + 2, n, k + 1] for x, y, n, k in self.pops if k < 16]
        if self.glow is not None:
            self.glow[2] += 1
            if self.glow[2] > 10:
                self.glow = None
        if self.flash:
            self.flash.pop(0)
        if self.boom_anim is not None:
            self.boom_anim[2] += DT
            if self.boom_anim[2] > 0.07 * 6:
                self.boom_anim = None
        self.confetti = [c for c in self.confetti if c.update()]
        if self.combo_size:
            self.combo_size.pop(0)
        if self.hop_frames:
            self.hop = self.hop_frames.pop(0)
        if self.result_buttons is not None and self.result_buttons > 0:
            self.result_buttons -= 1
        if self.panel_digits is not False and self.panel_digits > 0:
            self.panel_digits -= 1

    # ----- Level end -----
    def level_end(self):
        self.cancel("level")
        self.game_over = True
        self.holding = None
        self.fruits = []
        self.bees = []
        self.powers = []
        self.pops = []
        self.confetti = []
        self.bubble = None
        self.glow = None
        self.stage_color = 0

    def end_level(self):
        self.level_end()
        if self.level == BONUS:
            self.save["best_extra"] = max(self.save["best_extra"], self.eaten)
            self.save["best_sum"] += self.score
            write_save(self.save)
            self.audio.play("Yay")
            self.show_panel("time")
            self.state = "extra"
            self.after(7, self.show_menu, "flow")
            return
        if self.lives > 0 and self.score >= self.target:
            self.save["best_sum"] += self.score - self.score_at_start
            stars = 1
            if self.mistakes < 3:
                stars += 1
            if self.time * 100 >= self.level_time * 40:
                stars += 1
            if self.quest_complete:
                stars += 1
            stars = min(3, stars)
            self.stars_earned = stars
            if stars > self.save["stars"][self.level - 1]:
                self.save["stars"][self.level - 1] = stars
            if self.save["unlocked"] < self.level + 1 and self.level < 10:
                self.save["unlocked"] = self.level + 1
            write_save(self.save)
            self.audio.play("Yay")
            self.result_choice = 0
            self.level_clear()
            self.say(2, force=True)
        else:
            self.state = "fail"
            self.audio.play("Oops")
            self.banner = "retry"
            self.to_front("Banner")
            self.after(2.5, self.after_fail, "flow")

    def after_fail(self):
        self.banner = None
        self.say(34)
        self.score = self.score_at_start
        self.start_level()

    def show_panel(self, name):
        self.panel = name
        self.to_front("GameOverPanel")
        self.panel_digits = 3
        self.to_front("ScoreDigit")

    # ----- Result screen -----
    def level_clear(self):
        self.state = "clear"
        self.result_costume = 0
        self.to_front("ResultPanel")
        for i in range(self.stars_earned):
            self.after(0.6 + 0.5 * i, self.next_star, "flow")
        t = 0.6 + 0.5 * self.stars_earned
        self.after(t, self.start_confetti, "flow")
        self.after(t + 0.55, self.show_result_buttons, "flow")

    def next_star(self):
        self.result_costume += 1
        self.audio.play("Ding")

    def start_confetti(self):
        self.to_front("Confetti")
        for i in range(6):
            self.after(0.05 * i, lambda: self.confetti.extend(Confetti() for _ in range(6)), "flow")

    def show_result_buttons(self):
        self.result_buttons = 6
        self.to_front("ResultButton")

    def click_result(self, choice):
        if self.result_choice != 0 or self.result_buttons is None:
            return
        self.result_choice = choice
        self.audio.play("Confirm")
        self.result_buttons = None
        self.result_costume = None
        self.confetti = []
        if choice == 2:
            self.score = self.score_at_start
            self.start_level()
        elif self.level == 10:
            self.state = "win"
            self.show_panel("win")
            self.after(6, self.show_menu, "flow")
        else:
            self.level += 1
            self.start_level()

    # ----- Pause menu -----
    def open_pause(self):
        if self.in_menu or self.game_over or self.paused:
            return
        self.paused = True
        if self.holding is not None:
            self.holding.after_drop()
            self.holding = None
        self.to_front("PausePanel")
        self.to_front("MenuButton")

    def pause_button(self, btn):
        if not self.paused:
            return
        a = self.audio
        if btn == 1 and a.music_step > 0:
            a.music_step -= 1
        elif btn == 2 and a.music_step < 5:
            a.music_step += 1
        elif btn == 3 and a.sfx_step > 0:
            a.sfx_step -= 1
        elif btn == 4 and a.sfx_step < 5:
            a.sfx_step += 1
        elif btn == 5:
            self.paused = False
            return
        elif btn == 6:
            self.restart_level()
            return
        elif btn == 7:
            self.to_menu()
            return
        else:
            return
        a.apply_volume()
        if btn in (3, 4):
            a.play("Confirm")
        self.save["music_step"] = a.music_step
        self.save["sfx_step"] = a.sfx_step
        write_save(self.save)

    def restart_level(self):
        self.paused = False
        self.level_end()
        self.score = self.score_at_start
        self.start_level()

    def to_menu(self):
        self.paused = False
        self.level_end()
        self.show_menu()

    # ----- Drawing -----
    def layer_looks(self, name):
        out = []
        play_hud = not self.in_menu
        if name == "Basket":
            size = 200 - 20 * 5
            for i in range(5):
                out.append(Look("Basket", BASKET_COSTUMES[self.order[i] - 1], -200 + i * 100, -149, size,
                                bright=self.basket_bright[i]))
        elif name == "Fruit":
            out = [f.look() for f in self.fruits]
        elif name == "Bee":
            out = [b.look() for b in self.bees]
        elif name == "PowerUp":
            out = [p.look() for p in self.powers]
        elif name == "Heart" and play_hud:
            for i in range(1, 4):
                if self.lives >= i:
                    out.append(Look("Heart", "heart", i * 26 + 112, 163, 80))
        elif name == "LevelBadge" and play_hud:
            out.append(Look("LevelBadge", "lv%d" % self.level, -198, 164, 80))
        elif name == "ProgressBar" and play_hud and self.level != BONUS:
            k = 0
            if self.target > self.score_at_start:
                k = int(math.floor((self.score - self.score_at_start) * 20 / (self.target - self.score_at_start)))
            out.append(Look("ProgressBar", "p%d" % max(0, min(20, k)), 0, 163, 80))
        elif name == "TimeBar" and play_hud:
            k = int(math.ceil(self.time * 20 / self.level_time)) if self.level_time > 0 else 20
            out.append(Look("TimeBar", "t%d" % max(0, min(20, k)), 0, 141, 80))
        elif name == "ScorePlaque" and play_hud:
            out.append(Look("ScorePlaque", "plaque", -198, 134, 80))
        elif name == "HudDigit" and play_hud:
            text = str(self.score)
            for i, ch in enumerate(text[:6]):
                out.append(Look("HudDigit", ch, i * 10 - (len(text) - 1) * 5 - 198, 128, 32, kind="digit"))
        elif name == "QuestHud" and play_hud and self.level != BONUS and self.quest_type > 0:
            done = min(self.quest_done, self.quest_count)
            out.append(Look("QuestHud", "qf%d_%d_%d" % (self.quest_type, self.quest_count, done), -198, 96, 80))
        elif name == "ComboBadge" and play_hud and not self.game_over and self.mult > 1 and self.level < BONUS:
            size = self.combo_size[0] if self.combo_size else 75
            out.append(Look("ComboBadge", "x%d" % self.mult, -198, 62, size))
        elif name == "PowerStatus" and play_hud:
            if self.freeze_left > 0:
                out.append(Look("PowerStatus", "pu1", 214, 104, 60))
            elif self.bee_shield > 0:
                out.append(Look("PowerStatus", "pu2", 214, 104, 60))
        elif name == "PauseButton" and play_hud and not self.game_over and not self.paused:
            out.append(Look("PauseButton", "pause", 212, 132, 85, click=self.open_pause))
        elif name == "FreezeFx" and play_hud and self.freeze_left > 0:
            out.append(Look("FreezeFx", "freeze", 0, 0))
        elif name == "RedFlash" and self.flash:
            out.append(Look("RedFlash", "flash", 0, 0, ghost=self.flash[0]))
        elif name == "Boom" and self.boom_anim is not None:
            k = min(5, int(self.boom_anim[2] / 0.07))
            out.append(Look("Boom", "boom%d" % (k + 1), self.boom_anim[0], self.boom_anim[1], 85))
        elif name == "PointPop":
            out = [Look("PointPop", n, x, y, ghost=4 * k) for x, y, n, k in self.pops]
        elif name == "GlowFx" and self.glow is not None:
            out.append(Look("GlowFx", self.glow[1], self.glow[0], -138, ghost=9 * self.glow[2]))
        elif name == "DemoFruit" and self.demo is not None:
            out.append(Look("Fruit", FRUIT_COSTUMES[self.demo[0] - 1], self.demo[1], self.demo[2], 120))
        elif name == "TutorialHand" and self.hand is not None and self.demo_pos() is not None:
            x, y = self.demo_pos()
            out.append(Look("TutorialHand", "hand", x + 8, y - 39, self.hand))
        elif name == "Banner" and self.banner:
            out.append(Look("Banner", self.banner, 0, 0))
        elif name == "ResultPanel" and self.result_costume is not None:
            out.append(Look("ResultPanel", "res_%d" % self.result_costume, 0, 0))
        elif name == "ResultButton" and self.result_buttons is not None:
            if self.result_buttons > 0:
                size = 60 + 10 * (5 - self.result_buttons)
            else:
                size = 100 + 4 * ssin(self.clock * 300)
            out.append(Look("ResultButton", "btn_replay", -70, -92, size, click=lambda: self.click_result(2)))
            out.append(Look("ResultButton", "btn_next", 70, -92, size, click=lambda: self.click_result(1)))
        elif name == "Confetti":
            out = [c.look() for c in self.confetti]
        elif name == "Character" and not self.title_on:
            cy = -92 if self.in_menu else -52
            out.append(Look("Character", "sq_b" if self.char_side == 1 else "sq_a", self.char_side * 205, cy + self.hop,
                            85, click=self.click_character))
        elif name == "Bubble" and self.bubble is not None:
            sid, x, y = self.bubble
            out.append(Look("Bubble", "b%d" % sid, x, y))
        elif name == "TrashCan" and not self.title_on and not self.in_menu:
            out.append(Look("TrashCan", "trash", self.trash_x, -55, self.trash_size))
        elif name == "GameOverPanel" and self.panel:
            out.append(Look("GameOverPanel", self.panel, 0, 0, kind="panel"))
        elif name == "ScoreDigit" and self.panel and self.panel_digits == 0:
            for i, ch in enumerate(str(self.score)):
                out.append(Look("ScoreDigit", ch, 25 + i * 28, -35, 100, kind="digit"))
        elif name == "TitleScreen" and self.title_on:
            out.append(Look("TitleScreen", "title", 0, 0))
        elif name == "PlayButton" and self.title_on:
            out.append(Look("PlayButton", "play", 0, -86, 100 + 4 * ssin(self.clock * 300), click=self.click_play))
        elif self.in_menu and not self.title_on:
            if name == "MenuPanel":
                out.append(Look("MenuPanel", "menu", 0, 0))
            elif name == "SignBoard":
                out.append(Look("SignBoard", "sign", 0, 162, 70))
            elif name == "HomeButton":
                out.append(Look("HomeButton", "home", -206, 148, click=self.click_home))
            elif name == "LevelButton":
                for n in range(1, 11):
                    x, y = self.level_pos(n)
                    if n > self.save["unlocked"]:
                        c = "l%d" % n
                    else:
                        c = "b%d_%d" % (n, self.save["stars"][n - 1])
                    out.append(Look("LevelButton", c, x, y, click=lambda n=n: self.click_level(n)))
            elif name == "ExtraButton":
                c = "xl_open" if self.extra_open else "xl_%d" % min(20, self.extra_prog)
                out.append(Look("ExtraButton", c, 0, -161, click=self.click_extra))
            elif name == "TotalDigit":
                text = str(self.save["best_sum"])
                for i, ch in enumerate(text):
                    out.append(Look("TotalDigit", ch, -95 - (len(text) - 1) * 7 + i * 14, -161, 34, kind="digit"))
        if self.paused and name == "PausePanel":
            out.append(Look("PausePanel", "pause", 0, 0))
        if self.paused and name == "MenuButton":
            a = self.audio
            spots = [(1, "minus", -50, 35), (2, "plus", 92, 35), (3, "minus", -50, -22), (4, "plus", 92, -22),
                     (5, "resume", -105, -92), (6, "restart", 0, -92), (7, "levels", 105, -92),
                     (8, "bar%d" % a.music_step, 20, 35), (9, "bar%d" % a.sfx_step, 20, -22)]
            for btn, c, x, y in spots:
                out.append(Look("MenuButton", c, x, y, click=lambda b=btn: self.pause_button(b)))
        return out

    def demo_pos(self):
        if self.demo is not None:
            self.last_demo = (self.demo[1], self.demo[2])
        return getattr(self, "last_demo", None)

    def all_looks(self):
        looks = []
        for name in self.layers:
            looks.extend(self.layer_looks(name))
        return looks

    def draw_stage(self):
        if self.stage_color:
            idx = int(self.stage_color / 200.0 * 30) % 30
            if idx not in self.bonus_frames:
                p = os.path.join(ASSETS, "stage", "bonus", "%02d.jpg" % idx)
                self.bonus_frames[idx] = pygame.image.load(p).convert()
            self.screen.blit(self.bonus_frames[idx], (0, 0))
        else:
            self.screen.blit(self.backdrop, (0, 0))

    def draw(self):
        self.draw_stage()
        for look in self.all_looks():
            look.draw(self.screen)

    # ----- Mouse input -----
    def click_play(self):
        if self.title_on:
            self.audio.play("Pop")
            self.show_menu()

    def click_home(self):
        if self.in_menu:
            self.show_title()

    def mouse_down(self, pos):
        for look in reversed(self.all_looks()):
            if look.ghost < 100 and look.hit(*pos):
                if look.click:
                    look.click()
                return

    def mouse_up(self, pos):
        f = self.holding
        if f is not None:
            x, y = stage_xy(pos)
            f.x = max(-240, min(240, x))
            f.y = max(-180, min(180, y))
            f.drop()

    # ----- Scoring -----
    def on_correct(self, f, glow_x):
        self.glow_at(glow_x, 1)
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
            self.audio.play("Sparkle")
            self.say(31)
        else:
            self.combo += 1
            self.mult = 1
            if self.combo >= 4:
                self.mult = 2
            if self.combo >= 8:
                self.mult = 3
            if self.combo in (4, 8):
                self.combo_size = [120] + [120 - 7 * i for i in range(6)]
                self.say(35)
            pts = 10 * self.mult
            if f.type == self.quest_type and not self.quest_complete:
                self.quest_done += 1
                if self.quest_done >= self.quest_count:
                    self.quest_complete = True
                    self.score += 30
                    self.say(32)
                    self.add_pop(-150, 70, "plus30")
                    self.audio.play("Sparkle")
            self.audio.play("Confirm")
        if self.level == BONUS:
            pts = 1
        self.score += pts
        if self.level != BONUS:
            self.add_pop(f.x, f.y + 30, "plus%d" % pts)

    def on_wrong(self, f, glow_x):
        L = self.L
        self.glow_at(glow_x, 2)
        self.combo = 0
        self.mult = 1
        self.mistakes += 1
        self.wrong_streak += 1
        self.corr_streak = 0
        if self.level < BONUS:
            if self.wrong_streak >= 2:
                self.say(random.choice(WRONG_IDS), force=True)
                self.wrong_streak = 0
            else:
                self.say(27)
        if L["wrong"] > 0:
            self.score -= L["wrong"]
            self.add_pop(f.x, f.y + 30, "minus%d" % L["wrong"])
        self.audio.play("Oops")

    # ----- Main loop -----
    def step(self):
        self.update_clock()
        self.run_tasks()
        if self.state == "play":
            self.update_play()
        if self.state == "tutorial":
            self.update_tutorial()
        self.update_objects()
        self.update_effects()
        self.update_speech()

    def run(self):
        running = True
        while running:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_v:
                        self.cycle_voice()
                    elif e.key == pygame.K_u and self.in_menu and not self.title_on:
                        self.save["unlocked"] = 10
                        self.show_menu()
                    elif e.key in (pygame.K_ESCAPE, pygame.K_p):
                        if self.paused:
                            self.paused = False
                        else:
                            self.open_pause()
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self.mouse_down(e.pos)
                elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    self.mouse_up(e.pos)
            self.step()
            self.draw()
            pygame.display.flip()
            self.clk.tick(FPS)
        pygame.quit()


# ========== Start ==========
if __name__ == "__main__":
    Game().run()
