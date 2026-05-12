# X Reply Agent

Automated Twitter/X reply agent with Telegram bot control panel and OpenAI-powered responses.

## Project Structure

```
x-reply-agent/
├── main.py              # Main entry point
├── config.py            # Configuration management
├── database.py          # Database operations
├── requirements.txt     # Python dependencies
├── .env                 # Environment variables (DO NOT COMMIT)
├── .env.example         # Environment template
└── data/                # Database and session storage
    ├── bot.db           # SQLite database
    └── twitter_session.json  # Twitter session cache
```

## Phase 1: Setup & Architecture ✅

### Installation

1. **Install Python dependencies:**
```bash
cd C:\projects\x-reply-agent
pip install -r requirements.txt
```

2. **Install Playwright browsers (for Twitter scraping):**
```bash
playwright install chromium
```

3. **Configure environment variables:**
   - Edit `.env` file and add your Twitter credentials:
     - `TWITTER_USERNAME`
     - `TWITTER_PASSWORD`
     - `TWITTER_EMAIL`

4. **Test the setup:**
```bash
python main.py
```

### Database Schema

- **processed_tweets**: Stores replied tweets to avoid duplicates
- **keywords**: Monitored keywords (default: AI, OpenAI, Artificial Intelligence, ИИ, Machine Learning)
- **target_accounts**: Specific X accounts to monitor
- **settings**: Bot configuration (system prompt, auto mode, etc.)
- **daily_stats**: Daily reply counter for rate limiting

### Features Implemented

✅ SQLite database with async support  
✅ Environment configuration management  
✅ Logging setup with loguru  
✅ Default keywords pre-populated  
✅ Daily reply counter for anti-ban measures  
✅ System prompt storage in database  

## Phase 2: Telegram Bot Skeleton ✅

### Telegram Bot Features

**Main Menu (Reply Keyboard):**
- 🎛 Control Panel - Start/Stop monitoring
- ⚙️ Settings - Manage keywords
- 📝 Prompt Settings - Update AI system prompt
- 📊 Statistics - View daily stats

**Control Panel:**
- ▶️ Start/Stop monitoring toggle
- 🤖 Auto Mode toggle (Approval vs Fully Auto)
- Real-time status display
- Daily reply counter

**Settings Menu:**
- ➕ Add keywords
- ➖ Remove keywords
- 👁 View all active keywords

**Prompt Settings:**
- View current system prompt
- ✏️ Update prompt directly from Telegram

**Approval Mode (Phase 4):**
- ✅ Approve & Post button
- 🔄 Regenerate button
- ❌ Reject button

### Running the Bot

```bash
python main.py
```

The bot will start and wait for commands in Telegram. Use `/start` to see the main menu.

## Phase 3: Twitter Scraper/Client ✅

### Twitter Integration

**Library:** `twscrape` - robust Twitter scraping without official API limitations

**Features:**
- 🔍 Search tweets by keywords
- 👤 Monitor specific accounts
- 💬 Reply to tweets
- 🔄 Session management (persistent login)
- 🚫 Automatic duplicate detection
- ⏱ Rate limiting and delays

**Files:**
- `twitter_client.py` - Twitter API wrapper with twscrape
- `twitter_monitor.py` - Background monitoring service
- `test_twitter.py` - Test script for Twitter functionality

### Setup Twitter Credentials

1. **Edit `.env` file:**
```env
TWITTER_USERNAME=your_twitter_username
TWITTER_PASSWORD=your_twitter_password
TWITTER_EMAIL=your_twitter_email
```

2. **Test Twitter connection:**
```bash
python test_twitter.py
```

This will:
- Add your Twitter account to twscrape pool
- Login and save session
- Search for 5 tweets with keyword "AI"
- Display results

### How It Works

1. **Initialization:** Adds Twitter account to twscrape pool and logs in
2. **Monitoring Loop:** Every 5 minutes, searches for tweets matching active keywords
3. **Deduplication:** Checks database to avoid processing same tweet twice
4. **Rate Limiting:** Respects daily limits and random delays between actions

### Anti-Ban Measures

✅ Random delays (3-15 minutes between replies)  
✅ Daily limit (max 20 replies/day)  
✅ Session caching (no repeated logins)  
✅ Skip retweets  
✅ Natural human-like timing  

## Phase 4: OpenAI Integration ✅

### OpenAI Features

**AI Reply Generation:**
- 🤖 Uses GPT-4o-mini (cost-effective)
- 📝 Context-aware replies under 280 characters
- 🎭 Human-like tone (no robotic phrases)
- 🔄 Regeneration with variation
- 📊 Sentiment analysis

**Approval Workflow:**
- 📱 Tweet sent to Telegram with generated reply
- ✅ **Approve & Post** - Posts reply to Twitter
- 🔄 **Regenerate** - Generates new reply with variation
- ❌ **Reject** - Discards the reply

**Auto Mode:**
- Toggle in Control Panel
- When enabled: posts replies automatically without approval
- Notifications sent to Telegram after posting

**Files:**
- `openai_client.py` - OpenAI API wrapper
- `test_openai.py` - Test script for reply generation

### Test OpenAI Integration

```bash
python test_openai.py
```

This will generate replies for a sample tweet and show sentiment analysis.

### How Approval Mode Works

1. **Tweet Found:** Monitor finds matching tweet
2. **AI Generation:** OpenAI generates reply
3. **Telegram Notification:** You receive message with:
   - Original tweet
   - Generated reply
   - Tweet stats (likes, retweets)
   - Three buttons: Approve, Regenerate, Reject
4. **Your Action:**
   - Click **Approve** → Reply posts to Twitter
   - Click **Regenerate** → New reply generated
   - Click **Reject** → Tweet skipped

### System Prompt Customization

Update the AI behavior from Telegram:
1. Go to **📝 Prompt Settings**
2. Click **✏️ Change Prompt**
3. Enter new instructions

Example prompts:
- "Be sarcastic and witty"
- "Be professional and helpful"
- "Be enthusiastic about AI technology"

## Phase 5: Execution Logic & Final Polish ✅

### Error Handling & Rate Limiting

**New Features:**
- 🔄 **Retry with exponential backoff** (3 attempts)
- ⚠️ **Rate limit detection** and automatic pause
- 🛡️ **Session health monitoring** (auto-reset on failures)
- 📊 **Smart rate limiter** with random delays
- 💬 **Admin notifications** for all errors
- 🔍 **Detailed error messages** (Twitter, OpenAI)

**Files:**
- `utils.py` - RateLimiter, ErrorHandler, SessionManager
- `USER_GUIDE.md` - Complete user documentation

### Error Handling

**Twitter Errors:**
- Rate limits (429) → Auto-pause and retry
- Authentication (401) → Notify admin
- Forbidden (403) → Account restriction warning
- Not found (404) → Tweet deleted
- Timeout → Retry with backoff

**OpenAI Errors:**
- Rate limits → Wait and retry
- Invalid API key → Configuration error
- Quota exceeded → Add credits warning
- Timeout → Retry with backoff

### Rate Limiting

**Smart Delays:**
- Random delays: 3-15 minutes (±20% jitter)
- Minimum 30 seconds between actions
- Daily limit: 20 replies/day
- Auto-reset at midnight

**Session Management:**
- Tracks consecutive failures (max 5)
- Auto-reset after 1 hour of inactivity
- Reinitializes Twitter client on health check failure

### Admin Notifications

**You receive Telegram notifications for:**
- ✅ Successfully posted replies (Auto Mode)
- ❌ Processing errors
- ⚠️ Daily limit reached
- 🔍 Search errors
- 📝 Posting failures

---

## 🎉 Project Complete!

All 5 phases implemented:

✅ **Phase 1**: Setup & Architecture  
✅ **Phase 2**: Telegram Bot Skeleton  
✅ **Phase 3**: Twitter Scraper/Client  
✅ **Phase 4**: OpenAI Integration  
✅ **Phase 5**: Execution Logic & Final Polish  

---

## 🚀 Getting Started

### Quick Start

1. **Install dependencies:**
```bash
cd C:\projects\x-reply-agent
pip install -r requirements.txt
playwright install chromium
```

2. **Configure Twitter credentials in `.env`:**
```env
TWITTER_USERNAME=your_username
TWITTER_PASSWORD=your_password
TWITTER_EMAIL=your_email
```

3. **Run the bot:**
```bash
python main.py
```

4. **Open Telegram and send `/start` to your bot**

### Testing

**Test Twitter:**
```bash
python test_twitter.py
```

**Test OpenAI:**
```bash
python test_openai.py
```

---

## 📖 Documentation

See **[USER_GUIDE.md](USER_GUIDE.md)** for complete documentation:
- Detailed setup instructions
- How to use Telegram interface
- Keywords and prompt management
- Approval vs Auto mode
- Anti-ban best practices
- Troubleshooting guide
- Example workflows

---

## 🔑 Key Features

### Telegram Control Panel
- ▶️ Start/Stop monitoring
- 🤖 Toggle Auto Mode
- ⚙️ Manage keywords
- 📝 Customize AI prompt
- 📊 View statistics

### AI-Powered Replies
- 🤖 GPT-4o-mini (cost-effective)
- 💬 Context-aware responses
- 🎭 Human-like tone
- 🔄 Regeneration with variation
- 📏 Under 280 characters

### Approval Workflow
- 📱 Review before posting
- ✅ Approve & Post
- 🔄 Regenerate
- ❌ Reject

### Anti-Ban Protection
- ⏱ Random delays (3-15 min)
- 📊 Daily limit (20 replies)
- 🔐 Session caching
- 🚫 Skip retweets
- 🛡️ Rate limit handling
- 🔄 Auto-retry on errors

---

## 📁 Project Files

```
x-reply-agent/
├── main.py              # Entry point
├── config.py            # Configuration management
├── database.py          # SQLite database operations
├── telegram_bot.py      # Telegram bot (aiogram v3)
├── twitter_client.py    # Twitter scraper (twscrape)
├── twitter_monitor.py   # Background monitoring service
├── openai_client.py     # OpenAI GPT-4o-mini integration
├── utils.py             # Rate limiter, error handler, session manager
├── test_twitter.py      # Twitter connection test
├── test_openai.py       # OpenAI generation test
├── requirements.txt     # Python dependencies
├── .env                 # Configuration (YOUR CREDENTIALS)
├── .env.example         # Configuration template
├── .gitignore          # Git ignore rules
├── README.md           # This file
├── USER_GUIDE.md       # Complete user documentation
└── data/
    ├── bot.db          # SQLite database
    ├── bot.log         # Application logs
    └── twitter_session.json  # Twitter session cache
```

---

## 🔒 Security

**Never commit or share:**
- `.env` file (contains API keys)
- `data/twitter_session.json` (Twitter session)
- Any API keys or tokens

**Safe to share:**
- All `.py` files
- `requirements.txt`
- `.env.example`
- Documentation

---

## 💰 Cost Optimization

**Using GPT-4o-mini:**
- ~$0.15 per 1M input tokens
- ~$0.60 per 1M output tokens
- Average reply: ~100 tokens
- **20 replies/day ≈ $0.01/day**
- **Your $5 budget ≈ 500 days** 🎉

---

## 🎯 Best Practices

1. **Start with Approval Mode** - Review replies before posting
2. **Use specific keywords** - Target your niche
3. **Customize the prompt** - Match your voice
4. **Stay under 20 replies/day** - Avoid Twitter restrictions
5. **Monitor logs** - Check `data/bot.log` for issues

---

## 🐛 Troubleshooting

**Bot not starting:**
- Check `.env` has correct API keys
- Run `pip install -r requirements.txt`

**Twitter login failed:**
- Verify credentials in `.env`
- Try logging in manually first
- Check if account is restricted

**OpenAI errors:**
- Verify API key is valid
- Check account has credits
- Using `gpt-4o-mini` model

**No tweets found:**
- Add keywords in Settings
- Check keywords are relevant
- Twitter may have rate limits

See **[USER_GUIDE.md](USER_GUIDE.md)** for detailed troubleshooting.

---

## 📞 Support

**Logs:** `C:\projects\x-reply-agent\data\bot.log`  
**Database:** `C:\projects\x-reply-agent\data\bot.db`  

Check logs for detailed error messages and debugging information.

---

**Built with:**
- Python 3.10+
- aiogram v3 (Telegram)
- twscrape (Twitter)
- OpenAI GPT-4o-mini
- SQLite (Database)

**Ready to grow your X account organically! 🚀**

---

**Security Notes:**
- Never commit `.env` file
- Twitter session cookies are cached locally
- API keys are loaded from environment variables only
