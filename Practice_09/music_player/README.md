# Music Player

Keyboard-controlled player built on `pygame.mixer`.

| Key | Action |
|-----|--------|
| **P** | Play the selected track |
| **S** | Stop |
| **N** | Next track (keeps playing if music was playing) |
| **B** | Previous track (Back) |
| **Q** | Quit |

The window shows the current track, its number in the playlist, playing/stopped status,
a progress bar with `played / total` time, and the playlist. When a track ends, the next one
starts automatically.

Playlist: every `.wav`, `.mp3` and `.ogg` file in `music/` (sub-folders included, sorted by name).
`track1.wav`-`track3.wav` are short synthesized sample tunes; add your own songs to the same folder.

Run: `python main.py` (needs `pygame`, see `../requirements.txt`).

Files: `main.py` (window, keys, drawing), `player.py` (the `MusicPlayer` class: playlist and playback).
