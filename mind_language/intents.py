"""MU-MODEL-01 — deterministic natural-language interpreter.

Maps a bounded set of filmmaker questions to the engine's REAL structured queries, with no model. This is a
deterministic interpreter (keyword/pattern matching over normalized text), clearly not an LLM: same input
always yields the same parse. If a question matches no intent, the interpreter returns None and the caller
fails honestly (FAIL HONESTLY, §46) — it never invents an answer.

Each intent declares:
  * name             — stable intent id (also the routing token a future provider would propose)
  * description      — what real question it answers
  * a matcher        — recognizes the question and extracts raw parameters
  * a resolver+runner (in nl.py) — turns raw params into engine ids and runs the real query

Parameter resolution (e.g. a character NAME -> an entity id) uses the engine's own resolver, so the NL layer
never guesses ids and never leaks internal identifiers to the user.
"""
import re

# The catalog is data: (intent, description, needs) so a future provider can be shown exactly which real
# queries exist and what each needs — the same catalog the deterministic matcher uses.
CATALOG = [
    ("character_knowledge", "what a character knows/believes right now", ["character"]),
    ("knowledge_timeline", "when a character learns things across the story", ["character"]),
    ("who_knows_at_scene", "who knows what at a given scene (characters, audience, world)", ["scene"]),
    ("dramatic_irony", "where the audience knows more than the characters present", []),
    ("object_trace", "where an object appears through the story", ["object"]),
    ("unresolved_setups", "what is set up but not evidenced as paid off", []),
    ("scene_impact", "what depends on a scene / what a what-if on it would touch", ["scene"]),
    ("briefing", "the executive briefing: what matters right now", []),
    ("story_threads", "the facts/reveals worth following across the film", []),
    ("knowledge_gaps", "what a character does NOT know / what MIND cannot place", ["character"]),
    ("explain_knowledge", "how/why MIND says a character knows what it does (the evidence)", ["character"]),
    ("production_status", "recorded frictions, formally impossible requirements, and open decisions", []),
    ("coverage_status", "what shot coverage is on record, and where it is simply unknown", []),
    ("self_knowledge", "what MIND can honestly claim, how good its evidence is, what is stale", []),
]

CATALOG_INTENTS = {c[0] for c in CATALOG}


def _norm(q: str) -> str:
    return re.sub(r"\s+", " ", (q or "").strip().lower())


def _scene_token(q: str):
    m = re.search(r"scene\s+([a-z0-9\-]+)", q)
    return m.group(1).upper() if m else None


def _quoted_or_after(q: str, markers):
    """Extract a name: prefer a 'quoted' span, else the words after a marker like 'about'/'of', stopping at a
    trailing question verb/preposition so 'alex know' becomes 'alex'."""
    m = re.search(r"[\"']([^\"']+)[\"']", q)
    if m:
        return m.group(1).strip()
    _stop = r"(?:\?|$|\s+(?:know|knows|believe|believes|learn|learns|find|found|about|in|at|across|through|appear|appears|when|does|did))"
    for marker in markers:
        m = re.search(marker + r"\s+([a-z0-9 \-]+?)" + _stop, q)
        if m:
            name = m.group(1).strip()
            # drop a leading stray verb captured by a broad marker
            name = re.sub(r"^(does|did|know|knows|the)\s+", "", name).strip()
            if name:
                return name
    return None


def interpret(question: str):
    """Deterministically map a question to (intent, raw_params), or None if unrecognized.

    Returns a dict {"intent": str, "params": dict, "matched_text": str} or None."""
    q = _norm(question)
    if not q:
        return None

    # who knows ... at scene N  (check before generic 'know' intents)
    if ("who knows" in q or "who is aware" in q) and _scene_token(q):
        return {"intent": "who_knows_at_scene", "params": {"scene": _scene_token(q)}, "matched_text": q}

    # dramatic irony / audience knows more
    if "dramatic irony" in q or ("audience" in q and ("more than" in q or "ahead" in q)):
        return {"intent": "dramatic_irony", "params": {}, "matched_text": q}

    # when does X learn / knowledge timeline
    if ("when does" in q or "when did" in q) and ("learn" in q or "know" in q or "find out" in q):
        name = _quoted_or_after(q, [r"does", r"did"])
        if name:
            return {"intent": "knowledge_timeline", "params": {"character": name}, "matched_text": q}
    if "knowledge timeline" in q or ("timeline" in q and "know" in q):
        name = _quoted_or_after(q, [r"for", r"of"])
        if name:
            return {"intent": "knowledge_timeline", "params": {"character": name}, "matched_text": q}

    # what does NOT X know / what doesn't X know / what don't you know about X  -> honest gaps
    _gap = (" not know" in q or "does not know" in q or "doesn't know" in q or "don't know" in q
            or (("doesn't" in q or "don't" in q or " not " in q) and "know" in q and "what" in q))
    if _gap:
        name = _quoted_or_after(q, [r"about", r"doesn't", r"don't", r"does"])
        if name:
            name = re.sub(r"\s+not$", "", name).strip()   # 'sam not' -> 'sam'
            if name:
                return {"intent": "knowledge_gaps", "params": {"character": name}, "matched_text": q}

    # how/why does X know ...  -> explanation of the knowledge (the evidence)
    if ("how does" in q or "why does" in q or "how do you know" in q or "why do you" in q) and ("know" in q or "believe" in q):
        name = _quoted_or_after(q, [r"does", r"do you know"])
        if name:
            return {"intent": "explain_knowledge", "params": {"character": name}, "matched_text": q}

    # what does X know / does X know Y  -> current character knowledge
    if ("what does" in q or "does" in q) and ("know" in q or "believe" in q):
        name = _quoted_or_after(q, [r"does", r"what does"])
        if name:
            return {"intent": "character_knowledge", "params": {"character": name}, "matched_text": q}

    # where does object O appear / trace object
    if ("where" in q and "appear" in q) or ("trace" in q):
        name = _quoted_or_after(q, [r"does", r"trace", r"the"])
        if name:
            return {"intent": "object_trace", "params": {"object": name}, "matched_text": q}

    # unresolved setups
    if ("setup" in q or "set up" in q) and ("unresolved" in q or "not paid" in q or "without" in q or "payoff" in q):
        return {"intent": "unresolved_setups", "params": {}, "matched_text": q}

    # scene impact / what depends on scene N / what breaks if we remove scene N
    if _scene_token(q) and ("depend" in q or "break" in q or "remove" in q or "impact" in q or "affect" in q):
        return {"intent": "scene_impact", "params": {"scene": _scene_token(q)}, "matched_text": q}

    # story threads
    if "thread" in q or ("follow" in q and "fact" in q):
        return {"intent": "story_threads", "params": {}, "matched_text": q}

    # production: frictions / impossible / decisions / blockers
    if ("impossible" in q or "friction" in q or "blocking" in q or "blocker" in q
            or ("decision" in q and "shoot" not in q) or "contradiction" in q):
        return {"intent": "production_status", "params": {}, "matched_text": q}

    # coverage
    if "coverage" in q or ("covered" in q and ("what" in q or "which" in q)) or "shot list" in q or "shotlist" in q:
        return {"intent": "coverage_status", "params": {}, "matched_text": q}

    # MIND's knowledge about itself
    if (("what" in q and "prove" in q) or "how do you know" in q and "character" not in q
            or "how reliable" in q or "evidence quality" in q or "stale" in q
            or ("what" in q and "you know" in q and "about yourself" in q)
            or "truth ceiling" in q or "confident" in q):
        return {"intent": "self_knowledge", "params": {}, "matched_text": q}

    # executive briefing
    if "briefing" in q or "what matters" in q or ("summary" in q and "project" in q):
        return {"intent": "briefing", "params": {}, "matched_text": q}

    return None
