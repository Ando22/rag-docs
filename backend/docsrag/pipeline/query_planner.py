from __future__ import annotations

from docsrag.pipeline.models import IntentAnalysis, QueryPlan
from docsrag.pipeline.text_utils import unique_preserve_order

INTENT_SYNONYMS: dict[str, list[str]] = {
    "create": ["create", "new", "start"],
    "generate": ["generate", "create", "obtain", "get"],
    "setup": ["setup", "set up", "install", "quickstart"],
    "configure": ["configure", "configuration", "set up"],
    "implement": ["implement", "integration", "example"],
    "verify": ["verify", "verification", "signature"],
    "troubleshoot": ["troubleshoot", "debug", "fix", "error"],
    "explain": ["overview", "concept", "what is"],
    "rotate": ["rotate", "rotation", "roll"],
    "secure": ["secure", "protect", "best practices"],
    "delete": ["delete", "remove", "revoke"],
    "update": ["update", "change", "modify"],
    "migrate": ["migrate", "migration", "upgrade"],
    "unknown": [],
}

NEGATIVE_BY_INTENT: dict[str, list[str]] = {
    "create": ["rotate", "restrict", "protect", "revoke", "expired", "error"],
    "generate": ["rotate", "restrict", "protect", "revoke", "expired", "error"],
    "setup": ["error", "faq", "changelog"],
    "configure": ["error", "faq", "glossary"],
    "implement": ["glossary", "changelog"],
    "verify": ["rotate", "delete"],
    "secure": ["create", "generate"],
    "troubleshoot": [],
    "explain": [],
    "rotate": ["create", "generate"],
    "delete": ["create", "generate"],
    "update": ["delete"],
    "migrate": ["delete"],
    "unknown": [],
}

PAGE_TYPES_BY_INTENT: dict[str, list[str]] = {
    "create": ["how_to", "guide", "overview"],
    "generate": ["how_to", "guide", "overview"],
    "setup": ["how_to", "guide"],
    "configure": ["how_to", "guide", "reference"],
    "implement": ["how_to", "guide", "api_reference"],
    "verify": ["how_to", "guide", "api_reference"],
    "troubleshoot": ["error_reference", "reference", "faq"],
    "explain": ["overview", "guide", "reference"],
    "rotate": ["security", "how_to", "guide"],
    "secure": ["security", "best_practices", "guide"],
    "delete": ["how_to", "guide", "reference"],
    "update": ["how_to", "guide", "reference"],
    "migrate": ["guide", "how_to", "reference"],
    "unknown": ["guide", "reference", "overview"],
}


class QueryPlanner:
    def build(self, question: str, intent: IntentAnalysis) -> QueryPlan:
        synonyms = INTENT_SYNONYMS.get(intent.primary_intent, [])
        entities = intent.entities[:3]
        noun_phrases = intent.noun_phrases[:4]
        boosted_terms = unique_preserve_order(entities + noun_phrases + intent.detected_verbs[:3])

        expansions = [question]
        priority_expansions: list[str] = []
        for synonym in synonyms:
            if entities:
                expansions.append(" ".join([synonym, *entities[:2]]))
            for phrase in noun_phrases[:2]:
                expansions.append(f"{synonym} {phrase}")
        if intent.primary_intent in {"create", "generate"} and entities:
            priority_expansions.append(f"{entities[0]} dashboard create api key")
            priority_expansions.append(f"api keys {entities[0]} documentation")
        if intent.primary_intent in {"implement", "verify"} and entities:
            priority_expansions.append(f"{entities[0]} implementation example")
            priority_expansions.append(f"{entities[0]} signature verification")
        if intent.likely_requires_code and entities:
            priority_expansions.append(f"{' '.join(entities[:2])} node example")
            priority_expansions.append(f"{' '.join(entities[:2])} python example")

        return QueryPlan(
            original_question=question,
            primary_query=f"{intent.primary_intent} {question}".strip(),
            expanded_queries=unique_preserve_order(
                [item.strip() for item in [*priority_expansions, *expansions] if item.strip()]
            )[:10],
            boosted_terms=boosted_terms,
            negative_terms=NEGATIVE_BY_INTENT.get(intent.primary_intent, []),
            expected_page_types=PAGE_TYPES_BY_INTENT.get(intent.primary_intent, PAGE_TYPES_BY_INTENT["unknown"]),
            likely_requires_code=intent.likely_requires_code,
            likely_requires_steps=intent.likely_requires_steps,
        )
