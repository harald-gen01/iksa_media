"""Qué direcciones cuentan como internet público para descargar fuentes."""

import ipaddress

# Traducción IPv6 de una dirección IPv4: cuenta la IPv4 que lleva dentro.
NAT64 = ipaddress.ip_network("64:ff9b::/96")


def is_public(address):
    ip = ipaddress.ip_address(address)
    if ip.version == 6:
        if ip.teredo:
            return False
        inner = ip.sixtofour
        if ip in NAT64:
            inner = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
        if inner:
            return is_public(str(inner))
    return ip.is_global and not ip.is_multicast and not ip.is_reserved
