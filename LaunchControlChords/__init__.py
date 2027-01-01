# Ableton Live 10.1 Remote Script (Python 2).
# Surface input: physical Launch Control. Surface output: macOS IAC chord bus.
# Instrument track input: the same IAC bus, MIDI channel 1.
import Live
from _Framework.ButtonElement import ButtonElement
from _Framework.ControlSurface import ControlSurface
from _Framework.EncoderElement import EncoderElement
from _Framework.InputControlElement import MIDI_CC_TYPE, MIDI_NOTE_TYPE

INPUT_CHANNEL = 2  # MIDI channel 3, zero-based.
OUTPUT_CHANNEL = 0  # MIDI channel 1, zero-based.
PADS = (9, 10, 11, 12, 25, 26, 27, 28)
KEY_CC = 21
SCALE_CC = 41
NOTE_NAMES = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')
ROOT_NOTE = 60

# Semitones above the tonic:
# Major:         0, 2, 4, 5, 7, 9, 11 (C D E  F G A  B  in C)
# Natural minor: 0, 2, 3, 5, 7, 8, 10 (C D Eb F G Ab Bb in C)
# Each pad stacks the root, third, and fifth of its scale degree.
# Pad 8 repeats the tonic triad an octave above pad 1.
SCALES = ((0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 10))


def create_instance(c_instance):
    return LaunchControlChords(c_instance)


class LaunchControlChords(ControlSurface):
    def __init__(self, c_instance):
        ControlSurface.__init__(self, c_instance)
        self._key = 0
        self._minor = False
        self._held = {}
        self._note_counts = {}
        with self.component_guard():
            self._key_knob = EncoderElement(
                MIDI_CC_TYPE, INPUT_CHANNEL, KEY_CC, Live.MidiMap.MapMode.absolute)
            self._scale_knob = EncoderElement(
                MIDI_CC_TYPE, INPUT_CHANNEL, SCALE_CC, Live.MidiMap.MapMode.absolute)
            self._key_knob.add_value_listener(self._set_key)
            self._scale_knob.add_value_listener(self._set_scale)
            self._pads = []
            for index, note in enumerate(PADS):
                pad = ButtonElement(True, MIDI_NOTE_TYPE, INPUT_CHANNEL, note)
                pad.add_value_listener(lambda value, i=index: self._on_pad(i, value))
                self._pads.append(pad)
        self._show_state()

    def _show_state(self, detail=''):
        self.show_message('Chords: %s %s%s' % (
            NOTE_NAMES[self._key], 'natural minor' if self._minor else 'major', detail))

    def _set_key(self, value):
        self._key = value * 12 // 128
        self._show_state()

    def _set_scale(self, value):
        self._minor = value >= 64
        self._show_state()

    def _on_pad(self, index, velocity):
        self._release(index)
        if not velocity:
            return
        scale = SCALES[self._minor]
        notes = tuple(ROOT_NOTE + self._key + scale[degree % 7] + 12 * (degree // 7)
                      for degree in (index, index + 2, index + 4))
        self._held[index] = notes
        for note in notes:
            count = self._note_counts.get(note, 0)
            self._note_counts[note] = count + 1
            if count == 0:
                self._send_midi((0x90 | OUTPUT_CHANNEL, note, velocity), optimized=False)
        labels = ' '.join(NOTE_NAMES[note % 12] for note in notes)
        self._show_state(' | Pad %d: %s' % (index + 1, labels))

    def _release(self, index):
        # Release the original pitches even if a knob moved while the pad was held.
        # Shared notes stay on until every pad using them is released.
        for note in self._held.pop(index, ()):
            count = self._note_counts[note] - 1
            if count:
                self._note_counts[note] = count
            else:
                del self._note_counts[note]
                self._send_midi((0x80 | OUTPUT_CHANNEL, note, 0), optimized=False)

    def disconnect(self):
        try:
            for index in list(self._held):
                self._release(index)
        finally:
            ControlSurface.disconnect(self)
