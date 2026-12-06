# Retrieval eval: old index vs new index

- Questions: 250
- Overall hit rate: **old 46.0%** (115/250) vs **new 60.0%** (150/250)
- Avg time / question: old 1.720s vs new 1.765s

## Hit rate per subject

| Subject | Old | New |
|---------|----:|----:|
| Computer Science | 68.0% (34/50) | 66.0% (33/50) |
| English | 54.0% (27/50) | 62.0% (31/50) |
| Geography | 44.0% (22/50) | 84.0% (42/50) |
| Mathematics | 24.0% (12/50) | 34.0% (17/50) |
| Social Science | 40.0% (20/50) | 54.0% (27/50) |

## New-index topics (worst first)

| Topic | Subject | Hit rate |
|-------|---------|---------:|
| Computers and Programming | Computer Science | 0.0% (0/1) |
| Culture and Society | Social Science | 0.0% (0/1) |
| Decimals | Mathematics | 0.0% (0/4) |
| Geometry | Mathematics | 0.0% (0/5) |
| Grammar | English | 0.0% (0/5) |
| Human Rights and Society | Social Science | 0.0% (0/1) |
| Landforms | Geography | 0.0% (0/5) |
| Measurement | Mathematics | 0.0% (0/5) |
| Networks and Internet | Computer Science | 0.0% (0/1) |
| Reading | English | 0.0% (0/5) |
| Subtraction | Mathematics | 25.0% (1/4) |
| Digital Safety | Computer Science | 28.6% (2/7) |
| Communities | Social Science | 33.3% (2/6) |
| History | Social Science | 33.3% (2/6) |
| Numbers | Mathematics | 33.3% (2/6) |
| Society | Social Science | 33.3% (1/3) |
| Algorithms | Computer Science | 40.0% (2/5) |
| Division | Mathematics | 40.0% (2/5) |
| Hardware | Computer Science | 40.0% (2/5) |
| Multiplication | Mathematics | 40.0% (2/5) |
| Punctuation | English | 40.0% (2/5) |
| Addition | Mathematics | 50.0% (3/6) |
| Human Rights | Social Science | 50.0% (2/4) |
| Percentages | Mathematics | 50.0% (2/4) |
| Population | Social Science | 50.0% (2/4) |
| Economics | Social Science | 57.1% (4/7) |
| Alphabet | English | 60.0% (3/5) |
| Verbs | English | 60.0% (3/5) |
| Natural Resources | Geography | 66.7% (4/6) |
| Output Devices | Computer Science | 66.7% (2/3) |
| Traditions | Social Science | 66.7% (2/3) |
| Programming | Computer Science | 71.4% (5/7) |
| Storage | Computer Science | 75.0% (3/4) |
| Adjectives | English | 80.0% (4/5) |
| Culture | Social Science | 80.0% (4/5) |
| Democracy | Social Science | 80.0% (4/5) |
| Government | Social Science | 80.0% (4/5) |
| Maps | Geography | 80.0% (4/5) |
| Sentences | English | 80.0% (4/5) |
| Fractions | Mathematics | 83.3% (5/6) |
| Adverbs | English | 100.0% (5/5) |
| Capitals | Geography | 100.0% (4/4) |
| Climate | Geography | 100.0% (3/3) |
| Computers | Computer Science | 100.0% (2/2) |
| Continents | Geography | 100.0% (6/6) |
| Countries | Geography | 100.0% (3/3) |
| Earth | Geography | 100.0% (3/3) |
| Hardware and Software | Computer Science | 100.0% (3/3) |
| Input Devices | Computer Science | 100.0% (3/3) |
| Internet | Computer Science | 100.0% (4/4) |
| Mountains | Geography | 100.0% (4/4) |
| Networks | Computer Science | 100.0% (3/3) |
| Nouns | English | 100.0% (5/5) |
| Oceans | Geography | 100.0% (4/4) |
| Pronouns | English | 100.0% (5/5) |
| Rivers | Geography | 100.0% (4/4) |
| Software | Computer Science | 100.0% (2/2) |
| Weather | Geography | 100.0% (3/3) |

## New-index misses (100)

- **[Computer Science / Hardware]** What is a monitor used for?  — reason=`failed keyword check`, top=`Computer monitor` score=0.6269271373748779
- **[Computer Science / Output Devices]** Which computer device produces sound?  — reason=`failed keyword check`, top=`Computer` score=0.6134439706802368
- **[Computer Science / Digital Safety]** Should you share your password with a stranger online?  — reason=`failed keyword check`, top=`Password` score=0.4932957887649536
- **[Computer Science / Digital Safety]** What should you do if a stranger sends you a strange message online?  — reason=`failed keyword check`, top=`Internet` score=0.48758044838905334
- **[Computer Science / Hardware]** How is a desktop computer different from a laptop?  — reason=`failed keyword check`, top=`Computer` score=0.7578337788581848
- **[Computer Science / Storage]** Why should you save your work while using a computer?  — reason=`failed keyword check`, top=`Computer` score=0.49332141876220703
- **[Computer Science / Algorithms]** What are the correct steps for brushing your teeth, and why is their order important?  — reason=`below 0.45`, top=`Algorithm` score=0.3398103713989258
- **[Computer Science / Digital Safety]** Why should you avoid clicking links in messages from people you do not know?  — reason=`failed keyword check`, top=`Internet` score=0.4767550528049469
- **[Computer Science / Hardware]** A computer has a keyboard, mouse, monitor, and speakers. Which devices are used for input, and which are used for output?  — reason=`failed keyword check`, top=`Output device` score=0.6239725947380066
- **[Computer Science / Algorithms]** You want a robot to walk from its starting point, move forward three steps, turn right, and move forward two steps. Write the instructions in the correct order.  — reason=`below 0.45`, top=`Algorithm` score=0.39028552174568176
- **[Computer Science / Algorithms]** A robot is told to repeat these instructions: move forward, turn left, and move forward. If it repeats the instructions three times, how many times will it move forward and how many times will it turn left?  — reason=`below 0.45`, top=`Computer` score=0.4158993363380432
- **[Computer Science / Programming]** A program should make a character jump when the space key is pressed. What condition should the program check, and what action should it perform?  — reason=`below 0.45`, top=`Wikijunior:How Things Work/GUI (Graphical User Interface)` score=0.44984450936317444
- **[Computer Science / Programming]** A student writes a program that tells a character to move forward five times, but the character moves only four times. What might be wrong, and how can the student fix it?  — reason=`off-topic`, top=`Wikijunior:How Things Work/GUI (Graphical User Interface)` score=0.4534406065940857
- **[Computer Science / Networks and Internet]** A tablet is connected to Wi-Fi, but it cannot open any websites. Does this always mean the tablet is broken? Give two possible reasons.  — reason=`below 0.45`, top=`Computer network` score=0.43076780438423157
- **[Computer Science / Digital Safety]** You receive a message saying you have won a free tablet, but you must enter your name, home address, and password to claim it. What should you do and why?  — reason=`below 0.45`, top=`Computer` score=0.4023512005805969
- **[Computer Science / Digital Safety]** A friend wants to post a photograph of you online without asking. Why should you talk about it first, and what should you do if you are uncomfortable?  — reason=`below 0.45`, top=`Internet` score=0.44810253381729126
- **[Computer Science / Computers and Programming]** Imagine you are designing a simple computer game. Describe three things the game needs, including an input, a process, and an output.  — reason=`off-topic`, top=`Computer` score=0.5793794989585876
- **[English / Verbs]** Identify the action word in this sentence: The dog barks loudly.  — reason=`below 0.45`, top=`Verb` score=0.4335189461708069
- **[English / Adjectives]** Find the adjective in this sentence: The small cat is sleeping.  — reason=`below 0.45`, top=`Verb` score=0.4467960596084595
- **[English / Grammar]** Choose the correct word: She ___ a good student. (is, are, am)  — reason=`below 0.45`, top=`Verb` score=0.41825491189956665
- **[English / Reading]** Read the sentence: Sara has a yellow bag. What colour is Sara's bag?  — reason=`below 0.45`, top=`Sentence` score=0.3731260895729065
- **[English / Reading]** Read the sentence: The children play football in the park. Where do the children play football?  — reason=`below 0.45`, top=`Sentence` score=0.36374759674072266
- **[English / Verbs]** Change this sentence into the past tense: I play cricket every day.  — reason=`below 0.45`, top=`Verb` score=0.32830551266670227
- **[English / Grammar]** Choose the correct word: There ___ three pencils on the table. (is, are, am)  — reason=`below 0.45`, top=`Pronoun` score=0.4321538805961609
- **[English / Grammar]** Write the plural form of the noun mouse.  — reason=`failed keyword check`, top=`Noun` score=0.5065869092941284
- **[English / Punctuation]** Add the correct punctuation and capitalization: what is your favourite colour  — reason=`below 0.45`, top=`Adjective` score=0.3546152114868164
- **[English / Punctuation]** Rewrite this sentence with correct capitalization and punctuation: my brother lives in karachi  — reason=`below 0.45`, top=`Punctuation` score=0.288129985332489
- **[English / Alphabet]** Arrange these words in alphabetical order: mango, apple, banana, and orange.  — reason=`below 0.45`, top=`Alphabet` score=0.4393244683742523
- **[English / Reading]** Read the passage: Ayesha planted some seeds in a pot. She watered them every morning and placed the pot near a sunny window. After a few days, green leaves appeared. Where did Ayesha place the pot?  — reason=`below 0.45`, top=`Sentence` score=0.4329182505607605
- **[English / Reading]** Read the passage: Bilal forgot his lunch at home. His friend shared a sandwich with him during the school break. Why did Bilal's friend share a sandwich?  — reason=`nothing returned`, top=`None` score=None
- **[English / Grammar]** Choose the correct verb: Every morning, Sara ___ her teeth. (brush, brushes, brushing)  — reason=`below 0.45`, top=`Noun` score=0.3987520933151245
- **[English / Sentences]** Identify the complete subject and complete predicate in this sentence: The three playful puppies chased a ball across the garden.  — reason=`below 0.45`, top=`Verb` score=0.4048043489456177
- **[English / Grammar]** Correct the grammatical mistake and explain the correction: She don't like eating carrots.  — reason=`below 0.45`, top=`Punctuation` score=0.3836734890937805
- **[English / Punctuation]** Rewrite this sentence using correct capitalization, commas, and apostrophes: ali sara and hamza visited their teachers house  — reason=`below 0.45`, top=`Punctuation` score=0.37599897384643555
- **[English / Reading]** Read the passage: A farmer noticed that birds were eating the seeds he had planted. Instead of frightening the birds away, he scattered extra seeds in a separate corner of his garden. The birds began eating those seeds, leaving most of his crops untouched. What problem did the farmer face, and how did he solve it?  — reason=`nothing returned`, top=`None` score=None
- **[English / Alphabet]** Arrange these words in alphabetical order: grape, grass, green, and grow. Pay attention to the letters after the first letter.  — reason=`below 0.45`, top=`Alphabet` score=0.4292444586753845
- **[Geography / Landforms]** What is a plain in geography?  — reason=`failed keyword check`, top=`Wikijunior:South America/Argentina` score=0.5305271148681641
- **[Geography / Landforms]** What is a valley?  — reason=`below 0.45`, top=`River` score=0.44488656520843506
- **[Geography / Landforms]** How is a plateau different from a plain?  — reason=`failed keyword check`, top=`Wikijunior:North America/United States/Washington` score=0.4772685170173645
- **[Geography / Landforms]** What is a peninsula?  — reason=`failed keyword check`, top=`India` score=0.4802634119987488
- **[Geography / Natural Resources]** Why is fertile soil important to farmers?  — reason=`failed keyword check`, top=`Tropical rainforest` score=0.46948936581611633
- **[Geography / Landforms]** How can flowing rivers help create valleys over a very long time?  — reason=`failed keyword check`, top=`River` score=0.5981895923614502
- **[Geography / Maps]** On a map, 1 centimetre represents 5 kilometres. What real-world distance does 4 centimetres represent?  — reason=`below 0.45`, top=`Earth` score=0.369590163230896
- **[Geography / Natural Resources]** A village cuts down many trees without planting new ones. Describe two possible effects this could have on the environment.  — reason=`off-topic`, top=`Earth` score=0.46064719557762146
- **[Mathematics / Numbers]** What number comes after 49?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Counting` score=0.44044023752212524
- **[Mathematics / Subtraction]** There are 15 birds on a tree. Five fly away. How many birds remain?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Counting` score=0.37399446964263916
- **[Mathematics / Geometry]** How many sides does a triangle have?  — reason=`below 0.45`, top=`Geometry` score=0.41959893703460693
- **[Mathematics / Measurement]** How many centimetres are there in 1 metre?  — reason=`below 0.45`, top=`Measurement` score=0.35105079412460327
- **[Mathematics / Numbers]** Which number is greater: 18 or 23?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Counting` score=0.415023535490036
- **[Mathematics / Division]** Share 20 sweets equally among 4 children. How many sweets does each child get?  — reason=`failed keyword check`, top=`Fraction (mathematics)` score=0.5969725847244263
- **[Mathematics / Geometry]** How many corners does a square have?  — reason=`below 0.45`, top=`Fraction (mathematics)` score=0.4001206159591675
- **[Mathematics / Measurement]** How many days are there in one week?  — reason=`nothing returned`, top=`None` score=None
- **[Mathematics / Decimals]** What is 0.5 + 0.5?  — reason=`failed keyword check`, top=`Addition` score=0.5377519726753235
- **[Mathematics / Addition]** A library has 125 storybooks and buys 87 more. How many storybooks does it have now?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Adding` score=0.36814630031585693
- **[Mathematics / Subtraction]** A shop has 250 balloons and sells 136. How many balloons are left?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Fractions` score=0.3676173686981201
- **[Mathematics / Multiplication]** A box contains 12 pencils. How many pencils are there in 6 boxes?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Fractions` score=0.32886719703674316
- **[Mathematics / Geometry]** A rectangle is 8 cm long and 5 cm wide. What is its perimeter?  — reason=`below 0.45`, top=`Geometry` score=0.37150830030441284
- **[Mathematics / Measurement]** A ribbon is 2 metres long. How many centimetres long is the ribbon?  — reason=`below 0.45`, top=`Addition` score=0.32602936029434204
- **[Mathematics / Numbers]** Arrange these numbers from smallest to largest: 45, 12, 67, 29.  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Counting` score=0.3796321749687195
- **[Mathematics / Decimals]** What is 2.5 + 1.3?  — reason=`failed keyword check`, top=`Wikijunior:Introduction to Mathematics/Adding` score=0.542637825012207
- **[Mathematics / Addition]** A farmer collects 248 eggs on Monday and 176 eggs on Tuesday. How many eggs does the farmer collect altogether?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Adding` score=0.3808268904685974
- **[Mathematics / Subtraction]** A school has 500 students. If 238 are girls, how many are boys?  — reason=`below 0.45`, top=`Addition` score=0.3233562707901001
- **[Mathematics / Multiplication]** A cinema has 9 rows with 8 seats in each row. How many seats are there altogether?  — reason=`below 0.45`, top=`Multiplication` score=0.34230175614356995
- **[Mathematics / Division]** A baker packs 96 biscuits into boxes containing 8 biscuits each. How many boxes are needed?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Fractions` score=0.39141082763671875
- **[Mathematics / Geometry]** A square has sides that are each 6 cm long. What is its perimeter?  — reason=`below 0.45`, top=`Geometry` score=0.4038572311401367
- **[Mathematics / Measurement]** A bottle contains 750 millilitres of water. How many millilitres are needed to make 1 litre?  — reason=`below 0.45`, top=`Measurement` score=0.3143993020057678
- **[Mathematics / Decimals]** What is 5.6 - 2.4?  — reason=`below 0.45`, top=`Subtraction` score=0.3622593879699707
- **[Mathematics / Percentages]** A toy costs 100 rupees. It has a 10% discount. How many rupees are taken off the price?  — reason=`below 0.45`, top=`Subtraction` score=0.34673836827278137
- **[Mathematics / Numbers]** What is the smallest three-digit number that can be made using the digits 4, 2 and 7 exactly once?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Counting` score=0.43712031841278076
- **[Mathematics / Addition]** A school collected 1,245 books in January and 1,378 books in February. It donated 956 books. How many books remained?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Adding` score=0.35539689660072327
- **[Mathematics / Multiplication]** A school orders 24 boxes of crayons. Each box contains 18 crayons. How many crayons does the school order altogether?  — reason=`below 0.45`, top=`Addition` score=0.3783802390098572
- **[Mathematics / Division]** A factory produces 1,260 toys and packs them equally into 15 boxes. How many toys go into each box?  — reason=`below 0.45`, top=`Fraction (mathematics)` score=0.3753141164779663
- **[Mathematics / Geometry]** A rectangular garden is 12 metres long and 7 metres wide. What is its area and perimeter?  — reason=`below 0.45`, top=`Geometry` score=0.4220461845397949
- **[Mathematics / Measurement]** A journey is 3 kilometres and 450 metres long. How many metres is the journey altogether?  — reason=`off-topic`, top=`Addition` score=0.45941656827926636
- **[Mathematics / Decimals]** Mia buys a notebook for 2.75 rupees and a pen for 1.50 rupees. How much does she spend altogether, and how much change does she receive from 5 rupees?  — reason=`below 0.45`, top=`Subtraction` score=0.43173035979270935
- **[Mathematics / Percentages]** A class has 40 students. If 25% of them are absent, how many students are absent and how many are present?  — reason=`below 0.45`, top=`Percentage` score=0.35194796323776245
- **[Mathematics / Fractions]** A water tank is 3/4 full. If its total capacity is 40 litres, how many litres of water are in the tank?  — reason=`below 0.45`, top=`Fraction (mathematics)` score=0.44613102078437805
- **[Social Science / History]** What is the difference between the past and the present?  — reason=`failed keyword check`, top=`Verb` score=0.5881614685058594
- **[Social Science / History]** What is a historical monument?  — reason=`below 0.45`, top=`History` score=0.43510857224464417
- **[Social Science / Culture]** Why do people in different parts of the world eat different foods?  — reason=`failed keyword check`, top=`Food` score=0.5225715041160583
- **[Social Science / Communities]** Name three people who help a community.  — reason=`below 0.45`, top=`Community` score=0.3976108133792877
- **[Social Science / Communities]** Why should people keep their community clean?  — reason=`failed keyword check`, top=`Wikijunior:How Things Work/Flush Toilet` score=0.4934687614440918
- **[Social Science / Traditions]** What is a festival?  — reason=`off-topic`, top=`Pakistan` score=0.49309298396110535
- **[Social Science / Economics]** What is money used for?  — reason=`off-topic`, top=`Economy` score=0.4682121276855469
- **[Social Science / Human Rights]** Why should we treat people equally and with respect?  — reason=`below 0.45`, top=`Human rights` score=0.4477589428424835
- **[Social Science / History]** How has transportation changed from the past to the present?  — reason=`failed keyword check`, top=`Wikijunior:How Things Work/Wheel` score=0.5364294052124023
- **[Social Science / Society]** What is the difference between a rule and a law?  — reason=`failed keyword check`, top=`Saudi Arabia` score=0.4716404676437378
- **[Social Science / Society]** Why do societies need rules?  — reason=`below 0.45`, top=`Economics` score=0.4224248230457306
- **[Social Science / Communities]** How can children help make their neighbourhood a better place?  — reason=`below 0.45`, top=`Wikijunior:Languages` score=0.3981538414955139
- **[Social Science / Democracy]** Why should people listen respectfully to different opinions during a group decision?  — reason=`below 0.45`, top=`Wikijunior:World Religions/Atheism` score=0.39482736587524414
- **[Social Science / Economics]** What is saving money, and why is it useful?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Counting` score=0.43235665559768677
- **[Social Science / Population]** Why do people move from one place to another?  — reason=`failed keyword check`, top=`Culture` score=0.4911080598831177
- **[Social Science / History]** A museum displays an old farming tool and a modern farming machine. What can these objects teach us about changes in people's lives?  — reason=`failed keyword check`, top=`Earth` score=0.5310531854629517
- **[Social Science / Culture and Society]** A new family moves into a neighbourhood and speaks a different language. How can other children help the family feel welcome?  — reason=`failed keyword check`, top=`Wikijunior:Languages` score=0.49883997440338135
- **[Social Science / Communities]** A community park is full of rubbish and has broken play equipment. Suggest three actions residents could take to improve it.  — reason=`below 0.45`, top=`Wikijunior:Water Safety/Backyard Pools` score=0.41015759110450745
- **[Social Science / Government]** A town has a shortage of clean drinking water. Why might the local government need to work with other organisations and residents to solve the problem?  — reason=`below 0.45`, top=`Natural resource` score=0.3897109031677246
- **[Social Science / Economics]** You have 100 coins. A notebook costs 40 coins and a toy costs 70 coins. Can you buy both? If not, what choices could you make?  — reason=`below 0.45`, top=`Wikijunior:Introduction to Mathematics/Adding` score=0.3761789798736572
- **[Social Science / Population]** A village has 500 people. Then 40 people move into the village and 15 people move away. What is the new population, and how did it change?  — reason=`below 0.45`, top=`Addition` score=0.37445518374443054
- **[Social Science / Human Rights]** A child in a classroom is not allowed to join a group activity because of a physical disability. Why is this unfair, and what could the teacher do?  — reason=`below 0.45`, top=`Wikijunior:World Religions/Atheism` score=0.38287490606307983
- **[Social Science / Human Rights and Society]** A community is planning a new school. Why should children, parents, teachers, and people with disabilities all have a chance to share their ideas?  — reason=`below 0.45`, top=`Community` score=0.39935657382011414
