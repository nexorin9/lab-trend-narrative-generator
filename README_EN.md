# Laboratory Report Contradiction Tracker and Trend Narrative Generator

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Test Coverage](https://img.shields.io/badge/Coverage-85%25-brightgreen.svg)](coverage.json)
[![Docker](https://img.shields.io/badge/Docker-ready-blue.svg)](https://www.docker.com/)

## Project Overview

Input a patient ID or batch CSV to automatically retrieve all historical laboratory reports for the same patient, detect indicator contradictions (temporal inconsistencies, logical anomalies, reference range violations, time sequence errors), and generate contradiction tracking reports with trend narrative summaries.

Target departments: Laboratory Department, Clinical Departments, Medical Affairs Office, Information Technology Department.

## Core Features

- **Contradiction Detection**: Value contradictions, logical contradictions, reference range violations, temporal contradictions
- **Trend Analysis**: Laboratory indicator time series trends, change slopes, abnormal inflection points
- **LLM Narrative Generation**: Automatically generate medically compliant contradiction tracking and trend summaries
- **Multi-format Reports**: HTML (ECharts visualization), JSON, Excel, PDF

## Tech Stack

- Python 3.8+
- Rich (CLI interface)
- Jinja2 (template engine)
- ECharts (visualization)
- Pandas/Polars (data processing)
- FastAPI (API service)
- Pydantic (data validation)

## Quick Start

### Install Dependencies

```bash
# Clone the project
git clone <repo-url>
cd lab-trend-narrative-generator

# Install dependencies
pip install -r requirements.txt

# Or use the install script (Linux/macOS)
chmod +x install.sh
./install.sh

# Or use the install script (Windows)
setup.bat
```

### Configure Environment Variables

```bash
# Copy environment variable example file
cp .env.example .env

# Edit .env and fill in your API key
OPENAI_API_KEY=your_api_key_here
```

### Run

```bash
# CLI mode - single patient query
python -m src.cli --patient-id P001

# CLI mode - batch CSV processing
python -m src.cli --csv data/sample_patient_001.csv --format html --output report.html

# CLI mode - use mock data (no API key required)
python -m src.cli --patient-id P001 --mock

# API service mode
uvicorn src.api_server:app --reload

# Visit http://localhost:8000/docs for API documentation
```

## Project Structure

```
lab-trend-narrative-generator/
├── src/                          # Source code directory
│   ├── __init__.py
│   ├── data_models.py            # Data models (Pydantic)
│   ├── data_importer.py          # CSV data importer
│   ├── data_masker.py            # Data masking tool
│   ├── validators.py              # Data validation module
│   ├── time_aligner.py           # Time alignment engine
│   ├── abnormal_normalizer.py     # Abnormal flag normalizer
│   ├── master_data_mapper.py      # Master data mapping management
│   ├── contradiction_engine.py    # Contradiction detection engine
│   ├── contradiction_aggregator.py # Contradiction classification aggregator
│   ├── trend_analyzer.py          # Trend analysis engine
│   ├── multi_trend_comparator.py # Multi-indicator trend comparison
│   ├── severity_scorer.py         # Contradiction severity scorer
│   ├── narrative_generator.py     # LLM narrative generator
│   ├── report_generator.py        # Report generator
│   ├── threshold_config.py        # Threshold configuration management
│   ├── cache.py                   # Caching mechanism
│   ├── config.py                 # Configuration management
│   ├── logger.py                 # Logging module
│   ├── exceptions.py              # Exception class definitions
│   ├── cli.py                    # CLI main entry point
│   └── api_server.py             # FastAPI server
├── templates/                    # Report templates
│   └── report.html               # HTML report template
├── static/                       # Static resources
│   └── index.html                # Frontend visualization page
├── data/                         # Data directory
│   ├── sample_patient_001.csv    # Sample data
│   ├── sample_patient_002.csv    # Sample with contradictions
│   ├── master_test_codes.json    # Laboratory test item master data
│   ├── batch_reports/            # Batch report output
│   └── health_report.json        # Health check report
├── tests/                        # Unit tests
│   ├── test_data_models.py
│   ├── test_data_importer.py
│   ├── test_contradiction_engine.py
│   ├── test_trend_analyzer.py
│   ├── test_validators.py
│   ├── test_narrative_generator.py
│   ├── test_severity_scorer.py
│   └── test_data_masker.py
├── benchmarks/                   # Performance tests
│   ├── generate_large_dataset.py
│   └── performance_test.py
├── scripts/                      # Utility scripts
│   └── health_check.py           # System health check script
├── docs/                         # Documentation
│   ├── api_usage.md
│   └── cli_usage.md
├── .env.example                  # Environment variable example
├── requirements.txt              # Python dependencies
├── pyproject.toml               # Project metadata
├── pytest.ini                    # pytest configuration
├── Dockerfile                   # Docker configuration
├── docker-compose.yml           # Docker Compose configuration
├── install.sh                   # Linux/macOS install script
├── setup.bat                    # Windows install script
└── README.md                    # This file
```

## CLI Usage

### Basic Commands

```bash
# Single patient query
python -m src.cli --patient-id P001

# Batch process CSV
python -m src.cli --csv data/sample_batch/*.csv --format html

# Output JSON format
python -m src.cli --patient-id P001 --format json --output result.json

# Use mock data (no API key required)
python -m src.cli --patient-id P001 --mock

# View help
python -m src.cli --help
```

### Output Example

```
============================================================
Laboratory Report Contradiction Tracker and Trend Generator
============================================================
Patient ID: P001
Analysis Time: 2024-01-15 14:30:00

【Contradiction Detection Results】
✓ Found 2 contradiction points

  1. [High Risk] Value Contradiction - Blood Glucose
     Location: 2024-01-10 08:00 → 2024-01-12 08:00
     Description: Sharp drop from 12.5 mmol/L to 2.8 mmol/L (change rate -77.6%)
     Recommendation: Monitor hypoglycemia risk, verify insulin medication

  2. [Medium Risk] Temporal Contradiction
     Location: Report time earlier than sampling time
     Description: Report time 2024-01-09 07:00 < Sampling time 2024-01-09 09:00
     Recommendation: Verify laboratory process time points

【Trend Analysis】
  Blood Glucose: ↓ Declining trend (slope -0.82)
  Trend Label: Abnormal fluctuation

============================================================
```

### Interactive Mode

```bash
# Start interactive query
python -m src.cli --interactive

# In interactive mode:
# - Enter patient ID to view contradiction report
# - Enter trends to view trend summary
# - Enter report to generate HTML report
# - Enter quit to exit
```

## API Service

### Start API Service

```bash
# Using uvicorn
uvicorn src.api_server:app --host 0.0.0.0 --port 8000 --reload

# Using Docker
docker-compose up -d
```

### API Endpoints

| Method | Endpoint | Description |
|------|------|------|
| GET | `/health` | Health check |
| GET | `/api/patients` | Get patient list |
| GET | `/api/patient/{patient_id}/contradictions` | Get patient contradiction report |
| GET | `/api/patient/{patient_id}/trends` | Get patient trend summary |
| GET | `/api/patient/{patient_id}/report` | Get HTML report |
| POST | `/api/batch/report` | Batch process CSV |
| GET | `/api/cache/stats` | Get cache statistics |
| DELETE | `/api/cache/clear` | Clear cache |

### API Usage Examples

```bash
# Health check
curl http://localhost:8000/health

# Get patient contradiction report
curl http://localhost:8000/api/patient/P001/contradictions

# Get patient trend summary
curl http://localhost:8000/api/patient/P001/trends

# Batch process CSV
curl -X POST -F "file=@data/sample.csv" http://localhost:8000/api/batch/report

# Get cache statistics
curl http://localhost:8000/api/cache/stats
```

Visit http://localhost:8000/docs to view complete API documentation (Swagger UI).

## HTML Report Example

The generated HTML report contains:

1. **Contradiction Tracking Table**
   - Contradiction type, test item, patient ID, time, description, severity score

2. **Laboratory Indicator Trend Chart** (ECharts)
   - Multi-indicator time series line chart
   - Abnormal inflection point markers
   - Reference range area shading

3. **Trend Summary Cards**
   - Trend direction labels (rising/falling/stable/fluctuating)
   - Change slope and period-over-period growth rate

4. **LLM-generated Narrative Summary**
   - Contradiction explanation and recommendations
   - Trend interpretation

Example screenshot description:
```
┌─────────────────────────────────────────────────────────┐
│ Laboratory Report Contradiction Report          2024-01-15│
├─────────────────────────────────────────────────────────┤
│ Patient ID: P001  Test Item: Blood Glucose  Period: Last 3 months │
├─────────────────────────┬───────────────────────────────┤
│ 【Contradiction Results】│ 【Trend Chart】              │
│ ┌───────────────────┐  │    ▲                         │
│ │ Type    │ Severity │  │   ╱ ╲    ╱╲                  │
│ │ Value   │ High     │  │  ╱   ╲__╱  ╲___             │
│ │ Temporal│ Medium   │  │ ╱                  ╲          │
│ └───────────────────┘  │ └──────────────────────────→  │
│                         │   Dec   Jan   Feb           │
└─────────────────────────┴───────────────────────────────┘
```

## FAQ

### Q: How to handle "ModuleNotFoundError"?

Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

Or run in a virtual environment:
```bash
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
```

### Q: Can I use it without an API key?

Yes, using the `--mock` parameter will use preset mock data for demonstration without relying on a real LLM API.

### Q: How to view cache status?

```bash
# View in CLI
python -m src.cli --patient-id P001 --show-cache-stats

# View via API
curl http://localhost:8000/api/cache/stats
```

### Q: How to adjust contradiction detection sensitivity?

Edit threshold parameters in `.env` or `config.yaml`:
```
CONTRADICTION_TIME_WINDOW_HOURS=24
CONTRADICTION_CHANGE_THRESHOLD_PCT=50
```

### Q: What to do if Docker fails to start?

```bash
# Check if Docker is running
docker ps

# View logs
docker-compose logs -f

# Rebuild
docker-compose up --build
```

## Configuration

### Environment Variables (.env)

```bash
# API Keys
OPENAI_API_KEY=your_api_key_here
ANTHROPIC_API_KEY=your_api_key_here

# Cache Configuration
CACHE_TTL=3600
CACHE_MAX_ENTRIES=1000

# Log Level
LOG_LEVEL=INFO

# Contradiction Detection Thresholds
CONTRADICTION_TIME_WINDOW_HOURS=24
CONTRADICTION_CHANGE_THRESHOLD_PCT=50

# Trend Analysis Thresholds
TREND_STD_MULTIPLIER=2
TREND_MIN_DATA_POINTS=3
```

### Threshold Configuration File (config.yaml)

```yaml
contradiction:
  numerical:
    change_threshold_pct: 50  # Value change percentage threshold
    time_window_hours: 24    # Time window (hours)
  reference_range:
    deviation_multiplier: 2   # Reference range deviation multiplier
  temporal:
    allowed_minutes: 30       # Temporal contradiction allowed deviation (minutes)

trend:
  std_multiplier: 2           # Standard deviation multiplier (abnormal inflection detection)
  min_data_points: 3          # Minimum number of data points
  slope_threshold: 0.1        # Slope threshold
```

## Usage Scenarios

1. **Laboratory Department**: Track patient historical test contradictions, assist with quality control
2. **Clinical Departments**: View patient test trends, support clinical decision-making
3. **Medical Affairs Office**: Aggregate department contradiction reports, assist with performance evaluation
4. **Information Technology Department**: Integrate with HIS system, provide laboratory data anomaly alerts

## Contributing

Issue and Pull Request submissions are welcome!

1. Fork this repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details