#!/usr/bin/env python3
"""Launch Control template 3 -> diatonic chords via a macOS virtual MIDI port.

Uses only Python's standard library and macOS CoreMIDI; no packages to install.
Run: python3 launch_control_chords.py
In Live, use 'Launch Control Chords' as the MIDI track input (channel 1).
Select the same port as the input of the LaunchControlChordFeedback surface.
Do not enable the port as a track input for all channels: channel 16 carries
feedback messages for the Remote Script, not musical notes.
"""

import ctypes as ct
import ctypes.util
import queue
import sys


class CoreMIDI:
    """Minimal CoreMIDI input and virtual source for macOS."""
    def __init__(self):
        self.midi = ct.CDLL('/System/Library/Frameworks/CoreMIDI.framework/CoreMIDI')
        self.cf = ct.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
        self.cf.CFStringCreateWithCString.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_uint32]
        self.cf.CFStringCreateWithCString.restype = ct.c_void_p
        self.cf.CFStringGetCString.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_long, ct.c_uint32]
        self.cf.CFRelease.argtypes = [ct.c_void_p]
        self.midi.MIDIGetNumberOfSources.restype = ct.c_ulong
        self.midi.MIDIGetSource.argtypes = [ct.c_ulong]
        self.midi.MIDIGetSource.restype = ct.c_uint32
        self.midi.MIDIObjectGetStringProperty.argtypes = [ct.c_uint32, ct.c_void_p, ct.POINTER(ct.c_void_p)]
        self.midi.MIDIClientCreate.argtypes = [ct.c_void_p, ct.c_void_p, ct.c_void_p, ct.POINTER(ct.c_uint32)]
        self.callback_type = ct.CFUNCTYPE(None, ct.c_void_p, ct.c_void_p, ct.c_void_p)
        self.midi.MIDIInputPortCreate.argtypes = [ct.c_uint32, ct.c_void_p, self.callback_type, ct.c_void_p, ct.POINTER(ct.c_uint32)]
        self.midi.MIDISourceCreate.argtypes = [ct.c_uint32, ct.c_void_p, ct.POINTER(ct.c_uint32)]
        self.midi.MIDIPortConnectSource.argtypes = [ct.c_uint32, ct.c_uint32, ct.c_void_p]
        self.midi.MIDIPacketListInit.argtypes = [ct.c_void_p]
        self.midi.MIDIPacketListInit.restype = ct.c_void_p
        self.midi.MIDIPacketListAdd.argtypes = [ct.c_void_p, ct.c_ulong, ct.c_void_p, ct.c_uint64, ct.c_ulong, ct.c_void_p]
        self.midi.MIDIPacketListAdd.restype = ct.c_void_p
        self.midi.MIDIReceived.argtypes = [ct.c_uint32, ct.c_void_p]
        self.midi.MIDIPortDispose.argtypes = [ct.c_uint32]
        self.midi.MIDIEndpointDispose.argtypes = [ct.c_uint32]
        self.midi.MIDIClientDispose.argtypes = [ct.c_uint32]
        self.client = ct.c_uint32()
        self.port = ct.c_uint32()
        self.output = ct.c_uint32()
        self.messages = queue.Queue()
        self._status = None
        self._data = []
        self._sysex = False
        self._callback = self.callback_type(self._receive)

    def _string(self, value):
        return self.cf.CFStringCreateWithCString(None, value.encode('utf-8'), 0x08000100)

    @staticmethod
    def _check(status):
        if status:
            raise RuntimeError('CoreMIDI error: %d' % status)

    def sources(self):
        name_key = ct.c_void_p.in_dll(self.midi, 'kMIDIPropertyDisplayName')
        result = []
        for index in range(self.midi.MIDIGetNumberOfSources()):
            endpoint = self.midi.MIDIGetSource(index)
            name = ct.c_void_p()
            status = self.midi.MIDIObjectGetStringProperty(endpoint, name_key, ct.byref(name))
            buffer = ct.create_string_buffer(1024)
            if status == 0 and name.value:
                self.cf.CFStringGetCString(name, buffer, len(buffer), 0x08000100)
                self.cf.CFRelease(name)
            result.append((endpoint, buffer.value.decode('utf-8', 'replace') or 'MIDI source %d' % index))
        return result

    def start(self, endpoint):
        name = self._string('Launch Control Chords')
        try:
            self._check(self.midi.MIDIClientCreate(name, None, None, ct.byref(self.client)))
            self._check(self.midi.MIDISourceCreate(self.client, name, ct.byref(self.output)))
            self._check(self.midi.MIDIInputPortCreate(self.client, name, self._callback, None, ct.byref(self.port)))
            self._check(self.midi.MIDIPortConnectSource(self.port, endpoint, None))
        finally:
            self.cf.CFRelease(name)

    def _receive(self, packet_list, unused, source_ref):
        # CoreMIDI's legacy MIDIPacketList uses 4-byte packet alignment.
        count = ct.c_uint32.from_address(packet_list).value
        packet = packet_list + 4
        for unused_index in range(count):
            length = ct.c_uint16.from_address(packet + 8).value
            data = ct.string_at(packet + 10, length)
            for byte in data:
                self._parse_byte(byte)
            packet = (packet + 10 + length + 3) & ~3

    def _parse_byte(self, byte):
        if byte >= 0xf8:  # Real-time messages may appear inside other messages.
            return
        if byte & 0x80:
            self._data = []
            if byte >= 0xf0:
                self._sysex = byte == 0xf0
                self._status = None
            else:
                self._sysex = False
                self._status = byte
            return
        if self._sysex or self._status is None:
            return
        self._data.append(byte)
        size = 1 if self._status & 0xe0 == 0xc0 else 2
        if len(self._data) == size:
            self.messages.put((self._status, tuple(self._data)))
            self._data = []

    def send(self, status, first, second):
        packet_list = ct.create_string_buffer(128)
        packet = self.midi.MIDIPacketListInit(packet_list)
        data = (ct.c_ubyte * 3)(status, first, second)
        if not self.midi.MIDIPacketListAdd(packet_list, len(packet_list), packet, 0, 3, data):
            raise RuntimeError('Could not create MIDI packet')
        self._check(self.midi.MIDIReceived(self.output, packet_list))

    def close(self):
        if self.port.value:
            self.midi.MIDIPortDispose(self.port)
        if self.output.value:
            self.midi.MIDIEndpointDispose(self.output)
        if self.client.value:
            self.midi.MIDIClientDispose(self.client)

PADS = (9, 10, 11, 12, 25, 26, 27, 28)
KEY_NAMES = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')

# Semitones from the tonic: major = C D E F G A B (in C);
# natural minor = C D Eb F G Ab Bb (in C). Triads stack every
# other scale degree, wrapping into the next octave. Pad 8 repeats
# the tonic triad one octave above pad 1.
SCALES = ((0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 10))
ROOT_NOTE = 60  # MIDI 60 = middle C; key selection transposes upward.
INPUT_CHANNEL = 2  # MIDI channel 3, zero-based.
FEEDBACK_CHANNEL = 15  # MIDI channel 16.


def triad(pad, key, minor):
    scale = SCALES[minor]
    return tuple(ROOT_NOTE + key + scale[degree % 7] + 12 * (degree // 7)
                 for degree in (pad, pad + 2, pad + 4))


def choose_input(midi):
    ports = midi.sources()
    if not ports:
        raise RuntimeError('No MIDI inputs found. Connect the Launch Control first.')
    for index, (_, name) in enumerate(ports):
        print('%d: %s' % (index, name))
    choice = int(input('Launch Control input number: '))
    if choice < 0 or choice >= len(ports):
        raise ValueError('Invalid input number')
    return ports[choice][0]


def run():
    midi = CoreMIDI()
    endpoint = choose_input(midi)
    key, minor = 0, 0
    held = {}
    counts = {}
    try:
        midi.start(endpoint)
        def feedback(control, value):
            midi.send(0xb0 | FEEDBACK_CHANNEL, control, value)

        def release(pad):
            for note in held.pop(pad, ()):
                counts[note] -= 1
                if counts[note] == 0:
                    del counts[note]
                    midi.send(0x80, note, 0)

        print('Virtual output ready. Template 3: C major. Press Ctrl-C to stop.')
        feedback(20, key)
        feedback(21, minor)
        try:
            while True:
                    try:
                        status, data = midi.messages.get(timeout=0.25)
                    except queue.Empty:
                        continue
                    if status & 0x0f != INPUT_CHANNEL or len(data) != 2:
                        continue
                    kind, number, value = status & 0xf0, data[0], data[1]
                    if kind == 0xb0 and number in (21, 41):
                        if number == 21:
                            key = min(11, value * 12 // 128)
                            feedback(20, key)
                        else:
                            minor = int(value >= 64)
                            feedback(21, minor)
                        print('%s %s' % (KEY_NAMES[key], 'minor' if minor else 'major'))
                    elif kind in (0x90, 0x80) and number in PADS:
                        pad = PADS.index(number)
                        if kind == 0x80 or value == 0:
                            release(pad)
                        else:
                            release(pad)
                            notes = triad(pad, key, minor)
                            held[pad] = notes
                            for note in notes:
                                if counts.get(note, 0) == 0:
                                    midi.send(0x90, note, value)
                                counts[note] = counts.get(note, 0) + 1
                            # Re-send state so a newly connected Live surface syncs.
                            feedback(20, key)
                            feedback(21, minor)
                            feedback(22, pad)
                            print('Pad %d: MIDI notes %s' % (pad + 1, notes))
        finally:
            for pad in list(held):
                release(pad)
    finally:
        midi.close()


if __name__ == '__main__':
    try:
        run()
    except KeyboardInterrupt:
        print('\nStopped.')
    except (ValueError, RuntimeError, OSError) as error:
        sys.exit(str(error))
