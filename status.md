# Status — blygger-org

## Active
- **Session 71 (2026-11-14, Opus) — deployed and pushed.** /roadmap/ opens on open items
  with Open / Shipped / All (`roadmap_filter` in `build.py`, `roadmap-filter.js`); code-span
  `\|` fixed in `sync_roadmap`; /start/ says `npm run export` is the public site and points
  to download backup / `npm run backup`. Studio 0.60.0 announced on blyg.blygger.org.
- **Session 57 (2026-11-01, Opus) — deployed and pushed.** Contributors page refreshed
  (six new contributors, stale "in review" credits fixed) and ecosystem list updated
  (blygd, blygcaster, blyg-watch; akashtattva/blyg skipped; generator strings current).
  `publish_blyg.py`/`publish_releases.py` fixed for studio 0.49's API (`contentMd`,
  `expectedRevision`); `publish_blyg.py` gained `<!-- quote: id -->` markers. Two posts on
  blyg.blygger.org (tangling heads-up; the 1 November update, quoting World Machines), and
  the official blyg now subscribes to `blyg.worldmachines.org`. blygger.org deployed twice
  (spec footers, roadmap, eighth 0.4 revision).
- **Session 51 (2026-10-19, Opus):** draft paper "Blygger: A New Publishing Medium"
  in `drafts/paper/` (markdown source + `.docx` for Google Docs), synthesized from the
  talk and both front-page tabs. Awaiting Venkat's review; references incomplete.
- **Session 49 (2026-10-17, Opus) — deployed and pushed.** New front page
  (`content/home.md`, two tabs: For Publishers default, For Developers; replaced
  `overview.md`, kept in `drafts/front-page/`), a glossary and a Thicket page
  (the explorer will live on blygger.com), all in the menu; Venkat's copy edits
  (lede, the name, Feeds, publishing as participation, mentions and identity).
  `tabs.js` filters the rail and drawer to the open tab. Raw materials from five
  blyggers' corpora in `drafts/front-page/raw-materials.md`. Announcements and
  the day's roundup published on blyg.blygger.org. Venkat reviews the copy.
- **Session 43 (2026-10-09, Opus, admin):** ecosystem curation — blyxt and cchalc-site
  (clients) and Soapbox for Blygger (integration) added to `ecosystem/projects.toml`;
  contributors page gains Russell Antonie Pasetes, Christopher Chalcraft and Surya
  Kasturi, and Robert Peake's Soapbox entry is live rather than in progress. Deployed
  with the session's `ROADMAP.md` changes.
- **Session 42 (2026-10-09, Opus):** `publish_releases.py` announced studio 0.37.0
  and 0.38.0 on blyg.blygger.org (map in `blygger-spec/docs/blyg-releases.json`). No
  site deploy; `ROADMAP.md` changes publish with the next `./deploy.sh`.
- **Session 38 (2026-10-06, Opus) — deployed and pushed.** Talk recording
  embedded (`video:`/`recording_page:` frontmatter; draft banner removed). Python-
  Markdown made `#11 refuses…` an `<h1>`: headings now need a space (CommonMark),
  fixing three bogus headings (two in TN-3, one in the 0.3 spec). Front page:
  staleness pass (generation is disclosed on the wire since 0.3; Status names 0.3
  current; spec link derived via `{{SPEC_LINK}}`/`{{SPEC_VERSION}}` in content),
  then the lede rewritten around the talk's synchronic/diachronic argument.
  `/contributors/` added (nav; `tabs.js` generic tabs). Ecosystem page is now a
  bare index (drift alert on the console); join falls back to client name;
  `retired` and `skip` in `projects.toml`; several entries corrected from live
  manifests. Fable's eighth-revision deploy (17:10) went out after this one, from
  the same checkout, so both are live. Later: **voice pass** — the site speaks for
  the ecosystem, not "we" against "strangers"; goddinpotty described correctly
  (Logseq, not Roam); Matthew Sweet named. Redeployed from a fresh build.
- **Talk style is no longer maintained here** (2026-09-20): `talk-theme.css` and
  `talk-content-guide.md` are synced copies owned by `Code/talk-kit/` and are
  overwritten by its `sync.py`. Slides stay here. The deck was restyled
  dark-on-light and gained a cover slide generated from this talk's own
  frontmatter, numbered 00 so existing `#slide-NN` permalinks did not move. The
  deck sits inside the shared content limits — no slide clips, none at the
  ceiling, one over the 10-line target, one two-line title. Not yet pushed.
- **Talk deck published** (session 21, 2026-09-16): `talks/<slug>/` +
  `build_talk.py` render a presentable 16:9 deck with a readable transcript at
  `/talks/<slug>/`. First one is `2026-09-24-blygger` for the Protocol Symposium.
  Source is a single editable `talk.md` (frontmatter + `## slide` blocks); the
  original `slides.yaml`/`track.md` pair was collapsed into it after one round.
  All four screenshots are in and are of real live content. Slot confirmed:
  Thursday 2026-09-24, 23:00 UTC. Slides 01–05 are Venkat's, supplied and wired in.
  Not yet pushed or deployed.
- **Nav corrected** (session 21): the header `spec` link pointed at `/spec/0.1/`,
  which session 20 flipped to SUPERSEDED — every visitor was landing on the frozen
  document. Now `/spec/0.2/`.
- **Spec publishing automated** (session 11, 2026-08-09): `sync_spec.py`
  replaces hand-copying — it's now the only writer of `content/spec/`,
  generating the latest revision, dated immutable snapshots, and a version
  index page from the canonical `blygger-spec/docs/protocol-v0.1.md`.
  `build.py` walks `content/spec/` recursively instead of hardcoding one page;
  `deploy.sh` runs the sync before building, and no longer hardcodes the
  Cloudflare token (reads `Code/.env.keys`). Plan: `blygger-spec/docs/
  spec-publishing-plan.md`. How-to: `CLAUDE.md`.
- **Landing page built and deployed, custom domain live** (2026-08-04): static
  site generated by `build.py` from `content/overview.md` (home) and
  `content/spec/0.1/index.md` (`/spec/0.1/`), via `templates/page.html` +
  `site.css`. Deployed to Cloudflare Pages project `blygger-org`. **Live at
  [blygger.org](https://blygger.org)** (also reachable at
  [blygger-org.pages.dev](https://blygger-org.pages.dev)). The apex custom
  domain needed a manual DNS step the deploy token couldn't do (zone-read only,
  not DNS-edit) — Venkat added the record by hand and it activated.
- **Mid-build mount-convention sync:** while this was in progress,
  `blygger-spec` locked decision #14 (session 8, "mount independence"), which
  settled the reference deployment's default mount. (This bullet used to name
  both the old and new mount; the session-9 `blygg`→`blyg` rename rewrote both
  spellings to the same token and left the sentence saying a path changed to
  itself. Reworded session 22 — see decisions #14 and #16 for the real history.) The
  publish copy at `content/spec/0.1/index.md` and `content/overview.md`'s
  convention note were resynced from canonical `blygger-spec/docs/protocol-v0.1.md`
  before this deploy went live, so the published site reflects `/blyg`, not the
  stale `/blyg`.

## Upcoming
- ~~Execute `blygger-spec/docs/deploy-stub-sites-plan.md`'s remaining scope: the
  `/blyg` reference-client test deployment.~~ **Superseded session 11, corrected
  here session 22 (2026-09-16):** the two-node test network went to
  `venkateshrao.com/blyg/` + `blyg.protocol-institute.org` instead and has been
  complete since. Nothing in that plan is still open for this repo. (The same
  correction was made in `blygger-com/status.md` in session 21; this copy was
  missed — the eighth instance of recorded-status decay in this project.)
- Nothing else open. The site carries the 0.2 spec, `/notes/`, `/start/`, and the
  2026-09-24 symposium talk; substantive protocol work is behind the v0.3 Fable
  pass.

## Done
- **2026-12-23 (later still)** — `/conformance/0.4/` published after blygger-spec #58 (spec#20 parts 2–3); `/conformance/index.json` lists 0.4, 0.3. Deployed and checked.
- **2026-12-23 (later)** — Merged #8: conformance JSON Schemas served at their `$id` URLs, `/conformance/0.3/` (spec#20 part 1); `conformance.py` never deletes a published schema (`ce19bf1`). Deployed and checked live.
- **2026-12-23** — Session 107 (blygger-spec DEVLOG). `publish_blyg.py` takes `"model": null` for human-written sources (RFC-12). Merged #7 (Venkat, written on a Tenstorrent Console VS Code instance): `dist/404.html`, so unknown paths return real 404s (closes #4); `/robots.txt` still answers 200 because Cloudflare's zone serves a managed one. ROADMAP row 173. Deployed.
- **2026-12-21** — Session 105 (blygger-spec DEVLOG). Ecosystem census curated (skip `vgururao/vgr-blyg`, `avalidurl/avalidurl`); 0.81.0 announced on blyg.blygger.org; ROADMAP rows 198–201. Deployed.
- **2026-11-20 (later)** — Session 76 continued: ROADMAP rows 118, 122 and 133 for studio 0.67.0. Deployed.
- **2026-11-20** — Session 76 (blygger-spec DEVLOG). The hackathon guide at `/contribute/` (generated by `sync_spec.py` from `blygger-studio/docs/where-does-it-go.md`, nav link); ecosystem `in_development` flag, iPhone app and blyg-claims listed, hugo-blyg generator 0.4.0; ROADMAP rows 136–141. Deployed.
- **2026-11-14** — Session 70 (blygger-spec DEVLOG). Site audit, deployed: `/rfcs/`
  index generated by `sync_spec.py` from the blyg publish map, in the top menu; the
  talk link moved to the footer; front page, start (rewritten, half the length, the
  README's current install), glossary, contributors and namespace pages brought up
  to date (links notify since #79, RFC-1/2 are TN-6/7, Level 3, toolkit merged). The
  deploy also published the 0.4 spec's sixteenth revision (mathematics, #105).
- **2026-09-29** — Session 29 refinements. **The nav's spec link said `/spec/0.2/`**
  — a hardcoded literal pointing at a superseded document for as long as 0.3 had
  existed, on the front door of the site. `build.py` derives it from what is actually
  published under `content/spec/` now, so it can only ever name a version this build
  emits a page for. The latest spec page also gained a **Living text** bullet linking
  the canonical markdown on `main`, which says outright that revisions land there
  first and it may be ahead of the page you are reading — latest pages only, since a
  dated snapshot pointing at a moving file would undercut the one promise it makes.

  **The ecosystem card contradicted itself:** session 28 made the version *alert*
  derive its "current" value and left the card's facts line on the `projects.toml`
  literal, so the page printed `blygger-studio/0.7.0 · updated today` directly above
  "…rather than `blygger-studio/0.8.0`". Same source as the alert now.

  **And `deploy.sh` re-runs the census**, which is the structural half. That page is
  generated *and committed*, so fixing its generator does not fix the page — it had
  gone stale twice in one day, once four releases behind while publicly advising five
  live nodes to install 0.4.0. Never fatal: it reaches third-party nodes, and someone
  else's server being down must not block publishing the spec.

  **`/start/` carries a new advisory to client authors** — do not ship a generic
  default title. Ours was `"blyg"`, two unrelated live nodes published under it, and
  blygger.com briefly held a third submission as suspected impersonation because of
  it. The general form is the keeper: a default identical across installations
  destroys information, and the deployment usually already knows a truer answer. With
  the corollary that name collisions themselves are fine — the problem is never that
  two names match, it is a name nobody chose.

- **2026-09-22** — Session 24: talk deck **round 2, a currency pass**. The deck was
  drafted at session 21, when v0.3 was still "next"; Phase A went live on both nodes
  2026-09-20, so the deck's biggest claim had gone stale in the author's favour. Two
  new slides (08 "Quoting across origins", 09 "A list, never a count") with new
  screenshots of the *live* cross-node stub stack, taken today — the
  every-example-is-real rule holds. Roadmap slide rewritten (v0.3 shipped; the
  implementation-then-document ordering stated as the method, not as a status line);
  test count, the 0.3-wire-vs-0.2-document gap, and blygger.com corrected. 24 slides;
  cut order for a short slot recorded in `brief.md`.

  Then a **content-guide pass** — the theme was already in sync (`talk-kit/sync.py
  --check` clean), so the visual style had landed but the *content* limits in
  `talk-kit/theme/talk-content-guide.md` never had. Measured with
  `reference/check-deck.js` at 1536×864: nothing was clipping, but six slides missed
  the design targets, two of them from this session's own additions. Slide 18 (12
  lines, the worst) is now six one-line bullets; the two new diagram slides came down
  to the 4 bullets a diagram slide gets; slide 03's two paragraph-with-a-dot bullets
  were restructured; slides 20 and 23 went back to 5 lines; the deck's one two-line
  title was shortened. Detail that left a slide went to its cues, where it was always
  going to be spoken. **All 24 slides now within target.**

  Then an audit for missed work found one real gap: `forked_from`, built earlier the
  same day, was nowhere in the deck (the new slides were written before it existed).
  Added as one bullet on the pins slide — forking is what a pin's promise is *for* —
  with a cue saying not to offer a demo, since it is the only claim in the deck with
  Retitled to "Blygger: AI-intertwingled diachronic-synchronic social publishing"
  (Venkat), with the landing-page link updated to match, and "intertwingled" threaded
  through three later slides rather than left on the cover: Nelson's authorship named
  at transclusion, the word cashed out mechanically at the TK slide (the instruction
  lives *in* the draft), and the apparent contradiction with "AI is never in the
  protocol" pre-answered at the thesis slide as the studio/page split.

  Then a **screenshot pass** (Venkat: the screenshot slides were hard to read). Every
  image re-shot live at 1.35–1.6× zoom and cropped to the artifact — roughly 3× the
  apparent size, against a guide floor of 24px at 1080p that the old full-page captures
  missed by half. Slide 13 changed shape rather than scale: a three-pane editor capture
  became the preview pane alone, because the argument is one visual fact. Two findings
  fell out of it: the venkateshrao node's theme is now **dark**, so its session-21
  screenshots were stale as well as small (both nodes now shot as they render, with a
  cue turning the mismatch into the themes-are-the-author's point); and **slide 11 was
  factually wrong** — it claimed one of two paragraphs was human-written, but the live
  item document has two generated scopes and both paragraphs carry `blyg-tk-gen`. The
  slide now asks "how much of this did a model write", which is both true and better.

  no live artifact behind it — which stopped being true
  the same evening: task 11 went to both nodes, so the cue was corrected to say the
  mechanism is live but no public fork exists yet. **Deployed** — site live at
  `blygger.org/talks/2026-09-24-blygger/`.
- **2026-08-04** — Landing page designed, built (`build.py`, `templates/`,
  `site.css`), deployed to Cloudflare Pages (`blygger-org` project), and made
  live at `blygger.org` (custom domain DNS added by Venkat). Spec publish copy
  + overview.md resynced to the `/blyg` mount convention (decision #14) before
  going live.
- **2026-08-03** — Session 7: `content/` created — overview + spec publish copy
  + README with publish mapping and source-of-truth rule.
- **2026-07-24** — Repo scaffolded (CLAUDE.md, README.md, LICENSE, .gitignore),
  created as `blygger/blygger-org` on GitHub, part of the session-6 brand
  rename + scaffolding work.
