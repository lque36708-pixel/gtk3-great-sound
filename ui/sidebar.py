import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

class Sidebar(Gtk.Box):
    def __init__(self, callback):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_size_request(200, -1)
        self.set_name("sidebar")
        
        # Style
        context = self.get_style_context()
        context.add_class("sidebar-container")

        self.callback = callback

        # Navigation Items
        self.add_nav_item("Home", "home")
        self.add_nav_item("Search", "search")
        self.add_nav_item("Library", "library")

        self.show_all()

    def add_nav_item(self, label, name):
        button = Gtk.Button(label=label)
        button.set_alignment(0.1, 0.5) # Left align
        button.connect("clicked", lambda b: self.callback(name))
        self.pack_start(button, False, False, 5)
