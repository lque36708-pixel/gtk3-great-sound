#!/bin/bash

# Cấp quyền cho các file script của Debian
chmod 755 build_deb/DEBIAN/postinst
chmod 755 build_deb/DEBIAN/prerm
chmod +x build_deb/usr/bin/great-sound

# Dọn dẹp các file rác trước khi đóng gói
find build_deb -name "__pycache__" -type d -exec rm -rf {} +
find build_deb -name "*.pyc" -delete

# Xây dựng gói .deb
dpkg-deb --build build_deb great-sound.deb

echo "-----------------------------------"
echo "Xong! File 'great-sound.deb' đã được tạo."
echo "Để cài đặt, hãy chạy: sudo apt install ./great-sound.deb"
echo "-----------------------------------"
