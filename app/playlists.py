import json
import os

class PlaylistManager:
    def __init__(self, storage_path=os.path.expanduser("~/.great/playlists.json")):
        os.makedirs(os.path.dirname(storage_path), exist_ok=True)
        self.storage_path = storage_path
        self.playlists = self.load()
        self.callbacks = []

    def add_callback(self, callback):
        self.callbacks.append(callback)

    def _notify_change(self):
        for callback in self.callbacks:
            try:
                callback()
            except Exception as e:
                print(f"Error in playlist callback: {e}")

    def load(self):
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save(self):
        with open(self.storage_path, 'w') as f:
            json.dump(self.playlists, f, indent=4)
        self._notify_change()

    def create_playlist(self, name):
        if name not in self.playlists:
            self.playlists[name] = []
            self.save()
            return True
        return False

    def add_to_playlist(self, playlist_name, song_data):
        if playlist_name in self.playlists:
            # Check if already in playlist to avoid duplicates
            if not any(s['id'] == song_data['id'] for s in self.playlists[playlist_name]):
                self.playlists[playlist_name].append(song_data)
                self.save()
                return True
        return False

    def get_playlists(self):
        return self.playlists

    def get_songs(self, playlist_name):
        return self.playlists.get(playlist_name, [])

    def remove_playlist(self, name):
        if name in self.playlists:
            del self.playlists[name]
            self.save()

    def rename_playlist(self, old_name, new_name):
        if old_name in self.playlists and new_name and new_name not in self.playlists:
            self.playlists[new_name] = self.playlists.pop(old_name)
            self.save()
            return True
        return False
