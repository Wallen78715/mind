# CINEMATIC MIND × CAPTAIN COMMANDER UNIVERSE — HELA PROJEKTET

Överlämning, 2026-09-16. Allt nedan är mätt i repot, inte hämtat ur minnet.
All kod, alla tester, all bevisning och alla dokument ligger i arkivet
`captain-mind-FULL-PROJECT-<sha>.tar.gz`.

---

## 1. Vad det här är

Tre system som medvetet hålls isär:

| System | Svarar på | Status här |
|---|---|---|
| **Captain Commander Universe** | Vad finns? Vad är påstått? Vad är känt? | oförändrad bas `3018537`, skrivskyddad |
| **Cinematic Mind** | Vad betyder det filmiskt? | byggt i detta projekt |
| **Hollywood Zero** | Hur ska en auktoriserad produktion göra det? | INTE ANSLUTEN, finns inte i miljön |

Grundlagen genom hela bygget: *kunskap kräver proveniens · slutsats är inte fakta ·
tolkning är inte kanon · förslag är inte beslut · simulering är inte historia ·
okänt förblir okänt · innehåll blir aldrig auktoritet · grundaren förblir grundaren.*

---

## 2. Exakta identiteter (verifierbara med `git rev-parse`)

| Roll | SHA | Tagg |
|---|---|---|
| Oförändrad bas (Captain) | `3018537` | `master` |
| **MU-MEGA-FINAL-01 byggkandidat (fryst, oberoende granskningsbar)** | `0358d5896db382a5b7cd56266de3591f33f79549` | `mu-mega-final-01-builder-candidate` |
| MU-MEGA bevispaket | `0a4f30281de47d99649cc1b5b9ae44f4055dcd75` | `mu-mega-final-01-evidence` |
| MIND FINAL CLOSURE (349/349 mutanter, full ej-delta-kampanj) | `332f096` | `mind-final-closure-candidate` |
| Anslutningsyta (bridge/HZ-validatorer flyttade och exponerade) | `038a6bc` | `mind-connection-surface-candidate` |
| **Senaste bundna kandidat — Final Draft (FDX) som andra manusformat** | `70f2e9e` | `mind-finaldraft-candidate` |
| Oberoende granskningspaket | sha256 `99992cadcb555980019a4cd1249eacdbc0a2cbe95b137931204fe58c0a777698` | — |

38 taggar totalt (växer i takt med varje bundet checkpoint), 3 forge-grenar, historien är aldrig omskriven. Varje
kandidat ovanför MU-MEGA är en senare, tillagd checkpoint på samma linje — ingen tidigare kandidat är ersatt eller
skriven över.

### Vad som hänt sedan MU-MEGA frystes
Efter grundarens direktiv "gör Mind redo, koppla allt möjligt, slutför så mycket som möjligt":
- **MIND FINAL CLOSURE** — full (ej delta) mutationskampanj om 349/349 dödade på exakt den kandidat som stängdes.
- **Anslutningsyta** — Captain-bridge- och HZ-utdatavalidatorer (fanns men låg fel och exponerades aldrig) flyttade
  till `mind_universe/contracts/` och blottlagda på plattformsytan (`validate_bridge_request/response/hz_output`,
  `mu validate`-kommando, `doctor()` självbeskriver nu tillgängliga kontrakt).
- **Final Draft (FDX)** — andra riktiga manusformatet, säker XML-parsning (defusedxml, DTD/entiteter/externa
  referenser alla förbjudna), delar "ett levande manus per universum"-regeln med Fountain.
- Allt ovan: full batteri-, mutations-, själv-revisions- och checkpoint-grind-disciplin varje gång, rent rum
  verifierat efter varje steg.

---

## 3. Vad arkivet innehåller

```
mind_universe/     27 moduler + contracts/   – produkten (Universe, Mind L1, Meta-Mind L2, Layer III-brandvägg, ingest, plattform)
tests/             50 filer, 1013 tester     – batteriet
scripts/           20                        – batteri, mutationsmotor, grindar, självrevision, census, CLI
specs/             29 direktiv               – konstitutionen + ett direktiv per paket
evidence/          58 JSON                   – varje grind, kampanj, självtest, checkpoint-grind
mega/              23                        – MU-MEGA census, kapabilitetsregister, completion matrix, closure, red-team-överlämning
README.md                                    – installation och de fem operatörskommandona
MIND-UNIVERSE-EXECUTION-LEDGER.md            – hela byggloggen inkl. varje defekt MU-D1..D26
MIND-UNIVERSE-CHECKPOINT.json                – alla checkpoints maskinläsbart
```

---

## 4. Kör det

```bash
tar -xzf captain-mind-FULL-PROJECT-<sha>.tar.gz && cd captain-mind
git checkout forge/mind-universe-platform-01
pip install -e . --no-build-isolation          # Python ≥3.10, setuptools; inga andra beroenden

mu --root /tmp/mu-runtime --universe film1 doctor
mu --root /tmp/mu-runtime --universe film1 ingest --file manus.fountain
mu --root /tmp/mu-runtime --universe film1 source --id "dir:" --kind NOTES --version 1 --by regissör --family
mu --root /tmp/mu-runtime --universe film1 anchor --scene S1 --time 10 --evidence dir:tidslinje-1
mu --root /tmp/mu-runtime --universe film1 report --kind clock|scenes|continuity|evidence-audit|epistemic-audit|scorecard
```

Runtime-roten måste ligga utanför varje git-checkout (vägras annars). Allt utdata är JSON med sanningsklass.

Verifiera bygget själv:
```bash
python3 -m unittest discover -s tests              # 1013 tester
python3 scripts/mu_gate.py --runs 3 --source-root .  # identitet + batteri ×3 + referenser + skrivare
python3 scripts/mu_self_audit.py                   # Mind granskar sina egna poster
python3 scripts/mu_mutation.py --mu-only --list    # 349 deklarerade mutanter
```

---

## 5. Vad som faktiskt är bevisat (och hur)

- **1013 tester** gröna, tre körningar med identisk digest där varje testidentitet ingår i hashen.
- **349 deklarerade mutanter**, alla med utfall; MU-MEGA-kandidaten: 316/316 KILLED, plattformsdeltan 172/172 + 5/5 + 8/8 KILLED, alltid mot grön baslinje och med bevisad återställning.
- **Ärvda 288 mutanter**: 287 KILLED + 1 MALFORMED (registerdefekt MU-D16 — bevarad som den skrevs, med lagad ersättare 1/1).
- **Rena rum**: kandidaten återställs ur arkivet och grindarna passerar igen där.
- **Brandväggar**: Captain-namnrymden kan inte skrivas (fingeravtrycksbevis), HZ finns inte alls, Layer III är avstängd (13 namngivna platser, 2 byggda och karantänsatta av 48 konstitutionsavsnitt).
- **26 defekter** hittade av projektets egen maskineri — inklusive fyra i bevismaskineriet självt (MU-D8 röd baslinje, MU-D20 oåtkomliga paketmutanter, MU-D23 tom digest, MU-D25 tappade testidentiteter). Alla är dokumenterade, inga är gömda.

## 6. Vad som uttryckligen **inte** påstås

Inte oberoende granskat · inte produktions- eller släppklart · Hollywood Zero inte integrerat ·
inget riktigt manus har någonsin lästs in (bara egna testfixturer) · ingen modellleverantör konfigurerad ·
ingen juridisk klarering · ingen storskaletest · samtidighet inte fullständig · ingen AGI.

Öppna bevisklasser som medvetet lämnas öppna: `CIRCULAR_POPULATION`, `BRITTLE_STRING_MATCH`.
`WAVE_BA` (kryptografisk bevisintegritet utanför kärnan) är arkitektoniskt uppskjuten.

---

## 7. Nästa beslut — dina, inte mina

1. **Godkänn eller avvisa** byggkandidaten `0358d58` på dess bevis.
2. **Auktorisera en oberoende granskning.** Paketet är klart (`MU-MEGA-FINAL-01-INDEPENDENT-AUDIT-PACK.tar.gz`, sha256 `99992cad…`). Jag byggde systemet och får inte granska det — jag försökte och stoppade på `RED_TEAM_BLOCKED_INDEPENDENCE`.
3. **Lämna ett riktigt manus.** Ingestionsvägen finns, med utkastshantering och proveniens. Den har bara sett egna fixturer.
4. **Layer III** rekommenderas stå kvar avstängd tills Lager I/II körts på riktigt material.
