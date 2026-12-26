#!/usr/bin/env python3
"""
Copyright (c) Meta Platforms, Inc. and affiliates.

This source code is licensed under the MIT license found in the
LICENSE file in the root directory of this source tree.
"""

import pytest

from pci_lib.pci_lib import (
    expand_pci_addr,
    maybe_shorten_pci_addr,
    NonZeroDomain,
    shorten_pci_addr,
)


def test_canonical_zero_domain_shortens():
    assert shorten_pci_addr("0000:01:00.0") == "01:00.0"


def test_short_zero_domain_shortens():
    # expand_pci_addr() accepts a 2-digit domain, so shortening the same
    # address must not treat domain 0 as non-zero.
    assert expand_pci_addr("00:01:00.0") == "0000:01:00.0"
    assert shorten_pci_addr("00:01:00.0") == "01:00.0"


def test_wide_zero_domain_shortens():
    # A 32-bit domain written out in full is still domain 0.
    assert expand_pci_addr("00000000:01:00.0") == "0000:01:00.0"
    assert shorten_pci_addr("00000000:01:00.0") == "01:00.0"
    assert maybe_shorten_pci_addr("00000000:01:00.0") == "01:00.0"


def test_nonzero_domain_still_rejected():
    with pytest.raises(NonZeroDomain):
        shorten_pci_addr("0001:01:00.0")
    assert maybe_shorten_pci_addr("0001:01:00.0") == "0001:01:00.0"


def test_already_short_address_unchanged():
    assert shorten_pci_addr("01:00.0") == "01:00.0"
