import pandas as pd
import numpy as np
import urllib.request
import zipfile
import os
import io
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import nltk
from nltk.corpus import stopwords
import string

# Ensure the output directories exist
os.makedirs('models', exist_ok=True)
os.makedirs('static/images', exist_ok=True)

# 1. Download Dataset
print("Dataset not found. Downloading SMS Spam Collection...")
url = "https://archive.ics.uci.edu/ml/machine-learning-databases/00228/smsspamcollection.zip"
response = urllib.request.urlopen(url)
zip_ref = zipfile.ZipFile(io.BytesIO(response.read()))
zip_ref.extractall(".")
zip_ref.close()

# 2. Load Dataset
print("Loading dataset...")
df = pd.read_csv("SMSSpamCollection", sep='\t', header=None, names=['label', 'message'])
df['label'] = df['label'].map({'ham': 0, 'spam': 1})

# 3. Preprocessing
print("Downloading NLTK stopwords...")
nltk.download('stopwords')
stop_words = set(stopwords.words('english'))

def preprocess_text(text):
    # Lowercase
    text = text.lower()
    # Remove punctuation
    text = "".join([char for char in text if char not in string.punctuation])
    # Tokenization and remove stopwords
    words = text.split()
    words = [word for word in words if word not in stop_words]
    return " ".join(words)

print("Preprocessing text...")
df['clean_message'] = df['message'].apply(preprocess_text)

# 4. TF-IDF Vectorization
print("Vectorizing text...")
vectorizer = TfidfVectorizer(max_features=3000)
X = vectorizer.fit_transform(df['clean_message']).toarray()
y = df['label']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 5. Model Training & Comparison
models = {
    'Naive Bayes': MultinomialNB(),
    'Logistic Regression': LogisticRegression(max_iter=1000),
    'SVM': SVC(probability=True),
    'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42)
}

results = {}

print("\n--- Model Evaluation ---\n")
for name, model in models.items():
    print(f"Training {name}...")
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    
    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred)
    recall = recall_score(y_test, y_pred)
    cm = confusion_matrix(y_test, y_pred)
    
    results[name] = {
        'model': model,
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'cm': cm
    }
    
    print(f"Algorithm: {name}")
    print(f"Accuracy: {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall: {recall:.4f}")
    print("-" * 25)
    
    # Plot Confusion Matrix
    plt.figure(figsize=(5,4))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=['Ham', 'Spam'], yticklabels=['Ham', 'Spam'])
    plt.title(f'{name} Confusion Matrix')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig(f'static/images/cm_{name.replace(" ", "_").lower()}.png')
    plt.close()

# 6. Save Best Model
# We'll save Naive Bayes as the primary model as requested (easy & accurate)
best_model = results['Naive Bayes']['model']
joblib.dump(best_model, 'models/naive_bayes_model.pkl')
joblib.dump(vectorizer, 'models/tfidf_vectorizer.pkl')

print("\nModels and vectorizer saved successfully to 'models/' directory.")
print("Confusion matrix plots saved to 'static/images/'.")
