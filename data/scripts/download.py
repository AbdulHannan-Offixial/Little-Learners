
import json
import time
import re
from pathlib import Path
from urllib.parse import quote

import requests
from tqdm import tqdm

from topics import TOPICS

ROOT = Path(__file__).resolve().parent.parent

RAW = ROOT / "data" / "raw"
META = ROOT / "data" / "metadata"

RAW.mkdir(parents=True, exist_ok=True)
META.mkdir(parents=True, exist_ok=True)

SOURCES = {
    "simple_wikipedia":
        "https://simple.wikipedia.org/w/api.php",

    "wikibooks":
        "https://en.wikibooks.org/w/api.php"
}

session = requests.Session()

session.headers.update({
    "User-Agent": "LittleLearnersAI/1.0 (educational project)"
})


def search_article(api, topic):

    params = {
        "action": "query",
        "list": "search",
        "srsearch": topic,
        "srlimit": 3,
        "format": "json"
    }

    response = session.get(
        api, params=params, timeout=30
    )

    response.raise_for_status()

    return response.json()["query"]["search"]


def download_article(api, title):

    params = {
        "action": "parse",
        "page": title,
        "prop": "text|sections",
        "format": "json"
    }

    response = session.get(
        api, params=params, timeout=30
    )

    response.raise_for_status()

    return response.json()["parse"]


def safe_name(text):

    return re.sub(
        r"[^a-zA-Z0-9_-]+", "_", text
    )[:70]


def main():

    manifest = []
    seen_titles = set()

    for subject, topics in TOPICS.items():

        for topic in tqdm(topics, desc=subject):

            for source_name, api in SOURCES.items():

                try:

                    results = search_article(api, topic)

                    if not results:
                        print("NOT FOUND:", topic, source_name)
                        continue

                    # Inspect candidates until a usable page is found.
                    page = None
                    title = None

                    for candidate in results:

                        candidate_title = candidate["title"]

                        if (source_name, candidate_title) in seen_titles:
                            continue

                        try:
                            candidate_page = download_article(
                                api, candidate_title
                            )

                            html = candidate_page.get(
                                "text", {}
                            ).get("*", "")

                            if len(html) > 100:
                                page = candidate_page
                                title = candidate_title
                                break

                        except Exception:
                            continue

                    if page is None:
                        print("NO USABLE PAGE:", topic)
                        continue

                    seen_titles.add((source_name, title))

                    base_url = api.replace("/w/api.php", "")

                    url = (
                        base_url + "/wiki/" +
                        quote(title.replace(" ", "_"))
                    )

                    record = {
                        "subject": subject,
                        "topic_requested": topic,
                        "title": title,
                        "source": source_name,
                        "source_url": url,
                        "html": page["text"]["*"],
                        "sections": page.get("sections", [])
                    }

                    filename = (
                        safe_name(subject) + "_" +
                        source_name + "_" +
                        safe_name(title) + ".json"
                    )

                    output = RAW / filename

                    output.write_text(
                        json.dumps(
                            record,
                            ensure_ascii=False,
                            indent=2
                        ),
                        encoding="utf-8"
                    )

                    manifest.append({
                        "title": title,
                        "subject": subject,
                        "topic": topic,
                        "source": source_name,
                        "source_url": url
                    })

                    print("SAVED:", title)

                except Exception as error:

                    print(
                        "ERROR:", topic,
                        source_name, error
                    )

                time.sleep(1)

    with (META / "sources.jsonl").open(
        "w", encoding="utf-8"
    ) as file:

        for item in manifest:

            file.write(
                json.dumps(item, ensure_ascii=False) + "\n"
            )

    print("\nDOWNLOAD COMPLETE")
    print("Articles:", len(manifest))


if __name__ == "__main__":
    main()
