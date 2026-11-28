import type { Lesson } from "./types";

export const SAMPLES: Lesson[] = [
  { title: "Counting to Five", subject: "Math", emoji: "🔢", blocks: [
    { type: "story", emoji: "🍎", text: "Mia picked some apples from the tree. Let’s count them together!" },
    { type: "counting", emoji: "🍎", count: 5, prompt: "Tap each apple to count it." },
    { type: "numberline", prompt: "Help the frog jump to 4.", min: 0, max: 6, start: 0, target: 4 },
    { type: "quiz", question: "Mia has 3 apples and picks 2 more. How many now?", options: ["4", "5", "6"], answer: 1, explanation: "3 and 2 more makes 5!" },
  ] },
  { title: "Why Plants Need Sun", subject: "Science", emoji: "🌱", blocks: [
    { type: "explainer", title: "How a plant grows", steps: [
      { emoji: "💧", text: "Roots drink water from the soil." },
      { emoji: "☀️", text: "Leaves catch sunlight." },
      { emoji: "🌿", text: "The plant uses water and sunlight to make food and grow." } ] },
    { type: "match", prompt: "Match each plant part to its job.", pairs: [
      { left: "Roots", right: "Drink water" }, { left: "Leaves", right: "Catch sunlight" }, { left: "Stem", right: "Holds the plant up" } ] },
    { type: "diagram", prompt: "Tap the numbers on the tree.", emoji: "🌳", labels: [
      { x: 45, y: 32, name: "Leaves", info: "Leaves catch sunlight to make food." },
      { x: 50, y: 80, name: "Trunk", info: "The trunk holds the tree up and carries water." } ] },
    { type: "quiz", question: "What do plants need to make food?", options: ["Sunlight", "Candy", "Snow"], answer: 0, explanation: "Plants use sunlight, water and air to make food." },
  ] },
  { title: "Rhyming Words", subject: "English", emoji: "📚", blocks: [
    { type: "story", emoji: "🐱", text: "A cat sat on a hat. Cat and hat sound the same at the end. Words like that are called rhymes!" },
    { type: "match", prompt: "Match the words that rhyme.", pairs: [
      { left: "Cat", right: "Hat" }, { left: "Dog", right: "Log" }, { left: "Sun", right: "Fun" } ] },
    { type: "flashcard", cards: [
      { emoji: "🐱", front: "Cat", back: "Rhymes with hat" }, { emoji: "🐶", front: "Dog", back: "Rhymes with log" }, { emoji: "☀️", front: "Sun", back: "Rhymes with fun" } ] },
    { type: "quiz", question: "Which word rhymes with “bee”?", options: ["Tree", "Dog", "Cup"], answer: 0, explanation: "Bee and tree end with the same sound." },
  ] },
  { title: "Our Planet Earth", subject: "Geography", emoji: "🌍", blocks: [
    { type: "story", emoji: "🌍", text: "We live on a big round planet called Earth. It has land, like mountains and deserts, and lots of water, like oceans and rivers." },
    { type: "quiz", question: "Which covers more of Earth?", options: ["Land", "Water"], answer: 1, explanation: "Oceans cover about 7 out of every 10 parts of Earth." },
  ] },
  { title: "What Is a Computer?", subject: "Computer", emoji: "💻", blocks: [
    { type: "explainer", title: "How a computer works", steps: [
      { emoji: "⌨️", text: "Input: you tell the computer something, like typing." },
      { emoji: "🧠", text: "Process: the computer works it out." },
      { emoji: "🖥️", text: "Output: it shows you the answer on the screen." } ] },
    { type: "quiz", question: "Which one is an input device?", options: ["Keyboard", "Screen", "Speaker"], answer: 0, explanation: "You use a keyboard to send things in." },
  ] },
];
