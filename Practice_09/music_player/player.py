"""
player.py - the MusicPlayer class (playlist + playback) for the Music Player.

pygame.mixer.music streams ONE track at a time: load() it, play() it, stop() it.
"""
from pathlib import Path

import pygame

SUPPORTED = (".wav", ".mp3", ".ogg")


def format_time(seconds):
    """83.7 -> '1:23'"""
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes}:{secs:02d}"


def find_tracks(folder):
    """All audio files inside 'folder' (and its sub-folders), sorted by path."""
    return sorted(p for p in Path(folder).rglob("*") if p.suffix.lower() in SUPPORTED)


class MusicPlayer:
    def __init__(self, folder):
        self.tracks = find_tracks(folder)    # the playlist
        self.index = 0                       # position in the playlist
        self.playing = False
        self.lengths = {}                    # cache: track path -> length in seconds
        self.error = ""
        if not self.tracks:
            self.error = f"No .wav / .mp3 / .ogg files found in {folder}"
        try:
            pygame.mixer.init()
        except pygame.error as problem:      # e.g. no sound card
            self.error = f"No audio device: {problem}"

    @property
    def can_play(self):
        return bool(self.tracks) and not self.error.startswith("No audio")

    def current(self):
        """Path of the selected track, or None if the playlist is empty."""
        return self.tracks[self.index] if self.tracks else None

    def length(self):
        """Length of the selected track in seconds (0 if it can't be read)."""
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
        """Seconds played so far in the selected track."""
        if not self.playing:
            return 0
        milliseconds = pygame.mixer.music.get_pos()    # -1 when nothing is playing
        return max(milliseconds, 0) / 1000

    # ----- the four commands ------------------------------------------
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
        self.index = (self.index + step) % len(self.tracks)    # % wraps around: after the last comes the first
        if was_playing:
            self.play()                                        # keep playing if music was on

    def update(self):
        """Call every frame: when a track ends by itself, start the next one."""
        if self.playing and not pygame.mixer.music.get_busy():
            self.next()
