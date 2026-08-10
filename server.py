import socket
import threading
import json

HOST = "0.0.0.0"
PORT = 5050

OWNER_NAME = "lucas"

clients = {}
banned = set()
lock = threading.Lock()


def send(conn, data):
    try:
        conn.sendall((json.dumps(data) + "\n").encode("utf-8"))
        return True
    except:
        return False


def broadcast(data):
    dead = []

    with lock:
        connections = list(clients.keys())

    for conn in connections:
        if not send(conn, data):
            dead.append(conn)

    if dead:
        with lock:
            for conn in dead:
                clients.pop(conn, None)

                try:
                    conn.close()
                except:
                    pass


def send_players():
    with lock:
        people = list(clients.values())

    broadcast({
        "type": "players",
        "players": people
    })


def announcement(text, kind="SERVER"):
    broadcast({
        "type": "announcement",
        "kind": kind,
        "message": text
    })


def handle_admin(conn, msg):
    with lock:
        player = clients.get(conn)

    if not player:
        return

    # IMPORTANT: only Lucas can use admin commands
    if player["name"].lower() != OWNER_NAME:
        send(conn, {
            "type": "announcement",
            "kind": "ERROR",
            "message": "OWNER ONLY"
        })
        return

    command = msg.get("command", "").strip()

    if not command:
        return

    parts = command.split(" ", 1)
    cmd = parts[0].lower()
    value = parts[1].strip() if len(parts) > 1 else ""

    if cmd == "/announce":
        announcement(value, "SERVER")

    elif cmd == "/global":
        announcement(value, "GLOBAL")

    elif cmd == "/players":
        with lock:
            names = [p["name"] for p in clients.values()]

        send(conn, {
            "type": "announcement",
            "kind": "PLAYERS",
            "message": ", ".join(names) if names else "No players online"
        })

    elif cmd == "/kick":
        target_conn = None
        target_name = None

        with lock:
            for c, p in clients.items():
                if p["name"].lower() == value.lower():
                    target_conn = c
                    target_name = p["name"]
                    break

        if target_conn is None:
            send(conn, {
                "type": "announcement",
                "kind": "ERROR",
                "message": "Player not found"
            })
            return

        if target_name.lower() == OWNER_NAME:
            send(conn, {
                "type": "announcement",
                "kind": "ERROR",
                "message": "Cannot kick OWNER"
            })
            return

        send(target_conn, {
            "type": "kicked",
            "message": "You were kicked by the OWNER"
        })

        try:
            target_conn.shutdown(socket.SHUT_RDWR)
        except:
            pass

        try:
            target_conn.close()
        except:
            pass

        announcement(target_name + " was kicked", "ADMIN")

    elif cmd == "/ban":
        target_conn = None
        target_name = value

        if value.lower() == OWNER_NAME:
            send(conn, {
                "type": "announcement",
                "kind": "ERROR",
                "message": "Cannot ban OWNER"
            })
            return

        banned.add(value.lower())

        with lock:
            for c, p in clients.items():
                if p["name"].lower() == value.lower():
                    target_conn = c
                    target_name = p["name"]
                    break

        if target_conn:
            send(target_conn, {
                "type": "banned",
                "message": "You were banned by the OWNER"
            })

            try:
                target_conn.shutdown(socket.SHUT_RDWR)
            except:
                pass

            try:
                target_conn.close()
            except:
                pass

        announcement(target_name + " was banned", "ADMIN")

    elif cmd == "/unban":
        banned.discard(value.lower())

        send(conn, {
            "type": "announcement",
            "kind": "ADMIN",
            "message": value + " was unbanned"
        })

    else:
        send(conn, {
            "type": "announcement",
            "kind": "ERROR",
            "message": "Unknown command"
        })


def handle_client(conn, addr):
    print("Connection from:", addr)

    buffer = ""
    joined = False

    try:
        while True:
            data = conn.recv(4096)

            if not data:
                break

            buffer += data.decode("utf-8")

            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)

                if not line.strip():
                    continue

                msg = json.loads(line)
                msg_type = msg.get("type")

                if msg_type == "join":
                    name = msg.get("name", "Player").strip()

                    if not name:
                        name = "Player"

                    if name.lower() in banned:
                        send(conn, {
                            "type": "banned",
                            "message": "You are banned from this server"
                        })
                        return

                    # Only one player can use the Lucas owner name.
                    if name.lower() == OWNER_NAME:
                        with lock:
                            owner_online = any(
                                p["name"].lower() == OWNER_NAME
                                for p in clients.values()
                            )

                        if owner_online:
                            send(conn, {
                                "type": "rejected",
                                "message": "OWNER is already online"
                            })
                            return

                    with lock:
                        clients[conn] = {
                            "name": name,
                            "x": 600,
                            "y": 560,
                            "scene": "outside",
                            "owner": name.lower() == OWNER_NAME
                        }

                    joined = True

                    print(name, "joined!")
                    send_players()

                    announcement(name + " joined the server", "JOIN")

                elif msg_type == "move" and joined:
                    with lock:
                        if conn in clients:
                            clients[conn]["x"] = msg.get("x", 600)
                            clients[conn]["y"] = msg.get("y", 560)
                            clients[conn]["scene"] = msg.get(
                                "scene",
                                "outside"
                            )

                    send_players()

                elif msg_type == "chat" and joined:
                    with lock:
                        player = clients.get(conn)

                    if player:
                        text = str(msg.get("message", "")).strip()

                        if text:
                            text = text[:120]

                            broadcast({
                                "type": "chat",
                                "name": player["name"],
                                "message": text
                            })

                elif msg_type == "admin" and joined:
                    handle_admin(conn, msg)

    except Exception as e:
        print("Client disconnected:", e)

    finally:
        with lock:
            player = clients.pop(conn, None)

        try:
            conn.close()
        except:
            pass

        if player:
            print(player["name"], "left.")
            announcement(player["name"] + " left the server", "LEAVE")

        send_players()


server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

server.setsockopt(
    socket.SOL_SOCKET,
    socket.SO_REUSEADDR,
    1
)

server.bind((HOST, PORT))
server.listen()

print()
print("================================")
print("      HANGOUT CLUB SERVER")
print("================================")
print("Port:", PORT)
print("OWNER: Lucas")
print("Waiting for REAL players...")
print()

while True:
    conn, addr = server.accept()

    threading.Thread(
        target=handle_client,
        args=(conn, addr),
        daemon=True
    ).start()
