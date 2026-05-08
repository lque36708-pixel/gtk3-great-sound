import json
import os

class StateManager:
    def __init__(self, file_path=os.path.expanduser("~/.great/state.json")):
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        self.file_path = file_path

    def save_state(self, state):
        try:
            with open(self.file_path, 'w') as f:
                json.dump(state, f, indent=4)
        except Exception as e:
            print(f"Error saving state: {e}")

    def load_state(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading state: {e}")
        return None
