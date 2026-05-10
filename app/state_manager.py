import json
import os

class StateManager:
    def __init__(self, config_dir=os.path.expanduser("~/.great/")):
        self.config_dir = config_dir
        os.makedirs(self.config_dir, exist_ok=True)
        self.state_file = os.path.join(self.config_dir, "state.json")
        self.settings_file = os.path.join(self.config_dir, "settings.json")
        
        self.default_settings = {
            "notifications": True,
            "audio_quality": "best",
            "auto_resume": True,
            "search_results_count": "10",
            "pure_black": False,
            "volume_step": 5
        }

    def save_state(self, state):
        try:
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=4)
        except Exception as e:
            print(f"Error saving state: {e}")

    def load_state(self):
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading state: {e}")
        return None

    def save_settings(self, settings):
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(settings, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def load_settings(self):
        settings = self.default_settings.copy()
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r') as f:
                    user_settings = json.load(f)
                    settings.update(user_settings)
            except Exception as e:
                print(f"Error loading settings: {e}")
        return settings
