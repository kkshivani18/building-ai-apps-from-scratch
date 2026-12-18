"""Optional provider adapters; callers supply already-configured clients."""


def _object_mapping(value):
    if isinstance(value, dict):
        return value
    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):
        return model_dump()
    return {
        key: item
        for key, item in vars(value).items()
        if not key.startswith("_")
    }


def moderate_text(client, text, model="omni-moderation-latest"):
    """Return moderation flags and scores without retaining the submitted text."""
    response = client.moderations.create(model=model, input=text)
    if not response.results:
        raise ValueError("Moderation response did not contain a result")
    result = response.results[0]
    categories = _object_mapping(result.categories)
    category_scores = _object_mapping(result.category_scores)
    return {
        "flagged": bool(result.flagged),
        "flagged_categories": sorted(
            name for name, flagged in categories.items() if bool(flagged)
        ),
        "category_scores": {
            name: float(score) for name, score in category_scores.items()
        },
    }


def anonymize_with_presidio(
    text,
    analyzer_engine,
    anonymizer_engine,
    language="en",
    entities=None,
):
    """Analyze and redact text using configured Presidio engine instances."""
    analyzer_results = analyzer_engine.analyze(
        text=text,
        language=language,
        entities=entities,
    )
    anonymized = anonymizer_engine.anonymize(
        text=text,
        analyzer_results=analyzer_results,
    )
    return {
        "text": anonymized.text,
        "entities_found": len(analyzer_results),
        "entity_types": sorted(
            {result.entity_type for result in analyzer_results}
        ),
    }
