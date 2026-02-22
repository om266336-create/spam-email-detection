# SpamShield AI – Spam Email Detection System

A full-stack AI-powered web application that classifies emails as **Spam**, **Phishing**, or **Safe** using Machine Learning and NLP.

## Features
- 🤖 **4 ML Algorithms compared**: Naive Bayes, Logistic Regression, SVM, Random Forest
- 🎯 **98.1% Accuracy** using Naive Bayes on the SMS Spam Collection dataset
- 🐟 **3-Level Threat Verdict**: Safe | Spam | Phishing
- 🏷️ **5 Spam Categories**: Lottery Scam, Financial Fraud, Pharmacy Spam, Promotion, Phishing
- 🔗 **URL Analysis**: Detects IP-based links, shortened URLs, suspicious TLDs
- 🔴 **Spam Word Highlighting**: Visualizes which words influenced the model
- 📊 **Live Spam vs Ham Ratio Chart** on the homepage

## Tech Stack
| Layer      | Technology |
|------------|------------|
| Backend    | Python, Flask |
| ML / NLP   | Scikit-learn, NLTK, TF-IDF |
| Frontend   | HTML, CSS (Glassmorphism), Bootstrap 5, Chart.js |
| Dataset    | SMS Spam Collection (UCI / auto-downloaded) |

## Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/om266336-create/spam-email-detection.git
cd spam-email-detection
```

### 2. Create a virtual environment & install dependencies
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Train the model
```bash
python train_model.py
```
This will automatically download the dataset, train 4 ML models, print comparison metrics, and save the best model to `models/`.

### 4. Run the web application
```bash
python app.py
```
Open your browser at `http://127.0.0.1:5000`

## Project Structure
```
spam-email-detection/
├── app.py               # Flask server & prediction logic
├── train_model.py       # ML training & evaluation script
├── requirements.txt     # Python dependencies
├── templates/
│   └── index.html       # Main web UI
├── static/
│   ├── style.css        # Dark theme + Glassmorphism styles
│   ├── script.js        # Frontend prediction logic
│   └── images/          # Confusion matrix plots (auto-generated)
└── models/              # Saved model files (auto-generated)
```

## Algorithm Comparison

| Algorithm | Accuracy | Precision | Recall |
|---|---|---|---|
| **Naive Bayes** | **98.1%** | **100%** | **85.9%** |
| Logistic Regression | 96.5% | 99.1% | 74.5% |
| SVM | 98.1% | 100% | 85.9% |
| Random Forest | 98.1% | 100% | 85.9% |
