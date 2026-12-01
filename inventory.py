from item import Item
from item_history import ItemHistory

class Inventory:
    def __init__(self, items = None):
        if items is not None:
            self.items = items
        else:
            self.items = []
        self.item_history = ItemHistory()

    # Adds an item to the inventory
    def add_item(self, item, record_history = True):
        self.items.append(item)
        if record_history:
            self.item_history.push(item)

    # Removes an item from the inventory
    def remove_item(self, item):
        if item in self.items:
            self.items.remove(item)

    # Counts the number of items in the inventory using recursion
    def count_items(self, index=0):
        if index >= len(self.items):
            return 0
        return 1 + self.count_items(index + 1)

    def recommend_item(self, current_health, max_health=100):
        '''
        Greedy strategy:
        Recommend the healing item that restores the
        greatest useful amount of health.
        Done in O(n)
        '''

        missing_health = max_health - current_health

        if missing_health <= 0:
            return None

        best_item = None
        best_value = 0

        for item in self.items:
            if item.item_type == "healing":

                # Only count healing that is actually useful
                useful_value = min(item.value, missing_health)

                if useful_value > best_value:
                    best_value = useful_value
                    best_item = item

        return best_item

    # Displays all items in the inventory
    def display_inventory(self):
        if self.count_items() == 0:
            print("Your inventory is empty.")
            return
        for item in self.items:
            print(item.name + ": " + item.description)

    # Converts the inventory into a dictionary for saving
    def to_dict(self):
        inventory_data = []
        for item in self.items:
            inventory_data.append(item.to_dict())
        return {"items": inventory_data, "history": self.item_history.to_dict()}

    # Loads inventory data from a dictionary
    def from_dict(self, data):
        self.items = []
        for item_data in data.get("items",[]):
            item = Item("", "", "", 0)
            item.from_dict(item_data)
            self.items.append(item)
        self.item_history.from_dict(data.get("history", data.get("items", [])))

    # Displays the player's item pickup history
    def display_item_history(self):
        self.item_history.display_history()