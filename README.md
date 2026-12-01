# <Mansion Explorer>

## The application

Mansion Explorer is a turn-based text adventure game where players explore a mansion, collect items, and attempt to reach the exit while avoiding traps. Players can use items such as health potions, swords, and talismans to improve their stats.

The game supports single-player and multiplayer modes. Multiplayer allows players to explore a shared mansion, trade items, and communicate through chat. Other features include saving and loading, item pickup history, and a greedy algorithm that recommends useful healing items.

## The team

|Full name      | GitHub username  |
|---------------|------------------|
|Ryan Das       | @dasryan111-prog |
|Murtaza Mahmood| @Murtaza-Mahmood |
|<name>         | @<username>      |
|<name>         | @<username>      |
|<name>         | @<username>      |

Note:  Be sure to [add all of the group members to as collaborators on this repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository).

<!-- Fill this in at Milestone 0. Teams of four: delete the fifth row.
     The GitHub username must be the one that authors your commits, so your work in the
     history can be matched to you - check yours with:  git log --format='%an <%ae>'
     Who owns which slice, and what each member contributed, go in CONTRIBUTIONS.md. -->

## Running it


Single-player:
```
python main.py
```

Optional single-player commands:
```
python main.py -l
python main.py -s
python main.py -i
```
-l loads a saved game, -s displays saved player status, and -i displays the saved inventory.

Multiplayer:
1. Start the server in the first terminal:
```
python server.py
```
2. Open another terminal for each player and run:
```
python client.py
```
Keep the server running while players are connected.


## Design

Mansion Explorer separates its game logic, player data, item management, and networking into different files.

In single-player mode, main.py manages the game loop, menus, movement, and item interactions. The mansions rooms and connections are stored in dictionaries. player.py contains the Player class, which stores player stats, location, inventory, and movement history. item.py, inventory.py, and item_history.py handle items, inventory management, and the pickup history stack. Player progress and room items are saved and loaded using JSON files.

In multiplayer mode, client.py handles player input and displays information, while server.py manages connected players and the shared game world. They communicate using TCP sockets and JSON messages. An asyncio.Lock protects shared game data from conflicting actions, such as multiple players trying to pick up the same item. The server also manages chat and pending trades.


Big-O analysis

The greedy healing recommendation algorithm in inventory.py checks each inventory item once and selects the healing item that provides the most useful health. It considers the players missing health and excludes Mystery Potions because their healing amount is random. With (n) inventory items, its time complexity is O(n) because it makes one pass through the inventory. Its auxiliary space complexity is O(1) because it only stores the current best item and a few variables. This is efficient for the games relatively small inventory. The item pickup history also uses a stack: adding an item takes O(1) time, while displaying the full history takes O(n) time.

## Required Files

| File | What it is |
|------|------------|
| [`MILESTONES.md`](MILESTONES.md) | **the project requirements** - all four milestones, what's due when |
| [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md) | who owns which slice, and which commit proves each member did each topic |
| [`AI-USAGE.md`](AI-USAGE.md) | the AI policy, and your team's disclosure |

> **This file is yours.** The sections above are part of your Milestone 0 write-up - fill
> them in together, and fill in the slices table in `CONTRIBUTIONS.md` at the same time.
> From Milestone 1 on, grow "The application" and "Running it" into a real README for your
> project, and keep the team table, the tech plan, and these pointers.