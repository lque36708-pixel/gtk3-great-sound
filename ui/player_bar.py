import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

class PlayerBar(Gtk.Box):
    def __init__(self, player):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.set_margin_top(10)
        self.set_margin_bottom(10)
        self.set_margin_start(10)
        self.set_margin_end(10)
        
        self.player = player
        self.is_seeking = False

        # Track Info Label
        self.track_label = Gtk.Label(label="No track playing")
        self.track_label.set_ellipsize(3) # End
        self.track_label.set_max_width_chars(30)
        self.track_label.set_xalign(0)
        self.pack_start(self.track_label, False, False, 5)

        # Navigation Buttons
        self.prev_btn = Gtk.Button.new_from_icon_name("media-skip-backward", Gtk.IconSize.BUTTON)
        self.prev_btn.connect("clicked", lambda w: self.player.play_prev())
        self.pack_start(self.prev_btn, False, False, 0)

        # Play/Pause Button
        self.play_btn = Gtk.Button.new_from_icon_name("media-playback-start", Gtk.IconSize.BUTTON)
        self.play_btn.connect("clicked", self.on_play_pause)
        self.pack_start(self.play_btn, False, False, 0)

        self.next_btn = Gtk.Button.new_from_icon_name("media-skip-forward", Gtk.IconSize.BUTTON)
        self.next_btn.connect("clicked", lambda w: self.player.play_next())
        self.pack_start(self.next_btn, False, False, 0)

        # Progress Scale
        self.adjustment = Gtk.Adjustment(0, 0, 100, 1, 10, 0)
        self.scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=self.adjustment)
        self.scale.set_draw_value(False)
        self.scale.connect("button-press-event", self.on_scale_touch)
        self.scale.connect("button-release-event", self.on_scale_release)
        self.scale.connect("value-changed", self.on_scale_changed)
        self.pack_start(self.scale, True, True, 0)

        # Time Label
        self.time_label = Gtk.Label(label="00:00 / 00:00")
        self.pack_start(self.time_label, False, False, 0)

        # Loop Toggle (3-state)
        self.loop_mode = 0 # 0: None, 1: One, 2: All
        self.loop_btn = Gtk.Button()
        self.loop_btn.set_image(Gtk.Image.new_from_icon_name("media-playlist-repeat", Gtk.IconSize.BUTTON))
        self.loop_btn.connect("clicked", self.on_loop_clicked)
        self.pack_start(self.loop_btn, False, False, 0)

        # Queue Button (Popover)
        self.queue_btn = Gtk.Button.new_from_icon_name("view-list-symbolic", Gtk.IconSize.BUTTON)
        self.queue_btn.connect("clicked", self.on_queue_clicked)
        self.pack_start(self.queue_btn, False, False, 0)
        
        self.queue_popover = Gtk.Popover()
        self.queue_popover.set_relative_to(self.queue_btn)
        self.queue_popover.set_position(Gtk.PositionType.TOP)
        
        self.queue_listbox = Gtk.ListBox()
        self.queue_listbox.connect("row-activated", self.on_queue_row_activated)
        
        self.queue_scrolled = Gtk.ScrolledWindow()
        self.queue_scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.queue_scrolled.add(self.queue_listbox)
        self.queue_popover.add(self.queue_scrolled)

        # Volume Scale
        self.vol_adj = Gtk.Adjustment(100, 0, 100, 1, 10, 0)
        self.vol_scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=self.vol_adj)
        self.vol_scale.set_size_request(100, -1)
        self.vol_scale.connect("value-changed", self.on_volume_changed)
        self.pack_start(self.vol_scale, False, False, 0)

        self.current_duration = 0
        self.show_all()

    def sync_ui(self, state=None):
        if not state: return
        # Volume
        volume = state.get('volume', 100)
        self.vol_scale.set_value(volume)

        # Loop mode
        self.loop_mode = state.get('loop_mode', 0)
        self._update_loop_button_ui()

    def on_loop_clicked(self, widget):
        # Desired order: 0 (None) -> 2 (All) -> 1 (One)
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
        # Refresh queue list
        for child in self.queue_listbox.get_children():
            self.queue_listbox.remove(child)
            
        for i, song in enumerate(self.player.queue):
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=song['title'])
            label.set_xalign(0)
            label.set_margin_top(5)
            label.set_margin_bottom(5)
            label.set_margin_start(10)
            label.set_margin_end(10)
            if i == self.player.current_index:
                label.set_markup(f"<span foreground='#2196F3'><b>▶ {song['title']}</b></span>")
            row.add(label)
            self.queue_listbox.add(row)
            
        # Adjust size based on main window - much more compact
        window = self.get_toplevel()
        if isinstance(window, Gtk.Window):
            win_w, win_h = window.get_size()
            pop_w = min(400, win_w * 0.7)
            pop_h = min(450, win_h * 0.6)
            self.queue_scrolled.set_min_content_width(pop_w)
            self.queue_scrolled.set_min_content_height(pop_h)
            self.queue_listbox.set_size_request(pop_w, -1)
            
        self.queue_popover.show_all()

    def on_queue_row_activated(self, listbox, row):
        index = row.get_index()
        self.player.play_at_index(index)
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

    def on_loop_toggled(self, widget):
        self.player.set_loop(widget.get_active())
        
    def set_track_info(self, title):
        self.track_label.set_text(title)

    def set_playing(self, is_playing):
        if is_playing:
            self.play_btn.get_image().set_from_icon_name("media-playback-pause", Gtk.IconSize.BUTTON)
        else:
            self.play_btn.get_image().set_from_icon_name("media-playback-start", Gtk.IconSize.BUTTON)
