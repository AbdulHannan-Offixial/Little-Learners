import type { BlockV2 } from "../typesV2";
import type { GalleryFixture } from "./fixtures";

const E17 = "🦉🦉🦉🦉🦉🦉🦉🦉x"; // 16 emoji code units + 1 = 17
const LINE121 =
  "This mistake line is one hundred twenty-one characters long so it sits one over the ShortText limit right here!!XXXXXXXXX";
const TEXT601 =
  "This is a longer explanation meant to push toward six hundred characters so the gallery can check wrapping, scrolling, and card growth without breaking the layout at three hundred sixty pixels wide. Children should still feel the tone is friendly even when the text is quite long. We keep going with more calm sentences about plants, maps, numbers, kindness online, and how computers follow steps. A teacher might use this paragraph to see if the feedback area stays readable when the model writes a full paragraph of help. Padding out carefully so we sit exactly at the six hundred character mark foX";

/** Intentionally invalid fixtures for backend tests. Not shown in the Gallery UI. */
export const INVALID_FIXTURES: GalleryFixture[] = [
  {
    id: "invalid-sentence-repeat-word",
    type: "sentence",
    label: "Invalid · sentence repeated word",
    expect: "invalid",
    reason: "sentence repeats 'the' ignoring case/punctuation",
    // Intentionally invalid for backend export tests.
    block: {
      type: "sentence",
      prompt: "Build the sentence.",
      words: ["The", "cat", "sat", "on", "the", "mat"],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-sentence-11-words",
    type: "sentence",
    label: "Invalid · sentence 11 words",
    expect: "invalid",
    reason: "sentence has 11 words (max 10)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "sentence",
      prompt: "Build the sentence.",
      words: ["One", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven."],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-scenario-no-good",
    type: "scenario",
    label: "Invalid · scenario no good choice",
    expect: "invalid",
    reason: "scenario has no choice with good: true",
    // Intentionally invalid for backend export tests.
    block: {
      type: "scenario",
      situation: "A friend looks sad. What do you do?",
      emoji: "😢",
      choices: [
        { text: "Ignore them", good: false, feedback: "Friends need kindness." },
        { text: "Tease them", good: false, feedback: "Teasing hurts." },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-scenario-4-choices",
    type: "scenario",
    label: "Invalid · scenario 4 choices",
    expect: "invalid",
    reason: "scenario has 4 choices (max 3)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "scenario",
      situation: "You see litter on the path. What do you do?",
      emoji: "🗑️",
      choices: [
        { text: "Pick it up", good: true, feedback: "Great!" },
        { text: "Walk past", good: false, feedback: "Try again." },
        { text: "Add more litter", good: false, feedback: "No." },
        { text: "Kick it aside", good: false, feedback: "No." },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-sort-empty-bucket",
    type: "sort",
    label: "Invalid · sort empty bucket",
    expect: "invalid",
    reason: "sort bucket 1 receives no items",
    // Intentionally invalid for backend export tests.
    block: {
      type: "sort",
      prompt: "Sort the animals.",
      buckets: [
        { name: "Pets", emoji: "🏠" },
        { name: "Wild", emoji: "🌲" },
      ],
      items: [
        { text: "Cat", bucket: 0 },
        { text: "Dog", bucket: 0 },
        { text: "Fish", bucket: 0 },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-sort-bucket-name-31",
    type: "sort",
    label: "Invalid · sort bucket name 31",
    expect: "invalid",
    reason: "sort bucket name is 31 characters (max 30)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "sort",
      prompt: "Sort the words.",
      buckets: [
        { name: "ABCDEFGHIJKLMNOPQRSTUVWXYZ12345", emoji: "📦" },
        { name: "Other", emoji: "📎" },
      ],
      items: [
        { text: "Alpha", bucket: 0 },
        { text: "Beta", bucket: 1 },
        { text: "Gamma", bucket: 0 },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-sort-item-case-dup",
    type: "sort",
    label: "Invalid · sort item case duplicate",
    expect: "invalid",
    reason: "sort item texts differ only by case",
    // Intentionally invalid for backend export tests.
    block: {
      type: "sort",
      prompt: "Sort the words.",
      buckets: [
        { name: "A", emoji: "🅰️" },
        { name: "B", emoji: "🅱️" },
      ],
      items: [
        { text: "Apple", bucket: 0 },
        { text: "apple", bucket: 1 },
        { text: "Banana", bucket: 1 },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-sort-bucket-oor",
    type: "sort",
    label: "Invalid · sort bucket out of range",
    expect: "invalid",
    reason: "sort item.bucket is out of range",
    // Intentionally invalid for backend export tests.
    block: {
      type: "sort",
      prompt: "Sort the words.",
      buckets: [
        { name: "Land", emoji: "⛰️" },
        { name: "Water", emoji: "🌊" },
      ],
      items: [
        { text: "Hill", bucket: 0 },
        { text: "Lake", bucket: 1 },
        { text: "Moon", bucket: 2 },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-order-dup-steps",
    type: "order",
    label: "Invalid · order duplicate steps",
    expect: "invalid",
    reason: "order has two identical step texts",
    // Intentionally invalid for backend export tests.
    block: {
      type: "order",
      prompt: "Put the steps in order.",
      steps: [
        { text: "Wash hands", emoji: "🧼" },
        { text: "Rinse well", emoji: "💧" },
        { text: "Wash hands", emoji: "😊" },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-order-2-steps",
    type: "order",
    label: "Invalid · order 2 steps",
    expect: "invalid",
    reason: "order has only 2 steps (min 3)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "order",
      prompt: "Put the steps in order.",
      steps: [
        { text: "Start", emoji: "1️⃣" },
        { text: "Finish", emoji: "2️⃣" },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-tap-two-correct",
    type: "tap",
    label: "Invalid · tap two correct",
    expect: "invalid",
    reason: "tap has two correct items (must be exactly one)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "tap",
      prompt: "Tap the animal.",
      items: [
        { emoji: "🐱", label: "Cat", correct: true },
        { emoji: "🐶", label: "Dog", correct: true },
        { emoji: "📘", label: "Book", correct: false },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-tap-no-correct",
    type: "tap",
    label: "Invalid · tap no correct",
    expect: "invalid",
    reason: "tap has no correct item",
    // Intentionally invalid for backend export tests.
    block: {
      type: "tap",
      prompt: "Tap the animal.",
      items: [
        { emoji: "📘", label: "Book", correct: false },
        { emoji: "🔑", label: "Key", correct: false },
        { emoji: "🪑", label: "Chair", correct: false },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-tap-label-case-dup",
    type: "tap",
    label: "Invalid · tap label case duplicate",
    expect: "invalid",
    reason: "tap labels differ only by case",
    // Intentionally invalid for backend export tests.
    block: {
      type: "tap",
      prompt: "Tap the fruit.",
      items: [
        { emoji: "🍎", label: "Apple", correct: true },
        { emoji: "🍏", label: "apple", correct: false },
        { emoji: "🍌", label: "Banana", correct: false },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-mistake-wrong-oor",
    type: "mistake",
    label: "Invalid · mistake wrong out of range",
    expect: "invalid",
    reason: "mistake.wrong is out of range",
    // Intentionally invalid for backend export tests.
    block: {
      type: "mistake",
      prompt: "Find the mistake.",
      items: ["2 + 2 = 4", "3 + 1 = 5", "4 + 0 = 4"],
      wrong: 5,
      fix: "3 + 1 = 4",
      explanation: "Three and one make four.",
    } as unknown as BlockV2,
  },
  {
    id: "invalid-mistake-2-lines",
    type: "mistake",
    label: "Invalid · mistake 2 lines",
    expect: "invalid",
    reason: "mistake has only 2 lines (min 3)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "mistake",
      prompt: "Find the mistake.",
      items: ["2 + 2 = 4", "3 + 1 = 5"],
      wrong: 1,
      fix: "3 + 1 = 4",
      explanation: "Three and one make four.",
    } as unknown as BlockV2,
  },
  {
    id: "invalid-mistake-line-121",
    type: "mistake",
    label: "Invalid · mistake line 121",
    expect: "invalid",
    reason: "mistake line is 121 characters (max 120)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "mistake",
      prompt: "Find the mistake.",
      items: ["2 + 2 = 4", LINE121, "4 + 0 = 4"],
      wrong: 1,
      fix: "A short fixed line.",
      explanation: "That long line was wrong.",
    } as unknown as BlockV2,
  },
  {
    id: "invalid-memory-cross-dup",
    type: "memory",
    label: "Invalid · memory cross-pair duplicate",
    expect: "invalid",
    reason: "memory reuses the same text across different pairs' a and b",
    // Intentionally invalid for backend export tests.
    block: {
      type: "memory",
      prompt: "Find the pairs.",
      pairs: [
        { a: "Sun", b: "Day" },
        { a: "Moon", b: "Sun" },
        { a: "Star", b: "Night" },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-memory-2-pairs",
    type: "memory",
    label: "Invalid · memory 2 pairs",
    expect: "invalid",
    reason: "memory has only 2 pairs (min 3)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "memory",
      prompt: "Find the pairs.",
      pairs: [
        { a: "Hot", b: "Cold" },
        { a: "Big", b: "Small" },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-truefalse-6",
    type: "truefalse",
    label: "Invalid · truefalse 6 statements",
    expect: "invalid",
    reason: "truefalse has 6 statements (max 5)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "truefalse",
      statements: [
        { text: "One is odd.", answer: true, explanation: "Odd." },
        { text: "Two is odd.", answer: false, explanation: "Even." },
        { text: "Three is odd.", answer: true, explanation: "Odd." },
        { text: "Four is odd.", answer: false, explanation: "Even." },
        { text: "Five is odd.", answer: true, explanation: "Odd." },
        { text: "Six is odd.", answer: false, explanation: "Even." },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-groups-missing-total",
    type: "groups",
    label: "Invalid · groups missing total",
    expect: "invalid",
    reason: "groups choices do not contain groups*per_group",
    // Intentionally invalid for backend export tests.
    block: {
      type: "groups",
      emoji: "⭐",
      groups: 2,
      per_group: 3,
      prompt: "How many in all?",
      choices: [4, 5, 7],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-groups-dup-choice",
    type: "groups",
    label: "Invalid · groups duplicate choice",
    expect: "invalid",
    reason: "groups choices contain a duplicate",
    // Intentionally invalid for backend export tests.
    block: {
      type: "groups",
      emoji: "⭐",
      groups: 2,
      per_group: 3,
      prompt: "How many in all?",
      choices: [6, 6, 9],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-groups-6",
    type: "groups",
    label: "Invalid · groups = 6",
    expect: "invalid",
    reason: "groups is 6 (max 5)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "groups",
      emoji: "⭐",
      groups: 6,
      per_group: 2,
      prompt: "How many in all?",
      choices: [10, 12, 14],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-groups-per-7",
    type: "groups",
    label: "Invalid · per_group = 7",
    expect: "invalid",
    reason: "per_group is 7 (max 6)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "groups",
      emoji: "⭐",
      groups: 2,
      per_group: 7,
      prompt: "How many in all?",
      choices: [12, 14, 16],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-match-left-case-dup",
    type: "match",
    label: "Invalid · match left case duplicate",
    expect: "invalid",
    reason: "match left values differ only by case",
    // Intentionally invalid for backend export tests.
    block: {
      type: "match",
      prompt: "Match the pairs.",
      pairs: [
        { left: "Cat", right: "Meow" },
        { left: "cat", right: "Purr" },
        { left: "Dog", right: "Bark" },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-explainer-9-steps",
    type: "explainer",
    label: "Invalid · explainer 9 steps",
    expect: "invalid",
    reason: "explainer has 9 steps (max 8)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "explainer",
      title: "Too many steps",
      animation: "fade_in",
      steps: [
        { emoji: "1️⃣", text: "One." },
        { emoji: "2️⃣", text: "Two." },
        { emoji: "3️⃣", text: "Three." },
        { emoji: "4️⃣", text: "Four." },
        { emoji: "5️⃣", text: "Five." },
        { emoji: "6️⃣", text: "Six." },
        { emoji: "7️⃣", text: "Seven." },
        { emoji: "8️⃣", text: "Eight." },
        { emoji: "9️⃣", text: "Nine." },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-explainer-extra-field",
    type: "explainer",
    label: "Invalid · explainer unknown field",
    expect: "invalid",
    reason: "explainer has unknown extra field 'color'",
    // Intentionally invalid for backend export tests.
    block: {
      type: "explainer",
      title: "Colors",
      animation: "fade_in",
      color: "blue",
      steps: [
        { emoji: "🔴", text: "Red is warm." },
        { emoji: "🔵", text: "Blue is cool." },
        { emoji: "🟢", text: "Green is calm." },
      ],
    } as unknown as BlockV2,
  },
  {
    id: "invalid-quiz-answer-oor",
    type: "quiz",
    label: "Invalid · quiz answer out of range",
    expect: "invalid",
    reason: "quiz answer index is out of range",
    // Intentionally invalid for backend export tests.
    block: {
      type: "quiz",
      question: "How many legs does a dog have?",
      options: ["Two", "Four"],
      answer: 3,
      explanation: "Dogs have four legs.",
    } as unknown as BlockV2,
  },
  {
    id: "invalid-numberline-span-21",
    type: "numberline",
    label: "Invalid · numberline span 21",
    expect: "invalid",
    reason: "numberline max-min is 21 (max 20)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "numberline",
      prompt: "Jump to the target.",
      min: 0,
      max: 21,
      start: 0,
      target: 10,
    } as unknown as BlockV2,
  },
  {
    id: "invalid-numberline-start-oor",
    type: "numberline",
    label: "Invalid · numberline start outside",
    expect: "invalid",
    reason: "numberline start is outside min..max",
    // Intentionally invalid for backend export tests.
    block: {
      type: "numberline",
      prompt: "Jump to the target.",
      min: 0,
      max: 10,
      start: -1,
      target: 5,
    } as unknown as BlockV2,
  },
  {
    id: "invalid-counting-21",
    type: "counting",
    label: "Invalid · counting 21",
    expect: "invalid",
    reason: "counting count is 21 (max 20)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "counting",
      emoji: "🍎",
      count: 21,
      prompt: "Tap each apple.",
    } as unknown as BlockV2,
  },
  {
    id: "invalid-story-emoji-17",
    type: "story",
    label: "Invalid · story emoji 17",
    expect: "invalid",
    reason: "story emoji is 17 characters (max 16)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "story",
      emoji: E17,
      text: "Once upon a time a kind child shared an apple.",
    } as unknown as BlockV2,
  },
  {
    id: "invalid-story-text-601",
    type: "story",
    label: "Invalid · story text 601",
    expect: "invalid",
    reason: "story text is 601 characters (max 600)",
    // Intentionally invalid for backend export tests.
    block: {
      type: "story",
      emoji: "📖",
      text: TEXT601,
    } as unknown as BlockV2,
  },
];
