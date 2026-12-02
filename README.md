<div align="center">
  <img src="docs/banner.png" width="820"/>
  <br/><br/>
  <strong>Curated legal and current-affairs news digests, delivered to Telegram for Indian lawyers.</strong>
  <br/>
  Visit the live site: <a href="https://wolfgangrush.github.io">wolfgangrush.github.io</a>
  <br/><br/>

  [![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
  [![Telegram](https://img.shields.io/badge/Telegram-bot-26A5E4?logo=telegram)](https://t.me)
  [![Python](https://img.shields.io/badge/python-3.10+-3776AB?logo=python)](https://python.org)
</div>


# Telegram News Bot

An automated Telegram bot that generates and delivers curated legal and current-affairs news digests tailored for Indian lawyers. It fetches news from multiple sources, deduplicates stories, enriches legal articles with judgment/order links, and uses an LLM to produce concise, lawyer-focused summaries — delivered straight to your Telegram chat.

---

## Special Credits

This project was made possible thanks to **Sidinsights / Sid**. His help and support were instrumental in bringing this project to life.

---

## Table of Contents

- [Features](#features)
- [How It Works](#how-it-works)
- [Digest Sections](#digest-sections)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
  - [Step 1: Clone the Repository](#step-1-clone-the-repository)
  - [Step 2: Create a Python Virtual Environment](#step-2-create-a-python-virtual-environment)
  - [Step 3: Install Dependencies](#step-3-install-dependencies)
  - [Step 4: Set Up API Keys and Tokens](#step-4-set-up-api-keys-and-tokens)
  - [Step 5: Configure Your Environment File](#step-5-configure-your-environment-file)
- [Usage](#usage)
  - [Generate a Full Digest (One-Time)](#generate-a-full-digest-one-time)
  - [Generate a Morning or Night Digest](#generate-a-morning-or-night-digest)
  - [Run as an Interactive Telegram Bot](#run-as-an-interactive-telegram-bot)
- [Telegram Bot Commands](#telegram-bot-commands)
- [Scheduling Automated Digests (macOS)](#scheduling-automated-digests-macos)
  - [Step 1: Edit the plist Files](#step-1-edit-the-plist-files)
  - [Step 2: Load the Launch Agents](#step-2-load-the-launch-agents)
  - [Step 3: Verify the Schedule](#step-3-verify-the-schedule)
- [Scheduling Automated Digests (Linux with cron)](#scheduling-automated-digests-linux-with-cron)
- [Configuration Reference](#configuration-reference)
  - [Required Environment Variables](#required-environment-variables)
  - [Optional Environment Variables](#optional-environment-variables)
- [Customizing News Sections](#customizing-news-sections)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Features

- **Dual digest schedule** — Morning digest (8 AM) covers Maharashtra politics, Nagpur news, and court updates. Night digest (8 PM) covers business, legal tech, AI & law, and geopolitics.
- **Multiple news sources** — Tavily search API, Google News RSS (fallback), Lokmat (Marathi), and ABP Marathi direct scraping.
- **Bilingual Marathi-English digests** — Marathi news is presented in both Marathi and English with practical translations.
- **Legal enrichment** — Automatically finds and links to judgment/order PDFs from courts for legal news items.
- **LLM-powered summaries** — Uses OpenRouter (GPT-4o-mini by default) to generate concise, lawyer-focused summaries with practical implications.
- **Smart deduplication** — Prevents repeated stories across sections using fuzzy title matching and URL tracking.
- **Freshness filtering** — Only includes news published within a configurable time window (default: 30 hours).
- **Interactive Telegram commands** — On-demand digest generation via Telegram chat commands.
- **macOS launchd integration** — Includes plist files for fully automated scheduled execution.
- **Blocked domains** — Filters out social media links (Facebook, Instagram, X/Twitter, YouTube).

---

## How It Works

```
┌─────────────┐     ┌──────────────┐     ┌────────────────┐     ┌──────────┐
│ News Sources │────>│ Deduplication │────>│ LLM Summarizer │────>│ Telegram │
│              │     │ & Filtering   │     │ (OpenRouter)   │     │   Chat   │
│ - Tavily API │     │               │     │                │     │          │
│ - Google RSS │     │ - URL dedup   │     │ - Lawyer focus │     │ - Split  │
│ - Lokmat     │     │ - Title dedup │     │ - Practical    │     │   msgs   │
│ - ABP Marathi│     │ - Freshness   │     │ - Bilingual    │     │ - HTML   │
└─────────────┘     └──────────────┘     └────────────────┘     └──────────┘
```

1. The bot fetches candidate articles from each configured news source.
2. Articles are filtered for freshness (must be within the configured time window).
3. Cross-section deduplication removes duplicate stories using fuzzy title matching.
4. For legal sections, the bot attempts to find direct links to judgments or orders.
5. An LLM generates a concise, structured digest for each section.
6. The digest is sent to your Telegram chat, automatically split if messages exceed Telegram's character limit.

---

## Digest Sections

### Morning Digest (8 AM)
| Section | Sources |
|---------|---------|
| Lokmat Live Updates | lokmat.com (Marathi + English) |
| ABP Marathi News | marathi.abplive.com (Marathi + English) |
| Maharashtra Politics & Current Affairs | Loksatta, Lokmat, ABP, The Hindu, Indian Express, TOI |
| Nagpur News | The Live Nagpur, Nagpur Today |
| Supreme Court of India | LiveLaw, Bar and Bench, sci.gov.in |
| Bombay High Court | LiveLaw, Bar and Bench, bombayhighcourt.nic.in |
| Other Courts & Tribunals | LiveLaw, Bar and Bench |

### Night Digest (8 PM)
| Section | Sources |
|---------|---------|
| Legal & Regulatory Updates | LiveLaw, Bar and Bench, lawmin.gov.in |
| Indian Business & Markets | Moneycontrol, ET, Business Standard, Livemint |
| Global Finance: BlackRock & State Street | Reuters, Bloomberg, FT, PR Newswire |
| Legal Tech India | LiveLaw, Bar and Bench, MediaNama, Inc42, Entrackr |
| Legal Tech Global | Law.com, Legal Tech News, Artificial Lawyer, Reuters |
| Artificial Intelligence & Law | Reuters, LiveLaw, Bar and Bench, The Verge, TechCrunch |
| Utilities, Petrol, Iran-USA Watch | Reuters, The Hindu, Indian Express, ET |

---

## Prerequisites

Before you begin, make sure you have the following:

1. **Python 3.10 or newer** — Check with `python3 --version`
2. **pip** — Usually comes with Python. Check with `pip3 --version`
3. **A Telegram account** — To create a bot and receive messages
4. **API keys** for:
   - [Tavily](https://tavily.com) — News search API (free tier available)
   - [OpenRouter](https://openrouter.ai) — LLM API gateway (pay-per-use)

---

## Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/telegram_news_bot.git
cd telegram_news_bot
```

### Step 2: Create a Python Virtual Environment

```bash
python3 -m venv .venv
```

Activate it:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Windows (Command Prompt)
.venv\Scripts\activate.bat
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `python-dotenv` — Loads environment variables from the `.env` file
- `requests` — HTTP client for API calls and web scraping

### Step 4: Set Up API Keys and Tokens

You need three services configured. Here's how to get each one:

#### Tavily API Key

1. Go to [https://tavily.com](https://tavily.com) and create an account.
2. Navigate to your dashboard and copy your API key.
3. The free tier includes 1,000 searches per month, which is more than enough for daily digests.

#### OpenRouter API Key

1. Go to [https://openrouter.ai](https://openrouter.ai) and create an account.
2. Add credits to your account (the bot uses GPT-4o-mini by default, which is very cheap — roughly $0.01-0.05 per digest).
3. Go to **Keys** in your dashboard and create a new API key.

#### Telegram Bot Token

1. Open Telegram and search for **@BotFather**.
2. Send `/newbot` and follow the prompts:
   - Choose a display name (e.g., "My News Digest")
   - Choose a username (e.g., "my_news_digest_bot") — must end in `bot`
3. BotFather will give you a token like `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`. Copy it.

#### Telegram Chat ID

You need your personal chat ID so the bot knows where to send messages:

1. Open Telegram and search for **@userinfobot**.
2. Send `/start` to it.
3. It will reply with your user ID — a number like `123456789`. This is your chat ID.

Alternatively, after setting up the bot token:

1. Send any message to your new bot in Telegram.
2. Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
3. Look for `"chat":{"id":123456789}` in the response. That number is your chat ID.

### Step 5: Configure Your Environment File

Copy the example environment file and fill in your values:

```bash
cp .env.example .env
```

Open `.env` in any text editor and replace the placeholder values:

```env
TAVILY_API_KEY=tvly-your-actual-key-here
OPENROUTER_API_KEY=sk-or-v1-your-actual-key-here
TELEGRAM_BOT_TOKEN=1234567890:your-actual-token-here
TELEGRAM_CHAT_ID=your-chat-id-here
```

**Important:** Never share your `.env` file or commit it to git. It is already listed in `.gitignore`.

---

## Usage

### Generate a Full Digest (One-Time)

This generates all sections and sends them to your Telegram chat immediately:

```bash
source .venv/bin/activate
python news_bot.py
```

Or without activating the virtual environment:

```bash
.venv/bin/python news_bot.py
```

### Generate a Morning or Night Digest

```bash
# Morning digest only (Marathi news, Maharashtra, courts)
python news_bot.py --slot morning

# Night digest only (business, legal tech, geopolitics)
python news_bot.py --slot night

# Auto-detect based on current time (morning before noon, night after)
python news_bot.py --slot auto
```

### Run as an Interactive Telegram Bot

This starts a long-polling loop that listens for commands in your Telegram chat:

```bash
python news_bot.py --listen
```

The bot will keep running until you press `Ctrl+C`. While running, you can send commands to it in Telegram (see below).

---

## Telegram Bot Commands

Once the bot is running in interactive mode (`--listen`), send these commands in your Telegram chat:

| Command | Description |
|---------|-------------|
| `/telegramnewsstart` | Show available commands |
| `/help` | Show available commands |
| `/digest` | Generate and send the full digest now |
| `/morningdigest` | Generate only the morning sections |
| `/nightdigest` | Generate only the night sections |
| `/status` | Check bot status and configuration |

---

## Scheduling Automated Digests (macOS)

The repo includes macOS `launchd` plist files for automated scheduling. By default, digests run at **8:00 AM** and **8:00 PM** daily.

### Step 1: Edit the plist Files

You need to update the file paths in both plist files to match your setup.

**For the digest scheduler** (`com.telegramnews.digest.plist`):

Open the file and replace all instances of `/Users/USERNAME/.telegramNews` with the actual path to your project directory. For example, if you cloned to `~/telegram_news_bot`:

```xml
<string>/Users/YOUR_USERNAME/telegram_news_bot/run_news_bot.sh</string>
```

Update these keys:
- `ProgramArguments` — path to `run_news_bot.sh`
- `StandardOutPath` — path to `launchd.out.log`
- `StandardErrorPath` — path to `launchd.err.log`
- `WorkingDirectory` — path to the project directory

**For the interactive bot** (`com.telegramnews.interactive.plist`):

Same process — replace all paths with your project directory.

### Step 2: Load the Launch Agents

Copy the plist files to your LaunchAgents directory and load them:

```bash
# Copy plists
cp com.telegramnews.digest.plist ~/Library/LaunchAgents/
cp com.telegramnews.interactive.plist ~/Library/LaunchAgents/

# Load them
launchctl load ~/Library/LaunchAgents/com.telegramnews.digest.plist
launchctl load ~/Library/LaunchAgents/com.telegramnews.interactive.plist
```

### Step 3: Verify the Schedule

```bash
# Check if the agents are loaded
launchctl list | grep telegramnews

# Check the interactive bot is running
pgrep -f "news_bot.py --listen"
```

To unload (stop) the agents:

```bash
launchctl unload ~/Library/LaunchAgents/com.telegramnews.digest.plist
launchctl unload ~/Library/LaunchAgents/com.telegramnews.interactive.plist
```

To change the schedule times, edit the `StartCalendarInterval` section in `com.telegramnews.digest.plist`. The `Hour` key uses 24-hour format.

---

## Scheduling Automated Digests (Linux with cron)

If you're running on Linux, use cron instead of launchd:

```bash
crontab -e
```

Add these lines (adjust paths to match your setup):

```cron
# Morning digest at 8:00 AM
0 8 * * * /path/to/telegram_news_bot/run_news_bot.sh morning >> /path/to/telegram_news_bot/cron.log 2>&1

# Night digest at 8:00 PM
0 20 * * * /path/to/telegram_news_bot/run_news_bot.sh night >> /path/to/telegram_news_bot/cron.log 2>&1
```

For the interactive bot on Linux, consider using `systemd` or `screen`/`tmux`:

```bash
# Using screen
screen -dmS newsbot /path/to/telegram_news_bot/run_interactive_bot.sh

# Using nohup
nohup /path/to/telegram_news_bot/run_interactive_bot.sh &
```

---

## Configuration Reference

All configuration is done through the `.env` file.

### Required Environment Variables

| Variable | Description |
|----------|-------------|
| `TAVILY_API_KEY` | Your Tavily API key for news search |
| `OPENROUTER_API_KEY` | Your OpenRouter API key for LLM summarization |
| `TELEGRAM_BOT_TOKEN` | Your Telegram bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | Your Telegram chat ID (where messages are sent) |

### Optional Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENROUTER_MODEL` | `openai/gpt-4o-mini` | LLM model to use via OpenRouter. You can use any model available on OpenRouter (e.g., `anthropic/claude-3.5-sonnet`, `google/gemini-pro`). |
| `LOKMAT_NEWS_URL` | `https://www.lokmat.com/maharashtra/` | Lokmat category page URL to scrape |
| `ABP_MARATHI_NEWS_URL` | `https://marathi.abplive.com/news` | ABP Marathi news page URL to scrape |
| `REQUEST_TIMEOUT_SECONDS` | `30` | HTTP request timeout in seconds |
| `NEWS_FRESHNESS_HOURS` | `30` | Only include articles published within this many hours |
| `LINK_FETCH_TIMEOUT_SECONDS` | `8` | Timeout when fetching judgment/order links |
| `POLL_INTERVAL_SECONDS` | `2` | Seconds between Telegram poll retries on error |
| `TELEGRAM_LONG_POLL_TIMEOUT_SECONDS` | `20` | Telegram long-polling timeout |
| `TELEGRAM_MESSAGE_LIMIT` | `3800` | Max characters per Telegram message before splitting |
| `MAX_CANDIDATES_PER_SECTION` | `15` | Max candidate articles fetched per section |
| `ITEMS_PER_SECTION` | `10` | Number of items in each digest section |
| `NEWS_HISTORY_FILE` | `news_history.json` | Path to the deduplication history file |

---

## Customizing News Sections

To add, remove, or modify digest sections, edit the `SECTION_CONFIG` list in `news_bot.py`. Each section has:

```python
{
    "title": "SECTION NAME",          # Displayed as the section header
    "kind": "current_affairs",         # One of: current_affairs, legal, business, legal_tech_india, legal_tech_global, ai_law
    "query": "your search query...",   # Tavily/Google News search query
    "items": 5,                        # Optional — override ITEMS_PER_SECTION for this section
}
```

The `kind` field determines the LLM's summarization style:
- `current_affairs` — Practical relevance for citizens, businesses, lawyers
- `legal` — Court, forum, legal issue, judgment links
- `business` — Investor, regulatory, market, governance implications
- `legal_tech_india` / `legal_tech_global` / `ai_law` — Legal technology and AI focus

To control which sections appear in morning vs. night digests, edit `MORNING_SOURCE_KEYS` and `NIGHT_SOURCE_KEYS` tuples.

---

## Project Structure

```
telegram_news_bot/
├── news_bot.py                        # Main bot — all logic in one file
├── requirements.txt                   # Python dependencies
├── .env.example                       # Template for environment variables
├── .gitignore                         # Git ignore rules
├── LICENSE                            # MIT License
├── run_news_bot.sh                    # Shell wrapper for scheduled digest runs
├── run_interactive_bot.sh             # Shell wrapper for interactive bot
├── telegramnewsstart                  # Quick-start script (macOS launchd)
├── com.telegramnews.digest.plist      # macOS launchd: scheduled digests
├── com.telegramnews.interactive.plist # macOS launchd: interactive bot
└── tests/                             # Automated pytest test suite
```

---

## Troubleshooting

### "Missing required environment variables" error
Make sure your `.env` file exists and contains all four required variables. Run:
```bash
cat .env
```

### Bot doesn't respond to Telegram commands
1. Make sure the bot is running in interactive mode: `python news_bot.py --listen`
2. Verify your `TELEGRAM_CHAT_ID` matches your actual chat ID.
3. Check `interactive_bot.log` for errors.

### "Digest failed" message in Telegram
Check the log files (`news_bot.log` or `interactive_bot.log`) for the full error. Common causes:
- Expired or invalid API keys
- Network connectivity issues
- Rate limiting from Tavily or OpenRouter

### No articles found for a section
- The freshness filter (`NEWS_FRESHNESS_HOURS`) may be too strict. Try increasing it.
- The search query may be too narrow. Check the Tavily dashboard for query performance.
- Google News RSS fallback activates automatically when Tavily returns no fresh results.

### Telegram messages are cut off
The bot automatically splits long messages. If content is still missing, try reducing `ITEMS_PER_SECTION` or increasing `TELEGRAM_MESSAGE_LIMIT` (Telegram's hard limit is 4096 characters).

### launchd agents don't start (macOS)
1. Check that all file paths in the plist files are correct and absolute.
2. Ensure the shell scripts are executable: `chmod +x run_news_bot.sh run_interactive_bot.sh`
3. Check launchd logs: `cat launchd.err.log`
4. Verify the agent is loaded: `launchctl list | grep telegramnews`

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
