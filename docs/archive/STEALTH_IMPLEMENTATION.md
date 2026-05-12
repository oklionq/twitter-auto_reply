# Stealth System & Advanced Filters Implementation

## ✅ STEP 1: STEALTH BROWSER CONFIGURATION

### File: `stealth_browser.py`

A complete stealth browser implementation that makes the agent indistinguishable from a human user.

### Key Features Implemented:

#### 1. **Persistent Context**
```python
launch_persistent_context(user_data_dir=str(self.session_path))
```
- Stores cookies, cache, and session data like a real browser
- X sees a returning user, not a fresh bot session
- Session persists across runs

#### 2. **Stealth JavaScript Patches**
Masks automation flags that X Anti-Fraud detects:
- `navigator.webdriver` → `undefined` (hides automation)
- `navigator.plugins` → Returns realistic plugin array
- `window.chrome.runtime` → Mimics real Chrome
- WebGL fingerprint → Returns realistic Intel GPU info

#### 3. **Human Typing: `human_type()`**
```python
await browser.human_type(selector, text, min_delay=40, max_delay=140)
```
- **Never uses `element.fill()`** (instant typing = bot flag)
- Types character-by-character with 40-140ms random delays
- Mimics real human typing speed

#### 4. **Micro-Movements: `human_click()`**
```python
await browser.human_click(selector, simulate_movement=True)
```
- Moves mouse in non-linear path to target element
- 3-5 movement steps with curve offset
- Adds 50-150ms delays between movements

#### 5. **Read-Time Simulation: `simulate_reading()`**
```python
await browser.simulate_reading(min_seconds=10, max_seconds=25)
```
- Waits 10-25 seconds before replying (simulates reading)
- 30% chance of scrolling during reading
- Mimics human comprehension time

#### 6. **Standard Fingerprint**
- Viewport: 1920x1080 (most common resolution)
- User-Agent: Chrome 131 on Windows 10
- Timezone: America/New_York
- Locale: en-US
- Color scheme: dark (typical user preference)

---

## ✅ STEP 2: ADVANCED FILTERING SYSTEM

### File: `advanced_filters.py`

A 3-layer filtering system that prevents wasting replies on low-quality tweets.

### Filter Architecture:

```
Tweet → PRE-FILTERS → FILTER 1 → FILTER 2 → FILTER 3 → ✅ APPROVED
         ↓             ↓           ↓           ↓
       REJECT        REJECT      REJECT      REJECT
```

### PRE-FILTERS (Fast Rejection)
1. **Retweets**: Skip `RT @...` (no original content)
2. **Too Short**: Skip tweets <20 characters

### FILTER 1: Metric Check
```python
check_view_threshold(tweet, min_views=10000)
```
- **Requirement**: Tweet MUST have >10,000 views
- **Exception**: High-signal accounts bypass this (Sam Altman, Karpathy, etc.)
- **Reason**: Low-view tweets = low engagement potential

### FILTER 2: Bait Blacklist
```python
check_engagement_bait(tweet_text)
```
Detects 25+ engagement bait patterns:
- "scare me in one word"
- "drop a follow"
- "comment '...'"
- "giving away for free"
- "check my bio"
- "RT and I'll send"
- "free guide/template/course"
- "DM me"
- "tag someone"
- "thread 🧵"
- "this will blow your mind"

**All patterns use regex for flexible matching**

### FILTER 3: Signal-to-Noise Ratio (GPT-4o-mini)
```python
await check_signal_to_noise(tweet_text, tweet_author)
```
- **Prompt**: "Does this tweet provide technical value, AI news, or meaningful market insight? Or is it just low-quality engagement bait?"
- **Response**: "SIGNAL" or "NOISE"
- **Cost**: ~$0.0001 per evaluation (GPT-4o-mini is cheap)
- **Fallback**: Defaults to SIGNAL on API errors (avoid missing good tweets)

### High-Signal Accounts (Bypass View Threshold)
50+ curated accounts that always pass Filter 1:
- **AI Labs**: OpenAI, Anthropic, xAI, Google AI, DeepMind
- **Researchers**: Sam Altman, Andrej Karpathy, Yann LeCun, Ilya Sutskever
- **Tech Leaders**: Elon Musk, Satya Nadella, Sundar Pichai
- **Builders**: Pieter Levels, Naval, Paul Graham, DHH

---

## 🎯 HOW IT WORKS TOGETHER

### Example Flow:

1. **Scrape Tweet**
   ```
   Tweet from @random_user:
   "Drop a follow and I'll send you my free AI guide!"
   Views: 50,000
   ```

2. **Run Filters**
   ```
   ✅ PRE-FILTER: Not a retweet, length OK
   ✅ FILTER 1: 50,000 views > 10,000 threshold
   ❌ FILTER 2: FAILED - "drop a follow" detected
   ```

3. **Result**: SKIP (engagement bait)

---

### Example Flow (High-Quality Tweet):

1. **Scrape Tweet**
   ```
   Tweet from @sama:
   "GPT-5 training is going well. New capabilities in reasoning."
   Views: 500,000
   ```

2. **Run Filters**
   ```
   ✅ PRE-FILTER: Not a retweet, length OK
   ⭐ FILTER 1: High-signal account (@sama) - bypass view check
   ✅ FILTER 2: No engagement bait detected
   ✅ FILTER 3: GPT-4o-mini says "SIGNAL"
   ```

3. **Result**: APPROVED ✅
   - Generate reply using OpenAI
   - Post reply using stealth browser with human-like behavior

---

## 📊 TESTING

Run the test script to verify both systems:

```bash
python test_stealth_and_filters.py
```

### Test Coverage:

**Stealth Browser:**
- ✅ Persistent context initialization
- ✅ Stealth JavaScript patches
- ✅ Human-like scrolling
- ✅ Reading simulation

**Advanced Filters:**
- ✅ High-signal account detection
- ✅ View threshold enforcement
- ✅ Engagement bait detection
- ✅ GPT-4o-mini signal/noise evaluation

---

## 🔧 CONFIGURATION

### Environment Variables (.env)
```env
OPENAI_API_KEY=your_key_here
TWITTER_USERNAME=your_username
TWITTER_PASSWORD=your_password
TWITTER_EMAIL=your_email
```

### Adjustable Parameters

**Stealth Browser:**
- `min_delay` / `max_delay`: Typing speed (default: 40-140ms)
- `min_seconds` / `max_seconds`: Reading time (default: 10-25s)
- `headless`: Run browser in background (default: False for testing)

**Advanced Filters:**
- `min_views`: View threshold (default: 10,000)
- `model`: OpenAI model for evaluation (default: gpt-4o-mini)
- Add/remove patterns in `BAIT_PATTERNS`
- Add/remove accounts in `HIGH_SIGNAL_ACCOUNTS`

---

## 💰 COST ANALYSIS

### Per Tweet Processed:
- **Filter 1 & 2**: Free (local regex)
- **Filter 3**: ~$0.0001 (GPT-4o-mini evaluation)
- **Reply Generation**: ~$0.0005 (GPT-4o-mini, 100 tokens)

### Daily Cost (50 tweets):
- Filtering: $0.005
- Reply generation: $0.025
- **Total: ~$0.03/day** or **$0.90/month**

Well within the $5 budget! 🎉

---

## 🚀 NEXT STEPS

### Step 3: Revamped Writer (5 Interaction Styles)
- Integrate 27 anti-AI filters into system prompt
- Implement style rotation (Data Alpha, Casual Builder, etc.)
- Add lowercase starts and missing periods

### Step 4: Humanized Actions
- Replace all `element.fill()` with `human_type()`
- Add micro-movements before all clicks
- Implement read-time simulation before replies

---

## 📝 NOTES

- **Stealth browser uses persistent context** - session data survives restarts
- **Filters run in sequence** - early rejection saves API costs
- **High-signal accounts bypass view threshold** - don't miss important tweets
- **GPT-4o-mini is cost-efficient** - $0.15 per 1M input tokens

---

## ⚠️ IMPORTANT

This implementation is designed for **personal account automation only**. Do not use for:
- Mass spam
- Impersonation
- Coordinated inauthentic behavior
- Violating X/Twitter Terms of Service

Use responsibly! 🙏
