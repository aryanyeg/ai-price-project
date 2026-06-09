# services/ai_review.py
import openai
from django.conf import settings

def get_product_review_summary(comments_text_list):
    """
    Sends comment texts to OpenAI and returns a summary.
    """
    if not settings.OPENAI_API_KEY:
        return None

    client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)

    # Join comments to create context
    # We limit to the last 15 comments to avoid token limits if there are hundreds
    context_text = "\n".join(comments_text_list[:15])

    prompt = (
        "You are a helpful shopping assistant. "
        "Summarize the following product reviews into a concise, Persian (Farsi) paragraph. "
        "Highlight the main pros and cons mentioned by users. "
        "Do not invent facts, only use the provided text.\n\n"
        f"Reviews:\n{context_text}"
    )
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini", # or gpt-4
            messages=[
                {"role": "system", "content": "You are a helpful assistant analyzing product reviews."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=250,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"OpenAI Error: {e}")
        return None
