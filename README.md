# Great Sound

A lightweight music player built with Python, GTK3, and MPV.

## Features
- **Online Streaming**: Seamless music playback from YouTube using `yt-dlp` and MPV.
- **Library & Playlists**: Save your favorite tracks into custom playlists for quick access.
- **Search Integration**: Easily find any song or artist directly within the app.
- **Modern UI**: Clean GTK3 interface with a responsive player bar and state persistence.

## Installation (Debian/Ubuntu)
Download the `.deb` package and install it using:
```bash
sudo apt install ./great-sound.deb
```

## Development Setup
1. **System Dependencies**:
   ```bash
   sudo apt install python3-gi gir1.2-gtk-3.0 libmpv-dev
   ```
2. **Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Run**:
   ```bash
   python3 main.py
   ```

## License
MIT
