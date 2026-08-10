import pygame
import math
import time

pygame.init()

screen = pygame.display.set_mode((1200,700))
pygame.display.set_caption("Hangout Club")
clock = pygame.time.Clock()

x, y = 600, 560
scene = "outside"

font = pygame.font.Font(None,28)
small = pygame.font.Font(None,22)
big = pygame.font.Font(None,42)
title_font = pygame.font.Font(None,52)

players = []
banned = set()

typing_admin = False
typing_chat = False

command = ""
chat_input = ""
chat_messages = []

announcement = ""
announcement_timer = 0

voice_enabled = False
voice_message = ""
voice_timer = 0

outside_door = pygame.Rect(565,235,70,80)
inside_exit = pygame.Rect(525,585,150,45)


def person(px, py, color, name, owner=False):

    pygame.draw.circle(screen,(235,190,150),(int(px),int(py-25)),12)
    pygame.draw.line(screen,color,(int(px),int(py-12)),(int(px),int(py+22)),8)
    pygame.draw.line(screen,color,(int(px),int(py)),(int(px-18),int(py+10)),5)
    pygame.draw.line(screen,color,(int(px),int(py)),(int(px+18),int(py+10)),5)
    pygame.draw.line(screen,color,(int(px),int(py+20)),(int(px-12),int(py+45)),6)
    pygame.draw.line(screen,color,(int(px),int(py+20)),(int(px+12),int(py+45)),6)

    tag = font.render(name,True,(255,255,255))
    screen.blit(tag,(px-tag.get_width()//2,py-62))

    if owner:
        own = small.render("OWNER",True,(255,215,0))
        screen.blit(own,(px-own.get_width()//2,py-82))


def find_player(name):

    for p in players:
        if p["name"].lower() == name.lower():
            return p

    return None


def run_command(text):

    global announcement
    global announcement_timer
    global players

    parts = text.strip().split(" ",1)

    cmd = parts[0].lower()
    value = parts[1].strip() if len(parts) > 1 else ""

    if cmd == "/announce":
        announcement = "SERVER: " + value
        announcement_timer = 240

    elif cmd == "/global":
        announcement = "GLOBAL: " + value
        announcement_timer = 240

    elif cmd == "/kick":
        player = find_player(value)

        if player:
            players.remove(player)
            announcement = value + " was kicked."
        else:
            announcement = "That player is not connected."

        announcement_timer = 180

    elif cmd == "/ban":
        banned.add(value.lower())

        player = find_player(value)

        if player:
            players.remove(player)

        announcement = value + " was banned."
        announcement_timer = 180

    elif cmd == "/unban":
        banned.discard(value.lower())
        announcement = value + " was unbanned."
        announcement_timer = 180

    elif cmd == "/players":

        if players:
            names = ", ".join(p["name"] for p in players)
            announcement = "ONLINE: " + names
        else:
            announcement = "No other real players connected."

        announcement_timer = 180

    else:
        announcement = "Unknown admin command."
        announcement_timer = 180


def add_chat_message(name, message):

    chat_messages.append(name + ": " + message)

    if len(chat_messages) > 6:
        chat_messages.pop(0)


def draw_tree(tx,ty):

    pygame.draw.rect(screen,(100,65,35),(tx-7,ty,14,35))
    pygame.draw.circle(screen,(40,130,60),(tx,ty-10),28)


def draw_bench(bx,by):

    pygame.draw.rect(screen,(130,80,40),(bx,by,90,14),border_radius=4)
    pygame.draw.rect(screen,(130,80,40),(bx+8,by+14,8,18))
    pygame.draw.rect(screen,(130,80,40),(bx+72,by+14,8,18))


def enter_club():

    global scene
    global x
    global y

    scene = "club"
    x, y = 600, 550


def exit_club():

    global scene
    global x
    global y

    scene = "outside"
    x, y = 600, 350


running = True

while running:

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if typing_admin:

                if event.key == pygame.K_RETURN:
                    run_command(command)
                    command = ""
                    typing_admin = False

                elif event.key == pygame.K_ESCAPE:
                    command = ""
                    typing_admin = False

                elif event.key == pygame.K_BACKSPACE:
                    command = command[:-1]

                else:
                    if event.unicode:
                        command += event.unicode


            elif typing_chat:

                if event.key == pygame.K_RETURN:

                    if chat_input.strip():
                        add_chat_message("Lucas", chat_input.strip())

                    chat_input = ""
                    typing_chat = False

                elif event.key == pygame.K_ESCAPE:

                    chat_input = ""
                    typing_chat = False

                elif event.key == pygame.K_BACKSPACE:

                    chat_input = chat_input[:-1]

                else:

                    if event.unicode:
                        chat_input += event.unicode


            else:

                if event.key == pygame.K_SLASH:
                    typing_admin = True
                    command = "/"

                elif event.key == pygame.K_t:
                    typing_chat = True
                    chat_input = ""

                elif event.key == pygame.K_v:

                    voice_message = "VOICE CHAT OFFLINE - multiplayer needed"
                    voice_timer = 180

                elif event.key == pygame.K_e:

                    if scene == "outside" and 530 < x < 670 and 250 < y < 390:
                        enter_club()

                    elif scene == "club" and 525 < x < 675 and y > 575:
                        exit_club()


        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            mx, my = event.pos

            if scene == "outside" and outside_door.collidepoint(mx,my):
                enter_club()

            elif scene == "club" and inside_exit.collidepoint(mx,my):
                exit_club()


        if event.type == pygame.FINGERDOWN:

            tx = int(event.x * 1200)
            ty = int(event.y * 700)

            if scene == "outside" and outside_door.collidepoint(tx,ty):
                enter_club()

            elif scene == "club" and inside_exit.collidepoint(tx,ty):
                exit_club()


    if not typing_admin and not typing_chat:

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

        x = max(30,min(1170,x))
        y = max(90,min(645,y))

        screen.fill((45,135,70))

        pygame.draw.rect(screen,(150,150,150),(535,80,130,570))
        pygame.draw.rect(screen,(150,150,150),(120,420,960,100))

        pygame.draw.rect(
            screen,
            (75,85,110),
            (390,105,420,210),
            border_radius=12
        )

        pygame.draw.rect(screen,(120,80,50),outside_door)

        sign = title_font.render("HANGOUT CLUB",True,(255,255,255))
        screen.blit(sign,(600-sign.get_width()//2,135))

        pygame.draw.rect(screen,(110,190,240),(430,190,80,55),border_radius=5)
        pygame.draw.rect(screen,(110,190,240),(690,190,80,55),border_radius=5)

        pygame.draw.circle(screen,(180,180,180),(600,420),70)
        pygame.draw.circle(screen,(80,170,230),(600,420),55)
        pygame.draw.circle(screen,(210,210,210),(600,420),16)

        draw_bench(180,350)
        draw_bench(900,350)

        draw_tree(130,190)
        draw_tree(250,150)
        draw_tree(950,150)
        draw_tree(1070,190)
        draw_tree(150,570)
        draw_tree(300,585)
        draw_tree(850,585)


    else:

        x = max(40,min(1160,x))
        y = max(100,min(630,y))

        screen.fill((12,10,25))

        pygame.draw.rect(
            screen,
            (30,25,55),
            (40,90,1120,540),
            border_radius=20
        )

        t = time.time()

        colors = [
            (255,50,180),
            (70,160,255),
            (140,70,255),
            (30,255,180),
            (255,210,40)
        ]

        # DISCO BALL
        pygame.draw.circle(screen,(200,200,220),(600,120),28)
        pygame.draw.circle(screen,(255,255,255),(592,112),6)

        for i in range(10):
            ang = t * 1.5 + i * 0.7
            ex = 600 + int(math.cos(ang) * 500)
            ey = 120 + int(math.sin(ang) * 420)

            pygame.draw.line(
                screen,
                colors[i % len(colors)],
                (600,120),
                (ex,ey),
                2
            )

        # DJ BOOTH
        pygame.draw.rect(
            screen,
            (25,25,35),
            (420,150,360,85),
            border_radius=12
        )

        pygame.draw.rect(
            screen,
            (255,50,180),
            (430,160,340,65),
            3,
            border_radius=10
        )

        dj = big.render("DJ BOOTH",True,(255,255,255))
        screen.blit(dj,(600-dj.get_width()//2,175))

        # DANCE FLOOR
        floor_x = 355
        floor_y = 275
        tile = 55

        for row in range(4):
            for col in range(9):

                index = (
                    row +
                    col +
                    int(t * 3)
                ) % len(colors)

                pygame.draw.rect(
                    screen,
                    colors[index],
                    (
                        floor_x + col*tile,
                        floor_y + row*tile,
                        tile-4,
                        tile-4
                    ),
                    border_radius=5
                )

        dance = font.render(
            "DANCE FLOOR",
            True,
            (255,255,255)
        )

        screen.blit(
            dance,
            (
                600-dance.get_width()//2,
                490
            )
        )

        # LEFT COUCHES
        pygame.draw.rect(
            screen,
            (100,40,100),
            (70,210,210,70),
            border_radius=22
        )

        pygame.draw.rect(
            screen,
            (100,40,100),
            (70,330,210,70),
            border_radius=22
        )

        # BAR
        pygame.draw.rect(
            screen,
            (85,45,25),
            (930,190,220,220),
            border_radius=12
        )

        bar_text = font.render(
            "BAR",
            True,
            (255,255,255)
        )

        screen.blit(
            bar_text,
            (
                1040-bar_text.get_width()//2,
                205
            )
        )

        pygame.draw.rect(
            screen,
            (145,85,45),
            (945,255,190,30),
            border_radius=7
        )

        for sy in [310,360]:
            for sx in [975,1040,1105]:

                pygame.draw.circle(
                    screen,
                    (180,80,100),
                    (sx,sy),
                    15
                )

                pygame.draw.line(
                    screen,
                    (180,180,180),
                    (sx,sy+15),
                    (sx,sy+35),
                    4
                )

        # OWNER VIP LOUNGE
        pygame.draw.rect(
            screen,
            (55,35,90),
            (65,455,245,120),
            border_radius=15
        )

        pygame.draw.rect(
            screen,
            (255,215,0),
            (65,455,245,120),
            4,
            border_radius=15
        )

        vip = font.render(
            "OWNER VIP LOUNGE",
            True,
            (255,215,0)
        )

        screen.blit(
            vip,
            (
                187-vip.get_width()//2,
                470
            )
        )

        pygame.draw.rect(
            screen,
            (120,60,120),
            (95,515,185,40),
            border_radius=15
        )

        pygame.draw.rect(screen,(120,80,50),inside_exit)

        exit_text = small.render(
            "EXIT - E / CLICK / TAP",
            True,
            (255,255,255)
        )

        screen.blit(
            exit_text,
            (600-exit_text.get_width()//2,600)
        )

        title = title_font.render(
            "HANGOUT CLUB - NIGHT CLUB",
            True,
            (255,80,220)
        )

        screen.blit(
            title,
            (600-title.get_width()//2,35)
        )


    for p in players:

        person(
            p["x"],
            p["y"],
            p["color"],
            p["name"]
        )


    person(
        x,
        y,
        (40,120,255),
        "Lucas",
        True
    )


    # CHAT WINDOW
    pygame.draw.rect(
        screen,
        (15,20,30),
        (20,430,330,165),
        border_radius=10
    )

    chat_title = small.render(
        "CHAT - press T",
        True,
        (180,200,255)
    )

    screen.blit(chat_title,(35,440))

    yy = 470

    for line in chat_messages:

        msg = small.render(
            line,
            True,
            (255,255,255)
        )

        screen.blit(msg,(35,yy))
        yy += 20


    # VOICE STATUS
    pygame.draw.rect(
        screen,
        (15,20,30),
        (930,20,245,45),
        border_radius=10
    )

    voice_text = small.render(
        "VOICE: OFFLINE  [V]",
        True,
        (255,180,180)
    )

    screen.blit(voice_text,(950,34))


    if voice_timer > 0:

        voice_timer -= 1

        vm = small.render(
            voice_message,
            True,
            (255,255,255)
        )

        screen.blit(
            vm,
            (600-vm.get_width()//2,90)
        )


    # ANNOUNCEMENT
    if announcement_timer > 0:

        announcement_timer -= 1

        pygame.draw.rect(
            screen,
            (15,20,30),
            (200,20,800,60),
            border_radius=12
        )

        msg = big.render(
            announcement,
            True,
            (255,255,255)
        )

        screen.blit(
            msg,
            (600-msg.get_width()//2,37)
        )


    # ADMIN BAR
    if typing_admin:

        pygame.draw.rect(
            screen,
            (15,20,30),
            (150,625,900,55),
            border_radius=12
        )

        txt = font.render(
            command,
            True,
            (255,255,255)
        )

        screen.blit(txt,(170,642))


    # CHAT INPUT
    if typing_chat:

        pygame.draw.rect(
            screen,
            (15,20,30),
            (150,625,900,55),
            border_radius=12
        )

        txt = font.render(
            "CHAT: " + chat_input,
            True,
            (255,255,255)
        )

        screen.blit(txt,(170,642))


    pygame.display.flip()
    clock.tick(60)


pygame.quit()
