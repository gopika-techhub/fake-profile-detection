import unittest
import os
import sqlite3
import pandas as pd
from app import app, get_db_connection

class FakeProfileTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        app.config['UPLOAD_FOLDER'] = 'static/uploads_test'
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        self.app = app.test_client()

    def tearDown(self):
        # Cleanup
        if os.path.exists(app.config['UPLOAD_FOLDER']):
            for f in os.listdir(app.config['UPLOAD_FOLDER']):
                try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], f))
                except: pass
            os.rmdir(app.config['UPLOAD_FOLDER'])

    # TC1: Detect Genuine
    def test_detect_genuine(self):
        # High quality profile input
        response = self.app.post('/detect', data=dict(
            username="test_gen",
            bio_length="150",
            num_posts="500",
            avg_post_length="120",
            num_friends="400",
            activity_freq="1.5",
            linguistic_score="0.8",
            network_density="0.5"
        ), follow_redirects=True)
        self.assertIn(b'Genuine', response.data)
        self.assertIn(b'Confidence', response.data)

    # TC2: Detect Fake (Bot-like)
    def test_detect_fake(self):
        # Low quality/bot profile
        response = self.app.post('/detect', data=dict(
            username="test_bot",
            bio_length="5",
            num_posts="2",
            avg_post_length="10",
            num_friends="5",
            activity_freq="0.01",
            linguistic_score="0.1",
            network_density="0.01"
        ), follow_redirects=True)
        self.assertIn(b'Fake', response.data)
        
    # TC3: Batch Upload
    def test_batch_upload(self):
        filename = 'test_batch.csv'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        # Create CSV
        df = pd.DataFrame([{
            'username': 'u1', 'bio_length': 100, 'num_posts': 200, 'avg_post_length': 100,
            'num_friends': 200, 'activity_freq': 1.0, 'linguistic_score': 0.9, 'network_density': 0.5
        }])
        df.to_csv(filepath, index=False)
        
        with open(filepath, 'rb') as f:
            response = self.app.post('/upload_batch', data={'file': (f, filename)}, follow_redirects=True)
            
        self.assertIn(b'Batch Analysis Results', response.data)
        self.assertIn(b'u1', response.data)

    # TC5: API Fetch Simulation
    def test_api_fetch(self):
        # We seeded 'john_doe' in init_db logic
        response = self.app.post('/detect', data={'fetch_username': 'john_doe'}, follow_redirects=True)
        self.assertIn(b'fetched successfully', response.data)
        # Should prefill value
        self.assertIn(b'value="120"', response.data) # bio_length of john_doe

if __name__ == '__main__':
    unittest.main()
