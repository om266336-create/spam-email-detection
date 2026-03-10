from flask import Flask, render_template, request, jsonify
import joblib
import string
import re
import os
import json
import nltk
from nltk.corpus import stopwords

import database

app = Flask(__name__)

# Initialize database
database.init_db()

# Load model and vectorizer
model = joblib.load('models/naive_bayes_model.pkl')
vectorizer = joblib.load('models/tfidf_vectorizer.pkl')

nltk.download('stopwords', quiet=True)
stop_words = set(stopwords.words('english'))

HISTORY_FILE = 'email_history.json'

def migrate_data():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r') as f:
                history = json.load(f)
            
            # Check if database is empty or needs data
            spam_count, ham_count, total = database.get_counts()
            if total == 0:
                print(f"Migrating {len(history)} records from {HISTORY_FILE} to SQLite.")
                for record in history:
                    database.save_record(
                        record.get('message', ''),
                        record.get('label', ''),
                        record.get('category', 'N/A'),
                        record.get('probability', 0.0)
                    )
                # Keep JSON as backup for now? Or rename it?
                # os.rename(HISTORY_FILE, HISTORY_FILE + '.bak')
        except Exception as e:
            print(f"Migration error: {e}")

# Call migration once on startup
migrate_data()

# ─── Shortened URL Providers ────────────────────────────────────────────────
SHORTENERS = {
    'bit.ly', 'tinyurl.com', 'goo.gl', 't.co', 'ow.ly', 'is.gd',
    'buff.ly', 'adf.ly', 'short.link', 'cutt.ly', 'rb.gy', 'clck.ru',
    'shorturl.at'
}

# ─── Spam Category Keywords ──────────────────────────────────────────────────
CATEGORIES = {
    'Lottery Scam':    ['winner', 'lottery', 'prize', 'congratulations', 'claim', 'reward', 'selected', 'lucky', 'jackpot'],
    'Financial Fraud': ['loan', 'bank', 'credit', 'investment', 'transfer', 'million', 'fund', 'account', 'urgent', 'wire'],
    'Pharmacy Spam':   ['pills', 'medication', 'pharmacy', 'prescription', 'drugs', 'viagra', 'cialis', 'weight loss', 'supplement'],
    'Promotion':       ['deal', 'offer', 'discount', 'sale', 'limited time', 'buy now', 'order', 'shop', 'coupon', 'free shipping'],
    'Phishing':        ['verify', 'update your', 'confirm', 'suspended', 'unusual activity', 'log in', 'click here', 'your account', 'password'],
}

# ─── Helpers ─────────────────────────────────────────────────────────────────

def load_history():
    return database.get_history()

def save_history(record):
    database.save_record(
        record.get('message', ''),
        record.get('label', ''),
        record.get('category', 'N/A'),
        record.get('probability', 0.0)
    )

def preprocess_text(text):
    text = text.lower()
    text = "".join([c for c in text if c not in string.punctuation])
    words = [w for w in text.split() if w not in stop_words]
    return " ".join(words)

def extract_spam_words(text):
    feature_names = vectorizer.get_feature_names_out()
    import pandas as pd
    clean_words = preprocess_text(text).split()
    result = []
    for word in clean_words:
        if word in feature_names:
            idx = int(pd.Index(feature_names).get_loc(word))
            if model.feature_log_prob_[1][idx] > model.feature_log_prob_[0][idx]:
                result.append(word)
    return list(set(result))

# ─── URL Analysis ─────────────────────────────────────────────────────────────

URL_REGEX = re.compile(
    r'https?://[^\s<>"{}|\\^`\[\]]+'
    r'|www\.[^\s<>"{}|\\^`\[\]]+',
    re.IGNORECASE
)
IP_REGEX = re.compile(r'\d{1,3}(?:\.\d{1,3}){3}')

def analyze_urls(text):
    """Return list of URL analysis dicts."""
    urls = URL_REGEX.findall(text)
    results = []
    for url in urls:
        info = {'url': url, 'flags': []}
        domain = re.sub(r'^https?://', '', url).split('/')[0].lower()

        if IP_REGEX.match(domain):
            info['flags'].append('IP-based link')
        if any(s in domain for s in SHORTENERS):
            info['flags'].append('Shortened URL')
        if any(c in domain for c in ['@', '%', '--', '..']):
            info['flags'].append('Suspicious characters')
        if domain.count('.') > 4:
            info['flags'].append('Too many subdomains')

        # Common TLD abuse
        SUSPICIOUS_TLDS = ['.xyz', '.top', '.click', '.loan', '.work', '.gq', '.ml', '.cf', '.ga', '.tk']
        if any(domain.endswith(t) for t in SUSPICIOUS_TLDS):
            info['flags'].append('Suspicious TLD')

        info['suspicious'] = len(info['flags']) > 0
        results.append(info)
    return results

# ─── Category Classification ──────────────────────────────────────────────────

def classify_category(text):
    """Classify the spam type based on keyword matching."""
    text_lower = text.lower()
    scores = {}
    for category, keywords in CATEGORIES.items():
        scores[category] = sum(1 for kw in keywords if kw in text_lower)
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else 'General Spam'

# ─── Malicious Attachments / Threat Keywords ────────────────────────────────

def has_malicious_indicators(text):
    text_lower = text.lower()
    # Check for direct high-risk keywords
    high_risk_keywords = ['.exe', 'suspicious pdf', '.zip']
    return any(keyword in text_lower for keyword in high_risk_keywords)

# ─── Threat Level ─────────────────────────────────────────────────────────────

def get_threat_level(prediction, spam_prob, url_results, category, text):
    """Compute final threat: Safe / Spam / Phishing."""
    has_suspicious_urls = any(u['suspicious'] for u in url_results)
    if has_malicious_indicators(text) or has_suspicious_urls or category == 'Phishing' or spam_prob >= 95:
        return 'Phishing'
    if prediction == 0:
        return 'Safe'
    return 'Spam'

# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route('/')
def home():
    spam_count, ham_count, total = database.get_counts()
    return render_template('index.html', spam_count=spam_count, ham_count=ham_count, total=total)

@app.route('/predict', methods=['POST'])
def predict():
    data = request.json
    message = data.get('message', '').strip()
    if not message:
        return jsonify({'error': 'Message is empty'})

    clean_msg = preprocess_text(message)
    vectorized = vectorizer.transform([clean_msg])
    prediction = model.predict(vectorized)[0]
    probability = model.predict_proba(vectorized)[0]
    spam_prob = round(probability[1] * 100, 2)

    spam_words = extract_spam_words(message) if prediction == 1 else []
    url_results = analyze_urls(message)
    category = classify_category(message) if prediction == 1 else 'N/A'
    threat = get_threat_level(prediction, spam_prob, url_results, category, message)

    label = threat  # Guaranteed to be Safe, Spam, or Phishing based on threat evaluator
    if label == 'Phishing' and category == 'N/A':
        category = 'Phishing'

    record = {
        'message': message[:120] + '...' if len(message) > 120 else message,
        'label': label,
        'category': category,
        'probability': spam_prob,
    }
    save_history(record)

    return jsonify({
        'prediction': label,          # Safe | Spam | Phishing
        'probability': spam_prob,
        'category': category,          # Lottery Scam | Financial Fraud | ...
        'spam_words': spam_words,
        'urls': url_results,
    })

if __name__ == '__main__':
    app.run(debug=True)
