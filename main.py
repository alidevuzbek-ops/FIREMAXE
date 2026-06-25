import os, sys, random, math, json, hashlib, datetime
import pygame, pygame.surfarray
import cv2

# ========================= SETTINGS =========================
WIDTH, HEIGHT = 1280, 720
FPS = 60

BASE_SCROLL_SPEED    = 260.0
REVERSE_SCROLL_SPEED = 180.0
CLOUD_SPEED_FACTOR   = 0.25
BACK_BUFFER_SCREENS  = 3

FORWARD_ACCEL = 350.0
REVERSE_ACCEL = 280.0
BRAKE_DECEL   = 400.0
COAST_DECEL   = 160.0
MIN_VELOCITY  = 5.0

FUEL_DRAIN_FORWARD = 2.0
FUEL_DRAIN_IDLE    = 0.35
FUEL_DRAIN_REVERSE = 0.8

SPRAY_COST    = 5.0
WATER_PICKUP  = 45.0
GAS_PICKUP    = 35.0
SPRAY_LIFE    = 1.1
SPRAY_SPEED   = 820.0
SPRAY_GRAVITY = 160.0
SPRAY_SPREAD  = 0.06

FIRE_SPAWN_INTERVAL = 8.0
MAX_FIRES           = 4
FIRE_MIN_DISTANCE   = 520

PICKUP_SPAWN_INTERVAL = 12.0
MAX_PICKUPS           = 3
PICKUP_WATER_PROB     = 0.70

CAR_SCREEN_X      = 300
CAR_TARGET_WIDTH  = 260
WHEEL_TARGET_W    = 80
MAX_CAR_ROT_DEG   = 16
CAR_HITBOX_SHRINK = (0.25, 0.35)

HUD_ICON_H = 55
BAR_W, BAR_H, BAR_MARGIN = 320, 30, 10
FULLSCREEN_KEY = pygame.K_F11

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_DIR = os.path.join(BASE_DIR, "save_data")
os.makedirs(SAVE_DIR, exist_ok=True)
HIGHSCORE_FILE = os.path.join(SAVE_DIR, "highscore.txt")
CHALLENGE_FILE = os.path.join(SAVE_DIR, "challenge.json")
PARENTAL_CONFIG_FILE = os.path.join(SAVE_DIR, "parental_config.json")

# ========================= PERSISTENCE =========================
def load_highscore():
    try: return int(open(HIGHSCORE_FILE).read().strip())
    except: return 0

def save_highscore(v):
    try: open(HIGHSCORE_FILE, 'w').write(str(v))
    except: pass

def load_challenge_data():
    try: return json.load(open(CHALLENGE_FILE, encoding='utf-8'))
    except: return {}

def save_challenge_data(d):
    try: json.dump(d, open(CHALLENGE_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    except: pass

# ========================= PARENTAL CONTROL SYSTEM =========================
def _hash_pw(pw):
    return hashlib.sha256(pw.encode('utf-8')).hexdigest()

def load_parental_config():
    try: return json.load(open(PARENTAL_CONFIG_FILE, encoding='utf-8'))
    except: return {}

def save_parental_config(cfg):
    try: json.dump(cfg, open(PARENTAL_CONFIG_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    except: pass

def parental_setup_done():
    cfg = load_parental_config()
    return bool(cfg.get("game_pw_hash") and cfg.get("folder_pw_hash"))

def check_game_pw(pw):
    cfg = load_parental_config()
    return _hash_pw(pw) == cfg.get("game_pw_hash","")

def check_folder_pw(pw):
    cfg = load_parental_config()
    return _hash_pw(pw) == cfg.get("folder_pw_hash","")

def set_passwords(game_pw, folder_pw):
    cfg = load_parental_config()
    cfg["game_pw_hash"] = _hash_pw(game_pw)
    cfg["folder_pw_hash"] = _hash_pw(folder_pw)
    save_parental_config(cfg)

def get_today_log_dir():
    today = datetime.date.today().strftime("%Y-%m-%d")
    d = os.path.join(SAVE_DIR, today)
    os.makedirs(d, exist_ok=True)
    return d

def get_today_log_file():
    return os.path.join(get_today_log_dir(), "activity.json")

def log_action(action_type, detail=""):
    path = get_today_log_file()
    try:
        try: entries = json.load(open(path, encoding='utf-8'))
        except: entries = []
        entries.append({
            "time": datetime.datetime.now().strftime("%H:%M:%S"),
            "action": action_type,
            "detail": detail
        })
        json.dump(entries, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    except: pass

def load_all_logs():
    """Returns list of (date_str, entries_list) sorted newest first."""
    results = []
    try:
        for name in sorted(os.listdir(SAVE_DIR), reverse=True):
            d = os.path.join(SAVE_DIR, name)
            if os.path.isdir(d) and len(name) == 10 and name[4] == '-':
                lf = os.path.join(d, "activity.json")
                if os.path.exists(lf):
                    try: entries = json.load(open(lf, encoding='utf-8'))
                    except: entries = []
                    results.append((name, entries))
    except: pass
    return results

# ========================= TRANSLATIONS =========================
lang = 'uz'

T = {
    'start':     {'en':'Start',           'uz':'Boshlash',              'ru':'Начать'},
    'about_me':  {'en':'About Me',         'uz':'Men haqimda',          'ru':'Обо мне'},
    'quit':      {'en':'Quit',             'uz':'Chiqish',              'ru':'Выйти'},
    'challenge': {'en':'Challenge',        'uz':'Musobaqa',             'ru':'Испытание'},
    'fuel':      {'en':'Fuel',             'uz':"Yonilg'i",             'ru':'Топливо'},
    'water':     {'en':'Water',            'uz':'Suv',                  'ru':'Вода'},
    'paused':    {'en':'PAUSED',           'uz':'PAUZA',                'ru':'ПАУЗА'},
    'resume':    {'en':'Resume',           'uz':'Davom ettirish',       'ru':'Продолжить'},
    'restart':   {'en':'Restart',          'uz':'Qayta boshlash',       'ru':'Перезапуск'},
    'exit':      {'en':'Main Menu',        'uz':'Asosiy menyu',         'ru':'Главное меню'},
    'game_over': {'en':'GAME OVER',        'uz':"O'YIN TUGADI",         'ru':'ИГРА ОКОНЧЕНА'},
    'new_record':{'en':'NEW RECORD!',      'uz':'YANGI REKORD!',        'ru':'НОВЫЙ РЕКОРД!'},
    'press_r':   {'en':'R — Restart',      'uz':'R — Qayta boshlash',   'ru':'R — Заново'},
    'press_esc': {'en':'ESC — Back',       'uz':'ESC — Orqaga',         'ru':'ESC — Назад'},
    'controls':  {'en':'CONTROLS',         'uz':'BOSHQARUV',            'ru':'УПРАВЛЕНИЕ'},
    'ctrl_fwd':  {'en':'D / → — Drive Forward','uz':"D / → — Oldinga", 'ru':'D / → — Вперёд'},
    'ctrl_rev':  {'en':'A / ← — Reverse',      'uz':'A / ← — Orqaga',  'ru':'A / ← — Назад'},
    'ctrl_shoot':{'en':'Left Click — Spray Water','uz':'Chap klik — Suv sepish','ru':'Левый клик — Спрей'},
    'ctrl_pause':{'en':'ESC/P — Pause',    'uz':'ESC/P — Pauza',        'ru':'ESC/P — Пауза'},
    'ctrl_r':    {'en':'R — Restart',      'uz':'R — Qayta boshlash',   'ru':'R — Перезапуск'},
    'ctrl_f11':  {'en':'F11 — Fullscreen', 'uz':"F11 — To'liq ekran",   'ru':'F11 — Полный экран'},
    'about_warn':{'en':'Touch burning item or run out of fuel → Game Over',
                  'uz':"Yonayotgan narsaga tegish / yonilg'i tugashi → O'yin tugaydi",
                  'ru':'Касание горящего предмета / кончилось топливо → Конец'},
    'dev':       {'en':'Developer: Abdugaffar Turgunov',  'uz':"Dasturchi: Abdug'affor Turgunov",'ru':'Разработчик: Абдугаффар Тургунов'},
    'uni':       {'en':'TUIT — Muhammad Al-Khwarizmi',    'uz':'TATU — Muhammad Al-Xorazmiy',    'ru':'ТУИТ — им. Мухаммада Аль-Хорезми'},
    'contact':   {'en':'Contact: +998944403144  t.me/AbdugaffarTurgunov',
                  'uz':'Aloqa: +998944403144  t.me/AbdugaffarTurgunov',
                  'ru':'Контакты: +998944403144  t.me/AbdugaffarTurgunov'},
    'how_made_btn':{'en':'How This Game Was Created','uz':"Bu o'yin qanday yaratilgan",'ru':'Как создана эта игра'},
    'back':      {'en':'Back',             'uz':'Orqaga',               'ru':'Назад'},
    'next':      {'en':'Next →',           'uz':'Keyingi →',            'ru':'Далее →'},
    'quit_title':{'en':'Sure you want to quit?','uz':"Rostdan chiqmoqchimisiz?",'ru':'Точно выйти?'},
    'quit_yes':  {'en':'Quit',             'uz':'Chiqish',              'ru':'Выйти'},
    'quit_no':   {'en':'Keep Playing',     'uz':"O'ynashni davom ettirish",'ru':'Продолжить'},
    'new_rec_achieved':{'en':'New Record! (prev: {})', 'uz':'Yangi rekord! (oldingi: {})', 'ru':'Новый рекорд! (пред: {})'},
    'high_score_disp': {'en':'Best: {}',   'uz':'Rekord: {}',           'ru':'Рекорд: {}'},
    'final_score':     {'en':'Score: {}',  'uz':'Hisob: {}',            'ru':'Счёт: {}'},
    'ch_title':  {'en':'CHALLENGE MODE',   'uz':'MUSOBAQA REJIMI',      'ru':'РЕЖИМ ИСПЫТАНИЯ'},
    'ch_step1':  {'en':'Step 1 / 3',       'uz':'1-qadam / 3',          'ru':'Шаг 1 / 3'},
    'ch_step2':  {'en':'Step 2 / 3',       'uz':'2-qadam / 3',          'ru':'Шаг 2 / 3'},
    'ch_step3':  {'en':'Step 3 / 3',       'uz':'3-qadam / 3',          'ru':'Шаг 3 / 3'},
    'q_minutes': {'en':'How many minutes will you play?',   'uz':"Necha daqiqa o'ynaysiz?", 'ru':'Сколько минут будете играть?'},
    'q_target':  {'en':'What is your target score?',        'uz':'Maqsadli hisobingiz?',    'ru':'Какова цель по очкам?'},
    'q_cond':    {'en':'3 hard tasks you will do if you FAIL:',
                  'uz':"Yutqazsangiz bajaradigan 3 qiyin shart:",
                  'ru':'3 тяжёлых условия, если проиграете:'},
    'cond_ph':   {'en':'Condition {}',     'uz':'Shart {}',             'ru':'Условие {}'},
    'all_fill':  {'en':'Fill all 3 conditions!','uz':"3 ta shartni to'ldiring!",'ru':'Заполните все 3 условия!'},
    'start_ch':  {'en':'START CHALLENGE!', 'uz':'MUSOBAQANI BOSHLASH!', 'ru':'НАЧАТЬ ИСПЫТАНИЕ!'},
    'ch_hud':    {'en':'⏱ {:02d}:{:02d}', 'uz':'⏱ {:02d}:{:02d}',     'ru':'⏱ {:02d}:{:02d}'},
    'target_hud':{'en':'🎯 Target: {}',    'uz':'🎯 Maqsad: {}',        'ru':'🎯 Цель: {}'},
    'ch_win':    {'en':'🏆 CHALLENGE WON!','uz':'🏆 MUSOBAQA YUTILDI!','ru':'🏆 ИСПЫТАНИЕ ПРОЙДЕНО!'},
    'ch_win_sub':{'en':'Final Score: {}',   'uz':'Yakuniy hisob: {}',   'ru':'Итоговый счёт: {}'},
    'ch_lose':   {'en':'⏰ TIME IS UP!',    'uz':'⏰ VAQT TUGADI!',     'ru':'⏰ ВРЕМЯ ВЫШЛО!'},
    'ch_lose_sub':{'en':'Best: {} / Target: {}','uz':'Eng yaxshi: {} / Maqsad: {}','ru':'Лучший: {} / Цель: {}'},
    'your_task': {'en':'Your task:',        'uz':'Sizning vazifangiz:',  'ru':'Ваше задание:'},
    'main_menu': {'en':'Main Menu',         'uz':'Asosiy menyu',         'ru':'Главное меню'},
    'ch_retry':  {'en':'GAME OVER — Retrying... ({:.0f}s left)',
                  'uz':"O'YIN TUGADI — Qaytadan... ({:.0f}s qoldi)",
                  'ru':'ИГРА ОКОНЧЕНА — Повтор... (осталось {:.0f}с)'},
    'cond_check_title':{'en':'Did you complete your task?','uz':'Vazifangizni bajardingizmi?','ru':'Вы выполнили задание?'},
    'cond_task': {'en':'Task: ',            'uz':'Vazifa: ',             'ru':'Задание: '},
    'yes':       {'en':'✅ YES — Done!',    'uz':'✅ HA — Bajardim!',    'ru':'✅ ДА — Выполнил!'},
    'no':        {'en':'❌ NO — Not yet',   'uz':"❌ YO'Q — Hali emas", 'ru':'❌ НЕТ — Ещё нет'},
    'cond_denied':{'en':'Please complete your task first!','uz':'Avval vazifangizni bajaring!','ru':'Сначала выполните задание!'},
    'scroll_hint':{'en':'Mouse wheel / Arrows to scroll  |  ESC — Back',
                   'uz':"G'ildirak / Strelkalar — Aylanitirish  |  ESC — Orqaga",
                   'ru':'Колесо / Стрелки — прокрутка  |  ESC — Назад'},
    'how_made_title':{'en':'HOW THIS GAME WAS CREATED',
                      'uz':"BU O'YIN QANDAY YARATILGAN",
                      'ru':'КАК СОЗДАНА ЭТА ИГРА'},
    # --- Parental Control ---
    'parental_ctrl': {'en':'Parental Control','uz':'Ota-ona nazorati','ru':'Родительский контроль'},
    'pc_enter_pw':   {'en':'Enter Parental Password:','uz':'Parolni kiriting:','ru':'Введите пароль:'},
    'pc_wrong_pw':   {'en':'Wrong password!','uz':"Noto'g'ri parol!",'ru':'Неверный пароль!'},
    'pc_setup_title':{'en':'FIRST LAUNCH — Set Parental Passwords','uz':'BIRINCHI ISHGA TUSHIRISH — Parollarni o\'rnating','ru':'ПЕРВЫЙ ЗАПУСК — Установите пароли'},
    'pc_game_pw':    {'en':'Password 1 — To open Parental Control in game:','uz':'1-parol — O\'yinda ota-ona nazoratini ochish uchun:','ru':'Пароль 1 — Для входа в родительский контроль:'},
    'pc_folder_pw':  {'en':'Password 2 — To access save_data folder:','uz':'2-parol — save_data papkasini ochish uchun:','ru':'Пароль 2 — Для доступа к папке save_data:'},
    'pc_confirm':    {'en':'Confirm password:','uz':'Parolni tasdiqlang:','ru':'Подтвердите пароль:'},
    'pc_mismatch':   {'en':'Passwords do not match!','uz':'Parollar mos emas!','ru':'Пароли не совпадают!'},
    'pc_too_short':  {'en':'Password must be at least 4 characters.','uz':'Parol kamida 4 ta belgi bo\'lishi kerak.','ru':'Пароль минимум 4 символа.'},
    'pc_saved':      {'en':'Passwords saved!','uz':'Parollar saqlandi!','ru':'Пароли сохранены!'},
    'pc_panel_title':{'en':'PARENTAL CONTROL PANEL','uz':'OTA-ONA NAZORATI PANELI','ru':'ПАНЕЛЬ РОДИТЕЛЬСКОГО КОНТРОЛЯ'},
    'pc_view_logs':  {'en':'View Activity Logs','uz':'Faollik jurnalini ko\'rish','ru':'Просмотр журнала'},
    'pc_change_pw':  {'en':'Change Passwords','uz':'Parollarni o\'zgartirish','ru':'Изменить пароли'},
    'pc_log_title':  {'en':'ACTIVITY LOG','uz':'FAOLLIK JURNALI','ru':'ЖУРНАЛ АКТИВНОСТИ'},
    'pc_no_logs':    {'en':'No activity recorded yet.','uz':'Hali faollik qayd etilmagan.','ru':'Журнал пуст.'},
    'pc_folder_hint':{'en':'save_data folder password: see Parental Control panel','uz':'save_data papka paroli: Ota-ona nazorati panelida','ru':'Пароль папки save_data: в панели родительского контроля'},
    'pc_show_folder_pw':{'en':'Folder Password (show to reveal):','uz':'Papka paroli (ko\'rsatish uchun bosing):','ru':'Пароль папки (нажмите чтобы показать):'},
    'pc_reveal':     {'en':'Show','uz':'Ko\'rsatish','ru':'Показать'},
    'pc_hide':       {'en':'Hide','uz':'Yashirish','ru':'Скрыть'},
    'pc_folder_pw_note':{'en':'Use this password to unlock the save_data folder outside the game.',
                         'uz':'Bu parolni o\'yin tashqarisida save_data papkasini ochish uchun ishlating.',
                         'ru':'Используйте этот пароль для доступа к папке save_data вне игры.'},
}

def t(key): return T.get(key, {}).get(lang, T.get(key, {}).get('en', key))
def tf(key, *a): return t(key).format(*a)

# ========================= HOW-MADE CONTENT =========================
HOW_MADE = {'en': [
"====================================================================",
"           HOW THIS GAME WAS CREATED — FIREMAXE",
"====================================================================",
"","OVERVIEW","--------",
"FIREMAXE is a 2D side-scrolling firefighter game built with",
"Python 3.12 and Pygame. The player drives a fire truck, extinguishing",
"burning objects by spraying water. It is a graduation project AND a",
"learning resource for new game developers.",
"","FOLDER & FILE STRUCTURE","----------------------",
"FIREMAXE/",
"  main.py              -- All game code (single-file architecture)",
"  requirements.txt     -- Python package dependencies",
"  save_data/",
"    highscore.txt      -- Best score (plain text integer)",
"    challenge.json     -- Challenge mode persistence (JSON)",
"  assets/images/",
"    background/        -- backgroundcity.jpg  (scrolling city BG)",
"                          chunk1-7.png (terrain with transparency)",
"                          cloud1-4.png (parallax clouds)",
"    items/             -- vehicle.png  tree.png  log.png",
"                          Home.png  electr.png  camp.png",
"                          vehiclefired.png treefired.png logfired.png",
"                          homefired.png electrfired.png campfired.png",
"    player/            -- car1.png car2.png (2-frame animation)",
"                          wheel.png (rotates while driving)",
"    effects/           -- fire1-8.png  spray1-4.png  ex1-5.png",
"    collect/           -- water.png  gass.png (pickup icons/HUD)",
"    cursor/            -- cursor.png (custom mouse cursor)",
"  assets/sounds/       -- All .mp3 audio files (see Sound section)",
"  assets/intro/        -- intro.mp4 + intro.mp3",
"  assets/loading/      -- loading.mp4 + loading.mp3",
"","SPRITES EXPLAINED","----------------",
"backgroundcity.jpg  : 9714x1460 panorama. Scaled to screen height,",
"                      tiled horizontally. Scrolls with world_offset",
"                      so it stops exactly when the car stops.",
"chunk1-7.png        : Terrain tiles with alpha transparency.",
"                      Alpha channel -> heightmap array for physics.",
"                      Car follows the ground slope automatically.",
"car1/2.png          : Two alternating frames -> animation when moving.",
"wheel.png           : Rotated each frame by (speed/radius)*dt degrees.",
"fire1-8.png         : 8-frame fire loop, drawn ON TOP of burning items.",
"spray1-4.png        : 4-frame water spray loop on each projectile.",
"ex1-5.png           : Explosion frames — only on car-fire collision.",
"vehicle/tree/..     : Item sprites shown while burning (on fire).",
"vehiclefired/..     : Charred/burned versions shown AFTER extinguish.",
"                      Displayed for 3 seconds, then item disappears.",
"","SOUND EFFECTS","------------",
"background.mp3   : Main menu looping music.",
"engineback.mp3   : Looping background track during gameplay.",
"enginegas.mp3    : Engine rumble, plays only while car moves.",
"spray.mp3        : Plays each mouse click (water shot).",
"collideonfire.mp3: Water projectile hits a burning item.",
"collideonground.mp3: Projectile lands on ground.",
"watercollect.mp3 : Player picks up water refill.",
"pickup.mp3       : Player picks up fuel refill.",
"explode.mp3      : Car touches a burning item (game over).",
"siren.mp3        : Warning alert when fuel or water < 25%.",
"","CODE ARCHITECTURE","----------------",
"Everything is in main.py, organized in sections:",
"","1. CONSTANTS  -- Every tunable number lives here. Change",
"   BASE_SCROLL_SPEED, FIRE_SPAWN_INTERVAL, SPRAY_DAMAGE, etc.",
"","2. PERSISTENCE -- load/save functions using plain .txt and .json.",
"","3. TRANSLATIONS -- dict T{} maps string keys to 3 languages.",
"   t('key') returns current language string.",
"   tf('key', val) does string.format() with arguments.",
"   Change global `lang` to 'en', 'uz', or 'ru'.",
"","4. ASSET LOADING -- Images scaled ONCE at startup, not every frame.",
"   smoothscale_ka() preserves aspect ratio.",
"   build_heightmap() reads PNG alpha column-by-column to create",
"   a list of ground-y values used for terrain following.",
"","5. CLASSES:",
"   ChunkStrip  -- Infinite terrain. Chains chunks together matching",
"                  their edge heights for seamless connection.",
"   Cloud       -- Parallax layer. Moves at 25% of world speed.",
"   Spray       -- Water projectile with gravity (arc trajectory).",
"                  Dies on ground hit or item hit.",
"   FireItem    -- A burning object (vehicle/tree/log/home/electr/camp).",
"                  Needs 2-4 water hits (random). Shows progress bar.",
"                  After extinguish: shows burned image for 3 seconds.",
"   Pickup      -- Collectible (water/fuel). Bobs up and down (sin).",
"   Explosion   -- Frame animation, only on car-fire collision.",
"   Player      -- Fire truck. Two-point slope following. Inertia.",
"   TextInput   -- Text field widget for challenge condition entry.",
"","6. GAME STATE -- Python dict holding all variables.",
"   reset_game() creates a clean state dict.",
"   Restart = game = reset_game()  (simple and reliable).",
"","7. MAIN LOOP -- while True: Events -> Update -> Draw -> Flip.",
"   dt = clock.tick(60) / 1000.0  -- delta time in seconds.",
"   Multiply ALL movement by dt for frame-rate independence.",
"","GAME MECHANICS","-------------",
"MOVEMENT (Inertia physics):",
"  D key: velocity += FORWARD_ACCEL * dt (up to BASE_SCROLL_SPEED)",
"  A key: velocity -= REVERSE_ACCEL * dt (or BRAKE_DECEL if opposite)",
"  No key: velocity approaches 0 at COAST_DECEL * dt per second",
"  world_offset += velocity * dt   <- world position integral",
"","TERRAIN FOLLOWING:",
"  Car has two contact points: rear_wx and front_wx",
"  Each queries chunk heightmap at that world_x coordinate",
"  angle = degrees(atan2(front_y - rear_y, 2*half_base))",
"  Wheel spin: angle += (velocity / wheel_radius) * dt * (180/pi)",
"","SCROLLING BACKGROUND:",
"  offset = int(world_offset) % bg_city_width",
"  Draw bg at x=-offset, again at x=-offset+bg_city_width",
"  Car stopped -> world_offset unchanged -> offset unchanged -> BG still",
"","WATER SPRAY:",
"  Click -> spawn Spray(nozzle_pos, direction_to_cursor, speed)",
"  Each frame: vy += SPRAY_GRAVITY * dt  (gravity arc)",
"  Collision check: spray_rect vs item hitbox",
"  Hit: item.take_hit() -> hits_received++",
"  When hits_received >= hits_needed (2-4): extinguished=True",
"  NO explosion on extinguish. Show burned image. Score +10.",
"","CHALLENGE MODE:",
"  3-step wizard: pick time, pick target score, enter 3 conditions",
"  Data saved to challenge.json immediately",
"  Timer counts down in real time (ch_session[time_left] -= dt)",
"  Unlimited retries within the timer window",
"  Win: score >= target before timer expires",
"  Lose: timer reaches 0. Random condition chosen from the 3 entered.",
"  Chosen condition saved as 'assigned_condition' in JSON.",
"  On next game start: player must confirm they completed it.",
"","HOW TO BUILD A GAME LIKE THIS (A-Z)","------------------------------------",
"1.  Install Python 3.12: https://python.org",
"2.  Install pygame: pip install pygame opencv-python",
"3.  Create folder: MYGAME/ with assets/images/ and assets/sounds/",
"4.  Create main.py. Write: import pygame; pygame.init()",
"5.  Set up window: screen = pygame.display.set_mode((1280, 720))",
"6.  Create game loop:",
"      clock = pygame.time.Clock()",
"      while True:",
"          dt = clock.tick(60) / 1000.0",
"          for event in pygame.event.get(): ...",
"          screen.fill((0,0,0))",
"          pygame.display.flip()",
"7.  Load and draw an image:",
"      img = pygame.image.load('player.png').convert_alpha()",
"      screen.blit(img, (x, y))",
"8.  Move with keyboard (multiply by dt!):",
"      keys = pygame.key.get_pressed()",
"      if keys[pygame.K_RIGHT]: x += 300 * dt",
"9.  Add velocity and acceleration:",
"      vel += accel * dt   # accelerate",
"      pos += vel * dt     # move",
"      vel *= 0.9          # friction (or use COAST_DECEL method)",
"10. Load terrain chunks with alpha for height detection",
"11. Build heightmap from alpha: scan each column for first opaque pixel",
"12. Sample height at car x position, adjust car y to sit on ground",
"13. Calculate slope angle: atan2(height_diff, horizontal_dist)",
"14. Add projectile: spawn at gun tip, give it vx/vy, apply gravity",
"15. Detect collision: if projectile_rect.colliderect(enemy_rect): hit",
"16. Animate sprites: advance frame_index every N seconds using timer",
"17. Add parallax background: scroll slower layers at fraction of speed",
"18. Play sounds: pygame.mixer.Sound('file.mp3').play()",
"19. Add UI: font.render('Score: ' + str(score), True, (255,255,255))",
"20. Save data: json.dump(data, open('save.json','w'))",
"21. Add game states: mode = 'menu'/'playing'/'paused'/'game_over'",
"22. Handle resize: pygame.transform.smoothscale(game_surf, window_size)",
"23. Test and tune all CONSTANTS until the game feels right",
"24. Package: add requirements.txt listing pygame and opencv-python",
"","DEVELOPER","--------",
"  Abdugaffar Turgunov  |  TUIT (Muhammad Al-Khwarizmi)  |  2026",
"  +998944403144  |  t.me/AbdugaffarTurgunov",
"","====================================================================",
"  This game is open for study — learn freely and build your own!",
"====================================================================",
], 'uz': [
"====================================================================",
"        BU O'YIN QANDAY YARATILGAN — FIREMAXE",
"====================================================================",
"","UMUMIY MA'LUMOT","---------------",
"FIREMAXE — Python 3.12 va Pygame yordamida yaratilgan 2D",
"yon-ko'rinishdagi yong'in o'chiruvchi o'yin. O'yinchi yong'in",
"mashinasini haydab, yonayotgan narsalarga suv sepadi.",
"Bu o'yin — bitirish malakaviy ishi VA yangi dasturchilarga",
"o'yin yaratishni o'rgatuvchi manba.",
"","PAPKA VA FAYL TUZILMASI","-----------------------",
"FIREMAXE/",
"  main.py              -- Barcha kod (bitta fayl arxitekturasi)",
"  requirements.txt     -- Python paketlari ro'yxati",
"  save_data/",
"    highscore.txt      -- Eng yuqori hisob (oddiy matn)",
"    challenge.json     -- Musobaqa ma'lumotlari (JSON)",
"  assets/images/",
"    background/        -- backgroundcity.jpg  (harakatlanuvchi fon)",
"                          chunk1-7.png (shaffof yer bo'laklari)",
"                          cloud1-4.png (paralaks bulutlar)",
"    items/             -- vehicle.png tree.png log.png",
"                          Home.png electr.png camp.png",
"                          vehiclefired/treefired/logfired...",
"                          (yonib bo'lgan versiyalar)",
"    player/            -- car1.png car2.png (2-kadrli animatsiya)",
"                          wheel.png (haydashda aylanadi)",
"    effects/           -- fire1-8.png spray1-4.png ex1-5.png",
"    collect/           -- water.png gass.png (to'planadigan narsalar)",
"    cursor/            -- cursor.png (maxsus sichqoncha kursori)",
"  assets/sounds/       -- Barcha .mp3 audio fayllar",
"  assets/intro/        -- intro.mp4 + intro.mp3",
"  assets/loading/      -- loading.mp4 + loading.mp3",
"","SPRITE VA RASMLAR","----------------",
"backgroundcity.jpg  : 9714x1460 px. Ekran balandligiga o'lchamlanadi,",
"                      gorizontal takrorlanadi. world_offset bilan",
"                      birga harakatlanadi. Mashina to'xtaganda — to'xtaydi.",
"chunk1-7.png        : Shaffoflikli yer bo'laklari.",
"                      Alfa kanali -> balandlik xaritasi.",
"                      Mashina yer qiyaligiga avtomatik moslashadi.",
"car1/2.png          : Harakatda almashib tur -> animatsiya effekti.",
"wheel.png           : Har kadrda (tezlik/radius)*dt daraja aylanadi.",
"fire1-8.png         : 8 kadrli olov, yonayotgan narsa ustida ko'rsatiladi.",
"spray1-4.png        : 4 kadrli suv seplash animatsiyasi.",
"ex1-5.png           : Portlash — faqat mashina olovga teganda.",
"vehicle/tree/..     : Yonayotgan holatda ko'rsatilgan rasmlar.",
"vehiclefired/..     : O'chirilgandan keyin 3 soniya ko'rsatiladi.",
"","OVOZ EFFEKTLARI","---------------",
"background.mp3      : Asosiy menyu musiqa (loop).",
"engineback.mp3      : O'yin paytida fon musiqa (loop).",
"enginegas.mp3       : Mashina harakatlanayotganda dvigatel ovozi.",
"spray.mp3           : Har safar suv chiqarilganda.",
"collideonfire.mp3   : Suv yonayotgan narsaga teganda.",
"collideonground.mp3 : Suv yerga teganda.",
"watercollect.mp3    : Suv to'planganda.",
"pickup.mp3          : Yonilg'i to'planganda.",
"explode.mp3         : Mashina olovga teganda (o'yin tugaydi).",
"siren.mp3           : Yonilg'i yoki suv 25% dan pastga tushganda.",
"","KOD ARXITEKTURASI","----------------",
"Hamma narsa main.py da, bo'limlarga ajratilgan:",
"","1. KONSTANTALAR -- Barcha sonlar bir joyda. BASE_SCROLL_SPEED,",
"   FIRE_SPAWN_INTERVAL, SPRAY_GRAVITY va boshqalarni shu yerda o'zgartiring.",
"","2. SAQLASH -- .txt va .json fayllar orqali load/save funksiyalari.",
"","3. TARJIMALAR -- T{} lug'ati kalitlarni 3 tilga moslashtiradi.",
"   t('kalit') joriy tilni qaytaradi.",
"   tf('kalit', qiymat) .format() bilan ishlaydi.",
"   `lang` global o'zgaruvchisini 'en', 'uz' yoki 'ru' ga o'zgartiring.",
"","4. RESURSLARNI YUKLASH -- Rasmlar ishga tushishda bir marta o'lchamlanadi.",
"   smoothscale_ka() nisbatni saqlaydi.",
"   build_heightmap() PNG alfa ustunlarini o'qib balandlik ro'yxatini yaratadi.",
"","5. SINFLAR:",
"   ChunkStrip  -- Cheksiz yer. Chunklarni chekkalarini moslashtirib ulaydi.",
"   Cloud       -- Paralaks qatlam. Dunyo tezligining 25% da harakatlanadi.",
"   Spray       -- Suv snaryadasi (tortishish kuchi bor, yoy traektoriya).",
"   FireItem    -- Yonayotgan narsa (2-4 zarba kerak, tasodifiy).",
"                  Zarba jarayoni progress bar ko'rsatiladi.",
"                  O'chirilgandan keyin 3 soniya yonib bo'lgan rasm.",
"   Pickup      -- To'planadigan narsa. sin() bilan tebranib turadi.",
"   Explosion   -- Kadr animatsiyasi, faqat mashina olovga teganda.",
"   Player      -- Yong'in mashinasi. Ikki nuqtali qiyalik kuzatish.",
"   TextInput   -- Musobaqa shartlarini kiritish uchun matn maydoni.",
"","6. O'YIN HOLATI -- Barcha o'zgaruvchilarni ushlab turadigan Python lug'ati.",
"   reset_game() yangi toza holat yaratadi.",
"   Qayta boshlash = game = reset_game()",
"","7. ASOSIY SIKL -- while True: Voqealar -> Yangilash -> Chizish -> Flip.",
"   dt = clock.tick(60) / 1000.0  -- soniyalardagi delta vaqt.",
"   BARCHA harakatni dt ga ko'paytiring (kadr tezligidan mustaqillik).",
"","O'YIN MEXANIZMALARI","------------------",
"HARAKAT (Inersiya fizikasi):",
"  D tugmasi: tezlik += FORWARD_ACCEL * dt (max BASE_SCROLL_SPEED ga)",
"  A tugmasi: tezlik -= REVERSE_ACCEL * dt (yoki BRAKE_DECEL qarama-qarshi)",
"  Hech narsa: tezlik COAST_DECEL * dt bilan 0 ga yaqinlashadi",
"  world_offset += tezlik * dt",
"","YER QIYALIGIGA MOSLASHISH:",
"  Mashina ikki aloqa nuqtasiga ega: orqa_wx va old_wx",
"  Har biri shu world_x dagi chunk balandlik xaritasini so'raydi",
"  burchak = degrees(atan2(old_y - orqa_y, 2*half_base))",
"","HARAKATLANUVCHI FON:",
"  offset = int(world_offset) % fon_kengligi",
"  Fonni x=-offset ga, keyin x=-offset+fon_kengligi ga joylashtir",
"  Mashina to'xtaganda -> world_offset o'zgarmaydi -> fon ham to'xtaydi",
"","SUV SEPLASH:",
"  Klik -> Spray(nozul_pozitsiya, kursor_tomonga, tezlik)",
"  Har kadrda: vy += SPRAY_GRAVITY * dt  (tortishish kuchi)",
"  To'qnashuv: spray_rect.colliderect(narsa_hitbox)",
"  Zarba: narsa.take_hit() -> zarba_soni++",
"  Zarba_soni >= kerakli_zarba (2-4): o'chirildi=True",
"  Portlash YO'Q. Yonib bo'lgan rasm ko'rsatiladi. +10 ball.",
"","MUSOBAQA REJIMI:",
"  3 bosqichli sozlovchi: vaqt -> maqsad hisob -> 3 shart",
"  challenge.json ga darhol saqlanadi",
"  Taimer real vaqtda kamaytiradi: ch_session[time_left] -= dt",
"  Taimer tugamaguncha cheksiz urinish",
"  Yutish: hisob >= maqsad, taimer tugamasdan oldin",
"  Yutqazish: taimer 0 ga yetadi. 3 shartdan tasodifiy biri tanlanadi.",
"","O'YIN QURISH QO'LLANMASI (A-dan Z gacha)","------------------------------------------",
"1.  Python 3.12 o'rnating: https://python.org",
"2.  pip install pygame opencv-python",
"3.  Papka yarating: OYINIM/ ichida assets/images/ va assets/sounds/",
"4.  main.py yarating. Yozing: import pygame; pygame.init()",
"5.  Oyna: screen = pygame.display.set_mode((1280, 720))",
"6.  O'yin siklini yarating:",
"      clock = pygame.time.Clock()",
"      while True:",
"          dt = clock.tick(60) / 1000.0",
"          for event in pygame.event.get(): ...",
"          screen.fill((0,0,0))",
"          pygame.display.flip()",
"7.  Rasm yuklash va ko'rsatish:",
"      img = pygame.image.load('oyinchi.png').convert_alpha()",
"      screen.blit(img, (x, y))",
"8.  Klaviatura bilan harakat (dt ga ko'paytiring!):",
"      keys = pygame.key.get_pressed()",
"      if keys[pygame.K_RIGHT]: x += 300 * dt",
"9.  Tezlik va tezlanish:",
"      tezlik += tezlanish * dt",
"      pozitsiya += tezlik * dt",
"10. Shaffof PNG dan yer balandlik xaritasini yarating",
"11. Yer ustida turish: alfa ustunini o'qib birinchi to'la pikselni toping",
"12. Mashina y pozitsiyasini yerga moslang",
"13. Qiyalik burchagi: atan2(balandlik_farqi, gorizontal_masofa)",
"14. Snaryad: nozuldan chiqar, vx/vy ber, tortishish qo'sh",
"15. To'qnashuv: rect.colliderect()",
"16. Sprite animatsiyasi: N soniya sayin kadr_indeksi++",
"17. Paralaks fon: sekin qatlamlar tezligining ulushida harakatlanadi",
"18. Ovoz: pygame.mixer.Sound('fayl.mp3').play()",
"19. UI: font.render('Hisob: '+str(hisob), True, (255,255,255))",
"20. Saqlash: json.dump(malumot, open('saqlash.json','w'))",
"21. O'yin holatlari: mode = 'menu'/'playing'/'paused'/'game_over'",
"22. Oyna o'lchamiga moslashtirish: smoothscale(game_surf, window_size)",
"23. KONSTANTALARNI sinab ko'ring, o'yin qulay his qilguncha sozlang",
"24. requirements.txt yarating: pygame va opencv-python ro'yxatini kiriting",
"","DASTURCHI MA'LUMOTLARI","----------------------",
"  Abdug'affor Turgunov  |  TATU (Muhammad Al-Xorazmiy)  |  2026",
"  +998944403144  |  t.me/AbdugaffarTurgunov",
"","====================================================================",
"  O'rganish uchun ochiq — erkin o'rganing va o'z o'yiningizni yarating!",
"====================================================================",
], 'ru': [
"====================================================================",
"           КАК СОЗДАНА ЭТА ИГРА — FIREMAXE",
"====================================================================",
"","ОБЩЕЕ ОПИСАНИЕ","-------------",
"FIREMAXE — 2D игра с боковой прокруткой о пожарнике,",
"созданная на Python 3.12 и Pygame. Игрок управляет пожарной",
"машиной и тушит горящие объекты водой.",
"Это дипломный проект И учебный ресурс для начинающих разработчиков.",
"","СТРУКТУРА ПАПОК И ФАЙЛОВ","------------------------",
"FIREMAXE/",
"  main.py              -- Весь код (архитектура одного файла)",
"  requirements.txt     -- Список Python-пакетов",
"  save_data/",
"    highscore.txt      -- Лучший счёт (простой текст)",
"    challenge.json     -- Данные режима испытания (JSON)",
"  assets/images/",
"    background/        -- backgroundcity.jpg (прокручиваемый фон)",
"                          chunk1-7.png (куски земли с прозрачностью)",
"                          cloud1-4.png (параллакс-облака)",
"    items/             -- vehicle.png tree.png log.png",
"                          Home.png electr.png camp.png",
"                          vehiclefired/treefired/... (сгоревшие)",
"    player/            -- car1.png car2.png (2-кадровая анимация)",
"                          wheel.png (вращается при езде)",
"    effects/           -- fire1-8.png spray1-4.png ex1-5.png",
"    collect/           -- water.png gass.png (иконки HUD/предметы)",
"    cursor/            -- cursor.png (курсор мыши)",
"  assets/sounds/       -- Все аудиофайлы .mp3",
"  assets/intro/        -- intro.mp4 + intro.mp3",
"  assets/loading/      -- loading.mp4 + loading.mp3",
"","СПРАЙТЫ И ИЗОБРАЖЕНИЯ","--------------------",
"backgroundcity.jpg  : 9714x1460px. Масштаб до высоты экрана,",
"                      повторяется горизонтально. Движется с world_offset.",
"                      Машина стоит -> offset не меняется -> фон стоит.",
"chunk1-7.png        : Куски ландшафта с прозрачностью.",
"                      Альфа-канал -> массив высот для физики.",
"car1/2.png          : Поочерёдно сменяются -> анимация при движении.",
"wheel.png           : Поворачивается на (скорость/радиус)*dt градусов/кадр.",
"fire1-8.png         : 8-кадровый огонь, рисуется поверх горящего объекта.",
"spray1-4.png        : 4-кадровая анимация струи воды.",
"ex1-5.png           : Взрыв — только при столкновении машины с огнём.",
"vehicle/tree/..     : Изображения в горящем состоянии.",
"vehiclefired/..     : Сгоревшие версии, показываются 3 секунды.",
"","ЗВУКОВЫЕ ЭФФЕКТЫ","----------------",
"background.mp3      : Музыка главного меню (loop).",
"engineback.mp3      : Фоновая музыка во время игры (loop).",
"enginegas.mp3       : Звук двигателя, только когда машина едет.",
"spray.mp3           : Каждый выстрел водой.",
"collideonfire.mp3   : Вода попала в горящий объект.",
"collideonground.mp3 : Вода попала в землю.",
"watercollect.mp3    : Подобрана вода.",
"pickup.mp3          : Подобрано топливо.",
"explode.mp3         : Машина коснулась огня (конец игры).",
"siren.mp3           : Предупреждение при воде или топливе < 25%.",
"","АРХИТЕКТУРА КОДА","---------------",
"Всё в main.py, разделено на секции:",
"","1. КОНСТАНТЫ -- Все числа в одном месте.",
"   BASE_SCROLL_SPEED, FIRE_SPAWN_INTERVAL, SPRAY_GRAVITY и т.д.",
"","2. СОХРАНЕНИЕ -- Функции load/save через .txt и .json файлы.",
"","3. ПЕРЕВОДЫ -- Словарь T{} связывает ключи с 3 языками.",
"   t('ключ') возвращает строку текущего языка.",
"   tf('ключ', значение) — с форматированием.",
"   Смените `lang` на 'en', 'uz' или 'ru'.",
"","4. ЗАГРУЗКА РЕСУРСОВ -- Изображения масштабируются ОДИН раз при старте.",
"   smoothscale_ka() сохраняет пропорции.",
"   build_heightmap() читает альфа-канал PNG и строит список высот.",
"","5. КЛАССЫ:",
"   ChunkStrip  -- Бесконечный ландшафт. Стыкует куски по краям.",
"   Cloud       -- Параллакс. Движется со скоростью 25% от мира.",
"   Spray       -- Водяной снаряд с гравитацией (дуговая траектория).",
"   FireItem    -- Горящий объект. Нужно 2-4 попадания (случайно).",
"                  Показывает полосу прогресса попаданий.",
"                  После тушения — сгоревшее изображение 3 секунды.",
"   Pickup      -- Подбираемый предмет. Покачивается через sin().",
"   Explosion   -- Покадровая анимация, только при столкновении.",
"   Player      -- Пожарная машина. Двухточечное слежение за склоном.",
"   TextInput   -- Виджет ввода текста для условий испытания.",
"","6. СОСТОЯНИЕ ИГРЫ -- Словарь Python со всеми переменными.",
"   reset_game() создаёт чистое состояние.",
"   Перезапуск = game = reset_game()",
"","7. ГЛАВНЫЙ ЦИКЛ -- while True: События -> Обновление -> Рисование.",
"   dt = clock.tick(60) / 1000.0  -- дельта-время в секундах.",
"   УМНОЖАЙТЕ всё движение на dt для независимости от FPS.",
"","ИГРОВЫЕ МЕХАНИКИ","---------------",
"ДВИЖЕНИЕ (Инерция):",
"  D: скорость += FORWARD_ACCEL * dt (до BASE_SCROLL_SPEED)",
"  A: скорость -= REVERSE_ACCEL * dt (или BRAKE_DECEL при торможении)",
"  Без клавиши: скорость -> 0 на COAST_DECEL * dt в секунду",
"  world_offset += скорость * dt",
"","СЛЕДОВАНИЕ ПО РЕЛЬЕФУ:",
"  У машины две точки контакта: задняя и передняя",
"  Каждая запрашивает карту высот нужного куска",
"  угол = degrees(atan2(y_перед - y_зад, 2*half_base))",
"","ПРОКРУТКА ФОНА:",
"  смещение = int(world_offset) % ширина_фона",
"  Рисовать фон на x=-смещение, затем x=-смещение+ширина_фона",
"  Машина стоит -> world_offset не меняется -> фон стоит",
"","СПРЕЙ ВОДЫ:",
"  Клик -> Spray(позиция_форсунки, к_курсору, скорость)",
"  Каждый кадр: vy += SPRAY_GRAVITY * dt",
"  Столкновение: spray_rect.colliderect(hitbox_предмета)",
"  Попадание: item.take_hit() -> попаданий++",
"  попаданий >= нужно (2-4): потушен=True, +10 очков, нет взрыва",
"","РЕЖИМ ИСПЫТАНИЯ:",
"  Мастер из 3 шагов: время -> цель -> 3 условия",
"  Сохраняется в challenge.json сразу",
"  Таймер: ch_session[time_left] -= dt каждый кадр",
"  Неограниченные попытки пока таймер не истёк",
"  Победа: счёт >= цель до конца таймера",
"  Поражение: таймер = 0. Выбирается случайное условие из 3.",
"  Сохраняется в JSON. Проверяется при следующем запуске.",
"","КАК СОЗДАТЬ ИГРУ (Пошагово, А до Я)","--------------------------------------",
"1.  Установите Python 3.12: https://python.org",
"2.  pip install pygame opencv-python",
"3.  Создайте папку: МОЯГРА/ с assets/images/ и assets/sounds/",
"4.  Создайте main.py. Напишите: import pygame; pygame.init()",
"5.  Окно: screen = pygame.display.set_mode((1280, 720))",
"6.  Игровой цикл:",
"      clock = pygame.time.Clock()",
"      while True:",
"          dt = clock.tick(60) / 1000.0",
"          for event in pygame.event.get(): ...",
"          screen.fill((0,0,0))",
"          pygame.display.flip()",
"7.  Загрузка и отрисовка изображения:",
"      img = pygame.image.load('игрок.png').convert_alpha()",
"      screen.blit(img, (x, y))",
"8.  Движение клавишами (умножайте на dt!):",
"      keys = pygame.key.get_pressed()",
"      if keys[pygame.K_RIGHT]: x += 300 * dt",
"9.  Скорость и ускорение:",
"      скорость += ускорение * dt",
"      позиция += скорость * dt",
"10. Создайте куски ландшафта с прозрачным PNG",
"11. Карта высот: читайте альфа-канал по столбцам",
"12. Посадите машину на землю по y-высоте",
"13. Угол наклона: atan2(разница_высот, горизонтальное_расстояние)",
"14. Снаряд: спавн у дула, задайте vx/vy, добавьте гравитацию",
"15. Коллизия: rect.colliderect()",
"16. Анимация: смещайте frame_index каждые N секунд",
"17. Параллакс: медленные слои на доле скорости быстрых",
"18. Звук: pygame.mixer.Sound('файл.mp3').play()",
"19. UI: font.render('Счёт: '+str(счёт), True, (255,255,255))",
"20. Сохранение: json.dump(данные, open('save.json','w'))",
"21. Состояния: mode = 'menu'/'playing'/'paused'/'game_over'",
"22. Масштаб: pygame.transform.smoothscale(game_surf, window_size)",
"23. Тестируйте и настраивайте КОНСТАНТЫ пока не станет комфортно",
"24. Создайте requirements.txt со списком pygame и opencv-python",
"","ИНФОРМАЦИЯ О РАЗРАБОТЧИКЕ","------------------------",
"  Абдугаффар Тургунов  |  ТУИТ (им. Мухаммада Аль-Хорезми)  |  2026",
"  +998944403144  |  t.me/AbdugaffarTurgunov",
"","====================================================================",
"     Код открыт для изучения — учитесь и создавайте свои игры!",
"====================================================================",
]}

# ========================= PYGAME INIT =========================
pygame.init()
pygame.mixer.init()
fullscreen = True
screen = pygame.display.set_mode((0,0), pygame.FULLSCREEN) if fullscreen else pygame.display.set_mode((WIDTH,HEIGHT), pygame.RESIZABLE)
window_size = screen.get_size()
pygame.display.set_caption("FIREMAXE")
game_surface = pygame.Surface((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font       = pygame.font.SysFont("arial", 24, bold=True)
mid_font   = pygame.font.SysFont("arial", 34, bold=True)
big_font   = pygame.font.SysFont("arial", 60, bold=True)
score_font = pygame.font.SysFont("arial", 36, bold=True)
timer_font = pygame.font.SysFont("arial", 28, bold=True)
small_font = pygame.font.SysFont("arial", 18)

# ========================= HELPERS =========================
def img_path(*p): return os.path.join(BASE_DIR,"assets","images",*p)
def sound_path(*p): return os.path.join(BASE_DIR,"assets","sounds",*p)

def load_image(rel):
    p = img_path(*rel)
    if not os.path.exists(p): raise FileNotFoundError(f"Missing: {p}")
    return pygame.image.load(p).convert_alpha()

def smoothscale_ka(img, tw=None, th=None):
    w,h = img.get_size()
    if tw is None and th is None: return img
    s = (th/h) if tw is None else ((tw/w) if th is None else min(tw/w,th/h))
    return pygame.transform.smoothscale(img,(max(1,int(w*s)),max(1,int(h*s))))

def shrink_rect(r,sx,sy):
    nr = pygame.Rect(0,0,max(1,int(r.width*(1-sx))),max(1,int(r.height*(1-sy))))
    nr.center = r.center; return nr

def gxy(mp,ws): return mp[0]*WIDTH/ws[0], mp[1]*HEIGHT/ws[1]

def draw_overlay(surf,alpha=160):
    ov=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); ov.fill((0,0,0,alpha)); surf.blit(ov,(0,0))

def draw_bar(surf,x,y,w,h,pct,label):
    pct=max(0.0,min(100.0,pct))
    pygame.draw.rect(surf,(0,0,0),(x,y,w,h),2)
    fw=int((w-4)*(pct/100.0))
    r=int(255*(1.0-(pct-50)/50.0)) if pct>50 else 255
    g=255 if pct>50 else int(255*(pct/50.0))
    pygame.draw.rect(surf,(r,g,0),(x+2,y+2,fw,h-4))
    surf.blit(font.render(f"{label}: {int(pct)}%",True,(255,255,255)),(x,y-24))

def btn(surf,rect,text,hovered=False,bg=(230,230,230),fg=(0,0,0),f=None):
    f=f or mid_font
    pygame.draw.rect(surf,(255,255,255) if hovered else bg,rect,border_radius=10)
    pygame.draw.rect(surf,(0,0,0),rect,2,border_radius=10)
    txt=f.render(text,True,fg)
    surf.blit(txt,(rect.centerx-txt.get_width()//2,rect.centery-txt.get_height()//2))

# ========================= CURSOR =========================
_cp=img_path("cursor","cursor.png")
if os.path.exists(_cp):
    _ci=pygame.transform.scale(pygame.image.load(_cp).convert_alpha(),(32,32))
    pygame.mouse.set_cursor(pygame.cursors.Cursor((16,16),_ci))

# ========================= VIDEO =========================
def play_video(filepath):
    if not os.path.exists(filepath): return
    cap=cv2.VideoCapture(filepath)
    if not cap.isOpened(): return
    ap=os.path.splitext(filepath)[0]+".mp3"; ach=None
    if os.path.exists(ap):
        try: ach=pygame.mixer.Sound(ap).play()
        except: pass
    vfps=cap.get(cv2.CAP_PROP_FPS) or 30; vc=pygame.time.Clock(); running=True
    while running:
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT:
                if ach: ach.stop(); cap.release(); pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN and ev.key==pygame.K_ESCAPE: running=False
        if not running: break
        ret,frame=cap.read()
        if not ret: break
        fs=pygame.surfarray.make_surface(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB).swapaxes(0,1))
        screen.blit(pygame.transform.smoothscale(fs,window_size),(0,0))
        pygame.display.flip(); vc.tick(vfps)
    if ach: ach.stop(); cap.release()

# ========================= HEIGHTMAP =========================
def build_heightmap(surf):
    w,h=surf.get_size()
    try:
        alpha=pygame.surfarray.array_alpha(surf); heights=[h-1]*w
        for x in range(w):
            ys=(alpha[x]>0).nonzero()[0]
            heights[x]=int(ys[0]) if len(ys) else h-1
        return heights
    except:
        heights=[h-1]*w
        for x in range(w):
            for y in range(h):
                if surf.get_at((x,y)).a>0: heights[x]=y; break
        return heights

def sample_h(hm,x): return hm[int(max(0,min(len(hm)-1,x)))]
def sample_slope(hm,x,dx=10):
    x1=max(0,int(x-dx)); x2=min(len(hm)-1,int(x+dx))
    return math.atan2(hm[x2]-hm[x1],(x2-x1) or 1)

# ========================= LOAD ASSETS =========================
# Terrain
chunks=[]
for _i in range(1,8):
    _img=load_image(("background",f"chunk{_i}.png"))
    chunks.append(smoothscale_ka(_img,tw=WIDTH))
chunk_hms=[build_heightmap(c) for c in chunks]

# City background — scrolls with world_offset
_braw=pygame.image.load(img_path("background","backgroundcity.jpg")).convert()
_bsc=HEIGHT/_braw.get_height()
bg_city_w=max(WIDTH+1,int(_braw.get_width()*_bsc))
bg_city=pygame.transform.smoothscale(_braw,(bg_city_w,HEIGHT)); del _braw

# Clouds
cloud_imgs=[smoothscale_ka(load_image(("background",f"cloud{i}.png")),tw=320) for i in range(1,5)]

# Player
car1_img=smoothscale_ka(load_image(("player","car1.png")),tw=CAR_TARGET_WIDTH)
car2_img=smoothscale_ka(load_image(("player","car2.png")),tw=CAR_TARGET_WIDTH)
wheel_img=smoothscale_ka(load_image(("player","wheel.png")),tw=WHEEL_TARGET_W)
car_h=car1_img.get_height(); car_w=car1_img.get_width()

# HUD
gas_icon=smoothscale_ka(load_image(("collect","gass.png")),th=HUD_ICON_H)
water_icon=smoothscale_ka(load_image(("collect","water.png")),th=HUD_ICON_H)

# Effects
explosion_frames=[smoothscale_ka(load_image(("effects",f"ex{i}.png")),th=int(car_h*1.5)) for i in range(1,6)]
fire_frames=[smoothscale_ka(load_image(("effects",f"fire{i}.png")),th=90) for i in range(1,9)]
spray_frames=[smoothscale_ka(load_image(("effects",f"spray{i}.png")),th=90) for i in range(1,5)]
item_fire_frames=[smoothscale_ka(f.copy(),th=72) for f in fire_frames]

# Items (burning + burned)
ITEM_TYPES=['vehicle','tree','log','home','electr','camp']
ITEM_SIZES={'vehicle':85,'tree':115,'log':65,'home':130,'electr':135,'camp':75}
ITEM_FILES={'vehicle':'vehicle.png','tree':'tree.png','log':'log.png','home':'Home.png','electr':'electr.png','camp':'camp.png'}
ITEM_FIRED={'vehicle':'vehiclefired.png','tree':'treefired.png','log':'logfired.png','home':'homefired.png','electr':'electrfired.png','camp':'campfired.png'}
item_images={}; item_fired_images={}
for _it in ITEM_TYPES:
    _h=ITEM_SIZES[_it]
    item_images[_it]=smoothscale_ka(load_image(("items",ITEM_FILES[_it])),th=_h)
    item_fired_images[_it]=smoothscale_ka(load_image(("items",ITEM_FIRED[_it])),th=_h)

# Sticker
_sp=img_path("sticker_sad.png")
if os.path.exists(_sp):
    sticker_img=smoothscale_ka(pygame.image.load(_sp).convert_alpha(),tw=150,th=150)
else:
    sticker_img=pygame.Surface((150,150),pygame.SRCALPHA)
    pygame.draw.circle(sticker_img,(100,100,100),(75,75),75)
    pygame.draw.circle(sticker_img,(0,0,0),(50,55),12)
    pygame.draw.circle(sticker_img,(0,0,0),(100,55),12)
    pygame.draw.arc(sticker_img,(0,0,0),(40,80,70,40),0,math.pi,5)

# ========================= SOUNDS =========================
sounds={}
_snames=["watercollect","spray","pickup","explode","siren","enginegas","collideonground","collideonfire"]
def _load_sounds():
    global sounds; sounds={}
    for _n in _snames:
        _p=sound_path(f"{_n}.mp3")
        if os.path.exists(_p):
            try: sounds[_n]=pygame.mixer.Sound(_p)
            except: pass
_load_sounds()

bg_mus=sound_path("background.mp3"); gm_mus=sound_path("engineback.mp3")
cur_music=None; mus_paused=False

def reinit_mixer():
    global cur_music,mus_paused
    try: pygame.mixer.quit()
    except: pass
    pygame.mixer.init(); cur_music=None; mus_paused=False; _load_sounds()

def play_music(track):
    global cur_music,mus_paused
    try: pygame.mixer.music.stop()
    except: pass
    p=bg_mus if track=='background' else gm_mus
    if os.path.exists(p):
        try: pygame.mixer.music.load(p); pygame.mixer.music.set_volume(0.5); pygame.mixer.music.play(-1); cur_music=track; mus_paused=False
        except: pass

def stop_music():
    global cur_music,mus_paused
    try: pygame.mixer.music.stop()
    except: pass
    cur_music=None; mus_paused=False

def pause_music():
    global mus_paused
    if not mus_paused and cur_music: pygame.mixer.music.pause(); mus_paused=True

def unpause_music():
    global mus_paused
    if mus_paused and cur_music: pygame.mixer.music.unpause(); mus_paused=False

# ========================= CLASSES =========================
class ChunkStrip:
    def __init__(self):
        self.items=[]; x=0
        idx=random.randrange(len(chunks))
        self.items.append({"idx":idx,"world_x":x,"base_y":HEIGHT-chunks[idx].get_height()})
        x+=chunks[idx].get_width()
        for _ in range(3): self._add(x); x+=chunks[self.items[-1]["idx"]].get_width()

    def _add(self,x):
        if not self.items:
            idx=random.randrange(len(chunks))
            self.items.append({"idx":idx,"world_x":x,"base_y":HEIGHT-chunks[idx].get_height()}); return
        prev=self.items[-1]; pidx=prev["idx"]; pw=chunks[pidx].get_width()
        pgy=prev["base_y"]+sample_h(chunk_hms[pidx],pw-1)
        idx=random.randrange(len(chunks))
        self.items.append({"idx":idx,"world_x":x,"base_y":pgy-sample_h(chunk_hms[idx],0)})

    def ensure_coverage(self,wo):
        left=wo-BACK_BUFFER_SCREENS*WIDTH; right=wo+WIDTH*2
        self.items=[c for c in self.items if c["world_x"]+chunks[c["idx"]].get_width()>left]
        if not self.items:
            idx=random.randrange(len(chunks))
            self.items.append({"idx":idx,"world_x":int(wo),"base_y":HEIGHT-chunks[idx].get_height()})
        rm=max(c["world_x"]+chunks[c["idx"]].get_width() for c in self.items)
        while rm<right: self._add(rm); rm+=chunks[self.items[-1]["idx"]].get_width()

    def draw(self,surf,wo):
        for c in self.items:
            idx=c["idx"]; x=c["world_x"]-wo
            if x+chunks[idx].get_width()<-50 or x>WIDTH+50: continue
            surf.blit(chunks[idx],(x,c["base_y"]))

    def surface_y(self,wx):
        for c in self.items:
            idx=c["idx"]; wx0=c["world_x"]; w=chunks[idx].get_width()
            if wx0<=wx<wx0+w:
                lx=wx-wx0; return c["base_y"]+sample_h(chunk_hms[idx],lx),sample_slope(chunk_hms[idx],lx)
        return HEIGHT-120,0.0


class Cloud:
    def __init__(self):
        self.img=random.choice(cloud_imgs); self.x=random.randint(-200,WIDTH); self.y=random.randint(20,220)
    def update(self,dt,spd):
        self.x-=spd*CLOUD_SPEED_FACTOR*dt
        if self.x<-self.img.get_width()-50:
            self.img=random.choice(cloud_imgs); self.x=WIDTH+random.randint(20,240); self.y=random.randint(20,220)
    def draw(self,surf): surf.blit(self.img,(self.x,self.y))


class Spray:
    def __init__(self,wx,wy,vx,vy):
        self.wx=wx; self.wy=wy; self.vx=vx; self.vy=vy
        self.life=SPRAY_LIFE; self.at=0.0; self.frame=0; self.alive=True; self.hg=False; self.hf=False
    def update(self,dt,strip,wo):
        self.life-=dt
        if self.life<=0: self.alive=False; return
        self.vy+=SPRAY_GRAVITY*dt; self.wx+=self.vx*dt; self.wy+=self.vy*dt
        gy,_=strip.surface_y(self.wx)
        if self.wy>=gy:
            if not self.hg and "collideonground" in sounds: sounds["collideonground"].play(); self.hg=True
            self.alive=False; return
        self.at+=dt
        if self.at>=0.05: self.at=0.0; self.frame=(self.frame+1)%len(spray_frames)
    def img(self): return spray_frames[self.frame]
    def rect(self,wo): return self.img().get_rect(center=(int(self.wx-wo),int(self.wy)))


class FireItem:
    """Burning object. Needs 2-4 water hits. No explosion on extinguish."""
    def __init__(self,world_x):
        self.world_x=world_x; self.world_y=0
        self.itype=random.choice(ITEM_TYPES)
        self.hits_needed=random.randint(2,4); self.hits=0
        self.alive=True; self.extinguished=False; self.burned_t=3.0
        self.fat=0.0; self.fframe=0

    def take_hit(self):
        self.hits+=1
        if self.hits>=self.hits_needed: self.extinguished=True; return True
        return False

    def update(self,dt,strip,wo):
        self.world_y,_=strip.surface_y(self.world_x)
        if self.extinguished:
            self.burned_t-=dt
            if self.burned_t<=0: self.alive=False
        else:
            self.fat+=dt
            if self.fat>=0.07: self.fat=0.0; self.fframe=(self.fframe+1)%len(fire_frames)

    def screen_xy(self,wo): return int(self.world_x-wo),int(self.world_y)

    def rect(self,wo):
        img=(item_fired_images if self.extinguished else item_images)[self.itype]
        sx,sy=self.screen_xy(wo); return img.get_rect(midbottom=(sx,sy))

    def hitbox(self,wo): return shrink_rect(self.rect(wo),0.15,0.1)

    def draw(self,surf,wo):
        sx,sy=self.screen_xy(wo)
        iimg=(item_fired_images if self.extinguished else item_images)[self.itype]
        r=iimg.get_rect(midbottom=(sx,sy)); surf.blit(iimg,r.topleft)
        if not self.extinguished:
            fi=item_fire_frames[self.fframe]
            surf.blit(fi,fi.get_rect(midbottom=(sx,sy-iimg.get_height()//5)))
            if self.hits>0:
                bw=max(20,iimg.get_width()); bx=r.centerx-bw//2; by=r.top-14
                pygame.draw.rect(surf,(60,60,60),(bx,by,bw,8),border_radius=4)
                pygame.draw.rect(surf,(0,180,255),(bx,by,int(bw*self.hits/self.hits_needed),8),border_radius=4)


class Pickup:
    def __init__(self,kind,wx):
        self.kind=kind; self.wx=wx; self.wy=0; self.alive=True
        self.img=water_icon if kind=="water" else gas_icon
        self.bt=random.uniform(0,math.pi*2)
    def update(self,strip,wo,dt):
        self.wy,_=strip.surface_y(self.wx); self.bt+=dt*3.0
    def rect(self,wo):
        b=math.sin(self.bt)*6; return self.img.get_rect(midbottom=(int(self.wx-wo),int(self.wy-b)))
    def draw(self,surf,wo): surf.blit(self.img,self.rect(wo).topleft)


class Explosion:
    def __init__(self,wx,wy):
        self.wx=wx; self.wy=wy; self.frame=0; self.life=0.5; self.ml=0.5; self.alive=True
    def update(self,dt):
        self.life-=dt
        if self.life<=0: self.alive=False
        else: self.frame=min(int((1-self.life/self.ml)*(len(explosion_frames)-1)),len(explosion_frames)-1)
    def draw(self,surf,wo):
        img=explosion_frames[self.frame]; surf.blit(img,img.get_rect(center=(int(self.wx-wo),int(self.wy))))


class Player:
    def __init__(self,sx):
        self.sx=sx; self.wx=0; self.gy=0; self.angle=0.0; self.spin=0.0
        self.cimgs=[car1_img,car2_img]; self.ci=0; self.at=0.0; self.cimg=car1_img
        self.cw=car1_img.get_width(); self.ch=car1_img.get_height()
        self.wh=wheel_img.get_height(); self.wr=self.wh/2.0; self.hb=self.cw*0.30
        self.rgy=0.0; self.fgy=0.0

    def update(self,dt,wo,strip,spd):
        self.wx=wo+self.sx
        self.rgy,_=strip.surface_y(self.wx-self.hb); self.fgy,_=strip.surface_y(self.wx+self.hb)
        self.angle=max(-MAX_CAR_ROT_DEG,min(MAX_CAR_ROT_DEG,-math.degrees(math.atan2(self.fgy-self.rgy,2*self.hb))))
        self.gy=(self.rgy+self.fgy)/2.0
        if abs(spd)>5:
            self.spin+=(spd/max(1.0,self.wr))*(180.0/math.pi)*dt
            self.at+=dt
            if self.at>=0.1: self.at=0.0; self.ci=(self.ci+1)%2; self.cimg=self.cimgs[self.ci]
        else: self.at=0.0; self.ci=0; self.cimg=car1_img

    def draw(self,surf):
        rw=pygame.transform.rotate(wheel_img,self.angle-self.spin)
        rcx=int(self.sx-self.hb); fcx=int(self.sx+self.hb)
        surf.blit(rw,rw.get_rect(center=(rcx,int(self.rgy-self.wr))))
        surf.blit(rw,rw.get_rect(center=(fcx,int(self.fgy-self.wr))))
        rc=pygame.transform.rotate(self.cimg,self.angle)
        surf.blit(rc,rc.get_rect(center=(self.sx,int(self.gy-self.ch//2))))

    def rect(self):
        return shrink_rect(self.cimg.get_rect(midbottom=(self.sx,int(self.gy))),CAR_HITBOX_SHRINK[0],CAR_HITBOX_SHRINK[1])

    def nozzle(self,wo):
        rad=math.radians(self.angle)
        return wo+self.sx+math.cos(rad)*65, int(self.gy-self.ch//2)-math.sin(rad)*65-15


class TextInput:
    def __init__(self,rect,ph=""):
        self.rect=rect; self.ph=ph; self.text=""; self.active=False; self.cv=True; self.ct=0.0
        self.is_password=False
    def key(self,ev):
        if not self.active: return
        if ev.key==pygame.K_BACKSPACE: self.text=self.text[:-1]
        elif ev.key not in (pygame.K_RETURN,pygame.K_TAB,pygame.K_ESCAPE):
            if len(self.text)<100: self.text+=ev.unicode
    def click(self,gx,gy): self.active=self.rect.collidepoint(gx,gy)
    def update(self,dt):
        self.ct+=dt
        if self.ct>=0.5: self.ct=0.0; self.cv=not self.cv
    def draw(self,surf):
        bc=(255,140,0) if self.active else (150,150,150)
        pygame.draw.rect(surf,(255,255,255),self.rect,border_radius=6)
        pygame.draw.rect(surf,bc,self.rect,2,border_radius=6)
        display=("●"*len(self.text) if self.is_password else self.text)+("|" if self.active and self.cv else "")
        txt=font.render(display if (self.text or self.active) else self.ph,True,(0,0,0) if self.text else (160,160,160))
        surf.blit(txt,(self.rect.x+8,self.rect.centery-txt.get_height()//2))

# ========================= GAME STATE =========================
def reset_game(hs=None):
    if hs is None: hs=load_highscore()
    return {"world_offset":0.0,"scroll_speed":0.0,"velocity":0.0,
            "strip":ChunkStrip(),"clouds":[Cloud() for _ in range(6)],
            "player":Player(CAR_SCREEN_X),"fires":[],"pickups":[],"sprays":[],"explosions":[],
            "fuel":100.0,"water":100.0,"score":0,"highscore":hs,"prev_highscore":hs,
            "game_over":False,"game_over_reason":None,"fire_timer":0.0,"pickup_timer":0.0,
            "elapsed_time":0.0,"new_record":False,"new_record_timer":0.0,"new_record_achieved":False,
            "zoom_active":False,"zoom_start_time":0.0}

def can_spawn(game,wx):
    return all(abs(f.world_x-wx)>=FIRE_MIN_DISTANCE for f in game["fires"])

# ========================= PROGRAM STATE =========================
mode="loading_video"; intro_not_played=True; game=reset_game()
quit_confirm_action=None; previous_mode=None

ch_session={"active":False,"time_left":0.0,"target_score":0,"best_score":0,"retry_overlay":0.0}
cs_step=1; cs_minutes=None; cs_target=None
_iw=WIDTH-200
cs_inputs=[TextInput(pygame.Rect(100,340,_iw,52),tf('cond_ph',i+1)) for i in range(3)]
cs_error=""

# Parental control text inputs (password fields)
_pw_rect = pygame.Rect(WIDTH//2-250, 0, 500, 52)  # y set dynamically; reuse same rect width
def _pc_input(y, ph=""): return TextInput(pygame.Rect(WIDTH//2-250, y, 500, 52), ph)
pc_inputs = {
    # Setup screen (first launch)
    "setup_game_pw1":   _pc_input(270, "Password 1"),
    "setup_game_pw2":   _pc_input(340, "Confirm Password 1"),
    "setup_folder_pw1": _pc_input(450, "Password 2"),
    "setup_folder_pw2": _pc_input(520, "Confirm Password 2"),
    # Enter password screen
    "enter_pw":         _pc_input(310, "Password"),
    # Change passwords screen
    "chg_game_pw1":     _pc_input(240, "New Password 1"),
    "chg_game_pw2":     _pc_input(310, "Confirm Password 1"),
    "chg_folder_pw1":   _pc_input(420, "New Password 2"),
    "chg_folder_pw2":   _pc_input(490, "Confirm Password 2"),
}
# Make all password inputs mask their text
for _k, _inp in pc_inputs.items():
    _inp.is_password = True
pending_action=None; cond_deny_timer=0.0; cond_deny_active=False
ch_result_won=False; ch_result_score=0; ch_result_task=""
howmade_scroll=0; howmade_lang=lang; HMLINE=22
lang_btn=pygame.Rect(WIDTH-110,15,95,38)
engine_ch=None; engine_play=False; siren_trig=False

# ========================= PARENTAL CONTROL STATE =========================
# Modes: "pc_setup" (first launch), "pc_enter_pw", "pc_panel", "pc_logs", "pc_change_pw"
pc_mode = None          # current parental sub-mode
pc_return_to = "menu"   # where to go when exiting pc

# Password input fields are initialized above and reused throughout the game.
pc_error = ""
pc_success = ""
pc_success_timer = 0.0
pc_active_field = None   # which field is focused in pc screens
pc_reveal_folder_pw = False  # toggle to show folder password in panel
pc_log_scroll = 0
pc_log_data = []         # loaded log entries for display

def update_sounds(game):
    global siren_trig
    low=game["fuel"]<25 or game["water"]<25
    if low and not siren_trig:
        if "siren" in sounds: sounds["siren"].play(); siren_trig=True
    elif not low: siren_trig=False

# ========================= LOADING VIDEO =========================
if mode=="loading_video":
    play_video(os.path.join(BASE_DIR,"assets","loading","loading.mp4"))
    reinit_mixer(); play_music('background')
    if not parental_setup_done():
        mode="pc_setup"
        for k,v in pc_inputs.items(): v.text=""
        pc_error=""; pc_success=""
        # activate first field
        pc_inputs["setup_game_pw1"].active=True
    else:
        mode="menu"

# ========================= MAIN LOOP =========================
while True:
    dt=min(clock.tick(FPS)/1000.0,0.05)
    mp=pygame.mouse.get_pos(); mouse_click=False
    gx,gy=gxy(mp,window_size); events=pygame.event.get()

    for ev in events:
        if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
        if ev.type==pygame.VIDEORESIZE:
            window_size=(ev.w,ev.h)
            if not fullscreen: screen=pygame.display.set_mode(window_size,pygame.RESIZABLE)
        if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1: mouse_click=True
        if ev.type==pygame.MOUSEWHEEL and mode=="about_howmade":
            howmade_scroll=max(0,howmade_scroll-ev.y*HMLINE*2)
        if ev.type==pygame.MOUSEWHEEL and mode=="pc_logs":
            pc_log_scroll=max(0,pc_log_scroll-ev.y*22*3)
        if ev.type==pygame.KEYDOWN:
            if ev.key==FULLSCREEN_KEY:
                fullscreen=not fullscreen
                screen=pygame.display.set_mode((0,0),pygame.FULLSCREEN) if fullscreen else pygame.display.set_mode((WIDTH,HEIGHT),pygame.RESIZABLE)
                window_size=screen.get_size()
            elif mode in ("pc_setup","pc_enter_pw","pc_change_pw"):
                for k,v in pc_inputs.items():
                    if v.active: v.key(ev)
            elif mode=="playing" and not game["game_over"] and ev.key in (pygame.K_ESCAPE,pygame.K_p):
                mode="paused"; pause_music()
            elif mode=="paused" and ev.key in (pygame.K_ESCAPE,pygame.K_p):
                mode="playing"; unpause_music()
            elif mode=="about" and ev.key==pygame.K_ESCAPE: mode="menu"
            elif mode in ("pc_enter_pw","pc_panel","pc_logs","pc_change_pw") and ev.key==pygame.K_ESCAPE:
                if mode=="pc_enter_pw": mode=pc_return_to
                elif mode in ("pc_logs","pc_change_pw"): mode="pc_panel"
                elif mode=="pc_panel": mode=pc_return_to
            elif mode=="about_howmade":
                if ev.key==pygame.K_ESCAPE: mode="about"
                elif ev.key in (pygame.K_DOWN,pygame.K_s): howmade_scroll+=HMLINE*3
                elif ev.key in (pygame.K_UP,pygame.K_w): howmade_scroll=max(0,howmade_scroll-HMLINE*3)
            elif mode=="pc_logs":
                if ev.key==pygame.K_ESCAPE: mode="pc_panel"
                elif ev.key in (pygame.K_DOWN,pygame.K_s): pc_log_scroll+=22*3
                elif ev.key in (pygame.K_UP,pygame.K_w): pc_log_scroll=max(0,pc_log_scroll-22*3)
            elif mode=="challenge_result" and ev.key==pygame.K_ESCAPE: mode="menu"
            elif mode=="playing" and game["game_over"] and not ch_session["active"] and ev.key==pygame.K_r:
                engine_play=False; engine_ch=None; siren_trig=False
                log_action("game_restart","Player restarted after game over")
                game=reset_game(game["highscore"]); mode="playing"; play_music('game')
            elif mode=="challenge_setup":
                if ev.key==pygame.K_ESCAPE: mode="menu"
                elif cs_step==3:
                    for inp in cs_inputs: inp.key(ev)
            elif mode=="condition_check" and ev.key==pygame.K_ESCAPE:
                mode="menu"; pending_action=None

        # Water spray click
        if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1 and mode=="playing" and not game["game_over"] and game["water"]>=SPRAY_COST:
            if "spray" in sounds: sounds["spray"].play()
            sgx,sgy=gxy(mp,window_size)
            tx=game["world_offset"]+sgx; ty=sgy
            px,py=game["player"].nozzle(game["world_offset"])
            dx2=tx-px; dy2=ty-py; dist=math.hypot(dx2,dy2)
            if dist>0:
                dx2/=dist; dy2/=dist
                ang=math.atan2(dy2,dx2)+random.uniform(-SPRAY_SPREAD,SPRAY_SPREAD)
                game["sprays"].append(Spray(px,py,math.cos(ang)*SPRAY_SPEED,math.sin(ang)*SPRAY_SPEED))
                game["water"]=max(0.0,game["water"]-SPRAY_COST)

    # Text inputs in challenge setup step 3
    if mode=="challenge_setup" and cs_step==3 and mouse_click:
        for inp in cs_inputs: inp.click(gx,gy)
    # Parental control input click
    if mode in ("pc_setup","pc_enter_pw","pc_change_pw") and mouse_click:
        for v in pc_inputs.values(): v.click(gx,gy)

    # Language switch
    if mode=="menu" and mouse_click and lang_btn.collidepoint(gx,gy):
        lang='en' if lang=='uz' else ('ru' if lang=='en' else 'uz')
        for i2,inp in enumerate(cs_inputs): inp.ph=tf('cond_ph',i2+1)

    # Engine sound
    if mode=="playing" and not game["game_over"]:
        mv=abs(game["velocity"])>10
        if mv and not engine_play and "enginegas" in sounds:
            engine_ch=sounds["enginegas"].play(-1); engine_play=True
        elif not mv and engine_play:
            if engine_ch: engine_ch.stop(); engine_play=False
    else:
        if engine_play:
            if engine_ch: engine_ch.stop(); engine_play=False

    # ========================= UPDATE =========================
    if mode=="playing" and not game["game_over"]:
        keys=pygame.key.get_pressed(); vel=game["velocity"]
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            vel=min(BASE_SCROLL_SPEED,vel+(FORWARD_ACCEL if vel>=0 else BRAKE_DECEL)*dt)
        elif keys[pygame.K_a] or keys[pygame.K_LEFT]:
            vel=max(-REVERSE_SCROLL_SPEED,vel-(REVERSE_ACCEL if vel<=0 else BRAKE_DECEL)*dt)
        else:
            if vel>0: vel=max(0.0,vel-COAST_DECEL*dt)
            elif vel<0: vel=min(0.0,vel+COAST_DECEL*dt)
            if abs(vel)<MIN_VELOCITY: vel=0.0
        game["velocity"]=vel; game["scroll_speed"]=vel
        game["world_offset"]=max(0.0,game["world_offset"]+vel*dt)
        game["strip"].ensure_coverage(game["world_offset"])
        for c in game["clouds"]: c.update(dt,vel)
        game["player"].update(dt,game["world_offset"],game["strip"],vel)

        if vel>MIN_VELOCITY: game["fuel"]-=FUEL_DRAIN_FORWARD*(vel/BASE_SCROLL_SPEED)*dt
        elif vel<-MIN_VELOCITY: game["fuel"]-=FUEL_DRAIN_REVERSE*(abs(vel)/REVERSE_SCROLL_SPEED)*dt
        else: game["fuel"]-=FUEL_DRAIN_IDLE*dt
        if game["fuel"]<=0:
            game["fuel"]=0; game["game_over"]=True; game["game_over_reason"]='fuel'
            log_action("game_over_fuel",f"Score: {game['score']}  Time: {int(game['elapsed_time']//60):02d}:{int(game['elapsed_time']%60):02d}")
            game["zoom_active"]=True; game["zoom_start_time"]=pygame.time.get_ticks()/1000.0

        game["elapsed_time"]+=dt

        game["fire_timer"]+=dt
        if game["fire_timer"]>=FIRE_SPAWN_INTERVAL and len(game["fires"])<MAX_FIRES:
            game["fire_timer"]=0.0
            wx=game["world_offset"]+WIDTH+random.randint(250,650)
            if can_spawn(game,wx): game["fires"].append(FireItem(wx))

        game["pickup_timer"]+=dt
        if game["pickup_timer"]>=PICKUP_SPAWN_INTERVAL and len(game["pickups"])<MAX_PICKUPS:
            game["pickup_timer"]=0.0
            kind="water" if random.random()<PICKUP_WATER_PROB else "gas"
            wx=game["world_offset"]+WIDTH+random.randint(220,700)
            game["pickups"].append(Pickup(kind,wx))

        for sp in game["sprays"]: sp.update(dt,game["strip"],game["world_offset"])
        game["sprays"]=[sp for sp in game["sprays"] if sp.alive]
        for f in game["fires"]: f.update(dt,game["strip"],game["world_offset"])
        for p in game["pickups"]: p.update(game["strip"],game["world_offset"],dt)

        for p in game["pickups"]:
            if game["player"].rect().colliderect(p.rect(game["world_offset"])):
                if p.kind=="gas": game["fuel"]=min(100.0,game["fuel"]+GAS_PICKUP); sounds.get("pickup",None) and sounds["pickup"].play()
                else: game["water"]=min(100.0,game["water"]+WATER_PICKUP); sounds.get("watercollect",None) and sounds["watercollect"].play()
                game["score"]+=3; p.alive=False
        game["pickups"]=[p for p in game["pickups"] if p.alive]

        # Spray vs FireItem — NO explosion on extinguish
        for sp in game["sprays"]:
            sr=sp.rect(game["world_offset"])
            for f in game["fires"]:
                if not f.extinguished and sr.colliderect(f.hitbox(game["world_offset"])):
                    if "collideonfire" in sounds and not sp.hf: sounds["collideonfire"].play(); sp.hf=True
                    if f.take_hit(): game["score"]+=10  # extinguished — no explosion!
                    sp.alive=False; break
        game["sprays"]=[sp for sp in game["sprays"] if sp.alive]
        game["fires"]=[f for f in game["fires"] if f.alive]

        # Player vs fire (non-extinguished only) — explosion here
        pr=game["player"].rect()
        for f in game["fires"]:
            if not f.extinguished and pr.colliderect(f.rect(game["world_offset"])):
                game["game_over"]=True; game["game_over_reason"]='fire'
                log_action("game_over_fire",f"Score: {game['score']}  Time: {int(game['elapsed_time']//60):02d}:{int(game['elapsed_time']%60):02d}")
                game["explosions"].append(Explosion(game["player"].wx,game["player"].gy))
                sounds.get("explode",None) and sounds["explode"].play()
                if engine_play:
                    if engine_ch: engine_ch.stop(); engine_play=False
                break

        if game["score"]>game["highscore"]:
            game["highscore"]=game["score"]; save_highscore(game["highscore"])
            if not game["new_record"]: game["new_record"]=True; game["new_record_timer"]=5.0; game["new_record_achieved"]=True
        if game["new_record"]:
            game["new_record_timer"]-=dt
            if game["new_record_timer"]<=0: game["new_record"]=False
        update_sounds(game)

        # Challenge
        if ch_session["active"]:
            ch_session["time_left"]-=dt
            ch_session["best_score"]=max(ch_session["best_score"],game["score"])
            if game["score"]>=ch_session["target_score"]:
                ch_result_won=True; ch_result_score=game["score"]; ch_result_task=""
                log_action("challenge_won",f"Score:{game['score']}  Target:{ch_session['target_score']}")
                cd=load_challenge_data(); cd["has_pending_condition"]=False; save_challenge_data(cd)
                ch_session["active"]=False; stop_music(); play_music('background'); mode="challenge_result"
            elif ch_session["time_left"]<=0:
                ch_session["active"]=False; ch_result_won=False; ch_result_score=ch_session["best_score"]
                cd=load_challenge_data(); conds=[c for c in cd.get("conditions",["","",""]) if c.strip()]
                chosen=random.choice(conds) if conds else ""
                ch_result_task=chosen; cd["has_pending_condition"]=bool(chosen); cd["assigned_condition"]=chosen
                log_action("challenge_lost",f"BestScore:{ch_session['best_score']}  Target:{ch_session['target_score']}  AssignedTask:{chosen}")
                save_challenge_data(cd); stop_music(); play_music('background'); mode="challenge_result"

    if game["game_over"] and ch_session["active"]:
        ch_session["retry_overlay"]-=dt
        if ch_session["retry_overlay"]<=0 and ch_session["time_left"]>0:
            engine_play=False; engine_ch=None; siren_trig=False
            hs=game["highscore"]; game=reset_game(hs); mode="playing"
        elif ch_session["time_left"]<=0:
            ch_session["active"]=False; ch_result_won=False; ch_result_score=ch_session["best_score"]
            cd=load_challenge_data(); conds=[c for c in cd.get("conditions",["","",""]) if c.strip()]
            chosen=random.choice(conds) if conds else ""
            ch_result_task=chosen; cd["has_pending_condition"]=bool(chosen); cd["assigned_condition"]=chosen
            save_challenge_data(cd); stop_music(); play_music('background'); mode="challenge_result"

    for e in game["explosions"]: e.update(dt)
    game["explosions"]=[e for e in game["explosions"] if e.alive]
    if mode=="challenge_setup" and cs_step==3:
        for inp in cs_inputs: inp.update(dt)
    if mode in ("pc_setup","pc_enter_pw","pc_change_pw"):
        for v in pc_inputs.values(): v.update(dt)
    if pc_success_timer>0:
        pc_success_timer-=dt
        if pc_success_timer<=0: pc_success=""
    if cond_deny_active:
        cond_deny_timer-=dt
        if cond_deny_timer<=0: cond_deny_active=False

    # ========================= DRAW WORLD =========================
    # Scrolling city background — stops when car stops
    offset=int(game["world_offset"])%bg_city_w
    x0=-offset
    while x0<WIDTH: game_surface.blit(bg_city,(x0,0)); x0+=bg_city_w

    for c in game["clouds"]: c.draw(game_surface)
    game["strip"].draw(game_surface,game["world_offset"])
    for f in game["fires"]: f.draw(game_surface,game["world_offset"])
    for p in game["pickups"]: p.draw(game_surface,game["world_offset"])
    for sp in game["sprays"]: game_surface.blit(sp.img(),sp.rect(game["world_offset"]).topleft)
    if not(game["game_over"] and game["game_over_reason"]=='fire'): game["player"].draw(game_surface)
    for e in game["explosions"]: e.draw(game_surface,game["world_offset"])

    # ========================= HUD =========================
    game_surface.blit(gas_icon,(20,20))
    draw_bar(game_surface,20+gas_icon.get_width()+BAR_MARGIN,44,BAR_W,BAR_H,game["fuel"],t('fuel'))
    game_surface.blit(water_icon,(20,80))
    draw_bar(game_surface,20+water_icon.get_width()+BAR_MARGIN,104,BAR_W,BAR_H,game["water"],t('water'))
    st=score_font.render(str(game["score"]),True,(255,255,255))
    sb=pygame.Surface((st.get_width()+20,st.get_height()+10),pygame.SRCALPHA); sb.fill((0,0,0,180))
    game_surface.blit(sb,(WIDTH-st.get_width()-30,20)); game_surface.blit(st,(WIDTH-st.get_width()-20,25))
    el=game["elapsed_time"]
    tt=timer_font.render(f"{int(el//60):02d}:{int(el%60):02d}",True,(255,255,255))
    tb=pygame.Surface((tt.get_width()+16,tt.get_height()+8),pygame.SRCALPHA); tb.fill((0,0,0,160))
    game_surface.blit(tb,(WIDTH-tt.get_width()-26,80)); game_surface.blit(tt,(WIDTH-tt.get_width()-18,84))
    if ch_session["active"]:
        tl=ch_session["time_left"]; chs=tf('ch_hud',max(0,int(tl//60)),max(0,int(tl%60)))
        ct=timer_font.render(chs,True,(255,220,0))
        cb=pygame.Surface((ct.get_width()+24,ct.get_height()+12),pygame.SRCALPHA); cb.fill((180,0,0,210))
        game_surface.blit(cb,(WIDTH//2-ct.get_width()//2-12,10)); game_surface.blit(ct,(WIDTH//2-ct.get_width()//2,16))
        tgt=font.render(tf('target_hud',ch_session["target_score"]),True,(255,220,0))
        game_surface.blit(tgt,(WIDTH//2-tgt.get_width()//2,52))
    if game.get("new_record"):
        if (pygame.time.get_ticks()//100)%2==0:
            rt=big_font.render(t('new_record'),True,(255,215,0)); game_surface.blit(rt,(WIDTH//2-rt.get_width()//2,HEIGHT//2-80))
    if game["game_over"] and ch_session["active"] and ch_session.get("retry_overlay",0)>0:
        draw_overlay(game_surface,150)
        ro=mid_font.render(tf('ch_retry',max(0,ch_session["time_left"])),True,(255,220,100))
        game_surface.blit(ro,(WIDTH//2-ro.get_width()//2,HEIGHT//2-30))

    # ========================= OVERLAYS =========================
    if mode=="menu":
        game_surface.fill((20,30,60))
        ttl=big_font.render("FIREMAXE",True,(255,100,50))
        ts=pygame.Surface((ttl.get_width()+30,ttl.get_height()+10),pygame.SRCALPHA); ts.fill((0,0,0,120))
        game_surface.blit(ts,(WIDTH//2-ttl.get_width()//2-15,100)); game_surface.blit(ttl,(WIDTH//2-ttl.get_width()//2,105))
        sub=font.render("Firefighter Action Game",True,(200,200,200))
        game_surface.blit(sub,(WIDTH//2-sub.get_width()//2,178))
        b_st=pygame.Rect(WIDTH//2-160,230,320,64); b_ab=pygame.Rect(WIDTH//2-160,315,320,64); b_qt=pygame.Rect(WIDTH//2-160,400,320,64)
        btn(game_surface,b_st,t('start'),b_st.collidepoint(gx,gy))
        btn(game_surface,b_ab,t('about_me'),b_ab.collidepoint(gx,gy))
        btn(game_surface,b_qt,t('quit'),b_qt.collidepoint(gx,gy))
        b_ch=pygame.Rect(30,HEIGHT-90,240,60); chh=b_ch.collidepoint(gx,gy)
        pygame.draw.rect(game_surface,(255,140,0) if chh else (255,80,0),b_ch,border_radius=12)
        pygame.draw.rect(game_surface,(255,220,0),b_ch,3,border_radius=12)
        clt=mid_font.render(t('challenge'),True,(255,255,255))
        game_surface.blit(clt,(b_ch.centerx-clt.get_width()//2,b_ch.centery-clt.get_height()//2))
        cll=small_font.render(" ",True,(255,220,100))
        game_surface.blit(cll,(b_ch.x,b_ch.y-22))


        
        # Parental Control button
        b_pc=pygame.Rect(WIDTH-270,HEIGHT-90,240,60); pch=b_pc.collidepoint(gx,gy)
        pygame.draw.rect(game_surface,(0,120,200) if pch else (0,80,160),b_pc,border_radius=12)
        pygame.draw.rect(game_surface,(100,180,255),b_pc,3,border_radius=12)
        pct=small_font.render(t('parental_ctrl'),True,(255,255,255))
        game_surface.blit(pct,(b_pc.centerx-pct.get_width()//2,b_pc.centery-pct.get_height()//2))
        pcl=small_font.render(" ",True,(150,210,255))
        game_surface.blit(pcl,(b_pc.x,b_pc.y-22))
        ll={"uz":"O'zbek","en":"English","ru":"Русский"}[lang]
        btn(game_surface,lang_btn,ll,lang_btn.collidepoint(gx,gy),bg=(60,60,100),fg=(255,255,255),f=font)
        if cond_deny_active:
            alpha=max(0,int(255*(cond_deny_timer/10.0)))
            cd2=load_challenge_data(); cdt=cd2.get("assigned_condition","")
            ds=pygame.Surface((WIDTH-100,90),pygame.SRCALPHA); ds.fill((180,0,0,alpha))
            game_surface.blit(ds,(50,HEIGHT//2-45))
            d1=mid_font.render(t('cond_denied'),True,(255,255,255))
            d2=font.render(f'"{cdt}"',True,(255,220,100))
            game_surface.blit(d1,(WIDTH//2-d1.get_width()//2,HEIGHT//2-38))
            game_surface.blit(d2,(WIDTH//2-d2.get_width()//2,HEIGHT//2+2))
        if mouse_click:
            if b_st.collidepoint(gx,gy):
                cd2=load_challenge_data()
                if cd2.get("has_pending_condition"): pending_action='start'; mode="condition_check"
                elif intro_not_played: mode="intro_video"
                else: log_action("game_start","Player started a new game"); game=reset_game(); mode="playing"; play_music('game')
            elif b_ab.collidepoint(gx,gy): mode="about"
            elif b_qt.collidepoint(gx,gy): previous_mode=mode; mode='quit_confirm'
            elif b_ch.collidepoint(gx,gy):
                cd2=load_challenge_data()
                if cd2.get("has_pending_condition"): pending_action='challenge'; mode="condition_check"
                else:
                    cs_step=1; cs_minutes=None; cs_target=None
                    for inp in cs_inputs: inp.text=""
                    cs_error=""; mode="challenge_setup"
            elif b_pc.collidepoint(gx,gy):
                log_action("parental_btn_clicked","Parental Control button pressed from main menu")
                for k,v in pc_inputs.items(): v.text=""; v.active=False
                pc_inputs["enter_pw"].active=True
                pc_error=""; pc_success=""; pc_success_timer=0.0; pc_return_to="menu"
                mode="pc_enter_pw"

    elif mode=="about":
        game_surface.fill((10,20,50))
        ttl=big_font.render("FIREMAXE",True,(255,100,50))
        game_surface.blit(ttl,(WIDTH//2-ttl.get_width()//2,40))
        y2=115
        ct2=mid_font.render(t('controls'),True,(255,220,100)); game_surface.blit(ct2,(WIDTH//2-ct2.get_width()//2,y2)); y2+=48
        for k in ('ctrl_fwd','ctrl_rev','ctrl_shoot','ctrl_pause','ctrl_r','ctrl_f11'):
            lt=font.render(t(k),True,(220,220,220)); game_surface.blit(lt,(WIDTH//2-lt.get_width()//2,y2)); y2+=30
        y2+=10
        wt=font.render(t('about_warn'),True,(255,150,100)); game_surface.blit(wt,(WIDTH//2-wt.get_width()//2,y2)); y2+=36
        for k in ('dev','uni','contact'):
            it=small_font.render(t(k),True,(180,180,180)); game_surface.blit(it,(WIDTH//2-it.get_width()//2,y2)); y2+=24
        b_hm=pygame.Rect(WIDTH//2-200,HEIGHT-110,400,55)
        btn(game_surface,b_hm,t('how_made_btn'),b_hm.collidepoint(gx,gy),bg=(40,80,40),fg=(200,255,200))
        bk=font.render(t('press_esc'),True,(150,150,150)); game_surface.blit(bk,(20,HEIGHT-36))
        if mouse_click and b_hm.collidepoint(gx,gy): howmade_scroll=0; howmade_lang=lang; mode="about_howmade"

    elif mode=="about_howmade":
        game_surface.fill((5,10,30))
        htl=mid_font.render(t('how_made_title'),True,(255,180,50))
        game_surface.blit(htl,(WIDTH//2-htl.get_width()//2,12))
        tabs=[('en','English'),('uz',"O'zbek"),('ru','Русский')]
        for i2,(tlc,tln) in enumerate(tabs):
            tr2=pygame.Rect(WIDTH//2-195+i2*135,55,120,34); act=howmade_lang==tlc
            pygame.draw.rect(game_surface,(80,130,200) if act else (40,50,80),tr2,border_radius=8)
            pygame.draw.rect(game_surface,(255,255,255) if act else (100,100,130),tr2,1,border_radius=8)
            tl2=font.render(tln,True,(255,255,255) if act else (160,160,160))
            game_surface.blit(tl2,(tr2.centerx-tl2.get_width()//2,tr2.centery-tl2.get_height()//2))
            if mouse_click and tr2.collidepoint(gx,gy): howmade_lang=tlc; howmade_scroll=0
        cy=100; ch2=HEIGHT-cy-50
        cs2=pygame.Surface((WIDTH-60,ch2)); cs2.fill((10,18,40))
        lines=HOW_MADE.get(howmade_lang,HOW_MADE['en'])
        ms=max(0,len(lines)*HMLINE-ch2+20); howmade_scroll=min(howmade_scroll,ms)
        for i2,line in enumerate(lines):
            ly=i2*HMLINE-howmade_scroll
            if ly<-HMLINE or ly>ch2: continue
            s2=line.strip()
            if s2.startswith("="): col,fnt=(255,200,50),font
            elif s2.startswith("-") and s2.endswith("-") and len(s2)>3: col,fnt=(100,200,255),font
            elif s2.isupper() and len(s2)>2: col,fnt=(255,180,80),font
            elif any(s2.startswith(x) for x in ("Step","Qadam","Шаг","1.","2.","3.","4.","5.","6.","7.","8.","9.")): col,fnt=(150,255,150),small_font
            else: col,fnt=(200,210,230),small_font
            cs2.blit(fnt.render(line,True,col),(8,ly))
        game_surface.blit(cs2,(30,cy))
        sh=small_font.render(t('scroll_hint'),True,(120,120,150))
        game_surface.blit(sh,(WIDTH//2-sh.get_width()//2,HEIGHT-36))

    elif mode=="paused":
        draw_overlay(game_surface,140)
        pt=big_font.render(t('paused'),True,(255,255,255)); game_surface.blit(pt,(WIDTH//2-pt.get_width()//2,130))
        b_res=pygame.Rect(WIDTH//2-160,250,320,64); b_rst=pygame.Rect(WIDTH//2-160,335,320,64); b_ext=pygame.Rect(WIDTH//2-160,420,320,64)
        btn(game_surface,b_res,t('resume'),b_res.collidepoint(gx,gy))
        btn(game_surface,b_rst,t('restart'),b_rst.collidepoint(gx,gy))
        btn(game_surface,b_ext,t('exit'),b_ext.collidepoint(gx,gy))
        if mouse_click:
            if b_res.collidepoint(gx,gy): mode="playing"; unpause_music()
            elif b_rst.collidepoint(gx,gy):
                engine_play=False; engine_ch=None; siren_trig=False; ch_session["active"]=False
                game=reset_game(game["highscore"]); mode="playing"; play_music('game')
            elif b_ext.collidepoint(gx,gy):
                engine_play=False; engine_ch=None; siren_trig=False; ch_session["active"]=False
                mode="menu"; stop_music(); play_music('background')

    elif mode=="quit_confirm":
        draw_overlay(game_surface,190)
        dw,dh=600,380; dx=(WIDTH-dw)//2; dy=(HEIGHT-dh)//2
        pygame.draw.rect(game_surface,(50,50,50),(dx,dy,dw,dh),border_radius=20)
        pygame.draw.rect(game_surface,(200,200,200),(dx+2,dy+2,dw-4,dh-4),border_radius=18)
        game_surface.blit(sticker_img,sticker_img.get_rect(center=(dx+dw//2,dy+100)))
        qt=mid_font.render(t('quit_title'),True,(0,0,0)); game_surface.blit(qt,(dx+dw//2-qt.get_width()//2,dy+200))
        b_qy=pygame.Rect(dx+dw//4-90,dy+295,170,50); b_qn=pygame.Rect(dx+3*dw//4-90,dy+295,190,50)
        btn(game_surface,b_qy,t('quit_yes'),b_qy.collidepoint(gx,gy),bg=(220,80,80),fg=(255,255,255),f=font)
        btn(game_surface,b_qn,t('quit_no'),b_qn.collidepoint(gx,gy),f=font)
        if mouse_click:
            if b_qy.collidepoint(gx,gy): pygame.quit(); sys.exit()
            elif b_qn.collidepoint(gx,gy): mode=previous_mode or "menu"; previous_mode=None

    elif mode=="playing" and game["game_over"] and not ch_session["active"]:
        if not game["zoom_active"]:
            draw_overlay(game_surface,130)
            go=big_font.render(t('game_over'),True,(255,80,80))
            sc2=score_font.render(tf('final_score',game['score']),True,(255,255,255))
            hs2=(font.render(tf('new_rec_achieved',game['prev_highscore']),True,(255,215,0))
                 if game["new_record_achieved"] else font.render(tf('high_score_disp',game['highscore']),True,(255,255,255)))
            pr=font.render(t('press_r'),True,(180,180,180))
            game_surface.blit(go,(WIDTH//2-go.get_width()//2,HEIGHT//2-110))
            game_surface.blit(sc2,(WIDTH//2-sc2.get_width()//2,HEIGHT//2-45))
            game_surface.blit(hs2,(WIDTH//2-hs2.get_width()//2,HEIGHT//2+5))
            game_surface.blit(pr,(WIDTH//2-pr.get_width()//2,HEIGHT//2+60))

    elif mode=="challenge_setup":
        game_surface.fill((15,20,50))
        ttl=mid_font.render(t('ch_title'),True,(255,200,50)); game_surface.blit(ttl,(WIDTH//2-ttl.get_width()//2,40))
        st2=font.render(t(f'ch_step{cs_step}'),True,(180,180,255)); game_surface.blit(st2,(WIDTH//2-st2.get_width()//2,90))
        for i2 in range(3):
            pygame.draw.circle(game_surface,(255,200,50) if i2+1==cs_step else (80,80,120),(WIDTH//2-30+i2*30,125),9)

        if cs_step==1:
            q=mid_font.render(t('q_minutes'),True,(255,255,200)); game_surface.blit(q,(WIDTH//2-q.get_width()//2,160))
            opts=[5,10,15,20,25,30]; bw2=180; bh2=70; gap2=20; cols=3
            tw2=cols*bw2+(cols-1)*gap2; sx2=WIDTH//2-tw2//2
            for i2,opt in enumerate(opts):
                r2=i2//cols; c2=i2%cols; br=pygame.Rect(sx2+c2*(bw2+gap2),230+r2*(bh2+gap2),bw2,bh2)
                isl=cs_minutes==opt
                pygame.draw.rect(game_surface,(255,140,0) if isl else (50,60,100),br,border_radius=12)
                pygame.draw.rect(game_surface,(200,200,200) if isl else (100,100,150),br,2,border_radius=12)
                ot=mid_font.render(f"{opt} min",True,(255,255,255)); game_surface.blit(ot,(br.centerx-ot.get_width()//2,br.centery-ot.get_height()//2))
                if mouse_click and br.collidepoint(gx,gy): cs_minutes=opt
            b_nx=pygame.Rect(WIDTH//2-100,HEIGHT-110,200,55); can=cs_minutes is not None
            btn(game_surface,b_nx,t('next'),b_nx.collidepoint(gx,gy) and can,bg=(40,130,40) if can else (60,60,60),fg=(255,255,255))
            if not can:
                ht=small_font.render(" ",True,(180,100,100)); game_surface.blit(ht,(WIDTH//2-ht.get_width()//2,HEIGHT-148))
            if mouse_click and b_nx.collidepoint(gx,gy) and can: cs_step=2

        elif cs_step==2:
            q=mid_font.render(t('q_target'),True,(255,255,200)); game_surface.blit(q,(WIDTH//2-q.get_width()//2,155))
            opts=[50,100,150,200,300,400,500,1000]; bw2=155; bh2=60; gap2=16; cols=4
            tw2=cols*bw2+(cols-1)*gap2; sx2=WIDTH//2-tw2//2
            for i2,opt in enumerate(opts):
                r2=i2//cols; c2=i2%cols; br=pygame.Rect(sx2+c2*(bw2+gap2),225+r2*(bh2+gap2),bw2,bh2)
                isl=cs_target==opt
                pygame.draw.rect(game_surface,(0,180,255) if isl else (50,60,100),br,border_radius=10)
                pygame.draw.rect(game_surface,(200,200,200) if isl else (100,100,150),br,2,border_radius=10)
                ot=mid_font.render(str(opt),True,(255,255,255)); game_surface.blit(ot,(br.centerx-ot.get_width()//2,br.centery-ot.get_height()//2))
                if mouse_click and br.collidepoint(gx,gy): cs_target=opt
            b_bk=pygame.Rect(WIDTH//2-230,HEIGHT-110,200,55); b_nx=pygame.Rect(WIDTH//2+30,HEIGHT-110,200,55); can=cs_target is not None
            btn(game_surface,b_bk,t('back'),b_bk.collidepoint(gx,gy),bg=(80,80,120),fg=(255,255,255))
            btn(game_surface,b_nx,t('next'),b_nx.collidepoint(gx,gy) and can,bg=(40,130,40) if can else (60,60,60),fg=(255,255,255))
            if mouse_click:
                if b_bk.collidepoint(gx,gy): cs_step=1
                elif b_nx.collidepoint(gx,gy) and can: cs_step=3

        elif cs_step==3:
            q=font.render(t('q_cond'),True,(255,220,150)); game_surface.blit(q,(WIDTH//2-q.get_width()//2,155))
            note=small_font.render("(Shown if you fail the challenge)",True,(150,150,200)); game_surface.blit(note,(WIDTH//2-note.get_width()//2,185))
            for i2,inp in enumerate(cs_inputs):
                lb=font.render(tf('cond_ph',i2+1),True,(200,200,255)); game_surface.blit(lb,(100,inp.rect.y-26)); inp.draw(game_surface)
            if cs_error:
                et=font.render(cs_error,True,(255,100,100)); game_surface.blit(et,(WIDTH//2-et.get_width()//2,548))
            sm=small_font.render(f"{cs_minutes} min  |  Target: {cs_target} pts",True,(180,220,180))
            game_surface.blit(sm,(WIDTH//2-sm.get_width()//2,582))
            b_bk=pygame.Rect(WIDTH//2-270,HEIGHT-100,200,55); b_go=pygame.Rect(WIDTH//2+70,HEIGHT-100,200,55)
            btn(game_surface,b_bk,t('back'),b_bk.collidepoint(gx,gy),bg=(80,80,120),fg=(255,255,255))
            btn(game_surface,b_go,t('start_ch'),b_go.collidepoint(gx,gy),bg=(200,80,0),fg=(255,255,255),f=font)
            if mouse_click:
                if b_bk.collidepoint(gx,gy): cs_step=2; cs_error=""
                elif b_go.collidepoint(gx,gy):
                    conds=[inp.text.strip() for inp in cs_inputs]
                    if not all(conds): cs_error=t('all_fill')
                    else:
                        cs_error=""
                        cd2={"has_pending_condition":False,"assigned_condition":"","conditions":conds,"minutes":cs_minutes,"target_score":cs_target}
                        save_challenge_data(cd2)
                        log_action("challenge_start",f"Minutes:{cs_minutes}  Target:{cs_target}  Tasks:[{' | '.join(conds)}]")
                        ch_session["active"]=True; ch_session["time_left"]=cs_minutes*60.0
                        ch_session["target_score"]=cs_target; ch_session["best_score"]=0; ch_session["retry_overlay"]=0.0
                        engine_play=False; engine_ch=None; siren_trig=False
                        game=reset_game(); mode="playing"; play_music('game')

    elif mode=="challenge_result":
        game_surface.fill((10,10,30)); draw_overlay(game_surface,50)
        if ch_result_won:
            ttl=big_font.render(t('ch_win'),True,(255,220,50)); game_surface.blit(ttl,(WIDTH//2-ttl.get_width()//2,140))
            sub=mid_font.render(tf('ch_win_sub',ch_result_score),True,(255,255,255)); game_surface.blit(sub,(WIDTH//2-sub.get_width()//2,220))
            stars=big_font.render("★  ★  ★",True,(255,220,0)); game_surface.blit(stars,(WIDTH//2-stars.get_width()//2,280))
        else:
            ttl=big_font.render(t('ch_lose'),True,(255,80,80)); game_surface.blit(ttl,(WIDTH//2-ttl.get_width()//2,120))
            sub=font.render(tf('ch_lose_sub',ch_result_score,ch_session.get("target_score",0)),True,(220,220,220))
            game_surface.blit(sub,(WIDTH//2-sub.get_width()//2,200))
            if ch_result_task:
                tsk_l=mid_font.render(t('your_task'),True,(255,220,100)); game_surface.blit(tsk_l,(WIDTH//2-tsk_l.get_width()//2,250))
                tsk_t=font.render(f'"{ch_result_task}"',True,(255,180,80))
                if tsk_t.get_width()>WIDTH-80: tsk_t=small_font.render(f'"{ch_result_task}"',True,(255,180,80))
                game_surface.blit(tsk_t,(WIDTH//2-tsk_t.get_width()//2,295))
        b_mm=pygame.Rect(WIDTH//2-130,HEIGHT-130,260,60)
        btn(game_surface,b_mm,t('main_menu'),b_mm.collidepoint(gx,gy),bg=(60,80,140),fg=(255,255,255))
        if mouse_click and b_mm.collidepoint(gx,gy): mode="menu"

    elif mode=="condition_check":
        game_surface.fill((10,10,30)); draw_overlay(game_surface,50)
        cd2=load_challenge_data(); cdt=cd2.get("assigned_condition","")
        ttl=big_font.render(t('cond_check_title'),True,(255,220,100)); game_surface.blit(ttl,(WIDTH//2-ttl.get_width()//2,130))
        tl=mid_font.render(t('cond_task'),True,(200,200,200)); game_surface.blit(tl,(WIDTH//2-tl.get_width()//2,220))
        ct=mid_font.render(f'"{cdt}"',True,(255,180,80))
        if ct.get_width()>WIDTH-100: ct=font.render(f'"{cdt}"',True,(255,180,80))
        game_surface.blit(ct,(WIDTH//2-ct.get_width()//2,265))
        b_yes=pygame.Rect(WIDTH//2-250,HEIGHT-220,220,65); b_no=pygame.Rect(WIDTH//2+30,HEIGHT-220,220,65)
        btn(game_surface,b_yes,t('yes'),b_yes.collidepoint(gx,gy),bg=(30,140,30),fg=(255,255,255))
        btn(game_surface,b_no,t('no'),b_no.collidepoint(gx,gy),bg=(140,30,30),fg=(255,255,255))
        bk=font.render(t('press_esc'),True,(120,120,150)); game_surface.blit(bk,(20,HEIGHT-36))
        if mouse_click:
            if b_yes.collidepoint(gx,gy):
                cd2["has_pending_condition"]=False; cd2["assigned_condition"]=""; save_challenge_data(cd2)
                if pending_action=='challenge':
                    cs_step=1; cs_minutes=None; cs_target=None
                    for inp in cs_inputs: inp.text=""
                    cs_error=""; mode="challenge_setup"
                else:
                    if intro_not_played: mode="intro_video"
                    else: game=reset_game(); mode="playing"; play_music('game')
                pending_action=None
            elif b_no.collidepoint(gx,gy):
                mode="menu"; pending_action=None; cond_deny_active=True; cond_deny_timer=10.0

    # ========================= PARENTAL CONTROL SCREENS =========================
    def pc_bg(title_key):
        game_surface.fill((10,18,45))
        draw_overlay(game_surface,30)
        ttl=big_font.render(t(title_key),True,(100,180,255))
        game_surface.blit(ttl,(WIDTH//2-ttl.get_width()//2,30))
        pygame.draw.line(game_surface,(80,140,220),(60,95),(WIDTH-60,95),2)

    def pc_draw_error_success():
        if pc_error:
            et=font.render(pc_error,True,(255,80,80)); game_surface.blit(et,(WIDTH//2-et.get_width()//2,HEIGHT-90))
        if pc_success:
            st2=font.render(pc_success,True,(80,220,80)); game_surface.blit(st2,(WIDTH//2-st2.get_width()//2,HEIGHT-90))

    def pc_label(text,y,col=(200,220,255)):
        lt=font.render(text,True,col); game_surface.blit(lt,(WIDTH//2-250,y))

    if mode=="pc_setup":
        pc_bg('pc_setup_title')
        pc_label(t('pc_game_pw'),210,(255,220,120))
        pc_inputs["setup_game_pw1"].draw(game_surface)
        pc_inputs["setup_game_pw2"].rect.y=340; pc_inputs["setup_game_pw2"].draw(game_surface)
        pc_label(t('pc_folder_pw'),400,(255,220,120))
        pc_inputs["setup_folder_pw1"].rect.y=440; pc_inputs["setup_folder_pw1"].draw(game_surface)
        pc_inputs["setup_folder_pw2"].rect.y=510; pc_inputs["setup_folder_pw2"].draw(game_surface)
        b_sv=pygame.Rect(WIDTH//2-110,590,220,55)
        btn(game_surface,b_sv,"Save & Continue",b_sv.collidepoint(gx,gy),bg=(30,130,50),fg=(255,255,255))
        pc_draw_error_success()
        if mouse_click and b_sv.collidepoint(gx,gy):
            gp1=pc_inputs["setup_game_pw1"].text; gp2=pc_inputs["setup_game_pw2"].text
            fp1=pc_inputs["setup_folder_pw1"].text; fp2=pc_inputs["setup_folder_pw2"].text
            if len(gp1)<4 or len(fp1)<4: pc_error=t('pc_too_short')
            elif gp1!=gp2: pc_error=t('pc_mismatch')
            elif fp1!=fp2: pc_error=t('pc_mismatch')
            else:
                set_passwords(gp1,fp1)
                log_action("parental_setup","Parental passwords set for the first time")
                pc_error=""; mode="menu"

    elif mode=="pc_enter_pw":
        pc_bg('pc_enter_pw')
        hint=font.render(t('pc_enter_pw'),True,(200,220,255))
        game_surface.blit(hint,(WIDTH//2-hint.get_width()//2,250))
        pc_inputs["enter_pw"].rect.y=295; pc_inputs["enter_pw"].draw(game_surface)
        b_ok=pygame.Rect(WIDTH//2-100,380,200,55); b_bk=pygame.Rect(WIDTH//2-100,450,200,50)
        btn(game_surface,b_ok,"OK",b_ok.collidepoint(gx,gy),bg=(30,100,200),fg=(255,255,255))
        btn(game_surface,b_bk,t('back'),b_bk.collidepoint(gx,gy),bg=(80,80,120),fg=(255,255,255))
        pc_draw_error_success()
        if mouse_click:
            if b_ok.collidepoint(gx,gy):
                pw=pc_inputs["enter_pw"].text
                if check_game_pw(pw):
                    log_action("parental_access","Parent accessed Parental Control panel")
                    pc_inputs["enter_pw"].text=""; pc_error=""; pc_reveal_folder_pw=False
                    mode="pc_panel"
                else:
                    log_action("parental_wrong_pw","Wrong parental password attempted")
                    pc_error=t('pc_wrong_pw'); pc_inputs["enter_pw"].text=""
            elif b_bk.collidepoint(gx,gy): mode=pc_return_to; pc_inputs["enter_pw"].text=""

    elif mode=="pc_panel":
        pc_bg('pc_panel_title')
        # Show folder password (optional reveal)
        cfg=load_parental_config()
        pw_display="●●●●●●●●" if not pc_reveal_folder_pw else pc_inputs.get("_fp_plain","?")
        # Retrieve plain folder pw for display — we store hashed, so show instructions instead
        fp_note=font.render(t('pc_folder_pw_note'),True,(180,200,255))
        game_surface.blit(fp_note,(WIDTH//2-fp_note.get_width()//2,115))
        # Buttons
        b_log=pygame.Rect(WIDTH//2-200,200,400,65)
        b_chg=pygame.Rect(WIDTH//2-200,290,400,65)
        b_bk=pygame.Rect(WIDTH//2-130,500,260,55)
        btn(game_surface,b_log,t('pc_view_logs'),b_log.collidepoint(gx,gy),bg=(30,80,160),fg=(255,255,255))
        btn(game_surface,b_chg,t('pc_change_pw'),b_chg.collidepoint(gx,gy),bg=(100,60,160),fg=(255,255,255))
        btn(game_surface,b_bk,t('back'),b_bk.collidepoint(gx,gy),bg=(60,60,100),fg=(255,255,255))
        # Log summary stats
        logs=load_all_logs()
        total_days=len(logs)
        total_actions=sum(len(e) for _,e in logs)
        total_fails=sum(1 for _,e in logs for ev2 in e if "game_over" in ev2.get("action",""))
        stat1=font.render(f"Days logged: {total_days}   Total actions: {total_actions}   Game over / fails: {total_fails}",True,(180,220,180))
        game_surface.blit(stat1,(WIDTH//2-stat1.get_width()//2,380))
        note2=small_font.render(f"Logs saved in:  save_data/YYYY-MM-DD/activity.json",True,(120,140,180))
        game_surface.blit(note2,(WIDTH//2-note2.get_width()//2,415))
        if mouse_click:
            if b_log.collidepoint(gx,gy):
                pc_log_data=load_all_logs(); pc_log_scroll=0; mode="pc_logs"
            elif b_chg.collidepoint(gx,gy):
                for k in ("chg_game_pw1","chg_game_pw2","chg_folder_pw1","chg_folder_pw2"):
                    pc_inputs[k].text=""; pc_inputs[k].active=False
                pc_inputs["chg_game_pw1"].active=True; pc_error=""; mode="pc_change_pw"
            elif b_bk.collidepoint(gx,gy): mode=pc_return_to

    elif mode=="pc_logs":
        game_surface.fill((8,14,35))
        draw_overlay(game_surface,30)
        ttl2=mid_font.render(t('pc_log_title'),True,(100,180,255))
        game_surface.blit(ttl2,(WIDTH//2-ttl2.get_width()//2,12))
        pygame.draw.line(game_surface,(60,100,180),(30,48),(WIDTH-30,48),1)
        # Scroll
        if ev.type==pygame.MOUSEWHEEL if False else False: pass  # handled in event loop
        LOG_Y_START=58; LOG_LINE=22; vis_h=HEIGHT-LOG_Y_START-50
        # Build flat line list
        lines2=[]
        if not pc_log_data:
            lines2.append(("",t('pc_no_logs'),(160,160,160)))
        for date_str,entries in pc_log_data:
            lines2.append(("date",f"━━━  {date_str}  ━━━",(255,200,80)))
            for ent in entries:
                act=ent.get("action",""); det=ent.get("detail",""); tm=ent.get("time","")
                col=(255,120,120) if "game_over" in act or "fail" in act.lower() else \
                    (120,220,120) if "won" in act or "start" in act else \
                    (200,200,255) if "challenge" in act else \
                    (180,200,220)
                main_line=f"  {tm}  [{act}]"
                lines2.append(("entry",main_line,col))
                if det:
                    lines2.append(("detail",f"       {det}",(150,170,190)))
        max_scroll=max(0,len(lines2)*LOG_LINE-vis_h)
        pc_log_scroll=max(0,min(pc_log_scroll,max_scroll))
        clip_surf=pygame.Surface((WIDTH-60,vis_h)); clip_surf.fill((8,14,35))
        for i2,(ltype,ltext,lcol) in enumerate(lines2):
            y2=i2*LOG_LINE-pc_log_scroll
            if y2<-LOG_LINE or y2>vis_h: continue
            f2=font if ltype=="date" else small_font
            clip_surf.blit(f2.render(ltext,True,lcol),(0,y2))
        game_surface.blit(clip_surf,(30,LOG_Y_START))
        sh2=small_font.render(t('scroll_hint'),True,(100,100,140))
        game_surface.blit(sh2,(WIDTH//2-sh2.get_width()//2,HEIGHT-34))

    elif mode=="pc_change_pw":
        pc_bg('pc_change_pw')
        pc_label(t('pc_game_pw'),190,(255,220,120))
        pc_inputs["chg_game_pw1"].rect.y=225; pc_inputs["chg_game_pw1"].draw(game_surface)
        pc_inputs["chg_game_pw2"].rect.y=290; pc_inputs["chg_game_pw2"].draw(game_surface)
        pc_label(t('pc_folder_pw'),360,(255,220,120))
        pc_inputs["chg_folder_pw1"].rect.y=395; pc_inputs["chg_folder_pw1"].draw(game_surface)
        pc_inputs["chg_folder_pw2"].rect.y=460; pc_inputs["chg_folder_pw2"].draw(game_surface)
        b_sv2=pygame.Rect(WIDTH//2-200,545,200,55); b_bk2=pygame.Rect(WIDTH//2+10,545,200,55)
        btn(game_surface,b_sv2,"Save",b_sv2.collidepoint(gx,gy),bg=(30,130,50),fg=(255,255,255))
        btn(game_surface,b_bk2,t('back'),b_bk2.collidepoint(gx,gy),bg=(80,80,120),fg=(255,255,255))
        pc_draw_error_success()
        if mouse_click:
            if b_sv2.collidepoint(gx,gy):
                gp1=pc_inputs["chg_game_pw1"].text; gp2=pc_inputs["chg_game_pw2"].text
                fp1=pc_inputs["chg_folder_pw1"].text; fp2=pc_inputs["chg_folder_pw2"].text
                if len(gp1)<4 or len(fp1)<4: pc_error=t('pc_too_short')
                elif gp1!=gp2: pc_error=t('pc_mismatch')
                elif fp1!=fp2: pc_error=t('pc_mismatch')
                else:
                    set_passwords(gp1,fp1)
                    log_action("parental_pw_changed","Parental passwords changed")
                    pc_success=t('pc_saved'); pc_success_timer=3.0; pc_error=""
                    for k in ("chg_game_pw1","chg_game_pw2","chg_folder_pw1","chg_folder_pw2"):
                        pc_inputs[k].text=""
            elif b_bk2.collidepoint(gx,gy): pc_error=""; mode="pc_panel"

    # ========================= INTRO VIDEO =========================
    if mode=="intro_video":
        play_video(os.path.join(BASE_DIR,"assets","intro","intro.mp4"))
        intro_not_played=False; reinit_mixer()
        engine_play=False; engine_ch=None; siren_trig=False
        log_action("game_start","Player started game (after intro video)")
        game=reset_game(); mode="playing"; play_music('game'); continue

    # ========================= ZOOM (fuel game over) =========================
    if mode=="playing" and game["game_over"] and game["zoom_active"]:
        ez=pygame.time.get_ticks()/1000.0-game["zoom_start_time"]
        if ez>=1.5: game["zoom_active"]=False
        else:
            zoom=1+(ez/1.5); sw=int(WIDTH/zoom); sh=int(HEIGHT/zoom)
            sx3=int(CAR_SCREEN_X-sw//2); sy3=int(game["player"].gy-sh//2)
            sr=pygame.Rect(sx3,sy3,sw,sh); sr.clamp_ip(game_surface.get_rect())
            if sr.width>0 and sr.height>0:
                screen.blit(pygame.transform.smoothscale(game_surface.subsurface(sr),window_size),(0,0))
                pygame.display.flip(); continue

    # Normal scale
    screen.blit(pygame.transform.smoothscale(game_surface,window_size),(0,0))
    pygame.display.flip()
