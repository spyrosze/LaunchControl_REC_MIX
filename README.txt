# Launch Control REC-MIX — first prototype

Target: macOS + Ableton Live 10.1.43 (Python 2 Remote Script API)
Controller: original Novation Launch Control, User template 1.

## What this prototype does

- Top knobs (CC 21–28): volume for the selected track and the next seven tracks.
- Middle knobs (CC 41–48): pan for the same eight-track bank.
- Knobs use software pickup: they do not change a parameter until the physical knob crosses its current value.
- Left/right buttons (assumed CC 114/115): select previous/next track.
- Up/down buttons (assumed CC 116/117): select previous/next device on the selected track.
- Pads (assumed note numbers 9, 10, 11, 12, 25, 26, 27, 28):
  1. Arm selected track exclusively
  2. Toggle Arrangement Record
  3. Play
  4. Stop
  5. Undo
  6. Toggle metronome
  7. Toggle overdub
  8. Cycle monitoring IN/AUTO/OFF

## Important limitations

This is an initial, untested prototype. The CCs and note names were read from the Novation Components screenshot, not verified with a MIDI monitor. The four arrow directions are assumed in the order 114=left, 115=right, 116=up, 117=down; if wrong, edit the constants at the top of LaunchControlRecMix.py.

Pad LED feedback is included:
- ARM: red while the selected track is armed.
- REC: flashing red while record mode is enabled.
- PLAY: green while the transport is playing.
- STOP: dim red when stopped.
- UNDO: off, because it has no persistent state.
- METRO: amber while the metronome is enabled.
- OVERDUB: green while overdub is enabled.
- MONITOR: green for IN, amber for AUTO, and off for OFF.

The script uses Live's status bar messages for basic text feedback.

The volume parameter is controlled across its Live parameter range. We can refine the volume taper after the first test if it feels too sensitive near the bottom.

## Install

1. Quit Ableton Live.
2. In Finder, choose Go > Go to Folder…
3. Open:
   `~/Music/Ableton/User Library/`
4. Create a folder named `Remote Scripts` if it does not exist.
5. Put the complete `LaunchControl_REC_MIX` folder inside `Remote Scripts`.
6. Start Live.
7. Open Preferences > Link/MIDI.
8. In an empty Control Surface row, choose `LaunchControl_REC_MIX`.
9. Set Input and Output to the Launch Control MIDI port.
10. Ensure the Launch Control is set to User template 1 (`REC-MIX`).

If Live does not list the script, check that the folder nesting is:
`Remote Scripts/LaunchControl_REC_MIX/__init__.py`
and
`Remote Scripts/LaunchControl_REC_MIX/LaunchControlRecMix.py`

## First test

Use a disposable Live Set or save a copy first. Test track navigation, then one volume knob and one pan knob at low monitoring level. Confirm the pad and arrow assignments before relying on them during a real recording.
