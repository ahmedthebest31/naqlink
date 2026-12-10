"""Self-signed certificate generation for the optional HTTPS mode."""

from __future__ import annotations

import datetime as dt
import ipaddress
import json
import os
from pathlib import Path

CERT_FILE = "localshare-cert.pem"
KEY_FILE = "localshare-key.pem"
META_FILE = "localshare-cert.json"
VALID_DAYS = 825
RENEW_BEFORE_DAYS = 30
COMMON_NAME = "localShare"


def certificate_hosts(hostnames) -> tuple[list[str], list[str]]:
    """Split hostnames into DNS names and IP addresses, sorted and deduplicated."""
    dns: set[str] = set()
    ips: set[str] = set()
    for host in hostnames:
        host = (host or "").strip()
        if not host:
            continue
        try:
            ips.add(str(ipaddress.ip_address(host)))
        except ValueError:
            dns.add(host)
    return sorted(dns), sorted(ips)


def _read_meta(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return {}


def _is_expiring(cert_path: Path) -> bool:
    from cryptography import x509

    try:
        cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
        expiry = cert.not_valid_after_utc
    except Exception:
        return True
    return expiry - dt.datetime.now(dt.UTC) < dt.timedelta(days=RENEW_BEFORE_DAYS)


def ensure_certificate(directory, hostnames, force: bool = False) -> tuple[str, str]:
    """Return (cert_path, key_path), generating a self-signed pair when needed.

    The certificate is regenerated when it is missing, close to expiry, or was
    issued for a different set of addresses (a new Wi-Fi network changes the
    IP the phone connects to).
    """
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    cert_path = directory / CERT_FILE
    key_path = directory / KEY_FILE
    meta_path = directory / META_FILE

    dns_names, ip_addresses = certificate_hosts(
        ["localhost", "127.0.0.1"] + list(hostnames)
    )
    meta = _read_meta(meta_path)
    reusable = (
        not force
        and cert_path.exists()
        and key_path.exists()
        and meta.get("dns") == dns_names
        and meta.get("ips") == ip_addresses
        and not _is_expiring(cert_path)
    )
    if reusable:
        return str(cert_path), str(key_path)

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, COMMON_NAME),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, COMMON_NAME),
        ]
    )
    now = dt.datetime.now(dt.UTC)
    san = [x509.DNSName(name) for name in dns_names]
    san += [x509.IPAddress(ipaddress.ip_address(ip)) for ip in ip_addresses]
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=5))
        .not_valid_after(now + dt.timedelta(days=VALID_DAYS))
        .add_extension(x509.SubjectAlternativeName(san), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False
        )
        .sign(key, hashes.SHA256())
    )

    key_bytes = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )
    cert_bytes = cert.public_bytes(serialization.Encoding.PEM)

    tmp_key = key_path.with_suffix(".pem.tmp")
    tmp_key.write_bytes(key_bytes)
    if os.name != "nt":
        # Windows has no file mode: os.chmod there can only toggle the read-only
        # flag, and the key is protected by the ACL of the per-user AppData
        # folder it lives in. Asking for 0o600 on POSIX keeps other local users
        # out on the machines where that actually means something.
        os.chmod(tmp_key, 0o600)
    os.replace(tmp_key, key_path)

    tmp_cert = cert_path.with_suffix(".pem.tmp")
    tmp_cert.write_bytes(cert_bytes)
    os.replace(tmp_cert, cert_path)

    meta_path.write_text(
        json.dumps(
            {
                "dns": dns_names,
                "ips": ip_addresses,
                "created": now.isoformat(),
                "expires": (now + dt.timedelta(days=VALID_DAYS)).isoformat(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return str(cert_path), str(key_path)
