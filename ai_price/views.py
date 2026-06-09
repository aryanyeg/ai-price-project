# ai_price/views.py
import json
import logging
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import AnalysisFeedback  # Import the new model

logger = logging.getLogger(__name__)

# Attempt to import the service.
try:
    from services.final_get_price import get_price_for_query, apply_user_policy_ai, log_save
except ImportError:
    logging.error("Could not import from services.final_get_price. Check your file structure.")
    get_price_for_query = None
    apply_user_policy_ai = None
    log_save = None


def input_page(request):
    """Renders the entry page."""
    return render(request, 'ai_price/input_page.html')


def dashboard_result(request):
    """
    Renders the dashboard container.
    """
    return render(request, 'ai_price/dashboard_result.html')


@require_http_methods(["GET", "POST"])
def analyze_product_api(request):
    """
    API Endpoint: Runs the heavy scraping/AI logic.
    """
    if not get_price_for_query:
        return JsonResponse({"status": "ERROR", "reason": "Service module not found"}, status=500)

    query = request.GET.get('query')
    prk = request.GET.get('prk')

    if request.method == 'POST' and not (query or prk):
        try:
            body = json.loads(request.body)
            query = body.get('query')
            prk = body.get('prk')
        except json.JSONDecodeError:
            pass

    if not query and not prk:
        return JsonResponse({"status": "ERROR", "reason": "No query or PRK provided"}, status=400)

    try:
        result = get_price_for_query(query=query, prk=prk, save_logs=True)
        if isinstance(result, tuple) and len(result) == 1:
            result = result[0]
        if not isinstance(result, dict):
            return JsonResponse({"status": "ERROR", "reason": "Invalid service response"}, status=500)

        return JsonResponse(result)

    except Exception as e:
        logger.error(f"Error in analyze_product_api: {str(e)}", exc_info=True)
        return JsonResponse({
            "status": "ERROR",
            "reason": str(e),
            "suggestion": {
                "ai_short_reason": "خطا در پردازش",
                "ai_detailed_explanation": ["متاسفانه خطایی در سرور رخ داده است.", str(e)]
            }
        }, status=500)


@require_http_methods(["POST"])
def revise_product_api(request):
    """
    API Endpoint to revise an already produced 'out' JSON based on a user prompt.
    """
    if not apply_user_policy_ai:
        return JsonResponse({"status": "ERROR", "reason": "Service helper not available"}, status=500)

    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"status": "ERROR", "reason": "Invalid JSON body"}, status=400)

    current_out = body.get("current_out")
    user_prompt = body.get("user_prompt")

    if not isinstance(current_out, dict) or not user_prompt:
        return JsonResponse({"status": "ERROR", "reason": "Missing current_out or user_prompt"}, status=400)

    try:
        if log_save:
            try:
                log_save("revise_request", {"user_prompt": user_prompt, "prk": current_out.get("prk")}, save=True)
            except:
                pass

        revised = apply_user_policy_ai(current_out=current_out, user_prompt=user_prompt, save_logs=True)

        new_out = dict(current_out)
        suggestion = new_out.get("suggestion", {})
        suggestion_update = {
            "ai_raw_price": revised.get("ai_raw_price", suggestion.get("ai_raw_price")),
            "ai_confidence": revised.get("ai_confidence", 0),
            "ai_short_reason": revised.get("ai_short_reason", suggestion.get("ai_short_reason")),
            "ai_detailed_explanation": revised.get("ai_detailed_explanation",
                                                   suggestion.get("ai_detailed_explanation", [])),
            "policy_applied_user_prompt": user_prompt,
        }
        suggestion.update(suggestion_update)
        new_out["suggestion"] = suggestion
        new_out["suggested_price"] = suggestion_update["ai_raw_price"]
        new_out["llm_revision_time_utc"] = __import__('datetime').datetime.utcnow().isoformat() + "Z"

        if log_save:
            try:
                log_save("revise_final_out", new_out, save=True)
            except:
                pass

        return JsonResponse(new_out)

    except Exception as e:
        logger.exception("Error while processing revise_product_api")
        return JsonResponse({"status": "ERROR", "reason": str(e)}, status=500)


@require_http_methods(["POST"])
def submit_feedback_api(request):
    """
    New API: Saves User Score (1-5) and specific AI Data fields.
    Saves as readable UTF-8 JSON string.
    """
    try:
        body = json.loads(request.body)
        score = int(body.get('score', 0))
        full_out = body.get('ai_data', {})
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({"status": "ERROR", "reason": "Invalid Data"}, status=400)

    if score < 1 or score > 5:
        return JsonResponse({"status": "ERROR", "reason": "Score must be 1-5"}, status=400)

    # Extract exactly the fields you asked for
    subset_data = {
        "product_name": full_out.get("chosen_title") or full_out.get("query") or "Unknown",
        "suggested_price": full_out.get("suggested_price"),
        "ai_short_reason": full_out.get("suggestion", {}).get("ai_short_reason"),
        "ai_detailed_explanation": full_out.get("suggestion", {}).get("ai_detailed_explanation")
    }

    # Manually dump to string with ensure_ascii=False to keep Persian characters readable
    # sort_keys=True ensures that the string is always identical for duplicate checking
    ai_data_str = json.dumps(subset_data, ensure_ascii=False, sort_keys=True)

    # Check duplicates using the exact string string
    exists = AnalysisFeedback.objects.filter(ai_data=ai_data_str).exists()

    if exists:
        return JsonResponse({"status": "IGNORED", "message": "Feedback already exists for this result."})

    # Save
    AnalysisFeedback.objects.create(score=score, ai_data=ai_data_str)

    return JsonResponse({"status": "OK", "message": "Feedback saved successfully"})


def redirect_page(request):
    return redirect('input_price_url')