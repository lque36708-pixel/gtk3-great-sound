import yt_dlp
import threading
from gi.repository import GLib

class Searcher:
    def __init__(self):
        self.ydl_opts = {
            'format': 'bestaudio/best',
            'quiet': True,
            'no_warnings': True,
            'extract_flat': True,
            'skip_download': True,
        }

    def search(self, query, callback, count=10):
        """
        Search for music on YouTube.
        Runs in a separate thread to avoid freezing the UI.
        """
        thread = threading.Thread(target=self._search_thread, args=(query, callback, count))
        thread.daemon = True
        thread.start()

    def _search_thread(self, query, callback, count):
        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                # Use custom count for results
                result = ydl.extract_info(f"ytsearch{count}:{query}", download=False)
                
                songs = []
                if 'entries' in result:
                    for entry in result['entries']:
                        songs.append({
                            'id': entry.get('id'),
                            'title': entry.get('title'),
                            'url': f"https://www.youtube.com/watch?v={entry.get('id')}",
                            'duration': entry.get('duration'),
                            'uploader': entry.get('uploader')
                        })
                
                # Update UI in main thread
                GLib.idle_add(callback, songs, None)
        except Exception as e:
            print(f"Search error: {e}")
            GLib.idle_add(callback, [], str(e))

    def get_stream_url(self, video_url, callback):
        """
        Get the actual audio stream URL for playback.
        """
        thread = threading.Thread(target=self._get_url_thread, args=(video_url, callback))
        thread.daemon = True
        thread.start()

    def _get_url_thread(self, video_url, callback):
        opts = {
            'format': 'bestaudio/best',
            'quiet': True,
            'no_warnings': True,
        }
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(video_url, download=False)
                stream_url = info.get('url')
                GLib.idle_add(callback, stream_url, None)
        except Exception as e:
            print(f"URL extraction error: {e}")
            GLib.idle_add(callback, None, str(e))
