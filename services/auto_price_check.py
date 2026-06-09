# services/auto_price_check.py
from services.final_get_price import get_price_for_query
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def check_product_price_status(product):
    """
    Analyzes a Django Product instance against Torob+AI market data.
    Returns a dictionary with status and details.
    """

    # 1. Check if feature is enabled globally
    if not getattr(settings, 'ANALYZE_PRICE_ON_VIEW', False):
        return None

    # 2. Get the current actual price (handling discounts if any)
    # We use 'total_price' property from your model if available, else 'price'
    current_price = getattr(product, 'total_price', product.price)

    if not current_price or current_price < 1000:
        return None  # Skip if your product has no valid price

    # 3. Call the Heavy Torob+AI Service
    # Note: This is a synchronous call and will delay page load by 3-8 seconds.
    try:
        market_data = get_price_for_query(
            query=product.name,
            save_logs=True  # Useful for debugging
        )
    except Exception as e:
        logger.error(f"Price Check Failed for {product.name}: {e}")
        return None

    if market_data.get("status") != "OK":
        return None

    # 4. Extract Suggested Price (Fair Market Price)
    suggested_price = market_data.get("ai_suggested_price") or market_data.get("data_median")

    if not suggested_price or suggested_price < 1000:
        return None

    # 5. Logic: Define Thresholds (e.g., 10% difference)
    # You can adjust these percentages
    LOWER_LIMIT = 0.90  # If your price is < 90% of market -> Underpriced
    UPPER_LIMIT = 1.10  # If your price is > 110% of market -> Overpriced

    ratio = current_price / suggested_price

    status = "fair"
    msg = ""
    is_danger = False  # Controls Red color

    if ratio > UPPER_LIMIT:
        status = "overpriced"
        msg = "این محصول قیمت بیش از حد دارد"
        is_danger = False  # Usually Orange/Yellow, but we can style as needed
    elif ratio < LOWER_LIMIT:
        status = "underpriced"
        msg = "این محصول بیش از حد ارزان است"
        is_danger = True  # Red
    else:
        # If price is fair, we usually don't show a popup,
        # but returning 'ok' allows you to decide in template.
        return None

    return {
        "status": status,
        "msg": msg,
        "is_danger": is_danger,
        "your_price": current_price,
        "market_price": suggested_price,
        "diff_pct": int((ratio - 1) * 100),
        "admin_url": f"/admin/product/product/{product.id}/change/"
    }