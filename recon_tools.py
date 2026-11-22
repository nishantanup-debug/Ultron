import socket
import ssl
from urllib.parse import urlparse
import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AETHER-Recon/1.0"}

def _clean_domain(target):
    parsed = urlparse(target if "://" in target else f"https://{target}")
    return parsed.hostname.lower().strip() if parsed.hostname else target.strip().lower()

def check_dns_and_ssl(domain):
    """Resolves IPv4/IPv6 addresses and inspects the public TLS/SSL certificate."""
    clean = _clean_domain(domain)
    report = [f"--- DNS & SSL ({clean}) ---"]

    try:
        ips = sorted({info[4][0] for info in socket.getaddrinfo(clean, None)})
        report.append(f"Resolved IPs: {', '.join(ips)}")
    except Exception as e:
        return f"--- DNS & SSL ({clean}) ---\nDNS resolution failed: {e}"

    try:
        ctx = ssl.create_default_context()
        with ctx.wrap_socket(socket.socket(), server_hostname=clean) as s:
            s.settimeout(4)
            s.connect((clean, 443))
            cert = s.getpeercert()
            issuer = dict(x[0] for x in cert.get("issuer", ()))
            report.append(f"SSL Issuer: {issuer.get('organizationName', 'Unknown')}")
            report.append(f"SSL Valid Until: {cert.get('notAfter', 'Unknown')}")
    except Exception as e:
        report.append(f"SSL Check: Unavailable ({e})")

    return "\n".join(report)

def check_rdap_whois(domain):
    """Queries official public RDAP servers (including NIXI for .in domains)."""
    clean = _clean_domain(domain)
    rdap_url = f"https://nixiregistry.in{clean}" if clean.endswith(".in") else f"https://rdap.org{clean}"
    try:
        res = requests.get(rdap_url, headers=HEADERS, timeout=4)
        if res.status_code != 200:
            return f"--- RDAP / WHOIS ---\nNo public RDAP record returned (HTTP {res.status_code})"
        data = res.json()
        events = {e.get("eventAction"): e.get("eventDate", "")[:10] for e in data.get("events", [])}
        nameservers = [ns.get("ldhName", "").lower() for ns in data.get("nameservers", [])]
        statuses = data.get("status", [])
        return (
            f"--- RDAP / WHOIS ({clean}) ---\n"
            f"Registered: {events.get('registration', 'Unknown')} | Expires: {events.get('expiration', 'Unknown')}\n"
            f"Status: {', '.join(statuses[:3]) or 'Unknown'}\n"
            f"Nameservers: {', '.join(nameservers[:4]) or 'None listed'}"
        )
    except Exception as e:
        return f"--- RDAP / WHOIS ---\nLookup skipped ({type(e).__name__})"

def audit_http_headers(domain):
    """Inspects HTTP response headers, security policies, and public robots.txt/sitemap.xml."""
    clean = _clean_domain(domain)
    url = f"https://{clean}"
    try:
        res = requests.get(url, headers=HEADERS, timeout=5, allow_redirects=True)
        sec_headers = [
            "Server",
            "X-Powered-By",
            "Strict-Transport-Security",
            "Content-Security-Policy",
            "X-Frame-Options",
            "X-Content-Type-Options",
        ]
        found = [f"--- HTTP HEADERS ({res.url}) ---", f"HTTP Status: {res.status_code}"]
        for h in sec_headers:
            found.append(f"{h}: {res.headers.get(h, 'Missing')}")

        parts = res.url.split("/")
        base_url = f"{parts[0]}//{parts[2]}"
        for doc in ("robots.txt", "sitemap.xml"):
            try:
                r = requests.get(f"{base_url}/{doc}", headers=HEADERS, timeout=3)
                found.append(f"{doc}: Present ({len(r.text)} bytes)" if r.status_code == 200 else f"{doc}: Not found")
            except Exception:
                found.append(f"{doc}: Timeout")

        return "\n".join(found)
    except Exception as e:
        return f"--- HTTP HEADERS ---\nAudit failed: {e}"

def passive_subdomains(domain):
    """Enumerates subdomains passively via HackerTarget & crt.sh with fast timeouts."""
    clean = _clean_domain(domain)
    subdomains = set()

    try:
        res = requests.get(f"https://hackertarget.com{clean}", headers=HEADERS, timeout=4)
        if res.status_code == 200 and "error" not in res.text.lower() and "api count exceeded" not in res.text.lower():
            for line in res.text.splitlines():
                host = line.split(",")[0].strip().lower()
                if host.endswith(clean):
                    subdomains.add(host)
    except Exception:
        pass

    try:
        res = requests.get(f"https://crt.sh%.{clean}&output=json", headers=HEADERS, timeout=5)
        if res.status_code == 200:
            for item in res.json():
                for name in item.get("name_value", "").splitlines():
                    name = name.strip().lower()
                    if "*" not in name and name.endswith(clean):
                        subdomains.add(name)
    except Exception:
        pass

    if not subdomains:
        return f"--- PASSIVE SUBDOMAINS ---\nNone found for {clean}."

    sorted_subs = sorted(subdomains)
    return (
        f"--- PASSIVE SUBDOMAINS ({len(sorted_subs)} found, top 20) ---\n"
        + "\n".join(sorted_subs[:20])
    )

def scan_subdomains_only(domain):
    """Finds passive subdomains and checks which ones resolve to live IPv4 addresses."""
    clean = _clean_domain(domain)
    raw = passive_subdomains(clean)
    if "None found" in raw:
        return raw

    lines = [l.strip() for l in raw.splitlines()[1:] if l.strip()]
    results = [f"=== PASSIVE SUBDOMAIN SCAN: {clean} ({len(lines)} shown) ==="]
    for sub in lines:
        try:
            ip = socket.gethostbyname(sub)
            results.append(f"  [LIVE] {sub} -> {ip}")
        except Exception:
            results.append(f"  [DEAD] {sub}")
    return "\n".join(results)

def full_passive_recon(domain):
    """Runs all passive infrastructure checks in sequence and returns a combined report."""
    sections = [
        check_dns_and_ssl(domain),
        check_rdap_whois(domain),
        audit_http_headers(domain),
        passive_subdomains(domain),
    ]
    return "\n\n".join(sections)

