import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gio

import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.player import Player
from app.searcher import Searcher
from app.playlists import PlaylistManager
from app.state_manager import StateManager
from ui.window import MainWindow

class GreatSoundApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="com.quochung.greatsound",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        # Initialize Core Logic
        self.player = Player()
        self.searcher = Searcher()
        self.playlist_manager = PlaylistManager()
        self.state_manager = StateManager()

        # Create Window
        self.win = MainWindow(self.player, self.searcher, self.playlist_manager, self.state_manager)
        self.add_window(self.win)
        self.win.connect("destroy", self.on_destroy)
        self.win.show_all()

    def on_destroy(self, widget):
        print("Shutting down Great Sound...")
        if hasattr(self, 'win'):
            self.win.save_state()
        if hasattr(self, 'player'):
            self.player.stop()

if __name__ == "__main__":
    app = GreatSoundApp()
    try:
        app.run(sys.argv)
    except KeyboardInterrupt:
        pass
