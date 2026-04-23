import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

class HomePage(Gtk.Box):
    def __init__(self, switch_page_callback):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        self.set_valign(Gtk.Align.CENTER)
        self.set_halign(Gtk.Align.CENTER)
        
        self.switch_page_callback = switch_page_callback

        # Welcome Logo/Text
        welcome_label = Gtk.Label()
        welcome_label.set_markup("<span size='35000' weight='bold' foreground='#2196F3'>Great Sound</span>")
        self.pack_start(welcome_label, False, False, 0)

        desc_label = Gtk.Label(label="Your ultimate YouTube music companion for Linux.")
        desc_label.set_opacity(0.7)
        self.pack_start(desc_label, False, False, 10)

        # Quick Actions Box
        actions_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=20)
        actions_box.set_halign(Gtk.Align.CENTER)
        
        search_btn = self.create_big_button("system-search-symbolic", "Search Music", "search")
        library_btn = self.create_big_button("library-music-symbolic", "Your Library", "library")
        
        actions_box.pack_start(search_btn, False, False, 0)
        actions_box.pack_start(library_btn, False, False, 0)
        
        self.pack_start(actions_box, False, False, 30)

        # Simple Tip
        tip_label = Gtk.Label()
        tip_label.set_markup("<span size='small' style='italic'>Tip: Right-click on any song to add it to your playlists!</span>")
        tip_label.set_opacity(0.5)
        self.pack_start(tip_label, False, False, 0)

        self.show_all()

    def create_big_button(self, icon_name, text, target_page):
        btn = Gtk.Button()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(20)
        box.set_margin_bottom(20)
        box.set_margin_start(40)
        box.set_margin_end(40)
        
        icon = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.DIALOG)
        label = Gtk.Label(label=text)
        label.get_style_context().add_class("h4")
        
        box.pack_start(icon, False, False, 0)
        box.pack_start(label, False, False, 0)
        
        btn.add(box)
        btn.connect("clicked", lambda w: self.switch_page_callback(target_page))
        return btn
