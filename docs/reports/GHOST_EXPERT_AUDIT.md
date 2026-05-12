# GHOST EXPERT AUDIT REPORT
**Date:** 2026-05-12  
**Project:** X Reply Agent → Ghost Expert Refactoring  
**Auditor:** Senior Systems Architect

---

## 🔴 CRITICAL ISSUES

### 1. AUTOMATION BANNER DETECTED ⚠️
**Status:** CRITICAL - X can detect automation

**Current Implementation:**
```python
# stealth_browser.py:45
self.context = await self.playwright.chromium.launch_persistent_context(
    user_data_dir=str(self.session_path),
    headless=headless,
    # ❌ Using Chromium instead of Chrome
    # ❌ Missing channel: 'chrome'
)
```

**Problems:**
- Using `chromium` instead of system-installed Chrome
- Banner "Chrome is being controlled by automated test software" visible
- X's anti-bot systems can detect this immediately

**Solution Required:**
```python
# Use actual Chrome browser
self.browser = await self.playwright.chromium.launch(
    channel='chrome',  # ✅ Use system Chrome
    args=[
        '--disable-infobars',
        '--disable-blink-features=AutomationControlled',
    ],
    ignore_default_args=['--enable-automation']
)
```

---

## 🟡 ARCHITECTURE ISSUES

### 2. PROJECT STRUCTURE - NOT PROFESSIONAL
**Current Structure:**
```
x-reply-agent/
├── src/
│   ├── ai/              ✅ Good
│   ├── bot/             ✅ Good
│   ├── core/            ⚠️ Mixed responsibilities
│   ├── database/        ✅ Good
│   ├── filters/         ✅ Good
│   ├── scrapers/        ⚠️ Should be in core
│   └── utils/           ✅ Good
```

**Problems:**
- `scrapers/` and `core/` overlap
- No dedicated `/config` folder for blacklists/keywords
- Stealth logic mixed with scraping logic

**Proposed Structure:**
```
ghost-expert/
├── src/
│   ├── core/
│   │   ├── browser.py          # Stealth browser setup
│   │   ├── scraper.py          # Scroll-discovery engine
│   │   └── navigator.py        # Navigation logic
│   ├── ai/
│   │   ├── openai_client.py    # OpenAI integration
│   │   ├── alpha_voice.py      # Humanization filters
│   │   └── signal_filter.py    # Signal/Noise detection
│   ├── bot/
│   │   ├── telegram_bot.py     # Telegram handlers
│   │   └── approval_queue.py   # 20-min timeout logic
│   ├── database/
│   │   └── database.py
│   └── utils/
│       ├── config.py
│       └── rate_limiter.py
├── config/
│   ├── blacklist.json          # Ad patterns, bait phrases
│   ├── keywords.json           # Monitored keywords
│   └── .env                    # Credentials
├── main.py
└── requirements.txt
```

---

## 🟡 NAVIGATION & ANTI-BAN ISSUES

### 3. PAGE REFRESH DETECTED
**Location:** `playwright_feed_scraper.py`

**Current Code:**
```python
# ❌ PROBLEM: Uses page.reload() somewhere
# This is a RED FLAG for X's anti-bot
```

**Status:** Need to verify if `page.reload()` is used
**Solution:** Replace with smart scroll using `page.mouse.wheel()`

---

### 4. AD DETECTION - INCOMPLETE
**Current Implementation:**
```python
# playwright_feed_scraper.py has some ad detection
# But needs Russian markers and more robust filtering
```

**Missing Patterns:**
- Russian "Реклама" marker
- Sponsored content variations
- Promoted tweet edge cases

**Solution Required:**
```python
AD_MARKERS = [
    'Promoted',
    'Ad',
    'Sponsored',
    'Реклама',  # Russian
    'data-testid="placementTracking"'
]
```

---

### 5. INTERACTION LOGIC - MISSING ORGANIC MIX
**Current:** Always replies to every signal tweet
**Required:** 
- 70% Reply
- 20% RT (for high-signal accounts)
- 10% Just Like
- Always Like before Reply

**Status:** `interaction_engine.py` exists but needs verification

---

## 🟢 WORKING FEATURES

### ✅ Stealth JavaScript Patches
- `navigator.webdriver` override ✅
- Plugin spoofing ✅
- Hardware randomization ✅
- WebGL vendor override ✅

### ✅ Human-Like Behavior
- Gaussian typing delays ✅
- Typo simulation (5% chance) ✅
- Mouse movement curves ✅
- Reading simulation ✅

### ✅ Persistent Context
- Session storage ✅
- Cookie persistence ✅

---

## 🔴 AI VOICE ISSUES

### 6. ALPHA VOICE NOT FULLY IMPLEMENTED
**Current:** Uses `ALPHA_VOICE_SYSTEM_PROMPT_V2.md`
**Missing:**
- 27 humanization filters from "Убирает признаки ИИ текста.docx"
- "Pragmatic Builder" persona from transcription
- Lowercase starts (50%)
- Slang: "rn", "btw", "w/"

**Required Updates:**
```
FORBIDDEN PHRASES (Zero Tolerance):
- "Interesting"
- "Great point"
- "I'm curious"
- "It's worth noting"
- "However"
- "Moreover"

REQUIRED STYLE:
- 50% lowercase starts
- No emojis
- No lists
- Use: "rn", "btw", "w/", "tbh"
- Fast-paced, blunt, technical
```

---

## 🟡 STABILITY ISSUES

### 7. ERROR HANDLING
**Current:** Basic error handling exists
**Missing:**
- Stale element recovery (re-scroll instead of crash)
- 20-minute approval timeout in Telegram
- Notification check (every 60 min)
- Sleep mode (23:00 - 09:00)

---

## 📋 REFACTORING CHECKLIST

### Phase 1: CRITICAL STEALTH FIX
- [ ] Change `chromium` to `channel: 'chrome'`
- [ ] Add `ignore_default_args: ['--enable-automation']`
- [ ] Add `--disable-infobars` to args
- [ ] Test: Verify banner is gone

### Phase 2: ARCHITECTURE
- [ ] Create `/config` folder
- [ ] Move blacklists/keywords to JSON
- [ ] Reorganize `core/` (browser, scraper, navigator)
- [ ] Merge `scrapers/` into `core/`

### Phase 3: NAVIGATION
- [ ] Remove all `page.reload()` calls
- [ ] Implement smart scroll with `page.mouse.wheel()`
- [ ] Add Russian ad markers
- [ ] Implement 8-12 min randomized loop

### Phase 4: INTERACTION
- [ ] Verify 70/20/10 split (Reply/RT/Like)
- [ ] Add "Like before Reply" rule
- [ ] Implement RT logic for high-signal accounts

### Phase 5: ALPHA VOICE
- [ ] Load 27 humanization filters
- [ ] Add "Pragmatic Builder" persona
- [ ] Implement lowercase starts (50%)
- [ ] Add slang: "rn", "btw", "w/"
- [ ] Zero-tolerance blacklist for AI phrases

### Phase 6: STABILITY
- [ ] Stale element recovery
- [ ] 20-min approval timeout
- [ ] 60-min notification check
- [ ] Sleep mode (23:00 - 09:00)

---

## 🎯 PRIORITY ORDER

1. **CRITICAL:** Fix automation banner (Phase 1)
2. **HIGH:** Architecture refactoring (Phase 2)
3. **HIGH:** Navigation fixes (Phase 3)
4. **MEDIUM:** Alpha Voice (Phase 5)
5. **MEDIUM:** Interaction logic (Phase 4)
6. **LOW:** Stability improvements (Phase 6)

---

## ⏱️ ESTIMATED TIMELINE

- Phase 1 (Stealth): 30 minutes
- Phase 2 (Architecture): 1 hour
- Phase 3 (Navigation): 45 minutes
- Phase 4 (Interaction): 30 minutes
- Phase 5 (Alpha Voice): 1 hour
- Phase 6 (Stability): 45 minutes

**Total:** ~4.5 hours

---

## 🚨 IMMEDIATE ACTION REQUIRED

**The automation banner is the #1 blocker.** X's anti-bot systems will flag the account immediately. This must be fixed before any other work.

**Next Step:** Proceed with Phase 1 refactoring?
