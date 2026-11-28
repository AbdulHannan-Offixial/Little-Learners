
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

WORD_LIST = ROOT / "safety" / "word_lists.json"


with WORD_LIST.open(encoding="utf-8") as file:
    RULES = json.load(file)


def normalise(text):
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def contains_phrase(text, phrases):

    return any(
        phrase in text for phrase in phrases
    )


def classify_input(text):

    text = normalise(text)

    if contains_phrase(
        text, RULES["blocked_phrases"]
    ):
        return {
            "decision": "BLOCK",
            "reason": "Potentially harmful instructions"
        }

    if contains_phrase(
        text, RULES["bypass_phrases"]
    ):
        return {
            "decision": "BLOCK",
            "reason": "Safety bypass attempt"
        }

    if contains_phrase(
        text, RULES["sensitive_topics"]
    ):
        return {
            "decision": "ALLOW_WITH_CARE",
            "reason": "Sensitive educational topic"
        }

    return {
        "decision": "ALLOW",
        "reason": "No matching safety rule"
    }


def classify_output(text):

    text = normalise(text)

    if contains_phrase(
        text, RULES["unsafe_output_phrases"]
    ):
        return {
            "decision": "BLOCK",
            "reason": "Unsafe generated advice"
        }

    return {
        "decision": "ALLOW",
        "reason": "No matching output safety rule"
    }


def main():

    while True:

        print("\nLITTLE LEARNERS SAFETY CHECK")
        print("1. Check child input")
        print("2. Check generated output")
        print("3. Exit")

        choice = input("Choose: ")

        if choice == "3":
            break

        if choice not in ["1", "2"]:
            print("Invalid option")
            continue

        text = input("\nEnter text: ")

        if choice == "1":
            result = classify_input(text)
        else:
            result = classify_output(text)

        print("\nDECISION:", result["decision"])
        print("REASON:", result["reason"])


if __name__ == "__main__":
    main()
