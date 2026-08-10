import asyncio
import json
import os
import hmac
from websockets.asyncio.server import serve

HOST = "0.0.0.0"
PORT = int(__import__("os").environ.get("PORT", "5051"))
OWNER_TOKEN = os.environ.get("OWNER_TOKEN", "")

players = {}
banned_names = set()


def player_list():
    return list(players.values())


async def send_json(ws, data):
    try:
        await ws.send(json.dumps(data))
        return True
    except:
        return False


async def broadcast(data):
    message = json.dumps(data)

    for ws in list(players):
        try:
            await ws.send(message)
        except:
            pass


async def broadcast_players():
    await broadcast({
        "type": "players",
        "players": player_list()
    })


async def admin_command(ws, command):

    player = players.get(ws)

    if not player:
        return

    if not player.get("owner"):
        await send_json(ws, {
            "type": "notice",
            "message": "OWNER ONLY"
        })
        return

    parts = command.strip().split(" ", 1)

    cmd = parts[0].lower()
    value = parts[1].strip() if len(parts) > 1 else ""

    if cmd == "/allplayers":

        online = [
            p["name"]
            for p in players.values()
        ]

        await send_json(ws, {
            "type": "notice",
            "message": "ONLINE (" + str(len(online)) + "): " + (
                ", ".join(online)
                if online
                else "Nobody"
            )
        })

    elif cmd == "/shutdown":

        if value.upper() != "CONFIRM":

            await send_json(ws, {
                "type": "notice",
                "message": "TYPE /shutdown CONFIRM"
            })

            return

        await broadcast({
            "type": "notice",
            "message": "SERVER SHUTTING DOWN"
        })

        await asyncio.sleep(1)

        os._exit(0)

    elif cmd == "/players":

        names = [p["name"] for p in players.values()]

        await send_json(ws, {
            "type": "notice",
            "message": "ONLINE: " + ", ".join(names)
        })

    elif cmd in ("/announce", "/global"):

        if value:
            await broadcast({
                "type": "notice",
                "message": value
            })

    elif cmd in ("/kick", "/ban"):

        target_ws = None
        target = None

        for other_ws, other in list(players.items()):

            if other["name"].lower() == value.lower():
                target_ws = other_ws
                target = other
                break

        if target_ws is None:

            await send_json(ws, {
                "type": "notice",
                "message": "PLAYER NOT FOUND"
            })

            return

        if target.get("owner"):

            await send_json(ws, {
                "type": "notice",
                "message": "CAN'T REMOVE OWNER"
            })

            return

        if cmd == "/ban":
            banned_names.add(target["name"].lower())

        await send_json(target_ws, {
            "type": "removed",
            "message": "You were " + (
                "banned"
                if cmd == "/ban"
                else "kicked"
            )
        })

        await target_ws.close()

        players.pop(target_ws, None)

        await broadcast({
            "type": "notice",
            "message": target["name"] + " was removed"
        })

        await broadcast_players()

    elif cmd == "/unban":

        if value:

            banned_names.discard(value.lower())

            await send_json(ws, {
                "type": "notice",
                "message": value + " unbanned"
            })

    else:

        await send_json(ws, {
            "type": "notice",
            "message": "COMMANDS: /allplayers /players /announce /global /kick /ban /unban /shutdown"
        })


async def handler(ws):

    joined = False
    name = "Player"

    try:

        async for raw in ws:

            data = json.loads(raw)

            kind = data.get("type")

            if kind == "join" and not joined:

                requested = str(
                    data.get("name", "Player")
                ).strip()[:20]

                if not requested:
                    requested = "Player"

                if requested.lower() in banned_names:

                    await send_json(ws, {
                        "type": "removed",
                        "message": "You are banned"
                    })

                    await ws.close()

                    return

                used_names = {
                    p["name"].lower()
                    for p in players.values()
                }

                provided_token = str(
                    data.get("owner_token", "")
                )

                owner = (
                    requested.lower() == "lucas"
                    and bool(OWNER_TOKEN)
                    and hmac.compare_digest(
                        provided_token,
                        OWNER_TOKEN
                    )
                )

                if owner:

                    old_owners = [
                        old_ws
                        for old_ws, old_player in list(players.items())
                        if old_player.get("owner")
                    ]

                    for old_ws in old_owners:
                        players.pop(old_ws, None)

                        try:
                            await send_json(old_ws, {
                                "type": "removed",
                                "message": "OWNER signed in somewhere else"
                            })
                            await old_ws.close()
                        except:
                            pass

                    requested = "Lucas"
                    used_names.discard("lucas")

                elif requested.lower() == "lucas":

                    requested = "LucasGuest"

                base = requested
                num = 2

                while requested.lower() in used_names:

                    requested = base + str(num)
                    num += 1

                name = requested

                players[ws] = {
                    "name": name,
                    "x": 600,
                    "y": 560,
                    "scene": "outside",
                    "owner": owner
                }

                joined = True

                await send_json(ws, {
                    "type": "welcome",
                    "name": name,
                    "owner": owner
                })

                await broadcast({
                    "type": "notice",
                    "message": name + " joined"
                })

                await broadcast_players()

            elif kind == "move" and joined:

                p = players.get(ws)

                if p:

                    p["x"] = max(
                        30,
                        min(
                            1170,
                            int(data.get("x", p["x"]))
                        )
                    )

                    p["y"] = max(
                        80,
                        min(
                            650,
                            int(data.get("y", p["y"]))
                        )
                    )

                    if data.get("scene") == "club":
                        p["scene"] = "club"
                    else:
                        p["scene"] = "outside"

                    await broadcast_players()

            elif kind == "chat" and joined:

                text = str(
                    data.get("message", "")
                ).strip()[:120]

                if text:

                    await broadcast({
                        "type": "chat",
                        "name": players[ws]["name"],
                        "message": text
                    })

            elif kind == "admin" and joined:

                await admin_command(
                    ws,
                    str(data.get("command", ""))[:120]
                )

    except Exception as e:

        print(name, "disconnected:", e)

    finally:

        if ws in players:

            leaving = players.pop(ws)

            await broadcast({
                "type": "notice",
                "message": leaving["name"] + " left"
            })

            await broadcast_players()


async def main():

    print()
    print("================================")
    print("    HANGOUT CLUB WEB SERVER")
    print("================================")
    print("WebSocket port:", PORT)
    print("Waiting for browser players...")
    print()

    async with serve(
        handler,
        HOST,
        PORT
    ):

        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
