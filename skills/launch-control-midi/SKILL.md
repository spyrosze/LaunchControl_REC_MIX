---
name: launch-control-midi
description: Use the repository's Novation Launch Control MIDI mappings and Ableton Live Remote Script conventions when creating or editing scripts for Launch Control templates.
---

# Launch Control MIDI

Use `LaunchControlRecMix.py` at the repository root as the source for the existing REC-MIX template and its Live Remote Script patterns. Its target is Ableton Live 10.1.x and the Python 2 `_Framework` API. Preserve compatibility when adapting that script unless the requested target differs.

## Existing REC-MIX template

The script assumes MIDI channel 1, represented as channel `0` in Live's Remote Script API. Its MIDI configuration comes from a Novation Components screenshot; it has not been verified on hardware. Do not assume that other templates use the same assignments or channel: obtain their actual Components configuration or MIDI input before assigning controls.

| Control | MIDI type | Numbers, in script order |
| --- | --- | --- |
| Top knobs | CC | 21–28 |
| Middle knobs | CC | 41–48 |
| Pads | Note | 9, 10, 11, 12, 25, 26, 27, 28 |
| Arrows | CC | left 116, right 117, up 114, down 115 |

The pad numbers assume Components' C-2 corresponds to MIDI note 0. Arrow direction assignments are also assumptions. Check both on the physical unit when possible.

The script creates listeners only for the first three knobs in each row: top CC 21/22/23 control volume, send 1, and loop start; middle CC 41/42/43 control pan, send 2, and loop end. The remaining declared knob CCs are unused. Loop controls use changes in absolute knob values to move by bars; mixer controls use pickup and reset it on track selection. Pads in the order above trigger arm, arrangement record, play, stop, undo, metronome, arrangement loop, and solo. Arrows select previous/next track and previous/next device.

For pad feedback the script uses Launch Control MK1 velocity values: off 12, red low 13, red full 15, amber low 29, amber full 63, green low 28, green full 60. These are the script's assumptions, not confirmed hardware behavior.

## Adapting a template

- Confirm the controller model, template, MIDI channel, control messages, desired actions, and Live version from available project context or the user; do not invent missing template mappings.
- Use `EncoderElement` with `MIDI_CC_TYPE` and absolute map mode for the existing absolute knobs; use momentary `ButtonElement` controls with `MIDI_NOTE_TYPE` for pads and `MIDI_CC_TYPE` for arrows as appropriate to the new template. Ignore zero-value releases for press actions.
- Reuse the existing listener, selected-track, pickup, LED feedback, and disconnect patterns where appropriate. Map only the controls and behavior requested for the new template, and keep template-specific constants explicit.
- Verify script syntax and mapping logic for the target Live version. Report any assumptions and hardware behavior that has not been tested.
