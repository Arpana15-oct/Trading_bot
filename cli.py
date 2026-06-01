#!/usr/bin/env python3
"""
Trading Bot CLI — Binance Futures Testnet
==========================================
Entry point for placing orders via the command line.

Usage examples
--------------
  # Market buy
  python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit sell
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

  # Stop-limit buy (bonus)
  python cli.py place --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 \
      --stop-price 95000 --price 94500

  # Check connectivity
  python cli.py ping

  # Show account balances
  python cli.py account
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceClient
from bot.logging_config import setup_logger
from bot.orders import (
    format_order_response,
    place_limit_order,
    place_market_order,
    place_stop_order,
)
from bot.validators import validate_order_params

load_dotenv()
logger = setup_logger("trading_bot.cli")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_client() -> BinanceClient:
    """Build a BinanceClient from environment variables."""
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            "\n❌  API credentials missing!\n"
            "    Set BINANCE_API_KEY and BINANCE_API_SECRET in a .env file or as\n"
            "    environment variables.\n"
        )
        sys.exit(1)

    return BinanceClient(api_key=api_key, api_secret=api_secret)


def print_request_summary(params: dict) -> None:
    """Print a formatted order request summary before submitting."""
    print("\n┌─────────────────────────────────────────┐")
    print("│         ORDER REQUEST SUMMARY            │")
    print("├─────────────────────────────────────────┤")
    print(f"│  Symbol     : {params['symbol']:<27}│")
    print(f"│  Side       : {params['side']:<27}│")
    print(f"│  Type       : {params['order_type']:<27}│")
    print(f"│  Quantity   : {str(params['quantity']):<27}│")
    if "price" in params:
        print(f"│  Price      : {str(params['price']):<27}│")
    if "stop_price" in params:
        print(f"│  Stop Price : {str(params['stop_price']):<27}│")
    print("└─────────────────────────────────────────┘")


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------

def cmd_ping(args, client: BinanceClient) -> None:
    """Check testnet connectivity."""
    print("\n🔌  Checking Binance Futures Testnet connectivity…")
    if client.ping():
        print("✅  Testnet is reachable!\n")
        logger.info("Ping successful")
    else:
        print("❌  Could not reach the testnet. Check your connection.\n")
        logger.error("Ping failed")
        sys.exit(1)


def cmd_account(args, client: BinanceClient) -> None:
    """Display account balances."""
    print("\n📊  Fetching account info…")
    logger.info("Fetching account info")
    try:
        account = client.get_account()
    except Exception as exc:
        print(f"\n❌  Failed to fetch account: {exc}\n")
        logger.error("Account fetch error: %s", exc)
        sys.exit(1)

    assets = [a for a in account.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    if not assets:
        print("  No assets with non-zero balance found.\n")
        return

    print("\n  Asset Balances:")
    print("  ─────────────────────────────────────────")
    for a in assets:
        print(f"  {a['asset']:<10} wallet: {float(a['walletBalance']):.6f}  "
              f"available: {float(a['availableBalance']):.6f}")
    print()


def cmd_place(args, client: BinanceClient) -> None:
    """Validate inputs, print summary, place order, print result."""
    logger.info(
        "Order request received | symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
        args.symbol, args.side, args.type, args.quantity, args.price, args.stop_price,
    )

    # Validate
    try:
        params = validate_order_params(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=str(args.quantity),
            price=str(args.price) if args.price else None,
            stop_price=str(args.stop_price) if args.stop_price else None,
        )
    except ValueError as exc:
        print(f"\n❌  Validation error: {exc}\n")
        logger.warning("Validation failed: %s", exc)
        sys.exit(1)

    print_request_summary(params)
    print("\n  ⏳  Submitting order to Binance Futures Testnet…")

    # Place order
    try:
        if params["order_type"] == "MARKET":
            response = place_market_order(
                client, params["symbol"], params["side"], params["quantity"]
            )
        elif params["order_type"] == "LIMIT":
            response = place_limit_order(
                client, params["symbol"], params["side"], params["quantity"], params["price"]
            )
        elif params["order_type"] in {"STOP", "STOP_MARKET"}:
            response = place_stop_order(
                client,
                params["symbol"],
                params["side"],
                params["quantity"],
                params["stop_price"],
                params.get("price"),
            )
        else:
            print(f"\n❌  Unsupported order type: {params['order_type']}\n")
            sys.exit(1)
    except (ConnectionError, TimeoutError) as exc:
        print(f"\n❌  Network error: {exc}\n")
        logger.error("Network error: %s", exc)
        sys.exit(1)
    except RuntimeError as exc:
        print(f"\n❌  API error: {exc}\n")
        logger.error("API error: %s", exc)
        sys.exit(1)
    except Exception as exc:
        print(f"\n❌  Unexpected error: {exc}\n")
        logger.exception("Unexpected error placing order")
        sys.exit(1)

    print(format_order_response(response))


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet trading bot",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # ping
    subparsers.add_parser("ping", help="Check testnet connectivity")

    # account
    subparsers.add_parser("account", help="Show account balances")

    # place
    place = subparsers.add_parser("place", help="Place a futures order")
    place.add_argument(
        "--symbol", required=True,
        help="Trading pair, e.g. BTCUSDT",
    )
    place.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        help="Order side: BUY or SELL",
    )
    place.add_argument(
        "--type", required=True, choices=["MARKET", "LIMIT", "STOP", "STOP_MARKET"],
        metavar="TYPE",
        help="Order type: MARKET | LIMIT | STOP | STOP_MARKET",
    )
    place.add_argument(
        "--quantity", required=True, type=float,
        help="Order quantity (e.g. 0.001)",
    )
    place.add_argument(
        "--price", type=float, default=None,
        help="Limit/stop-limit price (required for LIMIT and STOP)",
    )
    place.add_argument(
        "--stop-price", type=float, default=None, dest="stop_price",
        help="Stop trigger price (required for STOP and STOP_MARKET)",
    )

    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    client = get_client()

    dispatch = {
        "ping": cmd_ping,
        "account": cmd_account,
        "place": cmd_place,
    }

    handler = dispatch.get(args.command)
    if handler:
        handler(args, client)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
