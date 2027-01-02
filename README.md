# Launch Control Remote Scripts

- [REC-MIX instructions](LaunchControl_REC_MIX/README.md)
- [Chords instructions](LaunchControlChords/README.md)

## How it works

- The **controller** sends MIDI messages when you move knobs or press buttons, and can receive MIDI for feedback such as LEDs.
- The **script** defines what those MIDI messages do in Ableton Live and what feedback to send.
- **Ableton Live** loads the script as a control surface and connects it to the MIDI input and output you select in Preferences.

Different controllers can use the same script if their MIDI messages match what it expects. Feedback such as LEDs may be device-specific.

## Install on macOS

Quit Ableton Live, then create symlinks in the User Library's Remote Scripts folder. In Terminal, run these commands from the root of this repository:

```sh
mkdir -p "$HOME/Music/Ableton/User Library/Remote Scripts"
ln -s "$PWD/LaunchControl_REC_MIX" "$HOME/Music/Ableton/User Library/Remote Scripts/LaunchControl_REC_MIX"
ln -s "$PWD/LaunchControlChords" "$HOME/Music/Ableton/User Library/Remote Scripts/LaunchControlChords"
```

Each link must point to a folder containing its script's `__init__.py`. If a destination already exists, inspect it before creating the corresponding link. Keep the repository in place so the links remain valid. Start Live and follow the setup instructions for each script.
