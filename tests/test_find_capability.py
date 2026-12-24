#!/usr/bin/env python3
"""
Copyright (c) Meta Platforms, Inc. and affiliates.

This source code is licensed under the MIT license found in the
LICENSE file in the root directory of this source tree.
"""

import struct
from collections import defaultdict

from pci_lib.pci_lib import find_capability, PCI_CAP_EXPRESS


class FakeConfigSpace:
    """Just enough of PCIConfigSpace for find_capability()."""

    def __init__(self, data):
        self.data = bytes(data)
        self.been_there = defaultdict(bool)
        self.exceptions = set()

    def __getitem__(self, k):
        return self.data[k]

    def __len__(self):
        return len(self.data)


def make_config(vendor_id, command):
    # 256-byte config space with a single PCIe capability at 0x40.
    data = bytearray(256)
    struct.pack_into("<H", data, 0x00, vendor_id)  # Vendor ID
    struct.pack_into("<H", data, 0x04, command)  # Command
    struct.pack_into("<H", data, 0x06, 0x10)  # Status: capability list
    data[0x34] = 0x40  # Capabilities pointer
    data[0x40] = PCI_CAP_EXPRESS  # Capability ID
    data[0x41] = 0x00  # Next capability: end of list
    return FakeConfigSpace(data)


def test_missing_device_is_reported_inaccessible():
    # A device that has gone missing reads back a Vendor ID of 0xFFFF.
    # The Command register is a different field and must not be what
    # decides this: with command == 0 the old check walked the
    # capability list of a device that is not there.
    config = make_config(vendor_id=0xFFFF, command=0x0000)
    assert find_capability(config, PCI_CAP_EXPRESS) is None
    assert config.exceptions


def test_present_device_capability_is_found():
    config = make_config(vendor_id=0x8086, command=0x0006)
    assert find_capability(config, PCI_CAP_EXPRESS) == 0x40
    assert not config.exceptions


def test_command_register_does_not_mark_device_missing():
    # All-ones in the Command register is not a missing device; only
    # the Vendor ID says that.
    config = make_config(vendor_id=0x8086, command=0xFFFF)
    assert find_capability(config, PCI_CAP_EXPRESS) == 0x40
    assert not config.exceptions
