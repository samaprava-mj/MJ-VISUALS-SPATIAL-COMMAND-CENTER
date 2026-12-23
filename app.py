from flask import Flask, render_template, request, jsonify
from pathlib import Path
from datetime import datetime
import importlib.util, json, os, shutil, urllib.request, urllib.error, hmac

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data.json"
ENV_FILE = ROOT / ".env"
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

# Public deployment protection: set MJ_APP_PASSWORD in the hosting environment.
# The password is never stored in source control.
@app.before_request
def require_app_password():
    if request.path == "/api/health":
        return None
    expected = os.getenv("MJ_APP_PASSWORD", "")
    if not expected:
        return jsonify({"error": "Dashboard password is not configured. Set MJ_APP_PASSWORD in the hosting environment."}), 503
    credentials = request.authorization
    supplied = credentials.password if credentials else ""
    username = credentials.username if credentials else ""
    if username != "mjvisuals" or not hmac.compare_digest(supplied, expected):
        response = jsonify({"error": "Authentication required."})
        response.status_code = 401
        response.headers["WWW-Authenticate"] = 'Basic realm="MJ VISUALS", charset="UTF-8"'
        return response
    return None


DEFAULT_DATA = {
    "channel": {"name": "MJ Visuals", "handle": "@mjvisuals-1001"},
    "tasks": [],
    "agents": [
        {"id":"brain","name":"Central AI Brain","purpose":"Routes requests to the right specialist and keeps one shared conversation","status":"Foundation"},
        {"id":"research","name":"Research Agent","purpose":"Research facts, sources, tools and competitors","status":"Ready for model"},
        {"id":"creator","name":"Creator Agent","purpose":"Develop ideas, scripts, stories and content plans","status":"Ready for model"},
        {"id":"developer","name":"Developer Agent","purpose":"Explain code, plan changes and help debug projects","status":"Ready for model"},
        {"id":"media","name":"Media Agent","purpose":"Plan video, image, audio and editing workflows","status":"Ready for tools"},
        {"id":"computer","name":"Computer Assistant","purpose":"Future permission-controlled desktop and mouse assistance","status":"Not enabled"}
    ]
}

# The catalog distinguishes local software from cloud services. Presence is not the same as a working account.
INTEGRATIONS = [
    ("Programming", "Python", "local", "python", "Python runtime"),
    ("Programming", "C++", "local", "g++", "C++ compiler"),
    ("Programming", "R", "local", "R", "R runtime"),
    ("Math & data", "NumPy", "package", "numpy", "Python package"),
    ("Math & data", "SciPy", "package", "scipy", "Python package"),
    ("Math & data", "SymPy", "package", "sympy", "Python package"),
    ("Math & data", "Pandas", "package", "pandas", "Python package"),
    ("Math & data", "Matplotlib", "package", "matplotlib", "Python package"),
    ("Machine learning", "scikit-learn", "package", "sklearn", "Python package"),
    ("Machine learning", "XGBoost", "package", "xgboost", "Python package"),
    ("Machine learning", "LightGBM", "package", "lightgbm", "Python package"),
    ("Deep learning", "PyTorch", "package", "torch", "Python package"),
    ("Deep learning", "TensorFlow", "package", "tensorflow", "Python package"),
    ("Deep learning", "Keras", "package", "keras", "Python package"),
    ("Generative AI", "OpenAI", "env", "OPENAI_API_KEY", "API key"),
    ("Generative AI", "Hugging Face", "env", "HUGGINGFACE_TOKEN", "Access token"),
    ("Generative AI", "Anthropic", "env", "ANTHROPIC_API_KEY", "API key"),
    ("Generative AI", "Google Gemini", "env", "GOOGLE_API_KEY", "API key"),
    ("Generative AI", "Llama (local via Ollama)", "exe", "ollama", "Local model runtime"),
    ("Agent frameworks", "LangChain", "package", "langchain", "Python package"),
    ("Agent frameworks", "LangGraph", "package", "langgraph", "Python package"),
    ("Agent frameworks", "LlamaIndex", "package", "llama_index", "Python package"),
    ("Vector databases", "Chroma", "package", "chromadb", "Python package"),
    ("Vector databases", "Pinecone", "env", "PINECONE_API_KEY", "API key"),
    ("Vector databases", "Weaviate", "env", "WEAVIATE_URL", "Server URL"),
    ("Data & APIs", "PostgreSQL", "exe", "psql", "Database client"),
    ("Data & APIs", "MongoDB", "exe", "mongosh", "Database client"),
    ("Data & APIs", "MySQL", "exe", "mysql", "Database client"),
    ("Data & APIs", "FastAPI", "package", "fastapi", "Python package"),
    ("Data & APIs", "Flask", "package", "flask", "Python package"),
    ("Data & APIs", "Streamlit", "package", "streamlit", "Python package"),
    ("Video stack", "FFmpeg", "exe", "ffmpeg", "Local executable"),
    ("Video stack", "Whisper", "package", "whisper", "Python package"),
    ("Video stack", "OpenCut", "manual", "", "Separate desktop application"),
    ("Cloud & deployment", "Docker", "exe", "docker", "Local executable"),
    ("Cloud & deployment", "AWS", "env", "AWS_ACCESS_KEY_ID", "Cloud credentials"),
    ("Cloud & deployment", "Google Cloud", "exe", "gcloud", "Cloud CLI"),
    ("Cloud & deployment", "Azure", "exe", "az", "Cloud CLI"),
    ("Developer tools", "Git", "exe", "git", "Local executable"),
    ("Developer tools", "GitHub", "env", "GITHUB_TOKEN", "Personal access token / app auth"),
    ("Developer tools", "VS Code", "exe", "code", "Local executable"),
    ("Monitoring", "Prometheus", "exe", "prometheus", "Local executable"),
    ("Monitoring", "Grafana", "exe", "grafana-server", "Local executable"),
]

def read_env():
    values = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1); values[k.strip()] = v.strip().strip('"').strip("'")
    return values

def write_env(values):
    old = read_env(); old.update(values)
    ENV_FILE.write_text("# Local MJ Visuals secrets. Never upload this file to GitHub.\n" + "".join(f'{k}={v}\n' for k,v in old.items()), encoding="utf-8")
    try: os.chmod(ENV_FILE, 0o600)
    except OSError: pass
    os.environ.update(old)

def load_data():
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            for key, value in DEFAULT_DATA.items(): data.setdefault(key, value)
            return data
        except (json.JSONDecodeError, OSError): pass
    return json.loads(json.dumps(DEFAULT_DATA))

def save_data(data): DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def integration_status(item, env):
    group, name, kind, key, detail = item
    if kind == "package":
        found = importlib.util.find_spec(key) is not None
        return "Installed" if found else "Install required", found, detail
    if kind == "exe":
        found = shutil.which(key) is not None
        return "Detected" if found else "Install required", found, detail
    if kind == "env":
        found = bool(env.get(key) or os.getenv(key))
        return "Configured" if found else "Needs credentials", found, detail
    return "Manual setup", False, detail

@app.get("/")
def dashboard(): return render_template("index.html", data=load_data())

@app.get("/api/state")
def state(): return jsonify(load_data())

def current_provider(env=None):
    env = env or read_env()
    selected = (env.get("MJ_AI_PROVIDER") or os.getenv("MJ_AI_PROVIDER") or "").strip().lower()
    if selected in ("ollama", "openai"):
        return selected
    return "openai" if (env.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")) else "ollama"

@app.get("/api/integrations")
def integrations():
    env = read_env(); grouped = {}
    for item in INTEGRATIONS:
        group, name, *_ = item; status, ready, detail = integration_status(item, env)
        grouped.setdefault(group, []).append({"name":name,"status":status,"ready":ready,"detail":detail})
    provider = current_provider(env)
    provider_label = "Ollama (local)" if provider == "ollama" else ("OpenAI" if env.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY") else "No model configured")
    return jsonify({"groups":grouped,"configured_count":sum(1 for item in INTEGRATIONS if integration_status(item, env)[1]),"total":len(INTEGRATIONS),"provider":provider_label,"provider_id":provider,"model":env.get("MJ_AI_MODEL", "qwen2.5:3b" if provider == "ollama" else "gpt-4.1-mini")})

@app.post("/api/settings/provider")
def save_provider():
    body = request.get_json(silent=True) or {}
    provider = (body.get("provider") or "openai").strip().lower()
    if provider not in ("openai", "ollama"):
        return jsonify({"error":"Choose OpenAI or Ollama."}), 400
    model = (body.get("model") or ("qwen2.5:3b" if provider == "ollama" else "gpt-4.1-mini")).strip()
    default_url = "http://127.0.0.1:11434" if provider == "ollama" else "https://api.openai.com/v1"
    base_url = (body.get("base_url") or default_url).strip().rstrip("/")
    values = {"MJ_AI_PROVIDER":provider,"MJ_AI_MODEL":model,"MJ_AI_BASE_URL":base_url}
    if provider == "openai":
        key = (body.get("api_key") or "").strip()
        if key:
            if len(key) < 12: return jsonify({"error":"That API key looks too short. Check it and try again."}), 400
            values["OPENAI_API_KEY"] = key
        elif not (read_env().get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")):
            return jsonify({"error":"Add your OpenAI API key, or choose Ollama for local AI."}), 400
    # Switching to Ollama never deletes or overwrites any saved cloud credentials.
    write_env(values)
    return jsonify({"ok":True,"provider":provider,"message":f"{provider.title()} settings saved locally. No API key is needed for Ollama." if provider == "ollama" else "OpenAI settings saved locally. The key is never sent back to the browser."})

@app.post("/api/chat")
def chat():
    body = request.get_json(silent=True) or {}; message = (body.get("message") or "").strip()
    if not message: return jsonify({"error":"Write a message first."}), 400
    if len(message) > 12000: return jsonify({"error":"Message is too long (12,000 characters maximum)."}), 400
    env = read_env(); provider = current_provider(env)
    model = env.get("MJ_AI_MODEL", "qwen2.5:3b" if provider == "ollama" else "gpt-4.1-mini")
    base = env.get("MJ_AI_BASE_URL", "http://127.0.0.1:11434" if provider == "ollama" else "https://api.openai.com/v1").rstrip("/")
    system = """You are MJ, the single central intelligence of MJ Visuals. You coordinate specialist roles internally (research, creator, developer, media, business, and operations) and return one coherent answer, not separate agent chats. Select the relevant specialist perspective(s), combine their work, identify assumptions, and give an actionable result. Be practical and honest. Never claim a tool, account, model, file, or computer action succeeded unless a real tool result confirms it. You cannot operate the computer through ordinary chat; use only the separately permission-gated Computer Assistant panel. Never ask the user to paste passwords, access tokens, or private credentials into chat. For code tasks, provide complete code and safe installation steps."""
    messages = [{"role":"system","content":system}]
    history = body.get("history") or []
    for entry in history[-12:]:
        if isinstance(entry, dict) and entry.get("role") in ("user","assistant") and isinstance(entry.get("content"),str):
            messages.append({"role":entry["role"],"content":entry["content"][:12000]})
    messages.append({"role":"user","content":message})
    try:
        if provider == "ollama":
            payload = json.dumps({"model":model,"messages":messages,"stream":False,"options":{"temperature":0.65}}).encode()
            req = urllib.request.Request(base + "/api/chat", data=payload, headers={"Content-Type":"application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=180) as response: result = json.loads(response.read().decode())
            answer = result.get("message", {}).get("content", "")
            if not answer: raise ValueError("Ollama returned an empty response.")
            return jsonify({"answer":answer,"model":model,"provider":"ollama"})
        api_key = env.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
        if not api_key:
            return jsonify({"error":"No OpenAI API key is configured. Choose Ollama for local AI or add an OpenAI key."}), 503
        payload = json.dumps({"model":model,"messages":messages,"temperature":0.65}).encode()
        req = urllib.request.Request(base + "/chat/completions", data=payload, headers={"Authorization":"Bearer "+api_key,"Content-Type":"application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=90) as response: result = json.loads(response.read().decode())
        answer = result["choices"][0]["message"]["content"]
        return jsonify({"answer":answer,"model":model,"provider":"openai"})
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:1200]
        return jsonify({"error":f"{provider.title()} returned HTTP {e.code}. Check the selected model and local service. {detail}"}), 502
    except Exception as e:
        hint = " Make sure Ollama is running and the model is installed (ollama list)." if provider == "ollama" else " Check your OpenAI API settings."
        return jsonify({"error":f"Could not reach {provider.title()}: {e}.{hint}"}), 502

@app.post("/api/tasks")
def add_task():
    payload=request.get_json(silent=True) or {}; title=(payload.get("title") or "").strip(); details=(payload.get("details") or "").strip()
    if not title: return jsonify({"error":"Please enter a task title."}),400
    data=load_data(); task={"id":datetime.now().strftime("%Y%m%d%H%M%S%f"),"title":title,"details":details,"status":"Idea","created_at":datetime.now().isoformat(timespec="minutes")}
    data["tasks"].insert(0,task); save_data(data); return jsonify(task),201

@app.patch("/api/tasks/<task_id>")
def update_task(task_id):
    payload=request.get_json(silent=True) or {}; data=load_data()
    for task in data["tasks"]:
        if task["id"]==task_id and payload.get("status") in ["Idea","Research","Scripting","Production","Needs approval","Published"]:
            task["status"]=payload["status"]; save_data(data); return jsonify(task)
    return jsonify({"error":"Task not found or status invalid."}),404

@app.delete("/api/tasks/<task_id>")
def delete_task(task_id):
    data=load_data(); before=len(data["tasks"]); data["tasks"]=[t for t in data["tasks"] if t["id"]!=task_id]
    if len(data["tasks"])==before: return jsonify({"error":"Task not found."}),404
    save_data(data); return jsonify({"ok":True})


# ---- Local computer assistant: opt-in, local-only, bounded actions ----
# The feature is disabled until the user explicitly arms it in the dashboard.
COMPUTER_ARMED = False
COMPUTER_AVAILABLE = importlib.util.find_spec("pyautogui") is not None
COMPUTER_LAST_ACTION = "Not started"

@app.get("/api/computer/status")
def computer_status():
    return jsonify({"available": COMPUTER_AVAILABLE, "armed": COMPUTER_ARMED,
                    "last_action": COMPUTER_LAST_ACTION,
                    "message": "Computer control is local-only and disabled until explicitly armed."})

@app.post("/api/computer/arm")
def computer_arm():
    global COMPUTER_ARMED
    body = request.get_json(silent=True) or {}
    COMPUTER_ARMED = bool(body.get("armed"))
    return jsonify({"ok": True, "armed": COMPUTER_ARMED,
                    "message": "Computer assistant armed." if COMPUTER_ARMED else "Computer assistant stopped."})

@app.post("/api/computer/action")
def computer_action():
    global COMPUTER_LAST_ACTION
    if not COMPUTER_ARMED:
        return jsonify({"error": "Computer assistant is not armed. Enable it in the dashboard first."}), 403
    if not COMPUTER_AVAILABLE:
        return jsonify({"error": "Computer control is not installed. Run: pip install pyautogui"}), 503
    body = request.get_json(silent=True) or {}
    action = body.get("action")
    try:
        import pyautogui
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.15
        if action == "move":
            x, y = int(body.get("x", -1)), int(body.get("y", -1))
            w, h = pyautogui.size()
            if not (0 <= x < w and 0 <= y < h):
                return jsonify({"error": f"Coordinates must be inside the screen ({w}x{h})."}), 400
            pyautogui.moveTo(x, y, duration=0.35)
            COMPUTER_LAST_ACTION = f"Moved pointer to {x}, {y}"
        elif action == "click":
            x, y = body.get("x"), body.get("y")
            if x is not None and y is not None:
                w, h = pyautogui.size(); x, y = int(x), int(y)
                if not (0 <= x < w and 0 <= y < h): return jsonify({"error":"Click coordinates outside screen."}), 400
                pyautogui.click(x, y)
                COMPUTER_LAST_ACTION = f"Clicked at {x}, {y}"
            else:
                pyautogui.click()
                COMPUTER_LAST_ACTION = "Clicked current pointer position"
        elif action == "type":
            value = str(body.get("text", ""))
            if not value or len(value) > 500: return jsonify({"error":"Text must be 1–500 characters."}), 400
            pyautogui.write(value, interval=0.015)
            COMPUTER_LAST_ACTION = f"Typed {len(value)} characters"
        elif action == "key":
            key = str(body.get("key", "")).lower()
            allowed = {"enter", "tab", "esc", "escape", "backspace", "delete", "up", "down", "left", "right", "home", "end", "ctrl", "alt", "shift", "space"}
            if key not in allowed: return jsonify({"error":"Key not allowed. Use a basic navigation key."}), 400
            pyautogui.press("esc" if key == "escape" else key)
            COMPUTER_LAST_ACTION = f"Pressed {key}"
        else:
            return jsonify({"error":"Unsupported action."}), 400
        return jsonify({"ok": True, "last_action": COMPUTER_LAST_ACTION})
    except Exception as exc:
        return jsonify({"error": f"Computer action failed: {exc}"}), 500

@app.post("/api/computer/stop")
def computer_stop():
    global COMPUTER_ARMED
    COMPUTER_ARMED = False
    return jsonify({"ok": True, "armed": False, "message": "Computer assistant stopped."})

@app.get("/api/health")
def health():
    env = read_env(); provider = current_provider(env)
    return jsonify({"ok": True, "app": "MJ Visuals Unified AI Command Center", "model_configured": provider == "ollama" or bool(env.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")), "provider":provider,"model":env.get("MJ_AI_MODEL", "qwen2.5:3b" if provider == "ollama" else "gpt-4.1-mini"), "computer_control_installed": COMPUTER_AVAILABLE})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False, threaded=True)
