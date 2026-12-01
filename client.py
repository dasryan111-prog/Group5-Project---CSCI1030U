import asyncio
import json

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 50007


async def send_request(reader, writer, message):
    # Sends a newline-delimited JSON request and returns the parsed JSON response.
    encoded_message = json.dumps(message) + "\n"
    writer.write(encoded_message.encode())
    await writer.drain()
    response_data = await reader.readline()
    if not response_data:
        return {"success": False, "message": "Server closed the connection."}
    return json.loads(response_data.decode())


def print_shared_state(state):
    if not state:
        return
    print("\n--- Shared Mansion State ---")
    if state.get("game_outcome"):
        print(f"OUTCOME: {state['game_outcome'].upper()} — {state.get('outcome_reason', '')}")
    print("Players:")
    for p in state.get("players", []):
        print(
            f"  - {p['name']} ({p['id']}): room={p['room']}, "
            f"HP={p['health']}/{p.get('max_health', 100)}, "
            f"ATK={p['attack_damage']}, items={p['inventory_count']}"
        )
    room_items = state.get("room_items", {})
    print("Remaining Room Items:", room_items if room_items else "None")
    recent_chat = state.get("recent_chat", [])
    if recent_chat:
        print("Recent Chat:")
        for line in recent_chat:
            print(f"  {line}")


async def prompt_input(prompt_text):
    return (await asyncio.to_thread(input, prompt_text)).strip()


async def trade_menu(reader, writer, player_id):
    while True:
        print(
            "\n=== Item Trading ===\n"
            "1. Offer an item to another player\n"
            "2. View trade requests\n"
            "3. Accept a trade request\n"
            "4. Decline a trade request\n"
            "5. Return"
        )
        choice = await prompt_input("Choose an option (1-5): ")
        if choice == "1":
            state_resp = await send_request(reader, writer, {"action": "shared_state"})
            players = state_resp.get("shared_state", {}).get("players", [])
            other_players = [p for p in players if p["id"] != player_id]
            if not other_players:
                print("\nThere are no other connected players.")
                continue
            print("\nConnected Players:")
            for idx, p in enumerate(other_players, start=1):
                print(f"{idx}. {p['name']} ({p['id']})")
            target_choice = await prompt_input("Choose a player number, or 0 to cancel: ")
            valid_choices = [str(i) for i in range(len(other_players) + 1)]
            if target_choice not in valid_choices or target_choice == "0":
                continue
            target_id = other_players[int(target_choice) - 1]["id"]
            inv_resp = await send_request(reader, writer, {"action": "inventory"})
            inventory = inv_resp.get("inventory", [])
            if not inventory:
                print("\nYour inventory is empty.")
                continue
            print("\nYour Inventory:")
            for idx, item in enumerate(inventory, start=1):
                print(f"{idx}. {item['name']}")
            item_choice = await prompt_input("Choose an item number to offer, or 0 to cancel: ")
            valid_choices = [str(i) for i in range(len(inventory) + 1)]
            if item_choice not in valid_choices or item_choice == "0":
                continue
            resp = await send_request(
                reader,
                writer,
                {
                    "action": "trade_offer",
                    "target_id": target_id,
                    "index": int(item_choice) - 1,
                },
            )
            print(f"\nServer: {resp.get('message', '')}")
        elif choice == "2":
            resp = await send_request(reader, writer, {"action": "trade_requests"})
            requests = resp.get("requests", [])
            if not requests:
                print("\nYou have no pending trade requests.")
                continue
            print("\nPending Trade Requests:")
            for request in requests:
                print(
                    f"Trade ID: {request['trade_id']} | "
                    f"From: {request['from_name']} | "
                    f"Item: {request['item']}"
                )
        elif choice == "3" or choice == "4":
            resp = await send_request(reader, writer, {"action": "trade_requests"})
            requests = resp.get("requests", [])
            if not requests:
                print("\nYou have no pending trade requests.")
                continue
            print("\nPending Trade Requests:")
            for request in requests:
                print(
                    f"Trade ID: {request['trade_id']} | "
                    f"From: {request['from_name']} | "
                    f"Item: {request['item']}"
                )
            trade_id = await prompt_input("Enter the trade ID, or 0 to cancel: ")
            valid_ids = [request["trade_id"] for request in requests]
            if trade_id == "0" or trade_id not in valid_ids:
                continue
            action = "trade_accept" if choice == "3" else "trade_decline"
            resp = await send_request(
                reader,
                writer,
                {"action": action, "trade_id": trade_id},
            )
            print(f"\nServer: {resp.get('message', '')}")
        elif choice == "5":
            return
        else:
            print("Invalid choice.")


async def main():
    host_input = await prompt_input(f"Server IP [{DEFAULT_HOST}]: ")
    host = host_input if host_input else DEFAULT_HOST
    player_name = await prompt_input("Enter your display name [Player]: ")
    if not player_name:
        player_name = "Player"
    reader, writer = await asyncio.open_connection(host, DEFAULT_PORT)
    print(f"Connected to Mansion Explorer server at {host}:{DEFAULT_PORT}!")
    name_resp = await send_request(
        reader,
        writer,
        {"action": "set_name", "name": player_name},
    )
    player_id = name_resp.get("player_id")
    if "message" in name_resp:
        print(f"\nServer: {name_resp['message']}")
    try:
        while True:
            print(
                "\n=== Mansion Explorer - Multiplayer ===\n"
                "1. View my status\n"
                "2. Move\n"
                "3. Undo last move\n"
                "4. Pick up item\n"
                "5. View inventory / use item\n"
                "6. Recommend healing item\n"
                "7. View item pickup history\n"
                "8. Trade items\n"
                "9. Chat\n"
                "10. View / refresh shared game state\n"
                "11. Reset shared game\n"
                "12. Disconnect"
            )
            choice = await prompt_input("Choose an option (1-12): ")
            if choice == "1":
                resp = await send_request(reader, writer, {"action": "status"})
            elif choice == "2":
                status = await send_request(reader, writer, {"action": "status"})
                print("\nCurrent room:", status["room"])
                print("Available Directions:")
                directions = {"N": "north", "E": "east", "S": "south", "W": "west"}
                for letter, direction in directions.items():
                    if direction in status["available_directions"]:
                        print(letter + " - " + direction.capitalize())
                direction = (await prompt_input("Choose a direction (N/E/S/W): ")).upper()
                if direction not in directions:
                    print("Invalid direction.")
                    continue
                direction = directions[direction]
                resp = await send_request(
                    reader, writer, {"action": "move", "direction": direction}
                )
            elif choice == "3":
                resp = await send_request(reader, writer, {"action": "undo"})
            elif choice == "4":
                resp = await send_request(reader, writer, {"action": "pickup"})
            elif choice == "5":
                inv_resp = await send_request(reader, writer, {"action": "inventory"})
                inv_list = inv_resp.get("inventory", [])
                if not inv_list:
                    print("\nYour inventory is empty.")
                    continue
                print("\nYour Inventory:")
                for idx, item in enumerate(inv_list, start=1):
                    print(
                        f"  {idx}. {item['name']} ({item['type']}, +{item['value']}) "
                        f"- {item['description']}"
                    )
                use_choice = await prompt_input("Enter item number to use, or 0 to cancel: ")
                valid_choices = [str(i) for i in range(len(inv_list) + 1)]
                if use_choice in valid_choices and use_choice != "0":
                    resp = await send_request(
                        reader,
                        writer,
                        {"action": "use_item", "index": int(use_choice) - 1},
                    )
                else:
                    continue
            elif choice == "6":
                resp = await send_request(reader, writer, {"action": "recommend"})
            elif choice == "7":
                resp = await send_request(reader, writer, {"action": "item_history"})
                history = resp.get("history", [])
                if history:
                    print("\nItem Pickup History:")
                    for idx, item in enumerate(history, start=1):
                        print(f"{idx}. {item}")
                else:
                    print("\nYou have not picked up any items.")
                continue
            elif choice == "8":
                await trade_menu(reader, writer, player_id)
                continue
            elif choice == "9":
                text = await prompt_input("Message: ")
                resp = await send_request(reader, writer, {"action": "chat", "text": text})
            elif choice == "10":
                resp = await send_request(reader, writer, {"action": "shared_state"})
            elif choice == "11":
                resp = await send_request(reader, writer, {"action": "reset_game"})
            elif choice == "12":
                print("Disconnecting...")
                break
            else:
                print("Invalid choice.")
                continue
            if "message" in resp:
                print(f"\nServer: {resp['message']}")
            if "health" in resp and choice == "1":
                print(
                    f"Name: {resp.get('name')} | Room: {resp.get('room')} | "
                    f"HP: {resp.get('health')}/{resp.get('max_health', 100)} | "
                    f"ATK: {resp.get('attack_damage')} | "
                    f"Visited: {resp.get('visited_rooms')}"
                )
            if "shared_state" in resp:
                print_shared_state(resp["shared_state"])
    finally:
        writer.close()
        await writer.wait_closed()

if __name__ == "__main__":
    asyncio.run(main())