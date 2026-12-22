# MT5 to Telegram Signal Copier

**Copy your MetaTrader 5 trades to a Telegram channel — automatically, in real time.**

Version 1.0 | Created by **Mohammad Hamayoun Azad**

---

## What It Does

Every time you open a trade in MT5, this script instantly posts a clean, formatted signal to your Telegram channel. When you set or change your Stop Loss / Take Profit, the update is sent as a reply so your subscribers get notified. When the trade closes (TP hit, SL hit, or manual close), a result message is posted under the original signal.

No cloud servers. No subscriptions. No third-party services. Just your PC, your MT5 terminal, and your Telegram channel.

## Features

- **Real-time trade signals** — BUY / SELL alerts with entry price the moment a trade opens
- **SL / TP notifications** — sent as separate reply messages so Telegram pushes a notification to subscribers
- **Live SL / TP updates** — edit your SL or TP and the reply message updates in place
- **Close result reports** — TP hit, SL hit, Win, Loss, or Break Even — posted as a reply under the original signal with exit price and pips
- **Clean, readable format** — no clutter, no volume, just what matters
- **Filter by symbol or magic number** — watch all trades or just one EA / one instrument
- **Startup test message** — confirms your bot and channel are wired up correctly
- **Lightweight** — a single Python file, runs in the background, minimal CPU usage

## Example Messages

**New Signal**
> 🟢 **NEW SIGNAL — BUY EURUSD**
>
> 💰 **Entry:** 1.09
>
> 🔗 **Azad Signals**

**SL / TP Set (reply)**
> 📊 **SL / TP SET**
>
> ⛔ **SL:** 1.08
>
> 🎯 **TP:** 1.10
>
> 🔗 **Azad Signals**

**Trade Closed (reply)**
> ✅ **CLOSED — TP HIT**
>
> 💰 **Exit:** 1.10
>
> 📊 **Pips:** +45.20
>
> 🔗 **Azad Signals**

## Requirements

- **Windows** (MT5 Python API is Windows-only)
- **MetaTrader 5** terminal installed and logged into your trading account
- **Python 3.8+**
- A **Telegram bot** (free, created via @BotFather)
- A **Telegram channel** where the bot is added as an administrator

## Installation

### 1. Clone or download this repository

```bash
git clone https://github.com/yourusername/mt5-to-telegram-signals.git
cd mt5-to-telegram-signals
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

This installs two libraries:

| Library | Purpose |
|---|---|
| `MetaTrader5` | Connects to your running MT5 terminal to read trades |
| `requests` | Sends messages to the Telegram Bot API |

> **Note:** The `MetaTrader5` package only works on Windows. Make sure your Python version matches your MT5 terminal bitness (both 64-bit is standard).

### 3. Create your Telegram bot

1. Open Telegram and search for **@BotFather**
2. Send `/newbot`, choose a name and username
3. Copy the **bot token** (looks like `123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ`)

### 4. Add the bot to your channel

1. Open your Telegram channel → **Administrators** → **Add Administrator**
2. Search for your bot's username and add it
3. Grant it permission to **Post Messages**

### 5. Get your channel ID

- If your channel has a public username (e.g. `@MySignals`), just use that
- If it's private, use the numeric ID (e.g. `-1001234567890`) — you can get it via [@userinfobot](https://t.me/userinfobot) or by forwarding a channel message to [@JsonDumpBot](https://t.me/JsonDumpBot)

### 6. Configure the script

Open `mt5_to_telegram.py` and edit the CONFIG section:

```python
TELEGRAM_BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
TELEGRAM_CHAT_ID = "@your_channel"   # or -1001234567890

POLL_INTERVAL_SECONDS = 2            # how often to check MT5 for new trades
MAGIC_NUMBER_FILTER = None           # set to an EA's magic number, or None for all
SYMBOL_FILTER = None                 # e.g. "EURUSD", or None for all symbols
PRICE_DECIMALS = 2                   # decimal places for prices in messages
```

### 7. Run it

Make sure MetaTrader 5 is **open and logged in**, then:

```bash
python mt5_to_telegram.py
```

You should see a startup message in your channel within a few seconds. After that, every new trade you open will be posted automatically.

To stop the script, press `Ctrl + C` in the terminal.

## Configuration Reference

| Setting | Default | Description |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | — | Your bot token from @BotFather (required) |
| `TELEGRAM_CHAT_ID` | — | Channel username (`@name`) or numeric ID (required) |
| `POLL_INTERVAL_SECONDS` | `2` | How often to check MT5 for new trades (seconds) |
| `MAGIC_NUMBER_FILTER` | `None` | Only watch trades from one EA (by magic number) |
| `SYMBOL_FILTER` | `None` | Only watch one instrument (e.g. `"EURUSD"`) |
| `PRICE_DECIMALS` | `2` | Decimal places shown for prices in messages |

## How It Works

1. The script connects to your running MT5 terminal using the official `MetaTrader5` Python API
2. Every 2 seconds it checks for new open positions
3. When a new trade appears, it sends a formatted signal to your Telegram channel
4. It tracks each trade's SL / TP — when they change, it sends or edits a reply message
5. When a trade disappears from the open positions list, it looks up the closing deal in MT5 history and posts the result (TP hit / SL hit / Win / Loss / Break Even) as a reply

All messages are sent using the Telegram Bot API directly — no extra libraries or webhooks needed.

## Troubleshooting

| Problem | Solution |
|---|---|
| No startup message in channel | Make sure the bot is added as **admin** with **Post Messages** permission |
| `Telegram send failed` in log | Check your bot token and channel ID — one of them is wrong |
| Trade opens but no signal | Make sure MT5 is open and logged in; check the terminal log for errors |
| Close message not showing | The script looks up the closing deal in MT5 history — give it a few seconds; check the log for `No closing deal found` |
| `MT5 initialize() failed` | Open the MetaTrader 5 terminal first, then run the script |
| Script crashes on Python import | Run `pip install -r requirements.txt` and make sure you're on Windows |

## FAQ

**Does this work with any broker?**
Yes — it reads directly from your MT5 terminal, so it works with any broker that supports MetaTrader 5.

**Can I use this with an Expert Advisor (EA)?**
Yes. Set `MAGIC_NUMBER_FILTER` to your EA's magic number to only forward its trades.

**Will it send signals for trades I already have open?**
No. On startup it skips all existing open positions — only new trades trigger signals.

**Does it work with a VPS?**
Yes, as long as MT5 is running and logged in on that VPS.

**Is my data safe?**
The script runs entirely on your machine and only talks to the Telegram Bot API. Nothing is sent anywhere else.

---

**Version 1.0** — Created by **Mohammad Hamayoun Azad**

If this project helps you, consider giving it a ⭐ on GitHub.
