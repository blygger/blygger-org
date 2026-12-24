#!/usr/bin/env python3
"""
build.py — render content/*.md into dist/ static HTML via templates/page.html.

Install once:
    /opt/homebrew/bin/python3 -m pip install markdown --break-system-packages

Usage:
    /opt/homebrew/bin/python3 build.py
"""

import re
import shutil
import sys
from pathlib import Path

try:
    import markdown
    import markdown.extensions
except ImportError:
    sys.exit("markdown not installed.\nRun: /opt/homebrew/bin/python3 -m pip install markdown --break-system-packages")

from build_talk import build_talks
from conformance import copy_conformance

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
TEMPLATE = (ROOT / "templates" / "page.html").read_text("utf-8")


def latest_spec_version() -> str | None:
    """The newest spec version that is actually published under `content/spec/`.

    Derived from the directory rather than kept as a literal, because the nav's
    spec link *was* a literal: it said `/spec/0.2/` for as long as 0.3 had been
    published, so the front door of the site pointed at a superseded document
    (reported by Venkat). A hand-kept pointer to a thing that changes is a
    pointer that goes stale — the same failure as the ecosystem census's
    hand-kept version, one repo over.

    Reading the directory rather than importing sync_spec's registry keeps the
    link honest by construction: it can only ever name a version this build is
    actually going to emit a page for.
    """
    spec_dir = ROOT / "content" / "spec"
    versions = []
    for child in spec_dir.iterdir() if spec_dir.is_dir() else []:
        if child.is_dir() and re.fullmatch(r"\d+(?:\.\d+)*", child.name):
            versions.append(child.name)
    if not versions:
        return None
    return max(versions, key=lambda v: tuple(int(p) for p in v.split(".")))


SPEC_LINK = f"/spec/{latest_spec_version()}/" if latest_spec_version() else "/spec/"
class StrictHashHeadings(markdown.extensions.Extension):
    """ATX headings need a space after the hashes, as in CommonMark.

    Python-Markdown accepts `#11 refuses …` as a heading, so a decision number
    that wraps to the start of a source line became an <h1> in the middle of a
    paragraph — on TN-3 twice and in the published 0.3 spec twice (reported by
    Venkat). Those pages are generated copies and the spec snapshot is frozen,
    so the fix is here, for every page, rather than in the prose.
    """

    RE = re.compile(r"(?:^|\n)(?P<level>#{1,6})[ \t]+(?P<header>(?:\\.|[^\\])*?)#*(?:\n|$)")

    def extendMarkdown(self, md):
        md.parser.blockprocessors["hashheader"].RE = self.RE


EXTENSIONS = ["extra", "toc", "sane_lists", StrictHashHeadings()]

FENCE_RE = re.compile(r"^(\s*)(```+)(.*)$")


def dedent_fenced_blocks(text: str) -> str:
    """Shift indented ``` fences (and their contents) out to column 0.

    Python-Markdown's fenced_code only recognizes a fence at column 0, so an
    example indented under a list item is not treated as code: its first line
    becomes inline code and the rest is parsed as markdown, which passes raw
    HTML/XML through into the page. That silently emitted a live
    `<blockquote class="blyg-transclusion">` on the published 0.1 spec page,
    and a `<head><title>` inside the body on 0.2's OPML example.

    Fixing this in the renderer rather than in the prose is deliberate: spec
    documents freeze (a superseded version receives no revisions, and dated
    snapshots are immutable), so their pages can only be corrected here.
    Relative indentation inside a block is preserved; a fence already at
    column 0 passes through untouched.
    """
    out: list[str] = []
    fence_indent: str | None = None
    for line in text.split("\n"):
        m = FENCE_RE.match(line)
        if fence_indent is None:
            if m:
                fence_indent = m.group(1)
                out.append(m.group(2) + m.group(3))
            else:
                out.append(line)
        elif m and m.group(1) == fence_indent:
            out.append(m.group(2) + m.group(3))
            fence_indent = None
        elif fence_indent and line.startswith(fence_indent):
            out.append(line[len(fence_indent):])
        else:
            out.append(line)
    return "\n".join(out)


def flatten_h2(tokens):
    out = []
    for tok in tokens:
        if tok["level"] == 2:
            out.append(tok)
        out.extend(flatten_h2(tok["children"]))
    return out


def render_markdown(md_path: Path):
    md = markdown.Markdown(extensions=EXTENSIONS, extension_configs={"toc": {"permalink": False}})
    content_html = md.convert(dedent_fenced_blocks(md_path.read_text("utf-8")))
    # Each table gets its own horizontal scroller. The page clips sideways
    # overflow on narrow screens (site.css), so a table wider than the phone —
    # spec tables keep inline code unwrapped — would otherwise lose its right
    # edge with no way to reach it. Markdown tables never nest.
    content_html = (
        content_html
        .replace("<table>", '<div class="table-scroll"><table>')
        .replace("</table>", "</table></div>")
        # The same derived pointers the template gets, for prose. The home page
        # linked /spec/0.2/ by hand for a week after 0.3 was published — the
        # nav's old failure, one file over.
        .replace("{{SPEC_LINK}}", SPEC_LINK)
        .replace("{{SPEC_VERSION}}", latest_spec_version() or "")
    )
    return content_html, flatten_h2(md.toc_tokens)


def rail_items(tokens, numbered: bool) -> str:
    lines = []
    for i, tok in enumerate(tokens):
        name = tok["name"]
        if numbered:
            m = re.match(r"(\d+)\.\s*(.+)", name)
            idx, label = (m.group(1), m.group(2)) if m else (str(i + 1), name)
        else:
            idx, label = f"{i + 1:02d}", name
        lines.append(
            f'      <li><span class="idx">{idx}</span><a href="#{tok["id"]}">{label}</a></li>'
        )
    return "\n".join(lines)


def roadmap_filter(content_html: str) -> str:
    """Mark each roadmap row open or done, for roadmap-filter.js (session 71).

    A row is done when its status reads `shipped` (but not `shipped in part`)
    or `closed`; everything else — next, later, waiting, ruled, in review — is
    open. The table only carries data attributes; the script adds the Open /
    Shipped / All switch, and without it every row shows, as before."""
    head = re.search(r"<thead>(.*?)</thead>", content_html, re.S)
    if not head:
        return content_html
    cols = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<th[^>]*>(.*?)</th>", head.group(1), re.S)]
    if "Status" not in cols:
        return content_html
    status_col = cols.index("Status")

    def mark(m):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", m.group(1), re.S)
        status = re.sub(r"<[^>]+>", "", cells[status_col]).strip().lower() if len(cells) > status_col else ""
        done = (status.startswith("shipped") and not status.startswith("shipped in part")) or status.startswith("closed")
        return f'<tr data-roadmap="{"done" if done else "open"}">{m.group(1)}</tr>'

    body = re.search(r"<tbody>(.*?)</tbody>", content_html, re.S)
    rows = re.sub(r"<tr>(.*?)</tr>", mark, body.group(1), flags=re.S)
    return (
        content_html[: body.start(1)] + rows + content_html[body.end(1):]
    ).replace('<div class="table-scroll"><table>', '<div class="roadmap-filter"></div>\n<div class="table-scroll"><table>', 1)


def build_page(md_path: Path, out_path: Path, title: str, description: str,
                prompt: str, rail_label: str, numbered_rail: bool, transform=None):
    content_html, tokens = render_markdown(md_path)
    if transform:
        content_html = transform(content_html)
    page = (
        TEMPLATE
        .replace("{{SPEC_LINK}}", SPEC_LINK)
        .replace("{{TITLE}}", title)
        .replace("{{DESCRIPTION}}", description)
        .replace("{{PROMPT}}", prompt)
        .replace("{{RAIL_LABEL}}", rail_label)
        .replace("{{RAIL_ITEMS}}", rail_items(tokens, numbered_rail))
        .replace("{{CONTENT}}", content_html)
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, "utf-8")
    print(f"  {md_path.relative_to(ROOT)}  ->  {out_path.relative_to(ROOT)}")


def first_heading(md_path: Path, fallback: str) -> str:
    for line in md_path.read_text("utf-8").splitlines():
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def build_spec_pages():
    """Walk content/spec/ for every sync_spec.py-generated index.md — the
    index page itself, each version's latest revision, and any dated
    snapshots — and build each. Depth-driven since the tree shape is fixed
    (spec/, spec/{version}/, spec/{version}/{date}/), not content-driven."""
    spec_root = ROOT / "content" / "spec"
    if not spec_root.is_dir():
        return
    for md_path in sorted(spec_root.rglob("index.md")):
        parts = md_path.relative_to(spec_root).parent.parts
        if parts == (".",) or parts == ():
            parts = ()
        url_path = "spec/" + "/".join(parts)
        out_path = DIST / "spec" / Path(*parts) / "index.html" if parts else DIST / "spec" / "index.html"
        prompt = f"~/blygger.org/{url_path}" + ("" if url_path.endswith("/") else "/")

        if len(parts) == 0:
            title = first_heading(md_path, "Blygger Protocol — Specification Index")
            description = "Index of Blygger protocol spec versions and dated snapshots."
            rail_label, numbered_rail = "Versions", False
        elif len(parts) == 1:
            version = parts[0]
            title = first_heading(md_path, f"The Blygger Protocol — Version {version}")
            description = f"Normative specification of the Blygger protocol, version {version}."
            rail_label, numbered_rail = "Sections", True
        else:
            version, date = parts[0], parts[1]
            title = first_heading(md_path, f"The Blygger Protocol — Version {version} ({date} snapshot)")
            description = f"Blygger protocol version {version}, immutable snapshot from {date}."
            rail_label, numbered_rail = "Sections", True

        build_page(md_path, out_path, title=title, description=description,
                   prompt=prompt, rail_label=rail_label, numbered_rail=numbered_rail)


def build_notes_pages():
    """Walk content/notes/ for every sync_spec.py-generated index.md — the
    index page itself and each tn-{N}/ page. Depth-driven like build_spec_pages,
    but shallower (notes/, notes/tn-{N}/ — no dated-snapshot tier)."""
    notes_root = ROOT / "content" / "notes"
    if not notes_root.is_dir():
        return
    for md_path in sorted(notes_root.rglob("index.md")):
        parts = md_path.relative_to(notes_root).parent.parts
        if parts == (".",) or parts == ():
            parts = ()
        url_path = "notes/" + "/".join(parts)
        out_path = DIST / "notes" / Path(*parts) / "index.html" if parts else DIST / "notes" / "index.html"
        prompt = f"~/blygger.org/{url_path}" + ("" if url_path.endswith("/") else "/")

        if len(parts) == 0:
            title = first_heading(md_path, "Blygger Technical Notes")
            description = "Index of Blygger protocol technical notes — non-normative design-reasoning records."
            rail_label, numbered_rail = "Notes", False
        else:
            tn = parts[0]
            title = first_heading(md_path, f"Blygger Technical Note — {tn}")
            description = f"Blygger technical note {tn}: non-normative design-reasoning record."
            rail_label, numbered_rail = "Sections", True

        build_page(md_path, out_path, title=title, description=description,
                   prompt=prompt, rail_label=rail_label, numbered_rail=numbered_rail)


if __name__ == "__main__":
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()

    print("Building HTML...")
    # The front page (session 49): two tabs, For Publishers and For
    # Developers. It replaced overview.md, kept in drafts/front-page/.
    build_page(
        ROOT / "content" / "home.md",
        DIST / "index.html",
        title="Blygger — an AI-native, decentralized medium for writing in public",
        description="Blygger is a protocol for public writing: fragments, threads, "
                     "TK-transclusion, and versioning over static files and RSS.",
        prompt="~/blygger.org/blyg/",
        rail_label="On this page",
        numbered_rail=False,
    )
    # NOTE: written as ns/0.1.html (not ns/0.1/index.html) deliberately — the
    # namespace URI as it appears in feed xmlns attributes is exactly
    # "https://blygger.org/ns/0.1", no trailing slash, and Pages' clean-URL
    # mapping serves /ns/0.1 from ns/0.1.html with a direct 200. The
    # directory form would 308-redirect the canonical slashless spelling.
    build_page(
        ROOT / "content" / "ns" / "0.1" / "index.md",
        DIST / "ns" / "0.1.html",
        title="The blyg: XML Namespace — https://blygger.org/ns/0.1",
        description="Descriptive note on the Blygger XML namespace: what the "
                     "blyg: elements in a Blygger RSS feed mean, and where the "
                     "normative specification lives.",
        prompt="~/blygger.org/ns/0.1",
        rail_label="On this page",
        numbered_rail=False,
    )
    build_page(
        ROOT / "content" / "start" / "index.md",
        DIST / "start" / "index.html",
        title="Build a blyg — Blygger",
        description="Three ways into the Blygger medium: publish a feed you already have, "
                    "host the reference client, or build your own client from the spec.",
        prompt="~/blygger.org/start/",
        rail_label="On this page",
        numbered_rail=True,
    )
    build_page(
        ROOT / "content" / "contributors" / "index.md",
        DIST / "contributors" / "index.html",
        title="Contributors — Blygger",
        description="The people building the Blygger protocol and its reference "
                    "client, and the people building their own clients and tools.",
        prompt="~/blygger.org/contributors/",
        rail_label="On this page",
        numbered_rail=False,
    )
    build_page(
        ROOT / "content" / "glossary" / "index.md",
        DIST / "glossary" / "index.html",
        title="Glossary — Blygger",
        description="The terms used in the Blygger spec, its clients and the thicket: "
                    "blyg, origin, pin, transclusion, stub, mention and the rest.",
        prompt="~/blygger.org/glossary/",
        rail_label="On this page",
        numbered_rail=False,
    )
    # The Thicket (session 49): placeholder for a future explorer of the
    # linking structure between blygs.
    build_page(
        ROOT / "content" / "thicket" / "index.md",
        DIST / "thicket" / "index.html",
        title="The Thicket — Blygger",
        description="The thicket is the network of blygs, quoting, pinning and "
                    "forking each other. An explorer for it is coming.",
        prompt="~/blygger.org/thicket/",
        rail_label="On this page",
        numbered_rail=False,
    )
    # The ecosystem directory (session 26) — generated by sync_ecosystem.py from
    # ecosystem/projects.toml plus a live census of blygger.com's listings. Skipped
    # rather than fatal when absent, so a fresh checkout builds before the first sync.
    eco = ROOT / "content" / "ecosystem" / "index.md"
    if eco.exists():
        build_page(
            eco,
            DIST / "ecosystem" / "index.html",
            title="The Blygger ecosystem — clients, tools and integrations",
            description="Community-built Blygger clients, authoring tools, "
                        "integrations and mods, with a live census of which client "
                        "serves each blyg in the directory.",
            prompt="~/blygger.org/ecosystem/",
            rail_label="On this page",
            numbered_rail=False,
        )
    else:
        print("  (no content/ecosystem/index.md — run ./sync_ecosystem.py)")
    # The contributor guide (session 76) — generated by sync_spec.py from
    # blygger-studio/docs/where-does-it-go.md.
    guide = ROOT / "content" / "contribute" / "index.md"
    if guide.exists():
        build_page(
            guide,
            DIST / "contribute" / "index.html",
            title="Where does my change belong? — Blygger",
            description="A map for contributors: the eight places a change to a blyg "
                        "can go, from a spec question to a client of your own.",
            prompt="~/blygger.org/contribute/",
            rail_label="On this page",
            numbered_rail=False,
        )
    # The roadmap (session 40) — generated by sync_spec.py from blygger-spec's
    # ROADMAP.md, the one public list across all four repositories.
    roadmap = ROOT / "content" / "roadmap" / "index.md"
    if roadmap.exists():
        build_page(
            roadmap,
            DIST / "roadmap" / "index.html",
            title="Roadmap — Blygger",
            description="What is being worked on across the Blygger spec, the "
                        "reference client, blygger.org and blygger.com, in priority order.",
            prompt="~/blygger.org/roadmap/",
            rail_label="On this page",
            numbered_rail=False,
            transform=roadmap_filter,
        )
    # The RFC index (session 70) — generated by sync_spec.py from the blyg
    # publish map; the RFCs themselves live on blyg.blygger.org (#66).
    rfcs = ROOT / "content" / "rfcs" / "index.md"
    if rfcs.exists():
        build_page(
            rfcs,
            DIST / "rfcs" / "index.html",
            title="RFCs — Blygger",
            description="Requests for comments on Blygger: proposals published on "
                        "the official blyg with a comment period, open and closed.",
            prompt="~/blygger.org/rfcs/",
            rail_label="On this page",
            numbered_rail=False,
        )
    # Not-found page (#4). With a top-level 404.html, Cloudflare Pages answers unknown
    # paths with a real 404 instead of its SPA fallback (200 and the home page), so
    # robots.txt, llms.txt and mistyped spec URLs no longer look like real files.
    build_page(
        ROOT / "content" / "404.md",
        DIST / "404.html",
        title="Page not found — Blygger",
        description="There is no page at this address on blygger.org.",
        prompt="~/blygger.org/404",
        rail_label="On this page",
        numbered_rail=False,
    )
    build_spec_pages()
    build_notes_pages()
    # Talks (session 21) are a third genre alongside normative text and technical
    # notes: slides + full narration, built from talks/<slug>/ rather than from
    # content/, because the source is structured (slides.yaml) not prose.
    # Pre-fill SPEC_LINK so talk pages (which do not run build_page) still get
    # a real /spec/{version}/ href instead of the literal {{SPEC_LINK}} token.
    build_talks(
        DIST,
        TEMPLATE.replace("{{SPEC_LINK}}", SPEC_LINK),
        lambda md: markdown.markdown(md, extensions=EXTENSIONS),
    )

    shutil.copyfile(ROOT / "site.css", DIST / "site.css")
    print("  site.css  ->  dist/site.css")
    shutil.copyfile(ROOT / "jump-links.js", DIST / "jump-links.js")
    print("  jump-links.js  ->  dist/jump-links.js")
    shutil.copyfile(ROOT / "tabs.js", DIST / "tabs.js")
    print("  tabs.js  ->  dist/tabs.js")
    shutil.copyfile(ROOT / "roadmap-filter.js", DIST / "roadmap-filter.js")
    print("  roadmap-filter.js  ->  dist/roadmap-filter.js")
    # Conformance schemas (blygger-spec#20), synced into content/conformance/ by
    # sync_spec.py and served at their $id URLs.
    for path in copy_conformance(ROOT / "content" / "conformance", DIST / "conformance"):
        print(f"  {path.relative_to(ROOT)}")
    print("Done.")
