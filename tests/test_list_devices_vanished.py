import os

from pci_lib import pci_lib


def _fake_map_factory(vanished):
    def fake_map(device_name):
        if device_name in vanished:
            # What map_pci_device() hits when a device is removed
            # (hotplug, VF teardown) after listdir() saw it but
            # before its sysfs files are read.
            raise FileNotFoundError(
                2, "No such file or directory",
                os.path.join(pci_lib.SYSFS_PCI_BUS_DEVICES, device_name, "vendor"),
            )
        return device_name

    return fake_map


def _list_with(monkeypatch, entries, vanished=()):
    monkeypatch.setattr(os, "listdir", lambda path: list(entries))
    monkeypatch.setattr(pci_lib, "map_pci_device", _fake_map_factory(set(vanished)))
    return list(pci_lib.list_devices())


def test_all_devices_present(monkeypatch):
    entries = ["0000:00:00.0", "0000:00:01.0"]
    assert _list_with(monkeypatch, entries) == entries


def test_vanished_device_is_skipped(monkeypatch):
    entries = ["0000:00:00.0", "0000:00:01.0", "0000:00:02.0"]
    result = _list_with(monkeypatch, entries, vanished={"0000:00:01.0"})
    assert result == ["0000:00:00.0", "0000:00:02.0"]


def test_all_devices_vanished(monkeypatch):
    entries = ["0000:00:00.0"]
    assert _list_with(monkeypatch, entries, vanished=set(entries)) == []


def test_other_oserrors_still_propagate(monkeypatch):
    # Only a device that is gone is skippable; a permission error
    # reading sysfs is a real problem and must not be hidden.
    def fake_map(device_name):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(os, "listdir", lambda path: ["0000:00:00.0"])
    monkeypatch.setattr(pci_lib, "map_pci_device", fake_map)
    try:
        list(pci_lib.list_devices())
    except PermissionError:
        pass
    else:
        raise AssertionError("PermissionError should propagate")
