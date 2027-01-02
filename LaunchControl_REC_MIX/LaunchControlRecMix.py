# Launch Control REC-MIX
# Target: Ableton Live 10.1.x (Python 2 Remote Script API)
#
# Hardware assumptions from the user's Novation Components screenshot:
#   Knobs top:    CC 21-28, channel 1
#   Knobs middle: CC 41-48, channel 1
#   Pads:         MIDI notes 9,10,11,12,25,26,27,28 (Components labels)
#   Side buttons: CC 114-117, channel 1
#
# If the pad note numbers or arrow directions differ on the physical unit,
# edit the constants below. No hardware MIDI test has been performed yet.

import math
import Live

from _Framework.ControlSurface import ControlSurface
from _Framework.ButtonElement import ButtonElement
from _Framework.EncoderElement import EncoderElement
from _Framework.InputControlElement import MIDI_CC_TYPE, MIDI_NOTE_TYPE

MIDI_CHANNEL = 0  # Live Remote Scripts use zero-based channels: 0 = MIDI ch. 1

TOP_KNOB_CCS = (21, 22, 23, 24, 25, 26, 27, 28)
MIDDLE_KNOB_CCS = (41, 42, 43, 44, 45, 46, 47, 48)

# Components displayed these note names. This assumes C-2 is MIDI note 0.
PAD_NOTES = (9, 10, 11, 12, 25, 26, 27, 28)

# Assumed arrow order; easy to swap after the first test if necessary.
ARROW_LEFT_CC = 116
ARROW_RIGHT_CC = 117
ARROW_UP_CC = 114
ARROW_DOWN_CC = 115

PICKUP_TOLERANCE = 1.0 / 127.0

# Launch Control MK1 velocity/LED values.
LED_OFF = 12
LED_RED_LOW = 13
LED_RED_FULL = 15
LED_AMBER_LOW = 29
LED_AMBER_FULL = 63
LED_GREEN_LOW = 28
LED_GREEN_FULL = 60


class LaunchControlRecMix(ControlSurface):

    def __init__(self, c_instance):
        ControlSurface.__init__(self, c_instance)
        self._knobs = []
        self._pads = []
        self._arrows = []
        self._pickup_last = {}
        self._pickup_latched = {}
        self._monitored_track = None

        with self.component_guard():
            self._create_controls()

        try:
            self.song().view.add_selected_track_listener(
                self._on_selected_track_changed
            )
            self.song().add_is_playing_listener(self._on_transport_changed)
            self.song().add_record_mode_listener(self._on_record_state_changed)
            self.song().add_metronome_listener(self._on_metronome_changed)
            self.song().add_loop_listener(self._on_loop_changed)
        except Exception:
            pass

        self._set_monitored_track(self.song().view.selected_track)
        self._refresh_pad_lights()
        self.show_message("Launch Control REC-MIX loaded")

    def _create_controls(self):
        cc_groups = (TOP_KNOB_CCS, MIDDLE_KNOB_CCS)
        for row, cc_values in enumerate(cc_groups):
            for col, cc in enumerate(cc_values[:3]):
                index = row * 8 + col
                knob = EncoderElement(
                    MIDI_CC_TYPE, MIDI_CHANNEL, cc, Live.MidiMap.MapMode.absolute
                )
                knob.add_value_listener(
                    lambda value, sender, i=index: self._on_knob(i, value),
                    identify_sender=True,
                )
                self._knobs.append(knob)
                self._pickup_last[index] = None
                self._pickup_latched[index] = False

        # Pad order:
        # 1 ARM, 2 REC, 3 PLAY, 4 STOP,
        # 5 UNDO, 6 METRO, 7 LOOP, 8 SOLO
        for index, note in enumerate(PAD_NOTES):
            pad = ButtonElement(True, MIDI_NOTE_TYPE, MIDI_CHANNEL, note)
            pad.add_value_listener(
                lambda value, sender, i=index: self._on_pad(i, value),
                identify_sender=True,
            )
            self._pads.append(pad)

        arrow_ccs = (ARROW_LEFT_CC, ARROW_RIGHT_CC, ARROW_UP_CC, ARROW_DOWN_CC)
        for index, cc in enumerate(arrow_ccs):
            button = ButtonElement(True, MIDI_CC_TYPE, MIDI_CHANNEL, cc)
            button.add_value_listener(
                lambda value, sender, i=index: self._on_arrow(i, value),
                identify_sender=True,
            )
            self._arrows.append(button)

    def _tracks(self):
        return list(self.song().tracks)

    def _selected_track_index(self):
        tracks = self._tracks()
        selected = self.song().view.selected_track
        for index, track in enumerate(tracks):
            if track == selected:
                return index
        return 0

    def _reset_pickup(self):
        for index in range(16):
            self._pickup_last[index] = None
            self._pickup_latched[index] = False

    def _set_pad(self, index, value):
        try:
            self._pads[index].send_value(value)
        except Exception:
            pass

    def _refresh_pad_lights(self):
        try:
            song = self.song()
            track = song.view.selected_track

            armed = bool(getattr(track, "arm", False))
            self._set_pad(0, LED_RED_FULL if armed else LED_OFF)

            self._set_pad(1, LED_RED_FULL if song.record_mode else LED_RED_LOW)
            self._set_pad(2, LED_GREEN_FULL if song.is_playing else LED_GREEN_LOW)
            self._set_pad(3, LED_RED_LOW if not song.is_playing else LED_OFF)
            self._set_pad(4, LED_OFF)
            self._set_pad(5, LED_AMBER_FULL if song.metronome else LED_OFF)
            self._set_pad(6, LED_OFF if song.loop else LED_AMBER_LOW)

            self._set_pad(7, LED_AMBER_FULL if track.solo else LED_OFF)
        except Exception:
            pass

    def _set_monitored_track(self, track):
        if self._monitored_track is not None:
            try:
                self._monitored_track.remove_arm_listener(self._refresh_pad_lights)
            except Exception:
                pass
            try:
                self._monitored_track.remove_solo_listener(
                    self._refresh_pad_lights
                )
            except Exception:
                pass

        self._monitored_track = track
        if track is not None:
            try:
                track.add_arm_listener(self._refresh_pad_lights)
            except Exception:
                pass
            try:
                track.add_solo_listener(self._refresh_pad_lights)
            except Exception:
                pass

    def _on_selected_track_changed(self):
        self._reset_pickup()
        self._set_monitored_track(self.song().view.selected_track)
        self._refresh_pad_lights()
        try:
            name = self.song().view.selected_track.name
            self.show_message("REC-MIX | " + name)
        except Exception:
            self.show_message("REC-MIX | Track selected")

    def _on_transport_changed(self):
        self._refresh_pad_lights()

    def _on_record_state_changed(self):
        self._refresh_pad_lights()

    def _on_metronome_changed(self):
        self._refresh_pad_lights()

    def _on_loop_changed(self):
        self._refresh_pad_lights()

    def _parameter_for_knob(self, index):
        try:
            mixer = self.song().view.selected_track.mixer_device
            if index == 0:
                return mixer.volume
            if index == 8:
                return mixer.panning
            if index == 1:
                return mixer.sends[0]
            if index == 9:
                return mixer.sends[1]
            return None
        except Exception:
            return None

    def _on_knob(self, index, value):
        if index in (2, 10):
            previous = self._pickup_last[index]
            self._pickup_last[index] = value
            if previous is None or value == previous:
                return
            song = self.song()
            start = song.loop_start
            end = start + song.loop_length
            bar = float(song.signature_numerator) * 4.0 / song.signature_denominator
            delta = value - previous
            if index == 2:
                latest_start = max(0.0, math.floor((end - bar) / bar) * bar)
                new_start = max(0.0, min(latest_start, (round(start / bar) + delta) * bar))
                song.loop_length = end - new_start
                song.loop_start = new_start
            else:
                earliest_end = math.ceil((start + bar) / bar) * bar
                new_end = max(earliest_end, (round(end / bar) + delta) * bar)
                song.loop_length = new_end - start
            self.show_message("Loop %s: %.2f beats" % (
                "start" if index == 2 else "end",
                song.loop_start if index == 2 else song.loop_start + song.loop_length,
            ))
            return

        parameter = self._parameter_for_knob(index)
        if parameter is None:
            return

        try:
            low = float(parameter.min)
            high = float(parameter.max)
            if high <= low:
                return

            physical = max(0.0, min(127.0, float(value))) / 127.0
            target = (float(parameter.value) - low) / (high - low)
            previous = self._pickup_last[index]

            if not self._pickup_latched[index]:
                caught = abs(physical - target) <= PICKUP_TOLERANCE
                if previous is not None:
                    crossed = (previous <= target and physical >= target) or (
                        previous >= target and physical <= target
                    )
                    caught = caught or crossed

                self._pickup_last[index] = physical
                if not caught:
                    return

                self._pickup_latched[index] = True

            parameter.value = low + physical * (high - low)
            if index in (1, 8, 9):
                self.show_message("%s | %s: %s" % (
                    self.song().view.selected_track.name,
                    {1: "Send 1", 8: "Pan", 9: "Send 2"}[index],
                    str(parameter),
                ))

        except Exception:
            self.log_message("REC-MIX: knob mapping error on control %d" % (index + 1))

    def _on_pad(self, index, value):
        # Ignore note-off.
        if value == 0:
            return

        song = self.song()
        track = song.view.selected_track

        try:
            if index == 0:  # Toggle ARM on the selected track
                if not getattr(track, "can_be_armed", False):
                    self.show_message("Selected track cannot be armed")
                    return
                should_arm = not track.arm
                if should_arm:
                    for candidate in self._tracks():
                        if getattr(candidate, "can_be_armed", False) and candidate != track:
                            candidate.arm = False
                track.arm = should_arm
                self.show_message("ARM %s | %s" % ("ON" if should_arm else "OFF", track.name))

            elif index == 1:  # Arrangement record
                if not song.record_mode and not getattr(track, "arm", False):
                    self.show_message("Arm the selected track before recording")
                    return
                song.record_mode = not song.record_mode
                self.show_message(
                    "Arrangement Record " + ("ON" if song.record_mode else "OFF")
                )

            elif index == 2:  # Play
                song.start_playing()
                self.show_message("Play")

            elif index == 3:  # Stop
                song.stop_playing()
                self.show_message("Stop")

            elif index == 4:  # Undo
                song.undo()
                self.show_message("Undo")

            elif index == 5:  # Metronome
                song.metronome = not song.metronome
                self.show_message("Metronome " + ("ON" if song.metronome else "OFF"))

            elif index == 6:  # Arrangement loop
                song.loop = not song.loop
                self.show_message("Arrangement Loop " + ("ON" if song.loop else "OFF"))

            elif index == 7:  # Toggle solo
                track.solo = not track.solo
                self.show_message("Solo " + ("ON" if track.solo else "OFF"))
        except Exception:
            self.log_message("REC-MIX: pad action failed (pad %d)" % (index + 1))
            self.show_message("REC-MIX: pad %d action failed" % (index + 1))

        self._refresh_pad_lights()

    def _on_arrow(self, index, value):
        if value == 0:
            return

        try:
            if index == 0:
                self._select_track_delta(-1)
            elif index == 1:
                self._select_track_delta(1)
            elif index == 2:
                self._select_device_delta(-1)
            elif index == 3:
                self._select_device_delta(1)
        except Exception:
            self.log_message("REC-MIX: navigation action failed")

    def _select_track_delta(self, delta):
        tracks = self._tracks()
        if not tracks:
            return
        current = self._selected_track_index()
        target = max(0, min(len(tracks) - 1, current + delta))
        self.song().view.selected_track = tracks[target]
        self._reset_pickup()
        self.show_message("Track %d | %s" % (target + 1, tracks[target].name))

    def _select_device_delta(self, delta):
        track = self.song().view.selected_track
        devices = list(track.devices)
        if not devices:
            return

        selected = None
        try:
            selected = self.song().view.selected_device
        except Exception:
            pass

        current = -1
        for index, device in enumerate(devices):
            if device == selected:
                current = index
                break

        target = max(0, min(len(devices) - 1, current + delta))
        self.song().view.select_device(devices[target])
        self.show_message("Device | " + devices[target].name)

    def disconnect(self):
        try:
            song = self.song()
            song.view.remove_selected_track_listener(self._on_selected_track_changed)
            song.remove_is_playing_listener(self._on_transport_changed)
            song.remove_record_mode_listener(self._on_record_state_changed)
            song.remove_metronome_listener(self._on_metronome_changed)
            song.remove_loop_listener(self._on_loop_changed)
        except Exception:
            pass

        if self._monitored_track is not None:
            try:
                self._monitored_track.remove_arm_listener(self._refresh_pad_lights)
            except Exception:
                pass
            try:
                self._monitored_track.remove_solo_listener(
                    self._refresh_pad_lights
                )
            except Exception:
                pass

        for control in self._knobs + self._pads + self._arrows:
            try:
                control.disconnect()
            except Exception:
                pass

        ControlSurface.disconnect(self)
