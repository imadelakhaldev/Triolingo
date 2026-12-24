# Triolingo

An AI-powered real-time voice language learning platform built with **Quart**, **Google Gemini Live API**, **PocketBase**, **Firebase Authentication**, and **Stripe**.

Triolingo connects learners to an interactive, low-latency voice tutor over WebSockets, guiding them through a structured large curriculum (`Stages` → `Units` → `Classes`) tailored to their native language, target language, and personal interests.

---

## Key Features

- **Real-Time Voice Tutoring**: Bidirectional WebSocket proxy (`/stream/<level>/<unit>/<lesson>/`) streaming browser audio directly to the Gemini Live API (`gemini-3.1-flash-live-preview`) with context-window compression and automatic session resumption.
- **Automated Performance Scoring**: Uses Gemini function calling (`submit_scores`) at the end of each session to record student `experience` (0–512) and lesson `completion` (0–100%).
- **Structured Curriculum**: Multi-stage learning hierarchy (`Stages`, `Units`, `Classes`) with progress tracking stored in PocketBase.
- **Firebase Authentication**: Supports Google/Firebase ID token verification, HTTP-only session cookies, and Bearer token authentication.
- **PocketBase Storage Backend**: Lightweight local database with bundled `darwin_amd64` and `linux_amd64` binaries, schema migrations, and a protected `/storage` REST API.
- **Metered Billing & Stripe Payments**: Tracks Gemini audio/text usage via Internal Token Units (ITU) and integrates with Stripe Checkout for credit top-ups.
- **Multi-Language UI (i18n/l10n)**: Supports 42 locales using Babel `.po`/`.mo` catalogs, with an automated translation helper script.
- **PWA & Push Notifications**: Includes a web app manifest, OneSignal service worker, and a daily notification scheduler.

---

## Tech Stack

- **Backend**: Python, [Quart](https://quart.palletsprojects.com/), [Hypercorn](https://hypercorn.readthedocs.io/) (ASGI)
- **AI / Voice**: Google Gemini Live API (WebSockets)
- **Database**: [PocketBase](https://pocketbase.io/)
- **Auth**: Firebase Admin SDK
- **Payments**: Stripe
- **i18n**: Babel / Flask-Babel
- **Frontend**: Jinja2 templates, Bootstrap, jQuery
- **Reverse Proxy**: Nginx (with WebSocket upgrade & SSL support)

---

## Project Structure

```text
.
├── coglex/
│   ├── __init__.py                 # Quart app initialization, auth decorators, i18n setup
│   ├── dynamic/
│   │   └── scripts/
│   │       ├── notifier.py         # Daily OneSignal push notification scheduler
│   │       └── translator.py       # Automated .po translation script
│   ├── gateway/
│   │   ├── platform/               # Web UI routes (registration, curriculum, account, Stripe)
│   │   └── stream/                 # Gemini Live API WebSocket proxy & ITU metering
│   ├── services/
│   │   ├── auth/                   # Session cookie & token auth endpoints (/auth/*)
│   │   └── storage/                # PocketBase CRUD API (/storage/*) & PocketBase binaries
│   ├── static/                     # CSS, JS, fonts, images, PWA manifest & service worker
│   ├── templates/                  # Jinja2 HTML templates
│   └── translations/               # Babel locale catalogs (42 locales)
├── config.py                       # Global configuration & environment variable bindings
├── utils.py                        # Colored logging and translation helpers
├── run.py                          # Development server entry point
├── babel.cfg                       # PyBabel extraction configuration
├── nginx.conf                      # Nginx reverse proxy & WebSocket configuration
└── requirements.txt                # Python dependencies
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- A [Firebase](https://firebase.google.com/) project with a service account JSON file
- A [Google Gemini API](https://ai.google.dev/) key
- A [Stripe](https://stripe.com/) account (for payment routes)

### 1. Clone & Install Dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file in the project root:

```env
SERVER_SECRET=your_server_secret_key
FIREBASE_SERVICE=service.json
POCKETBASE_PASSWORD=your_pocketbase_admin_password
STRIPE_KEY=your_stripe_secret_key
STRIPE_SECRET=your_stripe_webhook_secret
GEMINI_KEY=your_gemini_api_key
```

Place your Firebase Admin SDK credentials in `service.json` at the project root (or update `FIREBASE_SERVICE` to point to its path).

### 3. Start PocketBase

Run the PocketBase binary matching your OS from `coglex/services/storage/pocketbase/`:

```bash
# macOS
./coglex/services/storage/pocketbase/darwin_amd64 serve

# Linux
./coglex/services/storage/pocketbase/linux_amd64 serve
```

PocketBase runs on `http://127.0.0.1:8090` by default (configured in `config.py`).

### 4. Run the Application

**Development:**

```bash
python run.py
```

**Production (Hypercorn):**

```bash
hypercorn coglex:application --bind 0.0.0.0:5000
```

If deploying behind Nginx, refer to [`nginx.conf`](nginx.conf) for SSL termination and WebSocket proxy headers.

---

## Internationalization (i18n)

To extract new translatable strings and compile `.mo` catalogs:

```bash
pybabel extract -F babel.cfg -o coglex/translations/messages.pot .
pybabel update -i coglex/translations/messages.pot -d coglex/translations
pybabel compile -d coglex/translations
```

You can also auto-fill untranslated entries using `coglex/dynamic/scripts/translator.py`.

---

## License

PocketBase binaries and licensing terms are located in `coglex/services/storage/pocketbase/LICENSE.md`.
