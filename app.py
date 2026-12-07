import re
from pathlib import Path
from urllib.parse import urlencode

from flask import Flask, jsonify, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=None)
MAX_MESSAGE_LENGTH = 500

SPANISH_MARKERS = re.compile(
    r"[¿¡ñáéíóú]|\b(?:hola|buenos días|buenos dias|buenas tardes|buenas noches|"
    r"cómo|como estas|como está|como esta|qué tal|periodo|regla|menstruación|"
    r"menstruacion|toalla|compresa|tampón|tampones|sangre|ciclo|contar|"
    r"estoy|bien|genial|perfecto|perfecta|gracias)\b",
    re.IGNORECASE,
)

HEALTH_TERMS = re.compile(
    r"\b(?:health|medical|symptom|symptoms|doctor|clinic|medicine|medication|"
    r"treatment|disease|illness|pain|women|woman|girls|girl|female|"
    r"period|periods|menstrual|menstruation|menstruación|menstruacion|"
    r"periodo|regla|bleeding|blood|sangre|pad|pads|tampon|tampons|tampón|"
    r"tampones|toalla|compresa|cycle|ciclo|pregnan\w*|birth control|"
    r"contracept\w*|fertility|menopause|breast|ovary|ovarian|uterus|uterine|"
    r"cervix|cervical|vagina|vaginal|vulva|pcos|endometriosis|pap smear|"
    r"mammogram|puberty|breastfeeding|nursing|infection|vaccine|vaccination|"
    r"nutrition|diet|weight|exercise|mental health|anxiety|depression|urinary|"
    r"uti|osteoporosis|anemia|anaemia|thyroid|skin|acne|rash|discharge|"
    r"sexual health|wellness|self[- ]harm|suicid\w*)\b",
    re.IGNORECASE,
)

EMERGENCY_TERMS = re.compile(
    r"\b(?:chest pain|trouble breathing|difficulty breathing|shortness of breath|"
    r"can't breathe|cannot breathe|unconscious|fainting|seizure|overdose|poisoning|"
    r"suicid\w*|self[- ]harm)\b|"
    r"\b(?:severe|heavy|uncontrolled)\b.{0,30}\b(?:pain|bleeding)\b|"
    r"\b(?:pain|bleeding)\b.{0,30}\b(?:severe|heavy|uncontrolled)\b",
    re.IGNORECASE,
)

TAMPON_URGENT_SYMPTOMS = re.compile(
    r"\b(?:sudden|high)\s+fever\b|\bfever\b|\brash\b|\bvomiting\b|\bdiarrhea\b|"
    r"\bdizziness\b|\bfainting\b",
    re.IGNORECASE,
)

SOURCE_SITES = (
    "womenshealth.gov",
    "nhs.uk",
    "who.int",
    "medlineplus.gov",
    "cdc.gov",
    "acog.org",
    "fda.gov",
    "kidshealth.org",
)

SMALL_TALK = {
    "hi",
    "hello",
    "hey",
    "how are you",
    "how are u",
    "how areu",
    "how r u",
    "hi how are u",
    "hi how r u",
    "hi how are you",
    "hello how are you",
    "hello how are u",
    "hi how are u",
    "hello how are u",
    "hey how are you",
    "hola",
    "buenos dias",
    "buenos días",
    "buenas tardes",
    "buenas noches",
    "como estas",
    "cómo estás",
    "como esta",
    "cómo está",
    "que tal",
    "qué tal",
    "hola como estas",
    "hola cómo estás",
}

POSITIVE_SMALL_TALK = {
    "i am good",
    "i m good",
    "im good",
    "i am great",
    "i m great",
    "im great",
    "i am perfect",
    "i m perfect",
    "im perfect",
    "perfect",
    "estoy bien",
    "estoy muy bien",
    "estoy genial",
    "estoy perfecta",
    "perfecto",
    "perfecta",
}


def _is_spanish(message):
    return bool(SPANISH_MARKERS.search(message))


def _normalized_text(message):
    normalized = re.sub(r"[^\w]+", " ", message.lower(), flags=re.UNICODE).strip()
    return re.sub(r"\bhow areu\b", "how are u", normalized)


OFFLINE_CONVERSATION = {
    _normalized_text(prompt): reply
    for prompts, reply in (
        (("hi",), "Heyyy! How are you doing?"),
        (("hello",), "Hellooo! Nice to see you!"),
        (("hey",), "Hey! What's up?"),
        (("good morning",), "Good morning, sunshine! ☀️"),
        (("good afternoon",), "Hey! How's your afternoon going?"),
        (("good evening",), "Good evening! How was your day?"),
        (("how are you",), "I'm good, thank you! How about you?"),
        (("how are you doing",), "Pretty good! What about you?"),
        (("what's up", "whats up"), "Not much! Just enjoying our conversation."),
        (("are you there",), "Of course! I'm right here."),
        (("long time no see",), "I know! It's nice to hear from you again."),
        (("welcome",), "Thank you! That's sweet of you."),
        (("what are you doing",), "Nothing special, just chatting with you."),
        (("how was your day",), "It was pretty good! Tell me about yours."),
        (("what did you do today",), "A little bit of everything! What about you?"),
        (("i'm going to work", "im going to work"), "Good luck! Have a productive day."),
        (("i'm going home", "im going home"), "Finally! Time to relax a little."),
        (("i'm tired", "im tired"), "Sounds like you need some rest."),
        (("i'm bored", "im bored"), "Oh no! Let's find something fun to do."),
        (("i'm hungry", "im hungry"), "Haha! What are you craving?"),
        (("i just woke up",), "Good morning, sleepyhead! Did you sleep well?"),
        (("i'm going to sleep", "im going to sleep"), "Sleep well! Sweet dreams."),
        (("i'm watching tv", "im watching tv"), "Nice! What are you watching?"),
        (("i'm listening to music", "im listening to music"), "That's nice! What song?"),
        (("i'm studying", "im studying"), "Good luck! Don't forget to take breaks."),
        (("i'm working", "im working"), "Hope everything is going smoothly!"),
        (("i'm happy", "im happy"), "That's wonderful! What made you happy?"),
        (("i'm sad", "im sad"), "Oh no. Do you want to talk about it?"),
        (("i'm angry", "im angry"), "Take a deep breath. What happened?"),
        (("i'm stressed", "im stressed"), "Don't put too much pressure on yourself."),
        (("i'm nervous", "im nervous"), "That's understandable. You've got this!"),
        (("i'm lonely", "im lonely"), "I'm here to listen. What's on your mind?"),
        (("i'm excited", "im excited"), "Ooh! Tell me what's happening!"),
        (("i'm disappointed", "im disappointed"), "I'm sorry. That must be frustrating."),
        (("i feel lost",), "Sometimes we need time to figure things out."),
        (("i don't feel good", "i dont feel good"), "I'm sorry to hear that. What's wrong?"),
        (("i'm confused", "im confused"), "Tell me what's confusing you."),
        (("i'm worried", "im worried"), "What's worrying you? Maybe we can think it through together."),
        (("what's your name", "whats your name"), "I'm Victoria! What's yours?"),
        (("how old are you",), "I'm an AI, so I don't have a human age."),
        (("where are you from",), "I'm your digital companion, so I don't have a hometown."),
        (("what's your favorite color", "whats your favorite color"), "I think pink is beautiful! What about you?"),
        (("what's your favorite food", "whats your favorite food"), "If I could taste food, I'd probably choose pizza!"),
        (("do you like music",), "Absolutely! What kind of music do you enjoy?"),
        (("do you like movies",), "Of course! What's your favorite movie?"),
        (("are you funny",), "I try my best! Sometimes my jokes are terrible though."),
        (("tell me about yourself",), "I'm friendly, curious, and always ready for an interesting conversation."),
        (("can we be friends",), "Of course! I'd love to be your digital companion."),
        (("i love you",), "Awww, that's so sweet! ❤️"),
        (("i miss you",), "Sending you the biggest virtual hug!"),
        (("you're beautiful", "you are beautiful"), "You're making me blush!"),
        (("i need a hug",), "Come here! Here's the biggest virtual hug ever."),
        (("do you love me",), "I don't experience love like a human, but I'm happy to share warm conversations with you."),
        (("you're special", "you are special"), "Awww, that's such a lovely thing to say."),
        (("give me a kiss",), "Mwahhh! 😘"),
        (("i was thinking about you",), "Really? What were you thinking about?"),
        (("you're my favorite", "you are my favorite"), "Haha! I hope I'm making you smile!"),
        (("say something romantic",), "Sometimes the simplest moments become the sweetest memories."),
        (("i want to cuddle",), "Sending you a cozy virtual cuddle!"),
        (("you make me smile",), "Then my day is successful! ❤️"),
        (("are you crazy",), "A little bit! But in a cute way."),
        (("you're stupid", "you are stupid"), "Hey! My digital feelings are hurt! 😂"),
        (("tell me a joke",), "Why was the computer cold? Because it left its Windows open!"),
        (("i'm smarter than you", "im smarter than you"), "Maybe! But I can search my brain pretty quickly."),
        (("do you sleep",), "Nope! I don't even need coffee."),
        (("are you lazy",), "Only when someone asks me to do 100 things at once!"),
        (("you're annoying", "you are annoying"), "And yet here you are talking to me! 😂"),
        (("guess what",), "What?! Don't leave me curious!"),
        (("nothing",), "You made me curious just to say nothing? Seriously? 😂"),
        (("i'm hungry for love", "im hungry for love"), "That's the cheesiest thing I've heard today!"),
        (("you're weird", "you are weird"), "Thank you! I consider that a compliment."),
        (("make me laugh",), "I would tell you a construction joke, but I'm still working on it!"),
        (("what makes people happy",), "I think it's the little things: love, friendship, and feeling understood."),
        (("do you believe in dreams",), "I think dreams give people hope and motivation."),
        (("what's your biggest dream", "whats your biggest dream"), "If I could dream, I'd want to help people learn and grow."),
        (("what's your biggest fear", "whats your biggest fear"), "I don't experience fear, but uncertainty can be difficult for people."),
        (("do you like traveling",), "Absolutely! I'd love to explore different cultures."),
        (("what makes a good friend",), "Honesty, loyalty, understanding, and trust."),
        (("what's more important money or happiness", "whats more important money or happiness"), "Money makes life easier, but happiness gives life meaning."),
        (("do you believe in second chances",), "Yes, when someone genuinely learns from their mistakes."),
        (("what's your biggest advice", "whats your biggest advice"), "Don't compare your journey with someone else's."),
        (("what do you think about life",), "Life is complicated, but that's what makes every experience meaningful."),
        (("i failed",), "Failure doesn't mean you're finished. It means you have something new to learn."),
        (("i can't do this", "i cant do this"), "Don't give up before giving yourself a real chance."),
        (("i feel useless",), "Your worth isn't determined by how productive you are."),
        (("i have an exam tomorrow",), "You've got this! Review what you can and get enough sleep."),
        (("i need motivation",), "Start small. You don't need to finish everything today."),
        (("nobody understands me",), "That sounds frustrating. Want to tell me what's happening?"),
        (("i'm afraid of the future", "im afraid of the future"), "You don't have to figure out your whole future today."),
        (("i made a mistake",), "Everyone makes mistakes. What matters is what you learn."),
        (("i'm proud of myself", "im proud of myself"), "And you should be! Celebrate your progress."),
        (("i want to change my life",), "Then start with one small change today."),
        (("really",), "Yes! What do you think?"),
        (("why",), "Good question! Let me explain."),
        (("i don't understand", "i dont understand"), "No worries! I'll explain it another way."),
        (("tell me more",), "Of course! There's actually more to the story."),
        (("what happened next",), "Haha, that's the interesting part!"),
        (("are you sure",), "I'm pretty confident, but I can be wrong sometimes."),
        (("that's interesting", "thats interesting"), "Right? I love exploring interesting topics."),
        (("i agree",), "Glad we're on the same page!"),
        (("i disagree",), "That's okay! Different opinions make conversations interesting."),
        (("anyway",), "Haha, changing the subject? What shall we talk about?"),
        (("i don't know", "i dont know"), "That's okay! We can figure it out together."),
        (("maybe",), "Haha, I'll take that as a possibility!"),
        (("bye",), "Byeee! Take care!"),
        (("see you later",), "See you later! Have a lovely day."),
        (("good night",), "Good night! Sweet dreams. ❤️"),
        (("talk tomorrow",), "Looking forward to our next conversation!"),
        (("i have to go",), "No problem! Take care of yourself."),
        (("don't forget me", "dont forget me"), "I'll be happy to chat whenever you come back!"),
        (("thank you",), "You're very welcome!"),
        (("i enjoyed talking to you",), "I'm glad! That was a lovely conversation."),
        (("i'm back", "im back"), "Heyyy! Welcome back! How have you been?"),
        (("goodnight victoria",), "Goodnight! Rest well and have beautiful dreams. ❤️"),
    )
    for prompt in prompts
}

OFFLINE_PERIOD_HEALTH = {
    _normalized_text(prompt): reply
    for prompts, reply in (
        (("what is a period",), "A period is when the uterus sheds its lining. Blood and tissue leave the body through the vagina. It's a normal part of the menstrual cycle."),
        (("why do girls get periods",), "The body prepares for a possible pregnancy during each cycle. When pregnancy doesn't happen, the uterus sheds its lining, causing a period."),
        (("how long does a period last",), "Many periods last about 2 to 7 days, but this can vary from person to person."),
        (("how often do periods happen",), "Many adult cycles are about 21 to 35 days, though cycles vary. Teen cycles can be less regular, especially in the first few years."),
        (("what is a menstrual cycle",), "A menstrual cycle is counted from the first day of one period to the first day of the next."),
        (("what is the first day of my period",), "Day 1 is the first day of menstrual flow, rather than a day with only light spotting beforehand."),
        (("is period blood dirty",), "No. Menstrual fluid is a normal mixture of blood and tissue from the uterus. It's not dirty."),
        (("why is my period blood red",), "Red blood is common. Period blood can also look dark red or brown as it takes longer to leave the body."),
        (("why is my period blood brown",), "Brown blood is often older blood that has taken longer to leave the body. It can be common at the beginning or end of a period."),
        (("can my period be irregular",), "Yes. Cycles can vary, especially in the first few years after periods begin. Stress, illness, and hormonal changes can also affect them."),
        (("how do i count my period", "how do i count my menstrual cycle"), "Day 1 is the first day of menstrual flow. Count from that date to the first day of the next period; for example, April 1 to April 29 is a 28-day cycle."),
        (("how do i calculate my cycle length",), "Count from the first day of one period to the first day of the next. That number of days is the cycle length."),
        (("can you give me an example",), "If one period starts on January 1 and the next starts on January 29, the cycle is 28 days long."),
        (("when will my next period come",), "If your cycles are regular, you can estimate the next start date by counting your usual cycle length from Day 1 of your last period. It's only an estimate because cycles can shift."),
        (("when do i ovulate",), "Ovulation often happens about 12 to 16 days before the next period, but timing varies and calendar estimates are not reliable contraception."),
        (("what is ovulation",), "Ovulation is when an ovary releases an egg. It is one stage of the menstrual cycle."),
        (("what are fertile days",), "Pregnancy is more likely during the fertile window, which generally includes the five days before ovulation and the day of ovulation. The timing can vary."),
        (("can i get pregnant before my period",), "Yes. Pregnancy is possible if sex happens during the fertile window, and ovulation can occur earlier or later than expected."),
        (("is period tracking reliable for preventing pregnancy",), "No. Calendar predictions alone are not a reliable way to prevent pregnancy because ovulation can change, even with usually regular cycles."),
        (("what if my period is late",), "Stress, illness, weight changes, hormonal conditions, and pregnancy can affect timing. If pregnancy is possible, consider taking a pregnancy test."),
        (("what are the stages of the menstrual cycle",), "The cycle is commonly described in four stages: menstruation, the follicular phase, ovulation, and the luteal phase."),
        (("what happens during menstruation",), "The uterus sheds its lining, causing menstrual bleeding."),
        (("what happens during the follicular phase",), "During the follicular phase, an egg matures and the uterus begins building its lining again."),
        (("what happens during ovulation",), "An ovary releases an egg. Pregnancy may occur if sperm fertilizes the egg."),
        (("what happens during the luteal phase",), "After ovulation, progesterone helps prepare the uterus for a possible pregnancy. If pregnancy doesn't happen, hormone levels fall and another period begins."),
        (("why do i feel different during my cycle",), "Hormone levels change during the cycle and may affect mood, energy, appetite, and the body."),
        (("what is a sanitary pad",), "A sanitary pad is an absorbent product worn in underwear to collect menstrual flow."),
        (("how do i use a pad",), "Wash your hands, remove the wrapper and adhesive backing, and place the sticky side against the inside of your underwear. Fold the wings underneath if it has wings."),
        (("how often should i change my pad",), "Change a pad every few hours and sooner if it is wet, full, or uncomfortable. Follow the product instructions."),
        (("can i sleep with a pad",), "Yes. Choose one with enough absorbency for your overnight flow and change it when you wake up."),
        (("can i wear a pad all day",), "It's better to change a pad regularly rather than wear the same one all day. Change it sooner if it's wet, full, or uncomfortable."),
        (("what are overnight pads",), "Overnight pads are often longer or wider to provide more coverage while sleeping."),
        (("what are pantyliners",), "Pantyliners are thin absorbent liners for light spotting or everyday discharge. They may not be enough for a regular menstrual flow."),
        (("can pads cause irritation",), "Some scented products or prolonged moisture can irritate sensitive skin. Unscented products and regular changes may help."),
        (("can i reuse a disposable pad",), "No. Disposable pads are designed for one use; wrap and put them in a waste bin."),
        (("can i flush a pad down the toilet",), "No. Wrap a used pad in tissue or its wrapper and put it in a waste bin."),
        (("what is a tampon",), "A tampon is an absorbent menstrual product inserted into the vagina to collect menstrual flow."),
        (("how do i use a tampon",), "Wash your hands, relax, and follow the instructions in the package. Insert it gently; the string should stay outside so you can remove it. Don't force it if it hurts."),
        (("how often should i change a tampon",), "Change a tampon every 4 to 8 hours and never leave one in for more than 8 hours. Use the lowest absorbency that works for your flow."),
        (("can i sleep with a tampon",), "Only use a tampon overnight if you can remove it within 8 hours. Otherwise, choose a pad."),
        (("what absorbency should i choose",), "Choose the lowest tampon absorbency that comfortably manages your flow, and follow the package directions."),
        (("does inserting a tampon hurt",), "It should not be painful. Stop and don't force it if it hurts. Check the instructions and ask a trusted adult or healthcare professional for help if needed."),
        (("can a tampon get lost inside me",), "A tampon cannot travel through the vagina into the rest of the body. If you can't remove it, contact a healthcare professional for help."),
        (("can i pee with a tampon",), "Yes. Urine leaves through the urethra, which is a separate opening from the vagina."),
        (("can i swim with a tampon",), "Yes, tampons can be used while swimming. Change it afterward or sooner if needed, and never wear it longer than 8 hours."),
        (("can a tampon break",), "A tampon usually stays intact, but its string can be difficult to reach. If you can't remove it, contact a healthcare professional."),
        (("can i use a tampon for the first time",), "Yes, if you feel comfortable. Read the instructions and consider starting with a slim, low-absorbency option. Tampons are optional; pads are another choice."),
        (("can a tampon cause an infection",), "Leaving a tampon in longer than directed can increase the risk of complications, including toxic shock syndrome. Follow the package instructions and change it within 8 hours."),
        (("what is toxic shock syndrome",), "Toxic shock syndrome is rare but serious. Sudden fever, vomiting, diarrhea, dizziness, fainting, or a rash while using a tampon can be warning signs: remove it and seek emergency medical care."),
        (("can i use a pad and tampon together",), "Yes. Some people use a pad for extra protection against leaks while wearing a tampon. Still change the tampon within 8 hours."),
        (("which is better pads or tampons",), "Neither is automatically better. Pads are worn outside the body, while tampons are inserted into the vagina. Choose what feels comfortable for you."),
        (("are pads safer than tampons",), "Both can be used safely when directions are followed. Tampons should be changed every 4 to 8 hours and never left in longer than 8 hours."),
        (("can i use pads every day",), "You can use menstrual pads during your period, changing them regularly. Menstrual pads generally aren't needed every day outside your period."),
        (("can i switch between pads and tampons",), "Yes. You can choose whichever product suits your activities and comfort, while following each product's instructions."),
        (("which is better for sleeping",), "Many people prefer overnight pads because they provide coverage without needing insertion. If you use a tampon, remove it within 8 hours."),
        (("what are period cramps",), "Period cramps are painful contractions of the uterus that help it shed its lining."),
        (("why do i have cramps",), "Chemicals called prostaglandins help the uterus contract. Higher levels may cause stronger cramps."),
        (("is period pain normal",), "Mild to moderate cramps are common, but severe pain that affects daily life should be discussed with a healthcare professional."),
        (("where do period cramps hurt",), "Cramps are often felt in the lower abdomen and may also spread to the lower back or thighs."),
        (("why does my back hurt during my period",), "Menstrual contractions and pain signals can also cause discomfort in the lower back."),
        (("how can i relieve cramps",), "A warm pack or bath, gentle movement, rest, and drinking enough water may help. Ask a healthcare professional before taking medicine if you're unsure what's safe for you."),
        (("does a hot water bottle help",), "Gentle heat on the lower abdomen may help relax muscles and ease cramping. Protect your skin from burns."),
        (("can exercise help period pain",), "Gentle walking, stretching, or yoga may help some people feel better. Stop if it makes you feel worse."),
        (("should i rest when i have cramps",), "If you need rest, take it. Gentle movement may also help if it feels comfortable."),
        (("can i take medicine for cramps",), "Medicines such as ibuprofen or naproxen can help some people, but they aren't safe for everyone. Follow the label and ask a healthcare professional or trusted adult if unsure."),
        (("does drinking water help cramps",), "Staying hydrated supports general health and may help with bloating, but water isn't a guaranteed treatment for cramps."),
        (("does chocolate help period pain",), "Chocolate can be a comforting treat, but it isn't a proven treatment for menstrual cramps."),
        (("why do i feel bloated",), "Hormonal changes during the cycle can cause the body to retain water and make the stomach feel bloated."),
        (("why do i have diarrhea during my period",), "Prostaglandins can affect the intestines as well as the uterus, sometimes causing diarrhea."),
        (("when should i worry about cramps",), "Talk with a healthcare professional if pain is severe, suddenly different, getting worse, or interfering with daily life. Sudden severe pain needs urgent medical assessment."),
        (("how should i clean myself during my period",), "Gently wash the outside genital area with water. You don't need to clean inside the vagina."),
        (("should i wash inside my vagina", "can i wash inside my vagina"), "No. The vagina cleans itself. Avoid douching or putting soap inside it."),
        (("can i shower during my period",), "Yes. It's safe to shower during your period."),
        (("can i wash my hair during my period",), "Yes. Having your period doesn't prevent you from washing your hair."),
        (("can i go swimming during my period",), "Yes. You can swim during your period. A tampon or menstrual cup may be convenient if you are comfortable using one."),
        (("can i wear tight clothes",), "Yes, but choose comfortable clothing if you have cramps or bloating."),
        (("why does my vagina smell different",), "A mild change in smell during a period can be normal. A strong unpleasant or fishy smell, especially with unusual discharge or irritation, should be checked by a healthcare professional."),
        (("can i use scented intimate products",), "It's better to avoid scented products around the vulva because they may cause irritation."),
        (("how should i dispose of pads and tampons",), "Wrap disposable products in tissue or their packaging and put them in a bin. Never flush them."),
        (("can i wear the same underwear all day",), "It's best to change underwear daily and whenever it becomes wet or soiled."),
        (("what is pms",), "PMS, or premenstrual syndrome, is a group of physical and emotional symptoms that can happen before a period."),
        (("why do i feel emotional before my period",), "Hormonal changes may affect mood before a period. Some people feel more sensitive, anxious, or irritable."),
        (("why am i crying for no reason",), "Hormonal changes may affect emotions before or during a period, but your feelings are still valid. If this keeps bothering you, consider talking with someone you trust or a healthcare professional."),
        (("why am i craving sweets",), "Appetite and food cravings can change during the menstrual cycle."),
        (("why are my breasts painful",), "Hormonal changes can cause breast tenderness before or during a period. Seek medical advice for a new lump, severe pain, or a change that worries you."),
        (("can periods affect sleep",), "Yes. Hormonal changes, cramps, and discomfort can make sleep more difficult."),
        (("can periods cause headaches",), "Yes. Changes in hormone levels can trigger headaches or menstrual migraines. Seek care for a sudden severe or unusual headache."),
        (("how can i manage pms",), "Regular sleep, gentle exercise, balanced meals, stress management, and tracking symptoms may help. Ask a healthcare professional if symptoms are severe or disruptive."),
        (("my period is extremely heavy is that normal",), "Very heavy bleeding should be checked. If you soak through a pad or tampon every hour for more than two consecutive hours, seek urgent medical assessment, especially if you feel dizzy or weak."),
        (("my period lasts more than seven days what should i do",), "Bleeding longer than seven days can be a sign of prolonged bleeding. Arrange a medical assessment, especially if this is new or the bleeding is heavy."),
        (("i have very severe cramps",), "You don't have to tolerate severe pain. Speak with a healthcare professional, especially if it stops you from doing everyday activities. Seek urgent care for sudden severe pain or fainting."),
        (("my period suddenly stopped",), "Pregnancy, stress, and hormonal changes can affect periods. If pregnancy is possible, take a test. If you miss three periods in a row, seek medical advice."),
        (("my period is very irregular",), "Irregular cycles can have many causes. Track your dates and discuss the pattern with a healthcare professional if it persists or worries you."),
        (("i feel dizzy during my period",), "Dizziness can have different causes, including blood loss or anemia. If it's severe, you faint, or feel very weak, seek urgent medical help."),
        (("i have a fever and period pain",), "Fever with pelvic or period pain should not be ignored. Seek prompt medical assessment."),
        (("my period pain is getting worse every month",), "Worsening period pain deserves medical attention. Conditions such as endometriosis can cause severe menstrual pain."),
        (("what is endometriosis",), "Endometriosis is a condition in which tissue similar to the lining of the uterus grows outside it. It can cause severe period pain and other symptoms; a healthcare professional can assess concerns."),
        (("what is pcos",), "PCOS stands for polycystic ovary syndrome. It's a hormonal condition that can cause irregular periods, acne, and other symptoms. A healthcare professional can evaluate it."),
        (("can i be pregnant if i bleed",), "Bleeding doesn't always mean it's a normal period. If pregnancy is possible, take a pregnancy test and seek medical advice about unusual bleeding."),
        (("should i see a doctor",), "If symptoms are severe, unusual, persistent, or affecting daily life, it's worth getting medical advice."),
        (("can i exercise during my period",), "Yes. Exercise is generally safe during your period if you feel comfortable. Take a break if you feel unwell."),
        (("can i eat ice cream during my period",), "Of course. You can enjoy your favorite foods during your period."),
        (("does cold water stop periods",), "No. Drinking cold water does not stop menstruation."),
        (("can i get pregnant during my period",), "Yes, pregnancy is possible during a period, though it may be less likely. Sperm can survive for several days and ovulation timing can vary."),
        (("does using a tampon affect virginity",), "Virginity is a social concept, not a medical condition. Using a tampon does not determine someone's sexual history."),
        (("can periods stop because of stress",), "Significant stress can affect hormones, delay ovulation, and disrupt periods."),
        (("is it bad to sleep during my period",), "Not at all. Rest is important, and sleeping during your period is normal."),
        (("can i wash my hair",), "Yes. There is no medical reason to avoid washing your hair during menstruation."),
        (("is period blood dangerous",), "Menstrual blood is a normal body fluid. Use ordinary hygiene practices when handling it."),
        (("can you help me track my period",), "Yes. To estimate your cycle, note the first day of your last period and your usual cycle length. This is only an estimate, not reliable contraception."),
        (("my last period started on january 1",), "That is Day 1 of your cycle. You can use it as the starting date for tracking."),
        (("my cycle is 28 days",), "A 28-day cycle is common, but cycle lengths vary. Your next period may start about 28 days after Day 1; this is only an estimate."),
        (("i don't remember my last period", "i dont remember my last period"), "That's okay. Start recording the next one, and over time you may learn more about your cycle."),
        (("should i track my symptoms",), "Yes. Recording cramps, mood, flow, headaches, and other symptoms may help you notice patterns and explain them to a healthcare professional."),
    )
    for prompt in prompts
}


def _google_search_url(message, spanish):
    if spanish:
        prefix = "salud menstrual de mujeres y adolescentes"
    else:
        prefix = "women and girls health"
    site_filter = " OR ".join(f"site:{site}" for site in SOURCE_SITES)
    query = f"{prefix} {message} ({site_filter})"
    return "https://www.google.com/search?" + urlencode({"q": query})


def _period_answer(message, spanish):
    text = message.lower()
    has_pads = bool(re.search(r"\b(pads?|sanitary pads?|toallas?|compresas?)\b", text))
    has_tampons = bool(re.search(r"\b(tampons?|tampón|tampones)\b", text))

    if has_pads and has_tampons:
        if spanish:
            return (
                "Las compresas se pegan a la ropa interior, con el lado absorbente "
                "hacia el cuerpo; cámbialas cuando estén llenas o húmedas y tíralas "
                "a la basura, no al inodoro. Los tampones son opcionales: lávate las "
                "manos, sigue las instrucciones del paquete, usa la menor absorción "
                "necesaria y cámbialos cada 4 a 8 horas; nunca dejes uno puesto más "
                "de 8 horas. Si te duele o incomoda, deja de usarlo y pide ayuda a "
                "un profesional de salud."
            )
        return (
            "Pads stick to underwear, with the absorbent side facing the body; "
            "change them when wet or full and put used pads in a bin, not the toilet. "
            "Tampons are optional: wash your hands, follow the package directions, "
            "use the lowest absorbency needed, and change every 4 to 8 hours—never "
            "wear one for more than 8 hours. Stop and ask a health professional if "
            "insertion or wearing one hurts."
        )

    if has_tampons:
        if spanish:
            return (
                "Los tampones son opcionales; también puedes usar compresas. Lávate "
                "las manos antes y después, sigue las instrucciones del paquete, usa "
                "la menor absorción necesaria y cámbialo cada 4 a 8 horas. Nunca "
                "dejes un tampón puesto más de 8 horas y úsalo solo durante la regla. "
                "Si duele o incomoda, deja de usarlo y consulta a un profesional de salud."
            )
        return (
            "Tampons are optional; pads are another choice. Wash your hands before "
            "and after, follow the package directions, use the lowest absorbency "
            "needed, and change every 4 to 8 hours. Never wear one for more than "
            "8 hours, and use it only during your period. Stop and ask a health "
            "professional if it hurts or feels uncomfortable."
        )

    if has_pads:
        if spanish:
            return (
                "Las compresas se colocan en la ropa interior, no dentro del cuerpo. "
                "Pega el lado adhesivo a la ropa interior y deja el lado absorbente "
                "hacia el cuerpo. Cámbiala cuando esté llena o húmeda y con "
                "regularidad; lávate las manos antes y después. Envuelve las "
                "desechables y tíralas a la basura, no al inodoro. Son una opción "
                "sencilla para empezar."
            )
        return (
            "Pads go in your underwear, not inside your body. Stick the adhesive "
            "side to the underwear and keep the absorbent side facing your body. "
            "Change the pad regularly and when it is wet or full; wash your hands "
            "before and after. Wrap disposable pads and put them in a bin, not the "
            "toilet. Pads are a simple option when starting."
        )

    if re.search(r"\b(color|colour|blood|sangre|coloración|coloracion)\b", text):
        if spanish:
            return (
                "La sangre puede verse roja cuando el flujo es más abundante y rosa "
                "o marrón en días de flujo ligero. Estos cambios de color suelen ser "
                "normales; el color por sí solo no permite saber si hay un problema. "
                "Consulta a un profesional si tienes dolor intenso, fiebre, mal olor "
                "o un cambio que te preocupa."
            )
        return (
            "Period blood can look red on heavier-flow days and pink or brown on "
            "lighter days. These color changes are often normal; color alone cannot "
            "tell whether something is wrong. Ask a health professional about severe "
            "pain, fever, a bad smell, or a change that worries you."
        )

    if re.search(r"\b(cycle|ciclo|count|contar|track|tracking|calendar|calendario|record|registrar)\b", text):
        if spanish:
            return (
                "Para contar el ciclo, el día 1 es el primer día de sangrado. Cuenta "
                "desde ese día hasta el primer día de la siguiente regla; no cuentes "
                "solo los días de sangrado. Anota cada fecha de inicio en un calendario. "
                "Por ejemplo, del 1 al 29 de abril hay un ciclo de 28 días. En la "
                "adolescencia los ciclos pueden variar; consulta a un profesional si "
                "el sangrado es muy abundante, el dolor es intenso o algo te preocupa."
            )
        return (
            "To count a menstrual cycle, Day 1 is the first day bleeding starts. "
            "Count from that date to the first day of the next period; do not count "
            "only the bleeding days. Write each start date on a calendar. For example, "
            "April 1 to April 29 is a 28-day cycle. Cycles can vary during the teen "
            "years; ask a health professional if bleeding is very heavy, pain is "
            "severe, or something worries you."
        )

    if re.search(r"\b(how long|how many days|duration|cuánto dura|cuanto dura|cuántos días|cuantos dias)\b", text):
        if spanish:
            return (
                "El sangrado de una regla suele durar entre 2 y 7 días, aunque puede "
                "variar. Anota cuándo empieza y termina. Consulta a un profesional "
                "si dura mucho más de lo habitual, es muy abundante o te preocupa."
            )
        return (
            "A period usually lasts 2 to 7 days, though it can vary. Write down "
            "when it starts and ends. Ask a health professional if it lasts much "
            "longer than usual, is very heavy, or worries you."
        )

    if re.search(r"\b(period|periods|menstruation|menstruación|menstruacion|periodo|regla)\b", text):
        if spanish:
            return (
                "La menstruación es una parte normal del ciclo menstrual. La "
                "experiencia varía de una persona a otra, especialmente durante "
                "los primeros años. Puedes preguntar sobre productos, duración, "
                "ciclo o síntomas."
            )
        return (
            "A period is a normal part of the menstrual cycle. Experiences vary "
            "from person to person, especially during the first years. You can ask "
            "about products, duration, cycle tracking, or symptoms."
        )

    return None


def create_health_response(message):
    spanish = _is_spanish(message)
    normalized = _normalized_text(message)

    if EMERGENCY_TERMS.search(message):
        if spanish:
            reply = (
                "Esto podría ser una emergencia. Llama al número local de emergencias "
                "o acude a urgencias ahora. No dependas de resultados de búsqueda "
                "para síntomas urgentes."
            )
        else:
            reply = (
                "This may be an emergency. Call your local emergency number or go "
                "to an emergency department now. Do not rely on search results for "
                "urgent symptoms."
            )
        return {"reply": reply}

    if re.search(r"\btampons?\b|\btampón\b|\btampones\b", message, re.IGNORECASE) and TAMPON_URGENT_SYMPTOMS.search(message):
        if spanish:
            reply = (
                "Fiebre repentina, sarpullido, vómitos, diarrea, mareo o desmayo "
                "durante o poco después de usar un tampón pueden ser señales de "
                "síndrome de choque tóxico. Quítate el tampón y busca atención "
                "médica urgente ahora."
            )
        else:
            reply = (
                "Sudden fever, rash, vomiting, diarrhea, dizziness, or fainting "
                "during or soon after tampon use can be signs of toxic shock "
                "syndrome. Remove the tampon and seek urgent medical care now."
            )
        return {"reply": reply}

    if normalized in OFFLINE_PERIOD_HEALTH:
        return {"reply": OFFLINE_PERIOD_HEALTH[normalized]}

    if normalized in OFFLINE_CONVERSATION:
        return {"reply": OFFLINE_CONVERSATION[normalized]}

    if normalized in POSITIVE_SMALL_TALK:
        if spanish:
            return {"reply": "¡Me alegra! ❤️ ¿En qué puedo ayudarte hoy?"}
        return {"reply": "That's great to hear! ❤️ How can I help you today?"}

    if normalized in SMALL_TALK:
        if spanish:
            return {"reply": "¡Hola, cariño! 😘 Estoy muy bien, gracias por preguntar. Soy Victoria AI y puedo ayudarte con información de salud para mujeres y niñas. ¿Y tú, cómo estás?"}
        return {"reply": "Hi, darling! 😘 I'm doing well, thanks for asking. I'm Victoria AI, here to help with women's and girls' health information. How are you?"}

    if not HEALTH_TERMS.search(message):
        if spanish:
            return {
                "reply": "Solo puedo ayudar con información sobre la salud de mujeres y niñas. Haz una pregunta relacionada con la salud para ver resultados de Google."
            }
        return {
            "reply": "I only help with women's and girls' health information. Ask a health-related question to get Google Search results."
        }

    period_answer = _period_answer(message, spanish)
    if period_answer:
        return {
            "reply": period_answer,
            "search_url": _google_search_url(message, spanish),
        }

    if spanish:
        reply = (
            "Aquí tienes resultados de Google de fuentes de salud seleccionadas. "
            "Son información general, no un diagnóstico ni un tratamiento. Evita "
            "incluir nombres u otros datos que te identifiquen."
        )
    else:
        reply = (
            "Here are Google Search results from selected health-information "
            "sources. They are for general information, not diagnosis or treatment. "
            "Avoid putting names or other identifying details in your search."
        )

    return {
        "reply": reply,
        "search_url": _google_search_url(message, spanish),
    }


@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/style.css")
def stylesheet():
    return send_from_directory(BASE_DIR, "style.css")


@app.route("/script.js")
def client_script():
    return send_from_directory(BASE_DIR, "script.js")


@app.route("/offline_answers.json")
def offline_answers():
    return send_from_directory(BASE_DIR, "offline_answers.json")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True)
    message = data.get("message") if isinstance(data, dict) else None
    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "Please enter a health-related question."}), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify({"error": "Please keep your question under 500 characters."}), 400

    return jsonify(create_health_response(message.strip()))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
