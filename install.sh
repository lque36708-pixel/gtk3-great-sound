# 1. Cài đặt các thư viện hệ thống
echo "Đang cài đặt các thư viện cần thiết..."
sudo apt update
sudo apt install -y python3-gi python3-gi-cairo gir1.2-gtk-3.0 libmpv1 python3-pip

# 2. Cài đặt các thư viện Python
echo "Đang cài đặt thư viện Python (pip)..."
pip3 install --break-system-packages yt-dlp python-mpv

# 3. Tạo file desktop để ứng dụng hiện trong Menu
INSTALL_DIR=$(pwd)
APP_NAME="Great Sound"
DESKTOP_FILE="$HOME/.local/share/applications/great-sound.desktop"

echo "Đang tạo shortcut ứng dụng..."

cat <<EOF > "$DESKTOP_FILE"
[Desktop Entry]
Name=$APP_NAME
GenericName=Music Player
Comment=Listen to music from YouTube
Exec=python3 "$INSTALL_DIR/main.py"
Icon=audio-headphones-symbolic
Terminal=false
Type=Application
Categories=Audio;AudioVideo;Player;
Keywords=Music;YouTube;Player;
EOF

chmod +x "$DESKTOP_FILE"
update-desktop-database "$HOME/.local/share/applications/"

echo "------------------------------------------------"
echo "Cài đặt hoàn tất!"
echo "Bạn có thể tìm thấy 'Great Sound' trong Menu ứng dụng."
echo "------------------------------------------------"
```