# GenAI-Powered API & Web UI Test Automation Framework

A unified, modular Python test automation framework combining **REST API testing (`requests`)**, **Web UI testing (`selenium` Page Object Model)**, **Postman/Newman contract validation**, and **Generative AI (`Gemini` / `OpenAI`)** for automated scenario and boundary/synthetic test data generation.

---

## Project Structure

```text
genai-qa-automation-framework/
├── config/
│   ├── config.yaml              # Base URLs, timeouts, browser, AI & reporting settings
│   └── .env.example             # API keys (GENAI_API_KEY, OPENAI_API_KEY) & overrides
├── ai_generator/
│   ├── scenario_generator.py    # Generates positive/negative/boundary scenarios from specs
│   └── data_generator.py        # Outputs parameterized JSON payloads to test_data/
├── api_tests/
│   ├── client.py                # Reusable REST API client wrapper (requests.Session)
│   └── test_users_api.py        # Functional, regression, schema, SLA & boundary API tests
├── ui_tests/
│   ├── pages/
│   │   ├── base_page.py         # Explicit waits and common Selenium actions
│   │   ├── login_page.py        # SauceDemo login Page Object
│   │   └── dashboard_page.py    # Inventory, cart, and logout Page Object
│   └── test_user_workflow.py    # E2E Selenium UI & UI+API cross-verification tests
├── postman/
│   ├── collection.json          # Exported Postman v2.1 collection with assertions
│   └── environment.json         # Postman environment variables
├── test_data/
│   └── generated_data.json      # AI-generated & parameterized test payloads
├── reports/                     # pytest-html reports & failure screenshots
├── conftest.py                  # Pytest fixtures (WebDriver, APIClient, failure screenshots)
├── pytest.ini                   # Pytest markers (functional, regression, boundary, api, ui)
└── requirements.txt
```

---

## Quick Start

### 1. Create Virtual Environment & Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables (Optional for GenAI)

```bash
cp config/.env.example config/.env
# Edit config/.env to add your GENAI_API_KEY (Gemini) or OPENAI_API_KEY.
# If no key is provided, ai_generator falls back to deterministic synthetic data.
```

---

## Usage

### Generate Test Scenarios & Synthetic Data with GenAI

```bash
# Generate test scenarios from an endpoint spec or user story
python -m ai_generator.scenario_generator --spec "POST /users with name, email, age (1-120)"

# Regenerate test_data/generated_data.json (uses config.yaml provider or --provider)
python -m ai_generator.data_generator --endpoint "POST /users (name, username, email, age)"
```

### Run Pytest Suites & Generate HTML Reports

```bash
# Run all tests and generate an HTML report
pytest --html=reports/report.html --self-contained-html

# Run only API tests
pytest -m api --html=reports/api_report.html --self-contained-html

# Run regression suite
pytest -m regression --html=reports/regression_report.html --self-contained-html

# Run boundary & AI-generated edge-case suite
pytest -m boundary --html=reports/boundary_report.html --self-contained-html

# Run UI tests (requires Google Chrome / chromedriver)
pytest -m ui --html=reports/ui_report.html --self-contained-html
```

### Run Postman Collection via Newman

```bash
npm install -g newman
newman run postman/collection.json -e postman/environment.json
```

---

## Target Applications

- **REST API Target**: `https://jsonplaceholder.typicode.com` (`/users` CRUD, 404 handling, JSON schema & SLA validation)
- **Web UI Target**: `https://www.saucedemo.com` (Login, inventory verification, shopping cart, logout)

---

## Sample Defect / Bug Reports

| ID | Component | Summary | Expected | Actual |
|----|-----------|---------|----------|--------|
| **BUG-001** | API (`POST /users`) | Mock API accepts invalid boundary ages (`age: -1`, `age: 150`) and empty `name` | `HTTP 400 Bad Request` with field validation errors | `jsonplaceholder.typicode.com` returns `201 Created` without server-side validation |
| **BUG-002** | UI (Login) | `locked_out_user` account cannot authenticate | User-friendly account recovery link alongside lock message | Displays static error banner: *"Epic sadface: Sorry, this user has been locked out."* |
