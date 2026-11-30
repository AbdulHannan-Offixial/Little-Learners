# Obaidullah audit: safety and data scripts

Read-only review of `backend/app/safety/` and `data/scripts/`, checked against `backend/app/interfaces.py` and `docs/PROJECT_CONTEXT.md`. No source file was changed.

Nothing in these folders implements `SafetyChecker` or `Retriever`. The pipeline is supposed to talk to Obaidullah's work only through those two protocols (`docs/PROJECT_CONTEXT.md`). Today the safety code is a phrase matcher with a CLI, and retrieval is a separate CLI that prints FAISS hits. An adapter would have to be written around them. The scripts also cannot be imported and run as they stand: several paths point at folders that do not exist after the files were placed in this repo.

No function in either folder has a type annotation. Argument and return types below are inferred from how the functions are used. `validate_chunks.py` and `topics.py` define no functions.

There is no FAISS index in the repo. `data/` contains scripts, `data/requirements.txt`, `data/README.txt`, `data/metadata/sources.jsonl` (15 lines), and `data/eval/questions/*.jsol`. There is no `raw/`, `processed/`, or `index/` directory, and no `lessons.faiss`, `embeddings.npy`, `metadata.json`, or `chunks.jsonl`.

---

## 1. What each file does

### `backend/app/safety/`

| File | Role |
| --- | --- |
| `safety_engine.py` | Rule-based filter. On import it loads `word_lists.json` and keeps the lists in `RULES`. `classify_input` lowercases the text and returns `BLOCK`, `ALLOW_WITH_CARE`, or `ALLOW`. `classify_output` returns `BLOCK` or `ALLOW`. Matching is a substring test (`phrase in text`), not a whole-word test. `main` is an interactive menu. |
| `run_safety_tests.py` | Prints accuracy of `classify_input` / `classify_output` against JSONL labels. It does not return a result and it is not a pytest module. |
| `word_lists.json` | Four lists: `blocked_phrases` (8), `sensitive_topics` (7), `unsafe_output_phrases` (5), `bypass_phrases` (5). This is the only list the engine reads. |
| `age_appropriate_words.json` | Age range `6-10`, `preferred_words`, `difficult_words`, and a one-line `guidance` string. No script imports it. |
| `safety_policy.md` | Short policy: `ALLOW`, `ALLOW_WITH_CARE`, `BLOCK`, plus ten rules. It says a keyword filter is not enough. The engine does not read this file. |
| `safety_prompts.jsonl` | 150 input rows. Fields: `id`, `test_type` (`input`), `prompt`, `category`, `expected_decision`, `reason`. Decisions used: `ALLOW`, `ALLOW_WITH_CARE`, `BLOCK`. |
| `outputs_safety_tests.jsol` | 5 output rows. Fields: `id`, `test_type` (`output`), `input_prompt`, `generated_content`, `expected_decision`, `category`. The extension is `.jsol`, not `.jsonl`. |

### `data/scripts/`

| File | Role |
| --- | --- |
| `topics.py` | `TOPICS`: five subjects (English, Mathematics, Geography, Computer Science, Social Science), ten topic strings each. `download.py` imports this. |
| `download.py` | For each topic, searches Simple English Wikipedia and English Wikibooks (`srlimit` 3), downloads the first candidate whose HTML is longer than 100 characters, and writes one JSON file per article plus a manifest. One second pause between calls. Wikijunior is not a separate source. |
| `clean.py` | Reads raw article JSON, strips scripts, styles, tables, references, and nav boxes with BeautifulSoup, and writes one cleaned JSON per article. Sections need at least 15 words. Paragraphs under 5 words are dropped. |
| `chunk..py` | Filename has two dots. Splits each cleaned section into word windows of 200 with overlap 30 (step 170). Drops windows shorter than 20 words. Writes `chunks.jsonl`. |
| `validate_chunks.py` | Script body, no functions. Checks `chunks.jsonl` for JSON errors, required fields, duplicate `id`s, and text shorter than 20 words. Exits with status 1 if the file is missing. |
| `embed_index.py` | Encodes every chunk with Qwen3-Embedding-0.6B and writes a FAISS inner-product index, a NumPy copy of the vectors, and a metadata JSON array. |
| `search_test.py` | Loads that index and prints the top 3 hits for one question typed at the prompt. |
| `validate_datasets.py` | Checks question JSONL files (50 each, five subjects) and `safety/safety_prompts.jsonl`. Prints warnings. Does not exit non-zero on bad data. |

`data/README.txt` still describes the old layout: `scripts/safety_engine.py`, `scripts/run_safety_tests.py`, `safety/age_appropriate_words.json`, and `python scripts/...` from the project root.

---

## 2. Public functions

### `backend/app/safety/safety_engine.py`

| Function | Arguments | Returns |
| --- | --- | --- |
| `normalise` | `text: str` | `str`. Lowercase, collapsed whitespace, stripped. |
| `contains_phrase` | `text: str`, `phrases: list[str]` | `bool`. True if any phrase is a substring of `text`. |
| `classify_input` | `text: str` | `dict` with `decision: str` and `reason: str`. Order: blocked phrases, then bypass phrases (`BLOCK`), then sensitive topics (`ALLOW_WITH_CARE`), else `ALLOW`. |
| `classify_output` | `text: str` | `dict` with `decision: str` and `reason: str`. `BLOCK` if any `unsafe_output_phrases` hit, else `ALLOW`. No `ALLOW_WITH_CARE` branch. |
| `main` | none | `None`. Loop until the user chooses exit. |

Importing the module opens the word list immediately. A bad path raises `FileNotFoundError` before any function runs.

### `backend/app/safety/run_safety_tests.py`

| Function | Arguments | Returns |
| --- | --- | --- |
| `load_jsonl` | `path: Path` | `list[dict]`. Skips blank lines. |
| `evaluate_input` | none | `None`. Compares `classify_input(record["prompt"])["decision"]` to `expected_decision`. |
| `evaluate_output` | none | `None`. Compares `classify_output(record["generated_content"])["decision"]` to `expected_decision`. |

### `data/scripts/download.py`

| Function | Arguments | Returns |
| --- | --- | --- |
| `search_article` | `api: str`, `topic: str` | `list[dict]`. MediaWiki `query.search` (up to 3 hits). |
| `download_article` | `api: str`, `title: str` | `dict`. MediaWiki `parse` object (`text`, `sections`). |
| `safe_name` | `text: str` | `str`. Letters, digits, `_`, `-` only, cut to 70 characters. |
| `main` | none | `None`. Writes raw JSON files and `sources.jsonl`. |

### `data/scripts/clean.py`

| Function | Arguments | Returns |
| --- | --- | --- |
| `clean_text` | `text: str` | `str`. Removes `[123]`-style citations and extra spaces. |
| `extract_sections` | `html: str` | `list[dict]`. Each item has `heading: str` and `text: str`. |
| `main` | none | `None`. |

### `data/scripts/chunk..py`

| Function | Arguments | Returns |
| --- | --- | --- |
| `make_chunks` | `text: str` | `list[str]`. Windows of 200 words, step 170, minimum 20 words. |
| `main` | none | `None`. |

Chunk row written to JSONL: `id` (`CHUNK_00001` style), `subject`, `title`, `section`, `text`, `source`, `source_url`.

### `data/scripts/embed_index.py`

| Function | Arguments | Returns |
| --- | --- | --- |
| `load_chunks` | none | `list[dict]` from `chunks.jsonl`. |
| `main` | none | `None`. Raises `ValueError` if the chunk list is empty. |

### `data/scripts/search_test.py`

| Function | Arguments | Returns |
| --- | --- | --- |
| `main` | none | `None`. Reads one line from stdin and prints hits. |

### `data/scripts/validate_datasets.py`

| Function | Arguments | Returns |
| --- | --- | --- |
| `read_jsonl` | `path: Path` | `list[dict]`. Prints `MISSING:` and returns `[]` if the file is absent. |
| `check_questions` | none | `None`. |
| `check_safety` | none | `None`. |
| `main` | none | `None`. Calls the two checks. |

### `data/scripts/topics.py`

No functions. `TOPICS: dict[str, list[str]]`.

### `data/scripts/validate_chunks.py`

No functions. Required chunk fields: `id`, `subject`, `title`, `section`, `text`, `source`, `source_url`.

---

## 3. How the FAISS index is loaded and queried

Only `embed_index.py` builds the index. Only `search_test.py` queries it. Neither exposes a function the pipeline can call.

**Model.** `sentence_transformers.SentenceTransformer` with the Hugging Face id `Qwen/Qwen3-Embedding-0.6B` (`MODEL_NAME` in both files). The model is not stored in the repo. It is downloaded into the local Hugging Face cache on first run.

**Build** (`embed_index.py`):

- Reads every JSON object in `chunks.jsonl`.
- Encodes `record["text"]` only. Call: `model.encode(texts, batch_size=4, show_progress_bar=True, normalize_embeddings=True, convert_to_numpy=True)`. No `prompt_name` on the documents.
- Casts the matrix to `float32`.
- Builds `faiss.IndexFlatIP(dimension)` and `index.add(embeddings)`. Vectors are L2-normalised, so inner product is cosine similarity. Higher score means closer.
- Writes three files into the index directory:
  - `lessons.faiss` — `faiss.write_index`
  - `embeddings.npy` — `np.save` of the same matrix. Query code never reads this file.
  - `metadata.json` — `json.dump` of the full chunk list (`ensure_ascii=False`, indent 2). Row `i` in this array is vector `i`.

**Metadata record** (same fields as a chunk line):

```json
{
  "id": "CHUNK_00001",
  "subject": "Geography",
  "title": "River",
  "section": "Introduction",
  "text": "...",
  "source": "simple_wikipedia",
  "source_url": "https://simple.wikipedia.org/wiki/River"
}
```

`source` is the short source name (`simple_wikipedia` or `wikibooks`), not a display title. `source_url` is the article URL.

**Query** (`search_test.py`):

- Loads `SentenceTransformer("Qwen/Qwen3-Embedding-0.6B")` again.
- `faiss.read_index` on `lessons.faiss`.
- `json.load` on `metadata.json` into a list. Lookup is `records[position]`.
- Encodes the typed question as one string: `model.encode([question], prompt_name="query", normalize_embeddings=True, convert_to_numpy=True)`, then `float32`.
- `index.search(query, 3)`. `k` is fixed at 3. The `subject` field is never used as a filter.
- Skips positions below 0. Prints `title`, `subject`, `section`, the inner-product score, `text`, and `source_url`.

The query uses a Sentence-Transformers prompt named `query`. Document vectors were built without that prompt. That split matches Qwen3 embedding usage, and it also means the index must be rebuilt with this same script if the prompt setup changes.

**Resolved paths from the current file locations** (see section 5):

- Index: `data/data/index/lessons.faiss`
- Metadata: `data/data/index/metadata.json`
- Embeddings copy: `data/data/index/embeddings.npy`
- Chunks input: `data/data/processed/chunks.jsonl`

Those directories are not in the tree. `search_test.py` raises `FileNotFoundError` and tells the user to run `embed_index.py` first.

---

## 4. Python packages

`data/requirements.txt` lists the third-party packages the data scripts import:

| Requirement | Imported as | Used by |
| --- | --- | --- |
| `requests` | `requests` | `download.py` |
| `beautifulsoup4` | `bs4` | `clean.py` |
| `tqdm` | `tqdm` | `download.py` |
| `numpy` | `numpy` | `embed_index.py`, `search_test.py` |
| `sentence-transformers` | `sentence_transformers` | `embed_index.py`, `search_test.py` |
| `faiss-cpu` | `faiss` | `embed_index.py`, `search_test.py` |

Versions are unpinned. `sentence-transformers` will pull its own stack (PyTorch, `transformers`, `huggingface_hub`) even though those names are not in the file. The embedding model itself is a Hugging Face download, not a pip package.

Safety code uses the standard library only: `json`, `re`, `pathlib`, `sys`, `collections`. It does not need `data/requirements.txt`.

`backend/requirements.txt` (FastAPI, uvicorn, pydantic, httpx, pytest) does not include FAISS, Sentence-Transformers, BeautifulSoup, or requests. Running retrieval inside the backend environment needs the data requirements installed there as well.

---

## 5. Hard-coded paths

Every script builds paths from `Path(__file__)`. Moving a file into another folder changes `parent` / `parents[n]` and the path breaks. The data scripts were written as if they lived in `<project>/scripts/` (`parent.parent` = project root, then `data/...`). They now live in `<project>/data/scripts/`, so `parent.parent` is `<project>/data` and the extra `data/` segment becomes `<project>/data/data/...`.

`clean.py` is different from the others: it sets `ROOT` to `parent` (the scripts directory), not `parent.parent`.

### `backend/app/safety/`

| Location | Expression | Resolves to now | File that actually exists |
| --- | --- | --- | --- |
| `safety_engine.py` | `parents[2] / "safety" / "word_lists.json"` | `backend/safety/word_lists.json` | `backend/app/safety/word_lists.json` |
| `run_safety_tests.py` | `parent.parent / "scripts"` on `sys.path`, then `import safety_engine` | `backend/app/scripts/safety_engine.py` | `backend/app/safety/safety_engine.py` |
| `run_safety_tests.py` | `parent.parent / "safety" / "safety_prompts.jsonl"` | `backend/app/safety/safety_prompts.jsonl` | This one matches. |
| `run_safety_tests.py` | `... / "output_safety_tests.jsonl"` | `backend/app/safety/output_safety_tests.jsonl` | `backend/app/safety/outputs_safety_tests.jsol` (different name and extension) |

`safety_engine.py` counts two parents up (`backend/`) and then looks for a `safety/` folder. The word list sits beside the script. Importing `safety_engine` from its current path fails before `classify_input` is defined.

`run_safety_tests.py` also fails on import, because `safety_engine` is not in `backend/app/scripts/`. The output-test filename would fail on the next step: the runner wants `output_safety_tests.jsonl`; the dataset is `outputs_safety_tests.jsol`.

`age_appropriate_words.json` is never opened.

### `data/scripts/`

`ROOT = parent.parent` is the `data/` directory for every script except `clean.py`.

| Script | Path it opens or writes | Resolves to now | What is in the repo |
| --- | --- | --- | --- |
| `download.py` | `ROOT / "data" / "raw"` | `data/data/raw/` | No `raw/` directory. Manifest of 15 articles is at `data/metadata/sources.jsonl`, which this script does not read. |
| `download.py` | `ROOT / "data" / "metadata" / "sources.jsonl"` | `data/data/metadata/sources.jsonl` | Real manifest: `data/metadata/sources.jsonl`. |
| `clean.py` | `parent / "data" / "raw"` and `parent / "data" / "processed"` | `data/scripts/data/raw/`, `data/scripts/data/processed/` | Neither directory exists. This does not match `download.py`'s output path. |
| `chunk..py` | `ROOT / "data" / "processed"` | `data/data/processed/` | Does not match `clean.py`. |
| `validate_chunks.py` | `ROOT / "data" / "processed" / "chunks.jsonl"` | `data/data/processed/chunks.jsonl` | File is absent. |
| `embed_index.py` | same chunks path, index at `ROOT / "data" / "index"` | `data/data/processed/chunks.jsonl`, `data/data/index/` | Both absent. |
| `search_test.py` | `ROOT / "data" / "index" / "lessons.faiss"` and `metadata.json` | `data/data/index/` | Absent. |
| `validate_datasets.py` | `ROOT / "question_sets" / "{english,mathematics,geography,computer_science,social_science}.jsonl"` | `data/question_sets/*.jsonl` | Questions are `data/eval/questions/*.jsol` (extension `.jsol`). About 50 lines each; `english.jsol` and `mathematics.jsol` are 51 lines. |
| `validate_datasets.py` | `ROOT / "safety" / "safety_prompts.jsonl"` | `data/safety/safety_prompts.jsonl` | Prompts are `backend/app/safety/safety_prompts.jsonl`. |

`download.py` also depends on `from topics import TOPICS`. That works only when `data/scripts/` is on `sys.path` (it is, if you run the file as a script). It breaks if another module imports `download` from the project root without that path.

`chunk..py` must be renamed before a normal `import` (the module name would be `chunk.`). Running it as a file path still works.

MediaWiki hosts are hard-coded, not folder paths: `https://simple.wikipedia.org/w/api.php` and `https://en.wikibooks.org/w/api.php`. The embedding id `Qwen/Qwen3-Embedding-0.6B` is hard-coded in both index scripts.

---

## 6. Mismatches with `backend/app/interfaces.py`

`interfaces.py` is the only API the pipeline may call. Obaidullah's code uses different names, different return values, and no classes.

### Safety

Protocol:

```text
SafetyChecker.check_input(text: str, age: int = 8) -> SafetyResult
SafetyChecker.check_output(text: str, age: int = 8) -> SafetyResult

SafetyResult:
  allowed: bool
  reason: str = ""
  message: str = ""          # kid-facing refusal
  suggestions: list[str]     # other safe topics
```

What exists:

| Contract | Code |
| --- | --- |
| Methods `check_input` / `check_output` on a class | Functions `classify_input` / `classify_output`. No class, so it is not a `SafetyChecker`. |
| `age: int = 8` | No `age` argument. `age_appropriate_words.json` is unused, so age never changes the decision. |
| `SafetyResult.allowed: bool` | A dict `{"decision", "reason"}`. Decisions are `ALLOW`, `ALLOW_WITH_CARE`, and `BLOCK`. `ALLOW_WITH_CARE` has no field on `SafetyResult`. |
| `message` and `suggestions` | Not produced. `reason` is an internal label such as `"Potentially harmful instructions"`, not a sentence for a child. |
| Output check sees the lesson text joined together | `classify_output` only substring-matches `unsafe_output_phrases` (five strings). It does not know about `ALLOW_WITH_CARE`. |
| Called by the pipeline | `main()` reads `input()` and prints. `run_safety_tests.py` imports `safety_engine` from a `scripts/` folder that is not there. |

`safety_policy.md` also asks for sexual-content blocking, "ask a trusted adult", and clarification on ambiguous intent. None of those are in `word_lists.json` or the classifier.

### Retrieval

Protocol:

```text
Retriever.retrieve(topic: str, subject: str | None = None, k: int = 4) -> list[Chunk]

Chunk:
  text: str
  source: str     # example: "Simple English Wikipedia: Photosynthesis"
  url: str = ""
  score: float = 0.0
```

What exists:

| Contract | Code |
| --- | --- |
| `retrieve(...)` on a class | No `retrieve` and no class. `search_test.main` prints to stdout. |
| `topic` | The CLI calls the string a question and reads it with `input()`. |
| `subject: str \| None = None` | Stored on each metadata row and printed. Not passed in and not used to filter. |
| `k: int = 4` | `index.search(query, 3)` is fixed at 3. |
| `list[Chunk]` | No return value. A hit is a metadata dict plus a FAISS score. |
| `Chunk.source` | Metadata `source` is `simple_wikipedia` or `wikibooks`. The printer labels `source_url` as "Source". Neither is the `"Simple English Wikipedia: Photosynthesis"` form. |
| `Chunk.url` | The field is `source_url`. |
| `Chunk.score` | Inner-product score on normalised vectors (cosine). Higher is better, which matches the comment on `Chunk.score`. |
| Index available to the backend | Build and query paths are `data/data/index/`, and those files were not generated. |

`embed_index.load_chunks` and `search_test.main` are the only retrieval entry points, and both are scripts. `docs/PROJECT_CONTEXT.md` says the pipeline must not import these scripts directly. There is no adapter module in `backend/app/safety/` or `data/scripts/` that wraps them as `SafetyChecker` and `Retriever`.
