# Launch Control Chords — template 3

The `LaunchControlChords` Remote Script turns each of the eight pads into a diatonic triad. It starts in C major. Top knob CC 21 selects the key, and middle knob CC 41 selects major in the lower half of its range or natural minor in the upper half. Live's status bar shows the key, scale and chord notes. Pad 8 plays the tonic triad an octave above pad 1.

The controller's template 3 sends pad notes 9, 10, 11, 12, 25, 26, 27 and 28, and both knob CCs, on MIDI channel 3. Configure the template in Novation Components if needed.

### Install and route MIDI on macOS

1. Install the shared Remote Script symlinks as described in the [root README](../README.md).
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
