"""
Copy MT5 trades to a Telegram channel as trading signals.

Requirements:
    pip install MetaTrader5 requests

Setup:
    1. Create a Telegram bot with @BotFather and get the bot token.
    2. Add the bot to your channel as an administrator (to send messages).
    3. Get your channel ID (e.g. via @userinfobot or the Telegram API).
    4. Fill in the CONFIG section below and run: python mt5_to_telegram.py
"""

import time
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import MetaTrader5 as mt5
import requests

# ----------------------------- CONFIG ---------------------------------
TELEGRAM_BOT_TOKEN = "place-your-bot-tokken" #replace it with your own Bot Tokken
TELEGRAM_CHAT_ID = "@your-channel"  # or numeric chat id like -1001234567890

POLL_INTERVAL_SECONDS = 2      # how often to check MT5 for new trades
MAGIC_NUMBER_FILTER: Optional[int] = None  # set to only watch one EA, or None for all
SYMBOL_FILTER: Optional[str] = None        # e.g. "EURUSD", or None for all symbols

PRICE_DECIMALS = 2             # decimal places for prices in messages

# -----------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("mt5-telegram")

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
TELEGRAM_EDIT_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/editMessageText"


@dataclass
class Trade:
    ticket: int
    symbol: str
    order_type: str  # "BUY" or "SELL"
    volume: float
    price: float
    sl: float
    tp: float
    comment: str


def fmt(price: float) -> str:
    return f"{price:.{PRICE_DECIMALS}f}"


def format_signal(trade: Trade) -> str:
    """Entry signal: no SL/TP — those arrive as reply messages."""
    arrow = "\U0001F7E2" if trade.order_type == "BUY" else "\U0001F534"  # 🟢 / 🔴
    lines = [
        f"{arrow} <b>NEW SIGNAL — {trade.order_type} {trade.symbol}</b>",
        "",
        f"\U0001F4B0 <b>Entry:</b> {fmt(trade.price)}",
    ]
    if trade.comment:
        lines += ["", f"\U0001F4DD <i>{trade.comment}</i>"]
    lines += ["", "\U0001F517 <b>Azad Signals</b>"]
    return "\n".join(lines)


def format_sltp_reply(sl: float, tp: float) -> str:
    lines = [
        "\U0001F4CA <b>SL / TP SET</b>",
        "",
        f"⛔ <b>SL:</b> {fmt(sl)}" if sl else "⛔ <b>SL:</b> Not set",
        f"\U0001F3AF <b>TP:</b> {fmt(tp)}" if tp else "\U0001F3AF <b>TP:</b> Not set",
        "",
        "\U0001F517 <b>Azad Signals</b>",
    ]
    return "\n".join(lines)


def send_to_telegram(text: str, reply_to: Optional[int] = None) -> Optional[int]:
    """Send a message; return its Telegram message_id on success."""
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if reply_to is not None:
        payload["reply_to_message_id"] = reply_to
    try:
        resp = requests.post(TELEGRAM_API, json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()["result"]["message_id"]
    except requests.RequestException as exc:
        log.error("Telegram send failed: %s", exc)
        return None


def edit_telegram_message(message_id: int, text: str) -> bool:
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "message_id": message_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(TELEGRAM_EDIT_API, json=payload, timeout=10)
        resp.raise_for_status()
        return True
    except requests.RequestException as exc:
        log.error("Telegram edit failed: %s", exc)
        return False


def position_to_trade(pos) -> Optional[Trade]:
    """Convert an MT5 position (an open trade) into a Trade."""
    if pos.type not in (mt5.POSITION_TYPE_BUY, mt5.POSITION_TYPE_SELL):
        return None

    order_type = "BUY" if pos.type == mt5.POSITION_TYPE_BUY else "SELL"
    return Trade(
        ticket=pos.ticket,
        symbol=pos.symbol,
        order_type=order_type,
        volume=pos.volume,
        price=pos.price_open,
        sl=pos.sl,
        tp=pos.tp,
        comment=pos.comment or "",
    )


def passes_filters(trade: Trade) -> bool:
    if SYMBOL_FILTER and trade.symbol != SYMBOL_FILTER:
        return False
    return True


def find_close_deal(ticket: int):
    """Find the deal that closed the given position (entry == DEAL_ENTRY_OUT, position_id == ticket).

    Tries a plain history query first, then falls back to scanning a wide date range,
    since broker servers can timestamp manual closes with lag.
    """
    now = datetime.now().timestamp()
    queries = [
        lambda: mt5.history_deals_get(position=ticket),
        lambda: mt5.history_deals_get(now - 7 * 24 * 3600, now + 3600),
    ]
    for query in queries:
        deals = query()
        if deals is None:
            log.warning("mt5.history_deals_get() failed: %s", mt5.last_error())
            continue
        for deal in deals:
            if deal.position_id == ticket and deal.entry == mt5.DEAL_ENTRY_OUT:
                if MAGIC_NUMBER_FILTER is not None and deal.magic != MAGIC_NUMBER_FILTER:
                    continue
                return deal
    return None




def format_close_reply(deal, pos_type: int) -> str:
    profit = deal.profit
    is_win = profit > 0
    is_be = abs(profit) < 1e-8

    if is_be:
        header = "\U0001F7E7 <b>CLOSED — BREAK EVEN</b>"
    elif is_win:
        header = "\u2705 <b>CLOSED — TP HIT</b>" if is_tp_hit(deal) else "\u2705 <b>CLOSED — WIN</b>"
    else:
        header = "❌ <b>CLOSED — SL HIT</b>" if is_sl_hit(deal, pos_type) else "❌ <b>CLOSED — LOSS</b>"

    lines = [
        header,
        f"\U0001F4B0 <b>Exit:</b> {fmt(deal.price)}",
        f"\U0001F4CA <b>Pips:</b> {profit:+.2f}",
    ]
    lines += ["", "\U0001F517 <b>Azad Signals</b>"]
    return "\n".join(lines)


def is_tp_hit(deal) -> bool:
    # TP hit when the deal comment mentions tp (broker-dependent) or profit is positive
    c = (deal.comment or "").lower()
    return "tp" in c or "take profit" in c


def is_sl_hit(deal, pos_type: int) -> bool:
    c = (deal.comment or "").lower()
    return "sl" in c or "stop" in c or "stop out" in c


def report_close(tracked: dict, ticket: int, deal) -> None:
    entry = tracked.get(ticket, {})
    pos_type = entry.get("pos_type", mt5.POSITION_TYPE_BUY)
    reply = format_close_reply(deal, pos_type)
    msg_id = entry.get("message_id")
    send_to_telegram(reply, reply_to=msg_id)
    log.info("Close reported for #%d (profit=%.2f)", ticket, deal.profit)
    tracked.pop(ticket, None)





def poll_once(tracked: dict) -> None:
    positions = mt5.positions_get()
    if positions is None:
        log.warning("mt5.positions_get() failed: %s", mt5.last_error())
        return

    current_tickets = set()
    for pos in positions:
        current_tickets.add(pos.ticket)

        if MAGIC_NUMBER_FILTER is not None and pos.magic != MAGIC_NUMBER_FILTER:
            continue

        trade = position_to_trade(pos)
        if trade is None or not passes_filters(trade):
            continue

        entry = tracked.get(pos.ticket)

        if entry is None:
            # New trade -> send the entry signal (no SL/TP)
            message = format_signal(trade)
            msg_id = send_to_telegram(message)
            if msg_id is not None:
                tracked[pos.ticket] = {
                    "message_id": msg_id,
                    "sl": trade.sl,
                    "tp": trade.tp,
                    "pos_type": pos.type,
                }
                log.info("Sent signal for %s #%d (%s)", trade.symbol, pos.ticket, trade.order_type)
                # If SL/TP were already set at entry, announce them as a reply
                if trade.sl or trade.tp:
                    sltp_id = send_to_telegram(format_sltp_reply(trade.sl, trade.tp), reply_to=msg_id)
                    entry = tracked[pos.ticket]
                    entry["sltp_message_id"] = sltp_id
        else:
            if trade.sl != entry["sl"] or trade.tp != entry["tp"]:
                reply = format_sltp_reply(trade.sl, trade.tp)
                existing_sltp_msg = entry.get("sltp_message_id")
                if existing_sltp_msg is not None:
                    # Edit the previous SL/TP reply (tracked per message, not by timestamp)
                    ok = edit_telegram_message(existing_sltp_msg, reply)
                else:
                    sent = send_to_telegram(reply, reply_to=entry["message_id"])
                    ok = sent is not None
                    if ok:
                        entry["sltp_message_id"] = sent
                if ok:
                    entry["sl"] = trade.sl
                    entry["tp"] = trade.tp
                    log.info("SL/TP reply for %s #%d (SL=%s TP=%s)",
                             trade.symbol, pos.ticket, trade.sl or "-", trade.tp or "-")

    # Detect closed trades -> reply to the original signal
    closed = [t for t in tracked if t not in current_tickets]
    if closed:
        for ticket in closed:
            deal = find_close_deal(ticket)
            if deal is not None:
                report_close(tracked, ticket, deal)
            else:
                log.warning("No closing deal found in history for #%d; dropping tracking.", ticket)
                tracked.pop(ticket, None)


def send_startup_test() -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    text = f"\U0001F680 <b>MT5 → Telegram bridge started</b>\n<i>{now}</i>"
    if send_to_telegram(text) is not None:
        log.info("Startup test message sent to Telegram.")
    else:
        log.error("Could NOT send test message — check bot token / chat id / bot admin rights.")


def main() -> None:
    if not TELEGRAM_BOT_TOKEN or "YOUR_BOT_TOKEN_HERE" in TELEGRAM_BOT_TOKEN or ":" not in TELEGRAM_BOT_TOKEN:
        log.error("Set TELEGRAM_BOT_TOKEN in the CONFIG section first.")
        return

    if not mt5.initialize():
        log.error("MT5 initialize() failed: %s", mt5.last_error())
        return

    log.info("Connected to MT5: %s", mt5.terminal_info().path)

    send_startup_test()

    log.info("Watching for new trades (poll every %ss)...", POLL_INTERVAL_SECONDS)

    tracked: dict = {}
    # Mark all existing positions as seen so only NEW trades trigger signals.
    existing = mt5.positions_get() or ()
    for pos in existing:
        trade = position_to_trade(pos)
        tracked[pos.ticket] = {
            "message_id": None,
            "sl": trade.sl if trade else 0,
            "tp": trade.tp if trade else 0,
            "pos_type": pos.type,
        }
    log.info("Skipping %d existing open trades on startup.", len(tracked))

    try:
        while True:
            poll_once(tracked)
            time.sleep(POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        log.info("Stopped by user.")
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
