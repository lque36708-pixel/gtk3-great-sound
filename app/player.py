import mpv
from gi.repository import GLib

class Player:
    LOOP_NONE = 0
    LOOP_ONE = 1
    LOOP_ALL = 2

    def __init__(self):
        self.mpv = mpv.MPV(ytdl=True, video=False)
        self.queue = []
        self.current_index = -1
        self.loop_mode = self.LOOP_NONE
        
        self._on_progress_callback = None
        self._on_duration_callback = None
        self._on_track_changed_callback = None

        # Set up property observers
        @self.mpv.property_observer('time-pos')
        def on_time_pos(name, value):
            if self._on_progress_callback and value is not None:
                GLib.idle_add(self._on_progress_callback, value)

        @self.mpv.property_observer('duration')
        def on_duration(name, value):
            if self._on_duration_callback and value is not None:
                GLib.idle_add(self._on_duration_callback, value)

        @self.mpv.event_callback('end-file')
        def on_end(event):
            # reason == 0: EOF (natural end)
            # reason == 2: STOP (manual or starting new file)
            try:
                reason = event.data.reason if hasattr(event, 'data') and event.data else None
            except:
                reason = None
            
            # CRITICAL: Only act if the song finished naturally (EOF)
            if reason == 0:
                if self.loop_mode == self.LOOP_ONE:
                    GLib.idle_add(self._play_current)
                else:
                    GLib.idle_add(self.play_next)
            # If reason is 2 (STOP), it means we manually started a new song or stopped.
            # Do nothing to avoid infinite recursion.

    def set_queue(self, songs, start_index=0):
        self.queue = songs
        self.current_index = start_index
        self._play_current()

    def add_to_queue(self, song):
        # Check if song already in queue to avoid duplicates
        if not any(s['id'] == song['id'] for s in self.queue):
            self.queue.append(song)
            if self.current_index == -1:
                self.current_index = 0
                self._play_current()
            return True
        return False

    def play_next(self):
        if self.loop_mode == self.LOOP_ONE:
            self._play_current()
            return

        if self.current_index + 1 < len(self.queue):
            self.current_index += 1
            self._play_current()
        elif self.loop_mode == self.LOOP_ALL and len(self.queue) > 0:
            self.current_index = 0
            self._play_current()

    def play_prev(self):
        if self.loop_mode == self.LOOP_ONE:
            self._play_current()
            return

        if self.current_index > 0:
            self.current_index -= 1
            self._play_current()
        elif self.loop_mode == self.LOOP_ALL and len(self.queue) > 0:
            self.current_index = len(self.queue) - 1
            self._play_current()

    def play_at_index(self, index):
        if 0 <= index < len(self.queue):
            self.current_index = index
            self._play_current()

    def get_state(self):
        """Returns the current state of the player for persistence"""
        return {
            'queue': self.queue,
            'current_index': self.current_index,
            'loop_mode': self.loop_mode,
            'volume': self.mpv.volume,
            'position': self.mpv.time_pos if self.mpv.time_pos else 0
        }

    def load_state(self, state):
        """Restores static state values (queue, modes, volume)"""
        if not state: return
        self.queue = state.get('queue', [])
        self.current_index = state.get('current_index', -1)
        self.loop_mode = state.get('loop_mode', self.LOOP_NONE)
        self.mpv.volume = state.get('volume', 100)
        # Position needs to be handled after the song actually starts playing

    def _play_current(self):
        if 0 <= self.current_index < len(self.queue):
            # STOP immediately to avoid delay from previous song while fetching new URL
            self.mpv.stop()
            song = self.queue[self.current_index]
            if self._on_track_changed_callback:
                self._on_track_changed_callback(song)

    def play_url(self, url, paused=False):
        self.mpv.play(url)
        if paused:
            self.mpv.pause = True

    def pause(self):
        self.mpv.pause = not self.mpv.pause

    def stop(self):
        self.mpv.stop()
        self.queue = []
        self.current_index = -1

    def seek(self, position):
        self.mpv.seek(position, reference='absolute')

    def set_volume(self, volume):
        self.mpv.volume = volume

    def set_loop_mode(self, mode):
        self.loop_mode = mode

    def set_callbacks(self, progress=None, duration=None, track_changed=None):
        self._on_progress_callback = progress
        self._on_duration_callback = duration
        self._on_track_changed_callback = track_changed

    def is_paused(self):
        return self.mpv.pause

