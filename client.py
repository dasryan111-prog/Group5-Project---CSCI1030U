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
            f"HP={p['health']}, ATK={p['attack_damage']}, items={p['inventory_count']}"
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


async def main():
    host_input = await prompt_input(f"Server IP [{DEFAULT_HOST}]: ")
    host = host_input if host_input else DEFAULT_HOST

    player_name = await prompt_input("Enter your display name [Player]: ")
    if not player_name:
        player_name = "Player"

    reader, writer = await asyncio.open_connection(host, DEFAULT_PORT)
    print(f"Connected to Mansion Explorer server at {host}:{DEFAULT_PORT}!")

    await send_request(reader, writer, {"action": "set_name", "name": player_name})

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
                "7. Chat\n"
                "8. View / refresh shared game state\n"
                "9. Reset shared game\n"
                "10. Disconnect"
            )
            choice = await prompt_input("Choose an option (1-10): ")

            if choice == "1":
                resp = await send_request(reader, writer, {"action": "status"})
            elif choice == "2":
                direction = (
                    await prompt_input("Direction (north/south/east/west): ")
                ).lower()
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
                    print(f"  {idx}. {item['name']} ({item['type']}, +{item['value']}) - {item['description']}")
                use_choice = await prompt_input("Enter item number to use, or 0 to cancel: ")
                if use_choice.isdigit() and int(use_choice) > 0:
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
                text = await prompt_input("Message: ")
                resp = await send_request(reader, writer, {"action": "chat", "text": text})
            elif choice == "8":
                resp = await send_request(reader, writer, {"action": "shared_state"})
            elif choice == "9":
                resp = await send_request(reader, writer, {"action": "reset_game"})
            elif choice == "10":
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
                    f"HP: {resp.get('health')} | ATK: {resp.get('attack_damage')} | "
                    f"Visited: {resp.get('visited_rooms')}"
                )
            if "shared_state" in resp:
                print_shared_state(resp["shared_state"])

    finally:
        writer.close()
        await writer.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())