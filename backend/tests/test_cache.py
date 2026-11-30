from app.cache.lesson_cache import LessonCache


def test_miss_then_hit(sample_lessons):
    cache = LessonCache(10)
    assert cache.get("a") is None
    cache.set("a", sample_lessons[0])
    assert cache.get("a") == sample_lessons[0]
    assert len(cache) == 1


def test_least_recently_used_is_evicted(sample_lessons):
    cache = LessonCache(2)
    cache.set("a", sample_lessons[0])
    cache.set("b", sample_lessons[1])
    cache.get("a")  # "a" is now the most recently used
    cache.set("c", sample_lessons[2])  # evicts "b"
    assert cache.get("b") is None
    assert cache.get("a") is not None and cache.get("c") is not None
    assert len(cache) == 2


def test_callers_cannot_change_the_cached_lesson(sample_lessons):
    cache = LessonCache(10)
    cache.set("a", sample_lessons[0])
    first = cache.get("a")
    first.title = "CHANGED"
    first.blocks.clear()
    again = cache.get("a")
    assert again.title == sample_lessons[0].title and again.blocks


def test_storing_does_not_alias_the_original(sample_lessons):
    cache = LessonCache(10)
    lesson = sample_lessons[0].model_copy(deep=True)
    cache.set("a", lesson)
    lesson.title = "CHANGED AFTER STORING"
    assert cache.get("a").title != "CHANGED AFTER STORING"
