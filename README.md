# Polaris

> TODO: short project description.

## Setup

1. Install Python 3.10+.
2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in your own API keys:
   ```bash
   cp .env.example .env
   ```
4. For Google services, place your own `credentials.json` (Google OAuth client)
   next to the scripts that need it. These files are gitignored.

## Required credentials

- Google Cloud OAuth client (Gmail + Calendar scopes) → `credentials_primary.json`
- OpenAI API key (if using OpenAI models)
- Google API key (Gemini / `google-adk`)
- Discord bot token(s)

## Structure

> TODO: describe modules.

## License

> TODO: choose a license (MIT, Apache-2.0, etc.).
