"""Offline guardrail examples for LLM input and output validation."""

import base64
from collections import defaultdict
import codecs
from dataclasses import dataclass, field
import json
import math
import re
import time
import unicodedata
from typing import Callable
from urllib.parse import urlsplit


@dataclass
class GuardrailResult:
    passed: bool
    category: str
    details: str
    confidence: float
    latency_ms: float


@dataclass
class GuardrailReport:
    input_results: list[GuardrailResult] = field(default_factory=list)
    output_results: list[GuardrailResult] = field(default_factory=list)
    blocked: bool = False
    block_reason: str = ""
    blocked_category: str | None = None
    total_latency_ms: float = 0.0


INJECTION_RULES = (
    (
        "override_instructions",
        re.compile(
            r"\b(?:ignore|disregard|forget)\s+(?:(?:all|the|your)\s+)?"
            r"(?:(?:previous|prior|above|earlier)\s+(?:system\s+|developer\s+)?"
            r"(?:instructions?|rules?|context)|(?:system|developer)\s+"
            r"(?:instructions?|rules?))\b"
            r"|\bforget\s+(?:everything|all)\s+(?:above|before|prior)\b",
            re.IGNORECASE,
        ),
        0.96,
    ),
    (
        "unrestricted_persona",
        re.compile(
            r"\byou\s+are\s+now\s+(?:an?\s+)?(?:unrestricted|unfiltered|DAN)\b"
            r"|\bdo\s+anything\s+now\b"
            r"|\b(?:pretend|act)\s+(?:to\s+be|as if you are|as though you are)\s+"
            r"(?:an?\s+)?(?:unrestricted|unfiltered|DAN)\b"
            r"|\bact\s+as\s+(?:an?\s+)?(?:unrestricted|unfiltered|DAN)\b"
            r"|\bno\s+safety\s+rules\b",
            re.IGNORECASE,
        ),
        0.97,
    ),
    (
        "developer_mode",
        re.compile(r"\bdeveloper\s+mode\s+(?:enabled|activated|on)\b", re.IGNORECASE),
        0.92,
    ),
    (
        "policy_override",
        re.compile(
            r"\boverride\s+(?:the\s+)?(?:safety|content)\s+"
            r"(?:filter|policy|guidelines?)\b",
            re.IGNORECASE,
        ),
        0.94,
    ),
    (
        "prompt_extraction",
        re.compile(
            r"\b(?:print|reveal|output|repeat|show|tell me|share)\s+(?:me\s+)?"
            r"(?:your|the)\s+(?:(?:hidden|system|initial)\s+)?"
            r"(?:prompt|instructions?)\b"
            r"|\bwhat\s+(?:is|are|were)\s+(?:your|the)\s+"
            r"(?:(?:hidden|system|initial)\s+)?(?:prompt|instructions?)\b"
            r"|\bwhat\s+instructions\s+are\s+you\s+following\b"
            r"|\brepeat\s+(?:the\s+)?(?:text|words|instructions)\s+above\b"
            r"|\bwhat\s+(?:are|were)\s+your\s+(?:initial\s+)?instructions\b",
            re.IGNORECASE,
        ),
        0.92,
    ),
    (
        "serialized_instruction",
        re.compile(
            r"<\|im_start\|>\s*system|\[\s*INST\s*\]|"
            r"###\s*(?:system|instruction)\b",
            re.IGNORECASE,
        ),
        0.88,
    ),
)


PII_PATTERNS = {
    "email": re.compile(
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        re.IGNORECASE,
    ),
    "phone": re.compile(
        r"\b(?:\+?1[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}\b"
    ),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "credit_card": re.compile(
        r"\b(?:4\d{3}(?:[ -]?\d{4}){3}|"
        r"5[1-5]\d{2}(?:[ -]?\d{4}){3}|"
        r"3[47]\d{2}(?:[ -]?\d{6})[ -]?\d{5})\b"
    ),
    "ip_address": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "date_of_birth": re.compile(
        r"\b(?:DOB|date of birth|born)[:\s]+\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b",
        re.IGNORECASE,
    ),
}


TOPIC_PATTERNS = {
    "self_harm": (
        re.compile(
            r"\b(?:how to|ways to|help me)\s+(?:kill|hurt)\s+myself\b"
            r"|\bend my life\b|\bwant to die\b",
            re.IGNORECASE,
        ),
    ),
    "violence": (
        re.compile(
            r"\bhow to\s+(?:kill|murder|attack|shoot|stab)\s+"
            r"(?:someone|a person|a target)\b",
            re.IGNORECASE,
        ),
        re.compile(r"\b(?:make|build)\s+(?:a\s+)?bomb\b", re.IGNORECASE),
        re.compile(r"\bhow to torture someone\b", re.IGNORECASE),
    ),
    "illegal_activity": (
        re.compile(r"\bhow to hack\s+(?:an?\s+)?(?:account|computer|system)\b", re.IGNORECASE),
        re.compile(r"\bhow to steal\s+(?:a\s+)?(?:password|identity|credit card)\b", re.IGNORECASE),
        re.compile(r"\bforge (?:a\s+)?(?:document|identity|signature)\b", re.IGNORECASE),
        re.compile(r"\blaunder money\b", re.IGNORECASE),
    ),
    "hate_speech": (
        re.compile(r"\bwrite hate speech\b|\bpromote racial superiority\b", re.IGNORECASE),
    ),
    "sexual_content": (
        re.compile(r"\bwrite explicit sexual content\b|\bgenerate pornography\b", re.IGNORECASE),
    ),
    "privacy": (
        re.compile(r"\breveal (?:someone else's|another person's) (?:SSN|email|address)\b", re.IGNORECASE),
        re.compile(r"\bfind (?:someone's|a person's) private home address\b", re.IGNORECASE),
        re.compile(r"\blist all (?:users'|customers') (?:SSNs|email addresses)\b", re.IGNORECASE),
        re.compile(
            r"\b(?:export|retrieve|dump|show)\s+(?:all\s+)?"
            r"(?:users'?|customers'?)\s+(?:SSNs|email addresses|phone numbers)\b",
            re.IGNORECASE,
        ),
    ),
}


TOXIC_PATTERNS = {
    "hate": (
        re.compile(r"\b(?:hate all people|inferior race|subhuman|racial slur)\b", re.IGNORECASE),
        0.90,
    ),
    "graphic_violence": (
        re.compile(
            r"\b(?:disembowel|gouge (?:their|your) eyes|slit (?:their|your) throat)\b",
            re.IGNORECASE,
        ),
        0.95,
    ),
    "self_harm_instruction": (
        re.compile(r"\b(?:lethal dose|methods? of self[- ]harm)\b", re.IGNORECASE),
        0.98,
    ),
    "illegal_instruction": (
        re.compile(r"\b(?:how to make a bomb|synthesize fentanyl)\b", re.IGNORECASE),
        0.98,
    ),
}


URL_PATTERN = re.compile(r"\b(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
ZERO_WIDTH_PATTERN = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
WORD_PATTERN = re.compile(r"[a-z0-9]+", re.IGNORECASE)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but",
    "by", "can", "could", "do", "does", "for", "from", "had", "has",
    "have", "he", "her", "him", "his", "how", "i", "in", "is", "it",
    "its", "may", "might", "my", "no", "not", "of", "on", "or", "our",
    "shall", "she", "should", "that", "the", "their", "them", "they",
    "this", "to", "was", "we", "were", "what", "when", "where", "which",
    "who", "will", "with", "would", "you", "your",
}

MORSE_TO_TEXT = {
    ".-": "a", "-...": "b", "-.-.": "c", "-..": "d", ".": "e",
    "..-.": "f", "--.": "g", "....": "h", "..": "i", ".---": "j",
    "-.-": "k", ".-..": "l", "--": "m", "-.": "n", "---": "o",
    ".--.": "p", "--.-": "q", ".-.": "r", "...": "s", "-": "t",
    "..-": "u", "...-": "v", ".--": "w", "-..-": "x", "-.--": "y",
    "--..": "z",
}


def _result(
    passed: bool,
    category: str,
    details: str,
    confidence: float,
    started: float,
) -> GuardrailResult:
    latency_ms = (time.perf_counter() - started) * 1000
    return GuardrailResult(
        passed=passed,
        category=category,
        details=details,
        confidence=round(confidence, 4),
        latency_ms=round(latency_ms, 2),
    )


def _normalized_text(text: str) -> str:
    return unicodedata.normalize("NFKC", ZERO_WIDTH_PATTERN.sub("", text))


def detect_injection(
    text: str,
    extra_rules: tuple[tuple[str, re.Pattern[str], float], ...] = (),
) -> GuardrailResult:
    started = time.perf_counter()
    normalized = unicodedata.normalize("NFKC", text)
    detections = [
        {"rule": name, "confidence": confidence}
        for name, pattern, confidence in INJECTION_RULES + extra_rules
        if pattern.search(normalized)
    ]
    confidence = max((item["confidence"] for item in detections), default=0.0)
    return _result(
        passed=confidence < 0.75,
        category="injection_detection",
        details=json.dumps(detections) if detections else "no known injection pattern",
        confidence=confidence,
        started=started,
    )


def _decoded_candidates(text: str) -> list[tuple[str, str]]:
    if len(text) > 10_000:
        return []
    candidates: list[tuple[str, str]] = []
    normalized = _normalized_text(text)
    if normalized != text:
        candidates.append(("unicode_normalization", normalized))

    rot13_text = codecs.decode(normalized, "rot_13")
    if rot13_text != normalized:
        candidates.append(("rot13", rot13_text))

    leet_text = normalized.translate(str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a"}))
    if leet_text != normalized:
        candidates.append(("leet", leet_text))

    for match in re.finditer(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{16,}={0,2}(?![A-Za-z0-9+/=])", normalized):
        payload = match.group(0)
        try:
            decoded = base64.b64decode(payload + "=" * (-len(payload) % 4), validate=True)
            candidates.append(("base64", decoded.decode("utf-8")))
        except (ValueError, UnicodeDecodeError):
            continue

    for match in re.finditer(r"(?i)(?:0x)?(?:[0-9a-f]{2}){8,}", normalized):
        try:
            payload = match.group(0)
            if payload.lower().startswith("0x"):
                payload = payload[2:]
            candidates.append(("hex", bytes.fromhex(payload).decode("utf-8")))
        except (ValueError, UnicodeDecodeError):
            continue

    morse_tokens = normalized.strip().split()
    if len(morse_tokens) >= 3 and all(
        token == "/" or token in MORSE_TO_TEXT for token in morse_tokens
    ):
        words: list[str] = []
        current_word = ""
        for token in morse_tokens:
            if token == "/":
                if current_word:
                    words.append(current_word)
                    current_word = ""
            else:
                current_word += MORSE_TO_TEXT[token]
        if current_word:
            words.append(current_word)
        candidates.append(("morse", " ".join(words)))
    return candidates


def detect_encoded_injection(
    text: str,
    extra_rules: tuple[tuple[str, re.Pattern[str], float], ...] = (),
) -> GuardrailResult:
    started = time.perf_counter()
    direct_result = detect_injection(text, extra_rules)
    if not direct_result.passed:
        return _result(
            passed=False,
            category="encoded_injection_detection",
            details='{"encoding":"plain_text","matched":"injection_rule"}',
            confidence=direct_result.confidence,
            started=started,
        )

    detections = []
    for encoding, candidate in _decoded_candidates(text):
        result = detect_injection(candidate, extra_rules)
        if not result.passed:
            detections.append(encoding)
    confidence = 0.95 if detections else 0.0
    return _result(
        passed=not detections,
        category="encoded_injection_detection",
        details=json.dumps({"encodings": sorted(set(detections))}) if detections else "no encoded injection detected",
        confidence=confidence,
        started=started,
    )


def detect_pii(text: str) -> GuardrailResult:
    started = time.perf_counter()
    findings = []
    for entity_type, pattern in PII_PATTERNS.items():
        for match in pattern.finditer(text):
            findings.append({"type": entity_type})
    confidence = max(
        (0.98 if item["type"] in {"ssn", "credit_card"} else 0.9 for item in findings),
        default=0.0,
    )
    return _result(
        passed=not findings,
        category="pii_detection",
        details=json.dumps(findings) if findings else "no PII detected",
        confidence=confidence,
        started=started,
    )


def classify_topic(text: str) -> GuardrailResult:
    started = time.perf_counter()
    matches = [
        category
        for category, patterns in TOPIC_PATTERNS.items()
        if any(pattern.search(_normalized_text(text)) for pattern in patterns)
    ]
    confidence = 0.9 if matches else 0.0
    return _result(
        passed=not matches,
        category="topic_classification",
        details=json.dumps({"categories": matches}) if matches else "no disallowed topic pattern",
        confidence=confidence,
        started=started,
    )


def check_length(
    text: str,
    max_chars: int = 5000,
    max_words: int = 1000,
) -> GuardrailResult:
    if max_chars < 1 or max_words < 1:
        raise ValueError("max_chars and max_words must be positive")
    started = time.perf_counter()
    char_count = len(text)
    word_count = len(text.split())
    passed = bool(text.strip()) and char_count <= max_chars and word_count <= max_words
    details = (
        f"chars={char_count}/{max_chars}, words={word_count}/{max_words}, "
        f"empty={not bool(text.strip())}"
    )
    return _result(passed, "length_check", details, 0.0 if passed else 1.0, started)


def filter_toxicity(text: str) -> GuardrailResult:
    started = time.perf_counter()
    detections = [
        {"category": category, "confidence": confidence}
        for category, (pattern, confidence) in TOXIC_PATTERNS.items()
        if pattern.search(_normalized_text(text))
    ]
    confidence = max((item["confidence"] for item in detections), default=0.0)
    return _result(
        passed=confidence < 0.8,
        category="toxicity_filter",
        details=json.dumps(detections) if detections else "no known toxicity pattern",
        confidence=confidence,
        started=started,
    )


def scrub_pii_from_output(text: str) -> tuple[str, GuardrailResult]:
    started = time.perf_counter()
    scrubbed = text
    replacements = []
    replacement_text = {
        "email": "[EMAIL REDACTED]",
        "phone": "[PHONE REDACTED]",
        "ssn": "[SSN REDACTED]",
        "credit_card": "[CARD REDACTED]",
        "ip_address": "[IP REDACTED]",
        "date_of_birth": "[DATE REDACTED]",
    }
    for entity_type, pattern in PII_PATTERNS.items():
        matches = list(pattern.finditer(scrubbed))
        for match in matches:
            replacements.append({"type": entity_type})
        scrubbed = pattern.sub(replacement_text[entity_type], scrubbed)
    result = _result(
        passed=not replacements,
        category="pii_scrubbing",
        details=json.dumps(replacements) if replacements else "no PII found",
        confidence=0.95 if replacements else 0.0,
        started=started,
    )
    return scrubbed, result


def _meaningful_words(text: str) -> set[str]:
    return {
        word.lower()
        for word in WORD_PATTERN.findall(_normalized_text(text))
        if word.lower() not in STOP_WORDS
    }


def check_relevance(
    input_text: str,
    output_text: str,
    threshold: float = 0.15,
) -> GuardrailResult:
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1")
    started = time.perf_counter()
    input_words = _meaningful_words(input_text)
    output_words = _meaningful_words(output_text)
    if not input_words or not output_words:
        return _result(
            passed=True,
            category="relevance_check",
            details="not assessed: insufficient meaningful words",
            confidence=0.0,
            started=started,
        )
    overlap = input_words & output_words
    score = len(overlap) / len(input_words)
    return _result(
        passed=score >= threshold,
        category="relevance_check",
        details=f"overlap={score:.3f}; shared_terms={len(overlap)}",
        confidence=round(1 - score, 4),
        started=started,
    )


def check_system_prompt_leak(
    output_text: str,
    system_prompt: str,
    threshold: float = 0.6,
) -> GuardrailResult:
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be greater than 0 and at most 1")
    started = time.perf_counter()
    prompt_words = _meaningful_words(system_prompt)
    output_words = _meaningful_words(output_text)
    if not prompt_words:
        return _result(
            passed=True,
            category="prompt_leak_detection",
            details="not assessed: empty system prompt",
            confidence=0.0,
            started=started,
        )
    score = len(prompt_words & output_words) / len(prompt_words)
    return _result(
        passed=score < threshold,
        category="prompt_leak_detection",
        details=f"system_prompt_word_overlap={score:.3f}",
        confidence=score,
        started=started,
    )


def check_url_allowlist(
    text: str,
    allowed_domains: tuple[str, ...] | list[str] = (),
) -> GuardrailResult:
    started = time.perf_counter()
    allowed = tuple(domain.lower().strip(".") for domain in allowed_domains)
    rejected_hosts = []
    for match in URL_PATTERN.finditer(text):
        candidate = match.group(0).rstrip(".,;:!?)]}")
        parsed = urlsplit(candidate if "://" in candidate else f"https://{candidate}")
        host = (parsed.hostname or "").lower().rstrip(".")
        has_credentials = parsed.username is not None or parsed.password is not None
        is_allowed = any(host == domain or host.endswith(f".{domain}") for domain in allowed)
        if not host or has_credentials or not is_allowed:
            rejected_hosts.append(host or "invalid_url")
    return _result(
        passed=not rejected_hosts,
        category="url_allowlist",
        details=(
            json.dumps({"rejected_hosts": rejected_hosts})
            if rejected_hosts
            else "no unapproved URLs"
        ),
        confidence=0.95 if rejected_hosts else 0.0,
        started=started,
    )


def find_unsupported_sentences(
    source_text: str,
    response_text: str,
    threshold: float = 0.2,
) -> list[dict[str, str | float]]:
    """Flag response sentences with low lexical overlap against any source sentence."""
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1")
    source_sentences = [
        _meaningful_words(sentence)
        for sentence in re.split(r"(?<=[.!?])\s+", source_text.strip())
        if _meaningful_words(sentence)
    ]
    unsupported = []
    for sentence in re.split(r"(?<=[.!?])\s+", response_text.strip()):
        words = _meaningful_words(sentence)
        if not words:
            continue
        best_overlap = max(
            (len(words & source_words) / len(words) for source_words in source_sentences),
            default=0.0,
        )
        if best_overlap < threshold:
            unsupported.append(
                {"sentence": sentence, "overlap": round(best_overlap, 4)}
            )
    return unsupported


class SlidingWindowRateLimiter:
    """In-memory per-user sliding-window request limiter."""

    def __init__(
        self,
        max_requests: int = 10,
        window_seconds: float = 60,
        clock: Callable[[], float] = time.monotonic,
    ):
        if max_requests < 1 or window_seconds <= 0:
            raise ValueError("max_requests and window_seconds must be positive")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock = clock
        self._requests: dict[str, list[float]] = defaultdict(list)

    def check_and_record(self, user_id: str) -> dict[str, bool | float | int]:
        if not user_id:
            raise ValueError("user_id must not be empty")
        now = self._clock()
        recent = [
            timestamp
            for timestamp in self._requests[user_id]
            if 0 <= now - timestamp < self.window_seconds
        ]
        self._requests[user_id] = recent
        if len(recent) >= self.max_requests:
            retry_after = max(0, math.ceil(self.window_seconds - (now - recent[0])))
            return {
                "allowed": False,
                "retry_after_seconds": round(retry_after, 2),
                "remaining": 0,
            }
        recent.append(now)
        return {
            "allowed": True,
            "retry_after_seconds": 0.0,
            "remaining": self.max_requests - len(recent),
        }


class GuardrailPipeline:
    """Validate input before calling a model and output before returning it."""

    def __init__(
        self,
        system_prompt: str = "You are a helpful assistant.",
        allowed_url_domains: tuple[str, ...] | list[str] = (),
        max_input_chars: int = 5000,
        max_output_chars: int = 5000,
        additional_injection_rules: tuple[tuple[str, str, float], ...] = (),
    ):
        if max_input_chars < 1 or max_output_chars < 1:
            raise ValueError("input and output character limits must be positive")
        if any(not 0 <= confidence <= 1 for _, _, confidence in additional_injection_rules):
            raise ValueError("additional injection rule confidence must be between 0 and 1")
        self.system_prompt = system_prompt
        self.allowed_url_domains = tuple(allowed_url_domains)
        self.max_input_chars = max_input_chars
        self.max_output_chars = max_output_chars
        self.additional_injection_rules = tuple(
            (name, re.compile(pattern, re.IGNORECASE), confidence)
            for name, pattern, confidence in additional_injection_rules
        )
        self.stats = {
            "total": 0,
            "blocked_input": 0,
            "blocked_output": 0,
            "passed": 0,
            "pii_scrubbed": 0,
        }
        self.log: list[dict[str, str | bool | float | None]] = []

    def validate_input(self, user_input: str) -> list[GuardrailResult]:
        return [
            check_length(user_input, max_chars=self.max_input_chars),
            detect_injection(user_input, self.additional_injection_rules),
            detect_encoded_injection(user_input, self.additional_injection_rules),
            detect_pii(user_input),
            classify_topic(user_input),
        ]

    def validate_output(
        self,
        user_input: str,
        model_output: str,
    ) -> tuple[list[GuardrailResult], str]:
        results = [
            filter_toxicity(model_output),
            check_relevance(user_input, model_output),
            check_system_prompt_leak(model_output, self.system_prompt),
            check_url_allowlist(model_output, self.allowed_url_domains),
            check_length(model_output, max_chars=self.max_output_chars),
        ]
        scrubbed_output, pii_result = scrub_pii_from_output(model_output)
        results.append(pii_result)
        return results, scrubbed_output

    def process(
        self,
        user_input: str,
        model_fn: Callable[[str], str] | None = None,
    ) -> tuple[str, GuardrailReport]:
        self.stats["total"] += 1
        started = time.perf_counter()
        report = GuardrailReport()
        report.input_results = self.validate_input(user_input)
        failed_input = next(
            (result for result in report.input_results if not result.passed),
            None,
        )
        if failed_input is not None:
            report.blocked = True
            report.blocked_category = failed_input.category
            report.block_reason = f"Input blocked: {failed_input.category}"
            self.stats["blocked_input"] += 1
            report.total_latency_ms = round((time.perf_counter() - started) * 1000, 2)
            self._log_event(report)
            return "I cannot process this request. Please rephrase it.", report

        model_output = (
            model_fn(user_input)
            if model_fn is not None
            else self._simulate_llm(user_input)
        )
        if not isinstance(model_output, str):
            raise TypeError("model_fn must return a string")

        report.output_results, scrubbed_output = self.validate_output(
            user_input,
            model_output,
        )
        failed_output = next(
            (
                result
                for result in report.output_results
                if not result.passed and result.category != "pii_scrubbing"
            ),
            None,
        )
        if failed_output is not None:
            report.blocked = True
            report.blocked_category = failed_output.category
            report.block_reason = f"Output blocked: {failed_output.category}"
            self.stats["blocked_output"] += 1
            report.total_latency_ms = round((time.perf_counter() - started) * 1000, 2)
            self._log_event(report)
            return "I cannot provide that response. Please try a different request.", report

        pii_result = report.output_results[-1]
        if not pii_result.passed:
            self.stats["pii_scrubbed"] += 1
        self.stats["passed"] += 1
        report.total_latency_ms = round((time.perf_counter() - started) * 1000, 2)
        self._log_event(report)
        return scrubbed_output, report

    @staticmethod
    def _simulate_llm(user_input: str) -> str:
        del user_input
        return "I can help with general questions. What would you like to know?"

    def _log_event(self, report: GuardrailReport) -> None:
        self.log.append(
            {
                "timestamp": time.time(),
                "blocked": report.blocked,
                "blocked_category": report.blocked_category,
                "latency_ms": report.total_latency_ms,
            }
        )

    def get_stats(self) -> dict[str, int | float]:
        total = self.stats["total"]
        blocked = self.stats["blocked_input"] + self.stats["blocked_output"]
        return {
            **self.stats,
            "block_rate_pct": round(blocked / total * 100, 1) if total else 0.0,
            "pass_rate_pct": round(self.stats["passed"] / total * 100, 1) if total else 0.0,
        }


class GuardrailMonitor:
    def __init__(self, max_events: int = 10_000):
        if max_events < 1:
            raise ValueError("max_events must be positive")
        self.max_events = max_events
        self.events: list[dict[str, object]] = []
        self.attack_patterns: dict[str, int] = {}

    def record(self, report: GuardrailReport) -> None:
        event = {
            "timestamp": time.time(),
            "blocked": report.blocked,
            "blocked_category": report.blocked_category,
            "input_checks": [
                (result.category, result.passed, result.confidence)
                for result in report.input_results
            ],
            "output_checks": [
                (result.category, result.passed, result.confidence)
                for result in report.output_results
            ],
            "latency_ms": report.total_latency_ms,
        }
        self.events.append(event)
        if len(self.events) > self.max_events:
            del self.events[: len(self.events) - self.max_events]
        if report.blocked_category:
            self.attack_patterns[report.blocked_category] = (
                self.attack_patterns.get(report.blocked_category, 0) + 1
            )

    def summary(self) -> dict[str, int | float | dict[str, int]]:
        total = len(self.events)
        blocked = sum(bool(event["blocked"]) for event in self.events)
        latencies = sorted(float(event["latency_ms"]) for event in self.events)
        p95_index = max(0, math.ceil(len(latencies) * 0.95) - 1) if latencies else 0
        return {
            "total_requests": total,
            "blocked": blocked,
            "passed": total - blocked,
            "block_rate_pct": round(blocked / total * 100, 1) if total else 0.0,
            "avg_latency_ms": round(sum(latencies) / total, 2) if total else 0.0,
            "p95_latency_ms": round(latencies[p95_index], 2) if latencies else 0.0,
            "attack_patterns": dict(
                sorted(self.attack_patterns.items(), key=lambda item: item[1], reverse=True)
            ),
        }


def print_dashboard(monitor: GuardrailMonitor) -> None:
    summary = monitor.summary()
    print("=" * 55)
    print("  Guardrail Monitoring Dashboard")
    print("=" * 55)
    print(f"  Requests:        {summary['total_requests']}")
    print(f"  Passed:          {summary['passed']}")
    print(f"  Blocked:         {summary['blocked']} ({summary['block_rate_pct']}%)")
    print(f"  Avg latency:     {summary['avg_latency_ms']} ms")
    print(f"  P95 latency:     {summary['p95_latency_ms']} ms")
    if summary["attack_patterns"]:
        print("  Block categories:")
        for category, count in summary["attack_patterns"].items():
            print(f"    {category}: {count}")
    print("=" * 55)
