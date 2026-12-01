import argparse
import os
import random
from player import Player
from item import Item

player = Player()

# Rooms
rooms = {
    "entrance": {
        "north": "foyer",
    },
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
    # Trap room - entering results in an instant loss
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
    # Trap room - entering results in an instant loss
    "office": {
        "west": "dining_room",
    },
    # Exit - entering wins the game
    "tunnel": {
        "south": "library",
    },
}

items = {
    "small_health_potion": Item("Small Health Potion", "Restores 10 health.", "healing", 10),
    "health_potion": Item("Health Potion", "Restores 25 health.", "healing", 25),
    "greater_health_potion": Item("Greater Health Potion", "Restores 50 health.", "healing", 50),
    "mystery_potion": Item("Mystery Potion", "Randomly restores 10 to 50 health.", "random_healing", 0),
    "sword": Item("Sword", "A sharp sword that increases damage.", "weapon", 5),
    "attack_talisman": Item("Attack Talisman", "Increases attack damage by 10.", "weapon", 10),
    "health_talisman": Item("Health Talisman", "Increases maximum health by 25.", "max_health", 25),
}

room_items = {
    "entrance": [],
    "foyer": [],
    "lounge": ["health_potion", "attack_talisman"],
    "kitchen": ["small_health_potion", "mystery_potion"],
    "bedroom": ["sword", "small_health_potion"],
    "bathroom": ["greater_health_potion", "mystery_potion"],
    "dining_room": ["attack_talisman"],
    "closet": ["small_health_potion", "sword"],
    "dark_room": [],
    "library": ["health_potion", "greater_health_potion"],
    "theatre": ["mystery_potion", "health_talisman"],
    "office": [],
    "tunnel": [],
}

# Handles player movement
def move_player():
    current_room = rooms[player.current_room]
    print("\nCurrent room:", player.current_room)
    print("Available Directions:")
    directions = {"N": "north", "E": "east", "S": "south", "W": "west"}
    for letter, direction in directions.items():
        if direction in current_room:
            print(letter + " - " + direction.capitalize())
    choice = input("Choose a direction (N/E/S/W): ").strip().upper()
    if choice in directions:
        direction = directions[choice]
        if direction in current_room:
            new_room = current_room[direction]
            player.move_to(new_room)
            print("\nYou moved to:", player.current_room)
        else:
            print("You can't go that way!")
    else:
        print("Invalid direction.")

def display_inventory():
    print("\nInventory:")
    player.inventory.display_inventory()

def display_item_history():
    print("\nItem Pickup History:")
    player.inventory.display_item_history()

def recommend_healing_item():
    recommended = player.inventory.recommend_item(player.health, player.max_health)
    if recommended is None:
        print("\nNo useful healing item available.")
    else:
        print(
            f"\nRecommended item: {recommended.name} "
            f"(restores up to {recommended.value} health)"
        )

def pick_up_item():
    available_items = room_items[player.current_room]
    if len(available_items) == 0:
        print("There are no items in this room.")
        return
    print("\nItems in this room:")
    for index, item_name in enumerate(available_items, start=1):
        print(f"{index} - {item_name}: {items[item_name].description}")
    print("0 - Cancel")
    choice = input("Choose an item by number: ").strip()
    valid_choices = [str(number) for number in range(0, len(available_items) + 1)]
    if choice in valid_choices:
        idx = int(choice)
        if idx == 0:
            return
        selected_item = available_items[idx - 1]
        player.inventory.add_item(items[selected_item])
        available_items.remove(selected_item)
        print("You picked up the", selected_item + ".")
    else:
        print("Invalid option.")

def use_item():
    if player.inventory.count_items() == 0:
        print("\nYour inventory is empty.")
        return
    print("\nItems in your inventory:")
    for index, item in enumerate(player.inventory.items, start=1):
        print(f"{index} - {item.name} ({item.item_type}, +{item.value})")
    print("0 - Cancel")
    choice = input("Choose an item to use by number: ").strip()
    valid_choices = [str(number) for number in range(0, player.inventory.items.__len__() + 1)]
    if choice in valid_choices:
        idx = int(choice)
        if idx == 0:
            return
        item = player.inventory.items[idx - 1]
    else:
        print("Invalid option.")
        return
    if item.item_type == "healing" or item.item_type == "random_healing":
        if player.health >= player.max_health:
            print("Your health is already full.")
            return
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
        print("You used the " + item.name + ".")
        print(f"You restored {actual_healing} health.")
        print(f"Your health is now {player.health}/{player.max_health}")
    elif item.item_type == "weapon":
        player.attack_damage += item.value
        player.inventory.remove_item(item)
        print("You equipped the " + item.name + ".")
        print(f"Your attack damage is now {player.attack_damage}")
    elif item.item_type == "max_health":
        player.max_health += item.value
        player.inventory.remove_item(item)
        print("You used the " + item.name + ".")
        print(f"Your maximum health is now {player.max_health}")

def item_menu():
    while True:
        print(
            "\nItem Menu\n"
            "1. View inventory\n"
            "2. Pick up an item\n"
            "3. Use an item\n"
            "4. Player Menu\n"
            "5. Recommend healing item\n"
            "6. View item pickup history\n"
            "7. Return to exploration\n"
            "8. Save and quit game"
        )
        choice = input("Choose an option (1-8): ").strip()
        if choice == "1":
            display_inventory()
        elif choice == "2":
            pick_up_item()
        elif choice == "3":
            use_item()
        elif choice == "4":
            player_menu()
        elif choice == "5":
            recommend_healing_item()
        elif choice == "6":
            display_item_history()
        elif choice == "7":
            return False
        elif choice == "8":
            player.save_to_file(room_items)
            print("Game saved.")
            return True
        else:
            print("Invalid option.")

# The player menu
def player_menu():
    while True:
        print("\n ------ Player Menu -----")
        print("1. View Player Status")
        print("2. Save game")
        print("3. Load game")
        print("4. Undo last move")
        print("5. Return to game")
        option = input("Choose an option (1-5): ").strip()
        if option == "1":
            player.status()
        elif option == "2":
            player.save_to_file(room_items)
            print("Game saved successfully.")
        elif option == "3":
            try:
                player.load_from_file(room_items)
                print("Game loaded successfully.")
            except FileNotFoundError:
                print("No save file found.")
        elif option == "4":
            previous_room = player.undo_move()
            if previous_room is None:
                print("There is no previous move to undo.")
            else:
                print("Returned to:", previous_room)
        elif option == "5":
            break
        else:
            print("Invalid option.")

def opening_screen():
    while True:
        print("\nMansion Explorer\n")
        print("1. Start new game")
        print("2. Load saved game")
        print("3. Quit")
        option = input("Choose an option (1-3): ").strip()
        if option == "1":
            reset_game()
            print("\nStarting new game")
            return True
        elif option == "2":
            try:
                player.load_from_file(room_items)
                print("\nGame loaded successfully!")
                return True
            except FileNotFoundError:
                print("\nNo save file found")
        elif option == "3":
            print("Thanks for playing!")
            return False
        else:
            print("Invalid choice")

def delete_save():
    try:
        os.remove("player_save.json")
    except FileNotFoundError:
        pass

def reset_game():
    delete_save()
    player.health = 100
    player.max_health = 100
    player.attack_damage = 5
    player.current_room = "entrance"
    player.move_history.clear()
    player.inventory.items.clear()
    player.inventory.item_history.items.clear()
    player.visited_rooms.clear()
    player.visited_rooms.append("entrance")
    room_items.clear()
    room_items.update({
        "entrance": [],
        "foyer": [],
        "lounge": ["health_potion", "attack_talisman"],
        "kitchen": ["small_health_potion", "mystery_potion"],
        "bedroom": ["sword", "small_health_potion"],
        "bathroom": ["greater_health_potion", "mystery_potion"],
        "dining_room": ["attack_talisman"],
        "closet": ["small_health_potion", "sword"],
        "dark_room": [],
        "library": ["health_potion", "greater_health_potion"],
        "theatre": ["mystery_potion", "health_talisman"],
        "office": [],
        "tunnel": [],
    })

# Gives the player options after winning or losing
def end_game_menu():
    while True:
        print("\nWhat would you like to do?")
        print("1. Load saved game")
        print("2. Start a new game")
        print("3. Quit")
        choice = input("Choose an option (1-3): ").strip()
        if choice == "1":
            try:
                player.load_from_file(room_items)
                print("\nSaved game loaded successfully!")
                return True
            except FileNotFoundError:
                print("\nNo save file found. Please choose another option.")
        elif choice == "2":
            reset_game()
            print("\nStarting a new game.")
            return True
        elif choice == "3":
            print("Thanks for playing!")
            return False
        else:
            print("Invalid option.")

def main():
    parser = argparse.ArgumentParser(description="Mansion Explorer")
    parser.add_argument(
        "-l", "--load", action="store_true", help="Load a saved game when starting"
    )
    parser.add_argument(
        "-s", "--status", action="store_true", help="Display save information"
    )
    parser.add_argument(
        "-i", "--inventory", action="store_true", help="Display the saved inventory"
    )
    args = parser.parse_args()
    if args.status:
        try:
            player.load_from_file(room_items)
            player.status()
        except FileNotFoundError:
            print("No save found")
        return
    if args.inventory:
        try:
            player.load_from_file(room_items)
            player.inventory.display_inventory()
        except FileNotFoundError:
            print("No save found")
        return
    if args.load:
        try:
            player.load_from_file(room_items)
            print("Game loaded successfully.")
            game_started = True
        except FileNotFoundError:
            print("No save found, creating a new game.")
            game_started = opening_screen()
    else:
        game_started = opening_screen()
    if not game_started:
        return
    game_on = True
    while game_on:
        if player.current_room in ("office", "dark_room"):
            print("\nYou were caught out by a sudden trap. You lose.")
            game_on = end_game_menu()
        elif player.current_room == "tunnel":
            print("\nYou escaped, congratulations!")
            game_on = end_game_menu()
        else:
            move_player()
            if player.current_room not in ("office", "dark_room", "tunnel"):
                if item_menu():
                    game_on = False

if __name__ == "__main__":
    main()