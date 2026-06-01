# Binance Futures Testnet Trading Bot

A clean, structured Python CLI application for placing orders on the Binance Futures Testnet (USDT-M).

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (signing, HTTP)
│   ├── orders.py          # Order placement logic (market, limit, stop)
│   ├── validators.py      # Input validation
│   └── logging_config.py  # Structured logging to file + console
├── cli.py                 # CLI entry point (argparse)
├── logs/                  # Auto-created; log files written here
├── .env.example           # Template for API credentials
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Create a Binance Futures Testnet Account

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Click **"Log In with GitHub"** to create/link your account
3. Navigate to **API Key** tab → click **"Generate HMAC_SHA256 Key"**
4. Copy your **API Key** and **Secret Key**

### 2. Clone & Install

```bash
git clone https://github.com/YOUR_USERNAME/trading-bot.git
cd trading-bot

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
# Edit .env and paste your testnet API Key and Secret
```

`.env` file:
```
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
```

---

## Running the Bot

### Check Connectivity

```bash
python cli.py ping
```

### View Account Balances

```bash
python cli.py account
```

### Place a MARKET Order

```bash
# Buy 0.001 BTC at market price
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Sell 0.001 BTC at market price
python cli.py place --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### Place a LIMIT Order

```bash
# Sell 0.001 BTC with a limit price of $69,500
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 69500

# Buy 0.002 ETH with a limit price of $3,200
python cli.py place --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.002 --price 3200
```

### Place a STOP-LIMIT Order (Bonus)

```bash
# Stop-limit buy: triggers at $66,500, executes at $66,000
python cli.py place --symbol BTCUSDT --side BUY --type STOP \
    --quantity 0.001 --stop-price 66500 --price 66000
```

### Place a STOP_MARKET Order (Bonus)

```bash
# Stop-market sell: triggers and fills at market when price hits $65,000
python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET \
    --quantity 0.001 --stop-price 65000
```

---

## Example Output

```
┌─────────────────────────────────────────┐
│         ORDER REQUEST SUMMARY            │
├─────────────────────────────────────────┤
│  Symbol     : BTCUSDT                   │
│  Side       : BUY                       │
│  Type       : MARKET                    │
│  Quantity   : 0.001                     │
└─────────────────────────────────────────┘

  ⏳  Submitting order to Binance Futures Testnet…

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅  ORDER PLACED SUCCESSFULLY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Order ID      : 3847291
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Quantity      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 67243.50
  Time in Force : GTC
  Client Order  : x-testnet-abc123
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log`.

- **Console**: INFO level and above (order placement, errors)
- **File**: DEBUG level and above (full API request/response details)

Log entries include:
- All API request parameters (excluding the signature)
- Full API response bodies (truncated at 500 chars)
- Validation failures and errors

---

## Assumptions

1. **Testnet only** — all API calls go to `https://testnet.binancefuture.com`. Never used with mainnet credentials.
2. **Quantity precision** — the bot sends your exact input. If Binance rejects it for precision issues, reduce decimal places (e.g. use `0.001` not `0.0012345`).
3. **LIMIT orders** use `timeInForce=GTC` (Good Till Cancelled) by default.
4. **Credentials** are loaded from a `.env` file or environment variables — never hard-coded.
5. **Python 3.10+** is required (uses `str | None` union type hints).

---

## Requirements

```
requests>=2.31.0
python-dotenv>=1.0.0
```

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing API credentials | Prints clear message, exits with code 1 |
| Invalid symbol/side/type | Validation error with explanation before any API call |
| Missing price for LIMIT | Caught at validation step |
| API error (e.g. -1121) | Prints Binance error code + message |
| Network / timeout | Prints friendly message, logs full exception |
| Unexpected exceptions | Logged with full traceback; clean error shown to user |
