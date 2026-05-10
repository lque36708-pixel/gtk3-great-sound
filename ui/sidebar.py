import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk

class Sidebar(Gtk.Box):
    def __init__(self, callback):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_size_request(200, -1)
        
        self.callback = callback

        # Apply CSS for better styling
        self.setup_style()

        # Add a bit of top margin
        self.set_margin_top(10)

        # Navigation Items with icons
        self.add_nav_item("Home", "home", "go-home-symbolic")
        self.add_nav_item("Search", "search", "system-search-symbolic")
        self.add_nav_item("Library", "library", "audio-x-generic-symbolic")

        # Spacer to push settings to the bottom
        spacer = Gtk.Box()
        self.pack_start(spacer, True, True, 0)

        self.add_nav_item("Settings", "settings", "emblem-system-symbolic")

        self.show_all()

    def setup_style(self):
        css = """
            .sidebar-button {
                padding: 10px 15px;
                font-size: 14px;
                border: none;
                border-radius: 6px;
                background: transparent;
                margin: 1px 5px;
                outline: none;
                box-shadow: none;
            }
            .sidebar-button:hover {
                background-color: rgba(255, 255, 255, 0.08);
            }
            .sidebar-button:active {
                background-color: rgba(255, 255, 255, 0.12);
            }
            .sidebar-button image {
                margin-right: 10px;
            }
            /* Remove the focus rectangle/ellipse */
            button:focus {
                outline: none;
                box-shadow: none;
            }
        """
        style_provider = Gtk.CssProvider()
        style_provider.load_from_data(css.encode())
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            style_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def add_nav_item(self, label_text, name, icon_name):
        button = Gtk.Button()
        button.get_style_context().add_class("sidebar-button")
        
        # Internal box to hold icon and label
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        
        icon = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.BUTTON)
        box.pack_start(icon, False, False, 0)
        
        label = Gtk.Label(label=label_text)
        box.pack_start(label, False, False, 0)
        
        button.add(box)
        button.connect("clicked", lambda b: self.callback(name))
        
        self.pack_start(button, False, False, 0)
