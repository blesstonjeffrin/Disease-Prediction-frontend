"""
Business Logic Layer
Handles: symptom extraction, state-based conversation manager with memory,
         risk classification, precaution recommendations, alert generation.
"""

from ml.predict import (
    extract_symptoms_from_text,
    predict_disease,
    get_all_symptoms,
    get_disease_symptoms,
    models_exist
)

# ─── Translations (English / Tamil) ──────────────────────────────────────────

TRANSLATIONS = {
    'en': {
        'greeting': "Hello! I'm your AI Health Assistant 🏥 I'm here to help you understand your symptoms. Please describe how you're feeling, and I'll do my best to help.",
        'ask_more': "Thank you for sharing that. Could you tell me more? Do you also have any of the following symptoms?",
        'analyzing': "Thank you. I have collected enough information. Analyzing your symptoms now...",
        'prediction_intro': "Based on your symptoms, here is my analysis:",
        'no_symptoms': "I couldn't identify any specific symptoms from your message. Could you please describe your symptoms more clearly? For example: 'I have a headache, fever, and body pain.'",
        'low_risk': "Your risk level appears to be LOW. Please follow the precautions below:",
        'moderate_risk': "⚠️ Your risk level is MODERATE. Please consult a doctor soon.",
        'high_risk': "🚨 Your risk level is HIGH. Immediate medical attention is required!",
        'precautions_header': "Recommended Precautions:",
        'confidence': "Confidence",
        'report_ready': "Your health report is ready for download.",
        'more_symptoms': "Are there any other symptoms you'd like to mention?",
        'generating_report': "Generating your health report...",
        
        # New question translations
        'q_fever_duration': "How many days have you had the fever?",
        'q_fever_severity': "Is your fever high or mild?",
        'q_cough_type': "Is your cough dry or wet?",
        'q_cough_breathing': "Are you experiencing any difficulty breathing?",
        'q_vomiting_frequency': "How frequently are you vomiting?",
        'q_vomiting_dehydration': "Are you experiencing any signs of dehydration, like extreme thirst or dry mouth?",
        'q_check_symptom': "Are you experiencing {}?",
        'q_enough_info': "Thank you. I have collected enough information. Analyzing your symptoms now...",
        'q_post_prediction': "Your analysis is complete. You can download your health report or click 'New Consultation' to start over."
    },
    'ta': {
        'greeting': "வணக்கம்! நான் உங்கள் AI சுகாதார உதவியாளர் 🏥 உங்கள் அறிகுறிகளை புரிந்துகொள்ள உதவுகிறேன். உங்களுக்கு எப்படி உணர்கிறீர்கள் என்று சொல்லுங்கள்.",
        'ask_more': "நன்றி! இன்னும் கொஞ்சம் சொல்ல முடியுமா? கீழ்கண்ட அறிகுறிகள் ஏதாவது இருக்கிறதா?",
        'analyzing': "நன்றி. நான் போதுமான தகவல்களை சேகரித்துவிட்டேன். உங்கள் அறிகுறிகளை பகுப்பாய்வு செய்கிறேன்...",
        'prediction_intro': "உங்கள் அறிகுறிகளின் அடிப்படையில், இதோ என் பகுப்பாய்வு:",
        'no_symptoms': "உங்கள் செய்தியிலிருந்து எந்த அறிகுறிகளையும் கண்டறிய முடியவில்லை. தயவுசெய்து மீண்டும் விளக்கமாக சொல்லுங்கள்.",
        'low_risk': "உங்கள் அபாய நிலை குறைவு (LOW). கீழ்கண்ட முன்னெச்சரிக்கைகளை பின்பற்றுங்கள்:",
        'moderate_risk': "⚠️ உங்கள் அபாய நிலை நடுத்தரம் (MODERATE). விரைவில் மருத்துவரை சந்தியுங்கள்.",
        'high_risk': "🚨 உங்கள் அபாய நிலை அதிகம் (HIGH). உடனடி மருத்துவ கவனிப்பு தேவை!",
        'precautions_header': "பரிந்துரைக்கப்பட்ட முன்னெச்சரிக்கைகள்:",
        'confidence': "நம்பகத்தன்மை",
        'report_ready': "உங்கள் சுகாதார அறிக்கை பதிவிறக்கத்திற்கு தயாராக உள்ளது.",
        'more_symptoms': "வேறு ஏதாவது அறிகுறிகள் சொல்ல விரும்புகிறீர்களா?",
        'generating_report': "உங்கள் சுகாதார அறிக்கை உருவாக்கப்படுகிறது...",
        
        # New question translations
        'q_fever_duration': "உங்களுக்கு காய்ச்சல் எத்தனை நாட்களாக இருக்கிறது?",
        'q_fever_severity': "காய்ச்சல் அதிகமாக இருக்கிறதா அல்லது மிதமாக இருக்கிறதா?",
        'q_cough_type': "உங்களுக்கு இருமல் வறண்டதா அல்லது சளியுடன் கூடியதா?",
        'q_cough_breathing': "சுவாசிப்பதில் ஏதேனும் சிரமம் இருக்கிறதா?",
        'q_vomiting_frequency': "வாந்தி எவ்வளவு அடிக்கடி ஏற்படுகிறது?",
        'q_vomiting_dehydration': "அதிக தாகம் அல்லது வாய் வறட்சி போன்ற நீரிழப்பு அறிகுறிகள் ஏதேனும் இருக்கிறதா?",
        'q_check_symptom': "உங்களுக்கு {} இருக்கிறதா?",
        'q_enough_info': "நன்றி. நான் போதுமான தகவல்களை சேகரித்துவிட்டேன். உங்கள் அறிகுறிகளை பகுப்பாய்வு செய்கிறேன்...",
        'q_post_prediction': "உங்கள் பகுப்பாய்வு முடிந்தது. உங்கள் அறிக்கையைப் பதிவிறக்கலாம் அல்லது புதிய ஆலோசனையைத் தொடங்கலாம்."
    }
}

SYMPTOM_TRANSLATIONS = {
    'ta': {
        'itching': 'அரிப்பு (Itching)',
        'skin_rash': 'தோல் தடிப்பு (Skin rash)',
        'continuous_sneezing': 'தொடர் தும்மல் (Continuous sneezing)',
        'shivering': 'நடுக்கம் (Shivering)',
        'chills': 'குளிர் நடுக்கம் (Chills)',
        'joint_pain': 'மூட்டு வலி (Joint pain)',
        'stomach_pain': 'வயிற்று வலி (Stomach pain)',
        'vomiting': 'வாந்தி (Vomiting)',
        'fatigue': 'சோர்வு (Fatigue)',
        'headache': 'தலைவலி (Headache)',
        'cough': 'இருமல் (Cough)',
        'high_fever': 'அதிக காய்ச்சல் (High fever)',
        'mild_fever': 'மிதமான காய்ச்சல் (Mild fever)',
        'nausea': 'குமட்டல் (Nausea)',
        'loss_of_appetite': 'பசியின்மை (Loss of appetite)',
        'muscle_pain': 'தசையுறு வலி (Muscle pain)',
        'diarrhoea': 'வயிற்றுப்போக்கு (Diarrhoea)',
        'breathlessness': 'மூச்சுத்திணறல் (Breathlessness)',
        'chest_pain': 'நெஞ்சு வலி (Chest pain)',
        'abdominal_pain': 'வயிற்று வலி (Abdominal pain)',
        'body_pain': 'உடல் வலி (Body pain)',
        'fatigue_or_weakness': 'சோர்வு அல்லது பலவீனம் (Fatigue or weakness)'
    }
}

def get_symptom_display_name(symptom, lang='en'):
    if lang == 'ta' and symptom in SYMPTOM_TRANSLATIONS['ta']:
        return SYMPTOM_TRANSLATIONS['ta'][symptom]
    return symptom.replace('_', ' ').title()

def get_translation(key, lang='en'):
    return TRANSLATIONS.get(lang, TRANSLATIONS['en']).get(key, TRANSLATIONS['en'].get(key, key))


# ─── Symptom Memory Manager ──────────────────────────────────────────────────

class SymptomMemoryManager:
    """
    Symptom Memory Manager
    Stores and manages symptoms, their severity, duration, and user responses.
    """
    def __init__(self, memory_dict=None):
        self.memory = memory_dict if memory_dict is not None else {}

    def add_symptom(self, name, severity=None, duration=None, user_response='yes'):
        name_clean = name.strip().lower().replace(' ', '_').replace('-', '_')
        if name_clean not in self.memory:
            self.memory[name_clean] = {
                'name': name_clean,
                'severity': severity,
                'duration': duration,
                'user_response': user_response
            }
        else:
            if severity is not None:
                self.memory[name_clean]['severity'] = severity
            if duration is not None:
                self.memory[name_clean]['duration'] = duration
            if user_response is not None:
                self.memory[name_clean]['user_response'] = user_response

    def mark_negative(self, name):
        name_clean = name.strip().lower().replace(' ', '_').replace('-', '_')
        self.memory[name_clean] = {
            'name': name_clean,
            'user_response': 'no',
            'severity': None,
            'duration': None
        }

    def get_yes_symptoms(self):
        return [item['name'] for item in self.memory.values() if item.get('user_response') == 'yes']

    def get_no_symptoms(self):
        return [item['name'] for item in self.memory.values() if item.get('user_response') == 'no']

    def is_present(self, name):
        name_clean = name.strip().lower().replace(' ', '_').replace('-', '_')
        return name_clean in self.memory and self.memory[name_clean].get('user_response') == 'yes'

    def is_negative(self, name):
        name_clean = name.strip().lower().replace(' ', '_').replace('-', '_')
        return name_clean in self.memory and self.memory[name_clean].get('user_response') == 'no'

    def update_field(self, name, field, value):
        name_clean = name.strip().lower().replace(' ', '_').replace('-', '_')
        if name_clean in self.memory:
            self.memory[name_clean][field] = value

    def to_dict(self):
        return self.memory


# ─── Dynamic Response Parsers ─────────────────────────────────────────────────

def parse_follow_up_response(category, user_message, memory_manager):
    """Parse follow-up answer details and update symptom memory."""
    user_msg_lower = user_message.lower()
    
    if category == 'fever_duration':
        import re
        duration_match = re.search(r'\b(\d+\s*(?:day|week|month|hour|hr|dys|wk)s?)\b', user_msg_lower)
        if duration_match:
            duration = duration_match.group(1)
        else:
            duration = user_message.strip()
        
        for f in ['high_fever', 'mild_fever']:
            if memory_manager.is_present(f):
                memory_manager.update_field(f, 'duration', duration)

    elif category == 'fever_severity':
        if any(w in user_msg_lower for w in ['high', 'severe', 'very hot', '102', '103', '104', 'அதிக', 'அதிகம்']):
            memory_manager.add_symptom('high_fever', severity='high', user_response='yes')
            memory_manager.mark_negative('mild_fever')
        elif any(w in user_msg_lower for w in ['mild', 'low', 'low grade', '99', '100', 'moderate', 'slight', 'மிதமான', 'குறைவான']):
            memory_manager.add_symptom('mild_fever', severity='mild', user_response='yes')
            memory_manager.mark_negative('high_fever')

    elif category == 'cough_type':
        if any(w in user_msg_lower for w in ['dry', 'tickly', 'வறண்ட']):
            memory_manager.update_field('cough', 'severity', 'dry')
        elif any(w in user_msg_lower for w in ['wet', 'productive', 'phlegm', 'sputum', 'mucus', 'சளி']):
            memory_manager.update_field('cough', 'severity', 'wet')

    elif category == 'cough_breathing':
        if any(w in user_msg_lower for w in ['yes', 'yeah', 'yep', 'do', 'have', 'experiencing', 'ஆம்', 'இருக்கிறது']):
            memory_manager.add_symptom('breathlessness', user_response='yes')
        elif any(w in user_msg_lower for w in ['no', 'nah', 'not', 'don\'t', 'normal', 'இல்லை']):
            memory_manager.mark_negative('breathlessness')

    elif category == 'vomiting_frequency':
        memory_manager.update_field('vomiting', 'severity', user_message.strip())

    elif category == 'vomiting_dehydration':
        if any(w in user_msg_lower for w in ['yes', 'yeah', 'yep', 'do', 'have', 'experiencing', 'ஆம்', 'இருக்கிறது']):
            memory_manager.add_symptom('dehydration', user_response='yes')
        elif any(w in user_msg_lower for w in ['no', 'nah', 'not', 'don\'t', 'இல்லை']):
            memory_manager.mark_negative('dehydration')


def parse_check_symptom_response(last_asked_symptom, user_message, memory_manager):
    """Parse response to a generic symptom verification check."""
    if not last_asked_symptom:
        return
    user_msg_lower = user_message.lower()
    
    yes_keywords = ['yes', 'yeah', 'yep', 'do', 'have', 'experiencing', 'y', 'sure', 'ok', 'okay', 'ஆம்', 'இருக்கிறது', 'உண்டு']
    no_keywords = ['no', 'nah', 'not', 'don\'t', 'n', 'never', 'இல்லை']
    
    is_yes = any(w in user_msg_lower for w in yes_keywords)
    is_no = any(w in user_msg_lower for w in no_keywords)
    
    if is_yes and not is_no:
        memory_manager.add_symptom(last_asked_symptom, user_response='yes')
    elif is_no:
        memory_manager.mark_negative(last_asked_symptom)


# ─── Dynamic Recommender ──────────────────────────────────────────────────────

def get_next_relevant_symptom(memory_manager):
    """Dynamically recommend the next most relevant symptom to query based on current matching diseases."""
    from ml.train_model import DISEASE_SYMPTOMS, ALL_SYMPTOMS
    yes_symptoms = memory_manager.get_yes_symptoms()
    
    candidate_diseases = []
    if yes_symptoms:
        for disease, symptoms in DISEASE_SYMPTOMS.items():
            if any(s in symptoms for s in yes_symptoms):
                candidate_diseases.append(disease)
    else:
        candidate_diseases = list(DISEASE_SYMPTOMS.keys())

    freq = {}
    for disease in candidate_diseases:
        for s in DISEASE_SYMPTOMS[disease]:
            if s not in yes_symptoms and not memory_manager.is_negative(s):
                freq[s] = freq.get(s, 0) + 1

    if not freq:
        for s in ALL_SYMPTOMS:
            if s not in yes_symptoms and not memory_manager.is_negative(s):
                return s
        return None

    sorted_symptoms = sorted(freq.items(), key=lambda x: x[1], reverse=True)
    return sorted_symptoms[0][0]


# ─── Risk & Helper Logic ──────────────────────────────────────────────────────

def extract_symptoms(text):
    """Extract symptoms from user text."""
    return extract_symptoms_from_text(text)


def classify_risk(disease, confidence):
    """Classify risk level with alert message."""
    from ml.predict import get_risk_level
    risk = get_risk_level(disease, confidence / 100.0)

    alerts = {
        'Low': {
            'level': 'Low',
            'color': 'success',
            'icon': '✅',
            'message': 'Low risk. Follow the precautions listed below.',
            'alert_type': 'low'
        },
        'Moderate': {
            'level': 'Moderate',
            'color': 'warning',
            'icon': '⚠️',
            'message': 'Moderate risk. Please consult a doctor.',
            'alert_type': 'moderate',
            'popup': 'Please consult a doctor for proper diagnosis and treatment.'
        },
        'High': {
            'level': 'High',
            'color': 'danger',
            'icon': '🚨',
            'message': 'High risk. Immediate medical attention is required!',
            'alert_type': 'high',
            'popup': 'Immediate medical attention is required. Please go to the nearest hospital or call emergency services.'
        }
    }
    return alerts.get(risk, alerts['Moderate'])


# ─── Main Process Message state machine ───────────────────────────────────────

def process_message(user_message, session_data, lang='en'):
    """
    Main State-Based Conversation Manager
    
    Conversation States:
    - State 1: INITIAL_COLLECTION
    - State 2: FOLLOW_UP
    - State 3: SYMPTOM_VERIFICATION
    - State 4: DISEASE_ANALYSIS
    - State 5: PREDICTIONS_RESULT
    - State 6: PRECAUTIONS_RECOMMENDATIONS
    """
    if not models_exist():
        return (
            "⚠️ The ML models have not been trained yet. Please run: "
            "<code>python ml/train_model.py</code> first.",
            session_data,
            None
        )

    # Initialize memory manager
    memory_dict = session_data.get('symptom_memory', {})
    memory_manager = SymptomMemoryManager(memory_dict)
    
    current_state = session_data.get('conversation_state', 'INITIAL_COLLECTION')
    asked_cats = session_data.get('asked_categories', [])
    turn_count = session_data.get('turn_count', 0)
    predicted = session_data.get('predicted', False)
    
    last_cat = session_data.get('last_asked_category')
    last_sym = session_data.get('last_asked_symptom')

    # Parse user message for symptoms
    new_symptoms = extract_symptoms(user_message)
    
    # Check if we were in a post-prediction state
    if current_state in ('PREDICTIONS_RESULT', 'PRECAUTIONS_RECOMMENDATIONS') or predicted:
        if new_symptoms:
            # User provided new symptoms after prediction, let's reset and diagnose again
            current_state = 'FOLLOW_UP'
            predicted = False
            session_data['predicted'] = False
            for s in new_symptoms:
                memory_manager.add_symptom(s, user_response='yes')
        else:
            # Just return post-prediction guidance, avoiding loop
            session_data['symptom_memory'] = memory_manager.to_dict()
            session_data['collected_symptoms'] = memory_manager.get_yes_symptoms()
            return get_translation('q_post_prediction', lang), session_data, None

    # Update turn count
    turn_count += 1
    session_data['turn_count'] = turn_count

    # If we are in FOLLOW_UP state, handle the response to the last asked question
    if current_state == 'FOLLOW_UP' and last_cat:
        if last_cat == 'check_symptom':
            parse_check_symptom_response(last_sym, user_message, memory_manager)
        else:
            parse_follow_up_response(last_cat, user_message, memory_manager)

    # Also add any newly detected symptoms
    for s in new_symptoms:
        memory_manager.add_symptom(s, user_response='yes')

    # Refresh collected symptoms list
    yes_symptoms = memory_manager.get_yes_symptoms()
    session_data['collected_symptoms'] = yes_symptoms

    # State transitions
    if current_state == 'INITIAL_COLLECTION':
        if yes_symptoms:
            current_state = 'FOLLOW_UP'
        else:
            session_data['symptom_memory'] = memory_manager.to_dict()
            return get_translation('no_symptoms', lang), session_data, None

    # Check for missing primary details
    next_cat, next_question = None, None
    
    # Dynamic Primary Symptom Details Check
    # Fever detail checks
    if memory_manager.is_present('high_fever') or memory_manager.is_present('mild_fever'):
        if 'fever_duration' not in asked_cats:
            next_cat = 'fever_duration'
            next_question = get_translation('q_fever_duration', lang)
        elif 'fever_severity' not in asked_cats:
            # Ask if not yet disambiguated
            has_high = memory_manager.is_present('high_fever')
            has_mild = memory_manager.is_present('mild_fever')
            if has_high and has_mild:
                next_cat = 'fever_severity'
                next_question = get_translation('q_fever_severity', lang)

    # Cough detail checks
    if next_cat is None and memory_manager.is_present('cough'):
        if 'cough_type' not in asked_cats:
            next_cat = 'cough_type'
            next_question = get_translation('q_cough_type', lang)
        elif 'cough_breathing' not in asked_cats:
            next_cat = 'cough_breathing'
            next_question = get_translation('q_cough_breathing', lang)

    # Vomiting detail checks
    if next_cat is None and memory_manager.is_present('vomiting'):
        if 'vomiting_frequency' not in asked_cats:
            next_cat = 'vomiting_frequency'
            next_question = get_translation('q_vomiting_frequency', lang)
        elif 'vomiting_dehydration' not in asked_cats:
            next_cat = 'vomiting_dehydration'
            next_question = get_translation('q_vomiting_dehydration', lang)

    N = len(yes_symptoms)
    
    # Trigger prediction conditions:
    # 1. 5 or more symptoms collected
    # 2. 3 or more symptoms and no remaining primary follow-up questions
    # 3. Running out of turns (turn limit)
    is_ready_to_predict = (
        N >= 5 or 
        (N >= 3 and next_cat is None) or 
        (N >= 3 and turn_count >= 5)
    )

    if is_ready_to_predict:
        # Run Disease Prediction
        current_state = 'PREDICTIONS_RESULT'
        result = predict_disease(yes_symptoms)
        
        if result:
            risk_info = classify_risk(result['disease'], result['confidence'])
            result['risk_info'] = risk_info
            
            # Format the output matching the requested template
            intro = get_translation('q_enough_info', lang)
            
            if lang == 'ta':
                response_text = (
                    f"{intro}\n\n"
                    f"உங்கள் அறிகுறிகளின் அடிப்படையில்:\n\n"
                    f"🔍 **நோய்**: {result['disease']}\n"
                    f"📊 **நம்பகத்தன்மை**: {result['confidence']}%\n"
                    f"⚡ **அபாய நிலை**: {risk_info['icon']} {risk_info['level']}\n\n"
                    f"{get_translation('precautions_header', lang)}"
                )
            else:
                response_text = (
                    f"{intro}\n\n"
                    f"Based on your symptoms, here is my analysis:\n\n"
                    f"🔍 **Predicted Disease**: {result['disease']}\n"
                    f"📊 **Confidence**: {result['confidence']}%\n"
                    f"⚡ **Risk Level**: {risk_info['icon']} {risk_info['level']}\n\n"
                    f"**Recommended Precautions:**"
                )
            
            session_data['predicted'] = True
            session_data['conversation_state'] = 'PREDICTIONS_RESULT'
            session_data['last_asked_category'] = None
            session_data['last_asked_symptom'] = None
            session_data['symptom_memory'] = memory_manager.to_dict()
            return response_text, session_data, result

    # If not predicting, ask the next question
    if next_cat is None:
        # Ask about a new relevant symptom to reach the diagnostic threshold
        next_sym = get_next_relevant_symptom(memory_manager)
        if next_sym:
            next_cat = 'check_symptom'
            next_question = get_translation('q_check_symptom', lang).format(get_symptom_display_name(next_sym, lang))
            session_data['last_asked_symptom'] = next_sym
        else:
            # No more relevant symptoms to check, trigger fallback prediction if we have any symptoms
            if N >= 1:
                current_state = 'PREDICTIONS_RESULT'
                result = predict_disease(yes_symptoms)
                if result:
                    risk_info = classify_risk(result['disease'], result['confidence'])
                    result['risk_info'] = risk_info
                    intro = get_translation('q_enough_info', lang)
                    response_text = (
                        f"{intro}\n\n"
                        f"Based on your symptoms, here is my analysis:\n\n"
                        f"🔍 **Predicted Disease**: {result['disease']}\n"
                        f"📊 **Confidence**: {result['confidence']}%\n"
                        f"⚡ **Risk Level**: {risk_info['icon']} {risk_info['level']}"
                    )
                    session_data['predicted'] = True
                    session_data['conversation_state'] = 'PREDICTIONS_RESULT'
                    session_data['symptom_memory'] = memory_manager.to_dict()
                    return response_text, session_data, result
            
            session_data['symptom_memory'] = memory_manager.to_dict()
            return get_translation('no_symptoms', lang), session_data, None

    # Track asked questions to prevent repetitions
    asked_cats.append(next_cat)
    session_data['asked_categories'] = asked_cats
    session_data['last_asked_category'] = next_cat
    session_data['conversation_state'] = current_state
    session_data['symptom_memory'] = memory_manager.to_dict()

    return next_question, session_data, None
