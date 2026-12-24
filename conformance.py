#!/usr/bin/env python3
"""
conformance.py — publish blygger-spec's conformance JSON Schemas at their $id
URLs, https://blygger.org/conformance/<version>/<name>.schema.json.

Two steps in the site's sync-then-build pipeline, one function each:

  sync_schemas(src_dir, out_dir, source_url) — sync_spec.py's step. Copies
      each of blygger-spec's conformance/schemas/schemas/*.schema.json into
      content/conformance/<version>/ byte for byte, and writes a generated
      index.json per version.
  copy_conformance(src_dir, dist_dir) — build.py's step. Copies
      content/conformance/<version>/*.json into dist/conformance/<version>/
      and writes dist/conformance/index.json listing the versions, newest
      first.

The schemas $ref each other by relative file name ("defs.schema.json#/$defs/id"),
so a version's files must be published side by side, byte for byte — bytes are
copied, never re-serialized, or the relative refs stop resolving.

Permanence rule: a published schema URL never goes away. The sync never
deletes a published file: a schema that leaves the source (moved to a newer
version, or renamed) stays served at its old $id and stays in its version's
index.json. Version directories absent from the source are never touched at
all. A schema still in the source may be corrected in place while its
version is current (session 107, Venkat; review of #8).

Invalid source files raise SchemaSyncError naming every problem, and nothing
is written — a half-published version would be worse than none. Nothing is
printed here; callers report.
"""

import json
import re
import shutil
from pathlib import Path

# An $id must be exactly the URL the file will be served at, so the version
# and file name are read straight out of it.
SCHEMA_ID_RE = re.compile(r"^https://blygger\.org/conformance/(\d+\.\d+)/([A-Za-z0-9._-]+\.schema\.json)$")
VERSION_DIR_RE = re.compile(r"^\d+\.\d+$")
INDEX_NAME = "index.json"


class SchemaSyncError(Exception):
    """One or more source schema files failed validation. The message carries
    one line per problem, each starting with the offending file's name."""


def version_key(version: str) -> tuple[int, ...]:
    """Numeric version ordering — "0.10" is newer than "0.9"."""
    return tuple(int(part) for part in version.split("."))


def _dumps(payload: dict) -> bytes:
    """The one serialization used for generated index files: indent 2, literal
    non-ASCII, a trailing newline, UTF-8."""
    return (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _write_if_changed(path: Path, data: bytes) -> bool:
    """Write `data` to `path` only when the file is missing or differs, so a
    re-run of sync_schemas is a no-op (content/ is committed; churn is noise).
    Returns whether a write happened."""
    if path.is_file() and path.read_bytes() == data:
        return False
    path.write_bytes(data)
    return True


def _read_schema(path: Path) -> tuple[dict | None, list[str]]:
    """Read and validate one schema file → (entry, problems).

    Valid means: the bytes decode as UTF-8, parse as JSON, form an object, and
    carry a string $id at https://blygger.org/conformance/<version>/<this
    file's name>. A file yields at most one problem, and every problem line
    starts with the file's name."""
    name = path.name
    data = path.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, [f"{name}: not valid UTF-8"]
    try:
        doc = json.loads(text)
    except ValueError as exc:
        return None, [f"{name}: does not parse as JSON ({exc})"]
    if not isinstance(doc, dict):
        return None, [f"{name}: top level is a {type(doc).__name__}, not an object"]
    schema_id = doc.get("$id")
    if not isinstance(schema_id, str):
        return None, [f"{name}: $id is missing or not a string"]
    m = SCHEMA_ID_RE.match(schema_id)
    if not m:
        return None, [f"{name}: $id {schema_id!r} is not of the form "
                      "https://blygger.org/conformance/<version>/<file>.schema.json"]
    if m.group(2) != name:
        return None, [f"{name}: $id names {m.group(2)!r}, not this file"]
    title = doc.get("title")
    return {"name": name, "version": m.group(1), "id": schema_id,
            "title": title if isinstance(title, str) else None, "data": data}, []


def sync_schemas(src_dir: Path, out_dir: Path, source_url: str) -> list[Path]:
    """Copy blygger-spec's *.schema.json into content/conformance/<version>/.

    Validates every candidate file first; if any fail, raises SchemaSyncError
    naming every problem and writes nothing. Then, for each version present in
    the source: writes each schema's original bytes (only when missing or
    different) and writes index.json listing every schema published in that
    version, including any the source no longer carries. Nothing is ever
    deleted, and version directories absent from the source are never
    touched. Returns the sorted paths written; a second identical run
    returns [].
    """
    if not src_dir.is_dir():
        return []
    entries: list[dict] = []
    problems: list[str] = []
    for path in sorted((p for p in src_dir.iterdir()
                        if p.is_file() and p.name.endswith(".schema.json")),
                       key=lambda p: p.name):
        entry, file_problems = _read_schema(path)
        problems.extend(file_problems)
        if entry:
            entries.append(entry)
    if problems:
        raise SchemaSyncError("\n".join(problems))

    by_version: dict[str, list[dict]] = {}
    for entry in entries:
        by_version.setdefault(entry["version"], []).append(entry)

    changed: list[Path] = []
    for version in sorted(by_version, key=version_key):
        version_dir = out_dir / version
        version_dir.mkdir(parents=True, exist_ok=True)
        listed = {entry["name"]: entry for entry in by_version[version]}
        for entry in sorted(by_version[version], key=lambda e: e["name"]):
            if _write_if_changed(version_dir / entry["name"], entry["data"]):
                changed.append(version_dir / entry["name"])
        # A schema published earlier and since gone from the source is kept,
        # and stays listed (read back from its published bytes).
        for kept in sorted(version_dir.glob("*.schema.json"), key=lambda p: p.name):
            if kept.name not in listed:
                entry, _ = _read_schema(kept)
                listed[kept.name] = entry or {"name": kept.name, "id": None, "title": None}
        index = {
            "version": version,
            "source": source_url,
            "schemas": [
                {"file": e["name"], "$id": e["id"], "title": e["title"]}
                for e in sorted(listed.values(), key=lambda e: e["name"])
            ],
        }
        if _write_if_changed(version_dir / INDEX_NAME, _dumps(index)):
            changed.append(version_dir / INDEX_NAME)
    return sorted(changed, key=str)


def copy_conformance(src_dir: Path, dist_dir: Path) -> list[Path]:
    r"""Copy content/conformance/<version>/*.json into dist/conformance/.

    Only immediate subdirectories named as bare versions (^\d+\.\d+$) are
    considered, and within them only the *.json files directly inside;
    everything else is ignored. Writes dist_dir/index.json listing the
    versions newest first, skipped when there are none. Copies are
    unconditional — build.py wipes dist/ on every build, so change detection
    would buy nothing. Returns the sorted paths written."""
    if not src_dir.is_dir():
        return []
    versions: list[str] = []
    written: list[Path] = []
    for child in sorted(src_dir.iterdir(), key=lambda p: p.name):
        if not (child.is_dir() and VERSION_DIR_RE.match(child.name)):
            continue
        versions.append(child.name)
        (dist_dir / child.name).mkdir(parents=True, exist_ok=True)
        for json_file in sorted(child.iterdir(), key=lambda p: p.name):
            if not (json_file.is_file() and json_file.name.endswith(".json")):
                continue
            dest = dist_dir / child.name / json_file.name
            shutil.copyfile(json_file, dest)
            written.append(dest)
    if not versions:
        return []  # no versions → no index.json either
    index_path = dist_dir / INDEX_NAME
    index_path.write_bytes(_dumps({"versions": sorted(versions, key=version_key, reverse=True)}))
    written.append(index_path)
    return sorted(written, key=str)
