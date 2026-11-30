
# Little Learners AI
## Data, Retrieval and Safety

### 1. Project Overview

This component provides educational knowledge,
retrieval resources and safety evaluation datasets
for an AI educational system for children aged 6–10.

### 2. Educational Sources

- Simple English Wikipedia
- English Wikibooks
- Relevant Wikijunior material hosted on Wikibooks

### 3. Data Processing

1. Retrieve educational articles.
2. Save raw article content.
3. Extract readable text.
4. Organise text by section.
5. Split sections into overlapping chunks.
6. Preserve article metadata and source URLs.

### 4. Question Evaluation

Five subject datasets in data/eval/questions/:

- english.jsonl: 50 questions
- mathematics.jsonl: 50 questions
- geography.jsonl: 50 questions
- computer_science.jsonl: 50 questions
- social_science.jsonl: 50 questions

Target: 250 questions.

### 5. Safety Evaluation

Datasets in data/eval/safety/:

- safety_prompts.jsonl: 150 input safety prompts
- output_safety_tests.jsonl: output safety test examples

Labels: ALLOW / ALLOW_WITH_CARE / BLOCK.

Written safety policy:

backend/app/safety/safety_policy.md

### 6. Retrieval

Embedding model:

Qwen/Qwen3-Embedding-0.6B

Vector database:

FAISS CPU

Index directory: data/index/

- lessons.faiss
- embeddings.npy
- metadata.json

Chunks are read from data/processed/chunks.jsonl.
Raw articles are stored in data/raw/.
The download manifest is data/metadata/sources.jsonl.

### 7. Validation

From the data/ directory:

python scripts/validate_chunks.py

python scripts/validate_datasets.py

validate_datasets.py exits with status 1 when it finds bad data.

### 8. Retrieval Test

From the data/ directory:

python scripts/search_test.py

### 9. Limitations

This is an initial curated educational corpus,
not a complete download of the source projects.

Source relevance, licensing, factual answers
and safety classifications require human review.

The retrieval index must be regenerated
whenever its underlying chunks change.

## 10. Rule-Based Safety Engine

Implemented in backend/app/safety/safety_engine.py.
Word lists: backend/app/safety/word_lists.json.

Features:
- Input filtering
- Output filtering
- Blocked phrase detection
- Safety bypass detection
- Sensitive topic detection
- ALLOW / ALLOW_WITH_CARE / BLOCK decisions

## 11. Safety Testing

From the backend/ directory:

python scripts/run_safety_tests.py

The runner imports app.safety.safety_engine and reads
data/eval/safety/safety_prompts.jsonl and
data/eval/safety/output_safety_tests.jsonl.

The test runner compares actual decisions against
the expected decisions in the safety datasets.

The current implementation uses basic phrase matching
and requires further improvement.

## 12. Age-Appropriate Vocabulary

Reference file:

backend/app/safety/age_appropriate_words.json

Contains preferred vocabulary, difficult vocabulary
and guidance for explaining complex words.