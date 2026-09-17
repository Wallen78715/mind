"""MU-WORKSTATION-HARDENING — browser-origin protection for the local workstation.

WHY THIS EXISTS (a confirmed defect, not a theoretical one): the workstation binds 127.0.0.1, but "localhost
only" does NOT mean "unreachable". Any website the operator visits in the same browser can issue a cross-site
POST to http://127.0.0.1:<port>/... . This was demonstrated against the pre-fix build: a request carrying
`Origin: https://evil.example` successfully drove the anchor route and WROTE CANON (story_time None -> 666.0).
An earlier note in this programme called the missing CSRF protection "acceptable for a loopback single-user
tool" — that reasoning was incomplete and is corrected here.

WHAT THIS ENFORCES
  1. Host validation (every request): the Host header must be a loopback name. This blocks DNS-rebinding,
     where an attacker's domain resolves to 127.0.0.1 so their page becomes same-origin with the workstation.
  2. Origin/Referer validation (state-changing methods only: POST/PUT/PATCH/DELETE): if an Origin (or, absent
     that, a Referer) is present, it must be one of our own loopback origins. Browsers send Origin on
     cross-site POSTs, so this blocks the demonstrated attack.

WHAT THIS DOES NOT CLAIM
  * It is not a CSRF token scheme. A request with NO Origin and NO Referer is allowed (curl, scripts, the test
    client). That is deliberate: the threat model is the operator's BROWSER being used against them, and
    browsers do send Origin cross-site. A local process already able to forge arbitrary headers has host-level
    access and is outside this boundary.
  * It is not authentication. Anything running as the operator on their own machine can still use the tool.
  * It is not a claim of "security certified" — it closes one demonstrated hole, with tests proving it.
"""
from urllib.parse import urlparse

UNSAFE_METHODS = ("POST", "PUT", "PATCH", "DELETE")
_LOOPBACK_NAMES = ("127.0.0.1", "localhost", "::1", "[::1]")


def _hostname_of(value):
    """Hostname from a Host header or an absolute URL, port stripped. None if unparseable."""
    if not value:
        return None
    v = value.strip()
    if "://" in v:
        v = urlparse(v).netloc
    if v.startswith("["):                       # [::1]:5055
        return v.split("]")[0] + "]"
    return v.split(":")[0] if ":" in v else v


def is_loopback(value):
    return _hostname_of(value) in _LOOPBACK_NAMES


def check_request(method, host_header, origin_header, referer_header):
    """Return None if allowed, else (status, title, detail). Pure function — trivially testable."""
    if not is_loopback(host_header):
        return (403, "Refused: unexpected Host",
                "This workstation only answers requests addressed to localhost. A request arrived with "
                "Host %r, which is how a DNS-rebinding attack reaches a local tool. Refused." % (host_header,))
    if method.upper() in UNSAFE_METHODS:
        stated = origin_header or referer_header
        if stated and not is_loopback(stated):
            return (403, "Refused: cross-site request",
                    "A state-changing request arrived claiming to come from %r. Only this workstation's own "
                    "pages may change state — a website you visit must never be able to drive your project. "
                    "Refused." % (stated,))
    return None
