"""Tests for extractive (no-LLM) lesson building from retrieved chunks."""
from app.interfaces import Chunk
from app.pipeline.extractive import build_extractive_lesson
from app.verification.schema_check import validate_lesson_dict


def _chunk(text: str, source: str = "Simple English Wikipedia: River", score: float = 1.0) -> Chunk:
    return Chunk(text=text, source=source, url="", score=score)


def test_cleans_spacing_citations_and_brackets():
    chunks = [
        _chunk(
            "A river  is moving water[1] . It flows (usually downhill) to the sea . "
            "People use rivers for drink , travel and farming !"
        ),
        _chunk("Rivers can be long and wide . Fish live in many rivers . Birds nest near rivers .", score=0.9),
    ]
    lesson = build_extractive_lesson("rivers", "Geography", chunks)
    assert lesson is not None
    joined = " ".join(b["text"] for b in lesson["blocks"] if b["type"] == "story")
    assert "  " not in joined
    assert "[1]" not in joined
    assert "(usually downhill)" not in joined
    assert "water ." not in joined
    assert "drink ," not in joined


def test_drops_cyrillic_and_gurmukhi_sentences():
    chunks = [
        _chunk(
            "A computer stores information. "
            "Компьютер это машина. "
            "People use computers every day. "
            "ਵਿਦਿਆਰਥੀ ਸਕੂਲ ਜਾਓ. "
            "A keyboard helps you type words."
        )
    ]
    lesson = build_extractive_lesson("computers", "Computer", chunks)
    assert lesson is not None
    joined = " ".join(b["text"] for b in lesson["blocks"])
    assert "Компьютер" not in joined
    assert "ਵਿਦਿਆਰਥੀ" not in joined
    assert "A computer stores information." in joined
    assert "People use computers every day." in joined
    assert "A keyboard helps you type words." in joined


def test_drops_long_sentences():
    # 23+ words should be dropped; keep short ones so we still get a lesson.
    long_one = " ".join(["word"] * 23) + "."
    chunks = [
        _chunk(
            f"Cats are soft animals. {long_one} Dogs can be friendly pets. Birds can fly high above."
        )
    ]
    lesson = build_extractive_lesson("pets", "Science", chunks)
    assert lesson is not None
    joined = " ".join(b["text"] for b in lesson["blocks"])
    assert "word word word" not in joined
    assert "Cats are soft animals." in joined


def test_removes_duplicate_sentences_keeps_best_chunk_order():
    chunks = [
        _chunk("Water covers much of Earth. Rivers carry water to the sea.", source="Wiki: A", score=0.9),
        _chunk(
            "Water covers much of Earth. Lakes hold fresh water too.",
            source="Wiki: B",
            score=0.5,
        ),
        _chunk("Rain falls from the clouds above.", source="Wiki: C", score=0.4),
    ]
    lesson = build_extractive_lesson("water", "Geography", chunks)
    assert lesson is not None
    texts = [b["text"] for b in lesson["blocks"] if not b["text"].startswith("Learn more")]
    joined = " ".join(texts)
    assert joined.count("Water covers much of Earth.") == 1
    # First content block should come from the best-scoring chunk.
    assert texts[0].startswith("Water covers much of Earth.")


def test_returns_none_when_fewer_than_three_usable_sentences():
    chunks = [
        _chunk("Only one short sentence here."),
        _chunk("And just a second sentence."),
    ]
    assert build_extractive_lesson("tiny", "Science", chunks) is None


def test_result_validates_against_lesson_schema():
    chunks = [
        _chunk(
            "Plants need sunlight to grow. Leaves catch light from the sun. "
            "Roots drink water from the soil. Stems hold the plant up tall."
        )
    ]
    lesson = build_extractive_lesson("why plants need sun", "Science", chunks)
    assert lesson is not None
    validated = validate_lesson_dict(lesson)
    assert validated.title
    assert validated.subject == "Science"
    assert all(b.type == "story" for b in validated.blocks)


def test_output_sentences_come_from_chunks_except_title_and_learn_more():
    s1 = "A noun names a person place or thing."
    s2 = "Verbs tell us about an action."
    s3 = "Adjectives describe a noun carefully."
    s4 = "Pronouns can replace a noun."
    chunks = [_chunk(f"{s1} {s2} {s3} {s4}", source="Simple English Wikipedia: Noun", score=1.0)]
    lesson = build_extractive_lesson("nouns", "English", chunks)
    assert lesson is not None
    validate_lesson_dict(lesson)

    allowed = {s1, s2, s3, s4}
    for block in lesson["blocks"]:
        text = block["text"]
        if text.startswith("Learn more in "):
            assert "Simple English Wikipedia: Noun" in text
            continue
        for sentence in text.replace("!", ".").replace("?", ".").split("."):
            sentence = sentence.strip()
            if not sentence:
                continue
            # Re-attach period for comparison with kept sentences
            candidate = sentence if sentence.endswith(".") else sentence + "."
            # Our kept sentences end with period already in allowed set without forcing
            matched = any(
                sentence == a.rstrip(".!?") or candidate.rstrip(".") == a.rstrip(".!?") or sentence + "." == a or a.startswith(sentence)
                for a in allowed
            )
            assert matched, f"unexpected sentence not from chunks: {sentence!r}"


def test_relevance_gate_rejects_unrelated_atmosphere_for_sky_blue():
    chunks = [
        _chunk(
            "Earth has a layer of air around it. That air is called the atmosphere. "
            "Weather happens in the lower atmosphere. Clouds form in the atmosphere too."
        )
    ]
    assert build_extractive_lesson("Why is the sky blue?", "Science", chunks) is None


def test_relevance_gate_prefix_match_percentage():
    chunks = [
        _chunk(
            "Percent means out of one hundred. People use percent to compare amounts. "
            "A percent is a part of a whole."
        )
    ]
    lesson = build_extractive_lesson("percentage", "Math", chunks)
    assert lesson is not None
    validate_lesson_dict(lesson)
    joined = " ".join(b["text"] for b in lesson["blocks"])
    assert "Percent means out of one hundred." in joined


def test_relevance_gate_noun_matches_nouns_in_chunk():
    chunks = [
        _chunk(
            "Nouns name people places and things. A noun can be singular or plural. "
            "Children learn nouns early in school."
        )
    ]
    lesson = build_extractive_lesson("What is a noun?", "English", chunks)
    assert lesson is not None
    assert "Nouns name people places and things." in " ".join(b["text"] for b in lesson["blocks"])


def test_empty_topic_skips_relevance_gate():
    chunks = [
        _chunk(
            "Rivers carry water to the sea. Lakes hold fresh water too. "
            "Rain fills rivers after a storm."
        )
    ]
    # No meaningful topic words -> gate off; sentences still usable.
    lesson = build_extractive_lesson("", "Geography", chunks)
    assert lesson is not None
    validate_lesson_dict(lesson)


def test_relevance_gate_keeps_only_relevant_chunk_sentences():
    relevant = _chunk(
        "A computer stores information carefully. People use computers every day. "
        "A keyboard helps you type words.",
        source="Wiki: Computer",
        score=0.5,
    )
    irrelevant = _chunk(
        "Rivers carry water to the sea. Lakes hold fresh water too. "
        "Rain fills rivers after a storm.",
        source="Wiki: River",
        score=0.99,
    )
    lesson = build_extractive_lesson("computers", "Computer", [irrelevant, relevant])
    assert lesson is not None
    joined = " ".join(b["text"] for b in lesson["blocks"])
    assert "computer" in joined.lower()
    assert "Rivers carry water" not in joined
    assert "Learn more in Wiki: Computer." in joined
