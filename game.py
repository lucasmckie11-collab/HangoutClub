import pygame
import socket
import threading
import json
import math
import time
import sys

pygame.init()

# DJ_MUSIC_SETUP
try:
    pygame.mixer.init()
    pygame.mixer.music.load("club_beat.wav")
    pygame.mixer.music.set_volume(0.35)
    music_ready = True
except Exception as e:
    music_ready = False
    print("DJ music error:", e)


WIDTH = 1200
HEIGHT = 700

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Hangout Club")

clock = pygame.time.Clock()

SERVER_HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PLAYER_NAME = sys.argv[2] if len(sys.argv) > 2 else "Lucas"

is_owner = PLAYER_NAME.lower() == "lucas"

x = 600
y = 560
scene = "outside"

font = pygame.font.Font(None, 28)
small = pygame.font.Font(None, 22)
big = pygame.font.Font(None, 42)
huge = pygame.font.Font(None, 54)

typing_chat = False
typing_admin = False

chat_input = ""
admin_input = ""

chat_messages = []

announcement = ""
announcement_timer = 0

voice_message = ""
voice_timer = 0

remote_players = []

connected = False
sock = None
buffer = ""
network_lock = threading.Lock()

outside_door = pygame.Rect(565, 235, 70, 80)
inside_exit = pygame.Rect(525, 580, 150, 50)


def send_net(data):

    global connected

    if not connected or sock is None:
        return

    try:

        sock.sendall(
            (json.dumps(data) + "\n").encode("utf-8")
        )

    except:

        connected = False


def show_message(text, frames=180):

    global announcement
    global announcement_timer

    announcement = text
    announcement_timer = frames


def add_chat(name, text):

    with network_lock:

        chat_messages.append(
            name + ": " + text
        )

        while len(chat_messages) > 6:
            chat_messages.pop(0)


def network_reader():

    global connected
    global buffer
    global remote_players
    global running

    while connected:

        try:

            data = sock.recv(4096)

            if not data:

                connected = False
                break

            buffer += data.decode("utf-8")

            while "\n" in buffer:

                line, buffer = buffer.split("\n", 1)

                if not line.strip():
                    continue

                msg = json.loads(line)

                msg_type = msg.get("type")

                if msg_type == "players":

                    others = []

                    for p in msg.get("players", []):

                        if p.get("name") != PLAYER_NAME:
                            others.append(p)

                    with network_lock:
                        remote_players = others


                elif msg_type == "chat":

                    add_chat(
                        msg.get("name", "Player"),
                        msg.get("message", "")
                    )


                elif msg_type == "announcement":

                    kind = msg.get("kind", "SERVER")
                    text = msg.get("message", "")

                    show_message(
                        kind + ": " + text,
                        240
                    )


                elif msg_type == "kicked":

                    show_message(
                        msg.get("message", "You were kicked"),
                        300
                    )

                    connected = False


                elif msg_type == "banned":

                    show_message(
                        msg.get("message", "You were banned"),
                        300
                    )

                    connected = False


                elif msg_type == "rejected":

                    show_message(
                        msg.get("message", "Connection rejected"),
                        300
                    )

                    connected = False


        except Exception:

            connected = False
            break


def connect_server():

    global sock
    global connected

    try:

        sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        sock.connect(
            (SERVER_HOST, 5050)
        )

        connected = True

        send_net({
            "type": "join",
            "name": PLAYER_NAME
        })

        threading.Thread(
            target=network_reader,
            daemon=True
        ).start()

        return True

    except Exception as e:

        print("Could not connect:", e)

        connected = False
        return False


def person(px, py, name, color, owner=False):

    px = int(px)
    py = int(py)

    # head
    pygame.draw.circle(
        screen,
        (235, 190, 150),
        (px, py - 25),
        12
    )

    # body
    pygame.draw.line(
        screen,
        color,
        (px, py - 12),
        (px, py + 22),
        8
    )

    # arms
    pygame.draw.line(
        screen,
        color,
        (px, py),
        (px - 18, py + 10),
        5
    )

    pygame.draw.line(
        screen,
        color,
        (px, py),
        (px + 18, py + 10),
        5
    )

    # legs
    pygame.draw.line(
        screen,
        color,
        (px, py + 20),
        (px - 12, py + 45),
        6
    )

    pygame.draw.line(
        screen,
        color,
        (px, py + 20),
        (px + 12, py + 45),
        6
    )

    name_text = font.render(
        name,
        True,
        (255, 255, 255)
    )

    screen.blit(
        name_text,
        (
            px - name_text.get_width() // 2,
            py - 62
        )
    )

    if owner:

        owner_text = small.render(
            "OWNER",
            True,
            (255, 215, 0)
        )

        screen.blit(
            owner_text,
            (
                px - owner_text.get_width() // 2,
                py - 82
            )
        )


def draw_tree(tx, ty):

    pygame.draw.rect(
        screen,
        (105, 70, 35),
        (tx - 7, ty, 14, 36)
    )

    pygame.draw.circle(
        screen,
        (40, 135, 60),
        (tx, ty - 10),
        29
    )


def draw_bench(bx, by):

    pygame.draw.rect(
        screen,
        (130, 80, 40),
        (bx, by, 90, 14),
        border_radius=4
    )

    pygame.draw.rect(
        screen,
        (130, 80, 40),
        (bx + 8, by + 14, 8, 18)
    )

    pygame.draw.rect(
        screen,
        (130, 80, 40),
        (bx + 72, by + 14, 8, 18)
    )


def enter_club():

    global scene
    global x
    global y

    scene = "club"
    x = 600
    y = 545

    if music_ready:
        pygame.mixer.music.play(-1)


def exit_club():

    global scene
    global x
    global y

    scene = "outside"
    x = 600
    y = 350

    if music_ready:
        pygame.mixer.music.stop()


def draw_outside():

    screen.fill(
        (45, 135, 70)
    )

    # paths
    pygame.draw.rect(
        screen,
        (150, 150, 150),
        (535, 80, 130, 570)
    )

    pygame.draw.rect(
        screen,
        (150, 150, 150),
        (120, 420, 960, 100)
    )

    # building
    pygame.draw.rect(
        screen,
        (75, 85, 110),
        (390, 105, 420, 210),
        border_radius=12
    )

    # door
    pygame.draw.rect(
        screen,
        (120, 80, 50),
        outside_door
    )

    sign = huge.render(
        "HANGOUT CLUB",
        True,
        (255, 255, 255)
    )

    screen.blit(
        sign,
        (
            600 - sign.get_width() // 2,
            135
        )
    )

    # windows
    pygame.draw.rect(
        screen,
        (110, 190, 240),
        (430, 190, 80, 55),
        border_radius=5
    )

    pygame.draw.rect(
        screen,
        (110, 190, 240),
        (690, 190, 80, 55),
        border_radius=5
    )

    # fountain
    pygame.draw.circle(
        screen,
        (180, 180, 180),
        (600, 420),
        70
    )

    pygame.draw.circle(
        screen,
        (80, 170, 230),
        (600, 420),
        55
    )

    pygame.draw.circle(
        screen,
        (210, 210, 210),
        (600, 420),
        16
    )

    # benches
    draw_bench(180, 350)
    draw_bench(900, 350)

    # trees
    draw_tree(130, 190)
    draw_tree(250, 150)
    draw_tree(950, 150)
    draw_tree(1070, 190)

    draw_tree(150, 570)
    draw_tree(300, 585)
    draw_tree(850, 585)

    # spawn
    pygame.draw.circle(
        screen,
        (70, 180, 250),
        (600, 590),
        60,
        4
    )

    spawn = small.render(
        "SPAWN",
        True,
        (255, 255, 255)
    )

    screen.blit(
        spawn,
        (
            600 - spawn.get_width() // 2,
            615
        )
    )


def draw_club():

    screen.fill(
        (12, 10, 25)
    )

    pygame.draw.rect(
        screen,
        (30, 25, 55),
        (40, 90, 1120, 540),
        border_radius=20
    )

    t = time.time()

    lights = [
        (255, 50, 180),
        (70, 160, 255),
        (140, 70, 255),
        (30, 255, 180),
        (255, 210, 40)
    ]

    title = huge.render(
        "HANGOUT CLUB - NIGHT CLUB",
        True,
        (255, 80, 220)
    )

    screen.blit(
        title,
        (
            600 - title.get_width() // 2,
            30
        )
    )

    # disco ball
    pygame.draw.circle(
        screen,
        (210, 210, 225),
        (600, 120),
        28
    )

    pygame.draw.circle(
        screen,
        (255, 255, 255),
        (590, 110),
        6
    )

    for i in range(10):

        angle = t * 1.4 + i * 0.7

        ex = 600 + int(
            math.cos(angle) * 500
        )

        ey = 120 + int(
            math.sin(angle) * 420
        )

        pygame.draw.line(
            screen,
            lights[i % len(lights)],
            (600, 120),
            (ex, ey),
            2
        )

    # DJ booth
    pygame.draw.rect(
        screen,
        (25, 25, 35),
        (420, 150, 360, 85),
        border_radius=12
    )

    pygame.draw.rect(
        screen,
        (255, 50, 180),
        (430, 160, 340, 65),
        3,
        border_radius=10
    )

    dj = big.render(
        "DJ BOOTH",
        True,
        (255, 255, 255)
    )

    screen.blit(
        dj,
        (
            600 - dj.get_width() // 2,
            175
        )
    )

    # dance floor
    floor_x = 355
    floor_y = 275
    tile = 55

    for row in range(4):

        for col in range(9):

            color_index = (
                row
                + col
                + int(t * 3)
            ) % len(lights)

            pygame.draw.rect(
                screen,
                lights[color_index],
                (
                    floor_x + col * tile,
                    floor_y + row * tile,
                    tile - 4,
                    tile - 4
                ),
                border_radius=5
            )

    dance = font.render(
        "DANCE FLOOR",
        True,
        (255, 255, 255)
    )

    screen.blit(
        dance,
        (
            600 - dance.get_width() // 2,
            495
        )
    )

    # couches
    pygame.draw.rect(
        screen,
        (100, 40, 100),
        (70, 210, 210, 70),
        border_radius=22
    )

    pygame.draw.rect(
        screen,
        (100, 40, 100),
        (70, 330, 210, 70),
        border_radius=22
    )

    # snack / juice lounge
    pygame.draw.rect(
        screen,
        (75, 50, 30),
        (930, 190, 220, 220),
        border_radius=12
    )

    juice = font.render(
        "JUICE BAR",
        True,
        (255, 255, 255)
    )

    screen.blit(
        juice,
        (
            1040 - juice.get_width() // 2,
            205
        )
    )

    pygame.draw.rect(
        screen,
        (145, 85, 45),
        (945, 255, 190, 30),
        border_radius=7
    )

    # OWNER VIP
    pygame.draw.rect(
        screen,
        (55, 35, 90),
        (65, 455, 245, 120),
        border_radius=15
    )

    pygame.draw.rect(
        screen,
        (255, 215, 0),
        (65, 455, 245, 120),
        4,
        border_radius=15
    )

    vip = font.render(
        "OWNER VIP LOUNGE",
        True,
        (255, 215, 0)
    )

    screen.blit(
        vip,
        (
            187 - vip.get_width() // 2,
            470
        )
    )

    # exit
    pygame.draw.rect(
        screen,
        (120, 80, 50),
        inside_exit
    )

    exit_text = small.render(
        "EXIT - E / CLICK / TAP",
        True,
        (255, 255, 255)
    )

    screen.blit(
        exit_text,
        (
            600 - exit_text.get_width() // 2,
            595
        )
    )


def draw_chat():

    pygame.draw.rect(
        screen,
        (15, 20, 30),
        (20, 430, 330, 165),
        border_radius=10
    )

    title = small.render(
        "CHAT - press T",
        True,
        (180, 200, 255)
    )

    screen.blit(
        title,
        (35, 440)
    )

    yy = 470

    with network_lock:
        lines = list(chat_messages)

    for line in lines:

        msg = small.render(
            line[:44],
            True,
            (255, 255, 255)
        )

        screen.blit(
            msg,
            (35, yy)
        )

        yy += 20


def draw_status():

    color = (
        (120, 255, 150)
        if connected
        else
        (255, 120, 120)
    )

    text = (
        "SERVER: ONLINE"
        if connected
        else
        "SERVER: OFFLINE"
    )

    status = small.render(
        text,
        True,
        color
    )

    screen.blit(
        status,
        (20, 20)
    )

    voice = small.render(
        "VOICE: COMING SOON [V]",
        True,
        (220, 200, 255)
    )

    screen.blit(
        voice,
        (930, 30)
    )


connect_server()

running = True
last_send = 0

while running:

    for event in pygame.event.get():

        if event.type == pygame.QUIT:

            running = False


        if event.type == pygame.KEYDOWN:

            if typing_chat:

                if event.key == pygame.K_RETURN:

                    text = chat_input.strip()

                    if text:

                        send_net({
                            "type": "chat",
                            "message": text
                        })

                    chat_input = ""
                    typing_chat = False


                elif event.key == pygame.K_ESCAPE:

                    chat_input = ""
                    typing_chat = False


                elif event.key == pygame.K_BACKSPACE:

                    chat_input = chat_input[:-1]


                elif event.unicode:

                    if len(chat_input) < 120:
                        chat_input += event.unicode


            elif typing_admin:

                if event.key == pygame.K_RETURN:

                    text = admin_input.strip()

                    if text:

                        send_net({
                            "type": "admin",
                            "command": text
                        })

                    admin_input = ""
                    typing_admin = False


                elif event.key == pygame.K_ESCAPE:

                    admin_input = ""
                    typing_admin = False


                elif event.key == pygame.K_BACKSPACE:

                    admin_input = admin_input[:-1]


                elif event.unicode:

                    if len(admin_input) < 120:
                        admin_input += event.unicode


            else:

                if event.key == pygame.K_t:

                    typing_chat = True
                    chat_input = ""


                elif event.key == pygame.K_SLASH:

                    if is_owner:

                        typing_admin = True
                        admin_input = "/"

                    else:

                        show_message(
                            "OWNER ONLY",
                            120
                        )


                elif event.key == pygame.K_v:

                    voice_message = (
                        "VOICE CHAT WILL BE ADDED LATER"
                    )

                    voice_timer = 180


                elif event.key == pygame.K_e:

                    if scene == "outside":

                        if 520 < x < 680 and 220 < y < 390:
                            enter_club()

                    else:

                        if 500 < x < 700 and y > 555:
                            exit_club()


        if event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 1:

                mx, my = event.pos

                if (
                    scene == "outside"
                    and outside_door.collidepoint(mx, my)
                ):

                    enter_club()

                elif (
                    scene == "club"
                    and inside_exit.collidepoint(mx, my)
                ):

                    exit_club()


        if event.type == pygame.FINGERDOWN:

            tx = int(
                event.x * WIDTH
            )

            ty = int(
                event.y * HEIGHT
            )

            if (
                scene == "outside"
                and outside_door.collidepoint(tx, ty)
            ):

                enter_club()

            elif (
                scene == "club"
                and inside_exit.collidepoint(tx, ty)
            ):

                exit_club()


    if not typing_chat and not typing_admin:

        keys = pygame.key.get_pressed()

        if keys[pygame.K_w]:
            y -= 5

        if keys[pygame.K_s]:
            y += 5

        if keys[pygame.K_a]:
            x -= 5

        if keys[pygame.K_d]:
            x += 5


    if scene == "outside":

        x = max(
            30,
            min(1170, x)
        )

        y = max(
            90,
            min(645, y)
        )

        draw_outside()

    else:

        x = max(
            40,
            min(1160, x)
        )

        y = max(
            100,
            min(625, y)
        )

        draw_club()


    with network_lock:
        others = list(remote_players)


    for p in others:

        if p.get("scene") == scene:

            remote_owner = bool(
                p.get("owner", False)
            )

            person(
                p.get("x", 600),
                p.get("y", 560),
                p.get("name", "Player"),
                (220, 70, 70),
                remote_owner
            )


    person(
        x,
        y,
        PLAYER_NAME,
        (40, 120, 255),
        is_owner
    )


    draw_chat()
    draw_status()


    if announcement_timer > 0:

        announcement_timer -= 1

        pygame.draw.rect(
            screen,
            (15, 20, 30),
            (180, 20, 840, 60),
            border_radius=12
        )

        msg = big.render(
            announcement[:55],
            True,
            (255, 255, 255)
        )

        screen.blit(
            msg,
            (
                600 - msg.get_width() // 2,
                37
            )
        )


    if voice_timer > 0:

        voice_timer -= 1

        vm = small.render(
            voice_message,
            True,
            (255, 255, 255)
        )

        screen.blit(
            vm,
            (
                600 - vm.get_width() // 2,
                95
            )
        )


    if typing_chat:

        pygame.draw.rect(
            screen,
            (15, 20, 30),
            (150, 625, 900, 55),
            border_radius=12
        )

        txt = font.render(
            "CHAT: " + chat_input,
            True,
            (255, 255, 255)
        )

        screen.blit(
            txt,
            (170, 642)
        )


    if typing_admin:

        pygame.draw.rect(
            screen,
            (35, 25, 10),
            (150, 625, 900, 55),
            border_radius=12
        )

        txt = font.render(
            "OWNER COMMAND: " + admin_input,
            True,
            (255, 215, 0)
        )

        screen.blit(
            txt,
            (170, 642)
        )


    now = pygame.time.get_ticks()

    if connected and now - last_send >= 50:

        send_net({
            "type": "move",
            "x": x,
            "y": y,
            "scene": scene
        })

        last_send = now


    pygame.display.flip()
    clock.tick(60)


try:

    if sock:
        sock.close()

except:
    pass

pygame.quit()
