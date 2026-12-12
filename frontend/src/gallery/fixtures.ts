import type { BlockV2 } from "../typesV2";

/** ~120 chars for short fields (ShortText). */
const SHORT =
  "This short prompt is almost one hundred twenty characters long so we can stress the layout wrapping nicely here!!";
/** ~600 chars for long fields (Text). */
const LONG =
  "This is a longer explanation meant to push toward six hundred characters so the gallery can check wrapping, scrolling, and card growth without breaking the layout at three hundred sixty pixels wide. Children should still feel the tone is friendly even when the text is quite long. " +
  "We keep going with more calm sentences about plants, maps, numbers, kindness online, and how computers follow steps. " +
  "A teacher might use this paragraph to see if the feedback area stays readable when the model writes a full paragraph of help. " +
  "Padding out a bit more so we sit near the six hundred character mark for stress tests in the draft gallery.";
/** One long unbroken token for overflow stress. */
const LONGWORD =
  "supercalifragilisticexpialidociouspneumonoultramicroscopicsilicovolcanoconiosisEXTRAWORD";
/** 16 UTF-16 code units of emoji (8× owl, each length 2). */
const E16 = "🦉🦉🦉🦉🦉🦉🦉🦉";

export const GALLERY: { id: string; type: string; label: string; block: BlockV2 }[] = [
  // —— truefalse ——
  {
    id: "truefalse-normal",
    type: "truefalse",
    label: "True/False · normal (Math)",
    block: {
      type: "truefalse",
      hint: "Think about even numbers.",
      statements: [
        { text: "Four is an even number.", answer: true, explanation: "Even numbers can be shared into two equal groups." },
        { text: "Seven is an even number.", answer: false, explanation: "Seven leaves one left over when shared by two." },
      ],
    },
  },
  {
    id: "truefalse-stress",
    type: "truefalse",
    label: "True/False · stress (5)",
    block: {
      type: "truefalse",
      hint: SHORT,
      statements: [
        { text: SHORT + " " + LONGWORD, answer: true, explanation: LONG },
        { text: "Rivers always flow uphill toward the sky.", answer: false, explanation: LONG },
        { text: "A keyboard is an input device for a computer.", answer: true, explanation: LONG },
        { text: "Saying please is a kind way to ask for help.", answer: true, explanation: LONG },
        { text: "The word cat rhymes with dog every time.", answer: false, explanation: LONG },
      ],
    },
  },

  // —— sort ——
  {
    id: "sort-normal",
    type: "sort",
    label: "Sort · normal (Geography)",
    block: {
      type: "sort",
      prompt: "Sort each place into land or water.",
      buckets: [
        { name: "Land", emoji: "⛰️" },
        { name: "Water", emoji: "🌊" },
      ],
      items: [
        { text: "Desert", emoji: "🏜️", bucket: 0 },
        { text: "Ocean", emoji: "🌊", bucket: 1 },
        { text: "Hill", bucket: 0 },
      ],
    },
  },
  {
    id: "sort-stress",
    type: "sort",
    label: "Sort · stress (3×8)",
    block: {
      type: "sort",
      prompt: SHORT,
      buckets: [
        { name: SHORT.slice(0, 40), emoji: E16 },
        { name: "Living things", emoji: E16 },
        { name: "Non-living things", emoji: E16 },
      ],
      items: [
        { text: SHORT, emoji: E16, bucket: 0 },
        { text: "Tree " + LONGWORD, emoji: "🌳", bucket: 1 },
        { text: "Rock", emoji: "🪨", bucket: 2 },
        { text: "Fish", emoji: "🐟", bucket: 1 },
        { text: "Chair", emoji: "🪑", bucket: 2 },
        { text: "Bird", emoji: "🐦", bucket: 1 },
        { text: "Cloud", emoji: "☁️", bucket: 0 },
        { text: "Book", emoji: "📖", bucket: 2 },
      ],
    },
  },

  // —— order ——
  {
    id: "order-normal",
    type: "order",
    label: "Order · normal (Computer Science)",
    block: {
      type: "order",
      prompt: "Put the steps of using a computer in order.",
      steps: [
        { text: "Turn it on", emoji: "🔌" },
        { text: "Open the program", emoji: "📂" },
        { text: "Type your work", emoji: "⌨️" },
        { text: "Save your work", emoji: "💾" },
      ],
    },
  },
  {
    id: "order-stress",
    type: "order",
    label: "Order · stress (6)",
    block: {
      type: "order",
      prompt: SHORT,
      steps: [
        { text: SHORT, emoji: E16 },
        { text: "Wash your hands carefully with soap " + LONGWORD, emoji: "🧼" },
        { text: "Rinse your hands with clean cool water from the tap", emoji: "💧" },
        { text: "Dry your hands gently with a clean soft towel", emoji: "🧻" },
        { text: "Turn off the tap so you do not waste water today", emoji: "🚰" },
        { text: "Smile because you are ready to learn and play", emoji: "😊" },
      ],
    },
  },

  // —— tap ——
  {
    id: "tap-normal",
    type: "tap",
    label: "Tap · normal (English)",
    block: {
      type: "tap",
      prompt: "Tap the animal word.",
      items: [
        { emoji: "🐱", label: "Cat", correct: true },
        { emoji: "📘", label: "Book", correct: false },
        { emoji: "🪑", label: "Chair", correct: false },
        { emoji: "🔑", label: "Key", correct: false },
      ],
    },
  },
  {
    id: "tap-stress",
    type: "tap",
    label: "Tap · stress (8)",
    block: {
      type: "tap",
      prompt: SHORT,
      items: [
        { emoji: E16, label: SHORT, correct: false },
        { emoji: "🍎", label: "Apple", correct: false },
        { emoji: "🥕", label: LONGWORD, correct: true },
        { emoji: "🚌", label: "Bus", correct: false },
        { emoji: "🍌", label: "Banana", correct: false },
        { emoji: "🔑", label: "Key", correct: false },
        { emoji: "🍇", label: "Grapes", correct: false },
        { emoji: E16, label: "Cloud", correct: false },
      ],
    },
  },

  // —— sentence ——
  {
    id: "sentence-normal",
    type: "sentence",
    label: "Sentence · normal (English)",
    block: {
      type: "sentence",
      prompt: "Build the sentence.",
      words: ["Birds", "fly", "in", "the", "sky."],
    },
  },
  {
    id: "sentence-stress",
    type: "sentence",
    label: "Sentence · stress (10)",
    block: {
      type: "sentence",
      prompt: SHORT,
      words: [
        "Birds",
        "quickly",
        "fly",
        "above",
        "extraordinarilylongwordish",
        "near",
        "tall",
        "hills",
        "before",
        "sunset.",
      ],
    },
  },

  // —— mistake ——
  {
    id: "mistake-normal",
    type: "mistake",
    label: "Mistake · normal (Math)",
    block: {
      type: "mistake",
      prompt: "Find the line with the mistake.",
      items: ["10 − 4 = 6", "8 − 3 = 4", "7 − 2 = 5", "9 − 1 = 8"],
      wrong: 1,
      fix: "8 − 3 = 5",
      explanation: "Eight take away three leaves five, not four.",
    },
  },
  {
    id: "mistake-stress",
    type: "mistake",
    label: "Mistake · stress (6)",
    block: {
      type: "mistake",
      prompt: SHORT,
      items: [
        SHORT,
        "Karachi is a busy city on the coast of Pakistan near the Arabian Sea.",
        LONGWORD,
        "Earth goes around the Sun once every year in a smooth path.",
        "A mouse is an input device that helps you click and move.",
        "Please and thank you are kind words we use with friends.",
      ],
      wrong: 2,
      fix: SHORT + " Fixed version of the long unbroken token line.",
      explanation: LONG,
    },
  },

  // —— groups ——
  {
    id: "groups-normal",
    type: "groups",
    label: "Groups · normal (Math)",
    block: {
      type: "groups",
      emoji: "⭐",
      groups: 3,
      per_group: 4,
      prompt: "Fill the boxes, then count how many stars in all.",
      choices: [9, 12, 15],
    },
  },
  {
    id: "groups-stress",
    type: "groups",
    label: "Groups · stress (5×6)",
    block: {
      type: "groups",
      emoji: "🍎",
      groups: 5,
      per_group: 6,
      prompt: SHORT,
      choices: [24, 30, 18],
    },
  },
  {
    id: "groups-longemoji",
    type: "groups",
    label: "Groups - long emoji",
    block: {
      type: "groups",
      emoji: E16,
      groups: 3,
      per_group: 2,
      prompt: "Fill each box, then choose the total.",
      choices: [4, 6, 8],
    },
  },

  // —— scenario ——
  {
    id: "scenario-normal",
    type: "scenario",
    label: "Scenario · normal (Social Science)",
    block: {
      type: "scenario",
      situation: "A classmate drops their pencil case. What do you do?",
      emoji: "✏️",
      choices: [
        { text: "Help pick it up", good: true, feedback: "Kind helpers make school feel safe." },
        { text: "Laugh and walk away", good: false, feedback: "Laughing can hurt feelings. Helping is better." },
      ],
    },
  },
  {
    id: "scenario-stress",
    type: "scenario",
    label: "Scenario · stress (3)",
    block: {
      type: "scenario",
      situation: LONG,
      emoji: E16,
      choices: [
        { text: SHORT, good: true, feedback: LONG },
        { text: "Share your password with a stranger online " + LONGWORD, good: false, feedback: LONG },
        { text: "Tell a trusted adult if a message feels unsafe, strange, or asks for secrets", good: true, feedback: LONG },
      ],
    },
  },

  // —— memory ——
  {
    id: "memory-normal",
    type: "memory",
    label: "Memory · normal (English)",
    block: {
      type: "memory",
      prompt: "Match each word to its rhyme.",
      pairs: [
        { a: "Cat", b: "Hat" },
        { a: "Dog", b: "Log" },
        { a: "Sun", b: "Fun" },
      ],
    },
  },
  {
    id: "memory-stress",
    type: "memory",
    label: "Memory · stress (6)",
    block: {
      type: "memory",
      prompt: SHORT,
      pairs: [
        { a: SHORT, b: LONGWORD },
        { a: "Input", b: "Keyboard" },
        { a: "Output", b: "Screen" },
        { a: "River", b: "Water" },
        { a: "Add", b: "Plus" },
        { a: "Share", b: "Kind" },
      ],
    },
  },

  // —— match (v2 with emoji) ——
  {
    id: "match-normal",
    type: "match",
    label: "Match · normal + emoji (Science)",
    block: {
      type: "match",
      prompt: "Match each plant part to its job.",
      pairs: [
        { left: "Roots", right: "Drink water", emoji: "🌱" },
        { left: "Leaves", right: "Catch sunlight", emoji: "🍃" },
        { left: "Stem", right: "Holds the plant up", emoji: "🌿" },
        { left: "Flower", right: "Makes seeds", emoji: "🌸" },
      ],
    },
  },
  {
    id: "match-stress",
    type: "match",
    label: "Match · stress + emoji",
    block: {
      type: "match",
      prompt: SHORT,
      pairs: [
        { left: SHORT, right: LONGWORD, emoji: E16 },
        { left: SHORT, right: "A cold tip on maps points this way north", emoji: "🧭" },
        { left: "Code steps for a small robot friend", right: SHORT, emoji: "🤖" },
        { left: "Share and take turns kindly today", right: SHORT, emoji: "🤝" },
        { left: "Ten means five and five together", right: SHORT, emoji: "🔟" },
        { left: "Ocean means lots of salt water", right: SHORT, emoji: E16 },
      ],
    },
  },
  {
    id: "match-noemoji",
    type: "match",
    label: "Match · no emoji (like today's lessons)",
    block: {
      type: "match",
      prompt: "Match the words that rhyme.",
      pairs: [
        { left: "Cat", right: "Hat" },
        { left: "Dog", right: "Log" },
        { left: "Sun", right: "Fun" },
      ],
    },
  },

  // —— explainer (v2 with animation) ——
  {
    id: "explainer-normal",
    type: "explainer",
    label: "Explainer · normal + count_up",
    block: {
      type: "explainer",
      title: "How a plant grows",
      animation: "count_up",
      steps: [
        { emoji: "💧", text: "Roots drink water from the soil." },
        { emoji: "☀️", text: "Leaves catch sunlight." },
        { emoji: "🌿", text: "The plant makes food and grows." },
      ],
    },
  },
  {
    id: "explainer-stress",
    type: "explainer",
    label: "Explainer · stress + animation",
    block: {
      type: "explainer",
      title: SHORT,
      animation: "count_up",
      hint: SHORT,
      steps: [
        { emoji: E16, text: LONG },
        { emoji: E16, text: LONG + " " + LONGWORD },
        { emoji: E16, text: LONG },
        { emoji: E16, text: LONG },
        { emoji: E16, text: LONG },
        { emoji: E16, text: LONG },
        { emoji: E16, text: LONG },
        { emoji: E16, text: LONG },
      ],
    },
  },

  // —— counting ——
  {
    id: "counting-normal",
    type: "counting",
    label: "Counting · normal (5)",
    block: {
      type: "counting",
      emoji: "🍎",
      count: 5,
      prompt: "Tap each apple to count it.",
      hint: "Tap every apple once.",
    },
  },
  {
    id: "counting-stress",
    type: "counting",
    label: "Counting · stress (20)",
    block: {
      type: "counting",
      emoji: E16,
      count: 20,
      prompt: SHORT,
      hint: SHORT,
    },
  },

  // —— numberline ——
  {
    id: "numberline-normal",
    type: "numberline",
    label: "NumberLine · normal (0..10)",
    block: {
      type: "numberline",
      prompt: "Help the frog jump to 7.",
      min: 0,
      max: 10,
      start: 2,
      target: 7,
      hint: "Count forward from where the frog is.",
    },
  },
  {
    id: "numberline-stress",
    type: "numberline",
    label: "NumberLine · stress (-10..10)",
    block: {
      type: "numberline",
      prompt: SHORT,
      min: -10,
      max: 10,
      start: -10,
      target: 7,
      hint: SHORT,
    },
  },
  {
    id: "numberline-bigvalues",
    type: "numberline",
    label: "NumberLine · big values (980..1000)",
    block: {
      type: "numberline",
      prompt: "Jump to the target number.",
      min: 980,
      max: 1000,
      start: 985,
      target: 995,
    },
  },

  // —— quiz (existing Block, stress layout) ——
  {
    id: "quiz-normal",
    type: "quiz",
    label: "Quiz · normal (Geography)",
    block: {
      type: "quiz",
      question: "Which covers more of Earth?",
      options: ["Land", "Water"],
      answer: 1,
      explanation: "Oceans cover about 7 out of every 10 parts of Earth.",
    },
  },
  {
    id: "quiz-stress",
    type: "quiz",
    label: "Quiz · stress long text",
    block: {
      type: "quiz",
      question: LONG,
      options: [LONGWORD, SHORT, "A short safe choice"],
      answer: 2,
      explanation: LONG,
    },
  },
];
