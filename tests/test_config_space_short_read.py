import os
from collections import defaultdict

from pci_lib import pci_lib


def _config_space(monkeypatch, read_result):
    # A config space backed by a fake fd: os.read() returns
    # read_result no matter how much was asked for, the way a
    # truncated config file (or a device removed mid-read) behaves.
    monkeypatch.setattr(os, "lseek", lambda fd, offset, whence: offset)
    monkeypatch.setattr(os, "read", lambda fd, count: read_result)

    config = pci_lib.PCIConfigSpace.__new__(pci_lib.PCIConfigSpace)
    config.device_name = "0000:00:00.0"
    config.path = "/nonexistent/config"
    config.fd = 99
    config.size = 256
    config.cache = [None] * config.size
    config.been_there = defaultdict(bool)
    config.exceptions = set()
    return config


def test_full_read_unchanged(monkeypatch):
    config = _config_space(monkeypatch, b"\x86\x80\x10\x9d")
    assert config[0:4] == b"\x86\x80\x10\x9d"
    assert len(config.cache) == 256


def test_short_read_pads_with_ff(monkeypatch):
    # Only 2 of the 4 aligned bytes come back. The missing bytes
    # read as 0xFF, like config space of a device that is gone.
    config = _config_space(monkeypatch, b"\x86\x80")
    assert config[0:4] == b"\x86\x80\xff\xff"


def test_empty_read_is_all_ff(monkeypatch):
    # Device vanished entirely: vendor ID reads 0xFFFF, which is
    # what find_capability() already treats as inaccessible.
    config = _config_space(monkeypatch, b"")
    assert pci_lib.read_u16(config, 0) == 0xFFFF


def test_short_read_does_not_shift_cache(monkeypatch):
    # The cache must keep its size, or every later offset would
    # silently return bytes from the wrong register.
    config = _config_space(monkeypatch, b"\x86\x80")
    config[0:4]
    assert len(config.cache) == 256
    assert config[0:2] == b"\x86\x80"
