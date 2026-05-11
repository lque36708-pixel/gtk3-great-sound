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

        # Right side: Songs in selected playlist
        right_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        right_box.set_margin_top(10)
        right_box.set_margin_bottom(10)
        right_box.set_margin_start(10)
        right_box.set_margin_end(10)
        
        # Header for playlist (Title + Play All)
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.title_label = Gtk.Label()
        self.title_label.set_markup("<span size='large' weight='bold'>Select a playlist</span>")
        self.title_label.set_ellipsize(3) # End
        self.title_label.set_xalign(0)
        header_box.pack_start(self.title_label, True, True, 0)

        self.play_all_btn = Gtk.Button.new_from_icon_name("media-playback-start", Gtk.IconSize.BUTTON)
        self.play_all_btn.set_tooltip_text("Play All")
        self.play_all_btn.connect("clicked", self.on_play_all_clicked)
        self.play_all_btn.set_no_show_all(True) # Hidden by default
        header_box.pack_start(self.play_all_btn, False, False, 0)

        self.shuffle_btn = Gtk.Button.new_from_icon_name("media-playlist-shuffle-symbolic", Gtk.IconSize.BUTTON)
        self.shuffle_btn.set_tooltip_text("Shuffle Play")
        self.shuffle_btn.connect("clicked", self.on_shuffle_clicked)
        self.shuffle_btn.set_no_show_all(True)
        header_box.pack_start(self.shuffle_btn, False, False, 0)
        
        right_box.pack_start(header_box, False, False, 0)

        self.song_listbox = Gtk.ListBox()
        self.song_listbox.connect("row-activated", self.on_row_activated)
        self.song_listbox.connect("button-press-event", self.on_listbox_button_press)
        
        # Add Scroll for songs
        song_scroll = Gtk.ScrolledWindow()
        song_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        song_scroll.add(self.song_listbox)
        right_box.pack_start(song_scroll, True, True, 0)
        
        self.pack_start(right_box, True, True, 0)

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
                    # Manually trigger song list refresh to ensure it's up to date
                    self.on_playlist_selected(self.pl_listbox, row)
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
            if hasattr(self, 'current_playlist_name') and self.current_playlist_name == name:
                self.title_label.set_markup("<span size='large' weight='bold'>Select a playlist</span>")
                self.play_all_btn.hide()
                self.shuffle_btn.hide()
                for child in self.song_listbox.get_children():
                    self.song_listbox.remove(child)
        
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
        self.current_playlist_name = row.get_child().get_text()
        self.title_label.set_markup(f"<span size='large' weight='bold'>{self.current_playlist_name}</span>")
        self.play_all_btn.show()
        self.shuffle_btn.show()
        
        # Clear songs
        for child in self.song_listbox.get_children():
            self.song_listbox.remove(child)
            
        songs = self.playlist_manager.get_songs(self.current_playlist_name)
        for i, song in enumerate(songs):
            row = PlaylistSongRow(song, i)
            self.song_listbox.add(row)
        self.show_all()

    def on_row_activated(self, listbox, row):
        # Play the whole playlist starting from this index
        songs = self.playlist_manager.get_songs(self.current_playlist_name)
        self.play_playlist_callback(songs, row.index)

    def on_listbox_button_press(self, listbox, event):
        if event.button == 3: # Right click
            row = listbox.get_row_at_y(event.y)
            if row:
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
        if hasattr(self, 'current_playlist_name'):
            remove_item.connect("activate", lambda w, pn=self.current_playlist_name, s=song: self.on_remove_song(pn, s))
            menu.append(remove_item)
        
        menu.show_all()
        menu.popup_at_pointer(event)

    def on_play_all_clicked(self, widget):
        if hasattr(self, 'current_playlist_name'):
            songs = self.playlist_manager.get_songs(self.current_playlist_name)
            self.play_playlist_callback(songs, 0)

    def on_shuffle_clicked(self, widget):
        if hasattr(self, 'current_playlist_name'):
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
