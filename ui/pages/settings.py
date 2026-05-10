import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk

class SettingsPage(Gtk.ScrolledWindow):
    def __init__(self, state_manager, on_settings_changed):
        super().__init__()
        self.state_manager = state_manager
        self.on_settings_changed = on_settings_changed
        self.settings = self.state_manager.load_settings()

        self.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        
        self.main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=25)
        self.main_box.set_margin_top(30)
        self.main_box.set_margin_bottom(30)
        self.main_box.set_margin_start(50)
        self.main_box.set_margin_end(50)
        self.add(self.main_box)

        # Title
        title_label = Gtk.Label()
        title_label.set_markup("<span size='xx-large' weight='bold'>Settings</span>")
        title_label.set_xalign(0)
        self.main_box.pack_start(title_label, False, False, 10)

        # Sections
        self.add_section("Playback")
        self.add_setting_row("Notifications", "Show desktop alerts when song changes", 
                             self.create_switch("notifications"))
        self.add_setting_row("Audio Quality", "Select your preferred streaming bitrate", 
                             self.create_combo("audio_quality", [("best", "High Quality"), ("worst", "Low Quality")]))
        self.add_setting_row("Auto Resume", "Continue playing where you left off at startup", 
                             self.create_switch("auto_resume"))

        self.add_section("Search")
        self.add_setting_row("Search Results", "Number of songs to fetch per search", 
                             self.create_combo("search_results_count", [("5", "5 results"), ("10", "10 results"), ("20", "20 results"), ("50", "50 results")]))

        self.add_section("Interface")
        self.add_setting_row("Pure Black Theme", "Optimized for OLED displays (Requires restart)", 
                             self.create_switch("pure_black"))

        self.add_section("System")
        reset_btn = Gtk.Button(label="Reset App Data")
        reset_btn.get_style_context().add_class("destructive-action")
        reset_btn.connect("clicked", self.on_reset_clicked)
        self.add_setting_row("Reset", "Clear all settings, playlists and history", reset_btn)

        # About Section
        self.add_about_section()

        self.setup_style()
        self.show_all()

    def add_section(self, title):
        label = Gtk.Label()
        label.set_markup(f"<span size='large' weight='bold' foreground='#2196F3'>{title}</span>")
        label.set_xalign(0)
        label.set_margin_top(10)
        self.main_box.pack_start(label, False, False, 0)
        
        self.current_listbox = Gtk.ListBox()
        self.current_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.current_listbox.get_style_context().add_class("settings-list")
        self.main_box.pack_start(self.current_listbox, False, False, 0)

    def add_setting_row(self, title, subtitle, widget):
        row = Gtk.ListBoxRow()
        row.get_style_context().add_class("settings-row")
        
        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=20)
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        
        title_label = Gtk.Label()
        title_label.set_markup(f"<b>{title}</b>")
        title_label.set_xalign(0)
        
        subtitle_label = Gtk.Label(label=subtitle)
        subtitle_label.set_xalign(0)
        subtitle_label.set_opacity(0.6)
        subtitle_label.get_style_context().add_class("caption")
        
        vbox.pack_start(title_label, False, False, 0)
        vbox.pack_start(subtitle_label, False, False, 0)
        hbox.pack_start(vbox, True, True, 0)
        
        widget.set_valign(Gtk.Align.CENTER)
        hbox.pack_start(widget, False, False, 0)
        
        row.add(hbox)
        self.current_listbox.add(row)

    def create_switch(self, key):
        sw = Gtk.Switch()
        sw.set_active(self.settings.get(key, True))
        sw.connect("state-set", lambda s, state: self.on_setting_changed(key, state))
        return sw

    def create_combo(self, key, options):
        combo = Gtk.ComboBoxText()
        for id, text in options:
            combo.append(id, text)
        combo.set_active_id(str(self.settings.get(key, "10")))
        combo.connect("changed", lambda c: self.on_setting_changed(key, c.get_active_id()))
        return combo

    def on_setting_changed(self, key, value):
        self.settings[key] = value
        self.state_manager.save_settings(self.settings)
        if self.on_settings_changed:
            self.on_settings_changed(self.settings)

    def on_reset_clicked(self, widget):
        dialog = Gtk.MessageDialog(
            transient_for=self.get_toplevel(),
            flags=0,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text="Reset Everything?"
        )
        dialog.format_secondary_text("This will delete all your playlists and settings. The app will close.")
        if dialog.run() == Gtk.ResponseType.OK:
            import shutil
            shutil.rmtree(self.state_manager.config_dir)
            Gtk.main_quit()
        dialog.destroy()

    def add_about_section(self):
        about_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        about_box.set_margin_top(20)
        
        name = Gtk.Label()
        name.set_markup("<span size='large' weight='bold'>Great Sound</span>")
        
        version = Gtk.Label(label="Version 1.0.1")
        version.set_opacity(0.5)
        
        author = Gtk.Label(label="Developed by Quoc Hung")
        author.set_opacity(0.5)
        
        about_box.pack_start(name, False, False, 0)
        about_box.pack_start(version, False, False, 0)
        about_box.pack_start(author, False, False, 0)
        
        self.main_box.pack_start(about_box, False, False, 20)

    def setup_style(self):
        css = """
            .settings-row {
                padding: 12px 15px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            }
            .settings-list {
                background: rgba(255, 255, 255, 0.03);
                border-radius: 10px;
                border: 1px solid rgba(255, 255, 255, 0.05);
                margin-top: 10px;
            }
            .destructive-action {
                color: #ff5555;
            }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css.encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
