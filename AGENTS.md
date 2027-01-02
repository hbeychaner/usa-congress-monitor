# Engineering Guidelines

## Code style

- Professional, strongly typed, object-oriented Python (3.13). Behavior lives in classes with clear single responsibilities; avoid loose module-level functions that pass dicts around.
- Use Pydantic models for every structured value: CSV rows, API payloads, Elasticsearch documents, job payloads, config. Validate at the boundary and keep typed models inside.
- Avoid string-keyed dicts. Model fields as typed attributes, and use `StrEnum` for closed sets of values (chambers, parties, positions, kinds). Dicts are fine only when keyed by an enum or a typed identifier.
- Keep string literals to a minimum: constants, enum members, and Pydantic field aliases replace magic strings. Serialize at the edge with `model_dump(mode="json")`.
- Full type annotations on all signatures, including return types; no bare `Any` where a concrete type or Protocol exists.
- Prefer SQLAlchemy Core/ORM expressions over raw SQL strings.
- One-line comments only, and only for what the code cannot show.
- No lazy imports, and centralized configuration when contants are needed. If a constant is added or already exists in a python file and it's read as part of another task, move to a configuration class or object. 
- Prefer dependency injection anywhere possible instead of procedural code that passes parameters through multiple levels of functional depth.
- Never commit work that still has pydantic warnings or issues. Always scan for pydantic and ruff issues, and fix before committing. 
- Update the CHANGELOG, README, and other documentation if that documentation is committed to the repository before every commit. 
- Push to the remote after every commit, once the CHANGELOG and README are updated.

## Configuration and dependency injection

- Application settings live in `cdm/config` (pydantic-settings sections, `get_config()`); do not add new module-level constants to `settings.py`. Constants used by only one or two functions may stay beside them.
- Classes receive collaborators (clients, stores, config sections) through their constructors and never read config or build clients themselves.
- `cdm/container.py` (`Container`) is the composition root for scripts and workers; `cdm/backend/dependencies.py` provides FastAPI `Depends` providers. Tests inject fakes directly or override the container.
- Modified modules use the typed configuration sections and composition roots.

## Applying this guidance

These rules apply to all new and modified code.

## Search index: what exists today

Checked against the live index on 2027-01-02. Before you plan a new field or a re-index, query
the live mapping and a few terms, and correct this section when something differs.

- `documentation/opensearch_mappings.yaml` defines the indexes; `cdm/store/index_manager.py`
  applies it. Indexing only creates missing indexes; of the workers, only the older-details job
  sends mapping changes to an existing index. Otherwise run `IndexManager.update(name)`. Code
  uses the aliases `congress-{name}-read` and `congress-{name}-write`.
- Mappings are `dynamic: false`: a field missing from the YAML is stored but not searchable.
- All bill text is in one index, `congress-legislation`, with several search targets:

| Field | Holds | Use it for |
|---|---|---|
| `full_text` | Original text, stored only (`index: false`) | Display; it cannot be searched |
| `full_text.exact` | **Original words**; case and punctuation are ignored | Quoted phrases |
| `full_text.lemma` | Original words, split only at spaces, so `Act`, `ACT` and `Act);` differ | No search uses it |
| `full_text_lemma` | spaCy base forms in lower case, without spaCy's stop words and punctuation | All other text searches, and topics |
| `title`, `titles.title`, `summaries.text` | Original words, any case | Names and quoted phrases |
| `title_lemma`, `summaries.text_lemma` | Base forms | Word searches |

- The names mislead: `X.lemma` (dot) is never lemmatized, `X_lemma` (underscore) is. This holds
  for every field with a `.lemma` sub-field in the YAML.
- Quoted phrases on `full_text.lemma` were tried for #123 and dropped: patterns cost up to 15
  seconds of processor time per new phrase, and a fixed list of variants missed bills.
- Base forms took weeks to compute, but they are stored in the documents. Adding a sub-field
  needs only an [update by query](documentation/OPERATIONS_RUNBOOK.md#add-a-sub-field-to-an-existing-index),
  never new lemmas.
- `exists` on `full_text.lemma` also counts about 100,000 bills whose text is empty, mostly from
  before 1989. Count bills with text by `full_text_lemma`.
- Full text starts with the 101st Congress (1989). For earlier bills, words are found only in titles
  and summaries, so counts of a word search over time jump there without a real cause.
- The project's own stop word list applies to topics and word clouds only, never to stored
  fields or search.
- Embeddings are in separate `congress-embeddings-*` indexes and are made from titles, latest
  summaries and subjects, not from full texts.
- `congress-sponsorship` and `congress-vote-position` are empty. Sponsors are in the legislation
  documents, votes in `congress-rollcall` and `congress-house-vote`, and relations between
  members in `congress-analysis-graph`.

## Reference implementation

`cdm/ingest/voteview.py` is the pattern to follow: enums, Pydantic row and document models, a generic typed reader, and small collaborating classes.

## Workflow

- Tests: `uv run pytest -q`.
- Do not commit `planning/`, `models/`, `data/`, `logs/`, or one-off local scripts.
- Never force-push; ask before any other push that is not a plain push of committed work.
