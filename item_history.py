from item import Item

# Stores the player's item pickup history using a stack
class ItemHistory:
    def __init__(self):
        self.items = []

    # Adds the most recently picked-up item to the top of the stack
    def push(self, item):
        self.items.append(item)

    # Removes and returns the most recent item
    def pop(self):
        if len(self.items) == 0:
            return None
        return self.items.pop()

    # Returns the most recent item without removing it
    def peek(self):
        if len(self.items) == 0:
            return None
        return self.items[-1]

    # Displays the newest pickup first
    def display_history(self):
        if len(self.items) == 0:
            print("You have not picked up any items.")
            return

        print("\nItem Pickup History:")
        for item in reversed(self.items):
            print(item.name)

    # Converts the history into a dictionary list for saving
    def to_dict(self):
        history_data = []
        for item in self.items:
            history_data.append(item.to_dict())
        return history_data

    # Loads the history from saved data
    def from_dict(self, data):
        self.items = []
        for item_data in data:
            item = Item("", "", "", 0)
            item.from_dict(item_data)
            self.items.append(item)