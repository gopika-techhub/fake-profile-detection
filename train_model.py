import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import os

# Create synthetic dataset for Fake Profile Detection
# Features: bio_length, num_posts, avg_post_length, num_friends, activity_freq, linguistic_score, network_density
# Label: 0 (Genuine), 1 (Fake)

def generate_data(n_samples=1000):
    np.random.seed(42)
    
    # Genuine Users (Class 0)
    genuine_n = n_samples // 2
    g_bio = np.random.randint(50, 250, genuine_n)
    g_posts = np.random.randint(100, 2000, genuine_n)
    g_ulen = np.random.randint(50, 300, genuine_n)
    g_friends = np.random.randint(100, 1000, genuine_n)
    g_freq = np.random.uniform(0.5, 3.0, genuine_n)
    g_ling = np.random.uniform(0.6, 1.0, genuine_n) # High quality text
    g_dens = np.random.uniform(0.3, 0.8, genuine_n) # Connected
    
    # Fake Users (Class 1)
    fake_n = n_samples - genuine_n
    f_bio = np.random.randint(0, 50, fake_n)
    f_posts = np.random.randint(0, 50, fake_n)
    f_ulen = np.random.randint(10, 100, fake_n)
    f_friends = np.random.randint(0, 100, fake_n)
    f_freq = np.random.uniform(0.0, 0.2, fake_n) # Low/Spikey
    f_ling = np.random.uniform(0.0, 0.4, fake_n) # Poor quality
    f_dens = np.random.uniform(0.0, 0.2, fake_n) # Sparse
    
    X_genuine = np.column_stack((g_bio, g_posts, g_ulen, g_friends, g_freq, g_ling, g_dens))
    y_genuine = np.zeros(genuine_n)
    
    X_fake = np.column_stack((f_bio, f_posts, f_ulen, f_friends, f_freq, f_ling, f_dens))
    y_fake = np.ones(fake_n)
    
    X = np.concatenate((X_genuine, X_fake))
    y = np.concatenate((y_genuine, y_fake))
    
    return X, y

X, y = generate_data()

# Scaler
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Model
clf = RandomForestClassifier(n_estimators=100, random_state=42)
clf.fit(X_scaled, y)

# Save
if not os.path.exists('models'):
    os.makedirs('models')

joblib.dump(clf, 'models/fake_profile_model.pkl')
joblib.dump(scaler, 'models/scaler.pkl')
print("Model trained and saved.")
