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


def make_config(vendor_id=0x8086, cap_ptr=0x40):
    # 256-byte config space with one Power Management capability (0x01)
    # at 0x40 whose next pointer is 0, the end of the list. There is no
    # PCIe capability in it.
    data = bytearray(256)
    struct.pack_into("<H", data, 0x00, vendor_id)  # Vendor ID
    struct.pack_into("<H", data, 0x06, 0x10)  # Status: capability list
    data[0x34] = cap_ptr  # Capabilities pointer
    data[0x40] = 0x01  # Capability ID: Power Management
    data[0x41] = 0x00  # Next capability: end of list
    return FakeConfigSpace(data)


def test_absent_capability_ends_cleanly():
    # Searching past the end of the list used to walk into the config
    # header and report a looping capability list.
    config = make_config()
    assert find_capability(config, PCI_CAP_EXPRESS) is None
    assert not config.exceptions


def test_vendor_id_byte_is_not_a_capability():
    # With a Vendor ID whose low byte equals the searched capability ID,
    # the old walk matched offset 0 and returned it as the capability.
    config = make_config(vendor_id=0x8010)
    assert find_capability(config, PCI_CAP_EXPRESS) is None
    assert not config.exceptions


def test_null_capabilities_pointer():
    config = make_config(cap_ptr=0x00)
    assert find_capability(config, PCI_CAP_EXPRESS) is None
    assert not config.exceptions


def test_present_capability_still_found():
    config = make_config()
    assert find_capability(config, 0x01) == 0x40
    assert not config.exceptions
