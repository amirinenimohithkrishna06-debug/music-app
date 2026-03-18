from kivy.core.audio import SoundLoader
from kivy.clock import Clock

class MusicPlayer:
    def __init__(self):
        self.sound = None
        self.is_paused = False
        self.pause_pos = 0

    def load_and_play(self, filepath):
        self.stop()
        self.sound = SoundLoader.load(filepath)
        if self.sound:
            self.sound.play()
            self.is_paused = False
            self.pause_pos = 0

    def stop(self):
        if self.sound:
            self.sound.stop()
            self.sound.unload()
            self.sound = None
            self.is_paused = False
            self.pause_pos = 0

    def toggle_play_pause(self):
        if self.sound:
            if self.sound.state == 'play':
                self.pause_pos = self.sound.get_pos()
                self.sound.stop()
                self.is_paused = True
            else:
                self.sound.play()
                self.is_paused = False
                Clock.schedule_once(lambda dt: self._do_seek(self.pause_pos), 0.1)

    def _do_seek(self, pos):
        if self.sound:
            self.sound.seek(pos)