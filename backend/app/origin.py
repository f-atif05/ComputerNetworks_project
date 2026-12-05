"""Shared LOCAL/REMOTE logic used by sockets/server.py and the API (whoami, complaint origin).

Deliberately has NO dependency on config/database so server.py can import it standalone.
"""
import ipaddress
import socket
from typing import Optional


def _normalize(ip: str) -> Optional[ipaddress._BaseAddress]:
    try:
        addr = ipaddress.ip_address(ip.split("%")[0])  # strip IPv6 zone id
    except ValueError:
        return None
    if addr.version == 6 and addr.ipv4_mapped:  # ::ffff:1.2.3.4 -> 1.2.3.4
        addr = addr.ipv4_mapped
    return addr


def lan_ip() -> Optional[str]:
    """This machine's primary LAN IP. A UDP 'connect' sends no packets; it only
    makes the OS choose the outgoing interface."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def is_local(client_ip: str, *own_ips: str) -> bool:
    """LOCAL = loopback address, or one of the server's own IPs."""
    client = _normalize(client_ip)
    if client is None:
        return False
    if client.is_loopback:
        return True
    candidates = list(own_ips) + [lan_ip() or ""]
    return any(client == _normalize(ip) for ip in candidates if ip)


def classify(client_ip: str, *own_ips: str) -> str:
    return "LOCAL" if is_local(client_ip, *own_ips) else "REMOTE"


def complaint_origin(client_ip: str, *own_ips: str) -> str:
    """Silent Box twist: same logic, different labels."""
    return "campus" if is_local(client_ip, *own_ips) else "outside"