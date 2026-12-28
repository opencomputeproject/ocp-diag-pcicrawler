#!/usr/bin/env python3
"""
Copyright (c) Meta Platforms, Inc. and affiliates.

This source code is licensed under the MIT license found in the
LICENSE file in the root directory of this source tree.
"""

from pci_lib import pci_lib
from pci_lib.pci_lib import get_dmidecode_pci_slots


def _fake_dmidecode(monkeypatch, output):
    monkeypatch.setattr(
        pci_lib.subprocess,
        "check_output",
        lambda cmd: output.encode("utf-8"),
    )


TWO_SLOTS = """System Slot Information
\tDesignation: Slot 1
\tType: x16 PCI Express
\tBus Address: 0000:01:00.0

System Slot Information
\tDesignation: Slot 2
\tType: x8 PCI Express
\tBus Address: 0000:02:00.0
"""


def test_last_slot_without_trailing_blank_line(monkeypatch):
    # Slots were only recorded when a blank line followed them, so
    # the final slot vanished whenever dmidecode's output did not
    # end with a blank line.
    _fake_dmidecode(monkeypatch, TWO_SLOTS)
    slots = get_dmidecode_pci_slots()
    assert slots["0000:01:00.0"]["designation"] == "Slot 1"
    assert slots["0000:02:00.0"]["designation"] == "Slot 2"


def test_slots_with_trailing_blank_line(monkeypatch):
    _fake_dmidecode(monkeypatch, TWO_SLOTS + "\n")
    slots = get_dmidecode_pci_slots()
    assert set(slots) == {"0000:01:00.0", "0000:02:00.0"}


def test_preamble_lines_before_first_slot(monkeypatch):
    # dmidecode prints a banner before the first record; a
    # "key: value" line there used to crash the parse (slot was
    # still None) and the blanket except returned no slots at all.
    _fake_dmidecode(monkeypatch, "SMBIOS version: 3.5\n" + TWO_SLOTS)
    slots = get_dmidecode_pci_slots()
    assert set(slots) == {"0000:01:00.0", "0000:02:00.0"}


def test_empty_output(monkeypatch):
    _fake_dmidecode(monkeypatch, "")
    assert get_dmidecode_pci_slots() == {}


def test_dmidecode_failure(monkeypatch):
    def missing(cmd):
        raise OSError("No such file or directory: '/sbin/dmidecode'")

    monkeypatch.setattr(pci_lib.subprocess, "check_output", missing)
    assert get_dmidecode_pci_slots() == {}
