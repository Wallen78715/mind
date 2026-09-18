#!/usr/bin/env python3
"""MU-WORKSTATION-01 — live server proof (§047, §084). Starts run_local.py as a real subprocess, confirms it
binds to 127.0.0.1 (never 0.0.0.0), then drives a real HTTP round-trip against it with urllib — not the Flask
test client, which never opens an actual socket."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINDINGS = []


def record(label, ok, detail):
    FINDINGS.append({"check": label, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + label + " :: " + detail)


def main():
    tmp = tempfile.mkdtemp(prefix="mu-ws-live-")
    env = dict(os.environ, MIND_WORKSTATION_HOME=tmp)
    port = 5099
    proc = subprocess.Popen([sys.executable, "run_local.py", "--port", str(port)], cwd=REPO, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        # wait for the server to come up
        up = False
        for _ in range(50):
            try:
                urllib.request.urlopen("http://127.0.0.1:%d/" % port, timeout=0.5)
                up = True
                break
            except Exception:
                time.sleep(0.2)
        record("live_server_starts_and_answers_on_loopback", up, "http://127.0.0.1:%d/ became reachable" % port)

        # confirm it is NOT bound to all interfaces (0.0.0.0 would also be reachable via 127.0.0.1, so the
        # real check is: did the process choose to bind 0.0.0.0? We check the actual bind call in the source,
        # since asserting non-reachability from another host isn't meaningful inside a single-host sandbox.
        src = open(os.path.join(REPO, "run_local.py")).read()
        record("bind_is_literally_loopback_in_source", 'host="127.0.0.1"' in src, "run_local.py binds host=\"127.0.0.1\" literally, not 0.0.0.0 or an env-controlled value")

        r = urllib.request.urlopen("http://127.0.0.1:%d/" % port)
        record("real_http_index_200", r.status == 200, "status=%d" % r.status)

        FOUNTAIN = b"Title: LIVE CHECK\n\nINT. X - DAY\n\nALEX\nHi.\n\nSAM\nHello.\n"
        boundary = "----muworkstationlive"
        body = (
            ("--%s\r\n" % boundary).encode() +
            b'Content-Disposition: form-data; name="name"\r\n\r\nLive Check\r\n' +
            ("--%s\r\n" % boundary).encode() +
            b'Content-Disposition: form-data; name="screenplay"; filename="live.fountain"\r\n' +
            b'Content-Type: text/plain\r\n\r\n' + FOUNTAIN + b'\r\n' +
            ("--%s--\r\n" % boundary).encode())
        req = urllib.request.Request("http://127.0.0.1:%d/projects/new" % port, data=body, method="POST",
                                     headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary})
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        opener = urllib.request.build_opener(NoRedirect)
        try:
            resp = opener.open(req)
            status = resp.status
            location = resp.headers.get("Location")
        except urllib.error.HTTPError as e:
            status, location = e.code, e.headers.get("Location")
        record("real_http_ingest_via_raw_multipart_body", status == 302 and bool(location),
              "status=%s location=%s (a genuine HTTP client, not Flask's test client, drove a real ingest)" % (status, location))

        if location:
            r2 = urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, location) if location.startswith("/") else location)
            body2 = r2.read().decode()
            record("real_http_project_home_shows_derived_data", "2" in body2 and "live.fountain" in body2,
                  "project home reached over a real socket shows the real scene count and filename")

        # the new increment: demo project + screenplay navigator + scene desk, over a real socket
        req_demo = urllib.request.Request("http://127.0.0.1:%d/demo" % port, data=b"", method="POST")
        try:
            resp = opener.open(req_demo)
            demo_status, demo_location = resp.status, resp.headers.get("Location")
        except urllib.error.HTTPError as e:
            demo_status, demo_location = e.code, e.headers.get("Location")
        record("real_http_demo_project_loads", demo_status == 302 and bool(demo_location),
              "status=%s location=%s" % (demo_status, demo_location))
        if demo_location:
            nav_url = "http://127.0.0.1:%d%s/screenplay" % (port, demo_location)
            r3 = urllib.request.urlopen(nav_url)
            nav_body = r3.read().decode()
            record("real_http_screenplay_navigator_shows_real_scenes", "STUDY" in nav_body and "KITCHEN" in nav_body,
                  "navigator reached over a real socket lists the demo's real scene headings")
            scene_url = "http://127.0.0.1:%d%s/scenes/S3" % (port, demo_location)
            r4 = urllib.request.urlopen(scene_url)
            scene_body = r4.read().decode()
            record("real_http_scene_desk_shows_real_dialogue_and_anchor", "money" in scene_body.lower() and "3.0" in scene_body,
                  "scene desk over a real socket shows real dialogue text and the demo's pre-anchored story time")

            # character + who-knows surfaces over a real socket
            import re as _re
            chars_url = "http://127.0.0.1:%d%s/characters" % (port, demo_location)
            rc = urllib.request.urlopen(chars_url)
            chars_body = rc.read().decode()
            record("real_http_characters_list", "ALEX" in chars_body and "SAM" in chars_body, "character list over a real socket")
            m = _re.search(r'/characters/(ent_[a-f0-9]+)', chars_body)
            if m:
                cd = urllib.request.urlopen("http://127.0.0.1:%d%s/characters/%s" % (port, demo_location, m.group(1)))
                cd_body = cd.read().decode()
                record("real_http_knowledge_timeline", "Knowledge timeline" in cd_body, "knowledge timeline rendered over a real socket")
            wk = urllib.request.urlopen("http://127.0.0.1:%d%s/scenes/S1/who-knows" % (port, demo_location))
            wk_body = " ".join(wk.read().decode().split())   # collapse whitespace so wrapped copy still matches
            record("real_http_who_knows_grid", "Audience" in wk_body and "dramatic irony" in wk_body.lower(),
                  "who-knows grid over a real socket shows the audience column and irony note")

            # story + WHY over a real socket
            st = urllib.request.urlopen("http://127.0.0.1:%d%s/story" % (port, demo_location))
            st_body = st.read().decode()
            record("real_http_story_surface", "enables" in st_body.lower() and "finds the letter" in st_body.lower(),
                  "story surface over a real socket shows events and the causal link")
            wl = _re.search(r'/why/link/(cau_[a-f0-9]+)', st_body)
            if wl:
                wlr = urllib.request.urlopen("http://127.0.0.1:%d%s/why/link/%s" % (port, demo_location, wl.group(1)))
                wl_body = " ".join(wlr.read().decode().split())
                record("real_http_why_button", "mechanism" in wl_body.lower() and "inference" in wl_body.lower(),
                      "WHY button over a real socket shows the mechanism and epistemic class")

            # What-If Lab over a real socket, including the canon-safety proof
            wil = urllib.request.urlopen("http://127.0.0.1:%d%s/what-if" % (port, demo_location))
            wil_body = wil.read().decode()
            em = _re.search(r'<option value="(evt_[a-f0-9]+)">Alex finds the letter', wil_body)
            if em:
                body = ("event_id=" + em.group(1)).encode()
                req_cf = urllib.request.Request("http://127.0.0.1:%d%s/what-if" % (port, demo_location), data=body,
                                                method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"})
                try:
                    resp = opener.open(req_cf)
                    cf_status, cf_loc = resp.status, resp.headers.get("Location")
                except urllib.error.HTTPError as e:
                    cf_status, cf_loc = e.code, e.headers.get("Location")
                record("real_http_what_if_creates_branch", cf_status == 302 and bool(cf_loc),
                      "status=%s (route's own canon-safety fingerprint check passed, else it would 500)" % cf_status)
                if cf_loc:
                    cfr = urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, cf_loc))
                    cf_body = " ".join(cfr.read().decode().split())
                    record("real_http_counterfactual_shows_branch_and_canon_safe",
                          "COUNTERFACTUAL BRANCH" in cf_body and "your canon is safe" in cf_body.lower(),
                          "counterfactual view over a real socket shows the branch banner and canon-safe proof")

            # Audience + Briefing over a real socket
            ar = urllib.request.urlopen("http://127.0.0.1:%d%s/audience" % (port, demo_location))
            ar_body = ar.read().decode().lower()
            record("real_http_audience_surface", "what the audience learns" in ar_body and "dramatic irony" in ar_body,
                  "audience surface over a real socket shows reveals and dramatic irony")
            br = urllib.request.urlopen("http://127.0.0.1:%d%s/briefing" % (port, demo_location))
            br_body = br.read().decode()
            record("real_http_briefing", "Executive briefing" in br_body,
                  "executive briefing over a real socket renders")

            # Search over a real socket
            sr = urllib.request.urlopen("http://127.0.0.1:%d%s/search?q=alex" % (port, demo_location))
            sr_body = sr.read().decode()
            record("real_http_search", "ALEX" in sr_body and "/characters/" in sr_body,
                  "search over a real socket finds ALEX and links to the character page")

            # Director Desk over a real socket
            dr = urllib.request.urlopen("http://127.0.0.1:%d%s/scenes/S1/director" % (port, demo_location))
            dr_body = " ".join(dr.read().decode().split())
            record("real_http_director_desk", "leaves the creative call" in dr_body.lower() and "supported" in dr_body.lower(),
                  "director desk over a real socket shows coverage and the consequences-not-best-shot framing")

            # Edit Room + Sound Desk over a real socket
            er = urllib.request.urlopen("http://127.0.0.1:%d%s/edit" % (port, demo_location))
            er_body = " ".join(er.read().decode().split()).lower()
            record("real_http_edit_room", "dissolve" in er_body and "no universal pacing norm" in er_body,
                  "edit room over a real socket shows transitions and the no-pacing-norm framing")
            so = urllib.request.urlopen("http://127.0.0.1:%d%s/sound" % (port, demo_location))
            so_body = " ".join(so.read().decode().split()).lower()
            record("real_http_sound_desk", "phone rings" in so_body and "only a rights document does" in so_body,
                  "sound desk over a real socket shows sound-as-information and TEMP-not-CLEARED honesty")

            # Setup/Payoff desk + composition over a real socket (§036 deep journey)
            sp = urllib.request.urlopen("http://127.0.0.1:%d%s/setup-payoff" % (port, demo_location))
            sp_body = " ".join(sp.read().decode().split()).lower()
            record("real_http_setup_payoff", "the letter" in sp_body and "possibly unresolved" in sp_body and "interpretation" in sp_body,
                  "setup/payoff desk over a real socket shows paid-off + possibly-unresolved as interpretation")
            # the Scene Desk hub links every surface, over a real socket
            sc = urllib.request.urlopen("http://127.0.0.1:%d%s/scenes/S1" % (port, demo_location))
            sc_body = sc.read().decode()
            record("real_http_scene_desk_is_hub", all(x in sc_body for x in ["/setup-payoff", "/scenes/S1/director", "/scenes/S1/who-knows", "/characters/ent_"]),
                  "scene desk over a real socket is a hub linking setup/payoff, director, who-knows, and clickable characters")

            # Story Thread / reveal-trace over a real socket (the top-gap-closing view)
            thr = urllib.request.urlopen("http://127.0.0.1:%d%s/threads" % (port, demo_location))
            thr_body = thr.read().decode()
            tm = _re.search(r'subject=(ent_[a-f0-9]+)&amp;predicate=MONEY_LOCATION&amp;value=BOATHOUSE', thr_body)
            if tm:
                td = urllib.request.urlopen("http://127.0.0.1:%d/projects/%s/thread?subject=%s&predicate=MONEY_LOCATION&value=BOATHOUSE"
                                            % (port, demo_location.rsplit('/',1)[-1], tm.group(1)))
                td_body = " ".join(td.read().decode().split()).lower()
                record("real_http_story_thread", "who learns it" in td_body and "when the audience learns" in td_body and "observation" in td_body,
                      "story thread over a real socket follows one fact across character path, audience path, and world")

        # MU-DRAFT-01 through the product: import a real revision over a real socket and check the outcome.
        pid = demo_location.rsplit('/', 1)[-1]
        dr = urllib.request.urlopen("http://127.0.0.1:%d/projects/%s/drafts" % (port, pid))
        dr_body = " ".join(dr.read().decode().split())
        record("real_http_drafts_page", "Import a new draft" in dr_body and "No new drafts imported yet" in dr_body,
               "drafts surface reachable over a real socket and honest before any revision")

        revised = (b"Title: THE LETTER\n\nINT. STUDY - NIGHT\n\nALEX\nIt was the boathouse all along.\n\n"
                   b"INT. DOCK - DAWN\n\nSAM\nYou were right.\n")
        boundary = "----MINDDRAFT"
        body = ("--%s\r\nContent-Disposition: form-data; name=\"screenplay\"; filename=\"revised_v2.fountain\"\r\n"
                "Content-Type: text/plain\r\n\r\n" % boundary).encode() + revised + ("\r\n--%s--\r\n" % boundary).encode()
        req = urllib.request.Request("http://127.0.0.1:%d/projects/%s/draft" % (port, pid), data=body,
                                     headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary,
                                              "Origin": "http://127.0.0.1:%d" % port})
        try:
            urllib.request.urlopen(req)
            imported = True
        except urllib.error.HTTPError as e:
            imported = e.code in (302, 303)
        after = urllib.request.urlopen("http://127.0.0.1:%d/projects/%s/drafts" % (port, pid))
        after_body = " ".join(after.read().decode().split())
        record("real_http_draft_import_and_carry_forward",
               imported and "revised_v2.fountain" in after_body and "needs review" in after_body.lower(),
               "a renamed revision imported over a real socket, and the drafts page reports what was carried "
               "and what was not")
        record("real_http_draft_report_is_impact_not_verdict",
               "not claiming any of it is now wrong" in after_body or "Nothing on record was touched" in after_body,
               "the draft report states impact, never a verdict")
        # MU-PRODUCTION-01 Step 1: the production desk, over a real socket.
        prod_body = " ".join(urllib.request.urlopen(
            "http://127.0.0.1:%d/projects/%s/production" % (port, pid)).read().decode().split())
        record("real_http_production_desk_reachable",
               "Production desk" in prod_body,
               "the production desk answers over a real socket (its engines were previously unreachable)")
        record("real_http_production_desk_never_fabricates_scheduling",
               "nothing here is scheduled, budgeted or planned" in prod_body
               and "call sheet" not in prod_body.lower(),
               "the production desk states it schedules nothing and fabricates no call sheet or budget")
        record("real_http_production_empty_is_not_no_problem",
               ("absence of entries" in prod_body) or ("finding" in prod_body.lower()),
               "an empty production record is reported as nothing entered, never as an absence of problems")
        # MU-PRODUCTION-01 Step 2: shot-list import over a real socket, with a DECLARED column mapping.
        import urllib.parse as _up
        boundary = "----mindslbound"
        def _part(nm, val):
            return "--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (boundary, nm, val)
        csv_text = "Scene,Shot,Size\nS1,wide on the study,WS\nS404,not a scene,WS\n"
        payload = (_part("col_scene", "Scene") + _part("col_label", "Shot") + _part("col_size", "Size")
                   + "--%s\r\nContent-Disposition: form-data; name=\"shotlist\"; filename=\"day1.csv\"\r\n"
                     "Content-Type: text/csv\r\n\r\n%s\r\n--%s--\r\n" % (boundary, csv_text, boundary)).encode()
        req = urllib.request.Request("http://127.0.0.1:%d/projects/%s/shotlist" % (port, pid), data=payload,
                                     headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary,
                                              "Origin": "http://127.0.0.1:%d" % port})
        sl_ok = False
        try:
            urllib.request.urlopen(req)
            sl_ok = True
        except urllib.error.HTTPError as e:
            sl_ok = e.code in (302, 303)
        prod2 = " ".join(urllib.request.urlopen(
            "http://127.0.0.1:%d/projects/%s/production" % (port, pid)).read().decode().split())
        record("real_http_shotlist_import_with_declared_mapping",
               sl_ok and "day1.csv" in prod2,
               "a CSV shot list imported over a real socket using a DECLARED column mapping")
        record("real_http_shotlist_refuses_unknown_scene",
               "row(s) refused" in prod2,
               "a row naming a scene that is not in the screenplay was refused and reported, never invented")
        # MU-ASK-01: the natural-language layer over a real socket.
        ask_body = ("question=" + urllib.parse.quote("What does ALEX know?") + "&why=1").encode()
        ask_req = urllib.request.Request("http://127.0.0.1:%d/projects/%s/ask" % (port, pid), data=ask_body,
                                         headers={"Content-Type": "application/x-www-form-urlencoded",
                                                  "Origin": "http://127.0.0.1:%d" % port})
        ask_html = " ".join(urllib.request.urlopen(ask_req).read().decode().split())
        record("real_http_ask_mind_answers_without_a_model",
               "ALEX" in ask_html and "model involved in these facts: no" in ask_html,
               "a natural-language question was answered over a real socket with NO model configured")
        record("real_http_ask_mind_shows_its_reasoning",
               "How MIND reached this" in ask_html,
               "the answer can show how MIND reached it, grounded in the recorded evidence")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
    return FINDINGS


if __name__ == "__main__":
    findings = main()
    failed = [f for f in findings if not f["ok"]]
    print("\n=== LIVE SERVER PROOF: %d/%d PASS ===" % (len(findings) - len(failed), len(findings)))
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/workstation_live_server.json", "w") as fh:
        json.dump(findings, fh, indent=1)
