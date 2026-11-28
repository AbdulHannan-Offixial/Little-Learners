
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

Five subject datasets:

- English: 50 questions
- Mathematics: 50 questions
- Geography: 50 questions
- Computer Science: 50 questions
- Social Science: 50 questions

Target: 250 questions.

### 5. Safety Evaluation

- 150 input safety prompts
- Output safety test examples
- ALLOW / ALLOW_WITH_CARE / BLOCK labels
- Written safety policy

### 6. Retrieval

Embedding model:

Qwen/Qwen3-Embedding-0.6B

Vector database:

FAISS CPU

Index files:

- lessons.faiss
- embeddings.npy
- metadata.json

### 7. Validation

Run:

python scripts/validate_chunks.py

python scripts/validate_datasets.py

### 8. Retrieval Test

Run:

python scripts/search_test.py

### 9. Limitations

This is an initial curated educational corpus,
not a complete download of the source projects.

Source relevance, licensing, factual answers
and safety classifications require human review.

The retrieval index must be regenerated
whenever its underlying chunks change.

## 10. Rule-Based Safety Engine

Implemented in scripts/safety_engine.py.

Features:
- Input filtering
- Output filtering
- Blocked phrase detection
- Safety bypass detection
- Sensitive topic detection
- ALLOW / ALLOW_WITH_CARE / BLOCK decisions

## 11. Safety Testing

Run:

python scripts/run_safety_tests.py

The test runner compares actual decisions against
the expected decisions in the safety datasets.

The current implementation uses basic phrase matching
and requires further improvement.

## 12. Age-Appropriate Vocabulary

Reference file:

safety/age_appropriate_words.json

Contains preferred vocabulary, difficult vocabulary
and guidance for explaining complex words.