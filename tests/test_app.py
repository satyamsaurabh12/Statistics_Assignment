import unittest
import json
import tempfile
import os
from app import app, init_db

class CourtDataFetcherTestCase(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures"""
        self.db_fd, app.config['DATABASE'] = tempfile.mkstemp()
        app.config['TESTING'] = True
        self.app = app.test_client()
        
        with app.app_context():
            init_db()
    
    def tearDown(self):
        """Clean up after tests"""
        os.close(self.db_fd)
        os.unlink(app.config['DATABASE'])
    
    def test_index_page(self):
        """Test that index page loads correctly"""
        rv = self.app.get('/')
        self.assertEqual(rv.status_code, 200)
        self.assertIn(b'Court Data Fetcher', rv.data)
        self.assertIn(b'Search Court Cases', rv.data)
    
    def test_api_states_endpoint(self):
        """Test states API endpoint"""
        rv = self.app.get('/api/states')
        self.assertEqual(rv.status_code, 200)
        # Should return JSON data
        data = json.loads(rv.data)
        self.assertIsInstance(data, list)
    
    def test_query_history_page(self):
        """Test query history page"""
        rv = self.app.get('/query-history')
        self.assertEqual(rv.status_code, 200)
        self.assertIn(b'Query History', rv.data)
    
    def test_search_missing_parameters(self):
        """Test search with missing required parameters"""
        rv = self.app.post('/search', data={
            'case_number': '123'
            # Missing other required fields
        })
        # Should redirect back to index with error
        self.assertEqual(rv.status_code, 302)
    
    def test_search_with_parameters(self):
        """Test search with all required parameters"""
        rv = self.app.post('/search', data={
            'state_code': 'HR',
            'district_code': 'HR001',
            'case_number': '123',
            'filing_year': '2023',
            'captcha': 'TEST'
        })
        # Should attempt to process the search
        self.assertIn(rv.status_code, [200, 302])
    
    def test_api_captcha_endpoint(self):
        """Test CAPTCHA API endpoint"""
        rv = self.app.get('/api/captcha')
        self.assertEqual(rv.status_code, 200)
        data = json.loads(rv.data)
        # Should return JSON with captcha_image key
        self.assertIn('captcha_image', data)

if __name__ == '__main__':
    unittest.main()