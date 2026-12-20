import os, re, requests, mysql.connector
from flask import Flask, request, render_template_string

app = Flask(__name__)
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

def tool_calculator(expr):
    try:
        return str(eval(expr, {"__builtins__": {}}))
    except Exception as e:
        return f"Error: {e}"

def tool_wikipedia(query):
    r = requests.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{query}")
    if r.status_code == 200:
        return r.json().get("extract", "No summary found.")
    return "Could not find that topic."

def call_llm(prompt):
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    data = {"model": "openai/gpt-oss-120b",
            "messages": [{"role": "user", "content": prompt}]}
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=data, timeout=30)
    if r.status_code != 200:
        return f"[LLM error {r.status_code}: {r.text}]"
    return r.json()["choices"][0]["message"]["content"]

def run_agent(instruction):
    if re.search(r'calculate|compute|[\d+\-*/]', instruction, re.I) and any(c.isdigit() for c in instruction):
        expr = re.sub(r'[^0-9+\-*/.() ]', '', instruction)
        result = tool_calculator(expr)
        tool = "calculator"
    elif re.search(r'who is|what is|tell me about|search', instruction, re.I):
        topic = re.sub(r'who is|what is|tell me about|search for|search', '', instruction, flags=re.I).strip()
        result = tool_wikipedia(topic)
        tool = "wikipedia"
    else:
        result = call_llm(instruction)
        tool = "llm_direct"
    final = call_llm(f"User asked: '{instruction}'. Tool '{tool}' returned: '{result}'. Reply naturally in 1-2 sentences.")
    return tool, result, final

def save_to_db(instruction, tool, result):
    conn = mysql.connector.connect(
        host="localhost",
        user=os.environ.get("DB_USER", "agentuser"),
        password=os.environ.get("DB_PASSWORD"),
        database=os.environ.get("DB_NAME", "agent_db")
    )
    cur = conn.cursor()
    cur.execute("INSERT INTO requests (user_instruction, tool_used, result) VALUES (%s,%s,%s)",
                (instruction, tool, result))
    conn.commit()
    conn.close()

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agentic AI System</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0;
    min-height: 100vh;
    font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    background: linear-gradient(135deg, #0f3460 0%, #16213e 50%, #1a1a2e 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px;
  }
  .card {
    width: 100%;
    max-width: 640px;
    background: #ffffff;
    border-radius: 16px;
    box-shadow: 0 20px 60px rgba(0,0,0,0.35);
    overflow: hidden;
  }
  .header {
    background: linear-gradient(135deg, #0f3460, #1a1a2e);
    color: #fff;
    padding: 28px 32px 22px;
  }
  .header .badge {
    display: inline-block;
    background: rgba(255,255,255,0.12);
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 11px;
    letter-spacing: 0.5px;
    margin-bottom: 10px;
    text-transform: uppercase;
  }
  .header h1 { margin: 0; font-size: 22px; font-weight: 600; }
  .header p { margin: 6px 0 0; font-size: 13px; color: #b8c2cc; }
  .body { padding: 28px 32px 32px; }
  .examples { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 18px; }
  .chip {
    font-size: 12px;
    background: #eef2f7;
    color: #0f3460;
    padding: 6px 12px;
    border-radius: 16px;
    cursor: pointer;
    border: 1px solid #e0e6ed;
    transition: 0.15s;
  }
  .chip:hover { background: #dde6f0; }
  form { display: flex; gap: 10px; }
  input[type=text] {
    flex: 1;
    padding: 13px 16px;
    border-radius: 10px;
    border: 1.5px solid #dfe3e8;
    font-size: 14px;
    outline: none;
    transition: 0.15s;
  }
  input[type=text]:focus { border-color: #0f3460; }
  button {
    padding: 13px 22px;
    border: none;
    border-radius: 10px;
    background: #0f3460;
    color: #fff;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: 0.15s;
  }
  button:hover { background: #16213e; }
  .response {
    margin-top: 22px;
    padding: 18px 20px;
    background: #f7f9fc;
    border-left: 4px solid #0f3460;
    border-radius: 8px;
    font-size: 14.5px;
    line-height: 1.55;
    color: #1a1a2e;
    white-space: pre-wrap;
  }
  .response .label {
    display: block;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.5px;
    color: #0f3460;
    margin-bottom: 6px;
    text-transform: uppercase;
  }
  .footer {
    text-align: center;
    font-size: 11px;
    color: #9aa5b1;
    padding: 14px;
    border-top: 1px solid #eef2f7;
  }
</style>
</head>
<body>
  <div class="card">
    <div class="header">
      <span class="badge">Agentic AI &middot; Live on AWS EC2</span>
      <h1>Agentic AI System</h1>
      <p>Give it an instruction — it decides which tool to use and responds.</p>
    </div>
    <div class="body">
      <div class="examples">
        <span class="chip" onclick="document.getElementById('q').value='calculate 24*8'">calculate 24*8</span>
        <span class="chip" onclick="document.getElementById('q').value='who is Elon Musk'">who is Elon Musk</span>
        <span class="chip" onclick="document.getElementById('q').value='tell me a fun fact about Mars'">tell me about Mars</span>
      </div>
      <form method="post">
        <input id="q" type="text" name="instruction" placeholder="Type an instruction..." autocomplete="off" required>
        <button type="submit">Send</button>
      </form>
      {% if response %}
      <div class="response">
        <span class="label">Agent Response</span>
        {{ response }}
      </div>
      {% endif %}
    </div>
    <div class="footer">Flask &middot; Gunicorn &middot; Nginx &middot; MySQL &middot; Groq LLM API</div>
  </div>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def home():
    response = None
    if request.method == "POST":
        instruction = request.form["instruction"]
        tool, result, response = run_agent(instruction)
        save_to_db(instruction, tool, result)
    return render_template_string(PAGE, response=response)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)