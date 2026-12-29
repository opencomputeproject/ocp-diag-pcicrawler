#!/usr/bin/env python3
"""
Copyright (c) Meta Platforms, Inc. and affiliates.

This source code is licensed under the MIT license found in the
LICENSE file in the root directory of this source tree.
"""

import pytest

from pci_vpd_lib.pci_vpd_lib import VitalProductDataReader, VPDDataException


def _vpd_blob(items):
    """Build a minimal VPD image: identifier string, VPD-R, END tag.

    An RV item pads the image so the checksum over the identifier
    and VPD-R blocks comes out to zero, as the reader requires.
    """
    ident = bytes([0x82, 4, 0]) + b"test"
    data = b"".join(items)
    rv = b"RV" + bytes([1, 0])
    total = sum(ident) + 0x90 + len(data) + len(rv) + sum(data) + sum(rv)
    rv = b"RV" + bytes([1, (-total) & 0xFF])
    vpd_r = bytes([0x90, len(data) + len(rv), 0]) + data + rv
    return ident + vpd_r + bytes([0x78])


def _read(tmp_path, items):
    path = tmp_path / "vpd"
    path.write_bytes(_vpd_blob(items))
    return VitalProductDataReader(str(path))


def test_valid_vpd_fields(tmp_path):
    reader = _read(tmp_path, [b"PN" + bytes([3]) + b"abc"])
    assert reader.identifier_string == "test"
    assert reader.fields["PN"] == "abc"


def test_non_ascii_field_key_raises_vpd_exception(tmp_path):
    # A corrupt field key used to escape as UnicodeDecodeError,
    # which PCIDevice.vpd does not catch (it handles
    # VPDDataException and OSError), crashing --vpd output instead
    # of reporting the device as having no readable VPD.
    with pytest.raises(VPDDataException):
        _read(tmp_path, [b"\xff\xfe" + bytes([1]) + b"x"])


def test_non_ascii_key_after_valid_field(tmp_path):
    with pytest.raises(VPDDataException):
        _read(
            tmp_path,
            [b"PN" + bytes([3]) + b"abc", b"\x80N" + bytes([1]) + b"x"],
        )
