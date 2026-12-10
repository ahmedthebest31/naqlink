import os
import ssl
import stat

import pytest

from tls import CERT_FILE, KEY_FILE, ensure_certificate


def test_certificate_is_created_with_the_expected_names(tmp_path):
    from cryptography import x509

    cert_path, key_path = ensure_certificate(
        tmp_path, ["192.168.1.50", "myshare.local"]
    )
    assert cert_path.endswith(CERT_FILE)
    assert key_path.endswith(KEY_FILE)

    with open(cert_path, "rb") as handle:
        cert = x509.load_pem_x509_certificate(handle.read())
    san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    dns_names = set(san.get_values_for_type(x509.DNSName))
    ips = {str(value) for value in san.get_values_for_type(x509.IPAddress)}
    assert "localhost" in dns_names
    assert "myshare.local" in dns_names
    assert "127.0.0.1" in ips
    assert "192.168.1.50" in ips


def test_key_file_is_private(tmp_path):
    if os.name == "nt":
        # Windows has no file mode to check: chmod there only toggles the
        # read-only flag, and the key is protected by the ACL of the per-user
        # AppData folder it is written into. The POSIX check below is the one
        # that can be proven from a test.
        pytest.skip("Windows has no POSIX file mode to assert")
    _, key_path = ensure_certificate(tmp_path, ["192.168.1.50"])
    mode = stat.S_IMODE(os.stat(key_path).st_mode)
    assert mode == 0o600


def test_certificate_pair_loads_into_an_ssl_context(tmp_path):
    cert_path, key_path = ensure_certificate(tmp_path, ["10.0.0.5"])
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_path, key_path)
    assert context is not None


def test_certificate_is_reused_when_nothing_changed(tmp_path):
    first = ensure_certificate(tmp_path, ["10.0.0.5"])
    with open(first[0], "rb") as handle:
        before = handle.read()
    second = ensure_certificate(tmp_path, ["10.0.0.5"])
    assert first == second
    with open(second[0], "rb") as handle:
        assert handle.read() == before


def test_certificate_is_regenerated_when_the_address_changes(tmp_path):
    first = ensure_certificate(tmp_path, ["10.0.0.5"])
    with open(first[0], "rb") as handle:
        before = handle.read()
    second = ensure_certificate(tmp_path, ["10.0.0.9"])
    with open(second[0], "rb") as handle:
        assert handle.read() != before
