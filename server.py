import asyncio
import json
import random
from player import Player
from item import Item

HOST = "0.0.0.0"
PORT = 50007

state_lock = asyncio.Lock()

# client_id -> {"name": str, "player": Player, "writer": StreamWriter}
connected_players = {}
next_player_num = 1

# trade_id -> pending trade information
pending_trades = {}
next_trade_id = 1

# Shared win/loss state: None, "won", or "lost"
game_outcome = None
outcome_reason = ""
chat_log = []

item_data = {
    "small_health_potion": Item("Small Health Potion", "Restores 10 health.", "healing", 10),
    "health_potion": Item("Health Potion", "Restores 25 health.", "healing", 25),
    "greater_health_potion": Item("Greater Health Potion", "Restores 50 health.", "healing", 50),
    "mystery_potion": Item("Mystery Potion", "Randomly restores 10 to 50 health.", "random_healing", 0),
    "sword": Item("Sword", "A sharp sword that increases damage.", "weapon", 5),
    "attack_talisman": Item("Attack Talisman", "Increases attack damage by 10.", "weapon", 10),
    "health_talisman": Item("Health Talisman", "Increases maximum health by 25.", "max_health", 25),
}

initial_room_items = {
    "lounge": ["health_potion", "attack_talisman"],
    "kitchen": ["small_health_potion", "mystery_potion"],
    "bedroom": ["sword", "small_health_potion"],
    "bathroom": ["greater_health_potion", "mystery_potion"],
    "dining_room": ["attack_talisman"],
    "closet": ["small_health_potion", "sword"],
    "library": ["health_potion", "greater_health_potion"],
    "theatre": ["mystery_potion", "health_talisman"],
}

room_items = {room: list(items) for room, items in initial_room_items.items()}

# Mansion room connections
rooms = {
    "entrance": {"north": "foyer"},
    "foyer": {
        "north": "lounge",
        "south": "entrance",
        "east": "kitchen",
        "west": "bedroom",
    },
    "lounge": {
        "north": "bathroom",
        "south": "foyer",
    },
    "kitchen": {
        "east": "dining_room",
        "west": "foyer",
    },
    "bedroom": {
        "east": "foyer",
        "west": "closet",
    },
    "bathroom": {
        "north": "dark_room",
        "south": "lounge",
    },
    "dining_room": {
        "north": "library",
        "south": "theatre",
        "east": "office",
        "west": "kitchen",
    },
    "closet": {
        "east": "bedroom",
    },
    "dark_room": {
        "south": "bathroom",
    },
    "library": {
        "north": "tunnel",
        "south": "dining_room",
    },
    "theatre": {
        "north": "dining_room",
    },
    "office": {
        "west": "dining_room",
    },
    "tunnel": {
        "south": "library",
    },
}

def _reset_shared_world_unlocked():
    global room_items, game_outcome, outcome_reason, chat_log
    room_items = {room: list(items) for room, items in initial_room_items.items()}
    game_outcome = None
    outcome_reason = ""
    chat_log = []
    pending_trades.clear()
    for entry in connected_players.values():
        entry["player"] = Player()

def _shared_snapshot_unlocked():
    players_summary = []
    for pid, info in connected_players.items():
        p = info["player"]
        players_summary.append(
            {
                "id": pid,
                "name": info["name"],
                "room": p.current_room,
                "health": p.health,
                "max_health": p.max_health,
                "attack_damage": p.attack_damage,
                "inventory_count": p.inventory.count_items(),
            }
        )
    return {
        "game_outcome": game_outcome,
        "outcome_reason": outcome_reason,
        "players": players_summary,
        "room_items": {room: list(items) for room, items in room_items.items() if items},
        "recent_chat": chat_log[-10:],
    }

async def process_action(client_id, message):
    """Processes one client's requested action under state_lock."""
    global game_outcome, outcome_reason, next_trade_id
    action = message.get("action") or message.get("command")
    async with state_lock:
        if client_id not in connected_players:
            return {"success": False, "message": "Player session not found."}

        session = connected_players[client_id]
        player = session["player"]
        player_name = session["name"]

        if action == "reset_game":
            _reset_shared_world_unlocked()
            return {
                "success": True,
                "message": "Shared game world reset.",
                "shared_state": _shared_snapshot_unlocked(),
            }

        if action == "status":
            return {
                "success": True,
                "name": player_name,
                "health": player.health,
                "attack_damage": player.attack_damage,
                "room": player.current_room,
                "available_directions": list(rooms[player.current_room].keys()),
                "visited_rooms": list(player.visited_rooms),
                "inventory": [item.name for item in player.inventory.items],
                "shared_state": _shared_snapshot_unlocked(),
            }

        if action == "shared_state":
            return {
                "success": True,
                "shared_state": _shared_snapshot_unlocked(),
            }

        if action == "chat":
            text = str(message.get("text", "")).strip()
            if not text:
                return {"success": False, "message": "Chat message cannot be empty."}
            entry = f"{player_name}: {text}"
            chat_log.append(entry)
            return {
                "success": True,
                "message": "Message sent.",
                "recent_chat": chat_log[-10:],
            }

        # Block gameplay mutations once the shared game has ended (except reset/status/chat)
        if game_outcome is not None and action in {"move", "undo", "pickup", "use_item", "trade_offer", "trade_accept", "trade_decline"}:
            return {
                "success": False,
                "message": f"Game is already over ({game_outcome}): {outcome_reason}. Choose Reset shared game to play again.",
                "shared_state": _shared_snapshot_unlocked(),
            }

        if action == "move":
            direction = str(message.get("direction", "")).strip().lower()
            current_room_exits = rooms[player.current_room]
            if direction not in current_room_exits:
                return {
                    "success": False,
                    "message": "You cannot move in that direction.",
                }
            new_room = current_room_exits[direction]
            player.move_to(new_room)
            msg = f"{player_name} moved {direction} to {new_room}."
            if new_room in ("office", "dark_room"):
                game_outcome = "lost"
                outcome_reason = f"{player_name} entered trap room '{new_room}'. Shared team loses!"
                msg += f" TRAP! {outcome_reason}"
            elif new_room == "tunnel":
                game_outcome = "won"
                outcome_reason = f"{player_name} reached the 'tunnel' exit. Shared team wins!"
                msg += f" EXIT! {outcome_reason}"
            return {
                "success": True,
                "message": msg,
                "room": new_room,
                "shared_state": _shared_snapshot_unlocked(),
            }

        if action == "undo":
            previous_room = player.undo_move()
            if previous_room is None:
                return {
                    "success": False,
                    "message": "There is no previous move to undo.",
                }
            return {
                "success": True,
                "message": f"{player_name} undid move and returned to {previous_room}.",
                "room": previous_room,
                "shared_state": _shared_snapshot_unlocked(),
            }

        if action == "inventory":
            return {
                "success": True,
                "inventory": [
                    {
                        "name": item.name,
                        "description": item.description,
                        "type": item.item_type,
                        "value": item.value,
                    }
                    for item in player.inventory.items
                ],
            }

        if action == "item_history":
            return {
                "success": True,
                "history": [
                    item.name
                    for item in reversed(player.inventory.item_history.items)
                ],
            }

        if action == "pickup":
            current_room = player.current_room
            available = room_items.get(current_room, [])
            if not available:
                return {
                    "success": False,
                    "message": "There are no items in this room.",
                }
            item_name = available.pop(0)
            item = item_data[item_name]
            player.inventory.add_item(item)
            return {
                "success": True,
                "message": f"{player_name} picked up {item_name}.",
                "item": item_name,
                "shared_state": _shared_snapshot_unlocked(),
            }

        if action == "use_item":
            idx = message.get("index")
            if not isinstance(idx, int) or idx < 0 or idx >= len(player.inventory.items):
                return {
                    "success": False,
                    "message": "Invalid item selection.",
                }
            item = player.inventory.items[idx]
            if item.item_type == "healing" or item.item_type == "random_healing":
                if player.health >= player.max_health:
                    return {
                        "success": False,
                        "message": "Your health is already full.",
                    }
                previous_health = player.health
                if item.item_type == "random_healing":
                    healing_amount = random.randint(10, 50)
                else:
                    healing_amount = item.value
                player.heal(healing_amount)
                if player.health > player.max_health:
                    player.health = player.max_health
                actual_healing = player.health - previous_health
                player.inventory.remove_item(item)
                return {
                    "success": True,
                    "message": f"Used {item.name}. Restored {actual_healing} health. Health is now {player.health}/{player.max_health}.",
                    "health": player.health,
                    "max_health": player.max_health,
                }
            if item.item_type == "weapon":
                player.attack_damage += item.value
                player.inventory.remove_item(item)
                return {
                    "success": True,
                    "message": f"Equipped {item.name}. Attack damage is now {player.attack_damage}.",
                    "attack_damage": player.attack_damage,
                }
            if item.item_type == "max_health":
                player.max_health += item.value
                player.inventory.remove_item(item)
                return {
                    "success": True,
                    "message": f"Used {item.name}. Maximum health is now {player.max_health}.",
                    "health": player.health,
                    "max_health": player.max_health,
                }
            return {"success": False, "message": "Unknown item type."}

        if action == "recommend":
            recommended = player.inventory.recommend_item(player.health, player.max_health)
            if recommended is None:
                return {
                    "success": True,
                    "message": "No useful healing item found.",
                    "item": None,
                }
            return {
                "success": True,
                "message": f"Recommended item: {recommended.name} (restores up to {recommended.value} health).",
                "item": recommended.name,
                "healing": recommended.value,
            }

        if action == "trade_requests":
            requests = []
            for trade_id, trade in pending_trades.items():
                if trade["to_id"] == client_id:
                    requests.append({
                        "trade_id": trade_id,
                        "from_id": trade["from_id"],
                        "from_name": connected_players[trade["from_id"]]["name"],
                        "item": trade["item"].name,
                    })
            return {
                "success": True,
                "requests": requests,
            }

        if action == "trade_offer":
            target_id = str(message.get("target_id", ""))
            idx = message.get("index")
            if target_id not in connected_players:
                return {
                    "success": False,
                    "message": "The target player is not connected.",
                }
            if target_id == client_id:
                return {
                    "success": False,
                    "message": "You cannot trade with yourself.",
                }
            if not isinstance(idx, int) or idx < 0 or idx >= len(player.inventory.items):
                return {
                    "success": False,
                    "message": "Invalid item selection.",
                }
            item = player.inventory.items.pop(idx)
            trade_id = str(next_trade_id)
            next_trade_id += 1
            pending_trades[trade_id] = {
                "from_id": client_id,
                "to_id": target_id,
                "item": item,
            }
            return {
                "success": True,
                "message": f"Trade offer sent to {connected_players[target_id]['name']}.",
                "trade_id": trade_id,
                "item": item.name,
            }

        if action == "trade_accept":
            trade_id = str(message.get("trade_id", ""))
            trade = pending_trades.get(trade_id)
            if trade is None or trade["to_id"] != client_id:
                return {
                    "success": False,
                    "message": "Trade offer not found.",
                }
            sender_id = trade["from_id"]
            if sender_id not in connected_players:
                pending_trades.pop(trade_id)
                return {
                    "success": False,
                    "message": "The player who offered the trade is no longer connected.",
                }
            item = trade["item"]
            pending_trades.pop(trade_id)
            # Receiving a traded item does not count as a room pickup
            player.inventory.add_item(item, record_history=False)
            return {
                "success": True,
                "message": f"You received {item.name} from {connected_players[sender_id]['name']}.",
                "item": item.name,
            }

        if action == "trade_decline":
            trade_id = str(message.get("trade_id", ""))
            trade = pending_trades.get(trade_id)
            if trade is None or trade["to_id"] != client_id:
                return {
                    "success": False,
                    "message": "Trade offer not found.",
                }
            sender_id = trade["from_id"]
            item = trade["item"]
            pending_trades.pop(trade_id)
            if sender_id in connected_players:
                connected_players[sender_id]["player"].inventory.add_item(
                    item,
                    record_history=False
                )
            return {
                "success": True,
                "message": f"You declined the offer for {item.name}.",
            }

        return {
            "success": False,
            "message": f"Unknown action: {action}",
        }

async def handle_client(reader, writer):
    global next_player_num
    async with state_lock:
        client_id = f"player_{next_player_num}"
        next_player_num += 1
        connected_players[client_id] = {
            "name": client_id,
            "player": Player(),
            "writer": writer,
        }
    addr = writer.get_extra_info("peername")
    print(f"[+] {client_id} connected from {addr}")
    try:
        while True:
            line = await reader.readline()
            if not line:
                break
            try:
                message = json.loads(line.decode())
            except json.JSONDecodeError:
                err_resp = json.dumps({"success": False, "message": "Invalid JSON."}) + "\n"
                writer.write(err_resp.encode())
                await writer.drain()
                continue
            if (message.get("action") or message.get("command")) == "set_name":
                new_name = str(message.get("name", "")).strip()
                async with state_lock:
                    if new_name:
                        connected_players[client_id]["name"] = new_name
                        resp = {
                            "success": True,
                            "message": f"Name set to {new_name}.",
                            "player_id": client_id,
                        }
                    else:
                        resp = {"success": False, "message": "Name cannot be empty."}
            else:
                resp = await process_action(client_id, message)
            writer.write((json.dumps(resp) + "\n").encode())
            await writer.drain()
    except (ConnectionResetError, asyncio.IncompleteReadError):
        pass
    finally:
        async with state_lock:
            left_name = connected_players.get(client_id, {}).get("name", client_id)
            for trade_id, trade in list(pending_trades.items()):
                if trade["from_id"] == client_id:
                    pending_trades.pop(trade_id)
                elif trade["to_id"] == client_id:
                    sender_id = trade["from_id"]
                    if sender_id in connected_players:
                        connected_players[sender_id]["player"].inventory.add_item(
                            trade["item"],
                            record_history=False
                        )
                    pending_trades.pop(trade_id)
            connected_players.pop(client_id, None)
        print(f"[-] {left_name} ({client_id}) disconnected.")
        writer.close()
        await writer.wait_closed()

async def main():
    server = await asyncio.start_server(handle_client, HOST, PORT)
    addrs = ", ".join(str(sock.getsockname()) for sock in server.sockets or [])
    print(f"Mansion Explorer Multiplayer Server running on {addrs}")
    async with server:
        await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())