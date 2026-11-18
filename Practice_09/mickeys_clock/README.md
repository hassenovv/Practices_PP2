# Mickey's Clock

A clock that shows the current **minutes and seconds** of the system time.

- **Right hand = minutes**, **left hand = seconds** (the same picture, mirrored).
- Time is read from the system clock every frame, so it is always in sync.
- A digital `MM:SS` display is shown under the face.

Run: `python main.py` (needs `pygame`, see `../requirements.txt`).

## Hand picture
`images/mickey_hand.png` is a simple original cartoon hand (pointing up, pivot at the bottom
middle). To use your own Mickey hand image, replace that file with a picture of a hand
**pointing straight up** with a transparent background and the wrist at the bottom.
If the file is missing the program draws a plain arrow instead.

Files: `main.py` (window, face, loop), `clock.py` (time -> angles, rotating the hands).
