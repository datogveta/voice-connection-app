"""
Voice Connection App — Voice Commander Engine
Port of Alibabu's lib/voice-commander.ts intent routing logic.
Supports English + Georgian (ქართული) pattern matching with provider resolution.
"""
import re
from typing import Optional, Tuple
from .models import IntentCategory, ServiceProvider, ParsedIntent


# --- Pattern Registry ---
# Each tuple: (compiled_regex, intent_category, default_provider)

ENGLISH_PATTERNS: list[Tuple[re.Pattern, IntentCategory, Optional[ServiceProvider]]] = [
    (re.compile(r"\b(order|deliver|bring me|get me)\b.*\b(food|sushi|pizza|burger|chicken|pasta|salad)\b", re.I), IntentCategory.FOOD_ORDER, ServiceProvider.WOLT),
    (re.compile(r"\b(order|deliver)\b.*\b(coffee|latte|espresso|cappuccino)\b", re.I), IntentCategory.FOOD_ORDER, ServiceProvider.WOLT),
    (re.compile(r"\b(order|get)\b.*\b(medicine|aspirin|paracetamol|pharmacy|pills)\b", re.I), IntentCategory.PHARMACY, ServiceProvider.GLOVO),
    (re.compile(r"\b(taxi|cab|ride|pick me up|book.*bolt|book.*yandex)\b", re.I), IntentCategory.TAXI, ServiceProvider.BOLT),
    (re.compile(r"\b(where|track|status|delivery).*\b(order|package|food|parcel)\b", re.I), IntentCategory.STATUS, ServiceProvider.ALIBABU),
    (re.compile(r"\b(fix|repair|plumber|electrician|handyman|install)\b", re.I), IntentCategory.HANDYMAN, ServiceProvider.MISTER_MASTER),
    (re.compile(r"\b(escrow|lock.*funds|smart.*pay|safe.*pay|secure.*payment)\b", re.I), IntentCategory.ESCROW, ServiceProvider.ESCROW),
    (re.compile(r"\b(balance|wallet|check.*funds|my.*money)\b", re.I), IntentCategory.WALLET, ServiceProvider.ALIBABU),
    (re.compile(r"\b(gift|flowers|send.*present|birthday.*gift)\b", re.I), IntentCategory.GIFT, ServiceProvider.ALIBABU),
    (re.compile(r"\b(recommend|suggest|best|top)\b.*\b(restaurant|bar|wine|hotel|cafe)\b", re.I), IntentCategory.RECOMMENDATION, ServiceProvider.ALIBABU),
    (re.compile(r"\b(buy|shop|purchase)\b", re.I), IntentCategory.SHOPPING, ServiceProvider.ALIBABU),
    (re.compile(r"\b(pudo|pick.?up|drop.?off|locker)\b.*\b(check.?in|arrive|scan)\b", re.I), IntentCategory.PUDO_CHECKIN, ServiceProvider.ALIBABU),
    (re.compile(r"\b(pudo|pick.?up|drop.?off|locker)\b.*\b(check.?out|release|collect)\b", re.I), IntentCategory.PUDO_CHECKOUT, ServiceProvider.ALIBABU),
    (re.compile(r"\b(save|log|document|note|record|file)\b", re.I), IntentCategory.DOCUMENT, ServiceProvider.ALIBABU),
]

GEORGIAN_PATTERNS: list[Tuple[re.Pattern, IntentCategory, Optional[ServiceProvider]]] = [
    (re.compile(r"მომიტანე|მინდა.*ჭამა|მშია|დამიკვეთე", re.I), IntentCategory.FOOD_ORDER, ServiceProvider.WOLT),
    (re.compile(r"ტაქსი|წამიყვანე|მანქანა", re.I), IntentCategory.TAXI, ServiceProvider.BOLT),
    (re.compile(r"საჩუქარი|გავუგზავნო", re.I), IntentCategory.GIFT, ServiceProvider.ALIBABU),
    (re.compile(r"ბალანსი|საფულე", re.I), IntentCategory.WALLET, ServiceProvider.ALIBABU),
    (re.compile(r"ესქრო|უსაფრთხო.*გადახდა", re.I), IntentCategory.ESCROW, ServiceProvider.ESCROW),
    (re.compile(r"შეკეთება|სანტექნიკა|ელექტრიკოსი|ხელოსანი", re.I), IntentCategory.HANDYMAN, ServiceProvider.MISTER_MASTER),
    (re.compile(r"აფთიაქი|წამალი", re.I), IntentCategory.PHARMACY, ServiceProvider.GLOVO),
    (re.compile(r"სად.*შეკვეთა|თრექინგი|სტატუსი", re.I), IntentCategory.STATUS, ServiceProvider.ALIBABU),
    (re.compile(r"შეინახე|ჩანაწერი|დოკუმენტი", re.I), IntentCategory.DOCUMENT, ServiceProvider.ALIBABU),
]


# --- Deep Link Registry ---

DEEP_LINKS = {
    ServiceProvider.WOLT: {"scheme": "wolt://", "search": "https://wolt.com/en/geo/tbilisi/search?q="},
    ServiceProvider.GLOVO: {"scheme": "glovo://", "search": "https://glovoapp.com/ge/en/tbilisi/search/?query="},
    ServiceProvider.BOLT: {"scheme": "bolt://", "search": "https://bolt.eu"},
    ServiceProvider.YANDEX: {"scheme": "yandextaxi://", "search": "https://taxi.yandex.com"},
    ServiceProvider.MISTER_MASTER: {"scheme": "https://mistermaster.ge", "search": "https://mistermaster.ge/search?q="},
    ServiceProvider.POSTA_GE: {"scheme": "https://posta.ge", "search": "https://posta.ge/track?id="},
}


def detect_language(text: str) -> str:
    """Detect if text contains Georgian characters."""
    georgian_range = re.compile(r"[\u10A0-\u10FF]")
    if georgian_range.search(text):
        return "ka"
    return "en"


def extract_query(text: str, category: IntentCategory) -> Optional[str]:
    """Extract the actionable query from the raw text."""
    # Remove common command prefixes
    cleaned = re.sub(
        r"^(order|deliver|bring me|get me|book|find|search|recommend|track|მომიტანე|დამიკვეთე)\s+",
        "",
        text.strip(),
        flags=re.I,
    )
    return cleaned.strip() if cleaned.strip() else None


def build_links(provider: Optional[ServiceProvider], query: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """Generate deep link and search URL for the resolved provider."""
    if not provider or provider not in DEEP_LINKS:
        return None, None

    info = DEEP_LINKS[provider]
    deep_link = info["scheme"]
    search_url = info["search"]

    if query:
        search_url = f"{search_url}{query}"

    return deep_link, search_url


def parse_intent(text: str, language: Optional[str] = None) -> ParsedIntent:
    """
    Parse raw voice transcription text into a structured intent.
    Tries regex patterns first, falls back to UNKNOWN.

    Args:
        text: Raw transcribed voice text.
        language: Override language detection (en/ka).

    Returns:
        ParsedIntent with category, provider, confidence, and links.
    """
    if not language:
        language = detect_language(text)

    # Choose pattern set
    patterns = GEORGIAN_PATTERNS if language == "ka" else ENGLISH_PATTERNS

    # Try each pattern
    for pattern, category, provider in patterns:
        if pattern.search(text):
            query = extract_query(text, category)
            deep_link, search_url = build_links(provider, query)

            return ParsedIntent(
                category=category,
                provider=provider,
                confidence=0.85,
                extracted_query=query,
                deep_link=deep_link,
                search_url=search_url,
                original_text=text,
                language=language,
            )

    # Also check the other language set as fallback
    fallback_patterns = ENGLISH_PATTERNS if language == "ka" else GEORGIAN_PATTERNS
    for pattern, category, provider in fallback_patterns:
        if pattern.search(text):
            query = extract_query(text, category)
            deep_link, search_url = build_links(provider, query)

            return ParsedIntent(
                category=category,
                provider=provider,
                confidence=0.65,
                extracted_query=query,
                deep_link=deep_link,
                search_url=search_url,
                original_text=text,
                language=language,
            )

    # No match — unknown intent
    return ParsedIntent(
        category=IntentCategory.UNKNOWN,
        provider=None,
        confidence=0.0,
        extracted_query=None,
        original_text=text,
        language=language,
    )
