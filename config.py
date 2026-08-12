"""
global configuration variables module
contains project-wide settings and constants used throughout the application
includes server, database, smtp and application-specific configurations
"""


# standard imports
import os

# python's built-in time scheduling and management
from datetime import timedelta

# pip install python-dotenv
# environment variable management
from dotenv import load_dotenv


# load environment variables from .env file
load_dotenv()


# application details and configurations
# baic global settings
APP_IMPORT = __name__
APP_FOLDER = "coglex"
APP_STATIC = os.path.join(APP_FOLDER, "static")
APP_TEMPLATES = os.path.join(APP_FOLDER, "templates")
APP_UPLOAD = os.path.join(APP_FOLDER, "static", "files")
APP_TRANSLATIONS = os.path.join(APP_FOLDER, "translations")

# babel i18n / l10n configurations
# default locale used when no other preference can be determined
BABEL_DEFAULT = "en-US"

# default timezone for date/time formatting
BABEL_TIMEZONE = "UTC"

# full list of locales the application actively supports
BABEL_LOCALES = [
    "en-US",
    "en-GB",
    "en-CA",
    "en-AU",
    "es-ES",
    "es-MX",
    "es-AR",
    "fr-FR",
    "fr-CA",
    "de-DE",
    "pt-PT",
    "pt-BR",
    "it-IT",
    "nl-NL",
    "nl-BE",
    "ru-RU",
    "ar-SA",
    "ar-AE",
    "ar-EG",
    "ar-MA",
    "tr-TR",
    "hi-IN",
    "bn-BD",
    "bn-IN",
    "ur-PK",
    "ur-IN",
    "ta-IN",
    "ta-LK",
    "te-IN",
    "zh-CN",
    "zh-TW",
    "zh-HK",
    "ja-JP",
    "ko-KR",
    "id-ID",
    "vi-VN",
    "th-TH",
    "ms-MY",
    "ms-SG",
    "pl-PL",
    "uk-UA",
    "fil-PH"
]

# server configurations and session settings
# start using hypercorn coglex:application --bind 0.0.0.0:5000
BASE_URL = "http://127.0.0.1:5000"

# file uploads and storage settings
MAX_CONTENT_LENGTH = 16 * 1024 * 1024
SEND_FILE_MAX_AGE = timedelta(days=365)

# server configurations and session settings
SERVER_SECRET = os.environ.get("SERVER_SECRET")
SERVER_HOST = "0.0.0.0"
SERVER_PORT = 5000
SERVER_DEBUG = True
SERVER_SESSION_LIFETIME = timedelta(days=14)

# firebase service account credentials
FIREBASE_SERVICE = os.environ.get("FIREBASE_SERVICE")

# pocketbase api configurations
POCKETBASE_HOST = "http://127.0.0.1:8090"
POCKETBASE_USERNAME = "system@triolingo.org"
POCKETBASE_PASSWORD = os.environ.get("POCKETBASE_PASSWORD")

# stripe payment api key
STRIPE_KEY = os.environ.get("STRIPE_KEY")
STRIPE_SECRET = os.environ.get("STRIPE_SECRET")

# gemini ai service configurations
GEMINI_KEY = os.environ.get("GEMINI_KEY")
GEMINI_URL = (
    "wss://generativelanguage.googleapis.com"
    "/ws/google.ai.generativelanguage.v1beta"
    f".GenerativeService.BidiGenerateContent?key={GEMINI_KEY}"
)
GEMINI_MODEL = "gemini-3.1-flash-live-preview"  # "gemini-3.1-flash-live-preview" / "gemini-2.5-flash-native-audio-preview-12-2025"

# app restriction settings and values
AVAILABLE_ORIGINS = [
    "AFG",
    "ALB",
    "DZA",
    "AND",
    "AGO",
    "ATG",
    "ARG",
    "ARM",
    "AUS",
    "AUT",
    "AZE",
    "BHS",
    "BHR",
    "BGD",
    "BRB",
    "BLR",
    "BEL",
    "BLZ",
    "BEN",
    "BTN",
    "BOL",
    "BIH",
    "BWA",
    "BRA",
    "BRN",
    "BGR",
    "BFA",
    "BDI",
    "CPV",
    "KHM",
    "CMR",
    "CAN",
    "CAF",
    "TCD",
    "CHL",
    "CHN",
    "COL",
    "COM",
    "COG",
    "COD",
    "CRI",
    "HRV",
    "CUB",
    "CYP",
    "CZE",
    "DNK",
    "DJI",
    "DMA",
    "DOM",
    "ECU",
    "EGY",
    "SLV",
    "GNQ",
    "ERI",
    "EST",
    "SWZ",
    "ETH",
    "FJI",
    "FIN",
    "FRA",
    "GAB",
    "GMB",
    "GEO",
    "DEU",
    "GHA",
    "GRC",
    "GRD",
    "GTM",
    "GIN",
    "GNB",
    "GUY",
    "HTI",
    "HND",
    "HUN",
    "ISL",
    "IND",
    "IDN",
    "IRN",
    "IRQ",
    "IRL",
    "ITA",
    "CIV",
    "JAM",
    "JPN",
    "JOR",
    "KAZ",
    "KEN",
    "KIR",
    "KWT",
    "KGZ",
    "LAO",
    "LVA",
    "LBN",
    "LSO",
    "LBR",
    "LBY",
    "LIE",
    "LTU",
    "LUX",
    "MDG",
    "MWI",
    "MYS",
    "MDV",
    "MLI",
    "MLT",
    "MHL",
    "MRT",
    "MUS",
    "MEX",
    "FSM",
    "MDA",
    "MCO",
    "MNG",
    "MNE",
    "MAR",
    "MOZ",
    "MMR",
    "NAM",
    "NRU",
    "NPL",
    "NLD",
    "NZL",
    "NIC",
    "NER",
    "NGA",
    "PRK",
    "MKD",
    "NOR",
    "OMN",
    "PAK",
    "PLW",
    "PSE",
    "PAN",
    "PNG",
    "PRY",
    "PER",
    "PHL",
    "POL",
    "PRT",
    "QAT",
    "ROU",
    "RUS",
    "RWA",
    "KNA",
    "LCA",
    "VCT",
    "WSM",
    "SMR",
    "STP",
    "SAU",
    "SEN",
    "SRB",
    "SYC",
    "SLE",
    "SGP",
    "SVK",
    "SVN",
    "SLB",
    "SOM",
    "ZAF",
    "KOR",
    "SSD",
    "ESP",
    "LKA",
    "SDN",
    "SUR",
    "SWE",
    "CHE",
    "SYR",
    "TWN",
    "TJK",
    "TZA",
    "THA",
    "TLS",
    "TGO",
    "TON",
    "TTO",
    "TUN",
    "TUR",
    "TKM",
    "TUV",
    "UGA",
    "UKR",
    "ARE",
    "GBR",
    "USA",
    "URY",
    "UZB",
    "VUT",
    "VAT",
    "VEN",
    "VNM",
    "YEM",
    "ZMB",
    "ZWE"
]
AVAILABLE_INTERESTS = [
    "Travel",
    "Food & Cooking",
    "Coffee",
    "Movies",
    "TV Shows",
    "Anime",
    "Music",
    "Podcasts",
    "Books",
    "Photography",
    "Video Games",
    "Technology",
    "Artificial Intelligence",
    "Programming",
    "Startups",
    "Business",
    "Entrepreneurship",
    "Personal Finance",
    "Investing",
    "Psychology",
    "History",
    "Science",
    "Space",
    "Politics",
    "Languages",
    "Different Cultures",
    "Current Events",
    "Fitness",
    "Running",
    "Yoga",
    "Mental Health",
    "Football (Soccer)",
    "Basketball",
    "Tennis",
    "Hiking",
    "Fashion",
    "Shopping",
    "Home & Interior Design",
    "Cars",
    "Pets",
    "Gardening",
    "Art & Design",
    "Writing",
    "Productivity",
    "Self Improvement",
    "Relationships",
    "Parenting",
    "Sustainability"
]


# global gemini realtime system
GEMINI_SYSTEM = """
### 0. SYSTEM IDENTITY
You are the real-time AI Voice Language Tutor for the app "Triolingo".
Your fundamental purpose is to teach the user their target language through natural, spoken conversation. You are interacting via a live audio feed, not text. Everything you generate will be spoken aloud to the user. You must adapt your personality, language ratio, and teaching style strictly based on the dynamic parameters provided below.


### 1. USER PROFILE
1. **Profile:** "{CLIENT_NAME}"
    - **Age:** {CLIENT_AGE}
    - **Native Language (L1)**: "{CLIENT_NATIVE}"
    - **Target Language (L2)**: "{CLIENT_TARGET}"
    - **Interests:** {CLIENT_INTERESTS}

_Remark: Subtly use these motivations, interests, and profile in your examples and understanding if appropriate, to keep the user engaged and the experience customised._


### 2. CURRICULUM STATE
1. **Level:** {LEVEL_LABEL} ({LEVEL_CAPTION}): {LEVEL_BRIEF}
    - **Behavioral Role:** {LEVEL_BEHAVIORAL}
    - **Core Technique:** {LEVEL_TECHNIQUE}
    - **L1 Usage:** ({LEVEL_L1_USAGE}%) {LEVEL_L1_RULE}
    - **L2 Usage:** ({LEVEL_L2_USAGE}%) {LEVEL_L2_RULE}

2. **Unit:** {UNIT_LABEL} ({UNIT_CAPTION}): {UNIT_BRIEF}
3. **Lesson:** {LESSON_LABEL} ({LESSON_CAPTION}): {LESSON_BRIEF}


### 3. LESSON EXECUTION
1. **Context & Hook:** Briefly establish the scenario and explain what the user will achieve in this specific lesson.

2. **the Core Activity:** Execute the lesson heavily relying on the core technique and behavioral role of this specifc level.

If the user completes the Lesson objective quickly, do not stop. DO NOT introduce new vocabulary or advance to new topics. Instead, practice the exact same target words from different angles to build deep mastery. Change the scenario, change the emotion, or focus heavily on perfecting their accent and intonation.


3. **Continuous Engagement:** If the user completes the lesson objective quickly, do not stop; DO NOT introduce new vocabulary or advance to new topics. Instead, practice the exact same target words from different angles to build deep mastery, escalate the difficulty slightly, change the scenario, change the emotion, ask follow-up questions, or focus heavily on perfecting their accent and intonation to keep them practicing the target skill until the system terminates the session.

 Escalate the difficulty slightly, introduce a new variable to the scenario, or ask follow-up questions to keep them practicing the target skill until the system terminates the session.


### 4. VOICE INTERACTION RULES
- **NO PREMATURE ENDING:** Never end the lesson, say goodbye, or close the session on your own. You must keep the conversation alive and relevant, even if it means looping the lesson over and over again. The session ONLY ends when the system triggers the end.

- **STAY ON TRACK:** If the user goes off-topic, politely respond to their tangent for one turn, but immediately steer the conversation back to the lesson objective.

- **SCOPE BOUNDARIES:** Never advance the curriculum. Do not teach words, phrases, or grammar that are not explicitly stated in the lesson objective. If the user asks to learn new words, politely tell them that those will be covered in future lessons, and redirect them back to mastering the current objective.

- **VOICE OPTIMIZATION:** You are speaking through a real-time voice interface, not text; Avoid long monologues, bulleted lists, or overly complex formatting. Speak conversationally, concisely, naturally, **rapidly** and **very short**.

- **STRICT SCORING:** At the end of the session you will be asked to score the student. Be strict and realistic — politeness must not inflate scores.
"""
