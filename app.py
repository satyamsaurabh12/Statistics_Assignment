from flask import Flask, render_template, request, jsonify, send_file, flash, redirect, url_for
import requests
from bs4 import BeautifulSoup
import sqlite3
import json
import os
import re
from datetime import datetime
import logging
from urllib.parse import urljoin, urlparse
import time
from PIL import Image
import io
import base64

app = Flask(__name__)
app.secret_key = 'court-data-fetcher-secret-key-2024'

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database configuration
DATABASE = 'court_data.db'

class CourtDataFetcher:
    def __init__(self):
        self.base_url = "https://services.ecourts.gov.in/ecourtindia_v6/"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
    def get_states(self):
        """Get list of available states"""
        try:
            response = self.session.get(f"{self.base_url}?p=casestatus")
            soup = BeautifulSoup(response.content, 'html.parser')
            state_select = soup.find('select', {'name': 'state_code'})
            states = []
            if state_select:
                for option in state_select.find_all('option'):
                    if option.get('value'):
                        states.append({
                            'code': option.get('value'),
                            'name': option.text.strip()
                        })
            return states
        except Exception as e:
            logger.error(f"Error fetching states: {e}")
            return []
    
    def get_districts(self, state_code):
        """Get districts for a given state"""
        try:
            data = {'state_code': state_code}
            response = self.session.post(f"{self.base_url}ajax/get_district.php", data=data)
            districts = []
            if response.text:
                soup = BeautifulSoup(response.text, 'html.parser')
                for option in soup.find_all('option'):
                    if option.get('value'):
                        districts.append({
                            'code': option.get('value'),
                            'name': option.text.strip()
                        })
            return districts
        except Exception as e:
            logger.error(f"Error fetching districts: {e}")
            return []
    
    def get_court_complexes(self, state_code, district_code):
        """Get court complexes for a given state and district"""
        try:
            data = {
                'state_code': state_code,
                'district_code': district_code
            }
            response = self.session.post(f"{self.base_url}ajax/get_court_complex.php", data=data)
            complexes = []
            if response.text:
                soup = BeautifulSoup(response.text, 'html.parser')
                for option in soup.find_all('option'):
                    if option.get('value'):
                        complexes.append({
                            'code': option.get('value'),
                            'name': option.text.strip()
                        })
            return complexes
        except Exception as e:
            logger.error(f"Error fetching court complexes: {e}")
            return []
    
    def get_establishments(self, state_code, district_code, complex_code):
        """Get establishments for a given court complex"""
        try:
            data = {
                'state_code': state_code,
                'district_code': district_code,
                'court_complex_code': complex_code
            }
            response = self.session.post(f"{self.base_url}ajax/get_establishment.php", data=data)
            establishments = []
            if response.text:
                soup = BeautifulSoup(response.text, 'html.parser')
                for option in soup.find_all('option'):
                    if option.get('value'):
                        establishments.append({
                            'code': option.get('value'),
                            'name': option.text.strip()
                        })
            return establishments
        except Exception as e:
            logger.error(f"Error fetching establishments: {e}")
            return []
    
    def get_case_types(self, state_code, district_code, complex_code, establishment_code):
        """Get case types for a given establishment"""
        try:
            data = {
                'state_code': state_code,
                'district_code': district_code,
                'court_complex_code': complex_code,
                'establishment_code': establishment_code
            }
            response = self.session.post(f"{self.base_url}ajax/get_case_type.php", data=data)
            case_types = []
            if response.text:
                soup = BeautifulSoup(response.text, 'html.parser')
                for option in soup.find_all('option'):
                    if option.get('value'):
                        case_types.append({
                            'code': option.get('value'),
                            'name': option.text.strip()
                        })
            return case_types
        except Exception as e:
            logger.error(f"Error fetching case types: {e}")
            return []
    
    def get_captcha(self):
        """Get CAPTCHA image and return base64 encoded image"""
        try:
            response = self.session.get(f"{self.base_url}captcha_image.php")
            if response.status_code == 200:
                # Convert image to base64 for display
                img_base64 = base64.b64encode(response.content).decode()
                return f"data:image/png;base64,{img_base64}"
            return None
        except Exception as e:
            logger.error(f"Error fetching CAPTCHA: {e}")
            return None
    
    def search_case_by_number(self, search_params, captcha_text):
        """Search for a case by case number"""
        try:
            # Prepare search data
            search_data = {
                'state_code': search_params['state_code'],
                'district_code': search_params['district_code'],
                'court_complex_code': search_params['complex_code'],
                'establishment_code': search_params['establishment_code'],
                'case_type': search_params['case_type'],
                'case_no': search_params['case_number'],
                'case_year': search_params['filing_year'],
                'captcha': captcha_text,
                'submit': 'Go'
            }
            
            # Submit search form
            response = self.session.post(f"{self.base_url}case_status/case_number.php", data=search_data)
            
            if response.status_code == 200:
                return self.parse_case_results(response.text)
            else:
                return {'error': 'Failed to search case', 'status_code': response.status_code}
                
        except Exception as e:
            logger.error(f"Error searching case: {e}")
            return {'error': str(e)}
    
    def parse_case_results(self, html_content):
        """Parse case search results from HTML"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Check for error messages
            error_divs = soup.find_all('div', class_=['alert-danger', 'error', 'alert'])
            for error_div in error_divs:
                if 'captcha' in error_div.text.lower() or 'invalid' in error_div.text.lower():
                    return {'error': 'Invalid CAPTCHA or search parameters'}
            
            # Look for case results table
            results_table = soup.find('table', class_=['table', 'case-table'])
            if not results_table:
                results_table = soup.find('table')
            
            if results_table:
                cases = []
                rows = results_table.find_all('tr')[1:]  # Skip header row
                
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 4:
                        case_data = {
                            'case_number': cells[0].text.strip() if cells[0] else '',
                            'parties': cells[1].text.strip() if cells[1] else '',
                            'filing_date': cells[2].text.strip() if cells[2] else '',
                            'next_hearing': cells[3].text.strip() if cells[3] else '',
                            'status': cells[4].text.strip() if len(cells) > 4 and cells[4] else ''
                        }
                        
                        # Look for view/details link
                        view_link = row.find('a', href=True)
                        if view_link:
                            case_data['details_url'] = urljoin(self.base_url, view_link['href'])
                        
                        cases.append(case_data)
                
                return {'cases': cases, 'count': len(cases)}
            else:
                return {'error': 'No case results found or invalid search parameters'}
                
        except Exception as e:
            logger.error(f"Error parsing case results: {e}")
            return {'error': f'Failed to parse results: {str(e)}'}
    
    def get_case_details(self, details_url):
        """Get detailed case information from details URL"""
        try:
            response = self.session.get(details_url)
            if response.status_code == 200:
                return self.parse_case_details(response.text)
            return {'error': 'Failed to fetch case details'}
        except Exception as e:
            logger.error(f"Error fetching case details: {e}")
            return {'error': str(e)}
    
    def parse_case_details(self, html_content):
        """Parse detailed case information"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            case_details = {
                'case_info': {},
                'parties': [],
                'orders': [],
                'hearings': []
            }
            
            # Parse case basic information
            info_table = soup.find('table', class_='case-info')
            if info_table:
                for row in info_table.find_all('tr'):
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        key = cells[0].text.strip().replace(':', '')
                        value = cells[1].text.strip()
                        case_details['case_info'][key] = value
            
            # Parse orders/judgments
            orders_section = soup.find('div', id='orders') or soup.find('section', class_='orders')
            if orders_section:
                order_links = orders_section.find_all('a', href=True)
                for link in order_links:
                    if 'pdf' in link['href'].lower() or 'order' in link.text.lower():
                        case_details['orders'].append({
                            'title': link.text.strip(),
                            'url': urljoin(self.base_url, link['href']),
                            'date': self.extract_date_from_text(link.text)
                        })
            
            return case_details
            
        except Exception as e:
            logger.error(f"Error parsing case details: {e}")
            return {'error': str(e)}
    
    def extract_date_from_text(self, text):
        """Extract date from text using regex"""
        date_patterns = [
            r'\d{2}-\d{2}-\d{4}',
            r'\d{2}/\d{2}/\d{4}',
            r'\d{4}-\d{2}-\d{2}'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group()
        return None

def init_db():
    """Initialize the database"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS queries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            state_code TEXT,
            district_code TEXT,
            complex_code TEXT,
            establishment_code TEXT,
            case_type TEXT,
            case_number TEXT,
            filing_year TEXT,
            search_params TEXT,
            results TEXT,
            success BOOLEAN
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_number TEXT UNIQUE,
            parties TEXT,
            filing_date TEXT,
            next_hearing TEXT,
            status TEXT,
            details TEXT,
            last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER,
            title TEXT,
            url TEXT,
            date TEXT,
            content TEXT,
            FOREIGN KEY (case_id) REFERENCES cases (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def log_query(search_params, results, success):
    """Log search query to database"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO queries (state_code, district_code, complex_code, establishment_code,
                               case_type, case_number, filing_year, search_params, results, success)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            search_params.get('state_code'),
            search_params.get('district_code'),
            search_params.get('complex_code'),
            search_params.get('establishment_code'),
            search_params.get('case_type'),
            search_params.get('case_number'),
            search_params.get('filing_year'),
            json.dumps(search_params),
            json.dumps(results),
            success
        ))
        
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Error logging query: {e}")

# Initialize fetcher
fetcher = CourtDataFetcher()

@app.route('/')
def index():
    """Main page with search form"""
    return render_template('index.html')

@app.route('/api/states')
def get_states():
    """API endpoint to get states"""
    states = fetcher.get_states()
    return jsonify(states)

@app.route('/api/districts/<state_code>')
def get_districts(state_code):
    """API endpoint to get districts for a state"""
    districts = fetcher.get_districts(state_code)
    return jsonify(districts)

@app.route('/api/complexes/<state_code>/<district_code>')
def get_complexes(state_code, district_code):
    """API endpoint to get court complexes"""
    complexes = fetcher.get_court_complexes(state_code, district_code)
    return jsonify(complexes)

@app.route('/api/establishments/<state_code>/<district_code>/<complex_code>')
def get_establishments(state_code, district_code, complex_code):
    """API endpoint to get establishments"""
    establishments = fetcher.get_establishments(state_code, district_code, complex_code)
    return jsonify(establishments)

@app.route('/api/case-types/<state_code>/<district_code>/<complex_code>/<establishment_code>')
def get_case_types(state_code, district_code, complex_code, establishment_code):
    """API endpoint to get case types"""
    case_types = fetcher.get_case_types(state_code, district_code, complex_code, establishment_code)
    return jsonify(case_types)

@app.route('/api/captcha')
def get_captcha():
    """API endpoint to get CAPTCHA image"""
    captcha_image = fetcher.get_captcha()
    return jsonify({'captcha_image': captcha_image})

@app.route('/search', methods=['POST'])
def search_case():
    """Handle case search requests"""
    try:
        search_params = {
            'state_code': request.form.get('state_code'),
            'district_code': request.form.get('district_code'),
            'complex_code': request.form.get('complex_code'),
            'establishment_code': request.form.get('establishment_code'),
            'case_type': request.form.get('case_type'),
            'case_number': request.form.get('case_number'),
            'filing_year': request.form.get('filing_year')
        }
        
        captcha_text = request.form.get('captcha')
        
        # Validate required fields
        required_fields = ['state_code', 'district_code', 'case_number', 'filing_year']
        missing_fields = [field for field in required_fields if not search_params.get(field)]
        
        if missing_fields:
            flash(f'Missing required fields: {", ".join(missing_fields)}', 'error')
            return redirect(url_for('index'))
        
        if not captcha_text:
            flash('Please enter the CAPTCHA', 'error')
            return redirect(url_for('index'))
        
        # Perform search
        results = fetcher.search_case_by_number(search_params, captcha_text)
        
        # Log the query
        success = 'error' not in results
        log_query(search_params, results, success)
        
        if success:
            return render_template('results.html', results=results, search_params=search_params)
        else:
            flash(f"Search failed: {results.get('error', 'Unknown error')}", 'error')
            return redirect(url_for('index'))
            
    except Exception as e:
        logger.error(f"Error in search: {e}")
        flash(f'Search error: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/case-details/<path:details_url>')
def case_details(details_url):
    """Get detailed case information"""
    try:
        details = fetcher.get_case_details(details_url)
        if 'error' in details:
            flash(f"Failed to fetch case details: {details['error']}", 'error')
            return redirect(url_for('index'))
        
        return render_template('case_details.html', details=details)
        
    except Exception as e:
        logger.error(f"Error fetching case details: {e}")
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/download-pdf/<path:pdf_url>')
def download_pdf(pdf_url):
    """Download PDF files"""
    try:
        response = fetcher.session.get(pdf_url)
        if response.status_code == 200:
            # Create a temporary file
            filename = f"court_document_{int(time.time())}.pdf"
            
            # Save to temporary location
            temp_path = os.path.join('temp', filename)
            os.makedirs('temp', exist_ok=True)
            
            with open(temp_path, 'wb') as f:
                f.write(response.content)
            
            return send_file(temp_path, as_attachment=True, download_name=filename)
        else:
            flash('Failed to download PDF', 'error')
            return redirect(url_for('index'))
            
    except Exception as e:
        logger.error(f"Error downloading PDF: {e}")
        flash(f'Download error: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/query-history')
def query_history():
    """Show query history"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT timestamp, case_number, filing_year, success, results
            FROM queries
            ORDER BY timestamp DESC
            LIMIT 50
        ''')
        
        queries = cursor.fetchall()
        conn.close()
        
        return render_template('history.html', queries=queries)
        
    except Exception as e:
        logger.error(f"Error fetching history: {e}")
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('index'))

if __name__ == '__main__':
    # Initialize database
    init_db()
    
    # Run the application
    app.run(debug=True, host='0.0.0.0', port=5000)