# IranWarNewsBot

WhatsApp RSS news bot with AI summaries and in-chat schedule commands.

## Features
- RSS ingestion with feed health states.
- Per-recipient schedules (1 to 3 times/day).
- Schedule management from WhatsApp commands.
- AI summaries using OpenAI (`gpt-5-mini` default).
- Hard monthly AI budget cap (`$2/month`) with excerpt fallback.

## Setup
1. Create and activate a virtual environment.
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill credentials.
4. Run:
   - `python -m src.main`

## WhatsApp Commands
- `help`
- `show times`
- `set times 09:00,14:00`
- `add time 20:00`
- `remove time 14:00`
- `set timezone Asia/Tehran`
- `pause notifications`
- `resume notifications`

## Notes
- Inbound command handling is exposed through a local Flask webhook endpoint.
- Use Twilio Sandbox for WhatsApp during initial testing.
