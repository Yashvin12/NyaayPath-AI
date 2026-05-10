"""Category configuration registry for the v2 drafting engine."""
from app.drafting.categories.consumer import CONSUMER_CONFIG
from app.drafting.categories.tenancy import TENANCY_CONFIG
from app.drafting.categories.builder_rera import BUILDER_RERA_CONFIG
from app.drafting.categories.banking import BANKING_CONFIG
from app.drafting.categories.insurance import INSURANCE_CONFIG
from app.drafting.categories.employment import EMPLOYMENT_CONFIG

CATEGORY_REGISTRY: dict = {
    "consumer": CONSUMER_CONFIG,
    "tenancy": TENANCY_CONFIG,
    "builder_rera": BUILDER_RERA_CONFIG,
    "banking": BANKING_CONFIG,
    "insurance": INSURANCE_CONFIG,
    "employment": EMPLOYMENT_CONFIG,
}

def get_category_config(category: str) -> dict:
    cfg = CATEGORY_REGISTRY.get(category)
    if not cfg:
        raise ValueError(f"Unsupported category '{category}'. Supported: {list(CATEGORY_REGISTRY)}")
    return cfg
