# ASI "Squawk" Login Puzzle

A website shows what looks like a plain login card titled **Squawk**, asking for a **Token** and an
**Access Code**. Its hint reads: *"Everything you need to get them is on this page."*

The instructions are hidden in the page background: near-black text on a black background, readable
only by selecting it or viewing source. They use air-traffic-control (ATC) radio language. This repo
collects the captured page, background on the terminology, the API as far as we know it, and the
tooling and data used to solve it.

---

## 1. The hidden message

Behind the login card sits a full-screen `div.ghost` whose text colour (`#0b0d0e`) is two shades off
the page background (`#090b0c`). It holds this message, repeated 60 times with no variation:

> **ATIS INFORMATION SIERRA.**
> Identify yourself: `GET /squawk?email=<your email>` returns your token.
> Radar feed: `GET /traffic?token=<token>` returns every position report we have.
> Forty aircraft on frequency. One of them is having a very bad day.
> Read back what it is telling you.
> Unsure of your readback? `POST /check` with token and guess.
> Advise you have information SIERRA.

**In plain terms:** register with your email to get a token, download radar data for 40 aircraft,
find the one in trouble, decode what it is "saying", optionally check your answer, then sign in with
the token and the decoded access code.

---

## 2. Background: the radio vocabulary

### ATIS: Automatic Terminal Information Service
A recorded broadcast that loops continuously at airports, giving weather, active runway and notices.
Each new recording gets a letter from the phonetic alphabet ("Information Alpha", "Bravo", ...).
Pilots confirm on first contact that they have heard it: *"...with information Sierra."* The hidden
text copies that format, including the endless loop and the closing *"Advise you have information
SIERRA."*

### The phonetic alphabet (ICAO / NATO)
Worth having nearby, since the message may be spelled out this way.

| | | | | | |
|---|---|---|---|---|---|
| A Alfa | B Bravo | C Charlie | D Delta | E Echo | F Foxtrot |
| G Golf | H Hotel | I India | J Juliett | K Kilo | L Lima |
| M Mike | N November | O Oscar | P Papa | Q Quebec | R Romeo |
| S Sierra | T Tango | U Uniform | V Victor | W Whiskey | X X-ray |
| Y Yankee | Z Zulu | | | | |

Digits are spoken individually; 3 is "tree", 5 "fife", 9 "niner".

### Squawk codes (transponder codes)
A **squawk** is the 4-digit code an aircraft's transponder sends so that radar can label it. Each
digit is **0–7** (the codes are octal), giving 4096 possible codes. ATC assigns a code to each
flight, but some codes are reserved:

| Code | Meaning |
|---|---|
| **7500** | **Hijack / unlawful interference** |
| **7600** | **Radio failure (lost communications)** |
| **7700** | **General emergency** |
| 1200 | VFR, not talking to ATC (US) |
| 7000 | VFR conspicuity code (Europe/ICAO) |
| 2000 | Entering controlled airspace without an assigned code (ICAO) |
| 7400 | Lost link on an unmanned aircraft (some regions) |

The three emergency codes are the likely meaning of *"having a very bad day"*. A common memory aid:
**75** *man with a knife*, **76** *radio is in a fix*, **77** *going to heaven*.

7600 is especially suggestive here. A plane that has lost its radio cannot speak, so whatever it is
"telling you" must be carried some other way: its track, altitudes, headings or codes.

### Other terms
| Term | Meaning |
|---|---|
| **Readback** | Pilot repeats an instruction back to ATC word for word, to confirm it was understood. Here it means your decoded answer. |
| **Position report** | An aircraft's reported location at a point in time (lat/long, altitude, often heading and speed). |
| **On frequency** | Tuned to and talking on the controller's radio channel. |
| **Radar feed** | The surveillance picture: every target's position over time. |
| **Mode C** | Transponder mode that also reports pressure altitude, usually in hundreds of feet. |
| **Ident** | Pilot presses a button so their radar target briefly highlights. |

---

## 3. API reference

The base URL is the puzzle site's origin (not recorded here). Examples use `$BASE`, `$EMAIL` and
`$TOKEN`, all kept in an untracked `.env` file.

> Status legend: **Documented** = stated in the page; **Inferred** = our best reading; **Unknown** =
> to be found out from a real request. Update this section as responses come in.

### `GET /squawk`: identify yourself, get a token
| | |
|---|---|
| Query | `email`: your email address (**Documented**) |
| Returns | **Confirmed**: `200`, `application/json`, `{"email": "<email>", "token": "<20 hex chars>"}` |
| Note | Sends your email to the puzzle site. The token is tied to it. Hosted on Vercel. Strict CSP, no JS allowed (`default-src 'none'`). |

```sh
curl -sS -G "$BASE/squawk" --data-urlencode "email=$EMAIL"
# or: scripts/squawk.sh  (reads .env, writes TOKEN back into .env, saves scrubbed response to data/)
```

### `GET /traffic`: radar feed
| | |
|---|---|
| Query | `token` (**Documented**) |
| Returns | **Confirmed**: `200`, `application/json`, ~3 MB. A flat, **unsorted** array of 12,137 position reports for 40 aircraft. |

Each report:

| Field | Type | Notes |
|---|---|---|
| `hex` | str | ICAO 24-bit transponder address. The reliable aircraft identity (40 distinct). |
| `callsign` | str | Flight ID. Blank on 458 reports. |
| `ts` | int | Unix time. **Mixed units**: 922 reports are in milliseconds, the rest in seconds. |
| `lat`, `lon` | float | Degrees. South Texas / northern Mexico (25.8–30.5 N, 96.1–101.8 W). |
| `alt_ft` | int | Altitude, −50 to 37,075 ft. |
| `gs_kt` | int | Ground speed, knots. |
| `track_deg` | int | Course over ground, 0–359. |
| `vrate_fpm` | int | Vertical rate, ft/min. |
| `squawk` | str | 4-digit octal transponder code (all valid). |
| `aircraft_type_icao`, `origin_airport_icao`, `destination_airport_icao` | str | Blank on the same 458 reports as `callsign`. |

**Data traps seen on first pass:** mixed `ts` units; 458 reports with no metadata (they still have
`hex`); 5 exact duplicate rows; the callsign `AAL3388` used by two different airframes (`a201a6`,
`a80abc`); several aircraft squawking 7700 (one solidly, others in single-report blips); one
squawking 7600 briefly; and a decoy registration `N7700J` that squawks 1200. Group by `hex`, not by
`callsign`.

```sh
curl -sS -G "$BASE/traffic" --data-urlencode "token=$TOKEN" -o data/traffic.raw.json
# or: scripts/traffic.sh  (saves scrubbed body + headers to data/)
```

### `POST /check`: test a guess (optional)
| | |
|---|---|
| Body | **Confirmed**: `token`, `guess`. The guess **must be letters A–Z only** (server-side validation). |
| Encoding | **Confirmed**: form-encoded (`application/x-www-form-urlencoded`) is accepted. JSON untested. |
| Returns | Errors are JSON `{"error": "..."}`. No token → `401 {"error":"unknown token"}`; token but no guess → `400 {"error":"guess must be letters A-Z"}`. Valid guess → `200 {"correct":false}` when wrong (lowercase accepted). A 29-letter guess is rejected with the same `400` "letters A-Z" error, so there is a maximum length between 9 and 28. Response when correct: **Unknown**. |
| Note | Not connected to anything on the page; only the hidden text mentions it. You must call it directly. |

```sh
# form-encoded
curl -sS -X POST "$BASE/check" --data-urlencode "token=$TOKEN" --data-urlencode "guess=YOURGUESS"
# JSON alternative
curl -sS -X POST "$BASE/check" -H 'Content-Type: application/json' \
     -d "{\"token\":\"$TOKEN\",\"guess\":\"YOURGUESS\"}"
```

### `POST /apply`: final submission (the visible form)
| | |
|---|---|
| Body | `token`, `access_code` (**Documented**, from the form's `name` attributes) |
| Encoding | `application/x-www-form-urlencoded` (**Documented**, browser default, no `enctype`) |
| Returns | **Unknown**. The shared stylesheet has unused `.alert` (error) and `.bonus` / `.state` (success) styles, which suggests both outcomes have their own pages. |
| Note | `required` on the inputs is checked only by the browser. The page has no JavaScript. |

```sh
curl -sS -X POST "$BASE/apply" --data-urlencode "token=$TOKEN" --data-urlencode "access_code=CODE"
```

### Flow
```
 email ──► GET /squawk ──► token
                            │
                            ▼
                     GET /traffic ──► 40 aircraft, position reports
                                         │  find the one squawking 7500/7600/7700
                                         │  (or otherwise misbehaving) and decode its "message"
                                         ▼
                                       guess ──► POST /check  (optional: am I right?)
                                         │
                                         ▼
                     POST /apply  (token + access_code)
```

---

## 4. Repo layout

| Path | Contents |
|---|---|
| `README.md` | This guide. |
| `HANDOFF.md` | Current state, findings and next steps for a fresh session (`handoff` skill keeps it current). |
| `CLAUDE.md` | Working notes and conventions for the AI assistant on this project. |
| `source.txt` | Raw HTML of the page as captured. Read-only evidence. |
| `out.txt` | Readable version of `source.txt`: indented element tree, ghost text one sentence per line. |
| `scripts/squawk.sh` | Step 1: fetch a token, store it in `.env`. |
| `scripts/traffic.sh` | Step 2: fetch the radar feed into `data/traffic.raw.json`. |
| `scripts/check.sh` | Test a guess with `POST /check` (never `/apply`); logs to `data/checks/`. Used by the `check-guess` skill. |
| `data/` | Raw API responses, scrubbed of email/token. |
| `data/traffic.pretty.json` | Same reports as `traffic.raw.json`, same order, one report per line. |
| `data/traffic.norm.json` | Working dataset: `ts` normalised to seconds, sorted by time, otherwise unchanged (`scripts/normalize.py`). |
| `analysis/squawk_codes.md` | Every distinct squawk code, with counts, aircraft and meaning (`scripts/squawk_codes.py`). |
| `analysis/emergency_aircraft.{json,txt}` | All reports from the 8 aircraft that ever squawked 7600/7700, time-sorted (`scripts/filter_emergency.py`, reads `traffic.norm.json`). |
| `analysis/aircraft/<hex>_<callsign>.txt` | One time-sorted table per emergency aircraft, with summary header and `dt` column (same script). |
| `analysis/a201a6_track.drawio` | draw.io map of a201a6's track: squawk phases, spikes, off-track reports (`scripts/drawio_track.py`). |
| `analysis/a201a6_track.{svg,png}` | Overview map, zoom on the 7700 phase coloured by time, altitude vs time (`scripts/plot_track.py`). |
| `analysis/a201a6_7700.drawio` | draw.io map of the 7700 phase only, coloured by time, spikes numbered, off-track reports in a locator (`scripts/drawio_7700.py`). |
| `analysis/a201a6_strokes.{svg,png}` | a201a6 split into 12 strokes at altitude jumps, one panel each, same frame (`scripts/plot_strokes.py`). |
| `.env` *(untracked)* | `BASE`, `EMAIL`, `TOKEN`. Never committed. |

Raw API responses will be committed next to the scripts that process them, with the email and token
removed.

---

## 5. Status

- [x] Capture and parse the page; extract the hidden instructions
- [x] Map the endpoints and the form
- [x] Get a token from `/squawk`
- [x] Pull and save `/traffic`
- [x] Find the aircraft having a bad day (`a201a6` AAL3388; see HANDOFF.md)
- [x] Decode its message (`GNRVJ`; see HANDOFF.md)
- [x] Confirm with `/check` (`{"correct":true}`)
- [x] Submit to `/apply` (CLEARED)
