
"""
Callable Digikala + AI pricing utility.
Rewritten to replace Torob with Digikala API while maintaining exact logic and output format.
"""
from __future__ import annotations

import os
import re
import json
import math
import logging
import requests
import time
from statistics import median
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import numpy as np

# optional speedups / fuzzy match
try:
    from rapidfuzz import fuzz
except Exception:
    fuzz = None

# OpenAI client
try:
    from openai import OpenAI
except Exception:
    OpenAI = None

from django.conf import settings

# Logger
logger = logging.getLogger(__name__)

# 1. SETUP CLIENTS
OPENAI_KEY = getattr(settings, "OPENAI_API_KEY", None) or os.environ.get("OPENAI_API_KEY", "")
_client_openai = None
if OpenAI:
    try:
        _client_openai = OpenAI(api_key=OPENAI_KEY or "")
    except Exception:
        logger.exception("Failed to initialize OpenAI client")

# 2. CONFIG
DEFAULT_TOP_N = 5
CONF_THRESHOLD = 0.60
LOG_DIR = "./logs"
os.makedirs(LOG_DIR, exist_ok=True)


# ==========================================
#          DIGIKALA API CLIENT
# ==========================================
class DigikalaClient:
    """
    Simple wrapper for Digikala APIs to replace Torob functionalities.
    """
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json"
        }

    def search(self, query: str) -> dict:
        """
        Searches Digikala.
        Endpoint: https://api.digikala.com/v1/search/?q=...
        """
        try:
            url = "https://api.digikala.com/v1/search/"
            params = {"q": query}
            resp = requests.get(url, params=params, headers=self.headers, timeout=10)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"Digikala Search Error: {e}")
            return {}

    def details(self, product_id: str) -> dict:
        """
        Gets product details including variants (sellers).
        Endpoint: https://api.digikala.com/v2/product/{id}/
        """
        try:
            url = f"https://api.digikala.com/v2/product/{product_id}/"
            resp = requests.get(url, headers=self.headers, timeout=10)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"Digikala Details Error: {e}")
            return {}

    def price_chart(self, product_id, search_id=None):
        """
        Digikala doesn't provide a public price chart API simple enough to map 1:1
        without authentication in some cases, returning empty to prevent errors.
        """
        return {}


# ==========================================
#              HELPER FUNCTIONS
# ==========================================

def save_json(obj: Any, path: str) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
    except Exception:
        logger.exception("save_json failed")


def log_save(label: str, value: Any, save: bool = True) -> None:
    if not save: return
    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    fname = os.path.join(LOG_DIR, f"{label}_{ts}.json")
    try:
        save_json(value, fname)
    except Exception:
        logger.exception("log_save failed for %s", label)


def normalize_text(s: str) -> str:
    if not s: return ""
    s = str(s).replace("\u200c", " ").replace("ي", "ی").replace("ك", "ک")
    return " ".join(s.split()).lower().strip()


def parse_persian_relative_time(s: str) -> float:
    """Converts Digikala/Persian relative strings or timestamps to days (float)."""
    if not s: return 999.0
    # Digikala sometimes gives text "2 روز پیش" or standard dates
    s = str(s).strip()
    if "دقیقه" in s or "لحظاتی" in s or "اکنون" in s: return 0.0
    if "ساعت" in s:
        return 0.5
    if "روز" in s:
        m = re.search(r"(\d+)", s)
        return float(m.group(1)) if m else 1.0
    return 1.0 # Default fallback implies "recently" if string present


def to_int_price(x) -> int:
    """Strict price converter. Returns 0 if invalid."""
    if x is None: return 0
    s = str(x)
    if any(k in s for k in ["ناموجود", "تماس", "unavailable", "stop"]):
        return 0
    # Replace Persian digits
    trans = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    s = s.translate(trans)
    s = re.sub(r"[^\d]", "", s)
    try:
        val = int(s) if s else 0
        return val if val > 1000 else 0
    except Exception:
        return 0


def compute_score(price, min_p, max_p, recency, trust, unreliable):
    """
    Score 0.0 to 1.0 based on Price(60%), Trust(25%), Recency(15%).
    Lower price -> more preferred.
    """
    try:
        if max_p > min_p:
            price_norm = (price - min_p) / (max_p - min_p)
            s_price = 1.0 - price_norm
        else:
            s_price = 1.0

        s_recency = max(0.0, 1.0 - (recency / 30.0))
        s_trust = max(0.0, min(1.0, trust))
        final = (0.60 * s_price) + (0.25 * s_trust) + (0.15 * s_recency)
        if unreliable:
            final -= 0.5
        return max(0.0, min(1.0, final))
    except Exception:
        return 0.0


# ==========================================
#           CORE LOGIC STEPS
# ==========================================

def step_1_search_candidates(digikala, query: str) -> List[dict]:
    """
    Returns top candidates from Digikala Search.
    Maps Digikala format to a generic candidate format for AI.
    """
    res = digikala.search(query)

    raw_products = []
    if "data" in res and "products" in res["data"]:
        raw_products = res["data"]["products"]

    candidates = []
    for p in raw_products:
        # Digikala search result mapping
        price_val = 0
        try:
            # Fallback if specific variant price not found in search list
            if "default_variant" in p and "price" in p["default_variant"]:
                 price_val = p["default_variant"]["price"].get("selling_price", 0)
        except:
            pass

        candidates.append({
            "id": p.get("id"),
            "title": p.get("title_fa", ""),
            "name1": p.get("title_en", ""), # Mapping to keep var names similar to old code
            "price": price_val,
            "image": p.get("images", {}).get("main", {}).get("url", []) if p.get("images") else ""
        })

    return candidates[:10] if candidates else []


def step_2_ai_select_product(client, query: str, candidates: List[dict]):
    """
    Uses AI to pick the BEST matching product.
    Returns (choice_index_or_None, confidence_float, reason_str)
    """
    simple_list = []
    for i, c in enumerate(candidates):
        simple_list.append({
            "id": i,
            "title": c.get("title") or c.get("name1") or "",
            "price": c.get("price", 0)
        })

    if not _client_openai:
        # fallback: fuzzy match
        if fuzz:
            scores = []
            for i, c in enumerate(simple_list):
                scores.append((i, fuzz.partial_ratio(query, c.get("title") or "")))
            if scores:
                best = max(scores, key=lambda x: x[1])
                conf = min(0.95, best[1] / 100.0)
                return best[0], conf, "fallback-fuzzy"
        return (0 if simple_list else None), 0.0, "no-llm"

    # Call LLM
    try:
        raw_prompt = f"""
You are a product matcher. Match User Query to a Candidate.
Query: "{query}"
Candidates: {json.dumps(simple_list, ensure_ascii=False)}

Return JSON:
{{
    "choice_id": <int index or null>,
    "confidence": <float 0.0 to 1.0>,
    "reason": "<short string reason>"
}}
"""
        resp = _client_openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": raw_prompt}],
            temperature=0.0,
            max_tokens=150
        )
        content = resp.choices[0].message.content.strip()
        if "```" in content:
            content = re.sub(r"```json|```", "", content).strip()
        data = json.loads(content)
        cid = data.get("choice_id")
        conf = float(data.get("confidence", 0.0) or 0.0)
        reason = data.get("reason") or ""
        return cid, conf, reason
    except Exception as e:
        logger.exception("step_2_ai_select_product LLM failed")
        return None, 0.0, f"LLM error: {str(e)}"


def step_3_extract_sellers(details: dict) -> List[dict]:
    """
    Extract sellers from Digikala details.
    Digikala structures sellers as 'variants'.
    We extract 'default_variant', 'second_default_variant', and any other variants if exposed.
    """
    if not isinstance(details, dict) or "data" not in details or "product" not in details["data"]:
        return []

    product_data = details["data"]["product"]

    # Collect all variant objects
    raw_variants = []

    # Check default_variant
    if product_data.get("default_variant"):
        raw_variants.append(product_data["default_variant"])

    # Check second_default_variant
    if product_data.get("second_default_variant"):
        raw_variants.append(product_data["second_default_variant"])

    # Check if there is a 'variants' list (sometimes present in full API)
    if "variants" in product_data and isinstance(product_data["variants"], list):
        raw_variants.extend(product_data["variants"])

    valid_offers = []
    seen = set()

    for item in raw_variants:
        if not isinstance(item, dict):
            continue

        # Extract Price
        price_info = item.get("price", {})
        price = to_int_price(price_info.get("selling_price"))

        # Check stock status
        if price <= 1000:
            continue # likely out of stock or invalid

        # Extract Seller
        seller_info = item.get("seller", {})
        seller_name = seller_info.get("title", "Digikala Seller").strip()

        # Deduplicate
        key = (seller_name, price)
        if key in seen:
            continue
        seen.add(key)

        # Extract Trust (Digikala score is usually 0-100, normalize to 0-5)
        raw_rating = seller_info.get("rating", {}).get("total_rate", 0)
        shop_score_5 = float(raw_rating) / 20.0 if raw_rating else 3.0 # default middle ground if no score

        # Shipment/Recency
        # Digikala usually shows shipment lead time. We use that as a proxy for "recency/convenience"
        lead_time = item.get("lead_time", 0)

        meta = {
            "page_url": product_data.get("url", {}).get("uri"),
            "shop_score": round(shop_score_5, 1),
            "shop_votes": seller_info.get("rating", {}).get("total_count", 0),
            "last_change": f"{lead_time} days lead", # Just descriptive
            "is_unreliable": False,
            "digiplus": bool(item.get("digiplus", {}).get("services"))
        }

        valid_offers.append({
            "seller": seller_name,
            "price": price,
            "meta": meta
        })

    return valid_offers


def step_4_rank_sellers(offers: List[dict]):
    """Ranks cleaned offers and returns (ranked_list, median_p, min_p, max_p, lowest_obj, highest_obj)."""
    if not offers:
        return [], 0, 0, 0, None, None

    prices = [o['price'] for o in offers]
    min_p = min(prices)
    max_p = max(prices)
    median_p = int(median(prices)) if prices else 0

    ranked = []
    for o in offers:
        # Trust score 0-5 from meta
        score_val = o['meta'].get('shop_score')
        trust = 0.5
        if score_val:
            try:
                trust = float(score_val) / 5.0
            except Exception:
                pass

        # Parse relative time (used for logic, though Digikala gives lead time)
        # We assume data is "fresh" since it's live API, so recency is good (0 days ago)
        days = 0.0

        final_score = compute_score(o['price'], min_p, max_p, days, trust, o['meta'].get('is_unreliable'))

        ranked.append({
            "seller": o['seller'],
            "price": o['price'],
            "recommend_score": round(final_score, 4),
            "trust_score": round(trust, 2),
            "recency_days": round(days, 1),
            "meta": o['meta']
        })

    ranked.sort(key=lambda x: x['recommend_score'], reverse=True)
    sorted_by_price = sorted(ranked, key=lambda x: x['price'])
    low_obj = sorted_by_price[0] if sorted_by_price else None
    high_obj = sorted_by_price[-1] if sorted_by_price else None
    return ranked, median_p, min_p, max_p, low_obj, high_obj


def step_5_ai_market_analysis(client, query: str, median_p: int, lowest, highest, top_sellers: List[dict]):
    """Economic analysis by AI to propose a fair market price and reason."""
    if not client:
        return {
            "ai_raw_price": median_p,
            "ai_confidence": 0.5,
            "ai_short_reason": "Fallback: استفاده از قیمت میانه",
            "ai_detailed_explanation": ["خروجی پیش‌فرض بدون تحلیل LLM"],
            "ai_computation": {"base": median_p, "adjustments": [], "final": median_p}
        }

    sellers_snippet = []
    for s in (top_sellers or [])[:10]:
        sellers_snippet.append({
            "seller": s.get("seller") or s.get("market") or "",
            "price": int(s.get("price") or 0),
            "trust_score": float(s.get("trust_score") or 0.0)
        })

    prompt = f"""
    شما یک تحلیل‌گر ارشد بازار ایران (دیجی‌کالا) هستید. ورودی زیر را بررسی کنید و یک «قیمت منصفانه بازار» پیشنهاد دهید.
    ورودی‌ها (تومان):
    - product: "{query}"
    - lowest: {int(lowest) if isinstance(lowest, (int, float)) else lowest}
    - highest: {int(highest) if isinstance(highest, (int, float)) else highest}
    - median: {int(median_p)}
    - top_sellers: {json.dumps(sellers_snippet, ensure_ascii=False)}

    **قانون خروجی:** فقط و فقط JSON.
    فرمت خروجی:
    {{
      "ai_raw_price": <int>,
      "ai_confidence": <float 0.0-1.0>,
      "ai_short_reason": "<یک جمله فارسی>",
      "ai_detailed_explanation": ["<فارسی>", "..."],
      "ai_computation": {{
         "base": <int>,
         "adjustments": [{{"reason":"...","pct":<float>,"amount":<int>}}],
         "final": <int>,
         "suggested_range": [<int>,<int>]
      }}
    }}
    """

    try:
        log_save("step5_prompt", {"prompt": prompt[:6000]}, save=True)
    except Exception:
        pass

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.15,
            max_tokens=700
        )
        raw_content = resp.choices[0].message.content.strip()
        if "```" in raw_content:
            raw_content = re.sub(r"```json|```", "", raw_content).strip()

        data = json.loads(raw_content)

        price = int(data.get("ai_raw_price") or median_p or 0)
        if price <= 0: price = median_p

        confidence = float(data.get("ai_confidence") or 0.0)
        confidence = max(0.0, min(1.0, confidence))

        comp = data.get("ai_computation") or {}
        comp_base = int(comp.get("base") or median_p)
        comp_final = int(comp.get("final") or price)
        suggested_range = comp.get("suggested_range") or [price, price]

        return {
            "ai_raw_price": price,
            "ai_confidence": confidence,
            "ai_short_reason": data.get("ai_short_reason") or "",
            "ai_detailed_explanation": data.get("ai_detailed_explanation") or [],
            "ai_computation": {
                "base": comp_base,
                "final": comp_final,
                "suggested_range": [int(suggested_range[0]), int(suggested_range[1])],
                "adjustments": comp.get("adjustments") or []
            }
        }

    except Exception as e:
        logger.exception("step_5_ai_market_analysis LLM failed")
        return {
            "ai_raw_price": median_p,
            "ai_confidence": 0.35,
            "ai_short_reason": "خطا در تحلیل هوش مصنوعی — استفاده از میانه",
            "ai_detailed_explanation": [str(e)],
            "ai_computation": {"base": median_p, "adjustments": [], "final": median_p}
        }


# ==========================================
#           MAIN ENTRY POINT
# ==========================================

def get_price_for_query(query: str, prk: Optional[str] = None, save_logs: bool = True, **kwargs) -> Dict[str, Any]:

    # Use Digikala Client instead of Torob
    digikala = DigikalaClient()
    client = _client_openai

    # --- PHASE 1: SEARCH ---
    chosen = {}
    choice_idx = None
    conf = 0.0
    reason = ""

    # Note: Digikala uses 'id' instead of 'prk', but we keep variable name 'prk' for compatibility
    if not prk:
        candidates = step_1_search_candidates(digikala, query)
        log_save("1_candidates", candidates, save=save_logs)
        if not candidates:
            return {"status": "NOT_FOUND", "reason": "No products found", "query": query}

        choice_idx, conf, reason = step_2_ai_select_product(client, query, candidates)
        log_save("2_ai_selection", {"idx": choice_idx, "conf": conf, "reason": reason}, save=save_logs)

        if choice_idx is None or (isinstance(conf, (int, float)) and conf < CONF_THRESHOLD):
            return {"status": "NOT_FOUND", "reason": f"AI confidence low ({conf})", "query": query}

        try:
            chosen = candidates[int(choice_idx)]
        except Exception:
            chosen = candidates[0] if candidates else {}

        prk = str(chosen.get("id")) # Digikala Product ID
    else:
        chosen = {"title": "Direct ID", "name1": "Direct"}
        choice_idx, conf, reason = 0, 1.0, "Direct ID"

    # --- PHASE 2: DETAILS ---
    try:
        details = digikala.details(product_id=prk)
    except Exception as e:
        logger.exception("digikala.details failed")
        return {"status": "ERROR", "reason": f"Digikala Details Failed: {e}"}

    all_offers = step_3_extract_sellers(details)
    log_save("3_clean_offers", all_offers[:50], save=save_logs)

    if not all_offers:
        return {
            "status": "OK",
            "query": query,
            "chosen_title": chosen.get("title"),
            "offers_analyzed_count": 0,
            "ai_suggested_price": 0,
            "suggestion": {"ai_short_reason": "هیچ فروشنده فعالی با قیمت معتبر یافت نشد."}
        }

    # --- PHASE 3: RANKING ---
    ranked, median_p, min_p, max_p, low_obj, high_obj = step_4_rank_sellers(all_offers)
    top_n = ranked[:DEFAULT_TOP_N]

    lowest_out = {"market": low_obj['seller'], "price": low_obj['price'], "meta": low_obj['meta']} if low_obj else {}
    highest_out = {"market": high_obj['seller'], "price": high_obj['price'], "meta": high_obj['meta']} if high_obj else {}

    # --- PHASE 4: AI ANALYSIS ---
    ai_res = step_5_ai_market_analysis(client, query, median_p, min_p, max_p, top_n)
    final_price = int(ai_res.get("ai_raw_price") or median_p or 0)

    # --- PHASE 5: CHART (Digikala doesn't provide simple chart data in this flow, passing empty) ---
    chart_summary = {}

    # --- OUTPUT ---
    out = {
        "status": "OK",
        "last_checked_utc": datetime.now(timezone.utc).isoformat(),
        "query": query,
        "chosen_title": chosen.get("title") or chosen.get("name1"),
        "chosen_index": int(choice_idx) if choice_idx is not None else None,
        "llm_choice_confidence": round(conf, 3) if isinstance(conf, (int, float)) else 0.0,
        "llm_choice_reason": reason,
        "prk": prk, # Holds Digikala Product ID now
        "search_id": None, # Not applicable for Digikala details

        "offers_analyzed_count": len(all_offers),
        "recommended_sellers": [
            {
                "rank": i + 1,
                "market": s["seller"],
                "price": s["price"],
                "delta_from_median": round(((s["price"] - median_p) / median_p) if median_p else 0, 4),
                "recommend_score": s["recommend_score"],
                "trust_score": s["trust_score"],
                "recency_days": s["recency_days"],
                "meta": s["meta"]
            } for i, s in enumerate(top_n)
        ],
        "lowest": lowest_out,
        "highest": highest_out,
        "data_median": median_p,
        "suggested_price": final_price,

        "suggestion": {
            "ai_raw_price": final_price,
            "ai_confidence": ai_res.get("ai_confidence", 0),
            "ai_short_reason": ai_res.get("ai_short_reason"),
            "ai_detailed_explanation": ai_res.get("ai_detailed_explanation"),
            "applied_limit_pct": 0.15,
        },
        "price_chart_summary": chart_summary,
    }

    log_save("final_out", out, save=save_logs)
    return out


# ==========================================
#     APPLY USER POLICY (Unchanged)
# ==========================================

def apply_user_policy_ai(current_out: dict, user_prompt: str, save_logs: bool = True) -> dict:
    """
    Given current_out and a user instruction, produce a revised suggestion.
    Kept exactly as original Torob version since logic is platform-agnostic.
    """
    median_p = int(current_out.get("data_median") or 0)
    highest_price = int(current_out.get("highest", {}).get("price") or 0)
    sellers = current_out.get("recommended_sellers") or []

    try:
        sellers_snippet = []
        for s in sellers[:10]:
            sellers_snippet.append({
                "market": s.get("market") or s.get("seller") or "",
                "price": int(s.get("price") or 0),
                "trust_score": float(s.get("trust_score") or 0.0),
                "recency_days": float(s.get("recency_days") or 999.0)
            })
    except Exception:
        sellers_snippet = []

    prompt = f"""
شما یک تحلیل‌گر و مشاور قیمت‌گذاری با تجربه در بازار ایران هستید.
اطلاعات فعلی محصول (CURRENT_OUT) و فهرست فروشندگان به شما داده شده است. کاربر یک دستورالعمل یا «سیاست» (USER_PROMPT) داده است و می‌خواهد قیمت پیشنهادی به‌صورت هوشمندانه بازتنظیم شود.

CURRENT_OUT:
{json.dumps(current_out, ensure_ascii=False)}

TOP_SELLERS (نمونه برای تحلیل):
{json.dumps(sellers_snippet, ensure_ascii=False)}

USER_PROMPT:
\"{user_prompt}\"

ملاک‌ها و انتظارات شما:
- با دقت عددی و منطقی عمل کن؛ ابتدا «پایه» (base) را مشخص کن (معمولاً میانه یا میانگین حسابی/وزنی).
- سپس هر تغییر مورد خواسته کاربر را به صورت بند-به-بند اعمال کن (مثلاً اضافه کردن 20٪ برای هزینه‌های ثابت، یا کاهش 5٪ برای رقابت).
- اگر کاربر خواستار افزایش/کاهش نامعقول است، قیمت را معقولانه کَپ کن و دلیل آن را توضیح بده.
- محاسبات عددی را دقیق انجام بده و مبلغ هر اصلاح را هم محاسبه کن.
- در انتها خروجی JSON-محور و دقیق بده (فقط JSON — هیچ متن دیگری).

خروجی JSON باید حتما این کلیدها را داشته باشد:
{{
  "ai_raw_price": <int>,
  "ai_confidence": <float 0.0-1.0>,
  "ai_short_reason": "<یک جمله فارسی>",
  "ai_detailed_explanation": ["<فارسی>", "..."],
  "ai_computation": {{
     "base": <int>,
     "adjustments": [{{"reason":"...","pct":<float>,"amount":<int>}}, ...],
     "final": <int>,
     "suggested_range": [<int>,<int>]
  }}
}}
"""

    if not _client_openai:
        # Simple fallback for no-llm
        try:
            m = re.search(r"(-?\d{1,3})\s*(%|٪)", user_prompt)
            if m:
                pct = int(m.group(1))
                new_price = int(median_p * (1 + pct / 100.0))
                return {
                    "ai_raw_price": new_price,
                    "ai_confidence": 0.6,
                    "ai_short_reason": f"Fallback: اعمال افزایش {pct}٪ نسبت به میانه",
                    "ai_detailed_explanation": [f"درخواست کاربر: {pct}% افزایش"],
                    "ai_computation": {"base": median_p, "adjustments": [], "final": new_price, "suggested_range": [new_price, new_price]}
                }
        except Exception:
            pass
        return {
            "ai_raw_price": median_p,
            "ai_confidence": 0.35,
            "ai_short_reason": "Fallback",
            "ai_detailed_explanation": ["بدون دسترسی به LLM"],
            "ai_computation": {"base": median_p, "adjustments": [], "final": median_p}
        }

    try:
        resp = _client_openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.15,
            max_tokens=700
        )
        raw = resp.choices[0].message.content.strip()
        if "```" in raw:
            raw = re.sub(r"```json|```", "", raw).strip()

        data = json.loads(raw)
        price = int(data.get("ai_raw_price") or median_p or 0)

        # Sanity cap
        try:
            high = max(highest_price, median_p, 1)
            if price > high * 3:
                price = int(high * 3)
                data["ai_raw_price"] = price
        except: pass

        return data

    except Exception as e:
        logger.exception("apply_user_policy_ai LLM failed")
        return {
            "ai_raw_price": median_p,
            "ai_confidence": 0.35,
            "ai_short_reason": "خطا",
            "ai_detailed_explanation": [str(e)],
            "ai_computation": {"base": median_p, "final": median_p}
        }