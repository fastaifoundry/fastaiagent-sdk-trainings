# Setup — do this BEFORE the session (10 minutes)

You need **Python 3.10+**, an **IDE** (VS Code / PyCharm), and **your own LLM API key**
(OpenAI works out of the box; the labs use `gpt-4o-mini`, which is cheap).

## 1. Get the code
```bash
# however you received it — clone or unzip — then:
cd trainings
```

## 2. Create a virtual environment
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

## 3. Install
```bash
pip install -r requirements.txt   # installs fastaiagent[ui]
```

## 4. Set your API key
```bash
export OPENAI_API_KEY=sk-...       # Windows PowerShell: $env:OPENAI_API_KEY="sk-..."
export FASTAIAGENT_UI_ENABLED=1
```
> Put it in your shell profile (`~/.zshrc` / `~/.bashrc`) so it survives new terminals.

## 5. Smoke test (30 seconds)
```bash
python labs/lab1_hello_agent/solution.py
```
You should see a friendly answer about order **NC-100001**, a `Tools : ['order_status']`
line, and a `Trace :` id. If you do — **you're ready.** 🎉

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `OPENAI_API_KEY not set` / 401 | Re-run the `export` in the *same* terminal; check the key is active and has credit. |
| `command not found: python` | Try `python3` (and `python3 -m venv`). |
| `fastaiagent: command not found` | Your venv isn't active — re-run `source .venv/bin/activate`. |
| `ModuleNotFoundError: fastaiagent` | `pip install -r requirements.txt` inside the activated venv. |
| Local UI port 7842 busy | `fastaiagent ui --port 7900` |
| UI asks for a password | First run sets one (stored locally). In class, skip it: `fastaiagent ui --no-auth`. |
| Corporate proxy blocks the LLM call | Set `HTTPS_PROXY`, or use a provider you can reach (`LLMClient(provider="groq", model="llama-3.1-70b-versatile")` + `GROQ_API_KEY`). |
| Behind a firewall, want offline | The SDK ships `TestModel` (`from fastaiagent.testing import TestModel`) — swap it for `LLMClient` to run with no network. |

## Cost
The whole day is well under **$1** of API usage per person on `gpt-4o-mini`.
