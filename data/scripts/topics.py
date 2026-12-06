"""
Lesson topics for corpus coverage (ages 6–10).

Structure (used by check_titles.py and download.py → data/raw_v2/):

  TOPICS[subject][topic_name] = {
      "simple_wikipedia": [title, ...],   # 1–3 Simple English Wikipedia pages
      "wikijunior": "Wikijunior:..." | None,  # optional; lives on en.wikibooks.org
  }

Subjects match the data-side labels (not the frontend "Science" name):
English, Mathematics, Geography, Computer Science, Social Science.
Science and daily-life topics sit under Social Science.
"""

TOPICS = {
    "English": {
        "Noun": {
            "simple_wikipedia": ["Noun"],
            "wikijunior": "Wikijunior:Languages",
        },
        "Verb": {
            "simple_wikipedia": ["Verb"],
            "wikijunior": "Wikijunior:Languages",
        },
        "Adjective": {
            "simple_wikipedia": ["Adjective"],
            "wikijunior": None,
        },
        "Adverb": {
            "simple_wikipedia": ["Adverb", "Adjective", "Verb"],
            "wikijunior": "Wikijunior:Languages",
        },
        "Pronoun": {
            "simple_wikipedia": ["Pronoun"],
            "wikijunior": None,
        },
        "Sentence": {
            "simple_wikipedia": ["Sentence"],
            "wikijunior": None,
        },
        "Grammar": {
            "simple_wikipedia": ["Grammar", "English grammar", "Part of speech"],
            "wikijunior": "Wikijunior:Languages",
        },
        "Punctuation": {
            "simple_wikipedia": ["Punctuation"],
            "wikijunior": None,
        },
        "Alphabet": {
            "simple_wikipedia": ["English alphabet", "Alphabet"],
            "wikijunior": "Wikijunior:Alphabet",
        },
        "Reading": {
            "simple_wikipedia": ["Reading", "Literacy", "Book", "Fiction"],
            "wikijunior": None,
        },
    },
    "Mathematics": {
        "Addition": {
            "simple_wikipedia": ["Addition"],
            "wikijunior": "Wikijunior:Numbers from 1 to 20",
        },
        "Subtraction": {
            "simple_wikipedia": ["Subtraction"],
            "wikijunior": "Wikijunior:Small Numbers",
        },
        "Multiplication": {
            "simple_wikipedia": ["Multiplication"],
            "wikijunior": "Wikijunior:Introduction to Mathematics",
        },
        "Division": {
            "simple_wikipedia": ["Division (mathematics)"],
            "wikijunior": "Wikijunior:Introduction to Mathematics",
        },
        "Fraction": {
            "simple_wikipedia": ["Fraction (mathematics)"],
            "wikijunior": None,
        },
        "Geometry": {
            "simple_wikipedia": ["Geometry"],
            "wikijunior": "Wikijunior:Shapes",
        },
        "Measurement": {
            "simple_wikipedia": ["Measurement", "Metre", "Kilogram", "Litre"],
            "wikijunior": None,
        },
        "Number": {
            "simple_wikipedia": ["Number"],
            "wikijunior": "Wikijunior:Numbers from 1 to 20",
        },
        "Decimal": {
            "simple_wikipedia": ["Decimal", "Fraction (mathematics)", "Number"],
            "wikijunior": "Wikijunior:Introduction to Mathematics",
        },
        "Percentage": {
            "simple_wikipedia": ["Percentage", "Percent", "Fraction (mathematics)"],
            "wikijunior": None,
        },
    },
    "Geography": {
        "Earth": {
            "simple_wikipedia": ["Earth"],
            "wikijunior": "Wikijunior:Solar System",
        },
        "Continent": {
            "simple_wikipedia": ["Continent"],
            "wikijunior": "Wikijunior:Asia",
        },
        "Ocean": {
            "simple_wikipedia": ["Ocean"],
            "wikijunior": None,
        },
        "River": {
            "simple_wikipedia": ["River"],
            "wikijunior": None,
        },
        "Mountain": {
            "simple_wikipedia": ["Mountain"],
            "wikijunior": None,
        },
        "Climate": {
            "simple_wikipedia": ["Climate"],
            "wikijunior": None,
        },
        "Weather": {
            "simple_wikipedia": ["Weather", "Rain", "Cloud", "Wind"],
            "wikijunior": None,
        },
        "Desert": {
            "simple_wikipedia": ["Desert"],
            "wikijunior": "Wikijunior:Africa",
        },
        "Forest": {
            "simple_wikipedia": ["Forest", "Tropical rainforest"],
            "wikijunior": "Wikijunior:South America",
        },
        "Natural resource": {
            "simple_wikipedia": ["Natural resource"],
            "wikijunior": None,
        },
        "Capitals": {
            "simple_wikipedia": ["Capital city"],
            "wikijunior": "Wikijunior:Countries A-Z",
        },
        "Countries": {
            "simple_wikipedia": ["Country"],
            "wikijunior": "Wikijunior:Countries A-Z",
        },
        "Landforms": {
            "simple_wikipedia": ["Landform", "Valley", "Plain", "Plateau"],
            "wikijunior": None,
        },
        "Maps": {
            "simple_wikipedia": ["Map", "Cartography"],
            "wikijunior": None,
        },
        "Pakistan": {
            "simple_wikipedia": ["Pakistan"],
            "wikijunior": "Wikijunior:Asia",
        },
        "Japan": {
            "simple_wikipedia": ["Japan"],
            "wikijunior": "Wikijunior:Asia",
        },
        "France": {
            "simple_wikipedia": ["France"],
            "wikijunior": "Wikijunior:Europe",
        },
        "China": {
            "simple_wikipedia": ["China"],
            "wikijunior": "Wikijunior:Asia",
        },
        "India": {
            "simple_wikipedia": ["India"],
            "wikijunior": "Wikijunior:Asia",
        },
        "United Kingdom": {
            "simple_wikipedia": ["United Kingdom"],
            "wikijunior": "Wikijunior:Europe",
        },
        "United States": {
            "simple_wikipedia": ["United States"],
            "wikijunior": "Wikijunior:North America",
        },
        "Saudi Arabia": {
            "simple_wikipedia": ["Saudi Arabia"],
            "wikijunior": "Wikijunior:Asia",
        },
        "Indus River": {
            "simple_wikipedia": ["Indus River"],
            "wikijunior": None,
        },
        "Nile": {
            "simple_wikipedia": ["Nile"],
            "wikijunior": "Wikijunior:Africa",
        },
        "Amazon River": {
            "simple_wikipedia": ["Amazon River"],
            "wikijunior": "Wikijunior:South America",
        },
    },
    "Computer Science": {
        "Computer": {
            "simple_wikipedia": ["Computer"],
            "wikijunior": "Wikijunior:How Things Work",
        },
        "Computer hardware": {
            "simple_wikipedia": ["Computer hardware"],
            "wikijunior": "Wikijunior:How Things Are Made",
        },
        "Computer software": {
            "simple_wikipedia": ["Computer software", "Software"],
            "wikijunior": None,
        },
        "Algorithm": {
            "simple_wikipedia": ["Algorithm"],
            "wikijunior": None,
        },
        "Internet": {
            "simple_wikipedia": ["Internet"],
            "wikijunior": None,
        },
        "Programming language": {
            "simple_wikipedia": ["Programming language", "Computer programming"],
            "wikijunior": None,
        },
        "Data": {
            "simple_wikipedia": ["Data", "Data (computing)"],
            "wikijunior": None,
        },
        "Computer network": {
            "simple_wikipedia": ["Computer network"],
            "wikijunior": None,
        },
        "Input device": {
            "simple_wikipedia": ["Input device", "Keyboard (computer)", "Computer mouse"],
            "wikijunior": None,
        },
        "Operating system": {
            "simple_wikipedia": ["Operating system", "Microsoft Windows", "Linux"],
            "wikijunior": None,
        },
        "Output device": {
            "simple_wikipedia": [
                "Output device",
                "Computer monitor",
                "Computer printer",
                "Loudspeaker",
            ],
            "wikijunior": None,
        },
        "Storage": {
            "simple_wikipedia": [
                "Computer data storage",
                "Hard disk drive",
                "USB flash drive",
            ],
            "wikijunior": None,
        },
        "Digital safety": {
            "simple_wikipedia": ["Internet safety", "Cybersecurity", "Password"],
            "wikijunior": None,
        },
    },
    "Social Science": {
        # civics / society (original set)
        "History": {
            "simple_wikipedia": ["History"],
            "wikijunior": "Wikijunior:Ancient Civilizations",
        },
        "Culture": {
            "simple_wikipedia": ["Culture", "Custom", "Festival"],
            "wikijunior": "Wikijunior:World Religions",
        },
        "Society": {
            "simple_wikipedia": ["Society", "Family", "Civilization"],
            "wikijunior": None,
        },
        "Community": {
            "simple_wikipedia": ["Community", "Neighbourhood", "Town"],
            "wikijunior": None,
        },
        "Democracy": {
            "simple_wikipedia": ["Democracy"],
            "wikijunior": None,
        },
        "Government": {
            "simple_wikipedia": ["Government"],
            "wikijunior": None,
        },
        "Tradition": {
            "simple_wikipedia": ["Tradition", "Custom", "Festival"],
            "wikijunior": None,
        },
        "Economics": {
            "simple_wikipedia": ["Economics", "Economy"],
            "wikijunior": None,
        },
        "Population": {
            "simple_wikipedia": ["Population", "Demography", "Census"],
            "wikijunior": None,
        },
        "Human rights": {
            "simple_wikipedia": ["Human rights", "Civil rights", "United Nations"],
            "wikijunior": None,
        },
        # science + daily life (merged from frontend "Science")
        "Plants": {
            "simple_wikipedia": ["Plant"],
            "wikijunior": "Wikijunior:Biology",
        },
        "Photosynthesis": {
            "simple_wikipedia": ["Photosynthesis"],
            "wikijunior": "Wikijunior:Biology",
        },
        "Sun": {
            "simple_wikipedia": ["Sun"],
            "wikijunior": "Wikijunior:Solar System",
        },
        "Moon": {
            "simple_wikipedia": ["Moon"],
            "wikijunior": "Wikijunior:Solar System",
        },
        "Sky": {
            "simple_wikipedia": ["Sky", "Atmosphere"],
            "wikijunior": None,
        },
        "Colour": {
            "simple_wikipedia": ["Color", "Primary color", "Rainbow"],
            "wikijunior": "Wikijunior:Colors",
        },
        "Rainbow": {
            "simple_wikipedia": ["Rainbow"],
            "wikijunior": "Wikijunior:Colors",
        },
        "Animals": {
            "simple_wikipedia": ["Animal"],
            "wikijunior": "Wikijunior:Animal Kingdom",
        },
        "Human body": {
            "simple_wikipedia": ["Human body"],
            "wikijunior": "Wikijunior:Human Body",
        },
        "Teeth": {
            "simple_wikipedia": ["Tooth", "Toothpaste"],
            "wikijunior": "Wikijunior:Human Body",
        },
        "Hygiene": {
            "simple_wikipedia": ["Hygiene", "Toothbrush"],
            "wikijunior": None,
        },
        "Food": {
            "simple_wikipedia": ["Food"],
            "wikijunior": "Wikijunior:Food Alphabet",
        },
        "Water cycle": {
            "simple_wikipedia": ["Water cycle"],
            "wikijunior": "Wikijunior:Water Safety",
        },
        "Seasons": {
            "simple_wikipedia": ["Season", "Seasons"],
            "wikijunior": None,
        },
        "Planets": {
            "simple_wikipedia": ["Planet", "Solar System"],
            "wikijunior": "Wikijunior:Solar System",
        },
    },
}
