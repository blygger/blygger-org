#!/opt/homebrew/bin/python3
"""publish_blyg.py — publish blygger-spec's RFCs and technical notes to the
official blyg at https://blyg.blygger.org/ (decision #66).

The git file is the single source. Each file in the map is published as a thread
under Venkat's byline (the blyg's author setting), wrapped as one whole-item
`impyrt` span naming the model(s) that wrote it, so the item's `generated[]`
discloses it (#66 review (b)). An entry with "model": null was written by a
person and publishes without that span; the footer stays disclosed. An entry
with "model": null and "generated": true was written with a model its author
chose not to name: a bare `impyrt` span, so `generated[]` names no model. An
entry with "author": {"name", "url"} publishes under that byline (publish_as). A short footer, written by this script and
disclosed as such, links the canonical source. A changed file republishes as a
new version of the same item, never as a hand-edited copy.

The map lives in blygger-spec at docs/blyg-published.json: file -> item id,
model, whether to pin each published version (RFCs: the version under comment
is pinned), and the SHA-256 of the source last published. An entry with
"footer": "post" is a post (docs/posts/), and gets a footer without the RFC's
invitation to counter-propose.

Usage:
  ./publish_blyg.py              publish every entry whose source changed
  ./publish_blyg.py --create     only create drafts for entries without an id
  ./publish_blyg.py --dry-run    report what would change
  ./publish_blyg.py --only FILE  act on that map entry alone (its `file`, e.g. docs/posts/x.md);
                                 combines with the flags above

Auth: the blyg's owner password, BLYG_BLYGGER_ORG_OWNER_PASSWORD in
Code/.env.keys. Stdlib only.
"""
import hashlib, http.cookiejar, json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = HERE.parent / "blygger-spec"
MAP = SPEC / "docs" / "blyg-published.json"
KEYS = HERE.parent.parent / ".env.keys"
BASE = "https://blyg.blygger.org"
GITHUB = "https://github.com/blygger/blygger-spec/blob/main/"
FOOTER_MODEL = "claude-opus-5-5"  # wrote the footer template below


def wrap(model: str | None, text: str, generated: bool = False) -> str:
    # A human-written source (an RFC by a contributor) has "model": null and
    # publishes as plain text, with no generated span (RFC-12, session 107).
    # "generated": true with no model is disclosed without naming one (RFC-12,
    # at Kyle Mathews' request on studio#243, session 108).
    if not model:
        return f"[TK]impyrt=\n{text.strip()}\n[/TK]" if generated else text.strip()
    return f"[TK]impyrt {model}=\n{text.strip()}\n[/TK]"


def footer(entry: dict) -> str:
    src = entry["file"]
    link = f"[`{src}`]({GITHUB}{src})"
    if entry.get("canonical"):
        return (f"*This note's canonical text is at [{entry['canonical'].removeprefix('https://')}]({entry['canonical']}), "
                f"and its source is {link} in blygger-spec. The page there is what the spec cites. "
                "To comment, respond to this item from your own blyg.*")
    if entry.get("footer") == "post":
        # A post, not an RFC: nothing is under comment as a proposal (session 61).
        return (f"*Source: {link} in blygger-spec, which is where revisions are made. "
                "To comment, respond to this item from your own blyg.*")
    return (f"*Source: {link} in blygger-spec, which is where revisions are made; each one is "
            "published here as a new version. To comment, respond to this item from your own blyg: "
            "a stub is a comment, a partial quote names the passage, and a fork of the pinned version "
            "is a counter-proposal.*")


QUOTE = re.compile(r"^<!-- quote: ([0-9a-hjkmnp-tv-z]{26}) -->\n((?:>.*\n?)*)", re.M)


def content(entry: dict) -> str:
    body = (SPEC / entry["file"]).read_text("utf-8")
    # A `<!-- quote: id -->` line becomes an own-line `![[id]]` between impyrt
    # scopes, never inside one: a quote is the author's act, not generated
    # text (decision #60), and the item must already be held by the blyg.
    # `>` lines directly under the marker stay attached: a partial quote.
    out, at = [], 0
    for m in QUOTE.finditer(body):
        if body[at:m.start()].strip():
            out.append(wrap(entry.get("model"), body[at:m.start()], entry.get("generated", False)))
        out.append(f"![[{m.group(1)}]]\n{m.group(2)}".rstrip())
        at = m.end()
    if body[at:].strip():
        out.append(wrap(entry.get("model"), body[at:], entry.get("generated", False)))
    # No trailing newline: blygger-studio 0.34.0 renders a final impyrt scope
    # followed by a single newline as an inline span instead of a block.
    return "\n\n".join(out) + "\n\n" + wrap(FOOTER_MODEL, footer(entry))


class Blyg:
    def __init__(self):
        pw = next(l.split("=", 1)[1].strip() for l in KEYS.read_text().splitlines()
                  if l.startswith("BLYG_BLYGGER_ORG_OWNER_PASSWORD="))
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        # Cloudflare refuses Python's default User-Agent with a 403.
        self.h = {"Origin": BASE, "User-Agent": "blygger-org/publish_blyg.py"}
        self.op.open(urllib.request.Request(BASE + "/studio/login", headers=self.h,
                                            data=urllib.parse.urlencode({"password": pw}).encode()))

    def api(self, method: str, path: str, body=None):
        req = urllib.request.Request(BASE + "/api" + path, method=method,
                                     headers={**self.h, "Content-Type": "application/json"},
                                     data=None if body is None else json.dumps(body).encode())
        try:
            with self.op.open(req) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            sys.exit(f"{method} {path} -> {e.code}: {e.read().decode()[:500]}")


def publish_as(blyg: "Blyg", e: dict, body: dict) -> dict:
    """Publish, under the entry's own byline when it names one.

    The studio freezes each version's byline from the blyg's author settings
    (migration 0071) and has no per-item byline, so an entry with "author":
    {"name", "url"} (a contributor's RFC, RFC-12 first) swaps the settings for
    the publish and restores them in `finally`. The swap lasts one request; a
    page cached in that window may show the contributor's name for up to 60 s.
    """
    who = e.get("author")
    if not who:
        return blyg.api("POST", f"/items/{e['id']}/publish", body)
    s = blyg.api("GET", "/settings")
    saved = {"authorName": s["authorName"], "authorUrl": s["authorUrl"]}
    blyg.api("PATCH", "/settings", {"authorName": who["name"], "authorUrl": who["url"]})
    try:
        return blyg.api("POST", f"/items/{e['id']}/publish", body)
    finally:
        blyg.api("PATCH", "/settings", saved)
        back = blyg.api("GET", "/settings")
        if back["authorName"] != saved["authorName"] or back["authorUrl"] != saved["authorUrl"]:
            sys.exit(f"byline NOT restored: settings show {back['authorName']!r} {back['authorUrl']!r}")


def main() -> None:
    create_only, dry = "--create" in sys.argv, "--dry-run" in sys.argv
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv[:-1] else None
    entries = json.loads(MAP.read_text())
    if only and not any(e["file"] == only for e in entries["items"]):
        sys.exit(f"--only {only}: no such entry in the map")
    blyg = None if dry else Blyg()
    for e in entries["items"]:
        if only and e["file"] != only:
            continue
        text = content(e)
        sha = hashlib.sha256((SPEC / e["file"]).read_bytes()).hexdigest()
        if not e.get("id"):
            if dry:
                print(f"{e['file']}: would create"); continue
            e["id"] = blyg.api("POST", "/items", {"kind": "thread", "contentMd": text})["id"]
            print(f"{e['file']}: created draft {e['id']}")
        if create_only or e.get("source_sha256") == sha:
            continue
        if dry:
            print(f"{e['file']}: would publish"); continue
        # Studio 0.49 (contract 5.0.0): camelCase bodies, and every write names
        # the revision it observed, so each call passes on the one it returned.
        rev = blyg.api("GET", f"/items/{e['id']}")["revision"]
        rev = blyg.api("PATCH", f"/items/{e['id']}", {"contentMd": text, "expectedRevision": rev})["revision"]
        note = e["notes"]["first" if not e.get("version") else "revision"]
        pub = publish_as(blyg, e, {"note": note, "expectedRevision": rev})
        v = pub["version"]
        if e.get("pin"):
            blyg.api("PUT", f"/items/{e['id']}/versions/{v}/pin", {"expectedRevision": pub["revision"]})
        e.update(version=v, source_sha256=sha)
        print(f"{e['file']}: published v{v}{' (pinned)' if e.get('pin') else ''} -> {BASE}/t/{e['id']}/")
    if not dry:
        MAP.write_text(json.dumps(entries, indent=2) + "\n")


if __name__ == "__main__":
    main()
