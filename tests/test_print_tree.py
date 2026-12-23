#!/usr/bin/env python3
"""
Copyright (c) Meta Platforms, Inc. and affiliates.

This source code is licensed under the MIT license found in the
LICENSE file in the root directory of this source tree.
"""

from unittest import mock

from pcicrawler import cli


class FakeDevice:
    def __init__(self, device_name, express_type=None, parent=None):
        self.device_name = device_name
        self.express_type = express_type
        self.parent = parent
        self.express_link = None
        self.express_slot = None
        self.name = "Fake " + device_name


def tree_output(devs):
    with mock.patch.object(cli, "get_dmidecode_pci_slots", return_value={}):
        with mock.patch.object(cli.click, "echo") as echo:
            cli.print_tree(devs)
    return "\n".join(call.args[0] for call in echo.call_args_list)


def test_parentless_devices_without_root_ports_are_shown():
    # A VM with only legacy PCI devices: no root ports, so every device
    # is parentless. These used to be silently dropped (issue #12).
    devs = [
        FakeDevice("0000:00:00.0"),
        FakeDevice("0000:00:01.0"),
        FakeDevice("0000:00:02.0"),
    ]
    out = tree_output(devs)
    for dev in devs:
        assert dev.name in out


def test_builtin_devices_stay_hidden_when_root_ports_exist():
    root_port = FakeDevice("0000:00:01.0", express_type="root_port")
    endpoint = FakeDevice(
        "0000:01:00.0", express_type="endpoint", parent=root_port
    )
    builtin = FakeDevice("0000:00:00.0")
    out = tree_output([builtin, root_port, endpoint])
    assert endpoint.name in out
    assert builtin.name not in out


def test_children_of_parentless_bridge_are_shown():
    bridge = FakeDevice("0000:00:01.0", express_type="pci_bridge")
    child = FakeDevice("0000:01:00.0", parent=bridge)
    out = tree_output([bridge, child])
    # Bridges print by address and type, without a device name.
    assert "00:01.0" in out
    assert child.name in out


def test_device_with_filtered_out_parent_is_shown():
    missing = FakeDevice("0000:00:01.0", express_type="root_port")
    endpoint = FakeDevice(
        "0000:01:00.0", express_type="endpoint", parent=missing
    )
    out = tree_output([endpoint])
    assert endpoint.name in out
