import ipaddress
import re
import socket
from urllib.parse import quote, urlparse

import requests
from recon_tools import HEADERS

WHOIS_TIMEOUT = 5
WHOIS_MAX_BYTES = 65536


def _normalize_domain(target):
    value = target.strip()
    parsed = urlparse(value if "://" in value else f"//{value}")
    domain = (parsed.hostname or "").rstrip(".").lower()
    if not domain:
        raise ValueError("Enter a valid domain name.")

    try:
        ipaddress.ip_address(domain)
    except ValueError:
        pass
    else:
        raise ValueError("WHOIS and domain RDAP lookups require a domain name, not an IP address.")

    try:
        ascii_domain = domain.encode("idna").decode("ascii")
    except UnicodeError as error:
        raise ValueError("Enter a valid domain name.") from error

    labels = ascii_domain.split(".")
    if len(ascii_domain) > 253 or len(labels) < 2 or any(
        not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
        for label in labels
    ):
        raise ValueError("Enter a valid domain name.")
    return ascii_domain


def _query_whois(server, domain):
    if not re.fullmatch(r"[A-Za-z0-9.-]+", server):
        raise ValueError("The WHOIS server returned an invalid referral.")

    chunks = []
    total = 0
    with socket.create_connection((server, 43), timeout=WHOIS_TIMEOUT) as connection:
        connection.settimeout(WHOIS_TIMEOUT)
        connection.sendall(f"{domain}\r\n".encode("ascii"))
        while total < WHOIS_MAX_BYTES:
            chunk = connection.recv(min(4096, WHOIS_MAX_BYTES - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
    return b"".join(chunks).decode("utf-8", errors="replace")


def whois_lookup(target):
    """Looks up a domain using IANA's WHOIS referral and the registrar WHOIS server."""
    try:
        domain = _normalize_domain(target)
        iana_record = _query_whois("whois.iana.org", domain)
        referral = re.search(r"(?im)^(?:refer|whois):\s*(\S+)", iana_record)
        if not referral:
            return f"--- WHOIS ({domain}) ---\n{iana_record[:12000].strip() or 'No WHOIS record returned.'}"

        record = _query_whois(referral.group(1), domain)
        if len(record) > 12000:
            record = record[:12000].rstrip() + "\n[Response truncated]"
        return f"--- WHOIS ({domain}) ---\n{record.strip() or 'No WHOIS record returned.'}"
    except ValueError as error:
        return f"--- WHOIS ---\n{error}"
    except (OSError, socket.timeout) as error:
        return f"--- WHOIS ---\nLookup failed ({type(error).__name__}). WHOIS port 43 may be unavailable."


def rdap_lookup(target):
    """Looks up a domain through the public RDAP bootstrap service over HTTPS."""
    try:
        domain = _normalize_domain(target)
    except ValueError as error:
        return f"--- RDAP ---\n{error}"

    url = f"https://rdap.org/domain/{quote(domain, safe='.-')}"
    try:
        response = requests.get(url, headers=HEADERS, timeout=8)
        if response.status_code != 200:
            return f"--- RDAP ({domain}) ---\nNo public RDAP record returned (HTTP {response.status_code})."

        data = response.json()
        events = {
            event.get("eventAction"): event.get("eventDate", "")[:10]
            for event in data.get("events", [])
        }
        nameservers = [
            server.get("ldhName", "").lower()
            for server in data.get("nameservers", [])
            if server.get("ldhName")
        ]
        statuses = data.get("status", [])
        return (
            f"--- RDAP ({domain}) ---\n"
            f"Registered: {events.get('registration', 'Unknown')} | "
            f"Expires: {events.get('expiration', 'Unknown')}\n"
            f"Status: {', '.join(statuses[:3]) or 'Unknown'}\n"
            f"Nameservers: {', '.join(nameservers[:4]) or 'None listed'}"
        )
    except (requests.RequestException, ValueError, TypeError) as error:
        return f"--- RDAP ({domain}) ---\nLookup failed ({type(error).__name__})."