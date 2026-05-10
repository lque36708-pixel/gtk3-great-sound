import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Notify', '0.7')
from gi.repository import Gtk, Gio, Notify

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
        # Initialize libnotify
        if not Notify.is_initted():
            Notify.init("Great Sound")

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

        # Setup Shortcuts
        self.setup_shortcuts()

    def setup_shortcuts(self):
        # Play/Pause Action
        play_pause_action = Gio.SimpleAction.new("play_pause", None)
        play_pause_action.connect("activate", self.on_play_pause_action)
        self.add_action(play_pause_action)
        self.set_accels_for_action("app.play_pause", ["space"])

        # Next Action
        next_action = Gio.SimpleAction.new("next", None)
        next_action.connect("activate", self.on_next_action)
        self.add_action(next_action)
        self.set_accels_for_action("app.next", ["n"])

        # Previous Action
        prev_action = Gio.SimpleAction.new("prev", None)
        prev_action.connect("activate", self.on_prev_action)
        self.add_action(prev_action)
        self.set_accels_for_action("app.prev", ["p"])

    def on_play_pause_action(self, action, parameter):
        if not self.is_entry_focused() and not self.win.is_loading:
            self.win.player_bar.on_play_pause(None)

    def on_next_action(self, action, parameter):
        if not self.is_entry_focused() and not self.win.is_loading:
            self.player.play_next()

    def on_prev_action(self, action, parameter):
        if not self.is_entry_focused() and not self.win.is_loading:
            self.player.play_prev()

    def is_entry_focused(self):
        if hasattr(self, 'win'):
            focused = self.win.get_focus()
            return isinstance(focused, Gtk.Entry)
        return False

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
