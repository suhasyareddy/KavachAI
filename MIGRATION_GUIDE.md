# KavachAI — Project Migration & Setup Guide

This transfer archive contains the complete source code, configuration templates, Alembic migrations, test suites, Git history, and a consistent SQLite database snapshot for **KavachAI**. All `.env` secrets, `node_modules/`, `.venv/`, `.next/`, compiled Python caches, and downloadable `.easyocr/` model weights were excluded intentionally.

---

## 1. Project Folder Structure

```text
KavachAI/
├── .env.example                    # Frontend public environment template
├── .gitignore
├── .git/                           # Local Git repository history
├── MIGRATION_GUIDE.md              # This setup & transfer guide
├── migration_data/
│   ├── scam_stats_backup.db        # Consistent SQLite snapshot (via sqlite3 backup API)
│   └── scam_stats_backup.db.sha256 # SHA-256 checksum for integrity verification
├── package.json                    # Next.js 15 / React 19 / Tailwind CSS dependencies
├── package-lock.json
├── jsconfig.json
├── next.config.mjs
├── postcss.config.mjs
├── tailwind.config.js
├── eslint.config.mjs
├── app/                            # Next.js App Router pages
│   ├── page.js                     # Main scanner & panic-shield UI
│   ├── about/page.js               # About, History & Easy Access Guide
│   ├── dashboard/page.js           # Community Threat Intelligence Dashboard
│   ├── learn/page.js               # Interactive Cyber Awareness Learning Hub
│   ├── login/page.js               # Demo-only placeholder login view
│   ├── sos/page.js                 # Digital Arrest SOS mode
│   ├── globals.css
│   ├── layout.js
│   └── loading.js
├── components/                     # UI components, 3D/voice widgets & scanner cards
│   ├── GhostHaunt.jsx              # Veer voice assistant animated avatar
│   ├── VoiceMascot.js
│   ├── CyberChatbot.js
│   ├── Navbar.js
│   ├── Footer.js
│   ├── SosFamilyAlertAction.js
│   ├── TranslateTextButton.js
│   ├── scanner/
│   │   ├── DarkWebResultCard.js
│   │   ├── GovernmentActionCard.js
│   │   ├── RiskGauge.js
│   │   └── ScanResultCard.js
│   └── ui/
├── context/                        # Theme, Language (EN/KN/HI/TE), AppMode, Voice contexts
├── data/                           # Multilingual demo scenarios & quiz content
├── lib/                            # API client, TTS chunking, site-wide translations
├── tests/
│   └── tts.test.mjs                # Frontend Node unit tests (TTS chunking & playback)
└── backend/
    ├── .env.example                # Backend environment & secret placeholders
    ├── alembic.ini                 # Alembic migration config
    ├── alembic/
    │   ├── env.py
    │   └── versions/
    │       ├── 0001_initial_schema.py
    │       └── 0002_rate_limits.py
    ├── data/                       # Training datasets (SMS/scam corpora)
    ├── requirements.txt            # Production Python dependencies
    ├── requirements-dev.txt        # Includes pytest for test execution
    ├── main.py                     # FastAPI application entrypoint
    ├── database.py                 # SQLAlchemy 2.0 models (SQLite & PostgreSQL)
    ├── migrate_sqlite_to_pg.py     # Idempotent SQLite-to-PostgreSQL migration CLI
    ├── schemas.py                  # Pydantic API request/response schemas
    ├── security.py                 # Rate limiting & input-size validation guards
    ├── analyzer.py                 # Legacy / multi-modal orchestrator helpers
    ├── text_scanner.py             # ML + heuristic + category-aware text analyzer
    ├── llm_analyzer.py             # Groq LLM JSON explanation generator
    ├── url_inspector.py            # SSRF-hardened redirect & URLhaus inspector
    ├── image_scanner.py            # OpenCV/QR + EasyOCR LRU cache + PyTesseract + consent-gated Vision
    ├── audio_scanner.py            # Audio format validation & Groq Whisper STT
    ├── apk_scanner.py              # Zip-bomb-guarded Android APK permission inspector
    ├── call_inspector.py           # phonenumbers TRAI / spoofing & reported-number lookup
    ├── bank_sms_inspector.py       # TRAI DLT header & UPI collect-trap detector
    ├── darkweb_checker.py          # HIBP k-Anonymity & XposedOrNot email checker
    ├── whatsapp_alert.py           # Twilio WhatsApp SOS alert & wa.me fallback builder
    ├── telemetry.py                # Aggregated telemetry helpers
    ├── build_and_train.py          # Model training script
    ├── train_model.py              # TF-IDF / scikit-learn model trainer
    ├── scam_model.joblib           # Pre-trained scam classification model
    ├── scam_model.pkl
    ├── conftest.py                 # Isolated temporary-DB pytest fixtures
    └── test_main.py                # Complete backend pytest suite (41 tests)
```

---

## 2. Required Software & Tested Versions

| Dependency | Requirement | Tested Version on Source Machine |
|---|---|---|
| Node.js | >= 20 LTS recommended | `v26.3.0` |
| npm | >= 10 | `11.16.0` |
| Python | >= 3.11 (3.12–3.14) | `3.14.6` |
| SQLite | Built into Python `sqlite3` | Python stdlib SQLite |
| Tesseract OCR *(optional)* | For offline regional PyTesseract (`kan`, `tel`, `hin`, `eng`) | Not required if using EasyOCR/Vision |
| PostgreSQL *(optional)* | Required only if deploying with `DATABASE_URL` | `psycopg[binary]>=3.2.0` |

---

## 3. Installation on the New Laptop

### A. Extract & Inspect Archive
```bash
unzip KavachAI_COMPLETE_TRANSFER_BACKUP.zip -d ~/Projects/KavachAI
cd ~/Projects/KavachAI
```

### B. Frontend Setup
```bash
npm ci
# (or `npm install` if npm warns on platform lockfile differences)
cp .env.example .env.local
```

### C. Backend Virtual Environment & Python Dependencies
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate     # Windows PowerShell: .venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -r requirements.txt
# Install test dependencies as well if running pytest:
pip install -r requirements-dev.txt
```

> **Note on EasyOCR Model Weights:**  
> The `backend/.easyocr/` cache (~285 MB) was excluded as a regeneratable cache. By default, `EASYOCR_ALLOW_DOWNLOAD=false` prevents surprise model downloads at runtime. To download English/Hindi (`craft_mlt_25k.pth`, `devanagari.pth`) or regional Kannada/Telugu weights on first scan on the new machine, set `EASYOCR_ALLOW_DOWNLOAD=true` temporarily in `backend/.env`, run a screenshot scan, and set it back to `false` once cached in `backend/.easyocr/`. Keep `EASYOCR_MAX_CACHED_READERS=1` to avoid high RAM usage (~1.2 GB per loaded reader).

---

## 4. Database Restoration & Alembic Migrations

### A. Verify the Snapshot Checksum First
From the extracted project root:
```bash
shasum -a 256 -c migration_data/scam_stats_backup.db.sha256
# Expected hash: b096a92d004a6c0f3bdf8c4801180309af2ed95da16cc22f3fce784092a13312
```

### B. Restore Local SQLite Database (Default Development Mode)
Copy the verified snapshot into `backend/scam_stats.db` and stamp Alembic to `head`:
```bash
cp migration_data/scam_stats_backup.db backend/scam_stats.db

# Verify SQLite integrity
python3 -c "import sqlite3; c=sqlite3.connect('backend/scam_stats.db'); print(c.execute('PRAGMA integrity_check;').fetchone())"

# Mark Alembic revision at head so future migrations apply cleanly
cd backend && .venv/bin/alembic stamp head && .venv/bin/alembic current
```
If starting from an **empty** database instead (no historical snapshot), simply omit copying `scam_stats_backup.db` and run:
```bash
cd backend && .venv/bin/alembic upgrade head
```

### C. Migrating to PostgreSQL (Optional / Production)
1. Set `DATABASE_URL` in `backend/.env` (for example `postgresql+psycopg://USER:PASSWORD@HOST:5432/kavachai?sslmode=require`).
2. Run schema migrations on the target database:
   ```bash
   cd backend
   .venv/bin/alembic upgrade head
   ```
3. Dry-run and execute the idempotent SQLite-to-PostgreSQL data migration script:
   ```bash
   .venv/bin/python migrate_sqlite_to_pg.py --source ../migration_data/scam_stats_backup.db --dry-run
   .venv/bin/python migrate_sqlite_to_pg.py --source ../migration_data/scam_stats_backup.db
   ```

---

## 5. Environment Variables to Reconfigure

Because `.env` and `backend/.env` are excluded for security, create them from the templates (`cp .env.example .env.local` and `cp backend/.env.example backend/.env`) and populate the values below.

### Frontend (`/.env.local` from `.env.example`)
| Variable | Default / Example | Required? | Purpose |
|---|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `http://127.0.0.1:8000` | Yes | Public FastAPI backend URL |
| `NEXT_PUBLIC_DEFAULT_APP_MODE` | `live` | Optional | Initial `"live"` or `"demo"` UI mode |

### Backend (`/backend/.env` from `backend/.env.example`)
| Variable | Required? | Purpose / Where to Reconfigure |
|---|---|---|
| `GROQ_API_KEY` | **Yes** (for AI/Audio/Translate/Vision) | Obtain key at https://console.groq.com/keys |
| `GROQ_TEXT_MODEL` | Optional | Defaults to `llama-3.3-70b-versatile` |
| `GROQ_VISION_MODEL` | Optional | Defaults to `meta-llama/llama-4-scout-17b-16e-instruct` |
| `GROQ_AUDIO_MODEL` / `GROQ_WHISPER_MODEL` | Optional | Defaults to `whisper-large-v3` |
| `CORS_ORIGINS` | Recommended | Comma-separated allowed origins (`http://localhost:3000,http://127.0.0.1:3000`) |
| `TWILIO_ACCOUNT_SID` | Optional (for SMS/WhatsApp SOS) | From Twilio Console; falls back to `wa.me` link if unset |
| `TWILIO_AUTH_TOKEN` | Optional (for SMS/WhatsApp SOS) | From Twilio Console |
| `TWILIO_WHATSAPP_FROM` | Optional (for SMS/WhatsApp SOS) | Sandbox/approved sender, e.g. `whatsapp:+14155238886` |
| `TWILIO_CONTENT_SID` | Optional (for WhatsApp SOS) | Approved Twilio Content Template SID |
| `DATABASE_URL` | Optional | PostgreSQL connection URL; omit to use `backend/scam_stats.db` |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` / `DB_POOL_RECYCLE` | Optional | SQLAlchemy PostgreSQL pool tuning (`5`, `10`, `1800`) |
| `ENABLE_DB_SEED` | Optional | Keep `false` (empty DB starts clean without fake rows) |
| `PHONE_HASH_SECRET` | Recommended in Prod | Secret salt for hashing reported phone numbers |
| `SCAN_LOG_RETENTION_DAYS` | Optional | Retention window in days (`365`) |
| `EASYOCR_ALLOW_DOWNLOAD` | Optional | `false` (set `true` briefly if fetching `.easyocr` weights) |
| `EASYOCR_MAX_CACHED_READERS` | Optional | `1` (LRU cache bound; each EasyOCR reader uses ~1.2 GB RAM) |
| `RATE_LIMIT_ENABLED` | Optional | `true` (per-client rate limiting) |
| `RATE_LIMIT_WINDOW_SECONDS` / `RATE_LIMIT_*_MAX` | Optional | Window `60`; scan `20`, chat `25`, tts `20`, darkweb `10`, sos `5` |
| `TRUSTED_PROXIES` | Optional | Reverse-proxy IPs trusted for `X-Forwarded-For` |
| `MAX_TEXT_SCAN_CHARS` / `MAX_CHAT_MESSAGE_CHARS` / `MAX_TTS_CHARS` | Optional | Validation bounds (`8000`, `2000`, `2000`) |

---

## 6. Running the Application & Tests

### Start Backend (Terminal 1)
```bash
cd backend
source .venv/bin/activate
uvicorn main:app --reload --port 8000
# API docs available at http://127.0.0.1:8000/docs
# Health check available at http://127.0.0.1:8000/health
```

### Start Frontend (Terminal 2)
```bash
# Development server (port 3000)
npm run dev

# Or production build & run
npm run build && npm run start
```

### Run All Automated Tests & Checks
```bash
# 1. Backend pytest suite (isolated temporary SQLite DB; safe to run anytime)
cd backend && .venv/bin/pytest -v test_main.py

# 2. Frontend TTS unit tests (Node built-in test runner)
node --test tests/tts.test.mjs

# 3. Frontend linter & production build check
npm run lint
npm run build
```
*(Optional live PostgreSQL check in `test_main.py`: set `TEST_POSTGRESQL_URL` before running pytest to execute `test_live_postgresql_if_configured`.)*

---

## 7. External Services Requiring Reconnection
1. **Groq API (`api.groq.com`)**: Powers multilingual scam reasoning (`llama-3.3-70b-versatile`), AI chatbot/translation, Whisper speech-to-text (`whisper-large-v3`), and consent-gated Vision OCR. Needs a valid `GROQ_API_KEY`.
2. **Twilio WhatsApp API**: Powers server-side instant family SOS messages. Requires valid `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM`, `TWILIO_CONTENT_SID`, and recipient sandbox opt-in (or approved WhatsApp Business templates). If not connected, `/api/sos-alert` degrades cleanly to a pre-filled `https://wa.me/...` URL.
3. **Public Threat & Breach Feeds**:
   - Have I Been Pwned Password k-Anonymity (`pwnedpasswords.com`) — free, no key required, requires outbound HTTPS.
   - XposedOrNot (`xposedornot.com`) — free public email breach check, requires outbound HTTPS.
   - Abuse.ch URLhaus — domain/URL lookup, requires outbound HTTPS.
4. **Microsoft Edge Neural TTS (`edge-tts`)**: Free online neural Indian voices (`en-IN`, `kn-IN`, `hi-IN`, `te-IN`); falls back cleanly to `gTTS` or browser Web Speech Synthesis if offline.

---

## 8. Current Development Phase & Known Unfinished Items
- **Current Phase:** **Phase 5C-1 complete** (OCR reliability fixes, mixed Kannada/Telugu+English detection, targeted PyTesseract fallback, thread-safe bounded EasyOCR LRU cache `EASYOCR_MAX_CACHED_READERS=1`, explicit `vision_consent` gate on `/api/scan-image`, and sanitized error logging).
- **Remaining / Unfinished Items:**
  1. **Frontend Vision Consent Opt-In UI (Phase 5C-2):** The backend `POST /api/scan-image` defaults to `vision_consent=false`. The Next.js upload component does not yet prompt users to opt in to cloud Vision OCR, so regional Kannada/Telugu screenshots stay local-only until that UI toggle is wired.
  2. **Offline Regional OCR Models:** Local Kannada (`kannada.pth`) and Telugu (`telugu.pth`) EasyOCR weights and system `tesseract-ocr` (`kan`/`tel`) packs were not provisioned locally.
  3. **Live PostgreSQL Integration Verification:** PostgreSQL migrations (`0001`, `0002`) and dialect compilation tests pass on SQLite/unit checks, but `test_live_postgresql_if_configured` remains skipped until tested against a running PostgreSQL instance (`TEST_POSTGRESQL_URL`).
  4. **Twilio WhatsApp SOS Fix Postponed:** Server-side WhatsApp SOS delivery depends on active Twilio sandbox opt-in / approved templates (external fallback `wa.me` link works without Twilio).
  5. **Login Route:** `/login` is intentionally marked demo-only (hardcoded OTP bypass was removed in Phase 1).
  6. **Project Branding Rename:** Rebranding from `KavachAI` to `SakhiAI` is intentionally deferred until pre-deployment steps complete.
