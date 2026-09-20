"""SOURCE INGESTION — Fountain screenplays into the Universe and the Mind.

The first real source path. Everything it produces is OBSERVATION with a
provenance envelope whose source_id and source_version are the content hash
of the text (§3.2): change one byte and every derived record becomes STALE.

Conservative by design (DO NOT GUESS):
  * scene headings only when a line starts with INT./EXT./INT./EXT./EST./I/E.
    (or is forced with a leading '.'); location and time-of-day are split on
    ' - ' only when present, otherwise time-of-day is UNKNOWN
  * a character cue is an all-caps line between a blank line and a non-blank
    line; extensions such as (V.O.) / (O.S.) / (CONT'D) are stripped and kept
  * dialogue follows a cue until a blank line; lines in (...) are parentheticals
  * transitions are all-caps lines ending in 'TO:'
  * a title page is 'Key: value' lines before the first blank line
  * anything else is ACTION; anything the parser is unsure about is UNPARSED
    and reported, never silently dropped

Ingestion registers scenes in SCREEN order with story time UNKNOWN (a script
gives the order the audience sees, not when things happen), creates LOCATION
and CHARACTER entities once, refuses to resolve ambiguous names silently, and
records every dialogue line with an evidence id of the form
screenplay:<doc>@<version12>#S<scene>:L<line>. Nothing is promoted, nothing is canon.
"""
import hashlib
import unicodedata
import re
import time

from .epistemic import make_provenance
from .universe import UnknownEntity

HEADING_RE = re.compile(r"^(?P<prefix>INT\./EXT\.|INT/EXT\.|INT\.|EXT\.|EST\.|I/E\.)\s*(?P<rest>.+)$", re.I)
TRANSITION_RE = re.compile(r"^[A-Z0-9 .,'\-]+TO:$")
EXTENSION_RE = re.compile(r"\s*\((V\.O\.|O\.S\.|O\.C\.|CONT'D|CONT’D|OFF|ON PHONE|INTO PHONE)\)\s*$", re.I)
CUE_RE = re.compile(r"^[A-Z0-9][A-Z0-9 .'\-]*$")

# -- MU-REALFILM-REPAIR-01 -------------------------------------------------------------------------
# A real screenplay proved the old definition wrong: a character was anything that spoke, so a silent
# protagonist vanished and a signboard joined the cast. Two evidence-typed additions repair that, and
# NEITHER is "all-caps in action = character" — that naive rule was measured to admit 19 phantoms
# (SQUEAK. / ROOOAAAR! / MOON TALENT SHOW. / TITLE CARD: / END. ...) on an 11-scene short.
#
# (a) DISPLAY CONTEXT: text introduced by a display phrase is signage, not speech.
# MU-REALFILM-REPAIR-02 §007: the noun list already treated "sign"/"signs" as equally valid evidence
# but had never applied that same plural to any of its other nouns ("banner" but not "banners", etc.)
# -- an internal inconsistency, not a deliberate choice. Pluralizing the whole list is a consistency
# fix, not new "bag of words" scope: every noun here was already judged sufficient evidence singular.
DISPLAY_INTRO_RE = re.compile(
    r"(?:^|\b)(?:a|the|another|new)?\s*(?:signs?|banners?|posters?|labels?|cards?|title cards?|messages?|"
    r"notes?|plaques?|screens?|monitors?|marquees?|headlines?|inscriptions?|buttons?)\b[^.]*\b"
    r"(?:reads?|reading|says?|shows?|displays?|appears?|changes?|labell?ed|blinks?)\b\s*:?\s*$", re.I)
DISPLAY_LITERAL_RE = re.compile(r"^(?:TITLE CARD|END TITLE|SUPER|SUPERIMPOSE|INSERT|CHYRON|CAPTION)\s*:?\s*$", re.I)
# MU-REALFILM-REPAIR-02 §007/§016: a line ending in a literal colon is a general, structural signal
# that what follows is a quoted/displayed block -- independent of which noun or verb the writer used
# to introduce it ("a final handwritten entry:", "Banners read:", "a sign points toward the door:").
# This is what generalises the fix instead of growing DISPLAY_INTRO_RE's word list forever: every
# colon-led display case found in RF2-F1, the Last Beach run, and this file's own docstring examples
# shares this one structural property, regardless of vocabulary. A transition line ("CUT TO:") also
# ends in a colon, so TRANSITION_RE is checked first wherever this is used, never the reverse.
COLON_LEAD_IN_RE = re.compile(r":\s*$")

# (b) INTRODUCTION FORMS. Both are required: an earlier draft of this repair detected only form A, which
#     would have missed NOVA and PROFESSOR HOO. The discriminator is the DESCRIPTION, never the capitals.
#
# MU-REALFILM-REPAIR-02 §005/§009: a name-word was defined as bare capital letters, which silently
# excluded any honorific written with a period (MRS. VALE) -- not a deliberate choice, just a gap. An
# honorific is a small, closed grammatical class (the same kind of closed set EXTENSION_RE already
# hard-codes for V.O./O.S./CONT'D above), so naming it explicitly is a grammar fix, not a growing bag
# of story-specific words -- unlike DISPLAY_INTRO_RE's nouns, which describe open-ended objects.
HONORIFIC_RE = r"(?:MRS?|MS|MX|DR|PROF|CAPT|LT|SGT|REV|GEN|SEN|REP|GOV|PRES|COL|MAJ|FR|ST)\."
NAME_WORD_RE = r"[A-Z][A-Z'\-]*"
NAME_GROUP_RE = r"(?:%s\s+)?%s(?: %s){0,3}" % (HONORIFIC_RE, NAME_WORD_RE, NAME_WORD_RE)
INTRO_LINE_INITIAL_RE = re.compile(r"^(%s),\s+(?=[a-z0-9])(.{8,})$" % NAME_GROUP_RE)
# MU-REALFILM-REPAIR-03: post-name lookahead is [a-z0-9] as in INTRO_LINE_INITIAL_RE — found while probing
# identity residuals: "The woman, MARA QUINN, 40s, lowers her hood." was missed only because 40s starts with a digit.
INTRO_APPOSITIVE_RE = re.compile(r"^[A-Za-z][^,]{3,60},\s+(%s),\s+(?=[a-z0-9])(.{5,})$" % NAME_GROUP_RE)
# A second appositive shape: the lead-in is separated from the name by a dash rather than a comma
# ("An older man pushes through the crowd -- MAYOR FINCH, immaculate even on sand."). Kept as its own
# pattern rather than folded into INTRO_APPOSITIVE_RE, because letting one shared lead-in class accept
# both "," and a dash made the lead-in greedily swallow the dash itself on real input (verified while
# building this fix) -- two narrow patterns proved more correct than one broad, ambiguous one. This
# does NOT cover the dash-on-both-sides form ("HALE -- a weathered detective -- waits.", no comma at
# all); that shape has no comma to anchor a name against and remains open (RF2-F3 residual).
INTRO_APPOSITIVE_DASH_RE = re.compile(
    r"^[A-Za-z][^,\-\u2014\u2013]{3,60}\s*(?:--|\u2014|\u2013)\s*(%s),\s+(?=[a-z0-9])(.{5,})$" % NAME_GROUP_RE)

# MU-REALFILM-REPAIR-03 §008 — two more line-initial forms, both still anchored on a DESCRIPTION so the
# capitals are never the evidence on their own (the rule REPAIR-01 set and every form since has kept):
#   INTRO_LINE_INITIAL_DASH:  HALE -- a weathered detective -- waits.   /   HALE -- forty and tired.
#   INTRO_LINE_INITIAL_PAREN: HALE (40s) leans on the rail.   /   MRS. VALE (60s, the archivist) looks up.
# Measured exposure, stated rather than hidden: a line-initial ALL-CAPS non-person followed by a dash or
# parenthetical and a description-shaped tail ("THUD -- the door slams shut.", "DRIFT BAY -- a town of four
# hundred -- sleeps.") parses as an introduction. The comma form has had the identical exposure since
# REPAIR-01 ("DRIFT BAY, a town of four hundred, sleeps." matches INTRO_LINE_INITIAL_RE today), so these
# forms add no new false-positive class; the class itself is pinned by a characterisation test.
# MU-REALFILM-REPAIR-03 §010/§011 — explicit alias notation INSIDE an introduction line is positive
# evidence ("MARA QUINN, 40s, aka \"THE QUEEN\", waits." / "ODD JAN, a fisherman known as JANNY, mutters.").
# Only these explicit markers, only an ALL-CAPS alias (the cue convention), only on a line that already
# parsed as an introduction — so every alias is bound to exactly one introduced entity, never inferred.
ALIAS_NOTATION_RE = re.compile(
    r"\b(?:a\.?k\.?a\.?|also known as|known as|called|nicknamed)\s+\"?([A-Z][A-Z'\-]*(?: [A-Z][A-Z'\-]*){0,3})\"?(?=[,.;:)\s]|$)")
INTRO_LINE_INITIAL_DASH_RE = re.compile(
    r"^(%s)\s*(?:--|\u2014|\u2013)\s*(?=[a-z0-9])(.{3,})$" % NAME_GROUP_RE)
INTRO_LINE_INITIAL_PAREN_RE = re.compile(
    r"^(%s)\s*\(([^()]{1,60})\)\s*(?=[a-z])(.{3,})$" % NAME_GROUP_RE)

# Names that are never people even when they carry a description-shaped tail.
NOT_A_PERSON = re.compile(r"^(?:INT|EXT|FADE|CUT|TITLE CARD|END|THE END|SUPER|INSERT)\b", re.I)

# MU-REALFILM-REPAIR-02 §004/§009/§017: a rank/role word is not safe to treat as a first name when
# deciding whether a short cue abbreviates a longer introduction (see _short_name_aliases below).
# "CAPTAIN COMMANDER" is the only introduced name starting with CAPTAIN in a given screenplay does
# NOT mean a bare "CAPTAIN" cue elsewhere is the same person -- it is exactly as likely to be a
# distinct, separately titled role (a ship's captain, say) that the writer never happened to give a
# prose introduction to. Closed, bounded class, same shape as HONORIFIC_RE above -- not a name list.
ROLE_TITLE_WORDS = frozenset("""
    CAPTAIN COLONEL MAJOR GENERAL SERGEANT LIEUTENANT OFFICER DETECTIVE AGENT CHIEF COACH JUDGE
    DOCTOR PROFESSOR PRESIDENT SENATOR GOVERNOR MAYOR KING QUEEN PRINCE PRINCESS FATHER SISTER
    BROTHER NURSE COMMANDER
""".split())   # COMMANDER added by REPAIR-03 §010: a rank, surfaced as a last word


def _display_context(lines, idx):
    """True when the nearest preceding non-blank line introduces DISPLAY TEXT rather than speech.

    Two independent signals, either sufficient alone (MU-REALFILM-REPAIR-02 §007):
      (a) VOCABULARY -- DISPLAY_INTRO_RE / DISPLAY_LITERAL_RE, kept for phrasing with no trailing
          colon ("a sign reads WELCOME").
      (b) STRUCTURE -- the line ends with a colon (COLON_LEAD_IN_RE). General on purpose: it does
          not depend on which noun or verb the writer chose. Excludes TRANSITION_RE lines ("CUT
          TO:") explicitly, since those also end in a colon but introduce a scene break, not text.
    """
    j = idx - 1
    while j >= 0 and not lines[j].strip():
        j -= 1
    if j < 0:
        return False
    prev = lines[j].strip()
    if DISPLAY_LITERAL_RE.match(prev) or DISPLAY_INTRO_RE.search(prev):
        return True
    if COLON_LEAD_IN_RE.search(prev) and not TRANSITION_RE.match(prev):
        return True
    return False


def _introductions(text_lines):
    """Character introductions found in ACTION text, with the form that evidenced each one."""
    found = []
    for n, raw in text_lines:
        line = raw.strip()
        if not line or NOT_A_PERSON.match(line):
            continue
        m = INTRO_LINE_INITIAL_RE.match(line)
        if m and not NOT_A_PERSON.match(m.group(1)):
            found.append({"name": m.group(1).strip(), "form": "INTRO_LINE_INITIAL",
                          "line": n, "description": m.group(2).strip()[:80]})
            continue
        m = INTRO_APPOSITIVE_RE.match(line)
        if m and not NOT_A_PERSON.match(m.group(1)):
            found.append({"name": m.group(1).strip(), "form": "INTRO_APPOSITIVE",
                          "line": n, "description": m.group(2).strip()[:80]})
            continue
        m = INTRO_APPOSITIVE_DASH_RE.match(line)
        if m and not NOT_A_PERSON.match(m.group(1)):
            found.append({"name": m.group(1).strip(), "form": "INTRO_APPOSITIVE_DASH",
                          "line": n, "description": m.group(2).strip()[:80]})
            continue
        m = INTRO_LINE_INITIAL_DASH_RE.match(line)
        if m and not NOT_A_PERSON.match(m.group(1)):
            found.append({"name": m.group(1).strip(), "form": "INTRO_LINE_INITIAL_DASH",
                          "line": n, "description": m.group(2).strip()[:80]})
            continue
        m = INTRO_LINE_INITIAL_PAREN_RE.match(line)
        if m and not NOT_A_PERSON.match(m.group(1)):
            found.append({"name": m.group(1).strip(), "form": "INTRO_LINE_INITIAL_PAREN",
                          "line": n, "description": (m.group(2) + " " + m.group(3)).strip()[:80]})
    for intro in found:
        raw = next(t for n, t in text_lines if n == intro["line"]).strip()
        intro["aliases"] = [a.strip() for a in ALIAS_NOTATION_RE.findall(raw)
                            if a.strip() != intro["name"] and not NOT_A_PERSON.match(a)]
    return found


def _short_name_aliases(introductions):
    """MU-REALFILM-REPAIR-02 §004/§009: map a bare first-word cue (MARA) to the one introduced full
    name it can safely be said to abbreviate (MARA QUINN), for names introduced in THIS screenplay.

    Deliberately conservative, per §004 ("do not implement 'first name matches => merge' as a global
    rule") and the adversarial control this repair was tested against (MARY CHEN / MARY OSEI, a bare
    MARY must stay unresolved, not guess): a short token only maps to a full name when
      (a) it is the first word of EXACTLY ONE introduced full name in this screenplay -- two people
          sharing a first word leave that word out of the map entirely, both stay fully distinct; and
      (b) that first word is not a role/rank/title (ROLE_TITLE_WORDS) -- CAPTAIN COMMANDER being the
          only introduced "CAPTAIN ..." name does not license treating a bare CAPTAIN cue elsewhere
          as the same person; a title is not a first name.
    Where evidence is insufficient the short form is left out of the map on purpose, so it resolves
    exactly as before this repair: its own distinct entity, per Universe.resolve_name's own "never
    picks silently" rule -- this function narrows a known-safe subset, it doesn't replace that rule.
    """
    owners = {}   # token -> set of introduced full names that could be meant by it
    for intro in introductions:
        full = intro["name"]
        words = full.split(" ")
        if len(words) >= 2:
            # MU-REALFILM-REPAIR-03 §010: first word AND last word are candidates. Uniqueness is checked over
            # the union, which is STRICTER than REPAIR-02: "QUINN MARA" introduced elsewhere now blocks a bare
            # MARA from resolving to "MARA QUINN" (found while probing: REPAIR-02 checked first words only).
            # Last-word resolution is what lets "DETECTIVE HALE, 40s..." be addressed as HALE — the first
            # word is a title and correctly excluded, the surname is not.
            for token in {words[0], words[-1]}:
                owners.setdefault(token, set()).add(full)
        # §011 explicit notation: an alias written into the introduction itself, bound to that entity.
        for alias in intro.get("aliases", ()):
            owners.setdefault(alias, set()).add(full)
    return {token: next(iter(fulls)) for token, fulls in owners.items()
            if len(fulls) == 1 and token not in ROLE_TITLE_WORDS and token != next(iter(fulls))}


TITLE_KEYS = ("title", "credit", "author", "authors", "source", "draft date", "date", "contact", "notes", "copyright")


def _slug(name):
    base = name.rsplit("/", 1)[-1]
    base = re.sub(r"\.(fountain|txt|md)$", "", base, flags=re.I)
    slug = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")
    return slug or "screenplay"


def source_of(text, name="screenplay.fountain"):
    """Document IDENTITY is the declared name (stable across drafts); VERSION is the
    content hash (MU-D17: identity must not be the hash, or a new draft looks like an
    unrelated source and staleness cannot link them)."""
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {"source_id": "screenplay:" + _slug(name), "source_version": h, "kind": "FOUNTAIN", "name": name,
            "bytes": len(text.encode("utf-8")), "sha256": h, "version12": h[:12]}


NOTE_RE = re.compile(r"\[\[(.*?)\]\]", re.S)
BONEYARD_RE = re.compile(r"/\*(.*?)\*/", re.S)
PAGE_BREAK_RE = re.compile(r"^={3,}$")


def _strip_non_story(text):
    """Boneyard (/* */) and notes ([[ ]]) are not story. They are removed from the
    parse stream and returned as records with their line numbers, never as ACTION."""
    notes, boneyard = [], []

    def _cut(pattern, bucket, kind):
        def repl(m):
            line = text_holder[0].count("\n", 0, m.start()) + 1
            bucket.append({"kind": kind, "text": m.group(1).strip(), "line": line})
            return "\n" * m.group(0).count("\n")     # keep line numbering stable
        text_holder[0] = pattern.sub(repl, text_holder[0])

    text_holder = [text]
    _cut(BONEYARD_RE, boneyard, "BONEYARD")
    _cut(NOTE_RE, notes, "NOTE")
    return text_holder[0], notes, boneyard


def parse_fountain(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text, notes, boneyard = _strip_non_story(text)
    lines = text.split("\n")
    out = {"title_page": {}, "scenes": [], "transitions": [], "unparsed": [], "characters": {}, "line_count": len(lines),
           "display_text": [], "introductions": [],
           "notes": notes, "boneyard": boneyard, "structure": [], "page_breaks": []}
    i = 0
    # title page: Key: value lines until the first blank line
    if lines and ":" in lines[0] and lines[0].split(":", 1)[0].strip().lower() in TITLE_KEYS:
        while i < len(lines) and lines[i].strip():
            if ":" in lines[i]:
                k, v = lines[i].split(":", 1)
                out["title_page"][k.strip().lower()] = v.strip()
            else:
                out["unparsed"].append({"line": i + 1, "text": lines[i], "reason": "title page line without key"})
            i += 1
    scene = None
    line_no = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        prev_blank = i == 0 or not lines[i - 1].strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if not s:
            i += 1
            continue
        # Unicode traps: control/format characters (RTL override, zero-width, BOM...) can disguise a
        # heading, a cue or a name. Such a line never becomes structure, a speaker or a spoken claim.
        if any(unicodedata.category(ch) in ("Cc", "Cf") for ch in s):
            out["unparsed"].append({"line": i + 1, "text": raw, "reason": "control/format characters in line; not guessed"})
            i += 1
            continue
        forced = s.startswith(".") and not s.startswith("..")
        m = HEADING_RE.match(s[1:].strip() if forced else s)
        if m or forced:
            rest = (m.group("rest") if m else s[1:]).strip()
            prefix = (m.group("prefix").upper() if m else "FORCED")
            loc, tod = rest, None
            if " - " in rest:
                loc, tod = rest.rsplit(" - ", 1)
                loc, tod = loc.strip(), tod.strip()
            scene = {"index": len(out["scenes"]) + 1, "heading": s, "int_ext": prefix.rstrip("."), "location": loc,
                     "time_of_day": tod, "elements": [], "characters": [], "source_line": i + 1}
            out["scenes"].append(scene)
            line_no = 0
            i += 1
            continue
        if s.startswith("#"):                       # section (structure, not story)
            out["structure"].append({"kind": "SECTION", "depth": len(s) - len(s.lstrip("#")), "text": s.lstrip("#").strip(), "line": i + 1,
                                     "after_scene": scene["index"] if scene else 0})
            i += 1
            continue
        if s.startswith("=") and not PAGE_BREAK_RE.match(s):   # synopsis (structure, not story)
            out["structure"].append({"kind": "SYNOPSIS", "text": s[1:].strip(), "line": i + 1, "after_scene": scene["index"] if scene else 0})
            i += 1
            continue
        if PAGE_BREAK_RE.match(s):
            out["page_breaks"].append(i + 1)
            i += 1
            continue
        if scene is None:
            out["unparsed"].append({"line": i + 1, "text": raw, "reason": "text before the first scene heading"})
            i += 1
            continue
        if s.startswith(">") and s.endswith("<") and len(s) > 2:      # centered text: recorded, not story action
            scene["elements"].append({"kind": "CENTERED", "text": s[1:-1].strip(), "line": i + 1})
            i += 1
            continue
        if s.startswith("!"):                                          # forced action
            line_no += 1
            scene["elements"].append({"kind": "ACTION", "text": s[1:].strip(), "line": i + 1, "n": line_no, "forced": True})
            i += 1
            continue
        if TRANSITION_RE.match(s):
            out["transitions"].append({"after_scene": scene["index"], "text": s, "line": i + 1})
            i += 1
            continue
        ext = None
        cue = s
        dual = cue.endswith("^")                    # dual-dialogue marker is not part of the name
        if dual:
            cue = cue[:-1].strip()
        em = EXTENSION_RE.search(cue)
        if em:
            ext = em.group(1).upper()
            cue = cue[:em.start()].strip()
        if prev_blank and nxt and CUE_RE.match(cue) and not cue.endswith(":") and len(cue) <= 40 and any(ch.isalpha() for ch in cue):
            if _display_context(lines, i):
                # §6/§7: signage, banners and title cards are written exactly like a cue. They are recorded
                # as DISPLAY_TEXT and remain VISIBLE (§11) — never silently dropped, never a speaker.
                blk, j = [], i
                while j < len(lines) and lines[j].strip():
                    blk.append(lines[j].strip())
                    j += 1
                scene["elements"].append({"kind": "DISPLAY_TEXT", "text": "\n".join(blk), "line": i + 1})
                out["display_text"].append({"line": i + 1, "text": "\n".join(blk),
                                            "reason": "introduced by display context; not a character cue"})
                i = j
                continue
            # character cue + dialogue block
            name = cue.strip()
            j = i + 1
            block = []
            while j < len(lines) and lines[j].strip():
                t = lines[j].strip()
                if t.upper() in ("(MORE)", "(CONT'D)", "(CONT’D)"):        # page-break continuation artifacts, not speech
                    block.append({"kind": "CONTINUATION", "text": t, "line": j + 1})
                    j += 1
                    continue
                line_no += 1
                if t.startswith("(") and t.endswith(")"):
                    block.append({"kind": "PARENTHETICAL", "text": t, "line": j + 1, "n": line_no})
                elif t.startswith("~"):
                    block.append({"kind": "LYRIC", "text": t[1:].strip(), "line": j + 1, "n": line_no})
                else:
                    block.append({"kind": "DIALOGUE", "text": t, "line": j + 1, "n": line_no})
                j += 1
            scene["elements"].append({"kind": "CUE", "character": name, "extension": ext, "dual": dual, "line": i + 1, "block": block})
            if name not in scene["characters"]:
                scene["characters"].append(name)
            out["characters"].setdefault(name, []).append(scene["index"])
            i = j
            continue
        if prev_blank and nxt and cue == cue.upper() and any(ch.isalpha() and ord(ch) > 127 for ch in cue) and len(cue) <= 40:
            out["unparsed"].append({"line": i + 1, "text": raw, "reason": "cue-like line with non-ASCII letters (homoglyph?); not guessed"})
            i += 1
            continue
        if CUE_RE.match(cue) and len(cue) <= 40 and any(ch.isalpha() for ch in cue) and not nxt:
            if _display_context(lines, i):
                # MIND-NEXT-02 census item 4 (REPAIR-02's single-line RESIDUAL, repaired under §010): a one-line ALL-CAPS
                # block whose preceding line introduces display text is display text, not "not guessed" — the parser
                # already held the evidence; only the multi-line shape had been checking it. Same record shape as the
                # multi-line case; nothing else about this branch changes.
                out["display_text"].append({"line": i + 1, "text": raw})
                scene["elements"].append({"kind": "DISPLAY_TEXT", "text": raw, "line": i + 1})
                i += 1
                continue
            out["unparsed"].append({"line": i + 1, "text": raw, "reason": "all-caps line with no dialogue after it: cue or shouted action? not guessed"})
            i += 1
            continue
        line_no += 1
        scene["elements"].append({"kind": "ACTION", "text": s, "line": i + 1, "n": line_no})
        i += 1
    # §5: character introductions, scanned over ACTION text only (never dialogue, never headings).
    # A silent character is established here — this is what returns Captain Commander to the cast.
    for sc_ in out["scenes"]:
        action_lines = [(e.get("line"), e.get("text", "")) for e in sc_["elements"] if e.get("kind") == "ACTION"]
        for intro in _introductions(action_lines):
            intro["scene"] = sc_["index"]
            out["introductions"].append(intro)
            if intro["name"] not in sc_["characters"]:
                sc_["characters"].append(intro["name"])

    _demote_evidenceless_allcaps_blocks(out)
    return out


def _demote_evidenceless_allcaps_blocks(out):
    """MU-REALFILM-REPAIR-03 §006 (RF2-F2): a bare multi-line ALL-CAPS block with no introducing line
    ("THUD THUD" / "THUD.") takes the exact cue+dialogue shape, so cue detection — which is purely
    structural and must stay that way — cannot tell it from "MARA" / "NO.". Measured on the §006 probe:
    line shape alone separates nothing; what separates every phantom from every legitimate speaker is
    EVIDENCE, and the parser already has it by the end of the document. A cue block is demoted when
    ALL THREE hold:
      (1) every line after the cue is itself cue-shaped (CUE_RE) — real dialogue is overwhelmingly
          mixed case; an all-cue-shaped block is the anomalous shape;
      (2) the speaker is never introduced in action text anywhere in the document (directly, or via
          the same conservative alias rule identity resolution already uses — nothing looser);
      (3) the speaker never speaks a non-cue-shaped line anywhere in the document.
    Whole-document evidence first, then demotion, so screen order cannot change the outcome (§012).

    Demotion goes to the EXISTING `unparsed` class with the existing reason style (§007: no new
    epistemic class): visible, never silently dropped, never a speaker. This deliberately prefers
    UNPARSED over a confident false character, and it has exactly one identified cost, stated here
    and pinned as an accepted limitation in tests: a real speaker who is never introduced and whose
    every line in the whole screenplay is a cue-shaped all-caps shout ("GUARD" / "HALT.") is recorded
    as unparsed with this reason rather than as a character. That is the failure mode §007 asks for.
    """
    def _cue_shaped(text):
        # The parser's own definition of cue-shaped (see the cue path above): CUE_RE and at least one
        # letter. A line with no letters ("1.", "2026") is not an all-caps line in any meaningful sense
        # and is no evidence of a sound effect or visual text — it must not trigger demotion.
        # Boundary found by the inherited fixtures (ALEX / "A."), not derived a priori, and recorded as
        # such: a lone letter is not an all-caps WORD either — it is typographically ambiguous (initial,
        # list marker, placeholder). Every phantom this rule targets and every realistic terse shout
        # ("NO.", "HALT.", "THUD.") carries a word of two or more letters; requiring one excludes only
        # the degenerate case and weakens nothing on real material.
        return bool(CUE_RE.match(text)) and re.search(r"[A-Z]{2,}", text) is not None

    intro_names = {i["name"] for i in out["introductions"]}
    alias_of = _short_name_aliases(out["introductions"])
    speakers_with_mixed_speech = set()
    for sc in out["scenes"]:
        for el in sc["elements"]:
            if el["kind"] == "CUE" and any(b["kind"] == "DIALOGUE" and not _cue_shaped(b["text"]) for b in el["block"]):
                speakers_with_mixed_speech.add(el["character"])
    for sc in out["scenes"]:
        kept = []
        for el in sc["elements"]:
            if el["kind"] != "CUE":
                kept.append(el)
                continue
            name = el["character"]
            dlg = [b for b in el["block"] if b["kind"] == "DIALOGUE"]
            all_cue_shaped = bool(dlg) and all(_cue_shaped(b["text"]) for b in dlg)
            has_intro = name in intro_names or alias_of.get(name, name) in intro_names
            if all_cue_shaped and not has_intro and name not in speakers_with_mixed_speech:
                lines = [name] + [b["text"] for b in el["block"] if b["kind"] in ("DIALOGUE", "PARENTHETICAL")]
                out["unparsed"].append({"line": el["line"], "text": "\n".join(lines),
                                        "reason": "all-caps block with only all-caps lines after it and no other evidence of this "
                                                  "speaker anywhere: sound effect / visual text or shouted cue? not guessed"})
                continue
            kept.append(el)
        sc["elements"] = kept
        still_speaking = {e["character"] for e in kept if e["kind"] == "CUE"}
        sc["characters"] = [n for n in sc["characters"] if n in still_speaking or n in intro_names]
    surviving = {e["character"] for sc in out["scenes"] for e in sc["elements"] if e["kind"] == "CUE"}
    for name in list(out["characters"]):
        if name not in surviving:
            del out["characters"][name]


class IngestError(Exception):
    pass


class FountainIngestor:
    """Populates Universe/Film/Character stores from a parsed screenplay."""

    DRAFTS_FILE = "drafts.json"

    def __init__(self, universe, film, character, audit, meta=None, evidence_registry=None):
        self.evidence_registry = evidence_registry
        self.universe = universe
        self.film = film
        self.character = character
        self.audit = audit
        self.meta = meta   # MetaMind (MM1) — when supplied, a new draft advances the source version there

    def _prov(self, src, derivation):
        return make_provenance(src["source_id"], "SCREENPLAY", self.universe.universe_id, src["source_version"],
                               derivation, source_family=src["source_id"])

    def ingested_sources(self):
        """Which screenplay versions already have scenes in this universe."""
        seen = {}
        for sc in self.film._load("scenes").values():
            pv = sc.get("provenance") or {}
            if pv.get("source_type") == "SCREENPLAY":
                seen.setdefault((pv.get("source_id"), pv.get("source_version")), []).append(sc["scene_ref"])
        return seen

    def _drafts(self):
        return self.film.store.read_json(self.DRAFTS_FILE, {})

    def draft_history(self, source_id):
        return dict(self._drafts().get(source_id, {"current_version": None, "history": []}))

    @staticmethod
    def scene_dialogue_signature(sc):
        """Ordered (speaker, dialogue-texts) for a parsed scene, tolerant of BOTH parser shapes.

        Fountain parses to {"elements": [{"kind": "CUE", "character", "block": [{"kind": "DIALOGUE", "text"}]}]};
        Final Draft parses to {"lines": [{"character", "text"}]}. The draft diff is the same question in both
        cases — "did the spoken content of this scene change?" — so it reads through one shape-tolerant helper
        rather than being duplicated per format (which is what previously kept FDX from having supersession)."""
        if "elements" in sc:
            return [(e["character"], tuple(b["text"] for b in e["block"] if b["kind"] == "DIALOGUE"))
                    for e in sc["elements"] if e["kind"] == "CUE"]
        out = []
        for line in sc.get("lines", ()):
            if out and out[-1][0] == line["character"]:
                out[-1] = (out[-1][0], out[-1][1] + (line["text"],))
            else:
                out.append((line["character"], (line["text"],)))
        return out

    @staticmethod
    def draft_diff(old_parsed, new_parsed):
        """Conservative scene diff between two parsed drafts: scenes matched by exact
        heading text in order; unmatched are ADDED/REMOVED; matched with different
        dialogue text are CHANGED. No semantic guess about *why*. Works for either parser shape."""
        sig = FountainIngestor.scene_dialogue_signature
        old_by, new_by = {}, {}
        for i, sc in enumerate(old_parsed["scenes"], start=1):
            old_by.setdefault(sc["heading"], []).append(dict(sc, index=sc.get("index", i)))
        for i, sc in enumerate(new_parsed["scenes"], start=1):
            new_by.setdefault(sc["heading"], []).append(dict(sc, index=sc.get("index", i)))
        added, removed, changed, unchanged = [], [], [], []
        for heading in set(old_by) | set(new_by):
            o, n = old_by.get(heading, []), new_by.get(heading, [])
            for a, b in zip(o, n):
                (changed if sig(a) != sig(b) else unchanged).append({"heading": heading, "old_index": a["index"], "new_index": b["index"]})
            removed += [{"heading": heading, "old_index": a["index"]} for a in o[len(n):]]
            added += [{"heading": heading, "new_index": b["index"]} for b in n[len(o):]]
        return {"added": sorted(added, key=lambda x: x["new_index"]), "removed": sorted(removed, key=lambda x: x["old_index"]),
                "changed": sorted(changed, key=lambda x: x["new_index"]), "unchanged": len(unchanged), "truth": "OBSERVATION"}

    MAX_SOURCE_BYTES = 16 * 1024 * 1024   # hostile "extreme length": refused with a reason, never truncated or partially ingested

    def ingest(self, text, name="screenplay.fountain", scene_prefix="S"):
        if not isinstance(text, str):
            raise IngestError("screenplay text must be a str (got %s); nothing ingested" % type(text).__name__)
        if len(text.encode("utf-8")) > self.MAX_SOURCE_BYTES:
            self.audit.append({"event": "INGEST_REFUSED", "universe_id": self.universe.universe_id, "source": name,
                               "reason": "oversized input (> %d bytes); refused, not truncated" % self.MAX_SOURCE_BYTES})
            raise IngestError("oversized screenplay (> %d bytes): refused, not truncated" % self.MAX_SOURCE_BYTES)
        src = source_of(text, name)
        seen = self.ingested_sources()
        if (src["source_id"], src["source_version"]) in seen:
            return {"source": src, "already_ingested": True, "scenes": 0, "lines": 0, "truth": "OBSERVATION",
                    "existing_scenes": sorted(seen[(src["source_id"], src["source_version"])]), "promoted": []}
        other_docs = sorted({k[0] for k in seen if k[0] != src["source_id"]})
        if other_docs:
            self.audit.append({"event": "INGEST_REFUSED", "universe_id": self.universe.universe_id, "source": src["source_id"],
                               "reason": "a different screenplay document is already ingested; multi-document universes are not built"})
            raise IngestError("a different screenplay document is already ingested (%s); multi-document universes are "
                              "NOT BUILT — recorded as debt, not guessed" % other_docs)
        parsed = parse_fountain(text)
        if self.evidence_registry is not None:
            # the versioned document is the registered evidence source for every per-line id
            self.evidence_registry.register_source("%s@%s" % (src["source_id"], src["version12"]), "SCREENPLAY",
                                                   src["source_version"], "ingest:%s" % name,
                                                   description="draft of %s" % src["source_id"], sha256=src["sha256"])
            if not any(x["source_id"] == "ingest:" for x in self.evidence_registry.sources()["sources"]):
                self.evidence_registry.register_source("ingest:", "OTHER", "1", "mind_universe.ingest",
                                                       description="ingestion events (draft supersession)", family_prefix=True)
        supersession = None
        same_doc = [k for k in seen if k[0] == src["source_id"]]
        if same_doc:
            # DRAFT SUPERSESSION: same document, new version. Old scenes are retired (kept, marked STALE),
            # the source version is advanced in the Meta-Mind when available, and a conservative diff is reported.
            prev_version = same_doc[-1][1]
            drafts = self._drafts()
            hist = drafts.get(src["source_id"], {"current_version": prev_version, "history": [], "texts": {}})
            old_text = hist.get("texts", {}).get(prev_version)
            diff = self.draft_diff(parse_fountain(old_text), parsed) if old_text is not None else {"truth": "UNKNOWN", "note": "previous draft text not retained"}
            ev = "ingest:%s->%s" % (prev_version[:12], src["version12"])
            retired = self.film.retire_scenes(src["source_id"], prev_version, src["source_version"], ev)
            advanced = None
            if self.meta is not None:
                advanced = self.meta.advance_source(src["source_id"], src["source_version"], ev)
            supersession = {"from_version": prev_version, "to_version": src["source_version"], "retired_scenes": retired["retired"],
                            "diff": diff, "staleness_recorded": advanced is not None,
                            "note": None if advanced is not None else "no MetaMind supplied: call advance_source(%s, %s) so derived records from the old draft read STALE" % (src["source_id"], src["version12"])}
            hist["history"].append({"from": prev_version, "to": src["source_version"], "evidence": ev, "at": time.time()})
            hist["current_version"] = src["source_version"]
            hist.setdefault("texts", {})[src["source_version"]] = text
            drafts[src["source_id"]] = hist
            self.film.store.write_json(self.DRAFTS_FILE, drafts)
        else:
            drafts = self._drafts()
            drafts[src["source_id"]] = {"current_version": src["source_version"], "history": [], "texts": {src["source_version"]: text}}
            self.film.store.write_json(self.DRAFTS_FILE, drafts)
        report = {"source": src, "scenes": 0, "characters_created": [], "characters_resolved": [],
                  "ambiguous_names": [], "locations_created": [], "lines": 0, "unparsed": parsed["unparsed"],
                  "transitions": len(parsed["transitions"]), "title_page": parsed["title_page"],
                  "story_time": "UNKNOWN for every scene (a script gives screen order, not story time)",
                  "supersession": supersession, "truth": "OBSERVATION", "promoted": [],
                  "name_aliases_applied": [],
                  # MIND-NEXT-01 slice 3: signage classified at parse time is an observation too; report it
                  "display_text": [{"line": d["line"], "text": d["text"]} for d in parsed.get("display_text", [])]}
        # MU-REALFILM-REPAIR-02 §004: computed once, over every scene's introductions, BEFORE any
        # entity is created -- so it applies identically whether the short cue or the full
        # introduction happens to appear first in screen order (both reduce to the same canonical
        # name below, so entity creation order can't change which one "wins").
        alias_of = _short_name_aliases(parsed["introductions"])
        intros_by_name = {}
        for intro in parsed["introductions"]:
            intros_by_name.setdefault(intro["name"], []).append(intro)

        def _cast_evidence(sc_, ref_, name_, canonical_):
            """MIND-NEXT-01 slice 1: the derivation names every kind of evidence that made this name a
            character in this scene, and never names evidence that does not exist. Before this, every
            entity — including a silent, introduced-only one — was persisted as 'character cue in S1'.
            Returns (derivation string, structured evidence dict)."""
            cue_lines = [e["line"] for e in sc_["elements"] if e["kind"] == "CUE" and e["character"] == name_]
            intros_here = [i for i in intros_by_name.get(canonical_, []) if i["scene"] == sc_["index"]]
            intros_any = intros_by_name.get(canonical_, [])
            parts, ev = [], {"cue_lines": cue_lines, "introductions": [], "alias": None}
            if cue_lines:
                who = (" '%s'" % name_) if name_ != canonical_ else ""
                parts.append("character cue%s in %s at line %s" % (who, ref_, ", ".join(str(l) for l in cue_lines)))
            for i in intros_here or intros_any[:1]:
                parts.append("introduced in S%d at line %d (%s, description: '%s')" % (i["scene"], i["line"], i["form"], i["description"]))
                ev["introductions"].append({"scene": i["scene"], "line": i["line"], "form": i["form"], "description": i["description"]})
            if name_ != canonical_:
                kind = "NAME_VARIANT" if name_ in canonical_.split(" ") else "NICKNAME"
                src_intro = intros_any[0] if intros_any else None
                via = ("the introduction in S%d at line %d (%s)" % (src_intro["scene"], src_intro["line"], src_intro["form"])) if src_intro else "an introduction"
                clause = "'%s' resolved to '%s' as %s of %s" % (name_, canonical_, kind, via)
                parts.append(clause)
                ev["alias"] = {"alias": name_, "kind": kind, "via_scene": src_intro["scene"] if src_intro else None,
                               "via_line": src_intro["line"] if src_intro else None, "clause": clause}
            if not parts:   # cannot happen for a name in sc["characters"]; say so rather than invent
                parts.append("listed as a character in %s with no cue or introduction recorded" % ref_)
            return "; ".join(parts), ev

        ent_by_name = {}
        loc_by_name = {}
        for sc in parsed["scenes"]:
            ref = "%s%d" % (scene_prefix, sc["index"])
            # locations
            loc_id = None
            if sc["location"]:
                key = sc["location"].upper()
                if key in loc_by_name:
                    loc_id = loc_by_name[key]
                else:
                    r = self.universe.resolve_name(sc["location"])
                    if r["resolution"] == "UNIQUE":
                        loc_id = r["candidates"][0]
                    elif r["resolution"] == "AMBIGUOUS":
                        report["ambiguous_names"].append({"name": sc["location"], "candidates": r["candidates"], "scene": ref})
                    else:
                        loc_id = self.universe.create_entity("LOCATION", sc["location"], self._prov(src, "scene heading %s" % ref))["entity_id"]
                        report["locations_created"].append(sc["location"])
                    loc_by_name[key] = loc_id
            # characters
            char_ids = []
            for name in sc["characters"]:
                # MU-REALFILM-REPAIR-02 §004: resolve under the CANONICAL name for this name's
                # cluster (itself, unless alias_of says a fuller introduced name owns it), so "MARA"
                # and "MARA QUINN" create/resolve to one entity regardless of which is seen first.
                canonical = alias_of.get(name, name)
                if canonical in ent_by_name:
                    cid = ent_by_name[canonical]
                else:
                    r = self.universe.resolve_name(canonical)
                    if r["resolution"] == "UNIQUE" and self.universe.entity(r["candidates"][0])["kind"] == "CHARACTER":
                        cid = r["candidates"][0]
                        report["characters_resolved"].append(canonical)
                    elif r["resolution"] == "AMBIGUOUS":
                        report["ambiguous_names"].append({"name": canonical, "candidates": r["candidates"], "scene": ref})
                        cid = None
                    else:
                        derivation, _ = _cast_evidence(sc, ref, name, canonical)
                        cid = self.universe.create_entity(
                            "CHARACTER", canonical, self._prov(src, derivation))["entity_id"]
                        report["characters_created"].append(canonical)
                    ent_by_name[canonical] = cid
                if name != canonical:
                    ent_by_name[name] = cid
                    if cid and not any(a["short"] == name and a["full"] == canonical for a in report["name_aliases_applied"]):
                        derivation, ev = _cast_evidence(sc, ref, name, canonical)
                        kind = ev["alias"]["kind"]
                        if name not in self.universe.entity(cid)["aliases"]:
                            # one path for every alias, so alias_kinds always records WHY it resolves,
                            # and (MIND-NEXT-01) alias_evidence records THROUGH WHAT it resolves
                            self.universe.add_alias(cid, name, kind=kind, evidence=ev["alias"]["clause"])
                        report["name_aliases_applied"].append({"short": name, "full": canonical, "scene": ref,
                                                               "kind": kind, "evidence": ev["alias"]["clause"]})
                if cid:
                    char_ids.append(cid)
            scene_rec = self.film.register_scene(ref, sc["index"], None, self._prov(src, "scene %d heading line %d" % (sc["index"], sc["source_line"])),
                                                 characters=char_ids, heading=sc["heading"])
            report["scenes"] += 1
            report.setdefault("scene_locations", {})[ref] = loc_id   # the film graph has no LOCATION node kind; recorded, not invented
            # dialogue lines
            for el in sc["elements"]:
                if el["kind"] != "CUE" or not ent_by_name.get(el["character"]):
                    continue
                for b in el["block"]:
                    if b["kind"] != "DIALOGUE":
                        continue
                    ev = "%s@%s#%s:L%d" % (src["source_id"], src["version12"], ref, b["n"])   # bound to the draft version
                    self.character.record_line(ent_by_name[el["character"]], ref, b["text"], ev,
                                               self._prov(src, "dialogue line %d" % b["line"]))
                    report["lines"] += 1
        self.audit.append({"event": "SOURCE_INGESTED", "universe_id": self.universe.universe_id, "source": src["source_id"],
                           "version": src["source_version"], "scenes": report["scenes"], "lines": report["lines"],
                           "unparsed": len(report["unparsed"]), "ambiguous": len(report["ambiguous_names"])})
        return report
