import spacy


# Chargement du modèle français
nlp = spacy.load("fr_core_news_sm")


def analyze_vocabulary(text, child, manulex):

    # Correspondance entre le niveau scolaire et Manulex
    levels = {
        "CP": "CP F",
        "CE1": "CE1 F",
        "CM1": "CE2-CM2 F"
    }

    level = levels.get(child["grade"])

    if level is None:
        raise ValueError("Niveau scolaire non pris en charge.")

    # Analyse linguistique du texte
    doc = nlp(text)

    results = []

    for token in doc:

        # On ignore la ponctuation et les noms propres
        if not token.is_alpha or token.pos_ == "PROPN":
            continue

        lemma = token.lemma_.lower()

        # Recherche du lemme dans Manulex (si fourni localement sous licence tierce)
        if manulex is None:
            frequency = None
        else:
            match = manulex[
                manulex["LEMMES"].str.lower() == lemma
            ]
            frequency = None if match.empty else match.iloc[0][level]

        results.append({
            "word": token.text,
            "lemma": lemma,
            "frequency": frequency
        })

    return results
