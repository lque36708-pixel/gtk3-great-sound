import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk
import random

class LibraryPage(Gtk.Box):
    def __init__(self, playlist_manager, play_callback, play_playlist_callback, add_to_queue_callback):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        
        self.playlist_manager = playlist_manager
        self.play_callback = play_callback
        self.play_playlist_callback = play_playlist_callback
        self.add_to_queue_callback = add_to_queue_callback

        # Left side: Playlist names
        left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        left_box.set_size_request(200, -1)
        left_box.set_margin_top(10)
        left_box.set_margin_bottom(10)
        left_box.set_margin_start(10)
        left_box.set_margin_end(10)
        
        new_pl_btn = Gtk.Button(label="+ New Playlist")
        new_pl_btn.connect("clicked", self.on_new_playlist)
        left_box.pack_start(new_pl_btn, False, False, 0)

        self.pl_listbox = Gtk.ListBox()
        self.pl_listbox.connect("row-selected", self.on_playlist_selected)
        self.pl_listbox.connect("button-press-event", self.on_playlist_listbox_button_press)
        left_box.pack_start(self.pl_listbox, True, True, 0)
        
        self.pack_start(left_box, False, False, 0)
        self.pack_start(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 0)

        # Right side: Songs in selected playlist (Wrapped in a Stack for transitions)
        self.right_stack = Gtk.Stack()
        self.right_stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.right_stack.set_transition_duration(300)
        self.pack_start(self.right_stack, True, True, 0)

        # State 1: Empty Placeholder
        self.empty_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.empty_box.set_valign(Gtk.Align.CENTER)
        empty_label = Gtk.Label()
        empty_label.set_markup("<span size='large' color='grey'>Select a playlist to start listening</span>")
        self.empty_box.pack_start(empty_label, True, True, 0)
        self.right_stack.add_named(self.empty_box, "empty")

        # State 2 & 3: Double-buffered Playlist Views for transitions
        self.playlist_views = []
        for i in range(2):
            view = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            view.set_margin_top(10)
            view.set_margin_bottom(10)
            view.set_margin_start(10)
            view.set_margin_end(10)
            
            # Header
            header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            title = Gtk.Label()
            title.set_ellipsize(3)
            title.set_xalign(0)
            header.pack_start(title, True, True, 0)
            
            p_all = Gtk.Button.new_from_icon_name("media-playback-start", Gtk.IconSize.BUTTON)
            p_all.set_tooltip_text("Play All")
            p_all.connect("clicked", self.on_play_all_clicked)
            header.pack_start(p_all, False, False, 0)
            
            shuf = Gtk.Button.new_from_icon_name("media-playlist-shuffle-symbolic", Gtk.IconSize.BUTTON)
            shuf.set_tooltip_text("Shuffle Play")
            shuf.connect("clicked", self.on_shuffle_clicked)
            header.pack_start(shuf, False, False, 0)
            
            view.pack_start(header, False, False, 0)
            
            # ListBox inside Scroll
            lbox = Gtk.ListBox()
            lbox.connect("row-activated", self.on_row_activated)
            lbox.connect("button-press-event", self.on_listbox_button_press)
            
            scroll = Gtk.ScrolledWindow()
            scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            scroll.add(lbox)
            view.pack_start(scroll, True, True, 0)
            
            # Store references to widgets we need to update
            view_data = {
                'box': view,
                'title': title,
                'play_all': p_all,
                'shuffle': shuf,
                'listbox': lbox
            }
            self.playlist_views.append(view_data)
            self.right_stack.add_named(view, f"playlist_{i}")

        self.current_view_index = 0
        self.right_stack.set_visible_child_name("empty")

        self.current_playlist_name = None
        self.refresh_playlists()
        self.playlist_manager.add_callback(self.on_playlists_changed)
        self.show_all()

    def on_playlists_changed(self):
        # UI updates must happen on the main thread
        from gi.repository import GLib
        GLib.idle_add(self._refresh_ui_on_change)

    def _refresh_ui_on_change(self):
        # Target name to restore
        target_name = self.current_playlist_name
        
        # Fallback to selection if current_playlist_name isn't set
        if not target_name:
            selected_row = self.pl_listbox.get_selected_row()
            if selected_row:
                target_name = selected_row.get_child().get_text()

        # Block signals to prevent recursion/jitter during list clearing
        self.pl_listbox.handler_block_by_func(self.on_playlist_selected)
        self.refresh_playlists()
        self.pl_listbox.handler_unblock_by_func(self.on_playlist_selected)

        # Restore selection and refresh song list
        if target_name:
            for row in self.pl_listbox.get_children():
                if row.get_child().get_text() == target_name:
                    self.pl_listbox.select_row(row)
                    
                    # Update active view data silently (no transition)
                    view_data = self.playlist_views[self.current_view_index]
                    for child in view_data['listbox'].get_children():
                        view_data['listbox'].remove(child)
                    
                    songs = self.playlist_manager.get_songs(target_name)
                    for i, song in enumerate(songs):
                        r = PlaylistSongRow(song, i)
                        view_data['listbox'].add(r)
                    view_data['box'].show_all()
                    break

    def on_playlist_listbox_button_press(self, listbox, event):
        if event.button == 3: # Right click
            row = listbox.get_row_at_y(event.y)
            if row:
                self.show_playlist_context_menu(event, row)
            return True
        return False

    def show_playlist_context_menu(self, event, row):
        menu = Gtk.Menu()
        
        rename_item = Gtk.MenuItem(label="Rename Playlist")
        rename_item.connect("activate", lambda w: self.on_rename_playlist(row))
        menu.append(rename_item)

        delete_item = Gtk.MenuItem(label="Delete Playlist")
        delete_item.connect("activate", lambda w: self.on_delete_playlist(row))
        menu.append(delete_item)
        
        menu.show_all()
        menu.popup_at_pointer(event)

    def on_rename_playlist(self, row):
        old_name = row.get_child().get_text()
        dialog = Gtk.MessageDialog(
            transient_for=self.get_toplevel(),
            flags=0,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text=f"Rename '{old_name}' to:"
        )
        entry = Gtk.Entry()
        entry.set_text(old_name)
        dialog.get_content_area().add(entry)
        dialog.show_all()
        
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            new_name = entry.get_text()
            if new_name and new_name != old_name:
                if self.playlist_manager.rename_playlist(old_name, new_name):
                    self.refresh_playlists()
                    if hasattr(self, 'current_playlist_name') and self.current_playlist_name == old_name:
                        self.current_playlist_name = new_name
                        self.title_label.set_markup(f"<span size='large' weight='bold'>{new_name}</span>")
        dialog.destroy()

    def on_delete_playlist(self, row):
        name = row.get_child().get_text()
        
        # Confirmation Dialog
        dialog = Gtk.MessageDialog(
            transient_for=self.get_toplevel(),
            flags=0,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text="Delete Playlist"
        )
        dialog.format_secondary_text(f"Are you sure you want to delete '{name}'? This action cannot be undone.")
        
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            self.playlist_manager.remove_playlist(name)
            self.refresh_playlists()
            # Clear right side if current playlist was deleted
            if self.current_playlist_name == name:
                self.current_playlist_name = None
                self.right_stack.set_visible_child_name("empty")
                # Clear all buffered listboxes
                for view_data in self.playlist_views:
                    for child in view_data['listbox'].get_children():
                        view_data['listbox'].remove(child)
        
        dialog.destroy()

    def refresh_playlists(self):
        for child in self.pl_listbox.get_children():
            self.pl_listbox.remove(child)
            
        playlists = self.playlist_manager.get_playlists()
        for name in playlists:
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=name)
            label.set_xalign(0)
            row.add(label)
            self.pl_listbox.add(row)
        self.show_all()

    def on_new_playlist(self, widget):
        dialog = Gtk.MessageDialog(
            transient_for=self.get_toplevel(),
            flags=0,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text="Enter playlist name:"
        )
        entry = Gtk.Entry()
        dialog.get_content_area().add(entry)
        dialog.show_all()
        
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            name = entry.get_text()
            if name:
                self.playlist_manager.create_playlist(name)
                self.refresh_playlists()
        dialog.destroy()

    def on_playlist_selected(self, listbox, row):
        if not row: return
        new_playlist_name = row.get_child().get_text()
        
        # Toggle view index to trigger transition
        next_view_index = 1 - self.current_view_index
        view_data = self.playlist_views[next_view_index]
        
        self.current_playlist_name = new_playlist_name
        view_data['title'].set_markup(f"<span size='large' weight='bold'>{self.current_playlist_name}</span>")
        view_data['play_all'].show()
        view_data['shuffle'].show()
        
        # Clear and fill next listbox
        for child in view_data['listbox'].get_children():
            view_data['listbox'].remove(child)
            
        songs = self.playlist_manager.get_songs(self.current_playlist_name)
        for i, song in enumerate(songs):
            row = PlaylistSongRow(song, i)
            view_data['listbox'].add(row)
        
        view_data['box'].show_all()
        
        # Switch stack
        self.current_view_index = next_view_index
        self.right_stack.set_visible_child_name(f"playlist_{self.current_view_index}")

    def on_row_activated(self, listbox, row):
        # Play the whole playlist starting from this index
        if self.current_playlist_name:
            songs = self.playlist_manager.get_songs(self.current_playlist_name)
            self.play_playlist_callback(songs, row.index)

    def on_listbox_button_press(self, listbox, event):
        if event.button == 3: # Right click
            row = listbox.get_row_at_y(event.y)
            if row and hasattr(row, 'song'):
                self.show_song_context_menu(event, row.song)
            return True
        return False

    def show_song_context_menu(self, event, song):
        menu = Gtk.Menu()
        
        play_item = Gtk.MenuItem(label="Play Now")
        play_item.connect("activate", lambda w: self.play_callback(song))
        menu.append(play_item)
        
        add_queue_item = Gtk.MenuItem(label="Add to Queue")
        add_queue_item.connect("activate", lambda w: self.add_to_queue_callback(song))
        menu.append(add_queue_item)
        
        remove_item = Gtk.MenuItem(label="Remove from Playlist")
        if self.current_playlist_name:
            remove_item.connect("activate", lambda w, pn=self.current_playlist_name, s=song: self.on_remove_song(pn, s))
            menu.append(remove_item)
        
        menu.show_all()
        menu.popup_at_pointer(event)

    def on_play_all_clicked(self, widget):
        if self.current_playlist_name:
            songs = self.playlist_manager.get_songs(self.current_playlist_name)
            self.play_playlist_callback(songs, 0)

    def on_shuffle_clicked(self, widget):
        if self.current_playlist_name:
            songs = self.playlist_manager.get_songs(self.current_playlist_name).copy()
            if songs:
                random.shuffle(songs)
                self.play_playlist_callback(songs, 0)

    def on_remove_song(self, playlist_name, song):
        # Confirmation Dialog
        dialog = Gtk.MessageDialog(
            transient_for=self.get_toplevel(),
            flags=0,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text="Remove Song"
        )
        dialog.format_secondary_text(f"Are you sure you want to remove '{song['title']}' from '{playlist_name}'?")
        
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            songs = self.playlist_manager.get_songs(playlist_name)
            songs[:] = [s for s in songs if s['id'] != song['id']]
            self.playlist_manager.save()
        
        dialog.destroy()

class PlaylistSongRow(Gtk.ListBoxRow):
    def __init__(self, song, index):
        super().__init__()
        self.song = song
        self.index = index
        
        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        hbox.set_margin_top(10)
        hbox.set_margin_bottom(10)
        hbox.set_margin_start(10)
        hbox.set_margin_end(10)
        self.add(hbox)

        label = Gtk.Label(label=song['title'])
        label.set_xalign(0)
        label.set_ellipsize(3) # End
        hbox.pack_start(label, True, True, 0)
        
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
                hbox.pack_end(dur_label, False, False, 0)
            except (ValueError, TypeError):
                pass
