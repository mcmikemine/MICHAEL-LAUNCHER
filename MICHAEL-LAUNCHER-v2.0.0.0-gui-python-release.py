# ====================================================================
# MICHAEL LAUNCHER / МАЙКЛ ЛАУНЧЕР — Version 2.0.0.0 (Terminal CSS Style)
# Copyright (C) 2026 mcmikemine <michael-korotkiy-font@hotmail.com>
# Licensed under AGPL-3.0
# ====================================================================

import os
import sys
import subprocess
import platform
import json
import threading
import urllib.parse
import webbrowser
import ctypes
import shutil
import time
import zipfile
import socket
import random
import math

SYSTEM = platform.system()

# --- ЗАЩИТА ОТ ЗАПУСКА .EXE ВМЕСТО ИГРЫ ---
if len(sys.argv) > 2 and sys.argv[1] == "--run-game":
    import runpy
    runpy.run_path(sys.argv[2])
    sys.exit()

# --- ПРИНУДИТЕЛЬНО СКРЫВАЕМ КОНСОЛЬ ЛАУНЧЕРА ---
if SYSTEM == "Windows":
    try:
        whnd = ctypes.windll.kernel32.GetConsoleWindow()
        if whnd != 0:
            ctypes.windll.user32.ShowWindow(whnd, 0)
    except Exception:
        pass

# ==================== АВТОУСТАНОВКА БИБЛИОТЕК ====================
def ensure_dependencies():
    missing = []
    for lib in ["requests", "minecraft-launcher-lib", "customtkinter", "mcauth3", "ursina", "Pillow", "ffpyplayer", "opencv-python", "chess"]:
        try:
            if lib == "opencv-python": __import__("cv2")
            elif lib == "Pillow": __import__("PIL")
            elif lib == "ffpyplayer": __import__("ffpyplayer")
            elif lib == "chess": __import__("chess")
            else: __import__(lib.replace("-", "_"))
        except ImportError:
            missing.append(lib)
    
    if not missing: return

    if SYSTEM == "Windows":
        try:
            whnd = ctypes.windll.kernel32.GetConsoleWindow()
            if whnd != 0: ctypes.windll.user32.ShowWindow(whnd, 1)
        except: pass

    print(f"[Setup] Установка библиотек: {', '.join(missing)}... (Подождите)")
    
    if getattr(sys, 'frozen', False):
        python_exe = shutil.which("python") or shutil.which("python3") or shutil.which("py")
        pip_base = [python_exe, "-m", "pip"] if python_exe else ["pip"]
    else:
        pip_base = [sys.executable, "-m", "pip"]

    try:
        # Скрываем консоль при установке
        flags = subprocess.CREATE_NO_WINDOW if SYSTEM == "Windows" else 0
        subprocess.run(pip_base + ["install", "--upgrade"] + missing, check=True, creationflags=flags)
    except Exception as e:
        print(f"[ERROR] Ошибка установки: {e}")
        input("Нажмите Enter, чтобы выйти...")
        sys.exit(1)
        
    if SYSTEM == "Windows":
        try:
            whnd = ctypes.windll.kernel32.GetConsoleWindow()
            if whnd != 0: ctypes.windll.user32.ShowWindow(whnd, 0)
        except: pass

ensure_dependencies()

# ==================== ИМПОРТЫ ====================
try:
    import customtkinter as ctk
    from tkinter import simpledialog, messagebox, filedialog
    import requests
    import minecraft_launcher_lib
    import mcauth3
    from PIL import Image, ImageTk, ImageDraw
    import cv2
    import chess
except ImportError as e:
    print(f"[ERROR] Ошибка импорта: {e}")
    sys.exit(1)

try:
    from ffpyplayer.player import MediaPlayer
    HAS_AUDIO = True
except ImportError:
    HAS_AUDIO = False

try:
    from minecraft_launcher_lib import neoforge as neoforge_lib
except ImportError:
    neoforge_lib = None

# ==================== ЛОКАЛИЗАЦИЯ ====================
STRINGS = {
    "ru": {
        "title": "МАЙКЛ ЛАУНЧЕР v2.0.0.0",
        "tab_main": "ГЛАВНАЯ", "tab_settings": "НАСТРОЙКИ", "tab_log": "ЛОГИ",
        "game_label": "ВЫБЕРИТЕ ИГРУ:",
        "play_btn": "ИГРАТЬ", "login_btn": "ВОЙТИ ЧЕРЕЗ MICROSOFT",
        "logged_as": "АККАУНТ: {}", "offline_mode": "РЕЖИМ: ОФЛАЙН (ПИРАТКА)",
        "nick_placeholder": "НИКНЕЙМ", "version_label": "ВЕРСИЯ MINECRAFT:",
        "loader_label": "МОД-ЛОАДЕР:", "ram_label": "ВЫДЕЛЕННАЯ ПАМЯТЬ (RAM):",
        "lang_label": "ЯЗЫК / LANGUAGE:", "warn_vpn_title": "ВНИМАНИЕ!",
        "warn_vpn_text": "Forge/NeoForge требуют системный VPN для загрузки!",
        "status_ready": "ГОТОВ К ЗАПУСКУ", "status_auth": "АВТОРИЗАЦИЯ MICROSOFT...",
        "status_downloading": "СКАЧИВАНИЕ ФАЙЛОВ...", "status_launching": "ЗАПУСК...",
        "backup_btn": "СДЕЛАТЬ БЭКАП (МИРЫ/МОДЫ)", "restore_btn": "ВОССТАНОВИТЬ БЭКАП"
    },
    "en": {
        "title": "MICHAEL LAUNCHER v2.0.0.0",
        "tab_main": "MAIN", "tab_settings": "SETTINGS", "tab_log": "LOGS",
        "game_label": "SELECT GAME:",
        "play_btn": "PLAY", "login_btn": "LOGIN WITH MICROSOFT",
        "logged_as": "ACCOUNT: {}", "offline_mode": "MODE: OFFLINE (CRACKED)",
        "nick_placeholder": "NICKNAME", "version_label": "MINECRAFT VERSION:",
        "loader_label": "MOD LOADER:", "ram_label": "ALLOCATED RAM:",
        "lang_label": "LANGUAGE / ЯЗЫК:", "warn_vpn_title": "WARNING!",
        "warn_vpn_text": "Forge/NeoForge require a system VPN to download!",
        "status_ready": "READY", "status_auth": "MICROSOFT AUTH...",
        "status_downloading": "DOWNLOADING FILES...", "status_launching": "LAUNCHING...",
        "backup_btn": "BACKUP (WORLDS/MODS)", "restore_btn": "RESTORE BACKUP"
    }
}
CURRENT_LANG = "ru"

# ==================== ПУТИ ====================
def get_user_data_dir():
    if SYSTEM == "Windows": return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), ".michael_launcher")
    elif SYSTEM == "Darwin": return os.path.join(os.path.expanduser("~/Library/Application Support"), ".michael_launcher")
    else: return os.path.join(os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")), ".michael_launcher")

BASE_DIR = get_user_data_dir()
GAME_DIR = os.path.join(BASE_DIR, "minecraft")
AUTH_CACHE = os.path.join(BASE_DIR, "auth_cache.json")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
FONT_FILE = os.path.join(BASE_DIR, "minecraft.ttf")
os.makedirs(GAME_DIR, exist_ok=True)

# ==================== СПИСОК ВЕРСИЙ (26.x + ВСЕ РЕЛИЗЫ) ====================
FALLBACK_VERSIONS = [
    "26.4", "26.3", "26.2", "26.1.2", "26.1.1", "26.1",
    "1.21.11", "1.21.10", "1.21.9", "1.21.8", "1.21.7", "1.21.6", "1.21.5", "1.21.4", "1.21.3", "1.21.2", "1.21.1", "1.21",
    "1.20.6", "1.20.5", "1.20.4", "1.20.3", "1.20.2", "1.20.1", "1.20",
    "1.19.4", "1.19.3", "1.19.2", "1.19.1", "1.19",
    "1.18.2", "1.18.1", "1.18",
    "1.17.1", "1.17",
    "1.16.5", "1.16.4", "1.16.3", "1.16.2", "1.16.1", "1.16",
    "1.15.2", "1.15.1", "1.15",
    "1.14.4", "1.14.3", "1.14.2", "1.14.1", "1.14",
    "1.13.2", "1.13.1", "1.13",
    "1.12.2", "1.12.1", "1.12",
    "1.11.2", "1.11.1", "1.11",
    "1.10.2", "1.10.1", "1.10",
    "1.9.4", "1.9.3", "1.9.2", "1.9.1", "1.9",
    "1.8.9", "1.8.8", "1.8.7", "1.8.6", "1.8.5", "1.8.4", "1.8.3", "1.8.2", "1.8.1", "1.8",
    "1.7.10", "1.7.9", "1.7.8", "1.7.7", "1.7.6", "1.7.5", "1.7.4", "1.7.2",
    "1.6.4", "1.6.2", "1.6.1",
    "1.5.2", "1.5.1",
    "1.4.7", "1.4.6", "1.4.5", "1.4.4", "1.4.2",
    "1.3.2", "1.3.1",
    "1.2.5", "1.2.4", "1.2.3", "1.2.2", "1.2.1",
    "1.1", "1.0"
]

# ==================== СКАЧИВАНИЕ И УСТАНОВКА ШРИФТА ====================
def setup_minecraft_font():
    font_url = "https://mcmikemine.github.io/minecraft.ttf"
    if not os.path.exists(FONT_FILE):
        try:
            r = requests.get(font_url, timeout=10)
            if r.status_code == 200:
                with open(FONT_FILE, "wb") as f: f.write(r.content)
        except Exception: pass

    if os.path.exists(FONT_FILE) and SYSTEM == "Windows":
        try:
            ctypes.windll.gdi32.AddFontResourceW(FONT_FILE)
            return "Minecraft"
        except Exception: pass
    return "Segoe UI"

FONT_FAMILY = setup_minecraft_font()

# ==================== НАСТРОЙКИ ====================
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f: return json.load(f)
        except Exception: pass
    return {}

def save_settings(nickname):
    data = load_settings()
    data["nickname"] = nickname
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception: pass

# ==================== ЗЕРКАЛА ====================
MIRRORS = [{
    "replacements": {
        "launchermeta.mojang.com": "bmclapi2.bangbang93.com", "piston-meta.mojang.com": "bmclapi2.bangbang93.com",
        "launcher.mojang.com": "bmclapi2.bangbang93.com", "resources.download.minecraft.net": "bmclapi2.bangbang93.com",
        "libraries.minecraft.net": "bmclapi2.bangbang93.com",
    },
    "special": {
        "resources.download.minecraft.net": lambda path: f"/assets/{path.split('/')[-1]}" if path.count('/') >= 2 else None,
        "libraries.minecraft.net": lambda path: f"/maven{path}",
    },
}]

def apply_mirror_patch():
    _original_get = requests.get
    def patched_get(url, *args, **kwargs):
        parsed = urllib.parse.urlparse(url)
        for m in MIRRORS:
            if parsed.netloc in m["replacements"]:
                new_host = m["replacements"][parsed.netloc]
                new_path = parsed.path
                if parsed.netloc in m.get("special", {}):
                    sp = m["special"][parsed.netloc](parsed.path)
                    if sp: new_path = sp
                new_url = f"https://{new_host}{new_path}"
                try: return _original_get(new_url, *args, **kwargs)
                except Exception: pass
        return _original_get(url, *args, **kwargs)
    requests.get = patched_get

apply_mirror_patch()

# ==================== ВИДЕО-ЗАСТАВКА ====================
def play_intro_video():
    video_url = "https://mcmikemine.github.io/intro.mp4"
    local_video = os.path.join(BASE_DIR, "intro.mp4")
    
    try:
        splash = ctk.CTkToplevel()
        splash.title("Загрузка...")
        splash.geometry("800x450")
        splash.overrideredirect(True)
        splash.configure(fg_color="#f7f9fa")
        
        sw, sh = splash.winfo_screenwidth(), splash.winfo_screenheight()
        splash.geometry(f"800x450+{(sw // 2) - 400}+{(sh // 2) - 225}")
        
        lbl = ctk.CTkLabel(splash, text="", font=(FONT_FAMILY, 20), text_color="#1a365d")
        lbl.pack(expand=True, fill="both")
        
        btn_skip = ctk.CTkButton(splash, text="ПРОПУСТИТЬ", font=(FONT_FAMILY, 11), width=120, fg_color="#edf2f7", text_color="#000", hover_color="#cbd5e0", corner_radius=0, border_width=1, border_color="#4a5568", command=splash.destroy)
        btn_skip.place(relx=0.9, rely=0.9, anchor="center")
        splash.update()
    except Exception: return

    if not os.path.exists(local_video) or os.path.getsize(local_video) < 10000:
        lbl.configure(text="Скачивание видео...")
        splash.update()
        try:
            r = requests.get(video_url, stream=True, timeout=15)
            r.raise_for_status()
            with open(local_video, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192): f.write(chunk)
        except Exception as e:
            if splash.winfo_exists(): splash.destroy()
            return

    if not splash.winfo_exists(): return
    lbl.configure(text="")

    try:
        if HAS_AUDIO:
            player = MediaPlayer(local_video, out_fmt='rgb24')
            player.set_volume(1.0)
            def update_frame_audio():
                if not splash.winfo_exists():
                    player.close_player()
                    return
                frame, val = player.get_frame()
                if val == 'eof' or frame is None:
                    if val == 'eof':
                        player.close_player()
                        splash.destroy()
                        return
                else:
                    img_obj, pts = frame
                    byte_array = img_obj.to_bytearray()[0]
                    pil_img = Image.frombytes("RGB", img_obj.get_size(), byte_array).resize((800, 450), Image.Resampling.LANCZOS)
                    ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(800, 450))
                    lbl.configure(image=ctk_img)
                splash.after(15, update_frame_audio)
            update_frame_audio()
        else:
            cap = cv2.VideoCapture(local_video)
            def update_frame_no_audio():
                ret, frame = cap.read()
                if ret and splash.winfo_exists():
                    cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA)
                    img = Image.fromarray(cv2image).resize((800, 450), Image.Resampling.LANCZOS)
                    ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(800, 450))
                    lbl.configure(image=ctk_img)
                    splash.after(30, update_frame_no_audio)
                else:
                    cap.release()
                    if splash.winfo_exists(): splash.destroy()
            update_frame_no_audio()
    except Exception as e:
        if splash.winfo_exists(): splash.destroy()

# ==================== АВАТАРКА ====================
def get_custom_avatar():
    url = "https://avatars.githubusercontent.com/u/299899635?s=400&u=51375264103a8f75c17673f52bb4489d683a1b8b&v=4"
    avatar_path = os.path.join(BASE_DIR, "avatar.png")

    if not os.path.exists(avatar_path):
        try:
            r = requests.get(url, timeout=5)
            if r.status_code == 200:
                with open(avatar_path, "wb") as f: f.write(r.content)
        except Exception: pass

    if os.path.exists(avatar_path):
        try:
            img = Image.open(avatar_path).convert("RGBA")
            min_size = min(img.size)
            img = img.crop((0, 0, min_size, min_size))
            mask = Image.new('L', (img.width, img.height), 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, img.width, img.height), fill=255)
            output = Image.new("RGBA", (img.width, img.height), (0, 0, 0, 0))
            output.paste(img, (0, 0), mask=mask)
            return ctk.CTkImage(light_image=output, dark_image=output, size=(48, 48))
        except Exception: pass

    size = 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((0, 0, size, size), fill="#1a365d")
    draw.ellipse((10, 36, 54, 80), fill="white")
    draw.ellipse((22, 10, 42, 30), fill="white")
    return ctk.CTkImage(light_image=image, dark_image=image, size=(48, 48))

# ==================== ИГРА "ЗАЦЕПЕРЫ v1.0 PRE" ====================
def start_train_surfer_game(mode="single", ip="127.0.0.1", nickname="Player"):
    game_code = '''
import sys, socket, threading, json, random, math
from ursina import *

# Скрываем консоль Panda3D
from panda3d.core import loadPrcFileData
loadPrcFileData('', 'window-type onscreen')
loadPrcFileData('', 'want-directtools #f')
loadPrcFileData('', 'want-tk #f')

app = Ursina()
window.title = 'Зацеперы v1.0 pre'
MODE = "[MODE]"
IP = "[IP]"
NICKNAME = "[NICKNAME]"
PORT = 2008

window.color = color.rgb(135, 206, 235)
window.borderless = False
window.exit_button.visible = True
DirectionalLight(y=10, z=10)
AmbientLight(color=color.rgba(100, 100, 100, 0.5))

environment = []
for i in range(30):
    obj = Entity(model='cube', color=color.dark_gray, scale=(random.uniform(0.5, 1.5), random.uniform(5, 15), random.uniform(0.5, 1.5)), 
                 position=(random.choice([-35, -25, 25, 35]), 0, random.randint(-50, 50)))
    environment.append(obj)

train_data = [("Ласточка", color.red), ("Иволга", color.white), ("Рекс", color.blue), ("Пассажирский", color.green)]
for i, (name, col) in enumerate(train_data):
    x_pos = i * 15 - 22.5
    Entity(model='cube', color=col, scale=(12, 1, 40), position=(x_pos, 0, 0))
    if name == "Иволга":
        Entity(model='cube', color=color.red, scale=(12.1, 0.2, 40.1), position=(x_pos, 0.5, 0))
        Entity(model='cube', color=color.red, scale=(12.1, 0.2, 40.1), position=(x_pos, -0.5, 0))
    Text(text=name, position=(x_pos, 2.5, 0), scale=2, color=color.white, origin=(0,0), billboard=True)
    for z in [-15, -5, 5, 15]:
        for x in [-5, 5]:
            Entity(model='cylinder', color=color.dark_gray, scale=(2, 1, 2), rotation=(0, 0, 90), position=(x_pos + x, -1, z))

def create_humanoid(torso_color, head_color, leg_color):
    ent = Entity()
    Entity(parent=ent, model='cube', color=torso_color, scale=(1, 1, 0.5), position=(0, 0, 0))
    Entity(parent=ent, model='cube', color=head_color, scale=(0.6, 0.6, 0.6), position=(0, 0.8, 0))
    Entity(parent=ent, model='cube', color=head_color, scale=(0.3, 1, 0.3), position=(-0.65, 0, 0))
    Entity(parent=ent, model='cube', color=head_color, scale=(0.3, 1, 0.3), position=(0.65, 0, 0))
    Entity(parent=ent, model='cube', color=leg_color, scale=(0.4, 1, 0.4), position=(-0.25, -1, 0))
    Entity(parent=ent, model='cube', color=leg_color, scale=(0.4, 1, 0.4), position=(0.25, -1, 0))
    return ent

player = create_humanoid(torso_color=color.blue, head_color=color.yellow, leg_color=color.green)
player.speed = 12
player.velocity_y = 0
player.gravity = -35
player.is_grounded = True
player.position = (-22.5, 1.5, 18) 
player_id = random.randint(1000, 9999)
player_name = NICKNAME

guards = []
if MODE == "single":
    for i in range(4):
        gx = random.choice([-22.5, -7.5, 7.5, 22.5])
        g = create_humanoid(torso_color=color.black, head_color=color.red, leg_color=color.black)
        g.position = (gx, 1.5, random.randint(-18, -12))
        g.speed = random.uniform(2.0, 3.5) 
        guards.append(g)

remote_players, other_players, clients = {}, {}, []
client_socket = None
camera.position = (0, 10, -15)
camera.rotation_x = 20
camera.fov = 90

score = 0
score_text = Text(text='Счет: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over = False
grace_period = 3.0 
death_timer = 3.0 

death_screen = Entity(parent=camera.ui, model='quad', color=color.rgba(255, 0, 0, 100), scale=(2, 2), z=1, enabled=False)
death_text = Text(text='ВЫ ПОЙМАНЫ!', origin=(0,0), scale=4, color=color.white, enabled=False)

chat_history = []
chat_text = Text(text='', position=(-0.85, -0.4), scale=1, color=color.white)
chat_input = InputField(active=False, position=(-0.5, -0.45), scale=(15, 1), limit=50)
chat_prompt = Text(text='Нажми T, чтобы писать в чат', position=(-0.85, -0.48), scale=1, color=color.yellow)

def add_chat_message(msg):
    chat_history.append(msg)
    chat_text.text = '\\n'.join(chat_history[-5:])

def send_chat_message(text):
    global client_socket
    if not text.strip(): return
    msg_obj = {'type': 'chat', 'id': player_id, 'name': player_name, 'text': text}
    add_chat_message(f'[Ты]: {text}')
    if MODE == 'host': broadcast_to_all(msg_obj)
    elif MODE == 'join' and client_socket:
        try: client_socket.sendall(json.dumps(msg_obj).encode('utf-8'))
        except: pass

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 1))
        IP = s.getsockname()[0]
    except Exception: IP = '127.0.0.1'
    finally: s.close()
    return IP

def broadcast_to_all(data):
    for conn in clients:
        try: conn.sendall(json.dumps(data).encode('utf-8'))
        except: pass

def handle_client(conn):
    while True:
        try:
            data = conn.recv(1024).decode('utf-8')
            if not data: break
            p_data = json.loads(data)
            if p_data.get('type') == 'move':
                remote_players[p_data['id']] = p_data
                broadcast_to_all(p_data)
            elif p_data.get('type') == 'chat':
                add_chat_message(f"[{p_data['name']}]: {p_data['text']}")
                broadcast_to_all(p_data)
        except: break

def network_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(('0.0.0.0', PORT))
    server.listen()
    local_ip = get_local_ip()
    add_chat_message(f"Сервер создан! IP: {local_ip}")
    while True:
        try:
            conn, addr = server.accept()
            clients.append(conn)
            threading.Thread(target=handle_client, args=(conn,), daemon=True).start()
        except: break

def network_client():
    global client_socket
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client_socket.connect((IP, PORT))
        add_chat_message("Вы подключились к серверу!")
        while True:
            data = client_socket.recv(1024).decode('utf-8')
            if data:
                p_data = json.loads(data)
                if p_data.get('type') == 'move' and p_data['id'] != player_id:
                    remote_players[p_data['id']] = p_data
                elif p_data.get('type') == 'chat':
                    add_chat_message(f"[{p_data['name']}]: {p_data['text']}")
    except Exception: add_chat_message("Ошибка подключения!")

if MODE == "host": threading.Thread(target=network_server, daemon=True).start()
elif MODE == "join": threading.Thread(target=network_client, daemon=True).start()

def respawn():
    global game_over, death_timer, score, grace_period
    player.position = (-22.5, 1.5, 18)
    player.rotation_z = 0
    player.rotation_x = 0
    for g in guards:
        g.position = (random.choice([-22.5, -7.5, 7.5, 22.5]), 1.5, random.randint(-18, -12))
    score = 0
    grace_period = 3.0
    game_over = False
    death_timer = 3.0
    death_screen.enabled = False
    death_text.enabled = False

def update():
    global score, game_over, client_socket, grace_period, death_timer
    for obj in environment:
        obj.z -= 60 * time.dt
        if obj.z < -50: obj.z = 50

    if game_over:
        death_timer -= time.dt
        if death_timer <= 0: respawn()
        return

    if chat_input.active: return
    if grace_period > 0: grace_period -= time.dt

    move_x = (held_keys['d'] - held_keys['a']) * time.dt * player.speed
    move_z = (held_keys['w'] - held_keys['s']) * time.dt * player.speed
    player.x = max(-28, min(28, player.x + move_x))
    player.z = max(-18, min(18, player.z + move_z))

    if held_keys['space'] and player.is_grounded:
        player.velocity_y = 14 
        player.is_grounded = False
        
    player.velocity_y += player.gravity * time.dt
    player.y += player.velocity_y * time.dt
    
    if player.y < 1.5:
        player.y = 1.5
        player.velocity_y = 0
        player.is_grounded = True

    target_cam_pos = player.position + Vec3(0, 8, -12)
    camera.position = lerp(camera.position, target_cam_pos, time.dt * 5)
    camera.look_at(player)

    if MODE == "single":
        for g in guards:
            direction = (player.position - g.position)
            direction.y = 0
            if distance(g, player) > 1.5:
                g.position += direction.normalized() * g.speed * time.dt
            if distance(g, player) < 1.5 and grace_period <= 0:
                game_over = True
                player.rotation_z = 90
                player.y = 1.0
                death_screen.enabled = True
                death_text.enabled = True
                return

    if MODE in ["host", "join"]:
        for pid, data in remote_players.items():
            if pid not in other_players:
                other_players[pid] = create_humanoid(torso_color=color.blue, head_color=color.yellow, leg_color=color.green)
            other_players[pid].position = (data['x'], data['y'], data['z'])
        if MODE == "join" and client_socket:
            try:
                my_data = {'type': 'move', 'id': player_id, 'x': player.x, 'y': player.y, 'z': player.z}
                client_socket.sendall(json.dumps(my_data).encode('utf-8'))
            except: pass

    score += time.dt * 10
    score_text.text = f'Счет: {int(score)}'

def input(key):
    global game_over
    if key == 't' and not chat_input.active and not game_over:
        chat_input.active = True
        chat_prompt.visible = False
    elif key == 'enter':
        if chat_input.active:
            send_chat_message(chat_input.text)
            chat_input.text = ''
            chat_input.active = False
            chat_prompt.visible = True
    elif key == 'escape':
        if chat_input.active:
            chat_input.active = False
            chat_input.text = ''
            chat_prompt.visible = True

app.run()
'''
    game_code = game_code.replace("[MODE]", mode).replace("[IP]", ip).replace("[NICKNAME]", nickname)
    game_file = os.path.join(BASE_DIR, "train_surfer_game.py")
    with open(game_file, "w", encoding="utf-8") as f: f.write(game_code)
    
    app.withdraw()
    creationflags = subprocess.CREATE_NO_WINDOW if SYSTEM == "Windows" else 0
    try: 
        if getattr(sys, 'frozen', False):
            subprocess.run([sys.executable, "--run-game", game_file], creationflags=creationflags)
        else:
            subprocess.run([sys.executable, game_file], creationflags=creationflags)
    except Exception as e: 
        messagebox.showerror("Ошибка игры", f"Не удалось запустить игру: {e}")
    app.deiconify()

# ==================== ШАХМАТЫ ====================
def start_chess_game(mode="ai", player_color=chess.WHITE, difficulty=2, nickname="Player", ip="127.0.0.1"):
    board = chess.Board()
    selected_square = None
    my_turn = (board.turn == player_color)
    client_socket = None
    is_host = (mode == "host")
    
    win = ctk.CTkToplevel(app)
    win.title("ШАХМАТЫ MINECRAFT")
    win.geometry("850x700")
    win.resizable(False, False)
    win.configure(fg_color="#f7f9fa")
    win.attributes("-topmost", True)

    main_frame = ctk.CTkFrame(win, fg_color="#f7f9fa")
    main_frame.pack(fill="both", expand=True, padx=10, pady=10)

    left_frame = ctk.CTkFrame(main_frame, fg_color="#f7f9fa")
    left_frame.pack(side="left", fill="both", expand=True)

    board_frame = ctk.CTkFrame(left_frame, fg_color="#f7f9fa")
    board_frame.pack(pady=20)
    
    status_label = ctk.CTkLabel(left_frame, text="Ход белых", font=(FONT_FAMILY, 20), text_color="#1a365d")
    status_label.pack(pady=10)

    right_frame = ctk.CTkFrame(main_frame, fg_color="#f7f9fa", width=250)
    right_frame.pack(side="right", fill="y", padx=(10, 0))
    right_frame.pack_propagate(False)

    ip_text = "Игра с ИИ" if mode == "ai" else "Подключение..."
    ip_label = ctk.CTkLabel(right_frame, text=ip_text, font=(FONT_FAMILY, 12, "bold"), text_color="#1a365d")
    ip_label.pack(pady=(10, 10))

    chat_box = ctk.CTkTextbox(right_frame, width=220, height=450, state="disabled", font=(FONT_FAMILY, 11))
    chat_box.pack(pady=5, fill="both", expand=True)

    chat_entry = ctk.CTkEntry(right_frame, placeholder_text="Сообщение...", font=(FONT_FAMILY, 11))
    chat_entry.pack(pady=5, fill="x")

    def add_chat(text):
        chat_box.configure(state="normal")
        chat_box.insert("end", text + "\n")
        chat_box.see("end")
        chat_box.configure(state="disabled")

    def send_chat(event=None):
        text = chat_entry.get().strip()
        if not text: return
        chat_entry.delete(0, 'end')
        add_chat(f"[Ты]: {text}")
        if client_socket:
            msg = {"type": "chat", "name": nickname, "text": text}
            try: client_socket.sendall((json.dumps(msg) + "\\n").encode('utf-8'))
            except: pass

    chat_entry.bind("<Return>", send_chat)

    squares = {}

    def send_move_network(move):
        nonlocal client_socket
        if client_socket:
            msg = {"type": "move", "uci": move.uci()}
            try: client_socket.sendall((json.dumps(msg) + "\\n").encode('utf-8'))
            except: pass

    def network_host():
        nonlocal client_socket
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(('0.0.0.0', 2009))
        server.listen(1)
        
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(('8.8.8.8', 1))
            local_ip = s.getsockname()[0]
        except Exception: local_ip = '127.0.0.1'
        finally: s.close()
        
        win.after(0, lambda: ip_label.configure(text=f"IP: {local_ip} | PORT: 2009"))
        
        client_socket, addr = server.accept()
        win.after(0, lambda: ip_label.configure(text=f"Подключен: {addr[0]}"))
        receive_messages(client_socket)
        
    def network_join():
        nonlocal client_socket
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            client_socket.connect((ip, 2009))
            win.after(0, lambda: ip_label.configure(text=f"Подключено к {ip}"))
            receive_messages(client_socket)
        except Exception:
            win.after(0, lambda: ip_label.configure(text="Ошибка подключения!"))

    def receive_messages(sock):
        nonlocal my_turn, board
        buffer = ""
        while True:
            try:
                data = sock.recv(1024).decode('utf-8')
                if not data: break
                buffer += data
                while "\\n" in buffer:
                    line, buffer = buffer.split("\\n", 1)
                    if not line: continue
                    try:
                        msg = json.loads(line)
                        if msg['type'] == 'move':
                            move = chess.Move.from_uci(msg['uci'])
                            if move in board.legal_moves:
                                board.push(move)
                                my_turn = True
                                win.after(0, update_ui)
                        elif msg['type'] == 'chat':
                            win.after(0, add_chat, f"[{msg['name']}]: {msg['text']}")
                    except json.JSONDecodeError:
                        pass
            except: break

    def evaluate_board():
        if board.is_checkmate(): return -9999 if board.turn == chess.WHITE else 9999
        if board.is_game_over(): return 0
        piece_values = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330, chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 20000}
        val = 0
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                val += piece_values[piece.piece_type] * (1 if piece.color == chess.WHITE else -1)
        return val

    def minimax(depth, alpha, beta, is_maximizing):
        if depth == 0 or board.is_game_over(): return evaluate_board()
        if is_maximizing:
            max_eval = -math.inf
            for move in board.legal_moves:
                board.push(move)
                eval = minimax(depth - 1, alpha, beta, False)
                board.pop()
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha: break
            return max_eval
        else:
            min_eval = math.inf
            for move in board.legal_moves:
                board.push(move)
                eval = minimax(depth - 1, alpha, beta, True)
                board.pop()
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha: break
            return min_eval

    def ai_move():
        nonlocal my_turn
        if board.is_game_over(): return
        depth = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5}.get(difficulty, 2)
        if difficulty == 1:
            best_move = random.choice(list(board.legal_moves))
        else:
            best_move = None
            best_val = math.inf if board.turn == chess.WHITE else -math.inf
            for move in board.legal_moves:
                board.push(move)
                board_val = minimax(depth - 1, -math.inf, math.inf, board.turn == chess.WHITE)
                board.pop()
                if board.turn == chess.WHITE:
                    if board_val < best_val: best_val = board_val; best_move = move
                else:
                    if board_val > best_val: best_val = board_val; best_move = move
        if best_move:
            board.push(best_move)
            my_turn = True
            update_ui()

    def update_ui():
        nonlocal selected_square, my_turn
        for widget in board_frame.winfo_children(): widget.destroy()
        squares.clear()
        
        for rank in range(8):
            for file in range(8):
                square_index = chess.square(file, 7 - rank)
                piece = board.piece_at(square_index)
                
                is_light = (rank + file) % 2 == 0
                bg_color = "#f0d9b5" if is_light else "#b58863"
                if square_index == selected_square: 
                    bg_color = "#ffff00"
                
                piece_text = ""
                text_color = "#000000"
                
                if piece:
                    if piece.color == chess.WHITE:
                        piece_text = {1: "♙", 2: "♘", 3: "♗", 4: "♖", 5: "♕", 6: "♔"}.get(piece.piece_type, "")
                        text_color = "#ffffff" 
                    else:
                        piece_text = {1: "♟", 2: "♞", 3: "♝", 4: "♜", 5: "♛", 6: "♚"}.get(piece.piece_type, "")
                        text_color = "#000000" 
                
                btn = ctk.CTkButton(
                    board_frame, text=piece_text, font=("Arial", 36), width=60, height=60,
                    fg_color=bg_color, text_color=text_color, 
                    hover_color="#e2c79c" if is_light else "#967353",
                    corner_radius=0, border_width=0, command=lambda sq=square_index: on_click(sq)
                )
                btn.grid(row=rank, column=file)
                squares[square_index] = btn

        if board.is_checkmate(): status_label.configure(text="МАТ! Игра окончена.")
        elif board.is_stalemate(): status_label.configure(text="ПАТ! Ничья.")
        elif board.is_check(): status_label.configure(text=f"Ход {'белых' if board.turn else 'черных'} (ШАХ!)", text_color="red")
        else: status_label.configure(text=f"Ход {'белых' if board.turn else 'черных'}", text_color="#1a365d")

    def on_click(square):
        nonlocal selected_square, my_turn
        if not my_turn: return 
        
        if selected_square is not None:
            move = chess.Move(selected_square, square)
            if board.piece_at(selected_square) and board.piece_at(selected_square).piece_type == chess.PAWN:
                if chess.square_rank(square) in [0, 7]:
                    piece_type = simpledialog.askstring("Превращение", "Фигура (Q, R, B, N):", parent=win)
                    if piece_type:
                        piece_map = {"Q": chess.QUEEN, "R": chess.ROOK, "B": chess.BISHOP, "N": chess.KNIGHT}
                        move.promotion = piece_map.get(piece_type.upper(), chess.QUEEN)

            if move in board.legal_moves:
                board.push(move)
                selected_square = None
                my_turn = False
                update_ui()
                
                if mode in ["host", "join"]: send_move_network(move)
                elif mode == "ai" and not board.is_game_over():
                    win.after(500, ai_move)
                return
            
            selected_square = None
            update_ui()
            return
        
        piece = board.piece_at(square)
        if piece and piece.color == board.turn:
            selected_square = square
            update_ui()

    if mode in ["host", "join"]:
        threading.Thread(target=network_host if mode == "host" else network_join, daemon=True).start()

    update_ui()
    if mode == "ai" and player_color == chess.BLACK:
        win.after(500, ai_move)

# ==================== ПРИЛОЖЕНИЕ ====================
class MichaelLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.COLOR_BG = "#f7f9fa"; self.COLOR_PANEL = "#ffffff"; self.COLOR_HEADER = "#1a365d"
        self.COLOR_BORDER = "#4a5568"; self.COLOR_BTN_BG = "#edf2f7"; self.COLOR_BTN_HOVER = "#cbd5e0"
        self.COLOR_TEXT = "#000000"
        
        self.title(STRINGS[CURRENT_LANG]["title"])
        self.configure(fg_color=self.COLOR_BG)
        self.bind("<Escape>", lambda e: "break")
        
        try:
            avatar_path = os.path.join(BASE_DIR, "avatar.png")
            if os.path.exists(avatar_path):
                img = Image.open(avatar_path)
                self.iconphoto(True, ImageTk.PhotoImage(img))
        except Exception: pass
        
        self.geometry("850x750")
        self.resizable(True, True)
        
        if SYSTEM == "Windows": self.state('zoomed')
        else: self.attributes('-zoomed', True)
            
        self.auth_data = None
        self.versions = FALLBACK_VERSIONS
        self.max_progress = 0
        
        self.setup_ui()
        self.check_auth_cache()
        self.load_versions_thread()

    def setup_ui(self):
        self.main_frame = ctk.CTkFrame(self, fg_color=self.COLOR_PANEL, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER)
        self.main_frame.pack(pady=20, padx=20, fill="both", expand=True)

        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color=self.COLOR_HEADER, corner_radius=0, height=40)
        self.header_frame.pack(fill="x", padx=1, pady=(1, 0))
        self.header_frame.pack_propagate(False)
        
        self.header = ctk.CTkLabel(self.header_frame, text="MICHAEL LAUNCHER v2.0.0.0", font=(FONT_FAMILY, 14, "bold"), text_color="#ffffff")
        self.header.pack(side="left", padx=15, pady=10)
        
        self.avatar_img = get_custom_avatar()
        self.avatar_label = ctk.CTkLabel(self, text="", image=self.avatar_img)
        self.avatar_label.place(relx=0.02, rely=0.96, anchor="sw")
        
        self.tabview = ctk.CTkTabview(self.main_frame, fg_color=self.COLOR_PANEL, segmented_button_fg_color=self.COLOR_BG, segmented_button_selected_color=self.COLOR_HEADER, segmented_button_selected_hover_color=self.COLOR_HEADER, text_color=self.COLOR_TEXT, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER)
        self.tabview.pack(pady=15, padx=20, fill="both", expand=True)
        
        self.tab_main = self.tabview.add(STRINGS[CURRENT_LANG]["tab_main"])
        self.tab_settings = self.tabview.add(STRINGS[CURRENT_LANG]["tab_settings"])
        self.tab_log = self.tabview.add(STRINGS[CURRENT_LANG]["tab_log"])
        
        self.setup_main_tab()
        self.setup_settings_tab()
        self.setup_log_tab()
        
        self.status_label = ctk.CTkLabel(self.main_frame, text=STRINGS[CURRENT_LANG]["status_ready"], text_color=self.COLOR_HEADER, font=(FONT_FAMILY, 10, "bold"))
        self.status_label.pack(side="bottom", pady=5)
        
        self.progress = ctk.CTkProgressBar(self.main_frame, width=600, corner_radius=0, progress_color=self.COLOR_HEADER)
        self.progress.pack(side="bottom", pady=(0, 10))
        self.progress.set(0)

        self.license_label = ctk.CTkLabel(self.main_frame, text="© 2026 mcmikemine. AGPL-3.0", text_color=self.COLOR_BORDER, cursor="hand2", font=(FONT_FAMILY, 9))
        self.license_label.pack(side="bottom", pady=(0, 5))
        self.license_label.bind("<Button-1>", lambda e: webbrowser.open("https://www.gnu.org/licenses/agpl-3.0.html"))

    def setup_main_tab(self):
        self.game_label = ctk.CTkLabel(self.tab_main, text=STRINGS[CURRENT_LANG]["game_label"], font=(FONT_FAMILY, 11, "bold"), text_color=self.COLOR_TEXT)
        self.game_label.pack(pady=(15, 0))
        
        self.game_combo = ctk.CTkComboBox(self.tab_main, values=["Minecraft", "Зацеперы v1.0 pre", "Шахматы"], width=300, font=(FONT_FAMILY, 11, "bold"), corner_radius=0, fg_color=self.COLOR_PANEL, border_color=self.COLOR_BORDER, button_color=self.COLOR_BTN_BG)
        self.game_combo.pack(pady=5)
        self.game_combo.configure(command=self.on_game_select)

        self.auth_frame = ctk.CTkFrame(self.tab_main, fg_color=self.COLOR_BG, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER)
        self.auth_frame.pack(pady=15, padx=20, fill="x")
        
        self.auth_label = ctk.CTkLabel(self.auth_frame, text=STRINGS[CURRENT_LANG]["offline_mode"], font=(FONT_FAMILY, 11, "bold"), text_color=self.COLOR_TEXT)
        self.auth_label.pack(pady=(10, 5))
        
        self.nick_entry = ctk.CTkEntry(self.auth_frame, placeholder_text=STRINGS[CURRENT_LANG]["nick_placeholder"], width=250, corner_radius=0, fg_color="#ffffff", border_color=self.COLOR_BORDER, text_color="#000", font=(FONT_FAMILY, 11))
        self.nick_entry.pack(pady=5)
        
        saved_settings = load_settings()
        if "nickname" in saved_settings: self.nick_entry.insert(0, saved_settings["nickname"])
        
        self.btn_login = ctk.CTkButton(self.auth_frame, text=STRINGS[CURRENT_LANG]["login_btn"], font=(FONT_FAMILY, 11, "bold"), fg_color=self.COLOR_BTN_BG, text_color=self.COLOR_TEXT, hover_color=self.COLOR_BTN_HOVER, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER, command=self.start_ms_auth)
        self.btn_login.pack(pady=(5, 10))

        self.mc_settings_frame = ctk.CTkFrame(self.tab_main, fg_color="transparent")
        self.mc_settings_frame.pack(fill="x")

        self.version_label = ctk.CTkLabel(self.mc_settings_frame, text=STRINGS[CURRENT_LANG]["version_label"], font=(FONT_FAMILY, 11, "bold"), text_color=self.COLOR_TEXT)
        self.version_label.pack(pady=(5, 0))
        
        self.version_combo = ctk.CTkComboBox(self.mc_settings_frame, values=self.versions, width=250, corner_radius=0, fg_color=self.COLOR_PANEL, border_color=self.COLOR_BORDER, text_color="#000", font=(FONT_FAMILY, 11, "bold"), button_color=self.COLOR_BTN_BG)
        self.version_combo.pack(pady=5)
        
        self.loader_label = ctk.CTkLabel(self.mc_settings_frame, text=STRINGS[CURRENT_LANG]["loader_label"], font=(FONT_FAMILY, 11, "bold"), text_color=self.COLOR_TEXT)
        self.loader_label.pack(pady=(5, 0))
        
        self.loader_combo = ctk.CTkComboBox(self.mc_settings_frame, values=["Vanilla", "Fabric", "Forge", "Forge + OptiFine", "NeoForge"], width=250, corner_radius=0, fg_color=self.COLOR_PANEL, border_color=self.COLOR_BORDER, text_color="#000", font=(FONT_FAMILY, 11, "bold"), button_color=self.COLOR_BTN_BG)
        self.loader_combo.pack(pady=5)
        
        self.btn_play = ctk.CTkButton(self.tab_main, text=STRINGS[CURRENT_LANG]["play_btn"], font=(FONT_FAMILY, 14, "bold"), height=40, fg_color=self.COLOR_BTN_BG, text_color=self.COLOR_HEADER, hover_color=self.COLOR_BTN_HOVER, corner_radius=0, border_width=2, border_color=self.COLOR_BORDER, command=self.start_game_thread)
        self.btn_play.pack(pady=20, padx=50, fill="x")

    def on_game_select(self, choice):
        if choice == "Minecraft":
            self.mc_settings_frame.pack(fill="x")
            self.auth_frame.pack(pady=15, padx=20, fill="x")
            self.auth_label.pack(pady=(10, 5))
            self.btn_login.pack(pady=(5, 10))
        else:
            self.mc_settings_frame.pack_forget()
            self.auth_frame.pack(pady=15, padx=20, fill="x")
            self.auth_label.pack_forget()
            self.btn_login.pack_forget()

    def setup_settings_tab(self):
        self.ram_label = ctk.CTkLabel(self.tab_settings, text=STRINGS[CURRENT_LANG]["ram_label"], font=(FONT_FAMILY, 11, "bold"), text_color=self.COLOR_TEXT)
        self.ram_label.pack(pady=(20, 0))
        
        self.ram_slider = ctk.CTkSlider(self.tab_settings, from_=2, to=16, number_of_steps=14, corner_radius=0, progress_color=self.COLOR_HEADER, button_color=self.COLOR_HEADER, button_hover_color="#2b6cb0")
        self.ram_slider.set(4)
        self.ram_slider.pack(pady=10)
        
        self.ram_value_label = ctk.CTkLabel(self.tab_settings, text="4 GB", font=(FONT_FAMILY, 11, "bold"), text_color=self.COLOR_HEADER)
        self.ram_value_label.pack()
        self.ram_slider.configure(command=lambda v: self.ram_value_label.configure(text=f"{int(v)} GB"))
        
        self.lang_label = ctk.CTkLabel(self.tab_settings, text=STRINGS[CURRENT_LANG]["lang_label"], font=(FONT_FAMILY, 11, "bold"), text_color=self.COLOR_TEXT)
        self.lang_label.pack(pady=(30, 0))
        
        self.lang_combo = ctk.CTkComboBox(self.tab_settings, values=["Русский", "English"], command=self.change_lang, corner_radius=0, fg_color=self.COLOR_PANEL, border_color=self.COLOR_BORDER, text_color="#000", font=(FONT_FAMILY, 11, "bold"), button_color=self.COLOR_BTN_BG)
        self.lang_combo.set("Русский" if CURRENT_LANG == "ru" else "English")
        self.lang_combo.pack(pady=5)

        self.btn_backup = ctk.CTkButton(self.tab_settings, text=STRINGS[CURRENT_LANG]["backup_btn"], font=(FONT_FAMILY, 11, "bold"), fg_color=self.COLOR_BTN_BG, text_color=self.COLOR_TEXT, hover_color=self.COLOR_BTN_HOVER, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER, command=self.make_backup)
        self.btn_backup.pack(pady=(30, 5), padx=50, fill="x")
        
        self.btn_restore = ctk.CTkButton(self.tab_settings, text=STRINGS[CURRENT_LANG]["restore_btn"], font=(FONT_FAMILY, 11, "bold"), fg_color=self.COLOR_BTN_BG, text_color=self.COLOR_TEXT, hover_color=self.COLOR_BTN_HOVER, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER, command=self.restore_backup)
        self.btn_restore.pack(pady=5, padx=50, fill="x")

    def setup_log_tab(self):
        self.log_box = ctk.CTkTextbox(self.tab_log, width=500, height=400, state="disabled", corner_radius=0, fg_color=self.COLOR_PANEL, border_width=1, border_color=self.COLOR_BORDER, text_color="#000", font=(FONT_FAMILY, 11))
        self.log_box.pack(pady=10, padx=10, fill="both", expand=True)

    def load_versions_thread(self):
        def fetch():
            try:
                data = requests.get("https://launchermeta.mojang.com/mc/game/version_manifest.json", timeout=10).json()
                self.versions = [v["id"] for v in data["versions"] if v["type"] == "release"]
                self.version_combo.configure(values=self.versions)
                self.version_combo.set(self.versions[0])
            except Exception as e: self.log(f"Не удалось загрузить версии: {e}")
        threading.Thread(target=fetch, daemon=True).start()

    def log(self, text):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def set_status(self, text): self.status_label.configure(text=text)

    def change_lang(self, choice):
        global CURRENT_LANG
        CURRENT_LANG = "ru" if choice == "Русский" else "en"
        self.update_language()

    def update_language(self):
        self.title(STRINGS[CURRENT_LANG]["title"])
        try:
            self.tabview.rename(STRINGS["en"]["tab_main"] if CURRENT_LANG == "ru" else STRINGS["ru"]["tab_main"], STRINGS[CURRENT_LANG]["tab_main"])
            self.tabview.rename(STRINGS["en"]["tab_settings"] if CURRENT_LANG == "ru" else STRINGS["ru"]["tab_settings"], STRINGS[CURRENT_LANG]["tab_settings"])
            self.tabview.rename(STRINGS["en"]["tab_log"] if CURRENT_LANG == "ru" else STRINGS["ru"]["tab_log"], STRINGS[CURRENT_LANG]["tab_log"])
        except: pass
            
        self.game_label.configure(text=STRINGS[CURRENT_LANG]["game_label"])
        self.btn_login.configure(text=STRINGS[CURRENT_LANG]["login_btn"])
        self.nick_entry.configure(placeholder_text=STRINGS[CURRENT_LANG]["nick_placeholder"])
        self.version_label.configure(text=STRINGS[CURRENT_LANG]["version_label"])
        self.loader_label.configure(text=STRINGS[CURRENT_LANG]["loader_label"])
        self.btn_play.configure(text=STRINGS[CURRENT_LANG]["play_btn"])
        self.ram_label.configure(text=STRINGS[CURRENT_LANG]["ram_label"])
        self.lang_label.configure(text=STRINGS[CURRENT_LANG]["lang_label"])
        self.btn_backup.configure(text=STRINGS[CURRENT_LANG]["backup_btn"])
        self.btn_restore.configure(text=STRINGS[CURRENT_LANG]["restore_btn"])
        
        if self.auth_data: self.auth_label.configure(text=STRINGS[CURRENT_LANG]["logged_as"].format(self.auth_data["profile"]["name"]))
        else: self.auth_label.configure(text=STRINGS[CURRENT_LANG]["offline_mode"])
            
        self.set_status(STRINGS[CURRENT_LANG]["status_ready"])

    def make_backup(self):
        saves_dir = os.path.join(GAME_DIR, "saves")
        mods_dir = os.path.join(GAME_DIR, "mods")
        backup_dir = os.path.join(BASE_DIR, "backups")
        os.makedirs(backup_dir, exist_ok=True)
        
        timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        backup_file = os.path.join(backup_dir, f"backup_{timestamp}.zip")
        
        try:
            with zipfile.ZipFile(backup_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for d in [saves_dir, mods_dir]:
                    if os.path.exists(d):
                        for root, dirs, files in os.walk(d):
                            for file in files:
                                file_path = os.path.join(root, file)
                                zipf.write(file_path, os.path.relpath(file_path, GAME_DIR))
            messagebox.showinfo("Бэкап", f"Миры и моды сохранены в:\n{backup_file}")
        except Exception as e: messagebox.showerror("Ошибка", f"Не удалось сделать бэкап: {e}")

    def restore_backup(self):
        backup_dir = os.path.join(BASE_DIR, "backups")
        if not os.path.exists(backup_dir):
            messagebox.showwarning("Восстановление", "Нет папки с бэкапами!")
            return
            
        file_path = filedialog.askopenfilename(initialdir=backup_dir, title="Выберите бэкап", filetypes=[("ZIP files", "*.zip")])
        if not file_path: return
            
        try:
            with zipfile.ZipFile(file_path, 'r') as zipf: zipf.extractall(GAME_DIR)
            messagebox.showinfo("Восстановление", "Миры и моды успешно восстановлены!")
        except Exception as e: messagebox.showerror("Ошибка", f"Не удалось восстановить: {e}")

    def check_auth_cache(self):
        if os.path.exists(AUTH_CACHE):
            try:
                with open(AUTH_CACHE, "r") as f: data = json.load(f)
                self.auth_data = data
                self.auth_label.configure(text=STRINGS[CURRENT_LANG]["logged_as"].format(data["profile"]["name"]), text_color="#1a365d")
                self.nick_entry.configure(state="disabled")
            except: pass

    def start_ms_auth(self):
        self.btn_login.configure(state="disabled")
        threading.Thread(target=self.ms_auth_thread, daemon=True).start()

    def ms_auth_thread(self):
        self.set_status(STRINGS[CURRENT_LANG]["status_auth"])
        try:
            auth = mcauth3.MCMSA()
            device_data = auth.start_auth()
            webbrowser.open(device_data["verification_uri"])
            messagebox.showinfo("Microsoft", f"Код: {device_data['user_code']}\n\nВведите его в браузере.")
            result = auth.finish_auth(device_data)
            with open(AUTH_CACHE, "w") as f: json.dump(result, f)
            self.auth_data = result
            self.auth_label.configure(text=STRINGS[CURRENT_LANG]["logged_as"].format(result["profile"]["name"]), text_color="#1a365d")
            self.nick_entry.configure(state="disabled")
        except Exception as e: messagebox.showerror("Error", str(e))
        finally:
            self.btn_login.configure(state="normal")
            self.set_status(STRINGS[CURRENT_LANG]["status_ready"])

    def start_game_thread(self):
        selected_game = self.game_combo.get()
        current_nick = self.nick_entry.get().strip()
        if current_nick: save_settings(current_nick)
        
        if selected_game == "Зацеперы v1.0 pre":
            nick = current_nick if current_nick else "MichaelPlayer"
            mode_choice = messagebox.askyesnocancel("Режим", "Да - Хост\nНет - Подключиться\nОтмена - ИИ")
            if mode_choice is True: start_train_surfer_game(mode="host", nickname=nick)
            elif mode_choice is False:
                ip = simpledialog.askstring("Подключение", "IP хоста:")
                if ip: start_train_surfer_game(mode="join", ip=ip, nickname=nick)
            else: start_train_surfer_game(mode="single", nickname=nick)
            return
            
        elif selected_game == "Шахматы":
            nick = current_nick if current_nick else "Player"
            mode = messagebox.askyesnocancel("Режим", "Да - Создать сеть\nНет - Подключиться\nОтмена - Против ИИ")
            
            color_choice = simpledialog.askstring("Цвет", "Выберите цвет (W - Белые, B - Черные, R - Рандом):", parent=self)
            if not color_choice: return
            color_choice = color_choice.upper()
            player_color = chess.WHITE if color_choice == "W" else chess.BLACK if color_choice == "B" else random.choice([chess.WHITE, chess.BLACK])
            
            if mode is True:
                start_chess_game(mode="host", player_color=player_color, nickname=nick)
            elif mode is False:
                ip = simpledialog.askstring("Подключение", "IP хоста:")
                if ip: start_chess_game(mode="join", player_color=player_color, nickname=nick, ip=ip)
            else:
                diff = simpledialog.askinteger("Сложность", "От 1 до 5:", minvalue=1, maxvalue=5, parent=self)
                if not diff: diff = 2
                start_chess_game(mode="ai", player_color=player_color, difficulty=diff, nickname=nick)
            return

        self.btn_play.configure(state="disabled")
        threading.Thread(target=self.game_thread, daemon=True).start()

    def game_thread(self):
        version = self.version_combo.get()
        loader = self.loader_combo.get()
        
        if "Forge" in loader or "NeoForge" in loader:
            ans = messagebox.askyesno(STRINGS[CURRENT_LANG]["warn_vpn_title"], STRINGS[CURRENT_LANG]["warn_vpn_text"])
            if not ans:
                self.btn_play.configure(state="normal")
                return

        if self.auth_data:
            user, uuid, token = self.auth_data["profile"]["name"], self.auth_data["profile"]["id"], self.auth_data["tokens"]["minecraft_access_token"]
        else:
            user, uuid, token = self.nick_entry.get() or "MichaelPlayer", "00000000-0000-0000-0000-000000000000", "0"

        ram = int(self.ram_slider.get())
        java_args = [f"-Xmx{ram}G", f"-Xms{max(1, ram//2)}G"]
        
        try:
            self.set_status(STRINGS[CURRENT_LANG]["status_downloading"])
            def prog_cb(max_v): self.max_progress = max_v
            def prog_set(v): 
                if self.max_progress > 0: self.progress.set(v / self.max_progress)
                
            minecraft_launcher_lib.install.install_minecraft_version(version, GAME_DIR, callback={"setStatus": self.log, "setProgress": prog_set, "setMaximum": prog_cb})
            target_ver = version
            
            if loader == "Fabric":
                minecraft_launcher_lib.fabric.install_fabric(version, GAME_DIR)
                installed = minecraft_launcher_lib.utils.get_installed_versions(GAME_DIR)
                target_ver = next((v["id"] for v in installed if version in v["id"] and "fabric" in v["id"].lower()), version)
            elif loader == "Forge":
                f_ver = minecraft_launcher_lib.forge.find_forge_version(version)
                if f_ver: target_ver = minecraft_launcher_lib.forge.install_forge(f_ver, GAME_DIR)
            elif loader == "NeoForge" and neoforge_lib:
                n_ver = neoforge_lib.find_neoforge_version(version)
                if n_ver: target_ver = neoforge_lib.install_neoforge(n_ver, GAME_DIR)
            
            self.set_status(STRINGS[CURRENT_LANG]["status_launching"])
            options = {"username": user, "uuid": uuid, "token": token, "jvmArguments": java_args}
            cmd = minecraft_launcher_lib.command.get_minecraft_command(target_ver, GAME_DIR, options)
            creationflags = subprocess.CREATE_NO_WINDOW if SYSTEM == "Windows" else 0
            subprocess.run(cmd, creationflags=creationflags)
        except Exception as e: messagebox.showerror("Error", str(e))
        finally:
            self.btn_play.configure(state="normal")
            self.progress.set(0)
            self.set_status(STRINGS[CURRENT_LANG]["status_ready"])

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--run-game":
        import runpy
        runpy.run_path(sys.argv[2])
        sys.exit()
        
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    
    app = MichaelLauncher()
    app.withdraw() 
    play_intro_video()
    
    def wait_for_intro():
        if any(widget.winfo_exists() for widget in app.winfo_children() if isinstance(widget, ctk.CTkToplevel)):
            app.after(500, wait_for_intro)
        else:
            app.deiconify()
            
    app.after(100, wait_for_intro)
    app.mainloop()
