import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

from ui.sidebar import Sidebar
from ui.player_bar import PlayerBar
from ui.pages.home import HomePage
from ui.pages.search import SearchPage
from ui.pages.library import LibraryPage

class MainWindow(Gtk.Window):
    def __init__(self, player, searcher, playlist_manager, state_manager):
        super().__init__(title="Great Sound")
        self.set_default_size(900, 600)
        self.set_icon_name("audio-headphones-symbolic")

        self.player = player
        self.searcher = searcher
        self.playlist_manager = playlist_manager
        self.state_manager = state_manager
        self.pending_position = 0
        self.is_restoring = False

        # Main Layout: Vertical Box
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(main_box)

        # Top Section: Sidebar + Content
        top_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        main_box.pack_start(top_box, True, True, 0)

        # Sidebar
        self.sidebar = Sidebar(self.on_nav_changed)
        top_box.pack_start(self.sidebar, False, False, 0)
        
        top_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 0)

        # Stack for Pages
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(200)
        top_box.pack_start(self.stack, True, True, 0)

        # Initialize Pages
        self.home_page = HomePage(self.on_nav_changed)
        self.stack.add_titled(self.home_page, "home", "Home")

        self.search_page = SearchPage(self.searcher, self.playlist_manager, self.play_song, self.add_to_queue)
        self.stack.add_titled(self.search_page, "search", "Search")

        self.library_page = LibraryPage(self.playlist_manager, self.play_song, self.play_playlist, self.add_to_queue)
        self.stack.add_titled(self.library_page, "library", "Library")

        # Bottom Section: Player Bar
        main_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)
        self.player_bar = PlayerBar(self.player)
        main_box.pack_start(self.player_bar, False, False, 0)

        # Connect player callbacks to UI
        self.player.set_callbacks(
            progress=self.player_bar.update_progress,
            duration=self.player_bar.set_duration,
            track_changed=self.on_track_changed
        )

        # Restore State
        self.restore_state()

        self.show_all()

    def restore_state(self):
        state = self.state_manager.load_state()
        if state:
            self.player.load_state(state)
            self.player_bar.sync_ui(state)
            self.pending_position = state.get('position', 0)
            
            # If there's a queue and current index, prepare to play (paused)
            if self.player.queue and 0 <= self.player.current_index < len(self.player.queue):
                song = self.player.queue[self.player.current_index]
                self.player_bar.set_track_info(song['title'])
                self.player_bar.show_loading(True)
                self.is_restoring = True
                self.on_track_changed(song)

    def save_state(self):
        state = self.player.get_state()
        self.state_manager.save_state(state)

    # No longer needed, logic moved to on_stream_url_ready

    def on_nav_changed(self, page_name):
        self.stack.set_visible_child_name(page_name)
        if page_name == "library":
            self.library_page.refresh_playlists()
        elif page_name == "search":
            self.search_page.entry.grab_focus()

    def play_song(self, song):
        """Play a single song (clears current queue)"""
        self.player.set_queue([song])

    def add_to_queue(self, song):
        """Add a song to the end of the queue"""
        self.player.add_to_queue(song)

    def play_playlist(self, songs, start_index=0):
        """Play an entire playlist starting from a specific index"""
        if songs:
            self.player.set_queue(songs, start_index)

    def on_track_changed(self, song):
        """Called by Player when it's time to play a new song in the queue"""
        print(f"Now playing: {song['title']}")
        self.player_bar.set_playing(True)
        self.player_bar.set_track_info(song['title'])
        # Reset progress immediately for better UX
        self.player_bar.reset_ui()
        self.player_bar.show_loading(True)
        
        # Get actual stream URL
        self.searcher.get_stream_url(song['url'], self.on_stream_url_ready)

    def on_stream_url_ready(self, stream_url, error):
        if error:
            print(f"Error getting stream URL: {error}")
            self.player_bar.show_loading(False)
            if self.is_restoring:
                self.is_restoring = False
            return
            
        if stream_url:
            self.player.play_url(stream_url, paused=self.is_restoring)
            
            if self.is_restoring and self.pending_position > 0:
                # Use property observer to wait for file load
                self.player.mpv.observe_property('duration', self._on_duration_ready)
            else:
                if self.is_restoring:
                    self.player_bar.set_playing(False)
                    self.is_restoring = False
                
                # Stop loading once URL is sent to player
                self.player_bar.show_loading(False)
        else:
            self.player_bar.show_loading(False)
            if self.is_restoring:
                self.is_restoring = False

    def _on_duration_ready(self, name, value):
        # value might be None if file not yet loaded or error
        if value is not None:
            # Unobserve by property name ('duration') AND the handler function
            self.player.mpv.unobserve_property('duration', self._on_duration_ready)
            # Seek safely
            if self.pending_position > 0:
                self.player.seek(self.pending_position)
            
            self.pending_position = 0
            self.is_restoring = False
            self.player_bar.set_playing(False)
            self.player_bar.show_loading(False)
