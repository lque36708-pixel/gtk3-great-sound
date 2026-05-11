import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk

class QueuePanel(Gtk.Box):
    def __init__(self, player, close_callback):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.player = player
        self.close_callback = close_callback
        
        # Set a background color/style for the panel
        self.get_style_context().add_class("queue-panel")
        
        # Header
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        header_box.set_margin_top(15)
        header_box.set_margin_bottom(10)
        header_box.set_margin_start(15)
        header_box.set_margin_end(15)
        self.pack_start(header_box, False, False, 0)
        
        header_label = Gtk.Label()
        header_label.set_markup("<span size='large' weight='bold'>Playing Queue</span>")
        header_label.set_xalign(0)
        header_box.pack_start(header_label, True, True, 0)
        
        close_btn = Gtk.Button.new_from_icon_name("window-close-symbolic", Gtk.IconSize.BUTTON)
        close_btn.set_relief(Gtk.ReliefStyle.NONE)
        close_btn.connect("clicked", lambda w: self.close_callback())
        header_box.pack_end(close_btn, False, False, 0)
        
        # ListBox
        self.queue_listbox = Gtk.ListBox()
        self.queue_listbox.connect("row-activated", self.on_queue_row_activated)
        self.queue_listbox.connect("button-press-event", self.on_queue_button_press)
        
        self.queue_scrolled = Gtk.ScrolledWindow()
        self.queue_scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.queue_scrolled.add(self.queue_listbox)
        self.pack_start(self.queue_scrolled, True, True, 0)

        self.set_size_request(400, 500) # Fixed width and height

    def refresh(self):
        # Clear existing rows
        for child in self.queue_listbox.get_children():
            self.queue_listbox.remove(child)
            
        # Add Songs
        for i, song in enumerate(self.player.queue):
            is_active = (i == self.player.current_index)
            row = QueueRow(song, i, is_active)
            self.queue_listbox.add(row)
        
        self.show_all()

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
            self.refresh()

    def on_queue_row_activated(self, listbox, row):
        if hasattr(row, 'index'):
            self.player.play_at_index(row.index)
            # Maybe don't close on activation to allow quick selection?
            # Or close it: self.close_callback()
            self.refresh()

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
                dur_label.set_margin_end(5)
                hbox.pack_end(dur_label, False, False, 0)
            except (ValueError, TypeError):
                pass
