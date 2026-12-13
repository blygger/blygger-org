# blygger-org

> **Environment rules, keys & safety policies:** see [Code/CLAUDE.md](../../CLAUDE.md) — read before starting work.
> **Protocol spec + reference implementation:** [`../blygger-spec/`](../blygger-spec/) — read `blygger-spec/CLAUDE.md` and `blygger-spec/docs/` before touching anything that isn't purely presentational; this repo is a *client* of the protocol, not where protocol decisions get made.

The public face of the Blygger protocol at **blygger.org**: commons/spec-adjacent —
the namespace-URI domain and the published home of the normative spec (`/spec/`),
technical notes (`/notes/`) and the namespace page (`/ns/0.1`).

**It does not run a blyg, and is not a test node.** The session-6 scaffold said it
would be one of the two initial cross-client test instances; session 11 put those on
`venkateshrao.com/blyg/` and `blyg.protocol-institute.org` instead, and this site's
job settled into being the stable citable home of the normative text. The relevant
plan doc is [`blygger-spec/docs/spec-publishing-plan.md`](../blygger-spec/docs/spec-publishing-plan.md)
(executed sessions 11–12, 20), not `deploy-stub-sites-plan.md`.

## Voice

Read [`VOICE.md`](VOICE.md) before writing any page copy, form text, message or
reply in the project's name. **Speak for the ecosystem and everyone building it;
nobody is an outsider** — no "we/us/ours" set against "strangers" or "other
people's". `VOICE.md` is kept as identical copies in blygger-org and blygger-com:
change both in the same sitting (`cmp` them).

## Talks

A third published genre alongside normative spec text and technical notes, added
session 21 (2026-09-16). One editable source file per talk:

| Path | Role |
|---|---|
| `talks/<slug>/talk.md` | **The whole deck.** YAML frontmatter + every slide. |
| `talks/<slug>/images/` | Copied to `dist/talks/<slug>/images/`. |
| `talks/<slug>/brief.md` | Operator input. Deliberately **not** published. |

`talk.md` format: `# Heading` starts a section, `## Heading` starts a slide, a
markdown `![alt](path)` is the slide's image, the list is what gets projected, and
`**Cues**` / `**Notes**` blocks are the speaker's prompts and the why-this-slide note.
Slides are numbered **by position**, so inserting or reordering renumbers the rest —
there are no ids to keep in sync.

This started as a `slides.yaml` + `track.md` pair and was collapsed after one round:
splitting "what is projected" from "what is said" meant every content edit touched two
files and kept them aligned by hand, which is how a renumber once produced two slides
sharing an id. Positional numbering makes that class of bug unrepresentable rather than
guarded against.

Bullets are rendered through the markdown pipeline, which is what buys sub-bullets and
inline `code`/**emphasis** on the stage. `normalize_list_indent()` re-indents nested
items to the 4 spaces Python-Markdown's `sane_lists` requires, so 2-space nesting — the
thing anyone actually types — works instead of silently flattening.

`build_talk.py` renders this into a deck (16:9 stage, prev/next, fullscreen, deep links
to `#slide-NN`) plus a readable transcript. Ported from
`protocol-institute/humboldt/humboldt-site/build.py::_build_talk`, minus the audio
machinery — humboldt gates its whole player on audio existing, which had to be inverted
here since an operator drives the deck.

**Everything inside the stage is sized in `cqh`** (the stage is a `container-type: size`
container), so the embedded preview and the fullscreen presentation are one composition
at two scales. Anything added to the stage should be in `cqh` too — sizing in `rem`/`vw`
is what left a 2-pixel screenshot on one slide while fullscreen looked fine.

A slide with no bullets is treated as a placeholder and marked on the page; missing
images warn at build time.

## Presentation style — owned by `talk-kit`

The deck's **visual theme and content limits are shared** with the other symposium
talks and are **not maintained here**. They live in
[`Code/talk-kit/`](../talk-kit/) (`../../talk-kit/` from here):

| File in this project | Canonical source |
|---|---|
| `talk-theme.css` | `talk-kit/theme/talk-theme.css` |
| `talk-content-guide.md` | `talk-kit/theme/talk-content-guide.md` |

**Both are synced copies. Do not edit them here.** `talk-kit/sync.py` is their only
writer and will overwrite local edits without warning; each file carries a banner
saying so. A style change belongs in talk-kit, then `./sync.py`, then rebuild here.

What *does* belong here is **content**: slides, bullets, cues, diagrams. The split is
the point — style is shared across three decks, slides are this talk's alone.

`talk-content-guide.md` is the one to read before writing slides. It is measured, not
opinion: **14 lines of bullet text** with a one-line title, 11 if every bullet is
short, **6 with a diagram**, ~37 characters of title, 9 table rows. Over-budget
content is **clipped silently** — no scrollbar, no warning, and a clipped list looks
exactly like a short list. `talk-kit/reference/check-deck.js`, pasted into the console
on a built deck, is the only thing that catches it.

## Stack

Static site: Python (`build.py` + `markdown` package) renders `content/*.md`
through `templates/page.html` into `dist/`, styled by `site.css`. Deployed to
Cloudflare Pages (project `blygger-org`) via `deploy.sh`. The reference client is
a separate repo — [`blygger/blygger-studio`](https://github.com/blygger/blygger-studio),
checked out at `../blygger-studio/`, split out of `blygger-spec/worker/` and renamed
from `blyg-ref` at session 26 (2026-09-28). Nothing client-side is built here.

**This repo is Track 4** of the program roadmap
([`blygger-spec/docs/roadmap-tracks.md`](../blygger-spec/docs/roadmap-tracks.md)):
developer-community management — the published spec, getting started, and the
ecosystem directory of community-built clients, tools, integrations and mods.

## Structure

- `content/` — publishable site content (session 7): `home.md` (the front page,
  two tabs, For Publishers and For Developers, session 49; it replaced `overview.md`),
  `glossary/` and `thicket/` (session 49); `spec/` (session 11, 2026-08-09 —
  **entirely generated**, see below). Publish mapping + source-of-truth rule:
  `content/README.md`.
- `templates/page.html`, `site.css`, `jump-links.js` — shared page shell +
  stylesheet + Contents drawer script. `tabs.js` (session 38): any page can put
  `<section class="tab-panel" data-tab data-label markdown="1">` blocks in a
  `<div class="tabset" markdown="1">`; without JS they stack. Used by
  `content/contributors/index.md`, which is hand-written — update it when a PR
  lands or a client appears on the ecosystem page. Signature design element: a monospace
  "log rail" in the left margin turning each page's headings into a numbered
  index (real section numbers on the spec page, positional on the overview
  page) — echoes the protocol's own "your feed is the changelog" idea. The
  sticky rail is desktop-only (hidden below 860px); below that breakpoint a
  fixed Contents pill opens a bottom jump-links drawer with the same items.
  The top header nav wraps onto a second line on small screens so the page
  does not scroll sideways.
- `content/rfcs/` (session 70) — generated by `sync_spec.py` from `blygger-spec/docs/blyg-published.json` and each RFC's header: the `/rfcs/` index, a top-level menu item. The RFCs themselves live on blyg.blygger.org (#66); the talk moved from the menu to the footer the same session.
- `sync_spec.py` (session 11) — the only writer of `content/spec/`. Publishes
  the canonical spec from the sibling `../blygger-spec/docs/protocol-v0.1.md`
  checkout; also (re)generates `content/spec/index.md`, the version/snapshot
  table. Design doc: `blygger-spec/docs/spec-publishing-plan.md`.
- `sync_ecosystem.py` (session 26) — the only writer of `content/ecosystem/`, the
  community-projects directory. Curated input is `ecosystem/projects.toml`
  (hand-edited, authoritative for what is listed); the script enriches each entry
  from GitHub, joins it against a **live census** of every blyg listed at
  blygger.com, and reports repos it found that are not curated. It never adds a
  listing by itself.
  **Why the census is primary:** a client's `generator` string is in a file the
  protocol requires to be public, so publishing announces a client whether or not
  its source is anywhere visible — 5 of the 7 clients in the wild have no locatable
  repo. GitHub search is a supplement, and **fork-following is worthless here**: our
  repos have zero forks, because people read the spec and write their own.
  **`generator_aliases` is load-bearing.** A renamed or bumped client keeps being
  reported by its old string until each operator upgrades, so without aliases a
  project's own nodes read as an unidentified third-party client — which is exactly
  what happened to all five of ours the moment `blyg-ref` became `blygger-studio`.
  The same join is what prints "N of M live nodes run an older build", which is the
  version-alert signal (roadmap-tracks Track 3.1) — **on the console only** since
  session 38, when the page became a bare index (name, link, author, live blygs; no
  summaries or counts) at Venkat's request. The join also falls back to the client
  name before "/", so a version bump no longer orphans a client; `skip` in the TOML
  silences repos the search finds that are deliberately not listed.
- `build.py` — renders `content/` → `dist/` (gitignored); walks `content/spec/`
  recursively so it picks up the index page, each version's latest revision,
  and any dated snapshots without needing per-page edits. `deploy.sh`
  (gitignored; reads `CLOUDFLARE_API_TOKEN`/`CLOUDFLARE_ACCOUNT_ID` from
  `Code/.env.keys`, never hardcodes them) — runs `sync_spec.py` then
  `build.py` then `wrangler pages deploy`.

### Publishing a spec update

Day-to-day: edit `../blygger-spec/docs/protocol-v0.1.md`, commit + push there,
then from this repo run `./deploy.sh` (syncs latest, builds, deploys) — no
manual copying, ever.

Cutting a citable dated snapshot (a deliberate editorial act, not routine —
see `spec-publishing-plan.md` §2 "Snapshot policy"): from this repo,
`/opt/homebrew/bin/python3 sync_spec.py snapshot`. Requires a **clean,
pushed** `../blygger-spec` tree (refuses otherwise — a snapshot must
correspond to a real, citable commit). This creates + pushes a
`spec/0.1/YYYY-MM-DD` tag in `blygger-spec`, writes the immutable dated page,
regenerates latest's "Previous version" link, and regenerates the index —
then run `./deploy.sh --no-build` (or plain `./deploy.sh`) to publish it.

## Workflow Notes

- Git repo: `blygger/blygger-org` (public), branch `main`.
- Deployed to: Cloudflare Pages, live at both
  [blygger.org](https://blygger.org) and
  [blygger-org.pages.dev](https://blygger-org.pages.dev) — the custom domain's
  DNS record was added by hand and activated 2026-08-04 (see `status.md`).

## Status

See [`status.md`](status.md).

## Release announcements on the blyg

**Blygger releases are announced on `blyg.blygger.org` and nowhere else** (Venkat, 2026-11-14): not on the PI blyg, not on venkateshrao, and not by hand through another node's studio. Sessions before this sometimes cross-posted to PI; that stopped here.

`publish_releases.py` announces blygger-studio releases on `blyg.blygger.org` (roadmap row 7, decision #66): one thread per **tagged** version, built from that version's `CHANGELOG.md` section, mapped in `blygger-spec/docs/blyg-releases.json`. `./publish_releases.py --dry-run` first; with an empty map, name the versions to announce. Shares auth and the client with `publish_blyg.py`. Third-party clients' releases are posted by hand. Not yet run live: the 0.35 announcement already on the blyg predates the map, so backfill from 0.35.1, not 0.35.0.

## Anthropic API key (changed 2026-10-07)

This project's key is `ANTHROPIC_KEY_BLYGGER` in `Code/.env.keys`. `sync_ecosystem.py` reads `AI_PROVIDER_KEY` or `ANTHROPIC_API_KEY` from the **environment** (this repo has no `.env`), so export it for the run: `ANTHROPIC_API_KEY=<value of ANTHROPIC_KEY_BLYGGER>`. The production blyg Workers have their own keys (rotated 2026-10-07, separate from `ANTHROPIC_KEY_BLYGGER`): `blyg-venkateshrao` → `ANTHROPIC_KEY_BLYGS_VENKATESHRAO`, `blyg-blygger-org` → `ANTHROPIC_KEY_BLYGS_BLYGGER_ORG` (new — this Worker had no AI key before, so [TK] generation is now available there), `blyg-protocol-institute` → `ANTHROPIC_KEY_BLYGS_PI` (PI workspace). The secret name in every blyg Worker is `AI_PROVIDER_KEY` (per the studio's `models.json`). Registered in `Code/.env.keys`; rollout plan and rationale in `Code/anthropic-key-plan.md`. The old shared `ANTHROPIC_API_KEY` is being retired (disabled once every project is confirmed) — do not copy it into new files.

## Session rituals

**Base:** [`Code/devops/rituals.md`](../../devops/rituals.md) — v1.0. Startup is S1–S7, wrap-up is W0–W7 (IDs reserved). Everything below is this
project's **local config**; it adds to the base and never replaces it.

**Ritual config**
- **Log:** `../blygger-spec/DEVLOG.md` (the one program log for all four repos; dated entry, non-skippable) plus a line in this repo's `status.md`.
- **Startup extras (S5):** new PRs and issues in all four repos, new blygger.com listings and the ecosystem census (S5b and S5c in `../blygger-spec/CLAUDE.md`)
- **Verification (W2):** build and look at the page; for the AI scripts see the key note above.
- **Wrap-up extras (after W5):** update `../blygger-spec/ROADMAP.md` (W5b in `../blygger-spec/CLAUDE.md`)
- **Deploy policy:** only if Venkat says so (published via the blygger-org pipeline).
- **Carry-overs (S6):** **Python environment check (added 2026-12-10 by devops).** On 2026-12-05 Homebrew's `python3` moved from 3.14 to 3.15 and left its installed packages behind. Check whether anything here (scripts, launchd jobs, builds) would break on a Homebrew Python update; if so, give this project its own controlled environment. How: `Code/devops/warnings.md` → *Python: Homebrew updates break shared packages*. Delete this item when done.
