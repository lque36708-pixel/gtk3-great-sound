import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

class PlayerBar(Gtk.Box):
    def __init__(self, player):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.player = player
        self.is_seeking = False
        
        # Overlay để phủ Spinner lên toàn bộ
        self.overlay = Gtk.Overlay()
        self.add(self.overlay)

        self.main_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.main_box.set_margin_top(10)
        self.main_box.set_margin_bottom(10)
        self.main_box.set_margin_start(10)
        self.main_box.set_margin_end(10)
        self.overlay.add(self.main_box)

        # Loading Spinner (Phủ toàn bộ)
        self.loading_spinner = Gtk.Spinner()
        self.loading_spinner.set_halign(Gtk.Align.CENTER)
        self.loading_spinner.set_valign(Gtk.Align.CENTER)
        self.overlay.add_overlay(self.loading_spinner)

        # Track Info Label
        self.track_label = Gtk.Label(label="No track playing")
        self.track_label.set_ellipsize(3) # End
        self.track_label.set_max_width_chars(30)
        self.track_label.set_xalign(0)
        self.main_box.pack_start(self.track_label, False, False, 5)

        # Navigation Buttons
        self.prev_btn = Gtk.Button.new_from_icon_name("media-skip-backward", Gtk.IconSize.BUTTON)
        self.prev_btn.set_tooltip_text("Previous (p)")
        self.prev_btn.connect("clicked", lambda w: self.player.play_prev())
        self.main_box.pack_start(self.prev_btn, False, False, 0)

        # Play/Pause Button
        self.play_btn = Gtk.Button.new_from_icon_name("media-playback-start", Gtk.IconSize.BUTTON)
        self.play_btn.set_tooltip_text("Play/Pause (space)")
        self.play_btn.connect("clicked", self.on_play_pause)
        self.main_box.pack_start(self.play_btn, False, False, 0)

        self.next_btn = Gtk.Button.new_from_icon_name("media-skip-forward", Gtk.IconSize.BUTTON)
        self.next_btn.set_tooltip_text("Next (n)")
        self.next_btn.connect("clicked", lambda w: self.player.play_next())
        self.main_box.pack_start(self.next_btn, False, False, 0)

        # Progress Scale
        self.adjustment = Gtk.Adjustment(0, 0, 100, 1, 10, 0)
        self.scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=self.adjustment)
        self.scale.set_draw_value(False)
        self.scale.set_hexpand(True) # Quan trọng: để nó mở rộng ra chiếm không gian
        self.scale.connect("button-press-event", self.on_scale_touch)
        self.scale.connect("button-release-event", self.on_scale_release)
        self.scale.connect("value-changed", self.on_scale_changed)
        self.main_box.pack_start(self.scale, True, True, 0)

        # Time Label
        self.time_label = Gtk.Label(label="00:00 / 00:00")
        self.main_box.pack_start(self.time_label, False, False, 0)

        # Loop Toggle (3-state)
        self.loop_mode = 0 # 0: None, 1: One, 2: All
        self.loop_btn = Gtk.Button()
        self.loop_btn.set_image(Gtk.Image.new_from_icon_name("media-playlist-repeat-symbolic", Gtk.IconSize.BUTTON))
        self.loop_btn.connect("clicked", self.on_loop_clicked)
        self.main_box.pack_start(self.loop_btn, False, False, 0)

        # Queue Button (Popover)
        self.queue_btn = Gtk.Button.new_from_icon_name("view-list-symbolic", Gtk.IconSize.BUTTON)
        self.queue_btn.connect("clicked", self.on_queue_clicked)
        self.main_box.pack_start(self.queue_btn, False, False, 0)
        
        self.queue_popover = Gtk.Popover()
        self.queue_popover.set_relative_to(self.queue_btn)
        self.queue_popover.set_position(Gtk.PositionType.TOP)
        self.queue_popover.set_transitions_enabled(True)
        
        # Container cho Popover để tách biệt Header và ListBox cuộn
        queue_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.queue_popover.add(queue_vbox)

        # Tiêu đề cố định
        header_label = Gtk.Label()
        header_label.set_markup("<span size='large' weight='bold'>Playing Queue</span>")
        header_label.set_xalign(0)
        header_label.set_margin_top(10)
        header_label.set_margin_bottom(10)
        header_label.set_margin_start(15)
        header_label.set_margin_end(15)
        queue_vbox.pack_start(header_label, False, False, 0)
        
        self.queue_listbox = Gtk.ListBox()
        self.queue_listbox.connect("row-activated", self.on_queue_row_activated)
        self.queue_listbox.connect("button-press-event", self.on_queue_button_press)
        
        self.queue_scrolled = Gtk.ScrolledWindow()
        self.queue_scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.queue_scrolled.add(self.queue_listbox)
        queue_vbox.pack_start(self.queue_scrolled, True, True, 0)

        # Volume Scale
        self.vol_adj = Gtk.Adjustment(100, 0, 100, 1, 10, 0)
        self.vol_scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=self.vol_adj)
        self.vol_scale.set_size_request(100, -1)
        self.vol_scale.connect("value-changed", self.on_volume_changed)
        self.main_box.pack_start(self.vol_scale, False, False, 0)

        self.current_duration = 0
        self.set_active(False) # Start inactive
        self.show_all()

    def set_active(self, active):
        self.main_box.set_sensitive(active)

    def show_loading(self, show):
        if show:
            self.loading_spinner.start()
            self.loading_spinner.show()
            self.main_box.set_sensitive(False)
        else:
            self.loading_spinner.stop()
            self.loading_spinner.hide()
            self.main_box.set_sensitive(True)

    def sync_ui(self, state=None):
        if not state: return
        volume = state.get('volume', 100)
        self.vol_scale.set_value(volume)
        self.loop_mode = state.get('loop_mode', 0)
        self._update_loop_button_ui()

    def on_loop_clicked(self, widget):
        if self.loop_mode == 0:
            self.loop_mode = 2
        elif self.loop_mode == 2:
            self.loop_mode = 1
        else:
            self.loop_mode = 0
            
        self.player.set_loop_mode(self.loop_mode)
        self._update_loop_button_ui()

    def _update_loop_button_ui(self):
        image = self.loop_btn.get_image()
        if self.loop_mode == 0:
            image.set_from_icon_name("media-playlist-repeat-symbolic", Gtk.IconSize.BUTTON)
            self.loop_btn.set_opacity(0.3)
            self.loop_btn.set_tooltip_text("Loop: None")
        elif self.loop_mode == 2:
            image.set_from_icon_name("media-playlist-repeat-symbolic", Gtk.IconSize.BUTTON)
            self.loop_btn.set_opacity(1.0)
            self.loop_btn.set_tooltip_text("Loop: All")
        elif self.loop_mode == 1:
            image.set_from_icon_name("media-playlist-repeat-song-symbolic", Gtk.IconSize.BUTTON)
            self.loop_btn.set_opacity(1.0)
            self.loop_btn.set_tooltip_text("Loop: One")

    def on_queue_clicked(self, widget):
        # Clear existing rows
        for child in self.queue_listbox.get_children():
            self.queue_listbox.remove(child)
            
        # Add Songs
        for i, song in enumerate(self.player.queue):
            is_active = (i == self.player.current_index)
            row = QueueRow(song, i, is_active)
            self.queue_listbox.add(row)
        
        window = self.get_toplevel()
        if isinstance(window, Gtk.Window):
            win_w, win_h = window.get_size()
            pop_w = min(550, win_w * 0.9)
            pop_h = min(500, win_h * 0.7)

            # Ép chiều rộng cho cả ScrolledWindow và ListBox
            self.queue_scrolled.set_min_content_width(pop_w)
            self.queue_scrolled.set_min_content_height(pop_h)
            self.queue_listbox.set_size_request(pop_w, -1)

        self.queue_popover.hide() # Force reset for entrance animation
        self.queue_popover.show_all()
        self.queue_popover.popup()


    def on_queue_button_press(self, listbox, event):
        if event.button == 3: # Right click
            row = listbox.get_row_at_y(event.y)
            if row and hasattr(row, 'song'):
                self.show_queue_context_menu(event, row)
            return True
        return False

    def show_queue_context_menu(self, event, row):
        menu = Gtk.Menu()
        remove_item = Gtk.MenuItem(label="Remove from Queue")
        remove_item.connect("activate", lambda w: self.on_remove_from_queue(row))
        menu.append(remove_item)
        menu.show_all()
        menu.popup_at_pointer(event)

    def on_remove_from_queue(self, row):
        song = row.song
        if song in self.player.queue:
            index = self.player.queue.index(song)
            self.player.queue.pop(index)
            if index < self.player.current_index:
                self.player.current_index -= 1
            elif index == self.player.current_index:
                if len(self.player.queue) > 0:
                    self.player.current_index = min(index, len(self.player.queue) - 1)
                    self.player._play_current()
                else:
                    self.player.stop()
            self.on_queue_clicked(None)

    def on_queue_row_activated(self, listbox, row):
        if hasattr(row, 'index'):
            self.player.play_at_index(row.index)
            self.queue_popover.popdown()

    def update_progress(self, current_time):
        if not self.is_seeking:
            self.scale.set_value(current_time)
            self.update_time_label(current_time, self.current_duration)

    def set_duration(self, duration):
        self.current_duration = duration
        self.scale.set_range(0, duration)
        self.update_time_label(self.scale.get_value(), duration)

    def update_time_label(self, current, total):
        cur_min, cur_sec = divmod(int(current), 60)
        tot_min, tot_sec = divmod(int(total), 60)
        self.time_label.set_text(f"{cur_min:02}:{cur_sec:02} / {tot_min:02}:{tot_sec:02}")

    def on_play_pause(self, widget):
        self.player.pause()
        if self.player.is_paused():
            self.play_btn.get_image().set_from_icon_name("media-playback-start", Gtk.IconSize.BUTTON)
        else:
            self.play_btn.get_image().set_from_icon_name("media-playback-pause", Gtk.IconSize.BUTTON)

    def on_scale_touch(self, widget, event):
        self.is_seeking = True

    def on_scale_release(self, widget, event):
        val = self.scale.get_value()
        self.player.seek(val)
        self.is_seeking = False

    def on_scale_changed(self, widget):
        if self.is_seeking:
            val = self.scale.get_value()
            self.update_time_label(val, self.current_duration)

    def on_volume_changed(self, widget):
        val = self.vol_scale.get_value()
        self.player.set_volume(val)

    def set_track_info(self, title):
        self.track_label.set_text(title)

    def set_playing(self, is_playing):
        if is_playing:
            self.play_btn.get_image().set_from_icon_name("media-playback-pause", Gtk.IconSize.BUTTON)
        else:
            self.play_btn.get_image().set_from_icon_name("media-playback-start", Gtk.IconSize.BUTTON)

    def reset_ui(self):
        """Resets the progress bar and time labels to initial state"""
        self.is_seeking = False
        self.scale.set_value(0)
        self.current_duration = 0
        self.time_label.set_text("00:00 / --:--")

class QueueRow(Gtk.ListBoxRow):
    def __init__(self, song, index, is_active):
        super().__init__()
        self.song = song
        self.index = index
        
        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        hbox.set_margin_top(8)
        hbox.set_margin_bottom(8)
        hbox.set_margin_start(8)
        hbox.set_margin_end(8)
        self.add(hbox)
        
        # Status Icon/Index
        if is_active:
            status_icon = Gtk.Image.new_from_icon_name("media-playback-start-symbolic", Gtk.IconSize.MENU)
            status_icon.get_style_context().add_class("active-song-icon")
            hbox.pack_start(status_icon, False, False, 5)
        else:
            idx_label = Gtk.Label(label=str(index + 1))
            idx_label.set_opacity(0.5)
            idx_label.set_size_request(20, -1)
            hbox.pack_start(idx_label, False, False, 5)
            
        # Info Box (Title + Uploader)
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        hbox.pack_start(vbox, True, True, 0)
        
        title_label = Gtk.Label()
        title_label.set_ellipsize(3) # End
        title_label.set_xalign(0)
        if is_active:
            title_label.set_markup(f"<span foreground='#2196F3' weight='bold'>{song['title']}</span>")
        else:
            title_label.set_text(song['title'])
        vbox.pack_start(title_label, True, True, 0)
        
        uploader_label = Gtk.Label(label=song.get('uploader', 'Unknown'))
        uploader_label.set_xalign(0)
        uploader_label.set_opacity(0.6)
        uploader_label.get_style_context().add_class("dim-label")
        vbox.pack_start(uploader_label, True, True, 0)
        
        # Duration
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
                dur_label.set_opacity(0.5)
                dur_label.set_margin_end(15) # Thêm khoảng trống 15px để né thanh cuộn
                hbox.pack_end(dur_label, False, False, 0)
            except (ValueError, TypeError):
                pass
