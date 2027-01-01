import io
import os

from pci_lib import pci_lib


def _load_with(monkeypatch, text):
    monkeypatch.setattr(os.path, "isfile", lambda path: True)
    # load_pci_ids() calls the builtin open(); give the module its own
    # so the test does not depend on a real pci.ids being installed.
    monkeypatch.setattr(
        pci_lib, "open", lambda path: io.StringIO(text), raising=False
    )
    return pci_lib.load_pci_ids()


def test_well_formed_file_still_parses(monkeypatch):
    db = _load_with(
        monkeypatch,
        "8086  Intel Corporation\n"
        "\t1234  Some Device\n"
        "\t\t8086 5678  Some Subsystem\n",
    )
    assert db == {
        0x8086: "Intel Corporation",
        (0x8086, 0x1234): "Some Device",
        (0x8086, 0x1234, 0x8086, 0x5678): "Some Subsystem",
    }


def test_truncated_lines_are_skipped(monkeypatch):
    # A truncated vendor line must not leave the previous vendor current,
    # or the device line after it would be filed under the wrong vendor.
    db = _load_with(
        monkeypatch,
        "8086  Intel Corporation\n"
        "10de\n"
        "\t1234  Orphan Device\n"
        "1af4  Red Hat, Inc.\n"
        "\t1000  Virtio Network Device\n",
    )
    assert db == {
        0x8086: "Intel Corporation",
        0x1AF4: "Red Hat, Inc.",
        (0x1AF4, 0x1000): "Virtio Network Device",
    }


def test_non_hex_ids_are_skipped(monkeypatch):
    db = _load_with(
        monkeypatch,
        "zzzz  Bogus Vendor\n"
        "8086  Intel Corporation\n"
        "\twxyz  Bogus Device\n"
        "\t\t8086 5678  Orphan Subsystem\n"
        "\t1234  Some Device\n",
    )
    assert db == {
        0x8086: "Intel Corporation",
        (0x8086, 0x1234): "Some Device",
    }


def test_malformed_subsystem_line_is_skipped(monkeypatch):
    db = _load_with(
        monkeypatch,
        "8086  Intel Corporation\n"
        "\t1234  Some Device\n"
        "\t\t8086  Subsystem With One Id\n"
        "\t\t8086 5678  Some Subsystem\n",
    )
    assert db == {
        0x8086: "Intel Corporation",
        (0x8086, 0x1234): "Some Device",
        (0x8086, 0x1234, 0x8086, 0x5678): "Some Subsystem",
    }
