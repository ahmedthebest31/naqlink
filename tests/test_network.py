import network
from network import (
    LocalAddress,
    get_local_ip,
    is_reachable_from_network,
    is_usable,
    list_ipv4_addresses,
    primary_ipv4,
)


def test_usable_addresses():
    assert is_usable("192.168.1.10")
    assert is_usable("10.0.2.15")
    assert not is_usable("127.0.0.1")
    assert not is_usable("169.254.1.1")
    assert not is_usable("0.0.0.0")
    assert not is_usable("::1")
    assert not is_usable("not-an-address")


def test_primary_ipv4_uses_the_default_route(monkeypatch):
    class FakeSocket:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def settimeout(self, value):
            return None

        def connect(self, target):
            return None

        def getsockname(self):
            return ("10.1.2.3", 50000)

    monkeypatch.setattr(network.socket, "socket", lambda *a, **k: FakeSocket())
    assert primary_ipv4() == "10.1.2.3"


def test_primary_ipv4_ignores_a_loopback_answer(monkeypatch):
    class FakeSocket:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def settimeout(self, value):
            return None

        def connect(self, target):
            return None

        def getsockname(self):
            return ("127.0.0.1", 50000)

    monkeypatch.setattr(network.socket, "socket", lambda *a, **k: FakeSocket())
    assert primary_ipv4() is None


def test_get_local_ip_prefers_the_default_route_over_the_lowest_string(monkeypatch):
    # The old code sorted candidates as strings, so 10.0.2.15 (a VirtualBox NAT
    # address) beat 192.168.1.50 (the real Wi-Fi address).
    monkeypatch.setattr(network, "primary_ipv4", lambda: "192.168.1.50")
    monkeypatch.setattr(
        network,
        "list_ipv4_addresses",
        lambda include_loopback=True: [
            LocalAddress("10.0.2.15", "vboxnet0"),
            LocalAddress("192.168.1.50", "wlan0"),
        ],
    )
    assert get_local_ip() == "192.168.1.50"


def test_get_local_ip_falls_back_to_loopback(monkeypatch):
    monkeypatch.setattr(network, "primary_ipv4", lambda: None)
    monkeypatch.setattr(
        network, "list_ipv4_addresses", lambda include_loopback=False: []
    )
    assert get_local_ip() == "127.0.0.1"


def test_get_local_ip_honours_a_preferred_address(monkeypatch):
    monkeypatch.setattr(network, "primary_ipv4", lambda: "192.168.1.50")
    assert get_local_ip("10.0.0.7") == "10.0.0.7"


def test_list_ipv4_addresses_puts_loopback_last(monkeypatch):
    monkeypatch.setattr(
        network,
        "_interface_addresses",
        lambda: [LocalAddress("127.0.0.1", "lo"), LocalAddress("192.168.0.5", "wlan0")],
    )
    monkeypatch.setattr(network, "_hostname_addresses", list)
    monkeypatch.setattr(network, "primary_ipv4", lambda: "192.168.0.5")
    addresses = [item.address for item in list_ipv4_addresses()]
    assert addresses == ["192.168.0.5", "127.0.0.1"]


def test_is_reachable_from_network(monkeypatch):
    monkeypatch.setattr(
        network, "list_ipv4_addresses", lambda include_loopback=True: []
    )
    assert not is_reachable_from_network()
    monkeypatch.setattr(
        network,
        "list_ipv4_addresses",
        lambda include_loopback=True: [LocalAddress("192.168.0.5")],
    )
    assert is_reachable_from_network()


def test_a_free_port_is_found_when_the_first_is_taken():
    import socket

    from network import find_free_port

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
        busy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        busy.bind(("127.0.0.1", 0))
        busy.listen(1)
        taken = busy.getsockname()[1]
        found = find_free_port("127.0.0.1", taken)
        assert found is not None
        assert found != taken
        assert taken < found <= taken + 20


def test_find_free_port_gives_up_instead_of_looping():
    import socket

    from network import find_free_port

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
        busy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        busy.bind(("127.0.0.1", 0))
        busy.listen(1)
        assert find_free_port("127.0.0.1", busy.getsockname()[1], tries=1) is None
