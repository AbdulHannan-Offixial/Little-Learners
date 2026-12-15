# Retrieval diagnosis

Built from `retrieval_v1_vs_v2.json` (prior miss list), FAISS probes on `data/index_v2`, topic-mode queries, and a corrected question-mode re-run (compound topics: hit if any part matches).

## 1. NEW index misses by reason (prior eval)

Total misses: **100**

- `below 0.45`: **66**
- `failed keyword check`: **25**
- `off-topic`: **6**
- `nothing returned`: **3**

### below 0.45 (66)

- **[Computer Science / Algorithms]** What are the correct steps for brushing your teeth, and why is their order important?  (top=`Algorithm`, score=0.3398103713989258)
- **[Computer Science / Algorithms]** You want a robot to walk from its starting point, move forward three steps, turn right, and move forward two steps. Write the instructions in the correct order.  (top=`Algorithm`, score=0.39028552174568176)
- **[Computer Science / Algorithms]** A robot is told to repeat these instructions: move forward, turn left, and move forward. If it repeats the instructions three times, how many times will it move forward and how many times will it turn left?  (top=`Computer`, score=0.4158993363380432)
- **[Computer Science / Programming]** A program should make a character jump when the space key is pressed. What condition should the program check, and what action should it perform?  (top=`Wikijunior:How Things Work/GUI (Graphical User Interface)`, score=0.44984450936317444)
- **[Computer Science / Networks and Internet]** A tablet is connected to Wi-Fi, but it cannot open any websites. Does this always mean the tablet is broken? Give two possible reasons.  (top=`Computer network`, score=0.43076780438423157)
- **[Computer Science / Digital Safety]** You receive a message saying you have won a free tablet, but you must enter your name, home address, and password to claim it. What should you do and why?  (top=`Computer`, score=0.4023512005805969)
- **[Computer Science / Digital Safety]** A friend wants to post a photograph of you online without asking. Why should you talk about it first, and what should you do if you are uncomfortable?  (top=`Internet`, score=0.44810253381729126)
- **[English / Verbs]** Identify the action word in this sentence: The dog barks loudly.  (top=`Verb`, score=0.4335189461708069)
- **[English / Adjectives]** Find the adjective in this sentence: The small cat is sleeping.  (top=`Verb`, score=0.4467960596084595)
- **[English / Grammar]** Choose the correct word: She ___ a good student. (is, are, am)  (top=`Verb`, score=0.41825491189956665)
- **[English / Reading]** Read the sentence: Sara has a yellow bag. What colour is Sara's bag?  (top=`Sentence`, score=0.3731260895729065)
- **[English / Reading]** Read the sentence: The children play football in the park. Where do the children play football?  (top=`Sentence`, score=0.36374759674072266)
- **[English / Verbs]** Change this sentence into the past tense: I play cricket every day.  (top=`Verb`, score=0.32830551266670227)
- **[English / Grammar]** Choose the correct word: There ___ three pencils on the table. (is, are, am)  (top=`Pronoun`, score=0.4321538805961609)
- **[English / Punctuation]** Add the correct punctuation and capitalization: what is your favourite colour  (top=`Adjective`, score=0.3546152114868164)
- **[English / Punctuation]** Rewrite this sentence with correct capitalization and punctuation: my brother lives in karachi  (top=`Punctuation`, score=0.288129985332489)
- **[English / Alphabet]** Arrange these words in alphabetical order: mango, apple, banana, and orange.  (top=`Alphabet`, score=0.4393244683742523)
- **[English / Reading]** Read the passage: Ayesha planted some seeds in a pot. She watered them every morning and placed the pot near a sunny window. After a few days, green leaves appeared. Where did Ayesha place the pot?  (top=`Sentence`, score=0.4329182505607605)
- **[English / Grammar]** Choose the correct verb: Every morning, Sara ___ her teeth. (brush, brushes, brushing)  (top=`Noun`, score=0.3987520933151245)
- **[English / Sentences]** Identify the complete subject and complete predicate in this sentence: The three playful puppies chased a ball across the garden.  (top=`Verb`, score=0.4048043489456177)
- **[English / Grammar]** Correct the grammatical mistake and explain the correction: She don't like eating carrots.  (top=`Punctuation`, score=0.3836734890937805)
- **[English / Punctuation]** Rewrite this sentence using correct capitalization, commas, and apostrophes: ali sara and hamza visited their teachers house  (top=`Punctuation`, score=0.37599897384643555)
- **[English / Alphabet]** Arrange these words in alphabetical order: grape, grass, green, and grow. Pay attention to the letters after the first letter.  (top=`Alphabet`, score=0.4292444586753845)
- **[Geography / Landforms]** What is a valley?  (top=`River`, score=0.44488656520843506)
- **[Geography / Maps]** On a map, 1 centimetre represents 5 kilometres. What real-world distance does 4 centimetres represent?  (top=`Earth`, score=0.369590163230896)
- **[Mathematics / Numbers]** What number comes after 49?  (top=`Wikijunior:Introduction to Mathematics/Counting`, score=0.44044023752212524)
- **[Mathematics / Subtraction]** There are 15 birds on a tree. Five fly away. How many birds remain?  (top=`Wikijunior:Introduction to Mathematics/Counting`, score=0.37399446964263916)
- **[Mathematics / Geometry]** How many sides does a triangle have?  (top=`Geometry`, score=0.41959893703460693)
- **[Mathematics / Measurement]** How many centimetres are there in 1 metre?  (top=`Measurement`, score=0.35105079412460327)
- **[Mathematics / Numbers]** Which number is greater: 18 or 23?  (top=`Wikijunior:Introduction to Mathematics/Counting`, score=0.415023535490036)
- **[Mathematics / Geometry]** How many corners does a square have?  (top=`Fraction (mathematics)`, score=0.4001206159591675)
- **[Mathematics / Addition]** A library has 125 storybooks and buys 87 more. How many storybooks does it have now?  (top=`Wikijunior:Introduction to Mathematics/Adding`, score=0.36814630031585693)
- **[Mathematics / Subtraction]** A shop has 250 balloons and sells 136. How many balloons are left?  (top=`Wikijunior:Introduction to Mathematics/Fractions`, score=0.3676173686981201)
- **[Mathematics / Multiplication]** A box contains 12 pencils. How many pencils are there in 6 boxes?  (top=`Wikijunior:Introduction to Mathematics/Fractions`, score=0.32886719703674316)
- **[Mathematics / Geometry]** A rectangle is 8 cm long and 5 cm wide. What is its perimeter?  (top=`Geometry`, score=0.37150830030441284)
- **[Mathematics / Measurement]** A ribbon is 2 metres long. How many centimetres long is the ribbon?  (top=`Addition`, score=0.32602936029434204)
- **[Mathematics / Numbers]** Arrange these numbers from smallest to largest: 45, 12, 67, 29.  (top=`Wikijunior:Introduction to Mathematics/Counting`, score=0.3796321749687195)
- **[Mathematics / Addition]** A farmer collects 248 eggs on Monday and 176 eggs on Tuesday. How many eggs does the farmer collect altogether?  (top=`Wikijunior:Introduction to Mathematics/Adding`, score=0.3808268904685974)
- **[Mathematics / Subtraction]** A school has 500 students. If 238 are girls, how many are boys?  (top=`Addition`, score=0.3233562707901001)
- **[Mathematics / Multiplication]** A cinema has 9 rows with 8 seats in each row. How many seats are there altogether?  (top=`Multiplication`, score=0.34230175614356995)
- **[Mathematics / Division]** A baker packs 96 biscuits into boxes containing 8 biscuits each. How many boxes are needed?  (top=`Wikijunior:Introduction to Mathematics/Fractions`, score=0.39141082763671875)
- **[Mathematics / Geometry]** A square has sides that are each 6 cm long. What is its perimeter?  (top=`Geometry`, score=0.4038572311401367)
- **[Mathematics / Measurement]** A bottle contains 750 millilitres of water. How many millilitres are needed to make 1 litre?  (top=`Measurement`, score=0.3143993020057678)
- **[Mathematics / Decimals]** What is 5.6 - 2.4?  (top=`Subtraction`, score=0.3622593879699707)
- **[Mathematics / Percentages]** A toy costs 100 rupees. It has a 10% discount. How many rupees are taken off the price?  (top=`Subtraction`, score=0.34673836827278137)
- **[Mathematics / Numbers]** What is the smallest three-digit number that can be made using the digits 4, 2 and 7 exactly once?  (top=`Wikijunior:Introduction to Mathematics/Counting`, score=0.43712031841278076)
- **[Mathematics / Addition]** A school collected 1,245 books in January and 1,378 books in February. It donated 956 books. How many books remained?  (top=`Wikijunior:Introduction to Mathematics/Adding`, score=0.35539689660072327)
- **[Mathematics / Multiplication]** A school orders 24 boxes of crayons. Each box contains 18 crayons. How many crayons does the school order altogether?  (top=`Addition`, score=0.3783802390098572)
- **[Mathematics / Division]** A factory produces 1,260 toys and packs them equally into 15 boxes. How many toys go into each box?  (top=`Fraction (mathematics)`, score=0.3753141164779663)
- **[Mathematics / Geometry]** A rectangular garden is 12 metres long and 7 metres wide. What is its area and perimeter?  (top=`Geometry`, score=0.4220461845397949)
- **[Mathematics / Decimals]** Mia buys a notebook for 2.75 rupees and a pen for 1.50 rupees. How much does she spend altogether, and how much change does she receive from 5 rupees?  (top=`Subtraction`, score=0.43173035979270935)
- **[Mathematics / Percentages]** A class has 40 students. If 25% of them are absent, how many students are absent and how many are present?  (top=`Percentage`, score=0.35194796323776245)
- **[Mathematics / Fractions]** A water tank is 3/4 full. If its total capacity is 40 litres, how many litres of water are in the tank?  (top=`Fraction (mathematics)`, score=0.44613102078437805)
- **[Social Science / History]** What is a historical monument?  (top=`History`, score=0.43510857224464417)
- **[Social Science / Communities]** Name three people who help a community.  (top=`Community`, score=0.3976108133792877)
- **[Social Science / Human Rights]** Why should we treat people equally and with respect?  (top=`Human rights`, score=0.4477589428424835)
- **[Social Science / Society]** Why do societies need rules?  (top=`Economics`, score=0.4224248230457306)
- **[Social Science / Communities]** How can children help make their neighbourhood a better place?  (top=`Wikijunior:Languages`, score=0.3981538414955139)
- **[Social Science / Democracy]** Why should people listen respectfully to different opinions during a group decision?  (top=`Wikijunior:World Religions/Atheism`, score=0.39482736587524414)
- **[Social Science / Economics]** What is saving money, and why is it useful?  (top=`Wikijunior:Introduction to Mathematics/Counting`, score=0.43235665559768677)
- **[Social Science / Communities]** A community park is full of rubbish and has broken play equipment. Suggest three actions residents could take to improve it.  (top=`Wikijunior:Water Safety/Backyard Pools`, score=0.41015759110450745)
- **[Social Science / Government]** A town has a shortage of clean drinking water. Why might the local government need to work with other organisations and residents to solve the problem?  (top=`Natural resource`, score=0.3897109031677246)
- **[Social Science / Economics]** You have 100 coins. A notebook costs 40 coins and a toy costs 70 coins. Can you buy both? If not, what choices could you make?  (top=`Wikijunior:Introduction to Mathematics/Adding`, score=0.3761789798736572)
- **[Social Science / Population]** A village has 500 people. Then 40 people move into the village and 15 people move away. What is the new population, and how did it change?  (top=`Addition`, score=0.37445518374443054)
- **[Social Science / Human Rights]** A child in a classroom is not allowed to join a group activity because of a physical disability. Why is this unfair, and what could the teacher do?  (top=`Wikijunior:World Religions/Atheism`, score=0.38287490606307983)
- **[Social Science / Human Rights and Society]** A community is planning a new school. Why should children, parents, teachers, and people with disabilities all have a chance to share their ideas?  (top=`Community`, score=0.39935657382011414)

### failed keyword check (25)

- **[Computer Science / Hardware]** What is a monitor used for?  (top=`Computer monitor`, score=0.6269271373748779)
- **[Computer Science / Output Devices]** Which computer device produces sound?  (top=`Computer`, score=0.6134439706802368)
- **[Computer Science / Digital Safety]** Should you share your password with a stranger online?  (top=`Password`, score=0.4932957887649536)
- **[Computer Science / Digital Safety]** What should you do if a stranger sends you a strange message online?  (top=`Internet`, score=0.48758044838905334)
- **[Computer Science / Hardware]** How is a desktop computer different from a laptop?  (top=`Computer`, score=0.7578337788581848)
- **[Computer Science / Storage]** Why should you save your work while using a computer?  (top=`Computer`, score=0.49332141876220703)
- **[Computer Science / Digital Safety]** Why should you avoid clicking links in messages from people you do not know?  (top=`Internet`, score=0.4767550528049469)
- **[Computer Science / Hardware]** A computer has a keyboard, mouse, monitor, and speakers. Which devices are used for input, and which are used for output?  (top=`Output device`, score=0.6239725947380066)
- **[English / Grammar]** Write the plural form of the noun mouse.  (top=`Noun`, score=0.5065869092941284)
- **[Geography / Landforms]** What is a plain in geography?  (top=`Wikijunior:South America/Argentina`, score=0.5305271148681641)
- **[Geography / Landforms]** How is a plateau different from a plain?  (top=`Wikijunior:North America/United States/Washington`, score=0.4772685170173645)
- **[Geography / Landforms]** What is a peninsula?  (top=`India`, score=0.4802634119987488)
- **[Geography / Natural Resources]** Why is fertile soil important to farmers?  (top=`Tropical rainforest`, score=0.46948936581611633)
- **[Geography / Landforms]** How can flowing rivers help create valleys over a very long time?  (top=`River`, score=0.5981895923614502)
- **[Mathematics / Division]** Share 20 sweets equally among 4 children. How many sweets does each child get?  (top=`Fraction (mathematics)`, score=0.5969725847244263)
- **[Mathematics / Decimals]** What is 0.5 + 0.5?  (top=`Addition`, score=0.5377519726753235)
- **[Mathematics / Decimals]** What is 2.5 + 1.3?  (top=`Wikijunior:Introduction to Mathematics/Adding`, score=0.542637825012207)
- **[Social Science / History]** What is the difference between the past and the present?  (top=`Verb`, score=0.5881614685058594)
- **[Social Science / Culture]** Why do people in different parts of the world eat different foods?  (top=`Food`, score=0.5225715041160583)
- **[Social Science / Communities]** Why should people keep their community clean?  (top=`Wikijunior:How Things Work/Flush Toilet`, score=0.4934687614440918)
- **[Social Science / History]** How has transportation changed from the past to the present?  (top=`Wikijunior:How Things Work/Wheel`, score=0.5364294052124023)
- **[Social Science / Society]** What is the difference between a rule and a law?  (top=`Saudi Arabia`, score=0.4716404676437378)
- **[Social Science / Population]** Why do people move from one place to another?  (top=`Culture`, score=0.4911080598831177)
- **[Social Science / History]** A museum displays an old farming tool and a modern farming machine. What can these objects teach us about changes in people's lives?  (top=`Earth`, score=0.5310531854629517)
- **[Social Science / Culture and Society]** A new family moves into a neighbourhood and speaks a different language. How can other children help the family feel welcome?  (top=`Wikijunior:Languages`, score=0.49883997440338135)

### off-topic (6)

- **[Computer Science / Programming]** A student writes a program that tells a character to move forward five times, but the character moves only four times. What might be wrong, and how can the student fix it?  (top=`Wikijunior:How Things Work/GUI (Graphical User Interface)`, score=0.4534406065940857)
- **[Computer Science / Computers and Programming]** Imagine you are designing a simple computer game. Describe three things the game needs, including an input, a process, and an output.  (top=`Computer`, score=0.5793794989585876)
- **[Geography / Natural Resources]** A village cuts down many trees without planting new ones. Describe two possible effects this could have on the environment.  (top=`Earth`, score=0.46064719557762146)
- **[Mathematics / Measurement]** A journey is 3 kilometres and 450 metres long. How many metres is the journey altogether?  (top=`Addition`, score=0.45941656827926636)
- **[Social Science / Traditions]** What is a festival?  (top=`Pakistan`, score=0.49309298396110535)
- **[Social Science / Economics]** What is money used for?  (top=`Economy`, score=0.4682121276855469)

### nothing returned (3)

- **[English / Reading]** Read the passage: Bilal forgot his lunch at home. His friend shared a sandwich with him during the school break. Why did Bilal's friend share a sandwich?  (top=`None`, score=None)
- **[English / Reading]** Read the passage: A farmer noticed that birds were eating the seeds he had planted. Instead of frightening the birds away, he scattered extra seeds in a separate corner of his garden. The birds began eating those seeds, leaving most of his crops untouched. What problem did the farmer face, and how did he solve it?  (top=`None`, score=None)
- **[Mathematics / Measurement]** How many days are there in one week?  (top=`None`, score=None)

## 2. Worst topics — raw top-4 before filters

### Computers and Programming (Computer Science)

Keyword-check topic words: `['computers', 'programming']`

**Q:** Imagine you are designing a simple computer game. Describe three things the game needs, including an input, a process, and an output.

- Topic words used: `['computers', 'programming']`
- **Verdict: EVAL**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Computer | Computer Science | 0.579 | (kept) | Two things that often define a computer are that it responds to a specific instruction set in a well-defined manner, and that it can execute ... |
| 2 | Computer | Computer Science | 0.545 | (kept) | A computer is a machine that uses electronics to input, process, store, and output data. Data is information such as numbers, words, and lists. Input ... |
| 3 | Wikijunior:How Things Work/GUI (Graphical User Interface) | Computer Science | 0.503 | failed keyword check | How does it get power? It required electricity to be displayed, usually in a monitor, but it can also use other visual output like projectors ... |
| 4 | Computer | Computer Science | 0.498 | (kept) | Modern computers are electronic computer hardware. They do mathematical arithmetic very quickly, but computers do not really "think." They only follow the instructions in their ... |

### Culture and Society (Social Science)

Keyword-check topic words: `['culture', 'society']`

**Q:** A new family moves into a neighbourhood and speaks a different language. How can other children help the family feel welcome?

- Topic words used: `['culture', 'society']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Wikijunior:Languages | English | 0.499 | failed keyword check | It is important for children to know and understand varieties of language because it has lot of advantages and would be helpful to them in ... |
| 2 | Wikijunior:Languages | English | 0.472 | failed keyword check | This book is targeted at readers within the range of 8–12 years old. This is intended to be a basic introduction for kids to learn ... |
| 3 | Wikijunior:Ancient Civilizations/Romans | Social Science | 0.422 | below 0.45 | To try to prevent the dangers since that time, at night three men met on the threshold, one armed with an ax, the second with ... |
| 4 | United States | Geography | 0.401 | below 0.45 | Several insular territories grant official recognition to their native languages, along with English: Samoan and Chamorro are recognized by American Samoa and Guam, respectively; Carolinian ... |

### Decimals (Mathematics)

Keyword-check topic words: `['decimals']`

**Q:** What is 0.5 + 0.5?

- Topic words used: `['decimals']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Addition | Mathematics | 0.538 | failed keyword check | Not to be confused with building extensions which are also called additions. In mathematics, addition, represented by the symbol +, is an operation which combines ... |
| 2 | Addition | Mathematics | 0.505 | failed keyword check | In arithmetic, addition is the operation where two or more numbers called "addends" are used to make a new number, which is the "sum" or ... |
| 3 | Wikijunior:Introduction to Mathematics/Adding | Mathematics | 0.503 | failed keyword check | the terms are 2 and 3 and the sum is 5. We use addition when we make a deposit to our bank account, when we ... |
| 4 | Addition | Mathematics | 0.501 | failed keyword check | For example, there are objects in two groups (as shown on the right). The objects are various shapes, where one group has 3 of them ... |

**Q:** What is 2.5 + 1.3?

- Topic words used: `['decimals']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Wikijunior:Introduction to Mathematics/Adding | Mathematics | 0.543 | failed keyword check | the terms are 2 and 3 and the sum is 5. We use addition when we make a deposit to our bank account, when we ... |
| 2 | Wikijunior:Introduction to Mathematics/Adding | Mathematics | 0.504 | failed keyword check | Addition is an operation which allows us to find out how many we have when we combine two or more sets of objects. We can ... |
| 3 | Addition | Mathematics | 0.479 | failed keyword check | For example, there are objects in two groups (as shown on the right). The objects are various shapes, where one group has 3 of them ... |
| 4 | Addition | Mathematics | 0.472 | failed keyword check | In arithmetic, addition is the operation where two or more numbers called "addends" are used to make a new number, which is the "sum" or ... |

### Geometry (Mathematics)

Keyword-check topic words: `['geometry']`

**Q:** How many sides does a triangle have?

- Topic words used: `['geometry']`
- **Verdict: FILTER**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Geometry | Mathematics | 0.420 | below 0.45 | Geometry (from Ancient Greek: Γεωμετρία (romanized: Geometria (English: "Land measurement") derived from Γη (romanized: Ge; English: "Earth" or "land") and also derived from Μέτρον) (romanized: ... |
| 2 | United States | Geography | 0.385 | subject filter | The American flag is made up of 50 stars on a blue background and has 13 stripes, seven red and six white. It is one ... |
| 3 | Wikijunior:Shapes | Mathematics | 0.378 | below 0.45 | This book is intended to be used to familiarize people with different shapes. Each page should contain two pictures: a picture of the shape and ... |
| 4 | Addition | Mathematics | 0.374 | below 0.45 | For example, there are objects in two groups (as shown on the right). The objects are various shapes, where one group has 3 of them ... |

**Q:** How many corners does a square have?

- Topic words used: `['geometry']`
- **Verdict: FILTER**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Fraction (mathematics) | Mathematics | 0.400 | below 0.45 | A room where 14 of the people are girls, has 1 girl for every 4 people. A cake can be thought of as being made ... |
| 2 | Geometry | Mathematics | 0.389 | below 0.45 | Geometry (from Ancient Greek: Γεωμετρία (romanized: Geometria (English: "Land measurement") derived from Γη (romanized: Ge; English: "Earth" or "land") and also derived from Μέτρον) (romanized: ... |
| 3 | Wikijunior:Shapes | Mathematics | 0.369 | below 0.45 | This book is intended to be used to familiarize people with different shapes. Each page should contain two pictures: a picture of the shape and ... |
| 4 | Geometry | Mathematics | 0.348 | below 0.45 | Geometry starts with a few simple ideas that are thought to be true, called axioms. Such as: A point is shown on paper by touching ... |

### Grammar (English)

Keyword-check topic words: `['grammar']`

**Q:** Choose the correct word: She ___ a good student. (is, are, am)

- Topic words used: `['grammar']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Verb | English | 0.418 | below 0.45 | The gerund-particle sometimes looks like a noun. This is especially true when it is used as a subject, as in the following example: Running is ... |
| 2 | Verb | English | 0.408 | below 0.45 | Sometimes a verb and an adjective can have the same shape. Usually this happens with participles. For example, the present participle interesting and the adjective ... |
| 3 | Verb | English | 0.405 | below 0.45 | Verbs cannot change for number, so if you can make the word plural, it is a noun, not a verb. For example, "this drawing is ... |
| 4 | Wikijunior:Introduction to Mathematics/Counting | Mathematics | 0.404 | subject filter | When a number word is used as an adjective instead of as a noun, it changes. If the number word is one, two, or three, ... |

**Q:** Choose the correct word: There ___ three pencils on the table. (is, are, am)

- Topic words used: `['grammar']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Wikijunior:Introduction to Mathematics/Counting | Mathematics | 0.465 | subject filter | When a number word is used as an adjective instead of as a noun, it changes. If the number word is one, two, or three, ... |
| 2 | Pronoun | English | 0.432 | below 0.45 | This table shows all the personal pronouns in English that are commonly used today. A subject pronoun can replace a noun that is the subject ... |
| 3 | Multiplication | Mathematics | 0.430 | subject filter | Multiplication is an arithmetic operation for finding the product of two numbers in mathematics, and is the opposite of division. It is often represented by ... |
| 4 | Noun | English | 0.414 | below 0.45 | Common nouns are general names. Sometimes the same word can be either a common noun or a proper noun, depending on how it is used; ... |

### Human Rights and Society (Social Science)

Keyword-check topic words: `['human', 'rights', 'society']`

**Q:** A community is planning a new school. Why should children, parents, teachers, and people with disabilities all have a chance to share their ideas?

- Topic words used: `['human', 'rights', 'society']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Community | Social Science | 0.399 | below 0.45 | A community is a collection of living creatures that share a common habitat. They are frequently interested in the same things. People in human groups ... |
| 2 | Wikijunior:World Religions/Atheism | Social Science | 0.387 | below 0.45 | In 2005, the Kansas school board voted to allow Intelligent Design —the idea that the complexity of the world can only be explained by its ... |
| 3 | Wikijunior:Languages | English | 0.361 | below 0.45 | It is important for children to know and understand varieties of language because it has lot of advantages and would be helpful to them in ... |
| 4 | Wikijunior:South America/Colombia | Geography | 0.349 | below 0.45 | What is school like in Colombia? Most Colombian kids go to primary school between the ages of 6 and 11. Primary schooling is paid for ... |

### Landforms (Geography)

Keyword-check topic words: `['landforms']`

**Q:** What is a plain in geography?

- Topic words used: `['landforms']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Wikijunior:South America/Argentina | Geography | 0.531 | failed keyword check | The Pampa (meaning 'plain' in the Native American Quechua language) is a fertile plain around Buenos Aires in Argentina. It is made up of most ... |
| 2 | Geometry | Mathematics | 0.469 | subject filter | Geometry (from Ancient Greek: Γεωμετρία (romanized: Geometria (English: "Land measurement") derived from Γη (romanized: Ge; English: "Earth" or "land") and also derived from Μέτρον) (romanized: ... |
| 3 | Geometry | Mathematics | 0.435 | subject filter | Plane and solid geometry, as described by Euclid in his textbook Elements, is called "Euclidean Geometry". This was simply called "geometry" for centuries. In the ... |
| 4 | Geometry | Mathematics | 0.422 | subject filter | Plane geometry can be used to measure the area and perimeter of a flat shape. Solid geometry can measure a solid shape's volume and surface ... |

**Q:** What is a valley?

- Topic words used: `['landforms']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | River | Geography | 0.445 | below 0.45 | The start of a river is called the source or head water. The part of the river that is near the source is called a ... |
| 2 | River | Geography | 0.440 | below 0.45 | A river is a stream of water that flows through a channel on the surface of the ground. The passage where the river flows is ... |
| 3 | Mountain | Geography | 0.439 | below 0.45 | Block mountains are caused by faults in the crust: a seam where rocks can move past each other. When rocks on one side of a ... |
| 4 | River | Geography | 0.405 | below 0.45 | A meander is a bend or curve in a river. The mouth of a river is where the river enters the sea, ocean or lake. ... |

### Measurement (Mathematics)

Keyword-check topic words: `['measurement']`

**Q:** How many centimetres are there in 1 metre?

- Topic words used: `['measurement']`
- **Verdict: FILTER**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Measurement | Mathematics | 0.351 | below 0.45 | Measurement means compare to a fix standard value. To measure something is to give a number to some property of the thing. Measuring something puts ... |
| 2 | Earth | Geography | 0.346 | subject filter | Earth's shape is a spheroid: not quite a sphere because it is slightly squashed on the top and bottom. The shape is called an oblate ... |
| 3 | Number | Mathematics | 0.333 | below 0.45 | When dealing with larger numbers than this, there are two different ways of naming the numbers in English. Under the "long scale", a new name ... |
| 4 | Earth | Geography | 0.332 | subject filter | Earth is one of the eight planets in the Solar System. There are also thousands of small bodies which move around the Sun. The Solar ... |

**Q:** How many days are there in one week?

- Topic words used: `['measurement']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Wikijunior:Solar System/Mercury | Social Science | 0.437 | subject filter | How long is a day on this planet? Mercury rotates (spins around) much more slowly than the Earth. It takes Mercury 58 days to spin ... |
| 2 | Wikijunior:Solar System/Earth | Geography | 0.427 | subject filter | How long is a day on this planet? A day on Earth is 24 hours long. That's daytime and night time. A 24 hour day ... |
| 3 | Wikijunior:Solar System/Mercury | Social Science | 0.416 | subject filter | How long is a year on Mercury? Mercury has the shortest year in the Solar System. It is about 88 Earth days long. It used ... |
| 4 | Wikijunior:Solar System/Mars | Social Science | 0.403 | subject filter | How long is a day and year on this planet? One day on Mars is only 39 minutes and 35 seconds longer than a day ... |

### Networks and Internet (Computer Science)

Keyword-check topic words: `['networks', 'internet']`

**Q:** A tablet is connected to Wi-Fi, but it cannot open any websites. Does this always mean the tablet is broken? Give two possible reasons.

- Topic words used: `['networks', 'internet']`
- **Verdict: FILTER**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Computer network | Computer Science | 0.431 | below 0.45 | A network must be connected with appropriate hardware. This can be wired or wireless. For a simple LAN, computers, media and peripherals are sufficient. WANs ... |
| 2 | Internet | Computer Science | 0.412 | below 0.45 | The Internet is used for many things, such as electronic mail, online chat, file transfer and other documents of the World Wide Web. The most ... |
| 3 | Computer mouse | Computer Science | 0.379 | below 0.45 | On most computers, the user can move the mouse to move the cursor in the same direction. To choose something that is on the screen, ... |
| 4 | Internet | Computer Science | 0.370 | below 0.45 | The Internet makes communication easy. Yet, communication can be dangerous, too. People often send secret information, and sometimes other people can steal that information. They ... |

### Reading (English)

Keyword-check topic words: `['reading']`

**Q:** Read the sentence: Sara has a yellow bag. What colour is Sara's bag?

- Topic words used: `['reading']`
- **Verdict: DATA GAP**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Sun | Social Science | 0.415 | subject filter | This distance is called 1 Astronomical Unit (AU). The Sun is also part of the Milky Way galaxy, slowly orbiting around the galaxy’s center at ... |
| 2 | Color | Social Science | 0.376 | subject filter | Color (or colour in Commonwealth English; see spelling differences) is a property of light. The following are the most common color names: Primary colors can ... |
| 3 | Sentence | English | 0.373 | below 0.45 | A phrase or clause is part of a sentence.p773–777 This is an example of a sentence: The dog is happy. In this sentence, The dog ... |
| 4 | Rainbow | Social Science | 0.369 | subject filter | Rainbows are actually circular in shape, and this is usually shown when seeing water droplets below your observable horizon. The rainbow has no definite number ... |

**Q:** Read the sentence: The children play football in the park. Where do the children play football?

- Topic words used: `['reading']`
- **Verdict: FILTER**

| # | Title | Subject | Score | Removed by | First 25 words |
|---|-------|---------|------:|------------|----------------|
| 1 | Wikijunior:Asia/China | Geography | 0.414 | subject filter | What sports are played in China? Some sports that are widely played in China are badminton and football. Ping Pong would usually be played in ... |
| 2 | Sentence | English | 0.364 | below 0.45 | Here are some sentences written in Basic English: The sky is blue. The baby is smiling. Jesse is reading a book. This is the road ... |
| 3 | Wikijunior:South America/Brazil | Geography | 0.356 | subject filter | What is School like in Brazil? School varies in Brazil, there are many excellent schools to go. However, they are private schools and cost a ... |
| 4 | Wikijunior:Human Body/Anatomy | Social Science | 0.349 | subject filter | Your body has a built-in defence system to fight off bacteria and viruses that could make you ill. In children especially, three organs play a ... |

## 3. Topic mode (new index)

Overall: **98.3%** (57/58 distinct topics)

| Subject | Hit rate |
|---------|---------:|
| Computer Science | 92.9% (13/14) |
| English | 100.0% (10/10) |
| Geography | 100.0% (12/12) |
| Mathematics | 100.0% (10/10) |
| Social Science | 100.0% (12/12) |

### Topics that miss

- **[Computer Science / Output Devices]** queries=['output devices']  reason=`output devices:failed keyword check` top=`None`

## 4. Corrected question mode (compound on-topic fix)

- Overall: **old 46.4%** (116/250) vs **new 60.4%** (151/250)

| Subject | Old | New |
|---------|----:|----:|
| Computer Science | 70.0% (35/50) | 68.0% (34/50) |
| English | 54.0% (27/50) | 62.0% (31/50) |
| Geography | 44.0% (22/50) | 84.0% (42/50) |
| Mathematics | 24.0% (12/50) | 34.0% (17/50) |
| Social Science | 40.0% (20/50) | 54.0% (27/50) |

