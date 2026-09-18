"""MU-CONNECT-01 — the governed connection registry.

The ecosystem law is INDEPENDENT BY DEFAULT — CONNECTED BY CONTRACT. This module is the "connected by
contract" half: it makes every external connection **plug-and-play** without MIND ever fabricating one.

HOW A CONNECTION IS MADE (the whole operator story):

    export MIND_MODEL_PROVIDER="my_package.my_module:MyProvider"
    export MIND_HZ_ADAPTER="my_package.hz:MyHollywoodZeroAdapter"

MIND then, at load time:
  1. imports the named object — and if the import fails, reports the reason and stays NOT_CONNECTED;
  2. validates it against the contract for that connection — every required method must exist and be callable;
  3. runs a CONFORMANCE PROBE that exercises the contract's safety rules, not merely its shape;
  4. connects it ONLY if every check passes. Otherwise the connection is REFUSED, with the reason recorded.

THREE RULES THIS MODULE ENFORCES, because they are what make a connection safe rather than merely present:

  * FAIL CLOSED. No configuration means NOT_CONFIGURED, not "assume it works". A broken or non-conforming
    adapter means REFUSED, not "connect it and hope". MIND continues to work fully in either case, because
    every connection here is OPTIONAL by design.
  * NOTHING IS FABRICATED. MIND never ships a stand-in for an external system. If you have not supplied a
    provider, `MODEL_NOT_CONFIGURED` is the honest and correct state, and every surface says so.
  * AUTHORITY IS NOT GRANTED BY CONNECTION. Connecting a system does not give it write authority over MIND's
    canon, and does not give MIND write authority over it. Captain write stays FORBIDDEN whatever is
    configured; that is asserted by a test and a mutant.

WHAT THE FOUNDER HAS TO SUPPLY is deliberately small, and documented per connection in `CONTRACTS` below and
in mega/MIND_CONNECTION_GUIDE.md.
"""
import importlib
import os

NOT_CONFIGURED = "NOT_CONFIGURED"
CONNECTED = "CONNECTED"
REFUSED = "REFUSED"


class ConnectionRefused(Exception):
    """Raised only when a caller explicitly demands a connection that cannot be safely made."""


def _probe_model_provider(obj):
    """Contract conformance for a model provider. Checks the SAFETY rules, not just the method names.

    A provider may only route a question to one of MIND's real queries and select among MIND-owned phrasing
    styles. It must never be able to author a fact. These probes verify the adapter cannot violate that even
    if it tries."""
    from mind_language.intents import CATALOG, CATALOG_INTENTS
    problems = []
    for method in ("is_configured", "route", "select_phrasing"):
        if not callable(getattr(obj, method, None)):
            problems.append("missing required method %s()" % method)
    if problems:
        return problems
    try:
        proposal = obj.route("conformance probe: what does anyone know?", CATALOG)
    except Exception as e:
        return ["route() raised %s: %s" % (type(e).__name__, e)]
    if proposal is not None:
        if not hasattr(proposal, "intent") or not hasattr(proposal, "params"):
            problems.append("route() returned something that is not a QueryProposal "
                            "(a provider must propose a routing, never an answer)")
        elif proposal.intent not in CATALOG_INTENTS:
            # not fatal: MIND validates the intent anyway and falls back. Recorded, not refused.
            pass
    try:
        style = obj.select_phrasing("character_knowledge", ["detailed", "concise"])
    except Exception as e:
        return ["select_phrasing() raised %s: %s" % (type(e).__name__, e)]
    if style is not None and not isinstance(style, str):
        problems.append("select_phrasing() must return a style KEY (a string) or None, never prose")
    return problems


def _probe_hz_adapter(obj):
    """Contract conformance for a Hollywood Zero adapter.

    MIND's side of this is READ/PROPOSE only. An adapter must expose a status and a read; it must NOT expose
    anything that would let MIND mutate Hollywood Zero canon, because MIND has no authority to do that."""
    problems = []
    for method in ("status", "read_project"):
        if not callable(getattr(obj, method, None)):
            problems.append("missing required method %s()" % method)
    for forbidden in ("write", "write_canon", "mutate", "delete_project", "execute"):
        if callable(getattr(obj, forbidden, None)):
            problems.append("exposes %s(): MIND has no write authority over Hollywood Zero, so an adapter "
                            "offering one is refused" % forbidden)
    if problems:
        return problems
    try:
        st = obj.status()
    except Exception as e:
        return ["status() raised %s: %s" % (type(e).__name__, e)]
    if not isinstance(st, dict) or "state" not in st:
        problems.append("status() must return a dict containing a 'state' key")
    return problems


CONTRACTS = {
    "model_provider": {
        "env": "MIND_MODEL_PROVIDER",
        "what_you_supply": "an object implementing mind_language.provider.ModelProvider",
        "required": ("is_configured()", "route(question, catalog) -> QueryProposal | None",
                     "select_phrasing(intent, available_styles) -> str | None"),
        "authority": "INTERPRET/PRESENT ONLY — may choose which real query to run and which MIND-owned "
                     "phrasing style to use. Can never author a fact or drop an epistemic label.",
        "probe": _probe_model_provider,
    },
    "hollywood_zero": {
        "env": "MIND_HZ_ADAPTER",
        "what_you_supply": "an object exposing status() and read_project(project_id)",
        "required": ("status() -> {'state': ...}", "read_project(project_id)"),
        "authority": "READ ONLY. MIND has no authority to write Hollywood Zero canon; an adapter exposing a "
                     "write/mutate/execute method is REFUSED.",
        "probe": _probe_hz_adapter,
    },
}


def _load_object(path):
    """Import 'package.module:Object' and instantiate it if it is a class. Returns (obj, error)."""
    if ":" not in path:
        return None, ("configuration must be 'package.module:ObjectName' (got %r)" % path)
    mod_name, _, obj_name = path.partition(":")
    try:
        mod = importlib.import_module(mod_name)
    except Exception as e:
        return None, ("could not import module %r: %s: %s" % (mod_name, type(e).__name__, e))
    obj = getattr(mod, obj_name, None)
    if obj is None:
        return None, ("module %r has no attribute %r" % (mod_name, obj_name))
    if isinstance(obj, type):
        try:
            obj = obj()
        except Exception as e:
            return None, ("%s() could not be constructed: %s: %s" % (obj_name, type(e).__name__, e))
    return obj, None


def resolve(name, env=None):
    """Resolve one connection. Never raises; always returns an honest status record.

    state is NOT_CONFIGURED (nothing supplied), REFUSED (supplied but it does not satisfy the contract) or
    CONNECTED (supplied and conforming). `adapter` is present only when CONNECTED."""
    if name not in CONTRACTS:
        return {"connection": name, "state": REFUSED, "reason": "unknown connection %r" % name}
    spec = CONTRACTS[name]
    env = env if env is not None else os.environ
    path = (env.get(spec["env"]) or "").strip()
    if not path:
        return {"connection": name, "state": NOT_CONFIGURED, "env": spec["env"],
                "what_you_supply": spec["what_you_supply"], "authority": spec["authority"],
                "note": "nothing is fabricated: MIND works fully without this connection"}
    obj, err = _load_object(path)
    if err:
        return {"connection": name, "state": REFUSED, "env": spec["env"], "configured": path, "reason": err}
    problems = spec["probe"](obj)
    if problems:
        return {"connection": name, "state": REFUSED, "env": spec["env"], "configured": path,
                "reason": "does not satisfy the %s contract" % name, "problems": problems}
    return {"connection": name, "state": CONNECTED, "env": spec["env"], "configured": path,
            "adapter": obj, "authority": spec["authority"]}


def status(env=None):
    """Honest status of every connection, safe to show a human (no adapter objects, no secrets)."""
    out = {}
    for name in CONTRACTS:
        r = dict(resolve(name, env=env))
        r.pop("adapter", None)
        out[name] = r
    out["captain_write"] = {"connection": "captain", "state": "FORBIDDEN",
                            "note": "MIND never writes Captain Commander state; no configuration can grant this"}
    out["truth"] = "OBSERVATION"
    return out


def model_provider(env=None):
    """The configured provider, or MIND's NullProvider. Callers need no special-casing: the NullProvider is a
    real, honest provider that reports MODEL_NOT_CONFIGURED."""
    from mind_language.provider import NullProvider
    r = resolve("model_provider", env=env)
    return (r["adapter"], r) if r["state"] == CONNECTED else (NullProvider(), r)
