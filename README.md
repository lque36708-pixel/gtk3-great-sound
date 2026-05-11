# Great Sound

Great Sound is a lightweight, open-source music player designed to bring your favorite music from the web directly to your desktop. It combines a clean GTK3 interface with the powerful `mpv` media engine, allowing for a seamless listening experience.

## Getting Started

### Installation (Debian/Ubuntu)
The easiest way to install Great Sound on Debian-based systems is via our pre-built `.deb` package.

1. **Download**: Obtain the latest `great-sound.deb` from the [Releases page](https://github.com/your-username/great-sound/releases).
2. **Install**: 
   - **Graphical Method**: Simply double-click the downloaded `.deb` file to open it in your system's Software Installer/Package Manager and click "Install".
   - **Terminal Method**: Alternatively, run the following command in your terminal:
     ```bash
     sudo apt install ./great-sound.deb
     ```
3. **Launch**: Find "Great Sound" in your application menu.

---

## Features
*   **YouTube Streaming**: Effortlessly stream music directly from YouTube via `yt-dlp`.
*   **Playlist Management**: Organize your music into custom playlists.
*   **Global Search**: Integrated search bar to find tracks and artists quickly.
*   **State Persistence**: The app remembers your queue and settings between sessions.
*   **Keyboard Shortcuts**:
    *   `Space`: Play/Pause
    *   `N`: Next Track
    *   `P`: Previous Track

---

## Technical Overview

Great Sound is architected with a modular Python approach:

### Core Dependencies
*   **UI Framework**: GTK3 (via `PyGObject`).
*   **Playback Engine**: `python-mpv` (a wrapper for `libmpv`).
*   **Streaming Logic**: `yt-dlp`.

### Directory Structure
*   `/app`: Handles business logic (Playback control, Search API, Playlist management, State saving).
*   `/ui`: Contains the GTK3 window structures and page layouts.
*   `/main.py`: Entry point for the application.

### Development Setup
If you want to contribute or run from source, follow these steps:

1. **Install System Dependencies**:
   ```bash
   sudo apt update
   sudo apt install python3-gi gir1.2-gtk-3.0 libmpv-dev python3-pip
   ```
2. **Install Python Requirements**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Running the App**:
   ```bash
   python3 main.py
   ```

## License
This project is licensed under the **MIT License**.
