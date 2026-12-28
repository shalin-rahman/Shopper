"""The address a sign-in try is counted for."""

from types import SimpleNamespace

import pytest

from services.login_limit import client_address


@pytest.mark.parametrize(
    ("header", "peer", "expected"),
    [
        ("203.0.113.7", "10.0.0.2", "203.0.113.7"),
        (None, "10.0.0.2", "10.0.0.2"),
        ("not an address", "10.0.0.2", "10.0.0.2"),
        ("2001:db8:1:2:aaaa::1", "10.0.0.2", "2001:db8:1:2::/64"),
        ("2001:db8:1:2:bbbb::9", "10.0.0.2", "2001:db8:1:2::/64"),
        ("::ffff:203.0.113.7", "10.0.0.2", "203.0.113.7"),
        (None, "testclient", "testclient"),
    ],
)
def test_client_address(header, peer, expected):
    headers = {"x-real-ip": header} if header else {}
    request = SimpleNamespace(headers=headers, client=SimpleNamespace(host=peer))
    assert client_address(request) == expected
