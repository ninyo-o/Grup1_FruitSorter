# ========== Imports ==========
import os
import random
import sys
import traceback

# ========== Test setup ==========
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fruit_game as fg

random.seed(5)
fg.SAVE_FILE = os.path.join(HERE, "selftest_save.json")
fg.write_save = lambda d: None
g = fg.Game()
g.save = {"unlocked": 10, "stars": [3] * 10, "best_sum": 1600, "best_extra": 0}
errors = []


# ========== Bot player ==========
def bot_frame(skill):
    if g.held is not None:
        f = g.held
        if f.rotten:
            pos = (fg.sx(g.trash_x), fg.sy(-50))
        elif f.type == fg.GOLD:
            pos = (fg.sx(-200), fg.sy(-125))
        else:
            idx = g.order.index(f.type) if f.type in g.order else 0
            if random.random() > skill:
                idx = random.randint(0, 4)
            pos = (fg.sx(-200 + idx * 100), fg.sy(-125))
        g.release(pos)
        return
    for p in list(g.powers):
        if p.y < 60:
            g.click_play(fg.sx(p.x), fg.sy(p.y))
            return
    for f in g.fruits:
        if f.glide is None and (f.rotten or f.y < 40) and f.y > -100:
            g.click_play(fg.sx(f.x), fg.sy(f.y))
            return


# ========== Level runner ==========
def play_level(n, skill=0.97, maxframes=4000):
    g.start_level(n, fresh_score=0)
    frames = 0
    while g.state in ("intro", "tutorial", "play") and frames < maxframes:
        frames += 1
        if g.state == "intro":
            g.draw_play(overlay=False)
            g.intro_timer = 0
            g.after_intro()
        elif g.state == "tutorial":
            g.update_tutorial()
            g.draw_tutorial()
        else:
            bot_frame(skill)
            g.update_play()
            if g.state == "play":
                g.draw_play()
    return frames


# ========== Run all levels ==========
for lv in list(range(1, 12)):
    try:
        fr = play_level(lv, skill=0.97)
        st = g.state
        info = "level %2d -> %-10s frames=%4d score=%4d lives=%d mistakes=%d quest=%s stars=%s" % (
            lv, st, fr, g.score, g.lives, g.mistakes, g.quest_complete, getattr(g, "result_stars", "-"))
        print(info)
        if st == "result":
            for _ in range(90):
                g.update_result()
                g.draw_result()
            g.click_result(fg.sx(70), fg.sy(-92))
            g.state = "menu"
        elif st == "extra_done":
            g.draw_extra_done()
            g.state = "menu"
        elif st == "fail":
            g.draw_play(overlay=False)
            g.state = "menu"
        for _ in range(3):
            g.update_speech()
            g.draw_menu()
    except Exception:
        errors.append(lv)
        traceback.print_exc()

# ========== Menu and pause screens ==========
try:
    g.state = "title"
    g.draw_title()
    g.go_menu()
    g.draw_menu()
    g.click_menu(fg.sx(0), fg.sy(-161))
    print("state after bonus button:", g.state, "level", g.level)
    g.draw_overlay_text_panel([("PAUSED", 70)], [("Resume", 15)])
except Exception:
    errors.append("ui")
    traceback.print_exc()

# ========== Cleanup and result ==========
try:
    os.remove(fg.SAVE_FILE)
except OSError:
    pass
print("RESULT:", "ERRORS: %s" % errors if errors else "OK, no errors")
