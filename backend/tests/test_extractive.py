"""Tests for extractive (no-LLM) lesson building from retrieved chunks."""
import pytest
from app.interfaces import Chunk
from app.pipeline.extractive import build_extractive_lesson, title_case, _words_match
from app.verification.schema_check import validate_lesson_dict


def _chunk(text: str, source: str = "Simple English Wikipedia: River", score: float = 1.0) -> Chunk:
    return Chunk(text=text, source=source, url="", score=score)


def _story_joined(lesson: dict) -> str:
    return " ".join(b["text"] for b in lesson["blocks"] if b["type"] == "story")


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
    joined = _story_joined(lesson)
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
            f"Cats are soft animals. {long_one} Dogs can be friendly pets. Birds can fly in the sky."
        )
    ]
    lesson = build_extractive_lesson("pets", "Social Science", chunks)
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "word word word" not in joined
    assert "Cats are soft animals." in joined


def test_drops_sentence_of_twenty_words():
    # Capitalized so length is the only reject reason under the new 4–16 limit.
    twenty = "Word " + " ".join(["word"] * 19) + "."
    chunks = [
        _chunk(
            f"Cats are soft animals. {twenty} Dogs can be friendly pets. Birds can fly in the sky."
        )
    ]
    lesson = build_extractive_lesson("pets", "Social Science", chunks)
    assert lesson is not None
    assert "Word word word" not in _story_joined(lesson)


def test_drops_sentence_with_five_syllable_word():
    chunks = [
        _chunk(
            "Cats are soft animals. The administrative rules are hard. "
            "Dogs can be friendly pets. Birds can fly in the sky."
        )
    ]
    lesson = build_extractive_lesson("pets", "Social Science", chunks)
    assert lesson is not None
    assert "administrative" not in _story_joined(lesson)
    assert "Cats are soft animals." in _story_joined(lesson)


def test_keeps_short_simple_sentence():
    chunks = [
        _chunk(
            "Cats are soft animals. Dogs can be friendly pets. Birds can fly in the sky."
        )
    ]
    lesson = build_extractive_lesson("pets", "Social Science", chunks)
    assert lesson is not None
    assert "Cats are soft animals." in _story_joined(lesson)


def test_drops_sentence_with_two_four_syllable_words():
    # "adjectives" and "carefully" are both 4 syllables under count_syllables.
    chunks = [
        _chunk(
            "Cats are soft animals. Adjectives describe a noun carefully. "
            "Dogs can be friendly pets. Birds can fly in the sky."
        )
    ]
    lesson = build_extractive_lesson("pets", "Social Science", chunks)
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "Adjectives describe a noun carefully." not in joined
    assert "Cats are soft animals." in joined


def test_removes_duplicate_sentences_keeps_best_chunk_order():
    chunks = [
        _chunk("Water covers much of Earth. Rivers carry water to the sea.", source="Wiki: A", score=0.9),
        _chunk(
            "Water covers much of Earth. Lakes hold fresh water too.",
            source="Wiki: B",
            score=0.5,
        ),
        _chunk("Rain falls from the clouds often.", source="Wiki: C", score=0.4),
    ]
    lesson = build_extractive_lesson("water", "Geography", chunks)
    assert lesson is not None
    texts = [
        b["text"]
        for b in lesson["blocks"]
        if b["type"] == "story" and not b["text"].startswith("Learn more")
    ]
    joined = " ".join(texts)
    assert joined.count("Water covers much of Earth.") == 1
    # First content block should come from the best-scoring chunk.
    assert texts[0].startswith("Water covers much of Earth.")


def test_returns_none_when_fewer_than_three_usable_sentences():
    chunks = [
        _chunk("Only one short sentence here."),
        _chunk("And just a second sentence."),
    ]
    assert build_extractive_lesson("tiny", "Social Science", chunks) is None


def test_result_validates_against_lesson_schema():
    chunks = [
        _chunk(
            "Plants need sunlight to grow. Leaves catch light from the sun. "
            "Roots drink water from the soil. Stems hold the plant up tall."
        )
    ]
    lesson = build_extractive_lesson("why plants need sun", "Social Science", chunks)
    assert lesson is not None
    validated = validate_lesson_dict(lesson)
    assert validated.title
    assert validated.subject == "Social Science"
    assert validated.blocks[0].type == "story"
    assert any(b.type == "story" for b in validated.blocks)


def test_output_sentences_come_from_chunks_except_title_and_learn_more():
    s1 = "A noun names a person place or thing."
    s2 = "Verbs tell us about an action."
    s3 = "Nice words describe a noun well."
    s4 = "Pronouns can replace a noun."
    chunks = [_chunk(f"{s1} {s2} {s3} {s4}", source="Simple English Wikipedia: Noun", score=1.0)]
    lesson = build_extractive_lesson("nouns", "English", chunks)
    assert lesson is not None
    validate_lesson_dict(lesson)

    allowed = {s1, s2, s3, s4}
    for block in lesson["blocks"]:
        if block["type"] == "quiz":
            # Blanked source sentence + options/explanation must come from chunk words.
            assert "____" in block["question"]
            continue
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
    assert build_extractive_lesson("Why is the sky blue?", "Social Science", chunks) is None


def test_relevance_typo_gorvernment_matches_government():
    chunks = [
        _chunk(
            "A government makes rules for people. People vote to choose leaders. "
            "Leaders help towns and cities grow. Citizens follow the laws each day."
        )
    ]
    assert build_extractive_lesson("gorvernment", "Geography", chunks) is not None


def test_relevance_typo_goverment_matches_government():
    chunks = [
        _chunk(
            "A government makes rules for people. People vote to choose leaders. "
            "Leaders help towns and cities grow. Citizens follow the laws each day."
        )
    ]
    assert build_extractive_lesson("goverment", "Geography", chunks) is not None


def test_relevance_typo_percentge_matches_percentage():
    chunks = [
        _chunk(
            "Percentage means a part of one hundred. People use percentage to compare. "
            "A percentage is a share of a whole. Children learn percentage at school."
        )
    ]
    assert build_extractive_lesson("percentge", "Math", chunks) is not None


def test_relevance_typo_computr_matches_computer():
    chunks = [
        _chunk(
            "A computer stores facts for us. People use computers every day. "
            "A keyboard helps you type words. Screens show what the computer does."
        )
    ]
    assert build_extractive_lesson("computr", "Computer", chunks) is not None


def test_relevance_noun_does_not_match_none():
    chunks = [
        _chunk(
            "None means not any of the things. Children hear none in class often. "
            "Teachers explain none with simple games. Friends share none of the snacks."
        )
    ]
    assert build_extractive_lesson("noun", "English", chunks) is None
    assert not _words_match("noun", "none")


def test_relevance_planet_does_not_match_plane():
    # plane has 5 letters: under 6 needs exact or trailing-s, not fuzzy/prefix stem tricks.
    chunks = [
        _chunk(
            "A plane flies high across the sky. People ride a plane on long trips. "
            "Pilots steer the plane with care. Bags sit under the plane before takeoff."
        )
    ]
    assert build_extractive_lesson("planet", "Social Science", chunks) is None
    assert not _words_match("planet", "plane")


def test_relevance_elephant_does_not_match_government():
    chunks = [
        _chunk(
            "A government makes rules for people. People vote to choose leaders. "
            "Leaders help towns and cities grow. Citizens follow the laws each day."
        )
    ]
    assert build_extractive_lesson("elephant", "Geography", chunks) is None
    assert not _words_match("elephant", "government")


def test_title_corrects_computr_to_computer():
    chunks = [
        _chunk(
            "A computer stores facts on a network. People use a computer every day. "
            "A network links many computers together. Screens show what the computer does."
        )
    ]
    lesson = build_extractive_lesson("What is a computr network?", "Computer", chunks)
    assert lesson is not None
    assert lesson["title"] == "What is a Computer Network?"
    validate_lesson_dict(lesson)


def test_title_corrects_gorvernment_to_government():
    chunks = [
        _chunk(
            "A government makes rules for people. People vote to choose leaders. "
            "Leaders help towns and cities grow. Citizens follow the laws each day."
        )
    ]
    lesson = build_extractive_lesson("What is gorvernment?", "Geography", chunks)
    assert lesson is not None
    assert lesson["title"] == "What is Government?"


def test_title_keeps_correctly_spelled_topic():
    chunks = [
        _chunk(
            "A computer stores facts for us. People use computers every day. "
            "A keyboard helps you type words. Screens show what the computer does."
        )
    ]
    lesson = build_extractive_lesson("What is a computer?", "Computer", chunks)
    assert lesson is not None
    assert lesson["title"] == "What is a Computer?"


def test_title_keeps_unmatched_long_word():
    chunks = [
        _chunk(
            "A computer stores facts for us. People use computers every day. "
            "A keyboard helps you type words. Screens show what the computer does."
        )
    ]
    lesson = build_extractive_lesson("computer xyzabcqwerty", "Computer", chunks)
    assert lesson is not None
    assert "Xyzabcqwerty" in lesson["title"] or "xyzabcqwerty" in lesson["title"].lower()
    assert "Computer" in lesson["title"]


def test_title_never_replaces_stopword():
    chunks = [
        _chunk(
            "A computer stores facts for us. People use computers every day. "
            "A keyboard helps you type words. Screens show what the computer does."
        )
    ]
    lesson = build_extractive_lesson("about computer", "Computer", chunks)
    assert lesson is not None
    # "about" is a stopword — must stay, not be swapped for a chunk word
    assert lesson["title"].split()[0].lower() == "about"


def test_empty_topic_title_uses_subject_name():
    chunks = [
        _chunk(
            "Rivers carry water to the sea. Lakes hold fresh water too. "
            "Rain fills rivers after a storm."
        )
    ]
    lesson = build_extractive_lesson("", "Geography", chunks)
    assert lesson is not None
    assert lesson["title"] == "Geography"


def test_title_correction_does_not_change_sentences():
    chunks = [
        _chunk(
            "A computer stores facts for us. People use computers every day. "
            "A keyboard helps you type words. Screens show what the computer does."
        )
    ]
    lesson = build_extractive_lesson("computr", "Computer", chunks)
    assert lesson is not None
    assert lesson["title"] == "Computer"
    joined = _story_joined(lesson)
    assert "computr" not in joined.lower()
    assert "A computer stores facts for us." in joined
    validate_lesson_dict(lesson)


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
    joined = _story_joined(lesson)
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
    assert "Nouns name people places and things." in _story_joined(lesson)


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
        "A computer stores facts for us. People use computers every day. "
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
    story_text = " ".join(b["text"] for b in lesson["blocks"] if b["type"] == "story")
    assert "computer" in story_text.lower()
    assert "Rivers carry water" not in story_text
    assert "Learn more in Wiki: Computer." in story_text


def test_quiz_fill_in_the_blank_when_enough_words():
    chunks = [
        _chunk(
            "Percent means out of one hundred. People use percent to compare amounts. "
            "A percent is a part of a whole. Teachers explain percent in math class."
        )
    ]
    lesson = build_extractive_lesson("percentage", "Math", chunks)
    assert lesson is not None
    validate_lesson_dict(lesson)
    quizzes = [b for b in lesson["blocks"] if b["type"] == "quiz"]
    assert len(quizzes) == 1
    quiz = quizzes[0]
    assert "____" in quiz["question"]
    assert quiz["question"].startswith("Fill in the blank: ")
    answer_word = quiz["options"][quiz["answer"]]
    assert answer_word.lower() not in quiz["question"].replace("____", "").lower()
    # Correct option appears in some source sentence (with blank restored).
    restored = quiz["question"].removeprefix("Fill in the blank: ").replace("____", answer_word)
    joined = " ".join(
        b["text"] for b in lesson["blocks"] if b["type"] == "story" and not b["text"].startswith("Learn more")
    )
    assert answer_word in joined or any(
        answer_word.lower() in s.lower() for s in chunks[0].text.split()
    )
    assert restored.replace(".", "")  # non-empty
    wrong = [o for i, o in enumerate(quiz["options"]) if i != quiz["answer"]]
    assert len(wrong) == 2
    for w in wrong:
        assert w.lower() != answer_word.lower()
        assert w.lower() not in quiz["question"].replace("____", "").lower()


def test_quiz_omitted_when_fewer_than_two_distractors():
    # One long content word in the opener; later sentences have no 5+ letter distractors.
    chunks = [
        _chunk(
            "Percent means out of one hundred. It is a fun day now. We watch the red sun set."
        )
    ]
    lesson = build_extractive_lesson("percentage", "Math", chunks)
    assert lesson is not None
    assert all(b["type"] != "quiz" for b in lesson["blocks"])
    validate_lesson_dict(lesson)


def test_first_story_sentence_skips_pronoun_openers():
    chunks = [
        _chunk(
            "It flows toward the wide blue sea. Rivers carry fresh water downhill. "
            "Fish live in many rivers. Birds nest near quiet rivers."
        )
    ]
    lesson = build_extractive_lesson("rivers", "Geography", chunks)
    assert lesson is not None
    first_story = next(b for b in lesson["blocks"] if b["type"] == "story")
    first_word = first_story["text"].split()[0].rstrip(".,!?;:")
    assert first_word not in {"It", "Its", "They", "Their", "This", "These", "That", "Those", "He", "She", "His", "Her"}
    validate_lesson_dict(lesson)


def test_reference_opener_from_next_chunk_is_dropped():
    chunk_a = _chunk(
        "A government makes rules for people. People vote to choose leaders. "
        "Leaders help towns and cities grow.",
        score=1.0,
    )
    chunk_b = _chunk(
        "This territory may be a country, a state or a region. "
        "Governments collect taxes to pay for schools. "
        "Many governments write laws for safety. "
        "Citizens follow the laws of their land.",
        score=0.9,
    )
    lesson = build_extractive_lesson("government", "Geography", [chunk_a, chunk_b])
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "This territory may be a country, a state or a region." not in joined
    for sentence in joined.replace("!", ".").replace("?", ".").split("."):
        sentence = sentence.strip()
        if not sentence or sentence.startswith("Learn more"):
            continue
        first = sentence.split()[0].rstrip(".,!?;:\"'").lower()
        assert first not in {"this", "it", "they"}


def test_reference_opener_kept_when_same_chunk_predecessor_kept():
    chunks = [
        _chunk(
            "Percent means out of one hundred. It is often shown with the symbol %. "
            "People use percent to compare amounts. A percent is a part of a whole."
        )
    ]
    lesson = build_extractive_lesson("percentage", "Math", chunks)
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "Percent means out of one hundred." in joined
    assert "It is often shown with the symbol %." in joined


def test_reference_opener_dropped_when_predecessor_was_dropped():
    # Predecessor is too long (>16 words), so the following "It ..." has no kept predecessor.
    chunks = [
        _chunk(
            "Rivers carry water from hills down to the sea across many lands and past big towns every day. "
            "It flows toward the wide blue sea. "
            "Fish live in many rivers. Birds nest near quiet rivers. "
            "People use rivers for travel and farming."
        )
    ]
    lesson = build_extractive_lesson("rivers", "Geography", chunks)
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "It flows toward the wide blue sea." not in joined


def test_reference_opener_at_start_of_chunk_is_dropped():
    chunks = [
        _chunk(
            "They live in many rivers around the world. "
            "Fish swim in clear river water. "
            "Birds nest near quiet rivers. "
            "People use rivers for travel and farming."
        )
    ]
    lesson = build_extractive_lesson("rivers", "Geography", chunks)
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "They live in many rivers around the world." not in joined
    first_story = next(b for b in lesson["blocks"] if b["type"] == "story")
    assert not first_story["text"].lower().startswith("they ")


def test_dangling_from_this_phrase_is_dropped():
    chunks = [
        _chunk(
            "Capital is money used to build things. "
            "From this we get the modern idea of capital in economics. "
            "People save capital to start a shop. "
            "Banks hold capital for many people."
        )
    ]
    lesson = build_extractive_lesson("capital", "Math", chunks)
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "From this we get the modern idea of capital in economics." not in joined
    assert "Capital is money used to build things." in joined


def test_dangling_above_dropped_even_after_kept_predecessor():
    chunks = [
        _chunk(
            "A verb names an action in a sentence. "
            "This means the definition above only works well for English verbs. "
            "People use verbs to talk about work. "
            "Children learn verbs at school early."
        )
    ]
    lesson = build_extractive_lesson("verbs", "English", chunks)
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "A verb names an action in a sentence." in joined
    assert "This means the definition above only works well for English verbs." not in joined


def test_dangling_picture_below_is_dropped():
    chunks = [
        _chunk(
            "Cats are soft pets that people love. "
            "The picture below shows a cat. "
            "Cats drink water every day. "
            "Many cats sleep in warm beds."
        )
    ]
    lesson = build_extractive_lesson("cats", "Social Science", chunks)
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "The picture below shows a cat." not in joined


def test_dangling_word_boundaries_later_in_vs_latter():
    chunks = [
        _chunk(
            "Children learn letters at school first. "
            "Later in life people learn to read. "
            "The latter part of the day is dark. "
            "Books help children learn new words. "
            "Reading grows better with daily practice."
        )
    ]
    lesson = build_extractive_lesson("reading", "English", chunks)
    assert lesson is not None
    joined = _story_joined(lesson)
    assert "Later in life people learn to read." not in joined
    assert "The latter part of the day is dark." in joined
    validate_lesson_dict(lesson)


def test_lesson_still_validates_with_quiz_and_stories():
    chunks = [
        _chunk(
            "Percent means out of one hundred. People use percent to compare amounts. "
            "A percent is a part of a whole."
        )
    ]
    lesson = build_extractive_lesson("percentage", "Math", chunks)
    assert lesson is not None
    validate_lesson_dict(lesson)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("child's", "Child's"),
        ("What is a noun?", "What is a Noun?"),
        ("why do plants need the sun?", "Why do Plants Need the Sun?"),
        ("", ""),
        ("rivers", "Rivers"),
        ("WHY DO PLANTS NEED THE SUN?", "Why do Plants Need the Sun?"),
    ],
)
def test_title_case(raw, expected):
    assert title_case(raw) == expected


def _rich_chunk(text: str, *, subject: str | None = None, score: float = 1.0) -> Chunk:
    return Chunk(
        text=text,
        source="Simple English Wikipedia: Topic",
        url="",
        score=score,
        subject=subject,
    )


_ENOUGH = (
    "Rivers carry fresh water downhill. Fish live in many rivers. "
    "People use rivers for travel and farming. Birds nest near quiet rivers."
)


@pytest.mark.parametrize(
    ("data_subject", "frontend_subject", "emoji"),
    [
        ("English", "English", "📚"),
        ("Mathematics", "Math", "🔢"),
        ("Geography", "Geography", "🌍"),
        ("Computer Science", "Computer", "💻"),
        ("Social Science", "Social Science", "🔬"),
    ],
)
def test_infer_subject_and_emoji_from_best_chunk(data_subject, frontend_subject, emoji):
    chunks = [_rich_chunk(_ENOUGH, subject=data_subject, score=0.9)]
    lesson = build_extractive_lesson("rivers", None, chunks)
    assert lesson is not None
    assert lesson["subject"] == frontend_subject
    assert lesson["emoji"] == emoji


def test_request_subject_overrides_chunk_subject():
    chunks = [_rich_chunk(_ENOUGH, subject="Geography", score=0.9)]
    lesson = build_extractive_lesson("rivers", "Math", chunks)
    assert lesson is not None
    assert lesson["subject"] == "Math"
    assert lesson["emoji"] == "🔢"


def test_unknown_or_missing_chunk_subject_falls_back_to_science():
    missing = build_extractive_lesson("rivers", None, [_rich_chunk(_ENOUGH, subject=None)])
    unknown = build_extractive_lesson("rivers", None, [_rich_chunk(_ENOUGH, subject="Astronomy")])
    assert missing is not None and missing["subject"] == "Social Science" and missing["emoji"] == "🔬"
    assert unknown is not None and unknown["subject"] == "Social Science" and unknown["emoji"] == "🔬"


def test_title_case_used_for_extractive_title():
    plants = (
        "Plants need sunlight to make food. Leaves catch light from the sun. "
        "Roots take water from the soil. Green plants grow toward the light."
    )
    chunks = [_rich_chunk(plants, subject="Geography")]
    lesson = build_extractive_lesson("why do plants need the sun?", "Geography", chunks)
    assert lesson is not None
    assert lesson["title"] == "Why do Plants Need the Sun?"
