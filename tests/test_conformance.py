#!/usr/bin/env python3
"""Tests for conformance.py. Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

# The module under test sits at the repo root, one level above this file.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import conformance  # noqa: E402  (the import must follow the sys.path fixup)

SOURCE_URL = "https://github.com/blygger/blygger-spec/tree/main/conformance/schemas/schemas"

# A schema that $refs its sibling by relative file name, as the real ones do.
ITEM_SCHEMA = (
    '{\n'
    '  "$schema": "https://json-schema.org/draft/2020-12/schema",\n'
    '  "$id": "https://blygger.org/conformance/0.3/item.schema.json",\n'
    '  "title": "Blygger item — one entry in a feed",\n'
    '  "type": "object",\n'
    '  "properties": {\n'
    '    "id": {"$ref": "defs.schema.json#/$defs/id"}\n'
    '  }\n'
    '}\n'
)

# Unusual whitespace (a space before one colon, none after another, trailing
# spaces after the closing brace) and key order ($id last, not first), plus
# non-ASCII text — the published bytes must be the source bytes, never a
# re-serialization. No top-level title, so its index entry must read null.
DEFS_SCHEMA = (
    '{\n'
    '  "properties" : {\n'
    '    "summary": {"type": "string",\n'
    '      "description": "a one-line summary — the author’s words, never the client’s"},\n'
    '    "lang": {"type": "string", "description": "BCP 47 tag, e.g. fr-CA"}},\n'
    '  "$id":"https://blygger.org/conformance/0.3/defs.schema.json"\n'
    '}  \n'
)


def schema_text(file_name: str, version: str, title: str | None = None) -> str:
    """A minimal valid schema, for tests that don't care about the bytes."""
    doc = {"$id": f"https://blygger.org/conformance/{version}/{file_name}"}
    if title is not None:
        doc["title"] = title
    return json.dumps(doc) + "\n"


def write(path: Path, content: str | bytes) -> None:
    """Create parents and write str as UTF-8 (or bytes verbatim)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)


def expected_index(version: str, schemas: list[dict]) -> bytes:
    """The exact bytes a version's index.json must carry."""
    return (json.dumps({"version": version, "source": SOURCE_URL, "schemas": schemas},
                       indent=2, ensure_ascii=False) + "\n").encode("utf-8")


class SyncSchemasTests(unittest.TestCase):
    """sync_schemas: validation, byte-for-byte publication, permanence."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.src = self.tmp / "blygger-spec" / "conformance" / "schemas" / "schemas"
        self.out = self.tmp / "content" / "conformance"

    def test_happy_path(self):
        write(self.src / "item.schema.json", ITEM_SCHEMA)
        write(self.src / "defs.schema.json", DEFS_SCHEMA)
        changed = conformance.sync_schemas(self.src, self.out, SOURCE_URL)
        self.assertEqual(changed, sorted([
            self.out / "0.3" / "defs.schema.json",
            self.out / "0.3" / "index.json",
            self.out / "0.3" / "item.schema.json",
        ], key=str))
        # Schemas are published byte for byte — never re-serialized.
        self.assertEqual((self.out / "0.3" / "item.schema.json").read_bytes(), ITEM_SCHEMA.encode("utf-8"))
        self.assertEqual((self.out / "0.3" / "defs.schema.json").read_bytes(), DEFS_SCHEMA.encode("utf-8"))
        # index.json: exactly the specified shape, schemas sorted by file,
        # null title for the schema without one.
        self.assertEqual(
            (self.out / "0.3" / "index.json").read_bytes(),
            expected_index("0.3", [
                {"file": "defs.schema.json",
                 "$id": "https://blygger.org/conformance/0.3/defs.schema.json",
                 "title": None},
                {"file": "item.schema.json",
                 "$id": "https://blygger.org/conformance/0.3/item.schema.json",
                 "title": "Blygger item — one entry in a feed"},
            ]))
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["0.3"])

    def test_second_run_is_a_no_op(self):
        write(self.src / "item.schema.json", ITEM_SCHEMA)
        write(self.src / "defs.schema.json", DEFS_SCHEMA)
        self.assertEqual(len(conformance.sync_schemas(self.src, self.out, SOURCE_URL)), 3)
        before = {p: p.read_bytes() for p in self.out.rglob("*") if p.is_file()}
        self.assertEqual(conformance.sync_schemas(self.src, self.out, SOURCE_URL), [])
        self.assertEqual({p: p.read_bytes() for p in self.out.rglob("*") if p.is_file()}, before)

    def test_removed_schema_kept_and_old_version_untouched(self):
        for name in ("advisory", "defs", "item", "manifest"):
            write(self.src / f"{name}.schema.json", schema_text(f"{name}.schema.json", "0.3", f"Blygger {name}"))
        conformance.sync_schemas(self.src, self.out, SOURCE_URL)
        # A previously published version, carrying a file that would count as
        # stale if 0.2 were still managed — it must be left byte-for-byte alone.
        old = self.out / "0.2"
        write(old / "defs.schema.json", '{"$id": "https://blygger.org/conformance/0.2/defs.schema.json"}')
        write(old / "ghost.schema.json", '{"$id": "https://blygger.org/conformance/0.2/ghost.schema.json"}')
        write(old / "index.json", '{"version": "0.2"}')
        old_before = {p.name: p.read_bytes() for p in old.iterdir()}
        published = (self.out / "0.3" / "manifest.schema.json").read_bytes()
        (self.src / "manifest.schema.json").unlink()
        changed = conformance.sync_schemas(self.src, self.out, SOURCE_URL)
        # A published schema URL never goes away: the file the source dropped
        # stays, byte for byte, and stays in the index. Nothing changes.
        self.assertEqual(changed, [])
        self.assertEqual((self.out / "0.3" / "manifest.schema.json").read_bytes(), published)
        for name in ("advisory", "defs", "item"):
            self.assertTrue((self.out / "0.3" / f"{name}.schema.json").is_file())
        index = json.loads((self.out / "0.3" / "index.json").read_text("utf-8"))
        self.assertEqual([s["file"] for s in index["schemas"]],
                         ["advisory.schema.json", "defs.schema.json", "item.schema.json",
                          "manifest.schema.json"])
        manifest_row = index["schemas"][-1]
        self.assertEqual(manifest_row["$id"], "https://blygger.org/conformance/0.3/manifest.schema.json")
        self.assertEqual(manifest_row["title"], "Blygger manifest")
        self.assertEqual({p.name: p.read_bytes() for p in old.iterdir()}, old_before)

    def test_version_bump_leaves_old_version_alone(self):
        write(self.src / "item.schema.json", ITEM_SCHEMA)
        write(self.src / "defs.schema.json", DEFS_SCHEMA)
        conformance.sync_schemas(self.src, self.out, SOURCE_URL)
        v03 = {p.name: p.read_bytes() for p in (self.out / "0.3").iterdir()}
        # blygger-spec moves its $ids to /0.4/; same file names, new version.
        write(self.src / "item.schema.json", schema_text("item.schema.json", "0.4", "Blygger item"))
        write(self.src / "defs.schema.json", schema_text("defs.schema.json", "0.4"))
        changed = conformance.sync_schemas(self.src, self.out, SOURCE_URL)
        self.assertEqual(changed, sorted([
            self.out / "0.4" / "defs.schema.json",
            self.out / "0.4" / "index.json",
            self.out / "0.4" / "item.schema.json",
        ], key=str))
        # 0.3/ is frozen exactly as published.
        self.assertEqual({p.name: p.read_bytes() for p in (self.out / "0.3").iterdir()}, v03)
        self.assertEqual(
            (self.out / "0.4" / "index.json").read_bytes(),
            expected_index("0.4", [
                {"file": "defs.schema.json",
                 "$id": "https://blygger.org/conformance/0.4/defs.schema.json",
                 "title": None},
                {"file": "item.schema.json",
                 "$id": "https://blygger.org/conformance/0.4/item.schema.json",
                 "title": "Blygger item"},
            ]))

    def test_all_problems_reported_and_nothing_written(self):
        write(self.src / "good.schema.json", schema_text("good.schema.json", "0.3", "Good"))
        write(self.src / "wronghost.schema.json", '{"$id": "https://example.com/conformance/0.3/wronghost.schema.json"}')
        write(self.src / "wrongname.schema.json", '{"$id": "https://blygger.org/conformance/0.3/othername.schema.json"}')
        write(self.src / "brokenjson.schema.json", '{"$id": ')
        write(self.src / "array.schema.json", "[1, 2, 3]")
        write(self.src / "noid.schema.json", '{"title": "no $id here"}')
        with self.assertRaises(conformance.SchemaSyncError) as cm:
            conformance.sync_schemas(self.src, self.out, SOURCE_URL)
        lines = str(cm.exception).splitlines()
        bad = {"wronghost.schema.json", "wrongname.schema.json", "brokenjson.schema.json",
               "array.schema.json", "noid.schema.json"}
        self.assertEqual(len(lines), len(bad))
        self.assertEqual({line.split(":", 1)[0] for line in lines}, bad)
        self.assertNotIn("good.schema.json", str(cm.exception))
        # Nothing was written — out_dir was never created.
        self.assertFalse(self.out.exists())

    def test_invalid_utf8_reported(self):
        write(self.src / "binary.schema.json",
              b'{"$id": "https://blygger.org/conformance/0.3/binary.schema.json", "title": "\xff\xfe"}')
        with self.assertRaises(conformance.SchemaSyncError) as cm:
            conformance.sync_schemas(self.src, self.out, SOURCE_URL)
        self.assertIn("binary.schema.json", str(cm.exception))
        self.assertFalse(self.out.exists())

    def test_ignores_non_schema_files_and_subdirectories(self):
        write(self.src / "README.md", "The schemas live in this directory.")
        write(self.src / "generated.json", '{"$id": "https://blygger.org/conformance/0.3/generated.json"}')
        write(self.src / "nested" / "hidden.schema.json", schema_text("hidden.schema.json", "0.3"))
        self.assertEqual(conformance.sync_schemas(self.src, self.out, SOURCE_URL), [])
        self.assertFalse(self.out.exists())

    def test_missing_source_directory(self):
        # Both functions are silent no-ops without a source tree, so a fresh
        # checkout syncs and builds before blygger-spec is present.
        self.assertEqual(conformance.sync_schemas(self.tmp / "nowhere", self.out, SOURCE_URL), [])
        self.assertEqual(conformance.copy_conformance(self.tmp / "nowhere", self.tmp / "dist"), [])


class CopyConformanceTests(unittest.TestCase):
    """copy_conformance: version directories only, *.json only, newest-first index."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.src = self.tmp / "content" / "conformance"
        self.dist = self.tmp / "dist" / "conformance"

    def test_copies_only_version_directories_json_files(self):
        write(self.src / "0.3" / "item.schema.json", ITEM_SCHEMA)
        write(self.src / "0.3" / "defs.schema.json", DEFS_SCHEMA)
        write(self.src / "0.3" / "index.json", '{"version": "0.3", "schemas": []}')
        write(self.src / "0.3" / "notes.txt", "not a JSON file")
        write(self.src / "0.9" / "index.json", '{"version": "0.9"}')
        write(self.src / "0.10" / "index.json", '{"version": "0.10"}')
        write(self.src / "drafts" / "wip.schema.json", "a draft, not a published schema")
        write(self.src / "stray.json", '{"loose": true}')
        written = conformance.copy_conformance(self.src, self.dist)
        self.assertEqual(written, sorted([
            self.dist / "0.10" / "index.json",
            self.dist / "0.3" / "defs.schema.json",
            self.dist / "0.3" / "index.json",
            self.dist / "0.3" / "item.schema.json",
            self.dist / "0.9" / "index.json",
            self.dist / "index.json",
        ], key=str))
        # Copies are byte for byte.
        self.assertEqual((self.dist / "0.3" / "item.schema.json").read_bytes(), ITEM_SCHEMA.encode("utf-8"))
        self.assertEqual((self.dist / "0.3" / "defs.schema.json").read_bytes(), DEFS_SCHEMA.encode("utf-8"))
        # Non-JSON files, non-version directories and loose files are ignored.
        self.assertFalse((self.dist / "0.3" / "notes.txt").exists())
        self.assertFalse((self.dist / "drafts").exists())
        self.assertFalse((self.dist / "stray.json").exists())
        self.assertEqual(sorted(p.name for p in self.dist.iterdir()),
                         ["0.10", "0.3", "0.9", "index.json"])
        # The version index, newest first by numeric comparison.
        expected = (json.dumps({"versions": ["0.10", "0.9", "0.3"]},
                               indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        self.assertEqual((self.dist / "index.json").read_bytes(), expected)

    def test_no_versions_writes_nothing(self):
        write(self.src / "drafts" / "wip.json", "{}")
        self.assertEqual(conformance.copy_conformance(self.src, self.dist), [])
        self.assertFalse(self.dist.exists())

    def test_missing_source_directory(self):
        self.assertEqual(conformance.copy_conformance(self.tmp / "nowhere", self.dist), [])
        self.assertFalse(self.dist.exists())


if __name__ == "__main__":
    unittest.main()
