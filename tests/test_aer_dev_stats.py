#!/usr/bin/env python3
"""
Copyright (c) Meta Platforms, Inc. and affiliates.

This source code is licensed under the MIT license found in the
LICENSE file in the root directory of this source tree.
"""

from pci_lib import pci_lib
from pci_lib.pci_lib import aer_dev_stats


def _write_aer_file(monkeypatch, tmp_path, contents):
    device_dir = tmp_path / "0000:01:00.0"
    device_dir.mkdir()
    (device_dir / "aer_dev_correctable").write_text(contents)
    monkeypatch.setattr(pci_lib, "SYSFS_PCI_BUS_DEVICES", str(tmp_path) + "/")


def test_well_formed_aer_file(monkeypatch, tmp_path):
    _write_aer_file(monkeypatch, tmp_path, "RxErr 0\nBadTLP 3\nTOTAL_ERR_COR 3\n")
    assert aer_dev_stats("0000:01:00.0", ["aer_dev_correctable"]) == {
        "aer_dev_correctable": {"RxErr": 0, "BadTLP": 3, "TOTAL_ERR_COR": 3}
    }


def test_blank_lines_do_not_crash(monkeypatch, tmp_path):
    _write_aer_file(monkeypatch, tmp_path, "RxErr 0\n\nBadTLP 3\n\n")
    assert aer_dev_stats("0000:01:00.0", ["aer_dev_correctable"]) == {
        "aer_dev_correctable": {"RxErr": 0, "BadTLP": 3}
    }


def test_malformed_lines_are_skipped(monkeypatch, tmp_path):
    _write_aer_file(
        monkeypatch,
        tmp_path,
        "RxErr 0\ntruncated\nBadTLP 3 extra\nBadDLLP nope\nTOTAL_ERR_COR 3\n",
    )
    assert aer_dev_stats("0000:01:00.0", ["aer_dev_correctable"]) == {
        "aer_dev_correctable": {"RxErr": 0, "TOTAL_ERR_COR": 3}
    }


def test_missing_aer_file_returns_none(monkeypatch, tmp_path):
    monkeypatch.setattr(pci_lib, "SYSFS_PCI_BUS_DEVICES", str(tmp_path) + "/")
    assert aer_dev_stats("0000:01:00.0", ["aer_dev_correctable"]) is None
