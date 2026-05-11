import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('Notify', '0.7')
from gi.repository import Gtk, Gdk, GLib, Notify

from ui.sidebar import Sidebar
from ui.player_bar import PlayerBar
from ui.queue_panel import QueuePanel
from ui.pages.home import HomePage
from ui.pages.search import SearchPage
from ui.pages.library import LibraryPage
from ui.pages.settings import SettingsPage

class MainWindow(Gtk.Window):
    def __init__(self, player, searcher, playlist_manager, state_manager):
        super().__init__(title="Great Sound")
        self.set_default_size(900, 600)
        self.set_icon_name("audio-headphones-symbolic")

        # Initialize libnotify
        Notify.init("Great Sound")

        self.player = player
        self.searcher = searcher
        self.playlist_manager = playlist_manager
        self.state_manager = state_manager
        
        # Load Settings
        self.settings = self.state_manager.load_settings()
        self.apply_settings()

        self.pending_position = 0
        self.is_restoring = False
        self.is_loading = False

        # Root Overlay
        self.overlay = Gtk.Overlay()
        self.add(self.overlay)

        # Main Layout: Vertical Box
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.overlay.add(main_box)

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

        self.search_page = SearchPage(self.searcher, self.playlist_manager, self.play_song, self.add_to_queue, lambda: self.settings)
        self.stack.add_titled(self.search_page, "search", "Search")

        self.library_page = LibraryPage(self.playlist_manager, self.play_song, self.play_playlist, self.add_to_queue)
        self.stack.add_titled(self.library_page, "library", "Library")

        self.settings_page = SettingsPage(self.state_manager, self.on_settings_changed)
        self.stack.add_titled(self.settings_page, "settings", "Settings")

        # Bottom Section: Player Bar
        main_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)
        self.player_bar = PlayerBar(self.player, self.toggle_queue)
        main_box.pack_start(self.player_bar, False, False, 0)

        # Queue Panel (Overlaid)
        self.queue_panel = QueuePanel(self.player, self.toggle_queue)
        
        # Revealer for Queue Panel
        self.queue_revealer = Gtk.Revealer()
        self.queue_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_UP)
        self.queue_revealer.set_transition_duration(300)
        self.queue_revealer.add(self.queue_panel)
        
        # Align Queue Panel to bottom right
        self.queue_revealer.set_halign(Gtk.Align.END)
        self.queue_revealer.set_valign(Gtk.Align.END)
        self.queue_revealer.set_margin_bottom(80) # Above player bar
        self.queue_revealer.set_margin_end(20)
        
        self.overlay.add_overlay(self.queue_revealer)

        # Connect player callbacks to UI
        self.player.set_callbacks(
            progress=self.player_bar.update_progress,
            duration=self.player_bar.set_duration,
            track_changed=self.on_track_changed
        )

        # Restore State
        self.restore_state()

        self.show_all()

    def toggle_queue(self):
        is_visible = self.queue_revealer.get_child_revealed()
        if not is_visible:
            self.queue_panel.refresh()
            self.queue_revealer.set_reveal_child(True)
        else:
            self.queue_revealer.set_reveal_child(False)

    def apply_settings(self):
        # Apply Audio Quality to searcher
        quality = self.settings.get("audio_quality", "best")
        if quality == "best":
            self.searcher.ydl_opts['format'] = 'bestaudio/best'
        else:
            self.searcher.ydl_opts['format'] = 'worstaudio/worst'
        
        self.apply_theme()

    def apply_theme(self):
        css = """
            button { 
                border-radius: 8px; 
                padding: 4px 8px;
            }
            entry { 
                border-radius: 8px; 
            }
            listbox row { 
                border-radius: 6px; 
                margin: 2px 5px;
            }
            scale contents trough slider {
                border-radius: 10px;
            }
            .queue-panel {
                background-color: @theme_bg_color;
                border: 1px solid rgba(0,0,0,0.2);
                border-radius: 12px;
                box-shadow: 0 4px 20px rgba(0,0,0,0.3);
                margin: 10px;
            }
        """
        
        if self.settings.get("pure_black", False):
            css += "window, stack, box, listbox, row { background-color: black !important; color: white; }"
            
        if not hasattr(self, '_theme_provider'):
            self._theme_provider = Gtk.CssProvider()
            Gtk.StyleContext.add_provider_for_screen(
                Gdk.Screen.get_default(), 
                self._theme_provider, 
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        
        self._theme_provider.load_from_data(css.encode())
    def on_settings_changed(self, new_settings):
        self.settings = new_settings
        self.apply_settings()
        print("Settings updated and applied.")

    def restore_state(self):
        state = self.state_manager.load_state()
        if state:
            self.player.load_state(state)
            self.player_bar.sync_ui(state)
            self.pending_position = state.get('position', 0)
            
            # Respect Auto Resume setting
            if self.settings.get("auto_resume", True):
                # If there's a queue and current index, prepare to play (paused)
                if self.player.queue and 0 <= self.player.current_index < len(self.player.queue):
                    song = self.player.queue[self.player.current_index]
                    self.player_bar.set_track_info(song['title'])
                    self.player_bar.show_loading(True)
                    self.is_restoring = True
                    self.on_track_changed(song)
            else:
                # If auto-resume is off, clear current playback state and queue
                self.player.queue = []
                self.player.current_index = -1
                self.player_bar.set_track_info("No track playing")
                self.player_bar.reset_ui()
                self.player_bar.set_active(False)
                self.pending_position = 0
                self.is_restoring = False

    def save_state(self):
        state = self.player.get_state()
        self.state_manager.save_state(state)

    def on_nav_changed(self, page_name):
        self.stack.set_visible_child_name(page_name)
        if page_name == "library":
            self.library_page.refresh_playlists()
        elif page_name == "search":
            self.search_page.entry.grab_focus()

    def play_song(self, song):
        """Play a single song (clears current queue)"""
        if self.is_loading: return
        self.player.set_queue([song])

    def add_to_queue(self, song):
        """Add a song to the end of the queue"""
        self.player.add_to_queue(song)
        if self.queue_revealer.get_child_revealed():
            self.queue_panel.refresh()

    def play_playlist(self, songs, start_index=0):
        """Play an entire playlist starting from a specific index"""
        if self.is_loading: return
        if songs:
            self.player.set_queue(songs, start_index)
            if self.queue_revealer.get_child_revealed():
                self.queue_panel.refresh()

    def on_track_changed(self, song):
        """Called by Player when it's time to play a new song in the queue"""
        if self.is_loading and not self.is_restoring:
            return
            
        print(f"Now playing: {song['title']}")
        self.is_loading = True
        
        # Enable the player bar
        self.player_bar.set_active(True)
        
        # System Notification (only if enabled in settings)
        if self.settings.get("notifications", True):
            notification = Notify.Notification.new(
                "Now Playing",
                song['title'],
                "audio-headphones-symbolic"
            )
            notification.show()

        self.player_bar.set_playing(True)
        self.player_bar.set_track_info(song['title'])
        # Reset progress immediately for better UX
        self.player_bar.reset_ui()
        self.player_bar.show_loading(True)

        # Refresh queue if open
        if self.queue_revealer.get_child_revealed():
            self.queue_panel.refresh()
        
        # Get actual stream URL
        self.searcher.get_stream_url(song['url'], self.on_stream_url_ready)

    def on_stream_url_ready(self, stream_url, error):
        if error:
            print(f"Error getting stream URL: {error}")
            self.player_bar.show_loading(False)
            self.is_loading = False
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
                self.is_loading = False
        else:
            self.player_bar.show_loading(False)
            self.is_loading = False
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
            self.is_loading = False
            self.player_bar.set_playing(False)
            self.player_bar.show_loading(False)
