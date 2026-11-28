
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent


RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

PROCESSED.mkdir(parents=True, exist_ok=True)


def clean_text(text):

    text = re.sub(r"\[\d+\]", "", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def extract_sections(html):

    soup = BeautifulSoup(html, "html.parser")

    for tag in soup([
        "script", "style", "table",
        "sup", "nav", "footer"
    ]):
        tag.decompose()

    for element in soup.select(
        ".reference, .reflist, .navbox, "
        ".metadata, .mw-editsection, .catlinks"
    ):
        element.decompose()

    content = (
        soup.select_one(".mw-parser-output")
        or soup
    )

    sections = []
    heading = "Introduction"
    paragraphs = []

    for element in content.find_all(
        ["h2", "h3", "h4", "p", "ul", "ol"]
    ):

        if element.name in ["h2", "h3", "h4"]:

            if paragraphs:

                sections.append({
                    "heading": heading,
                    "text": clean_text(
                        " ".join(paragraphs)
                    )
                })

            heading = clean_text(
                element.get_text(" ")
            )

            paragraphs = []

        else:

            text = clean_text(
                element.get_text(" ", strip=True)
            )

            if len(text.split()) >= 5:
                paragraphs.append(text)

    if paragraphs:

        sections.append({
            "heading": heading,
            "text": clean_text(" ".join(paragraphs))
        })

    return [
        section for section in sections
        if len(section["text"].split()) >= 15
    ]


def main():

    files = list(RAW.glob("*.json"))

    successful = 0

    for path in files:

        try:

            record = json.loads(
                path.read_text(encoding="utf-8")
            )

            sections = extract_sections(
                record["html"]
            )

            if not sections:
                print("SKIPPED:", record["title"])
                continue

            cleaned = {
                "id": path.stem,
                "subject": record["subject"],
                "topic": record["topic_requested"],
                "title": record["title"],
                "source": record["source"],
                "source_url": record["source_url"],
                "sections": sections
            }

            output = PROCESSED / (path.stem + ".json")

            output.write_text(
                json.dumps(
                    cleaned,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding="utf-8"
            )

            successful += 1

            print("CLEANED:", record["title"])

        except Exception as error:

            print("ERROR:", path.name, error)

    print("\nCLEANING COMPLETE")
    print("Articles processed:", successful)


if __name__ == "__main__":
    main()
