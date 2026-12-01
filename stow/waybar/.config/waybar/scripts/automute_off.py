#!/usr/bin/env python3
"""Pone «Auto-Mute Mode» del códec en Disabled para que el altavoz suene con el jack puesto.

El UCM de sof-hda-dsp lo hace al arrancar solo si alsa-utils (alsactl) está instalado.
Usa libasound directamente para no depender de amixer. No necesita root.
Sale con 0 si queda en Disabled o si la tarjeta no tiene ese control.
"""
import ctypes
import ctypes.util
import glob
import sys

CONTROL = b"Auto-Mute Mode"
DISABLED = 0

lib = ctypes.util.find_library("asound")
if not lib:
    sys.exit(1)
a = ctypes.CDLL(lib)
P = ctypes.c_void_p

cards = sorted(int(c.rsplit("card", 1)[1]) for c in glob.glob("/proc/asound/card[0-9]*"))
for card in cards:
    h = P()
    if a.snd_ctl_open(ctypes.byref(h), f"hw:{card}".encode(), 0) < 0:
        continue
    eid = P()
    a.snd_ctl_elem_id_malloc(ctypes.byref(eid))
    a.snd_ctl_elem_id_set_interface(eid, 2)  # SND_CTL_ELEM_IFACE_MIXER
    a.snd_ctl_elem_id_set_name(eid, CONTROL)
    val = P()
    a.snd_ctl_elem_value_malloc(ctypes.byref(val))
    a.snd_ctl_elem_value_set_id(val, eid)
    if a.snd_ctl_elem_read(h, val) >= 0 and a.snd_ctl_elem_value_get_enumerated(val, 0) != DISABLED:
        a.snd_ctl_elem_value_set_enumerated(val, 0, DISABLED)
        if a.snd_ctl_elem_write(h, val) < 0:
            sys.exit(1)
    a.snd_ctl_elem_value_free(val)
    a.snd_ctl_elem_id_free(eid)
    a.snd_ctl_close(h)
