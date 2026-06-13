"""
Prediction Module — Loads trained models and makes disease predictions.
"""

import os
import json
import numpy as np

_models_dir = os.path.join(os.path.dirname(__file__), 'models')
_meta = None
_rf_model = None


def _load_assets():
    global _meta, _rf_model
    if _meta is None:
        meta_path = os.path.join(_models_dir, 'metadata.json')
        if not os.path.exists(meta_path):
            raise FileNotFoundError(
                "ML models not trained yet. Run: python ml/train_model.py"
            )
        with open(meta_path) as f:
            _meta = json.load(f)

        from ml.classifier import PureRandomForest
        rf_path = os.path.join(_models_dir, 'random_forest_model.json')
        if not os.path.exists(rf_path):
            raise FileNotFoundError(
                "Random Forest model not found. Run: python ml/train_model.py"
            )
        with open(rf_path) as f:
            rf_dict = json.load(f)
        _rf_model = PureRandomForest()
        _rf_model.from_dict(rf_dict)


def get_all_symptoms():
    """Return list of all known symptoms."""
    _load_assets()
    return _meta['all_symptoms']


def get_disease_symptoms():
    """Return disease→symptoms mapping."""
    _load_assets()
    return _meta['disease_symptoms']


def get_precautions(disease):
    """Return precaution list for a disease."""
    _load_assets()
    return _meta['precautions'].get(disease, ['Consult a doctor for proper diagnosis and treatment.'])


def get_risk_level(disease, confidence):
    """Return risk level — takes both disease mapping and confidence into account."""
    _load_assets()
    base_risk = _meta['risk_levels'].get(disease, 'Moderate')
    # Bump up risk if confidence is very high for serious diseases
    if base_risk == 'High':
        return 'High'
    if base_risk == 'Moderate' and confidence >= 0.80:
        return 'Moderate'
    if base_risk == 'Low' and confidence < 0.50:
        return 'Low'
    return base_risk


def symptoms_to_vector(symptom_list):
    """Convert a list of symptom names to a binary feature vector."""
    _load_assets()
    all_syms = _meta['all_symptoms']
    vector = np.zeros(len(all_syms), dtype=int)
    for sym in symptom_list:
        sym_clean = sym.strip().lower().replace(' ', '_').replace('-', '_')
        if sym_clean in all_syms:
            vector[all_syms.index(sym_clean)] = 1
    return vector


def predict_disease(symptom_list):
    """
    Predict disease from a list of symptom strings.

    Returns:
        dict with keys: disease, confidence, risk_level, precautions,
                        top_predictions (list of {disease, confidence})
    """
    _load_assets()
    if not symptom_list:
        return None

    vec = symptoms_to_vector(symptom_list).reshape(1, -1)

    # Get probabilities from Random Forest
    proba = _rf_model.predict_proba(vec)[0]
    top_indices = np.argsort(proba)[::-1][:5]

    top_predictions = []
    for idx in top_indices:
        if proba[idx] > 0.01:
            disease_name = _rf_model.classes[idx]
            top_predictions.append({
                'disease': disease_name,
                'confidence': round(float(proba[idx]) * 100, 1)
            })

    if not top_predictions:
        return None

    best = top_predictions[0]
    disease = best['disease']
    confidence = best['confidence'] / 100.0

    return {
        'disease': disease,
        'confidence': round(confidence * 100, 1),
        'risk_level': get_risk_level(disease, confidence),
        'precautions': get_precautions(disease),
        'top_predictions': top_predictions
    }


def extract_symptoms_from_text(text):
    """
    Extract symptom keywords from free-form text input.
    Matches against known symptom list with fuzzy normalization.
    """
    _load_assets()
    text_lower = text.lower()
    # Normalize text
    text_norm = text_lower.replace('-', '_').replace(' ', '_')

    found = []
    all_syms = _meta['all_symptoms']
    for sym in all_syms:
        # Try direct match of symptom (underscore form)
        sym_display = sym.replace('_', ' ')
        if sym_display in text_lower or sym in text_norm:
            found.append(sym)

    # Also handle common aliases
    aliases = {
        'fever': ['high_fever', 'mild_fever'],
        'tired': ['fatigue'],
        'tired': ['fatigue'],
        'exhausted': ['fatigue'],
        'throwing up': ['vomiting'],
        'throw up': ['vomiting'],
        'threw up': ['vomiting'],
        'sick to stomach': ['nausea'],
        'stomach ache': ['stomach_pain', 'abdominal_pain'],
        'tummy ache': ['stomach_pain'],
        'runny': ['runny_nose'],
        'sneezing': ['continuous_sneezing'],
        'yellow skin': ['yellowish_skin'],
        'yellow eyes': ['yellowing_of_eyes'],
        'can\'t breathe': ['breathlessness'],
        'trouble breathing': ['breathlessness'],
        'short of breath': ['breathlessness'],
        'no appetite': ['loss_of_appetite'],
        'not hungry': ['loss_of_appetite'],
        'skin itching': ['itching'],
        'rash': ['skin_rash'],
        'dizzy': ['dizziness'],
        'spinning': ['spinning_movements'],
        'pee frequently': ['polyuria'],
        'urinate frequently': ['polyuria', 'continuous_feel_of_urine'],
        'frequent urination': ['polyuria', 'continuous_feel_of_urine'],
        'blurry vision': ['blurred_and_distorted_vision'],
        'chest tightness': ['chest_pain'],
        'pounding heart': ['fast_heart_rate', 'palpitations'],
        'rapid heartbeat': ['fast_heart_rate'],
    }

    for phrase, syms in aliases.items():
        if phrase in text_lower:
            for s in syms:
                if s not in found:
                    found.append(s)

    return list(set(found))


def models_exist():
    """Check whether trained models are available."""
    return (
        os.path.exists(os.path.join(_models_dir, 'random_forest_model.json')) and
        os.path.exists(os.path.join(_models_dir, 'metadata.json'))
    )
