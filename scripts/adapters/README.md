# ARS Literature Corpus Adapters

Reference adapters that produce `literature_corpus[]` entries for the ARS Material Passport. Defined by the adapter contract at [`academic-pipeline/references/adapters/overview.md`](../../academic-pipeline/references/adapters/overview.md).

## What these are

Three starting-point adapters:

- **`folder_scan.py`** — scans a directory of files, parses citation metadata from filenames.
- **`zotero.py`** — reads a Better BibTeX JSON export.
- **`obsidian.py`** — reads an Obsidian vault (frontmatter Convention A or Karpathy-style Convention B).

Each writes two files: a `passport.yaml` with `literature_corpus[]` entries, and a `rejection_log.yaml` listing whatever the adapter could not map onto a valid entry.

**These are references, not products.** If your corpus is in Zotero, Obsidian, or a plain folder, you can run these directly; if it is in Notion, Readwise, Airtable, a custom SQLite, etc., copy a reference adapter and adapt it to your source.

## Running a reference adapter

### folder_scan

```bash
python scripts/adapters/folder_scan.py \
    --input /path/to/your/pdf/folder \
    --passport /tmp/passport.yaml \
    --rejection-log /tmp/rejection_log.yaml
```

Filenames are parsed with two conventions plus a fallback: `{Family}_{Year}_{title}.{ext}`, `{Family}{Year}{title}.{ext}`, or `... {Family} ... {Year} ...`. Files whose filename cannot yield both a family and a year are rejected. Years before 1900 are not read from filenames, because a number such as the one in `IMG_1234.pdf` would be mistaken for a year. Non-ASCII filenames are rejected (Unicode support is a deferred extension). Symlinks are followed but the rejection log records the un-resolved path so collisions across subdirectories remain distinguishable.

### zotero

Export your Zotero library as **Better BibTeX JSON** (Zotero → File → Export Library → Format: BetterBibTeX JSON, with the Better BibTeX extension installed). Then:

```bash
python scripts/adapters/zotero.py \
    --input ~/zotero_export.json \
    --passport /tmp/passport.yaml \
    --rejection-log /tmp/rejection_log.yaml
```

This adapter does NOT call the Zotero Web API. If you want live sync, write your own adapter using this file as a starting point. Items missing required fields (`citation_key`, `title`, `authors`, parseable `year`, `source_pointer`) are rejected with a categorical reason; `citation_key` is read from the export's `citationKey`. Seasonal dates like `Spring 2024` are rejected as `year_unparseable`. A `citationKey` with a letter or number outside ASCII, or with an accent stored apart from its letter, is changed to ASCII; see [Keys with non-ASCII letters](#keys-with-non-ascii-letters).

### obsidian

```bash
python scripts/adapters/obsidian.py \
    --input ~/ObsidianVault \
    --passport /tmp/passport.yaml \
    --rejection-log /tmp/rejection_log.yaml
```

Files under `_templates/` and `.obsidian/` are skipped. Wikilinks (`[[other note]]`) are NOT resolved; they appear as literal text in `user_notes`. Notes with valid YAML frontmatter containing a `citekey` key use Convention A (BibTeX-style: `citekey:`, `authors:`, `year:`, `title:`); notes without frontmatter or with valid frontmatter without `citekey` fall through to Convention B (filename stem as citation_key, body without the title, authors and year lines as user_notes). Notes with malformed YAML frontmatter are rejected as `invalid_field_format` rather than silently re-classified as Convention B.

### Keys with non-ASCII letters

`citation_key` is ASCII only. When a key that Zotero or Obsidian supplies has a letter or number outside ASCII, or a combining mark of certain kinds (such as an accent stored apart from its letter), the adapter turns it into ASCII and adds a hyphen and 8 characters computed from the original key: `王2020` becomes `ref2020-6950e976` and `Müller2020` becomes `Muller2020-e3e64142`. The added part depends only on the original key, so a key stays with its work when you add or reorder items and import again, unless another item's own key comes out as exactly that text. For a shorter key, give the item an ASCII key such as `Wang2020` in Zotero or Obsidian before you cite it.

When keys share a base, the adapter gives unchanged keys first claim to it, then keys cleaned by dropping spaces and symbols or adding a leading `ref`, then folded keys, with ties resolved in input order. The `a`, `b`, ... suffixes skip the keys that other accepted records supply as-is. Two keys that both get the added part count as the same key when Unicode treats them as the same text (NFC), for example when one stores an accented letter as one character and the other as a letter plus a mark. Adding or reordering such items can move a key to another work, so give them distinct keys.

## Validating adapter output

Before using the passport in any ARS workflow:

```bash
python scripts/check_literature_corpus_schema.py \
    --passport /tmp/passport.yaml \
    --rejection-log /tmp/rejection_log.yaml
```

## How to write your own adapter

1. Read the adapter contract at [`academic-pipeline/references/adapters/overview.md`](../../academic-pipeline/references/adapters/overview.md).
2. Read the JSON schemas:
   - [`shared/contracts/passport/literature_corpus_entry.schema.json`](../../shared/contracts/passport/literature_corpus_entry.schema.json)
   - [`shared/contracts/passport/rejection_log.schema.json`](../../shared/contracts/passport/rejection_log.schema.json)
3. Copy one of `folder_scan.py` / `zotero.py` / `obsidian.py` as a starting point.
4. Change the input-reading and field-mapping code for your source.
5. Keep the output shape exactly (sorted `literature_corpus[]` by `citation_key`, always emit `rejection_log.yaml`, schema-clean entries only).
6. Set `obtained_via: "other"` and `adapter_name: "<your-adapter-name>"` on every entry you produce.
7. Reuse helpers in [`_common.py`](_common.py) where possible — `make_citation_key`, `ensure_unique_citekey`, `parse_csl_name`, `parse_semicolon_names`, `path_to_file_uri`, `write_passport`, `write_rejection_log`, `now_iso`. They encode the contract details so you do not have to re-derive them.
8. Validate: `python scripts/check_literature_corpus_schema.py --passport <your passport>`.
9. Write tests modeled on `scripts/adapters/tests/`. The conftest fixtures `clean_timestamps` and `load_yaml` make golden-output testing easy.

## Privacy reminder

`abstract` and `user_notes` can contain publisher-copyrighted material. Before sharing a passport that contains these fields publicly (e.g., in a public repo or over the web), make sure you have the right to publish that text. ARS does not enforce this — it only warns you in the schema description.

## Tests

```bash
cd <repo_root>
pytest scripts/adapters/tests/ -v
```

CI runs these on every push / PR that touches `scripts/adapters/**`, `shared/contracts/passport/**`, the adapter overview, or either of the two lint scripts.
