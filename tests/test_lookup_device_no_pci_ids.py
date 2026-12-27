#!/usr/bin/env python3
"""
Copyright (c) Meta Platforms, Inc. and affiliates.

This source code is licensed under the MIT license found in the
LICENSE file in the root directory of this source tree.
"""

from pci_lib import pci_lib
from pci_lib.pci_lib import lookup_device, PCIDevice


def _reset_db(monkeypatch):
    monkeypatch.setattr(pci_lib, "pci_db", None)
    monkeypatch.setattr(pci_lib, "no_pci_db", False)


def test_missing_pci_ids_returns_no_names(monkeypatch):
    # load_pci_ids() raises when neither pci.ids location exists.
    # lookup_device() is documented by its callers to return
    # (None, None) in that case, not propagate the error.
    _reset_db(monkeypatch)

    def missing():
        raise RuntimeError("No pci.ids file avail in [...]")

    monkeypatch.setattr(pci_lib, "load_pci_ids", missing)
    assert lookup_device(0x8086, 0x1234) == (None, None)


def test_missing_pci_ids_is_not_retried(monkeypatch):
    # The miss is cached in no_pci_db so listing many devices does not
    # re-attempt the load (and re-raise) for every one of them.
    _reset_db(monkeypatch)
    calls = []

    def missing():
        calls.append(1)
        raise RuntimeError("No pci.ids file avail in [...]")

    monkeypatch.setattr(pci_lib, "load_pci_ids", missing)
    assert lookup_device(0x8086, 0x1234) == (None, None)
    assert lookup_device(0x10DE, 0x5678) == (None, None)
    assert len(calls) == 1


def test_device_name_falls_back_to_raw_ids(monkeypatch):
    _reset_db(monkeypatch)

    def missing():
        raise RuntimeError("No pci.ids file avail in [...]")

    monkeypatch.setattr(pci_lib, "load_pci_ids", missing)
    dev = PCIDevice("0000:01:00.0", 0x8086, 0x1234, 0x020000, 0, 0)
    assert dev.name == "8086:1234"


def test_lookup_still_works_when_db_present(monkeypatch):
    _reset_db(monkeypatch)
    monkeypatch.setattr(
        pci_lib,
        "load_pci_ids",
        lambda: {0x8086: "Intel", (0x8086, 0x1234): "Ethernet Controller"},
    )
    assert lookup_device(0x8086, 0x1234) == ("Intel", "Ethernet Controller")
