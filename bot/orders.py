from decimal import Decimal

from .client import BinanceClient
from .logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


def _fmt(value) -> str:
    """Format a Decimal for API submission (no trailing zeros)."""
    return format(Decimal(str(value)).normalize(), "f")


def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Decimal,
) -> dict:
    """Place a MARKET order and return the API response."""
    logger.info(
        "Placing MARKET %s order | symbol=%s qty=%s",
        side,
        symbol,
        quantity,
    )
    response = client.place_order(
        symbol=symbol,
        side=side,
        type="MARKET",
        quantity=_fmt(quantity),
    )
    logger.info("MARKET order placed successfully | orderId=%s", response.get("orderId"))
    return response


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    time_in_force: str = "GTC",
) -> dict:
    """Place a LIMIT order and return the API response."""
    logger.info(
        "Placing LIMIT %s order | symbol=%s qty=%s price=%s tif=%s",
        side,
        symbol,
        quantity,
        price,
        time_in_force,
    )
    response = client.place_order(
        symbol=symbol,
        side=side,
        type="LIMIT",
        quantity=_fmt(quantity),
        price=_fmt(price),
        timeInForce=time_in_force,
    )
    logger.info("LIMIT order placed successfully | orderId=%s", response.get("orderId"))
    return response


def place_stop_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    stop_price: Decimal,
    price: Decimal | None = None,
) -> dict:
    """
    Place a STOP_MARKET or STOP (stop-limit) order.
    If price is provided → STOP (stop-limit); otherwise → STOP_MARKET.
    """
    if price is not None:
        order_type = "STOP"
        logger.info(
            "Placing STOP-LIMIT %s order | symbol=%s qty=%s stopPrice=%s price=%s",
            side, symbol, quantity, stop_price, price,
        )
        response = client.place_order(
            symbol=symbol,
            side=side,
            type="STOP",
            quantity=_fmt(quantity),
            stopPrice=_fmt(stop_price),
            price=_fmt(price),
            timeInForce="GTC",
        )
    else:
        order_type = "STOP_MARKET"
        logger.info(
            "Placing STOP_MARKET %s order | symbol=%s qty=%s stopPrice=%s",
            side, symbol, quantity, stop_price,
        )
        response = client.place_order(
            symbol=symbol,
            side=side,
            type="STOP_MARKET",
            quantity=_fmt(quantity),
            stopPrice=_fmt(stop_price),
        )

    logger.info("%s order placed successfully | orderId=%s", order_type, response.get("orderId"))
    return response


def format_order_response(response: dict) -> str:
    """Return a human-readable summary of an order response."""
    lines = [
        "",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "  ✅  ORDER PLACED SUCCESSFULLY",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        f"  Order ID      : {response.get('orderId', 'N/A')}",
        f"  Symbol        : {response.get('symbol', 'N/A')}",
        f"  Side          : {response.get('side', 'N/A')}",
        f"  Type          : {response.get('type', 'N/A')}",
        f"  Status        : {response.get('status', 'N/A')}",
        f"  Quantity      : {response.get('origQty', 'N/A')}",
        f"  Executed Qty  : {response.get('executedQty', 'N/A')}",
    ]

    avg_price = response.get("avgPrice") or response.get("price")
    if avg_price and avg_price != "0":
        lines.append(f"  Avg Price     : {avg_price}")

    stop_price = response.get("stopPrice")
    if stop_price and stop_price != "0":
        lines.append(f"  Stop Price    : {stop_price}")

    lines.append(f"  Time in Force : {response.get('timeInForce', 'N/A')}")
    lines.append(f"  Client Order  : {response.get('clientOrderId', 'N/A')}")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    return "\n".join(lines)
