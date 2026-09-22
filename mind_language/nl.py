"""MU-MODEL-01 — governed natural-language entry point.

`ask(platform, question, provider=NullProvider())` answers a natural-language question about a MIND project.

Governance (structural, not merely documented):
  * The deterministic interpreter (intents.py) runs FIRST. With no provider, it does all the work.
  * If it does not recognize the question AND a provider is configured, the provider may propose a ROUTING
    (an intent + params drawn from the real catalog). The provider never returns an answer.
  * Whatever the source of the routing, the REAL engine query for that intent runs, and the engine's result
    is the authority. The renderer (answer.py) states it at exactly the engine's epistemic class.
  * Therefore the model can only pick which real question to ask — it can never author or alter a fact.
  * Character/object NAMES are resolved to ids via the engine's own resolver; the NL layer never guesses ids.
  * If a name doesn't resolve, or the intent is unknown, or params are missing, the answer fails honestly.

Read-only: this module calls only read-only engine/query functions. It never writes canon, never mutates a
branch, and holds no authority beyond READ.
"""
from mind_language import answer as A
from mind_language import intents as I
from mind_language import explain as EX
from mind_language import phrasing as PH
from mind_language.provider import NullProvider

# routed via the workstation read-only query layer (pure functions over the platform; no Flask).
from mind_universe.film_mind import FilmMindError
from mind_workstation import queries as Q


def _resolve_character(P, name):
    if not name:
        return None
    # case-insensitive match against real character display names/aliases (the NL layer must not require the
    # user to match the engine's exact casing; the engine's own resolver stays exact and untouched).
    target = name.strip().lower()
    matches = [c["id"] for c in Q.character_catalogue(P) if c["name"].lower() == target]
    if len(matches) == 1:
        return matches[0]
    hits = P.universe.resolve_name(name)["candidates"]   # exact-match fallback
    return hits[0] if len(hits) == 1 else None


def _resolve_object(P, name):
    if not name:
        return None
    target = name.strip().lower()
    cat = Q.object_catalogue(P)
    # exact, then 'the X' vs 'X', then unique substring — so "letter" resolves "The Letter"
    for norm in (target, "the " + target):
        matches = [o["id"] for o in cat if o["name"].lower() == norm]
        if len(matches) == 1:
            return matches[0]
    sub = [o["id"] for o in cat if target in o["name"].lower()]
    if len(sub) == 1:
        return sub[0]
    hits = P.universe.resolve_name(name)["candidates"]
    return hits[0] if len(hits) == 1 else None


def _provenance(query, provider, model_routed, phrasing_style=None):
    return {"query": query, "model_involved_in_facts": False, "model_routed_selection": model_routed,
            "phrasing_style": phrasing_style, "phrasing_selected_by": (provider.identity if phrasing_style and provider and provider.is_configured() else "mind-default"),
            "provider": provider.identity, "source": "deterministic-engine"}


def ask(platform, question, provider=None):
    """Answer a natural-language question. Returns an answer.Answer. Facts always come from the engine."""
    provider = provider or NullProvider()
    parsed = I.interpret(question)
    model_routed = False

    if parsed is None and provider.is_configured():
        # the model may ROUTE (propose which real query to run) — never answer
        proposal = provider.route(question, I.CATALOG)
        if proposal is not None and proposal.intent in I.CATALOG_INTENTS:
            parsed = {"intent": proposal.intent, "params": dict(proposal.params), "matched_text": question}
            model_routed = True

    if parsed is None:
        return A.not_understood(question, provider.identity)

    intent, params = parsed["intent"], parsed["params"]
    P = platform

    # --- run the REAL engine query for the intent; render at the engine's epistemic class ---
    if intent == "character_knowledge":
        cid = _resolve_character(P, params.get("character", ""))
        if not cid:
            return _fail(question, provider, "I couldn't identify that character uniquely.")
        prof = Q.character_profile(P, cid)
        # Step 3: a provider may only SELECT a MIND-owned phrasing style (validated); it never authors text,
        # so facts and epistemic labels are unaffected. model_involved_in_facts stays False.
        style = PH.choose_style("character_knowledge", provider)
        prose = PH.render("character_knowledge", style, prof["name"], prof)
        return A.Answer(question, intent, prose, prof, _provenance(intent, provider, model_routed, phrasing_style=style))

    if intent == "knowledge_timeline":
        cid = _resolve_character(P, params.get("character", ""))
        if not cid:
            return _fail(question, provider, "I couldn't identify that character uniquely.")
        name = P.universe.entity(cid)["display_name"]
        tl = Q.knowledge_timeline(P, cid)
        return _ok(question, intent, A.render_knowledge_timeline(name, tl), tl, provider, model_routed)

    if intent == "who_knows_at_scene":
        scene = params.get("scene", "")
        try:
            P.film.scene(scene)
        except FilmMindError:   # FINAL CLOSURE closing census: 'there is no scene X' is the answer for a MISSING scene
            return _fail(question, provider, "There is no scene %s in this project." % scene)
        # anything else (an unreadable store, for instance) is not absence and must not be answered as absence
        res = Q.who_knows_what(P, scene)
        return _ok(question, intent, A.render_who_knows(scene, res), res, provider, model_routed)

    if intent == "dramatic_irony":
        aud = Q.audience_view(P)
        return _ok(question, intent, A.render_dramatic_irony(aud), aud, provider, model_routed)

    if intent == "object_trace":
        oid = _resolve_object(P, params.get("object", ""))
        if not oid:
            return _fail(question, provider, "I couldn't identify that object uniquely.")
        name = P.universe.entity(oid)["display_name"]
        tr = Q.object_appearances(P, oid)
        return _ok(question, intent, A.render_object_trace(name, tr), tr, provider, model_routed)

    if intent == "unresolved_setups":
        sp = Q.setup_payoff_view(P)
        return _ok(question, intent, A.render_unresolved_setups(sp), sp, provider, model_routed)

    if intent == "scene_impact":
        scene = params.get("scene", "")
        try:
            P.film.scene(scene)
        except FilmMindError:   # FINAL CLOSURE closing census: 'there is no scene X' is the answer for a MISSING scene
            return _fail(question, provider, "There is no scene %s in this project." % scene)
        # anything else (an unreadable store, for instance) is not absence and must not be answered as absence
        # reuse the engine's what-breaks-if-removed via the story-thread consequence count is not scene-based;
        # use the causality engine's own scene-removal impact (read-only, no branch created here).
        breaks = P.film.what_breaks_if_removed("SCENE:" + scene, max_hops=3)["breaks"]
        res = {"consequence_count": len(breaks), "scene": scene}
        return _ok(question, intent, A.render_scene_impact(scene, res), res, provider, model_routed)

    if intent == "briefing":
        b = Q.executive_briefing(P)
        return _ok(question, intent, A.render_briefing(b), b, provider, model_routed)

    if intent == "production_status":
        prod = Q.production_view(P)
        return _ok(question, intent, A.render_production_status(prod), prod, provider, model_routed)

    if intent == "coverage_status":
        cov = Q.coverage_view(P)
        return _ok(question, intent, A.render_coverage_status(cov), cov, provider, model_routed)

    if intent == "self_knowledge":
        me = Q.self_knowledge_view(P)
        return _ok(question, intent, A.render_self_knowledge(me), me, provider, model_routed)

    if intent == "story_threads":
        th = Q.traceable_threads(P)
        return _ok(question, intent, A.render_story_threads(th), th, provider, model_routed)

    if intent == "knowledge_gaps":
        cid = _resolve_character(P, params.get("character", ""))
        if not cid:
            return _fail(question, provider, "I couldn't identify that character uniquely.")
        gaps = EX.knowledge_gaps(P, cid)
        return _ok(question, intent, EX.render_gaps(gaps), gaps, provider, model_routed)

    if intent == "explain_knowledge":
        cid = _resolve_character(P, params.get("character", ""))
        if not cid:
            return _fail(question, provider, "I couldn't identify that character uniquely.")
        prof = Q.character_profile(P, cid)
        # build a character_knowledge answer, then explain it (the evidence chain)
        base = _ok(question, "character_knowledge",
                   A.render_character_knowledge(prof["name"], prof), prof, provider, model_routed)
        return _ok(question, "explain_knowledge", EX.explain(P, base), prof, provider, model_routed)

    return A.not_understood(question, provider.identity)


def _ok(question, intent, prose, structured, provider, model_routed):
    return A.Answer(question, intent, prose, structured, _provenance(intent, provider, model_routed))


def _fail(question, provider, why):
    return A.Answer(question, None, why + " I won't guess.", None,
                    _provenance(None, provider, False), understood=False)
