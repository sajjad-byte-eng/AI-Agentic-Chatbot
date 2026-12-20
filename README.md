# Agentic AI System — Cloud Infrastructure Assignment

A simple Flask-based agentic AI web app deployed on an AWS EC2 Ubuntu server.

## What it does
The agent receives a plain-text instruction from the user and decides which of two tools to use:
1. **Calculator tool** — evaluates arithmetic expressions (e.g. "calculate 12*4").
2. **Wikipedia tool** — fetches a summary for a topic (e.g. "who is Elon Musk").

If neither tool matches, it falls back to calling an LLM (Groq API, model `openai/gpt-oss-120b`) directly.
Every request, the tool used, and the result are logged to a MySQL database (`agent_db.requests`).

## Architecture
- **Frontend**: single HTML form served by Flask (`render_template_string`)
- **Backend**: Python Flask app, run via Gunicorn, managed as a systemd service (`agent.service`)
- **Reverse proxy**: Nginx forwards port 80 → Gunicorn on 127.0.0.1:5000
- **Database**: MySQL, table `requests` (id, user_instruction, tool_used, result, created_at)
- **LLM**: Groq API (OpenAI-compatible endpoint), model `openai/gpt-oss-120b`

## Environment variables required
| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | API key for the Groq LLM endpoint |
| `DB_USER` | MySQL username (default: agentuser) |
| `DB_PASSWORD` | MySQL password |
| `DB_NAME` | MySQL database name (default: agent_db) |

No credentials are hardcoded in the source — all are read from environment variables (set in the systemd unit file, which is NOT committed to this repo).

## Setup (on an Ubuntu EC2 instance)
```bash
sudo apt update && sudo apt install -y python3-pip python3-venv nginx mysql-server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Database setup
```sql
CREATE DATABASE agent_db;
CREATE USER 'agentuser'@'localhost' IDENTIFIED BY 'yourpassword';
GRANT ALL PRIVILEGES ON agent_db.* TO 'agentuser'@'localhost';
FLUSH PRIVILEGES;
USE agent_db;
CREATE TABLE requests (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_instruction TEXT,
  tool_used VARCHAR(50),
  result TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Run
```bash
export GROQ_API_KEY="your_key"
export DB_PASSWORD="yourpassword"
python3 app.py
```
Or deploy as a systemd service with Gunicorn + Nginx reverse proxy for production use.

## Security notes
- Credentials are injected via environment variables, never hardcoded.
- SSH access uses key-based authentication (no password login).
- UFW firewall restricts inbound traffic to SSH and the app port only.
- Regular `mysqldump` backups are taken of the database.
