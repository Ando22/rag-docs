from __future__ import annotations

from docsrag.pipeline.models import IntentAnalysis
from docsrag.pipeline.text_utils import normalized_terms, tokenize, unique_preserve_order

INTENT_PATTERNS: dict[str, tuple[str, ...]] = {
    "create": ("create", "new"),
    "generate": ("generate", "obtain", "get", "issue"),
    "setup": ("setup", "set up", "install", "initialize", "getting started"),
    "configure": ("configure", "config", "configuration"),
    "implement": ("implement", "integration", "build"),
    "verify": ("verify", "verification", "validation", "validate", "signature"),
    "troubleshoot": ("troubleshoot", "debug", "fix", "error", "failing", "not working"),
    "explain": ("what is", "explain", "overview", "concept", "meaning"),
    "rotate": ("rotate", "rotation", "roll"),
    "secure": ("secure", "protect", "security", "restrict", "secret"),
    "delete": ("delete", "remove", "revoke"),
    "update": ("update", "change", "edit", "modify"),
    "migrate": ("migrate", "migration", "move"),
    "unknown": (),
}

ENTITY_HINTS = {
    "stripe",
    "openai",
    "fastapi",
    "nextjs",
    "next.js",
    "chroma",
    "sqlite",
    "webhook",
    "background",
    "payment",
    "intent",
    "secret",
    "key",
    "keys",
}

PROCEDURAL_INTENTS = {"create", "generate", "setup", "configure", "implement", "verify", "rotate", "delete", "update", "migrate", "secure"}
CODE_INTENTS = {"implement", "verify", "setup", "configure", "migrate", "troubleshoot"}
EXACT_PROCEDURE_INTENTS = {"create", "generate", "setup", "configure", "implement", "verify", "rotate", "delete", "update", "migrate"}


class IntentAnalyzer:
    def analyze(self, question: str) -> IntentAnalysis:
        lowered = question.lower().strip()
        tokens = tokenize(lowered)
        terms = normalized_terms(lowered)

        matched: list[str] = []
        detected_verbs: list[str] = []
        for intent, patterns in INTENT_PATTERNS.items():
            if intent == "unknown":
                continue
            for pattern in patterns:
                if pattern in lowered:
                    matched.append(intent)
                    if " " not in pattern:
                        detected_verbs.append(pattern)
                    break

        if not matched:
            matched = ["explain"] if lowered.startswith("what is") or lowered.startswith("what are") else ["unknown"]

        primary_intent = matched[0]
        secondary_intents = unique_preserve_order([intent for intent in matched[1:] if intent != primary_intent])
        entities = self._extract_entities(tokens)
        noun_phrases = self._extract_noun_phrases(tokens)
        confidence = 0.4 + min(0.5, 0.12 * len(unique_preserve_order(matched)))
        if primary_intent == "unknown":
            confidence = 0.2

        likely_requires_steps = primary_intent in PROCEDURAL_INTENTS or "how" in tokens
        likely_requires_code = primary_intent in CODE_INTENTS or any(term in terms for term in ("sdk", "code", "example", "webhook"))
        likely_requires_exact_procedure = primary_intent in EXACT_PROCEDURE_INTENTS or "how" in tokens

        return IntentAnalysis(
            primary_intent=primary_intent,
            secondary_intents=secondary_intents,
            detected_verbs=unique_preserve_order(detected_verbs or [term for term in terms[:3]]),
            entities=entities,
            noun_phrases=noun_phrases,
            likely_requires_steps=likely_requires_steps,
            likely_requires_code=likely_requires_code,
            likely_requires_exact_procedure=likely_requires_exact_procedure,
            confidence=round(min(confidence, 0.95), 3),
        )

    @staticmethod
    def _extract_entities(tokens: list[str]) -> list[str]:
        entities = [token for token in tokens if token in ENTITY_HINTS]
        if "next" in tokens and "js" in tokens:
            entities.append("next.js")
        if "api" in tokens and "keys" in tokens:
            entities.append("api keys")
        if "payment" in tokens and "intent" in tokens:
            entities.append("payment intent")
        if "webhook" in tokens and "verification" in tokens:
            entities.append("webhook verification")
        return unique_preserve_order(entities)

    @staticmethod
    def _extract_noun_phrases(tokens: list[str]) -> list[str]:
        phrases: list[str] = []
        for size in (3, 2):
            for index in range(len(tokens) - size + 1):
                window = tokens[index : index + size]
                if any(token in {"how", "what", "is", "to"} for token in window):
                    continue
                phrase = " ".join(window)
                if len(phrase) >= 6:
                    phrases.append(phrase)
        return unique_preserve_order(phrases[:8])
