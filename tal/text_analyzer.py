import re

def analyze_text(text):
    # Découpage en phrases
    sentences = re.split(r"[.!?]+", text)
    sentences = [s.strip() for s in sentences if s.strip()]

    # Découpage en mots
    words = re.findall(r"\b[\wÀ-ÿ'-]+\b", text.lower())

    if not words:
        return {}

    words_per_sentence = [
        len(re.findall(r"\b[\wÀ-ÿ'-]+\b", sentence))
        for sentence in sentences
    ]

    # Identification des mots longs
    long_words = [word for word in words if len(word) > 8]

    return {
        "sentence_count": len(sentences),
        "word_count": len(words),
        "average_words_per_sentence": round(
            len(words) / len(sentences), 2
        ) if sentences else 0,
        "max_sentence_length": max(words_per_sentence, default=0),
        "long_words_count": len(long_words),
        "long_words": long_words
    }
