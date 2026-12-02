
"""
player.py - MusicPlayer class.
"""

from pathlib import Path
import os
import pygame

SUPPORTED = (".mp3", ".wav")


def format_time(seconds):
    """83.7 -> '1:23'"""
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes}:{secs:02d}"


def find_tracks(folder):
    """Find all mp3 and wav files using os.listdir()."""

    folder = Path(folder)

    if not folder.exists():
        return []

    tracks = []

    for filename in os.listdir(folder):

        file_path = folder / filename

        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED:
            tracks.append(file_path)

    return sorted(tracks)


class MusicPlayer:

    def __init__(self, folder):

        self.tracks = find_tracks(folder)
        self.index = 0
        self.playing = False
        self.lengths = {}
        self.error = ""

        if not self.tracks:
            self.error = f"No .mp3 / .wav files found in {folder}"

        try:
            pygame.mixer.init()

        except pygame.error as problem:
            self.error = f"No audio device: {problem}"

    @property
    def can_play(self):
        return bool(self.tracks) and not self.error.startswith("No audio")

    def current(self):
        """Return current track."""
        return self.tracks[self.index] if self.tracks else None

    def length(self):

        track = self.current()

        if track is None:
            return 0

        if track not in self.lengths:
            try:
                self.lengths[track] = pygame.mixer.Sound(str(track)).get_length()

            except pygame.error:
                self.lengths[track] = 0

        return self.lengths[track]

    def position(self):

        if not self.playing:
            return 0

        milliseconds = pygame.mixer.music.get_pos()

        return max(milliseconds, 0) / 1000

    def play(self):

        if not self.can_play or self.playing:
            return

        try:
            pygame.mixer.music.load(str(self.current()))
            pygame.mixer.music.play()
            self.playing = True

        except pygame.error as problem:
            self.error = f"Can't play {self.current().name}: {problem}"

    def stop(self):

        if self.can_play:
            pygame.mixer.music.stop()

        self.playing = False

    def next(self):
        self._change_track(+1)

    def previous(self):
        self._change_track(-1)

    def _change_track(self, step):

        if not self.tracks:
            return

        was_playing = self.playing

        self.stop()

        self.index = (self.index + step) % len(self.tracks)

        if was_playing:
            self.play()
            

    def update(self):

        if self.playing and not pygame.mixer.music.get_busy():
            self.next()
