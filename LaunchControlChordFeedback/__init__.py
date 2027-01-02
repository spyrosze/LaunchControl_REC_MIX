# Ableton Live 10.1 Remote Script (Python 2): status-bar feedback only.
# Input: the virtual 'Launch Control Chords' MIDI port, channel 16.
from _Framework.ControlSurface import ControlSurface
from _Framework.EncoderElement import EncoderElement
from _Framework.InputControlElement import MIDI_CC_TYPE
import Live

NAMES = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')
SCALES = ((0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 10))


def create_instance(c_instance):
    return ChordFeedback(c_instance)


class ChordFeedback(ControlSurface):
    def __init__(self, c_instance):
        ControlSurface.__init__(self, c_instance)
        self._key = 0
        self._minor = 0
        self._controls = []
        with self.component_guard():
            for cc in (20, 21, 22):
                control = EncoderElement(MIDI_CC_TYPE, 15, cc, Live.MidiMap.MapMode.absolute)
                control.add_value_listener(lambda value, sender, n=cc: self._receive(n, value),
                                           identify_sender=True)
                self._controls.append(control)
        self.show_message('Chords: C major')

    def _receive(self, cc, value):
        if cc == 20 and value < 12:
            self._key = value
        elif cc == 21 and value < 2:
            self._minor = value
        elif cc == 22 and value < 8:
            scale = SCALES[self._minor]
            notes = [NAMES[(self._key + scale[d % 7]) % 12]
                     for d in (value, value + 2, value + 4)]
            intervals = tuple((scale[(value + offset) % 7] - scale[value % 7]) % 12
                              for offset in (2, 4))
            quality = {(4, 7): 'major', (3, 7): 'minor',
                       (3, 6): 'diminished'}[intervals]
            self.show_message('Chords: %s %s | pad %d: %s %s (%s)' % (
                NAMES[self._key], 'minor' if self._minor else 'major',
                value + 1, notes[0], quality, ' '.join(notes)))
            return
        self.show_message('Chords: %s %s' % (
            NAMES[self._key], 'minor' if self._minor else 'major'))

    def disconnect(self):
        for control in self._controls:
            control.disconnect()
        ControlSurface.disconnect(self)
