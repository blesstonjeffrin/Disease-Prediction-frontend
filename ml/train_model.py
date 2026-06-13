"""
ML Training Script — Disease Prediction (Pure Python Version)
Dataset: Embedded Kaggle-style symptom-disease dataset (41 diseases, 132 symptoms)
Models: Random Forest (primary), Decision Tree, Naive Bayes
"""

import os
import sys
import json
import random

from ml.classifier import PureDecisionTree, PureRandomForest, PureNaiveBayes

# ─── All Symptoms (132) ───────────────────────────────────────────────────────

ALL_SYMPTOMS = [
    'itching', 'skin_rash', 'nodal_skin_eruptions', 'continuous_sneezing', 'shivering',
    'chills', 'joint_pain', 'stomach_pain', 'acidity', 'ulcers_on_tongue',
    'muscle_wasting', 'vomiting', 'burning_micturition', 'spotting_urination', 'fatigue',
    'weight_gain', 'anxiety', 'cold_hands_and_feets', 'mood_swings', 'weight_loss',
    'restlessness', 'lethargy', 'patches_in_throat', 'irregular_sugar_level', 'cough',
    'high_fever', 'sunken_eyes', 'breathlessness', 'sweating', 'dehydration',
    'indigestion', 'headache', 'yellowish_skin', 'dark_urine', 'nausea',
    'loss_of_appetite', 'pain_behind_the_eyes', 'back_pain', 'constipation', 'abdominal_pain',
    'diarrhoea', 'mild_fever', 'yellow_urine', 'yellowing_of_eyes', 'acute_liver_failure',
    'fluid_overload', 'swelling_of_stomach', 'swelled_lymph_nodes', 'malaise',
    'blurred_and_distorted_vision', 'phlegm', 'throat_irritation', 'redness_of_eyes',
    'sinus_pressure', 'runny_nose', 'congestion', 'chest_pain', 'weakness_in_limbs',
    'fast_heart_rate', 'pain_during_bowel_movements', 'pain_in_anal_region', 'bloody_stool',
    'irritation_in_anus', 'neck_pain', 'dizziness', 'cramps', 'bruising', 'obesity',
    'swollen_legs', 'swollen_blood_vessels', 'puffy_face_and_eyes', 'enlarged_thyroid',
    'brittle_nails', 'swollen_extremities', 'excessive_hunger', 'extra_marital_contacts',
    'drying_and_tingling_lips', 'slurred_speech', 'knee_pain', 'hip_joint_pain',
    'muscle_weakness', 'stiff_neck', 'swelling_joints', 'movement_stiffness',
    'spinning_movements', 'loss_of_balance', 'unsteadiness', 'weakness_of_one_body_side',
    'loss_of_smell', 'bladder_discomfort', 'foul_smell_of_urine', 'continuous_feel_of_urine',
    'passage_of_gases', 'internal_itching', 'toxic_look', 'depression', 'irritability',
    'muscle_pain', 'altered_sensorium', 'red_spots_over_body', 'belly_pain',
    'abnormal_menstruation', 'dischromic_patches', 'watering_from_eyes', 'increased_appetite',
    'polyuria', 'family_history', 'mucoid_sputum', 'rusty_sputum', 'lack_of_concentration',
    'visual_disturbances', 'receiving_blood_transfusion', 'receiving_unsterile_injections',
    'coma', 'stomach_bleeding', 'distention_of_abdomen', 'history_of_alcohol_consumption',
    'blood_in_sputum', 'prominent_veins_on_calf', 'palpitations', 'painful_walking',
    'pus_filled_pimples', 'blackheads', 'scurring', 'skin_peeling', 'silver_like_dusting',
    'small_dents_in_nails', 'inflammatory_nails', 'blister', 'red_sore_around_nose',
    'yellow_crust_ooze'
]

# ─── Disease → Symptom Mapping ────────────────────────────────────────────────

DISEASE_SYMPTOMS = {
    'Fungal infection': [
        'itching', 'skin_rash', 'nodal_skin_eruptions', 'dischromic_patches'
    ],
    'Allergy': [
        'continuous_sneezing', 'shivering', 'chills', 'watering_from_eyes',
        'redness_of_eyes', 'runny_nose'
    ],
    'GERD': [
        'stomach_pain', 'acidity', 'ulcers_on_tongue', 'vomiting',
        'cough', 'chest_pain', 'indigestion'
    ],
    'Chronic cholestasis': [
        'itching', 'vomiting', 'yellowish_skin', 'nausea',
        'loss_of_appetite', 'abdominal_pain', 'yellowing_of_eyes'
    ],
    'Drug Reaction': [
        'itching', 'skin_rash', 'stomach_pain', 'burning_micturition', 'spotting_urination'
    ],
    'Peptic ulcer disease': [
        'vomiting', 'indigestion', 'loss_of_appetite', 'abdominal_pain',
        'passage_of_gases', 'internal_itching'
    ],
    'AIDS': [
        'muscle_wasting', 'patches_in_throat', 'high_fever',
        'extra_marital_contacts', 'fatigue', 'weight_loss'
    ],
    'Diabetes': [
        'fatigue', 'weight_loss', 'restlessness', 'lethargy', 'irregular_sugar_level',
        'blurred_and_distorted_vision', 'obesity', 'excessive_hunger',
        'increased_appetite', 'polyuria'
    ],
    'Gastroenteritis': [
        'vomiting', 'sunken_eyes', 'dehydration', 'diarrhoea', 'stomach_pain'
    ],
    'Bronchial Asthma': [
        'fatigue', 'cough', 'high_fever', 'breathlessness', 'family_history', 'mucoid_sputum'
    ],
    'Hypertension': [
        'headache', 'chest_pain', 'dizziness', 'loss_of_balance', 'lack_of_concentration'
    ],
    'Migraine': [
        'acidity', 'indigestion', 'headache', 'blurred_and_distorted_vision',
        'excessive_hunger', 'stiff_neck', 'depression', 'irritability', 'visual_disturbances'
    ],
    'Cervical spondylosis': [
        'back_pain', 'weakness_in_limbs', 'neck_pain', 'dizziness', 'loss_of_balance'
    ],
    'Paralysis (brain hemorrhage)': [
        'vomiting', 'headache', 'weakness_of_one_body_side',
        'altered_sensorium', 'slurred_speech'
    ],
    'Jaundice': [
        'itching', 'vomiting', 'fatigue', 'weight_loss', 'high_fever',
        'yellowish_skin', 'dark_urine', 'abdominal_pain'
    ],
    'Malaria': [
        'chills', 'vomiting', 'high_fever', 'sweating', 'headache',
        'nausea', 'diarrhoea', 'muscle_pain'
    ],
    'Chicken pox': [
        'itching', 'skin_rash', 'fatigue', 'lethargy', 'high_fever', 'headache',
        'loss_of_appetite', 'mild_fever', 'swelled_lymph_nodes', 'malaise', 'red_spots_over_body'
    ],
    'Dengue': [
        'skin_rash', 'chills', 'joint_pain', 'vomiting', 'fatigue', 'high_fever',
        'headache', 'nausea', 'loss_of_appetite', 'pain_behind_the_eyes',
        'back_pain', 'malaise', 'muscle_pain', 'red_spots_over_body'
    ],
    'Typhoid': [
        'chills', 'vomiting', 'fatigue', 'high_fever', 'headache', 'nausea',
        'constipation', 'abdominal_pain', 'diarrhoea', 'toxic_look', 'belly_pain'
    ],
    'Hepatitis A': [
        'joint_pain', 'vomiting', 'yellowish_skin', 'dark_urine', 'nausea',
        'loss_of_appetite', 'abdominal_pain', 'diarrhoea', 'mild_fever',
        'yellowing_of_eyes', 'muscle_pain'
    ],
    'Hepatitis B': [
        'itching', 'fatigue', 'lethargy', 'yellowish_skin', 'dark_urine',
        'loss_of_appetite', 'abdominal_pain', 'yellow_urine', 'yellowing_of_eyes',
        'malaise', 'receiving_blood_transfusion', 'receiving_unsterile_injections'
    ],
    'Hepatitis C': [
        'fatigue', 'yellowish_skin', 'nausea', 'loss_of_appetite',
        'family_history', 'yellowing_of_eyes'
    ],
    'Hepatitis D': [
        'joint_pain', 'vomiting', 'fatigue', 'yellowish_skin', 'dark_urine',
        'nausea', 'loss_of_appetite', 'yellowing_of_eyes'
    ],
    'Hepatitis E': [
        'joint_pain', 'vomiting', 'fatigue', 'high_fever', 'yellowish_skin',
        'dark_urine', 'nausea', 'loss_of_appetite', 'abdominal_pain',
        'yellowing_of_eyes', 'acute_liver_failure', 'coma', 'stomach_bleeding'
    ],
    'Alcoholic hepatitis': [
        'vomiting', 'yellowish_skin', 'abdominal_pain', 'swelling_of_stomach',
        'distention_of_abdomen', 'history_of_alcohol_consumption', 'fluid_overload'
    ],
    'Tuberculosis': [
        'chills', 'vomiting', 'fatigue', 'weight_loss', 'cough', 'high_fever',
        'breathlessness', 'sweating', 'loss_of_appetite', 'mild_fever',
        'yellowing_of_eyes', 'phlegm', 'blood_in_sputum', 'malaise'
    ],
    'Common Cold': [
        'continuous_sneezing', 'chills', 'fatigue', 'cough', 'high_fever', 'headache',
        'swelled_lymph_nodes', 'malaise', 'phlegm', 'runny_nose', 'congestion',
        'chest_pain', 'throat_irritation', 'redness_of_eyes', 'sinus_pressure',
        'loss_of_smell', 'muscle_pain'
    ],
    'Pneumonia': [
        'chills', 'fatigue', 'cough', 'high_fever', 'breathlessness', 'sweating',
        'malaise', 'phlegm', 'chest_pain', 'fast_heart_rate', 'rusty_sputum'
    ],
    'Dimorphic hemmorhoids (piles)': [
        'constipation', 'pain_during_bowel_movements', 'pain_in_anal_region',
        'bloody_stool', 'irritation_in_anus'
    ],
    'Heart attack': [
        'vomiting', 'breathlessness', 'sweating', 'chest_pain', 'fast_heart_rate'
    ],
    'Varicose veins': [
        'fatigue', 'cramps', 'bruising', 'obesity', 'swollen_legs',
        'swollen_blood_vessels', 'prominent_veins_on_calf'
    ],
    'Hypothyroidism': [
        'fatigue', 'weight_gain', 'cold_hands_and_feets', 'mood_swings', 'lethargy',
        'dizziness', 'puffy_face_and_eyes', 'enlarged_thyroid', 'brittle_nails',
        'swollen_extremities', 'depression', 'irritability', 'abnormal_menstruation'
    ],
    'Hyperthyroidism': [
        'fatigue', 'mood_swings', 'weight_loss', 'restlessness', 'sweating',
        'diarrhoea', 'fast_heart_rate', 'excessive_hunger', 'muscle_weakness',
        'irritability', 'abnormal_menstruation'
    ],
    'Hypoglycemia': [
        'fatigue', 'anxiety', 'cold_hands_and_feets', 'sweating', 'headache',
        'nausea', 'blurred_and_distorted_vision', 'palpitations',
        'excessive_hunger', 'slurred_speech', 'drying_and_tingling_lips'
    ],
    'Osteoarthritis': [
        'joint_pain', 'neck_pain', 'knee_pain', 'hip_joint_pain',
        'swelling_joints', 'painful_walking'
    ],
    'Arthritis': [
        'muscle_weakness', 'stiff_neck', 'swelling_joints',
        'movement_stiffness', 'loss_of_balance'
    ],
    '(vertigo) Paroxysmal Positional Vertigo': [
        'vomiting', 'headache', 'nausea', 'spinning_movements',
        'loss_of_balance', 'unsteadiness'
    ],
    'Acne': [
        'skin_rash', 'pus_filled_pimples', 'blackheads', 'scurring'
    ],
    'Urinary tract infection': [
        'burning_micturition', 'bladder_discomfort',
        'foul_smell_of_urine', 'continuous_feel_of_urine'
    ],
    'Psoriasis': [
        'skin_rash', 'joint_pain', 'skin_peeling', 'silver_like_dusting',
        'small_dents_in_nails', 'inflammatory_nails'
    ],
    'Impetigo': [
        'skin_rash', 'high_fever', 'blister', 'red_sore_around_nose', 'yellow_crust_ooze'
    ],
}

# ─── Risk Level Map ───────────────────────────────────────────────────────────

RISK_LEVELS = {
    'Fungal infection': 'Low',
    'Allergy': 'Low',
    'GERD': 'Low',
    'Chronic cholestasis': 'Moderate',
    'Drug Reaction': 'Moderate',
    'Peptic ulcer disease': 'Moderate',
    'AIDS': 'High',
    'Diabetes': 'Moderate',
    'Gastroenteritis': 'Moderate',
    'Bronchial Asthma': 'Moderate',
    'Hypertension': 'Moderate',
    'Migraine': 'Low',
    'Cervical spondylosis': 'Low',
    'Paralysis (brain hemorrhage)': 'High',
    'Jaundice': 'Moderate',
    'Malaria': 'High',
    'Chicken pox': 'Low',
    'Dengue': 'High',
    'Typhoid': 'Moderate',
    'Hepatitis A': 'Moderate',
    'Hepatitis B': 'Moderate',
    'Hepatitis C': 'Moderate',
    'Hepatitis D': 'High',
    'Hepatitis E': 'High',
    'Alcoholic hepatitis': 'High',
    'Tuberculosis': 'High',
    'Common Cold': 'Low',
    'Pneumonia': 'High',
    'Dimorphic hemmorhoids (piles)': 'Low',
    'Heart attack': 'High',
    'Varicose veins': 'Low',
    'Hypothyroidism': 'Low',
    'Hyperthyroidism': 'Moderate',
    'Hypoglycemia': 'Moderate',
    'Osteoarthritis': 'Low',
    'Arthritis': 'Low',
    '(vertigo) Paroxysmal Positional Vertigo': 'Low',
    'Acne': 'Low',
    'Urinary tract infection': 'Low',
    'Psoriasis': 'Low',
    'Impetigo': 'Low',
}

# ─── Precaution Map ───────────────────────────────────────────────────────────

PRECAUTIONS = {
    'Fungal infection': ['Keep skin clean and dry', 'Use antifungal cream', 'Avoid sharing personal items', 'Wear breathable clothing'],
    'Allergy': ['Avoid allergens', 'Take antihistamines', 'Keep windows closed during high pollen season', 'Consult an allergist'],
    'GERD': ['Avoid spicy foods', 'Eat smaller meals', 'Don\'t lie down after eating', 'Elevate head while sleeping'],
    'Chronic cholestasis': ['Avoid alcohol', 'Follow a low-fat diet', 'Take vitamin supplements', 'Regular liver function tests'],
    'Drug Reaction': ['Stop the offending drug immediately', 'Consult a doctor urgently', 'Take antihistamines', 'Monitor symptoms closely'],
    'Peptic ulcer disease': ['Avoid NSAIDs', 'Eat regular meals', 'Avoid spicy and acidic foods', 'Take prescribed antacids'],
    'AIDS': ['Practice safe sex', 'Take antiretroviral therapy', 'Regular CD4 count monitoring', 'Maintain healthy immune system'],
    'Diabetes': ['Monitor blood sugar regularly', 'Follow diabetic diet', 'Exercise regularly', 'Take prescribed medication'],
    'Gastroenteritis': ['Stay hydrated', 'Eat bland foods', 'Rest', 'Wash hands frequently'],
    'Bronchial Asthma': ['Avoid triggers', 'Carry inhaler', 'Avoid smoking', 'Monitor peak flow'],
    'Hypertension': ['Reduce salt intake', 'Exercise regularly', 'Monitor blood pressure', 'Limit alcohol'],
    'Migraine': ['Identify and avoid triggers', 'Rest in dark quiet room', 'Apply cold compress', 'Stay hydrated'],
    'Cervical spondylosis': ['Maintain good posture', 'Neck exercises', 'Use ergonomic pillow', 'Avoid heavy lifting'],
    'Paralysis (brain hemorrhage)': ['Seek emergency care immediately', 'Call emergency services', 'Do not give food or water', 'Keep patient still'],
    'Jaundice': ['Rest completely', 'Stay hydrated', 'Avoid alcohol', 'Eat easily digestible foods'],
    'Malaria': ['Take antimalarial drugs', 'Use mosquito nets', 'Apply mosquito repellent', 'Seek immediate medical care'],
    'Chicken pox': ['Avoid scratching', 'Apply calamine lotion', 'Stay isolated', 'Take antiviral medication if prescribed'],
    'Dengue': ['Rest completely', 'Stay hydrated', 'Monitor platelet count', 'Avoid aspirin'],
    'Typhoid': ['Complete antibiotic course', 'Drink boiled water', 'Eat well-cooked food', 'Rest'],
    'Hepatitis A': ['Vaccination', 'Good sanitation', 'Avoid raw shellfish', 'Rest and hydration'],
    'Hepatitis B': ['Vaccination', 'Safe sex practices', 'Don\'t share needles', 'Regular monitoring'],
    'Hepatitis C': ['Antiviral therapy', 'Avoid alcohol', 'Regular liver monitoring', 'No sharing of needles'],
    'Hepatitis D': ['Hepatitis B vaccination (prevents D)', 'Avoid sharing needles', 'Safe sex', 'Regular monitoring'],
    'Hepatitis E': ['Drink clean water', 'Good hygiene', 'Avoid raw meat', 'Seek immediate care'],
    'Alcoholic hepatitis': ['Stop alcohol immediately', 'Nutritional support', 'Medical supervision', 'Liver function monitoring'],
    'Tuberculosis': ['Complete 6-month antibiotic course', 'Respiratory isolation', 'Good ventilation', 'Nutritional support'],
    'Common Cold': ['Rest', 'Stay hydrated', 'Use steam inhalation', 'Vitamin C intake'],
    'Pneumonia': ['Complete antibiotic course', 'Rest', 'Stay hydrated', 'Deep breathing exercises'],
    'Dimorphic hemmorhoids (piles)': ['High fiber diet', 'Stay hydrated', 'Avoid straining', 'Sitz baths'],
    'Heart attack': ['Call emergency services immediately', 'Chew aspirin if not allergic', 'Rest', 'Do not drive yourself'],
    'Varicose veins': ['Elevate legs', 'Wear compression stockings', 'Exercise regularly', 'Avoid prolonged standing'],
    'Hypothyroidism': ['Take prescribed thyroid hormone', 'Regular TSH monitoring', 'Balanced diet', 'Exercise'],
    'Hyperthyroidism': ['Take prescribed antithyroid drugs', 'Regular thyroid monitoring', 'Avoid iodine-rich foods', 'Stress management'],
    'Hypoglycemia': ['Eat regular meals', 'Carry fast-acting sugar', 'Monitor blood glucose', 'Avoid skipping meals'],
    'Osteoarthritis': ['Low-impact exercise', 'Weight management', 'Heat and cold therapy', 'Pain medication as prescribed'],
    'Arthritis': ['Physical therapy', 'Anti-inflammatory medication', 'Joint protection techniques', 'Regular exercise'],
    '(vertigo) Paroxysmal Positional Vertigo': ['Epley maneuver', 'Avoid sudden head movements', 'Balance exercises', 'Consult ENT specialist'],
    'Acne': ['Gentle face washing', 'Avoid oily cosmetics', 'Topical retinoids', 'Consult dermatologist'],
    'Urinary tract infection': ['Drink plenty of water', 'Complete antibiotic course', 'Urinate frequently', 'Maintain hygiene'],
    'Psoriasis': ['Moisturize skin', 'Avoid triggers', 'Topical corticosteroids', 'Phototherapy as prescribed'],
    'Impetigo': ['Antibiotic treatment', 'Keep area clean', 'Avoid touching sores', 'Isolate to prevent spread'],
}


# ─── Generate Training Data ───────────────────────────────────────────────────

def generate_training_data():
    """Generate binary symptom feature matrix for all diseases in pure Python."""
    symptom_index = {s: i for i, s in enumerate(ALL_SYMPTOMS)}
    X, y = [], []
    rng = random.Random(42)

    for disease, symptoms in DISEASE_SYMPTOMS.items():
        valid_symptoms = [s for s in symptoms if s in symptom_index]
        num_symptoms = len(valid_symptoms)

        # Generate 40 samples per disease with slight variation
        for _ in range(40):
            row = [0] * len(ALL_SYMPTOMS)
            # Always include at least 50% of symptoms
            min_inc = max(1, num_symptoms // 2)
            n_include = rng.randint(min_inc, num_symptoms) if num_symptoms > min_inc else num_symptoms
            
            chosen = rng.sample(valid_symptoms, min(n_include, num_symptoms))
            for s in chosen:
                row[symptom_index[s]] = 1
            X.append(row)
            y.append(disease)

    return X, y


def train_and_save_models():
    """Train all pure Python models and save to disk as JSON."""
    models_dir = os.path.join(os.path.dirname(__file__), 'models')
    os.makedirs(models_dir, exist_ok=True)

    print("[ML] Generating training data...")
    X, y = generate_training_data()
    print(f"[ML] Dataset: {len(X)} samples, {len(X[0])} features, {len(set(y))} classes")

    # Simple train-test split (80/20) using seed
    rng = random.Random(42)
    indices = list(range(len(X)))
    rng.shuffle(indices)

    split_idx = int(0.8 * len(X))
    train_indices = indices[:split_idx]
    test_indices = indices[split_idx:]

    X_train = [X[i] for i in train_indices]
    y_train = [y[i] for i in train_indices]
    X_test = [X[i] for i in test_indices]
    y_test = [y[i] for i in test_indices]

    results = {}

    # ── Random Forest ────────────────────────────────────────────────
    print("\n[ML] Training Random Forest...")
    rf = PureRandomForest(n_estimators=15, max_depth=12)
    rf.fit(X_train, y_train)
    rf_preds = rf.predict(X_test)
    rf_acc = sum(1 for p, t in zip(rf_preds, y_test) if p == t) / len(y_test)
    print(f"    Accuracy: {rf_acc:.4f}")
    results['random_forest'] = rf_acc

    # ── Decision Tree ────────────────────────────────────────────────
    print("[ML] Training Decision Tree...")
    dt = PureDecisionTree(max_depth=12)
    dt.fit(X_train, y_train)
    dt_preds = dt.predict(X_test)
    dt_acc = sum(1 for p, t in zip(dt_preds, y_test) if p == t) / len(y_test)
    print(f"    Accuracy: {dt_acc:.4f}")
    results['decision_tree'] = dt_acc

    # ── Naive Bayes ──────────────────────────────────────────────────
    print("[ML] Training Naive Bayes...")
    nb = PureNaiveBayes()
    nb.fit(X_train, y_train)
    nb_preds = nb.predict(X_test)
    nb_acc = sum(1 for p, t in zip(nb_preds, y_test) if p == t) / len(y_test)
    print(f"    Accuracy: {nb_acc:.4f}")
    results['naive_bayes'] = nb_acc

    # Save all models as JSON
    with open(os.path.join(models_dir, 'random_forest_model.json'), 'w') as f:
        json.dump(rf.to_dict(), f)
    with open(os.path.join(models_dir, 'decision_tree_model.json'), 'w') as f:
        json.dump(dt.to_dict(), f)
    with open(os.path.join(models_dir, 'naive_bayes_model.json'), 'w') as f:
        json.dump(nb.to_dict(), f)

    # Save symptom list and metadata
    meta = {
        'all_symptoms': ALL_SYMPTOMS,
        'disease_symptoms': DISEASE_SYMPTOMS,
        'risk_levels': RISK_LEVELS,
        'precautions': PRECAUTIONS,
        'model_accuracies': results,
        'best_model': max(results, key=results.get)
    }
    with open(os.path.join(models_dir, 'metadata.json'), 'w') as f:
        json.dump(meta, f, indent=2)

    print(f"\n[ML] Training complete! Best model: {meta['best_model']} ({max(results.values()):.4f})")
    print(f"[ML] Models saved to: {models_dir}")
    return results


if __name__ == '__main__':
    train_and_save_models()
