# Court Data Fetcher & Mini-Dashboard

A web application that allows users to search and retrieve case information from Indian District Courts via the eCourts portal. This tool provides a user-friendly interface to fetch case metadata, party information, and court orders/judgments.

## 🏛️ Target Court

**Indian District Courts via eCourts Portal**
- Website: https://services.ecourts.gov.in/ecourtindia_v6/
- Coverage: All district courts across India
- Data Source: Official eCourts system maintained by the Government of India

## ✨ Features

### Core Functionality
- **Case Search**: Search cases by case number, filing year, and jurisdiction
- **Real-time Data**: Fetch live case information from court servers
- **Case Details**: View comprehensive case information including:
  - Party names and details
  - Filing and hearing dates
  - Case status and current stage
  - Orders and judgments
- **PDF Downloads**: Download court orders and judgments (when available)
- **Search History**: Track and review previous searches
- **Responsive Design**: Works on desktop, tablet, and mobile devices

### Technical Features
- **CAPTCHA Handling**: Manual CAPTCHA entry for each search
- **Database Logging**: All queries logged in SQLite database
- **Error Handling**: Comprehensive error handling with user-friendly messages
- **Session Management**: Maintains search state across requests
- **Rate Limiting**: Respectful scraping with appropriate delays

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)
- Internet connection for court data access

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd court-data-fetcher
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Access the application**
   - Open your browser and go to: http://localhost:5000
   - The application will be running on port 5000

## 📖 Usage Guide

### Searching for Cases

1. **Select Jurisdiction**
   - Choose your state from the dropdown
   - Select the district where the case was filed
   - Optionally select court complex and establishment

2. **Enter Case Information**
   - **Case Number**: Enter the numeric case number (e.g., 123, 456)
   - **Filing Year**: Select the year when the case was filed
   - **Case Type**: Optionally select the case type for better accuracy

3. **Complete CAPTCHA**
   - A CAPTCHA image will load automatically
   - Enter the characters shown in the image
   - Click "Refresh CAPTCHA" if the image is unclear

4. **Search**
   - Click "Search Case" to fetch results
   - Wait for the system to process your request

### Understanding Results

- **Case Information**: Basic case details including parties and dates
- **Status**: Current status of the case (Pending, Disposed, etc.)
- **Orders**: List of available court orders and judgments
- **Download Links**: PDF downloads for available documents

## 🛠️ CAPTCHA Strategy

### Current Approach: Manual Entry
- **Method**: User manually enters CAPTCHA for each search
- **Rationale**: Ensures compliance with court website terms
- **User Experience**: Simple and straightforward
- **Reliability**: High success rate with human verification

### Alternative Approaches Considered
1. **CAPTCHA Solving Services**: Third-party APIs (not implemented for legal compliance)
2. **Session Reuse**: Minimize CAPTCHA requests (limited effectiveness)
3. **Court API**: Official APIs (not publicly available)

## 📊 Database Schema

The application uses SQLite for data storage with the following tables:

### `queries` Table
- `id`: Primary key
- `timestamp`: Search timestamp
- `state_code`: Selected state
- `district_code`: Selected district
- `case_type`: Case type (if selected)
- `case_number`: Searched case number
- `filing_year`: Case filing year
- `search_params`: Full search parameters (JSON)
- `results`: Search results (JSON)
- `success`: Whether search was successful

### `cases` Table
- `id`: Primary key
- `case_number`: Unique case identifier
- `parties`: Party names
- `filing_date`: Case filing date
- `next_hearing`: Next hearing date
- `status`: Case status
- `details`: Additional case details (JSON)
- `last_updated`: Last update timestamp

### `orders` Table
- `id`: Primary key
- `case_id`: Foreign key to cases table
- `title`: Order/judgment title
- `url`: PDF download URL
- `date`: Order date
- `content`: Order content (if extracted)

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the project root:

```bash
# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-here

# Database Configuration
DATABASE_URL=sqlite:///court_data.db

# Court Website Configuration
ECOURTS_BASE_URL=https://services.ecourts.gov.in/ecourtindia_v6/
REQUEST_TIMEOUT=30
MAX_RETRIES=3

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=court_fetcher.log
```

### Application Settings
Key configuration options in `app.py`:

```python
# Database file location
DATABASE = 'court_data.db'

# Request timeout (seconds)
REQUEST_TIMEOUT = 30

# Maximum retry attempts
MAX_RETRIES = 3

# User agent for requests
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...'
```

## 🐳 Docker Deployment

### Dockerfile
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
```

### Build and Run
```bash
# Build Docker image
docker build -t court-data-fetcher .

# Run container
docker run -p 5000:5000 -v $(pwd)/data:/app/data court-data-fetcher
```

### Docker Compose
```yaml
version: '3.8'
services:
  court-fetcher:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./data:/app/data
    environment:
      - FLASK_ENV=production
      - DATABASE_URL=sqlite:///data/court_data.db
```

## 🧪 Testing

### Running Tests
```bash
# Install test dependencies
pip install pytest pytest-cov

# Run tests
pytest tests/

# Run with coverage
pytest --cov=app tests/
```

### Test Structure
```
tests/
├── test_app.py              # Main application tests
├── test_fetcher.py          # Court data fetcher tests
├── test_database.py         # Database operation tests
└── test_integration.py      # End-to-end integration tests
```

## 📝 API Documentation

### REST Endpoints

#### Get States
```http
GET /api/states
```
Returns list of available states.

#### Get Districts
```http
GET /api/districts/{state_code}
```
Returns districts for a given state.

#### Get Court Complexes
```http
GET /api/complexes/{state_code}/{district_code}
```
Returns court complexes for a district.

#### Get CAPTCHA
```http
GET /api/captcha
```
Returns base64-encoded CAPTCHA image.

#### Search Cases
```http
POST /search
Content-Type: application/x-www-form-urlencoded

state_code=XX&district_code=YY&case_number=123&filing_year=2023&captcha=ABCD
```

## 🚨 Error Handling

### Common Errors and Solutions

1. **CAPTCHA Invalid**
   - Refresh the CAPTCHA image
   - Ensure correct character entry
   - Check for case sensitivity

2. **No Cases Found**
   - Verify case number and year
   - Try different court jurisdictions
   - Check if case is digitized

3. **Network Timeout**
   - Check internet connection
   - Retry after a few minutes
   - Court website may be temporarily down

4. **PDF Download Failed**
   - Document may not be publicly available
   - Try again later
   - Contact court directly for official documents

## 🔒 Security Considerations

### Data Privacy
- No personal data stored permanently
- Search queries logged for debugging only
- No user authentication required
- HTTPS recommended for production

### Rate Limiting
- Respectful scraping practices
- Appropriate delays between requests
- CAPTCHA prevents automated abuse
- Session-based request tracking

### Legal Compliance
- Uses only publicly available data
- Respects court website terms
- Educational purpose tool
- Recommends official channels for legal use

## 🤝 Contributing

### Development Setup
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

### Code Style
- Follow PEP 8 for Python code
- Use ESLint for JavaScript
- Add docstrings for all functions
- Include type hints where applicable

### Reporting Issues
- Use GitHub Issues for bug reports
- Include steps to reproduce
- Provide system information
- Attach relevant logs

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

**Important Legal Notice:**

This is an unofficial educational tool for demonstration purposes only. For official case information and legal documents:

1. **Visit the court directly**
2. **Use official eCourts services**
3. **Consult with legal professionals**
4. **Verify all information independently**

The developers are not responsible for:
- Accuracy of scraped data
- Availability of court websites
- Legal consequences of using this tool
- Any decisions made based on this information

## 🙏 Acknowledgments

- **Government of India** for the eCourts initiative
- **National Informatics Centre (NIC)** for maintaining court websites
- **Bootstrap** for the responsive UI framework
- **Flask** community for the excellent web framework
- **BeautifulSoup** for HTML parsing capabilities

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the FAQ section
- Review existing issues for solutions
- Contact the development team

---

**Built with ❤️ for transparent access to public court information**