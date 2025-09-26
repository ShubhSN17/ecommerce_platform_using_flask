# ECOMMERCE_APP

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Edit .env and set SECRET_KEY
```

## Run

```bash
python app.py
```

App will be available at http://127.0.0.1:5000/

## Notes
- Requires Python 3.8+
- All data is stored in `data.xlsx` in the project root.
- Set a strong `SECRET_KEY` in your `.env` file for session security.
