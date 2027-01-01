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
  1. Toggle arm on the selected track (arming disarms other tracks)
  2. Toggle Arrangement Record
  3. Play
  4. Stop
  5. Undo
  6. Toggle metronome
  7. Toggle overdub
  8. Toggle solo on the selected track

## Important limitations

This is an initial, untested prototype. The CCs and note names were read from the Novation Components screenshot, not verified with a MIDI monitor. The four arrow directions are assumed in the order 114=left, 115=right, 116=up, 117=down; if wrong, edit the constants at the top of LaunchControlRecMix.py.

Pad LED feedback is included:
- ARM: red while the selected track is armed.
- REC: full red while record mode is enabled, dim red otherwise.
- PLAY: green while the transport is playing.
- STOP: dim red when stopped.
- UNDO: off, because it has no persistent state.
- METRO: amber while the metronome is enabled.
- OVERDUB: green while overdub is enabled.
- SOLO: amber while the selected track is soloed.

## LED velocity values for reference

Normal use:

| Colour / state | Decimal | Hex |
| --- | ---: | --- |
| Off | 12 | 0Ch |
| Red (low) | 13 | 0Dh |
| Red (full) | 15 | 0Fh |
| Green (low) | 28 | 1Ch |
| Amber (low) | 29 | 1Dh |
| Green (full) | 60 | 3Ch |
| Yellow (full) | 62 | 3Eh |
| Amber (full) | 63 | 3Fh |

Flashing values:

| Colour | Decimal | Hex |
| --- | ---: | --- |
| Green (full) | 56 | 38h |
| Yellow (full) | 58 | 3Ah |
| Amber (full) | 59 | 3Bh |
| Red (full) | 11 | 0Bh |

Source: Novation Launch Control Programmer's Reference Guide:
https://fael-downloads-prod.focusrite.com/customer/prod/s3fs-public/novation/downloads/6958/launch-control-programmers-reference-guide.pdf

The script uses Live's status bar messages for basic text feedback.

The volume parameter is controlled across its Live parameter range. We can refine the volume taper after the first test if it feels too sensitive near the bottom.


## help
Setting	Recommended use
Monitor In	Playing instruments live without arming tracks
Monitor Auto	Playing, recording and looping instruments
Monitor Off	Clip playback without live input
Overdub On	Building existing MIDI loops
Overdub Off	Performing without adding notes to loops, when not recording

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

## Launch Control Chords — template 3

The `LaunchControlChords` Remote Script turns each of the eight pads into a diatonic triad. It starts in C major. Top knob CC 21 selects the key, and middle knob CC 41 selects major in the lower half of its range or natural minor in the upper half. Live's status bar shows the key, scale and chord notes. Pad 8 plays the tonic triad an octave above pad 1.

The controller's template 3 sends pad notes 9, 10, 11, 12, 25, 26, 27 and 28, and both knob CCs, on MIDI channel 3. Configure the template in Novation Components if needed.

### Install and route MIDI on macOS

1. Quit Live. Copy the `LaunchControlChords` folder into `~/Music/Ableton/User Library/Remote Scripts/`.
2. Open Audio MIDI Setup, choose Window > Show MIDI Studio, and double-click IAC Driver. Enable **Device is online** and use the existing Bus 1, or create a bus.
3. Start Live. In Preferences > Link/MIDI, select `LaunchControlChords` in a separate Control Surface row. Set its Input to Launch Control and its Output to IAC Driver Bus 1. Leave the REC-MIX row configured for template 1.
4. Enable **Track** for the IAC Driver Bus 1 input in MIDI Ports.
5. On an instrument track, set MIDI From to IAC Driver Bus 1 and channel 1. Arm the track with Monitor set to Auto, or set Monitor to In. Select template 3 on the Launch Control.

Live discovers each control surface from its own folder with an `__init__.py` file. The two surface entries have this layout:

    Remote Scripts/LaunchControl_REC_MIX/__init__.py
    Remote Scripts/LaunchControlChords/__init__.py

### Why the IAC bus is needed

The IAC Driver is a virtual MIDI cable built into macOS. The physical Launch Control sends a pad note on channel 3 to the chord Remote Script. The script sends the generated chord notes on channel 1 to its configured output, the IAC bus. Live receives those notes from the bus input and passes them to the instrument track. REC-MIX controls Live directly, so it does not need this extra MIDI route.

    Launch Control -> Chords Remote Script -> IAC bus -> instrument track

The IAC bus setup is needed once on each Mac. Once configured, the chord script runs when its control surface is selected in Live; no separate Terminal process is needed.
