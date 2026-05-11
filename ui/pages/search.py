import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk

class SearchPage(Gtk.Box):
    def __init__(self, searcher, playlist_manager, play_callback, add_to_queue_callback, get_settings_callback=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.set_margin_top(10)
        self.set_margin_bottom(10)
        self.set_margin_start(10)
        self.set_margin_end(10)
        
        self.searcher = searcher
        self.playlist_manager = playlist_manager
        self.play_callback = play_callback
        self.add_to_queue_callback = add_to_queue_callback
        self.get_settings_callback = get_settings_callback
        
        # Search Entry
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry = Gtk.SearchEntry()
        self.entry.connect("activate", self.on_search)
        search_box.pack_start(self.entry, True, True, 0)
        
        search_btn = Gtk.Button(label="Search")
        search_btn.connect("clicked", self.on_search)
        search_box.pack_start(search_btn, False, False, 0)
        
        self.pack_start(search_box, False, False, 0)

        # Scrolled Window for Results
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.connect("row-activated", self.on_row_activated)
        self.listbox.connect("button-press-event", self.on_listbox_button_press)
        scrolled.add(self.listbox)
        self.pack_start(scrolled, True, True, 0)

        self.spinner = Gtk.Spinner()
        self.pack_start(self.spinner, False, False, 0)

        self.show_all()

    def on_search(self, widget):
        query = self.entry.get_text()
        if not query:
            return
        
        print(f"Searching for: {query}")
        # Clear results
        for child in self.listbox.get_children():
            self.listbox.remove(child)
            
        self.spinner.start()
        
        count = 10
        if self.get_settings_callback:
            settings = self.get_settings_callback()
            count = int(settings.get("search_results_count", 10))

        self.searcher.search(query, self.on_search_results, count=count)

    def on_search_results(self, songs, error):
        self.spinner.stop()
        if error:
            print(f"Search error: {error}")
            return

        print(f"Found {len(songs)} songs")
        for song in songs:
            row = SongRow(song)
            self.listbox.add(row)
        self.show_all()

    def on_row_activated(self, listbox, row):
        song = row.song
        print(f"Row activated: {song['title']}")
        self.play_callback(song)

    def on_listbox_button_press(self, listbox, event):
        if event.button == 3: # Right click
            row = listbox.get_row_at_y(event.y)
            if row:
                self.show_context_menu(event, row.song)
            return True
        return False

    def show_context_menu(self, event, song):
        menu = Gtk.Menu()
        
        play_item = Gtk.MenuItem(label="Play Now")
        play_item.connect("activate", lambda w: self.play_callback(song))
        menu.append(play_item)
        
        add_queue_item = Gtk.MenuItem(label="Add to Queue")
        add_queue_item.connect("activate", lambda w: self.add_to_queue_callback(song))
        menu.append(add_queue_item)

        # Submenu for Add to Playlist
        add_to_playlist_item = Gtk.MenuItem(label="Add to Playlist")
        submenu = Gtk.Menu()
        
        playlists = self.playlist_manager.get_playlists()
        for pl_name in playlists:
            item = Gtk.MenuItem(label=pl_name)
            item.connect("activate", lambda w, name=pl_name: self.playlist_manager.add_to_playlist(name, song))
            submenu.append(item)
            
        if not playlists:
            item = Gtk.MenuItem(label="No playlists found")
            item.set_sensitive(False)
            submenu.append(item)
            
        add_to_playlist_item.set_submenu(submenu)
        menu.append(add_to_playlist_item)
        
        menu.show_all()
        menu.popup_at_pointer(event)

class SongRow(Gtk.ListBoxRow):
    def __init__(self, song):
        super().__init__()
        self.song = song
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        box.set_margin_top(10)
        box.set_margin_bottom(10)
        box.set_margin_start(10)
        box.set_margin_end(10)
        
        title_label = Gtk.Label(label=song['title'])
        title_label.set_xalign(0)
        title_label.set_ellipsize(3) # PANGO_ELLIPSIZE_END
        box.pack_start(title_label, True, True, 0)
        
        uploader_label = Gtk.Label(label=song.get('uploader', 'Unknown'))
        uploader_label.set_opacity(0.7)
        box.pack_start(uploader_label, False, False, 0)
        
        duration = song.get('duration')
        if duration:
            try:
                d = int(duration)
                h, rem = divmod(d, 3600)
                m, s = divmod(rem, 60)
                if h > 0:
                    time_str = f"{h}:{m:02}:{s:02}"
                else:
                    time_str = f"{m}:{s:02}"
                dur_label = Gtk.Label(label=time_str)
                dur_label.set_opacity(0.6)
                box.pack_start(dur_label, False, False, 0)
            except (ValueError, TypeError):
                pass
            
        self.add(box)
