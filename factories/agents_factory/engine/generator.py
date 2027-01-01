from __future__ import annotations
import json, re
from pathlib import Path
from typing import Any

TEMPLATES = {
    "basic_assistant": "A standalone conversational AI agent using an OpenAI-compatible chat completions API.",
    "tool_agent": "A conversational agent scaffold with an explicitly invoked safe local calculator command (/calc ...)."
}
ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,48}$")

class AgentGenerator:
    def list_templates(self):
        return [{"id": k, "description": v} for k, v in TEMPLATES.items()]

    def validate(self, spec: dict[str, Any]):
        errors=[]
        if not isinstance(spec, dict): return {"valid": False, "errors": ["specification must be an object"]}
        project=spec.get("project", {})
        agent=spec.get("agent", {})
        provider=spec.get("provider", {})
        if not isinstance(project, dict): errors.append("project must be an object")
        if not isinstance(agent, dict): errors.append("agent must be an object")
        if not isinstance(provider, dict): errors.append("provider must be an object")
        if errors: return {"valid": False, "errors": errors}
        pid=project.get("id", "")
        if not isinstance(pid,str) or not ID_RE.fullmatch(pid): errors.append("project.id must be 3-49 lowercase letters, digits or underscores and start with a letter")
        if not isinstance(project.get("name"),str) or not project.get("name", "").strip(): errors.append("project.name is required")
        template=agent.get("template", "basic_assistant")
        if template not in TEMPLATES: errors.append(f"unsupported agent.template: {template}")
        if not isinstance(agent.get("system_prompt", "You are a helpful assistant."), str): errors.append("agent.system_prompt must be a string")
        if not isinstance(agent.get("model", "gpt-4o-mini"), str) or not agent.get("model", "gpt-4o-mini").strip(): errors.append("agent.model must be a non-empty string")
        base=provider.get("base_url", "https://api.openai.com/v1")
        if not isinstance(base,str) or not base.startswith(("http://", "https://")): errors.append("provider.base_url must be an http(s) URL")
        if not isinstance(provider.get("api_key_env", "OPENAI_API_KEY"), str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", provider.get("api_key_env", "OPENAI_API_KEY")): errors.append("provider.api_key_env must be an environment variable name")
        try: max_tokens=int(agent.get("max_tokens", 800)); assert 1 <= max_tokens <= 8192
        except Exception: errors.append("agent.max_tokens must be between 1 and 8192")
        return {"valid": not errors, "errors": errors}

    def generate(self, spec: dict[str, Any], output_dir: Path):
        check=self.validate(spec)
        if not check["valid"]: raise ValueError("Invalid agent specification: " + "; ".join(check["errors"]))
        project=spec["project"]; agent=spec.get("agent",{}); provider=spec.get("provider",{})
        target=Path(output_dir).expanduser().resolve()
        if target.exists() and any(target.iterdir()): raise FileExistsError(f"Output directory is not empty: {target}")
        target.mkdir(parents=True, exist_ok=True)
        (target/"app").mkdir(exist_ok=True); (target/"tests").mkdir(exist_ok=True)
        config={"project":project,"agent":{"name":agent.get("name",project["name"]),"template":agent.get("template","basic_assistant"),"model":agent.get("model","gpt-4o-mini"),"system_prompt":agent.get("system_prompt","You are a helpful assistant."),"max_tokens":int(agent.get("max_tokens",800)),"temperature":float(agent.get("temperature",0.2))},"provider":{"base_url":provider.get("base_url","https://api.openai.com/v1").rstrip("/"),"api_key_env":provider.get("api_key_env","OPENAI_API_KEY")}}
        files={
          "app/__init__.py":"",
          "app/config.py":'''import json\nfrom pathlib import Path\nCONFIG = json.loads((Path(__file__).resolve().parents[1] / "agent.json").read_text(encoding="utf-8"))\n''',
          "app/provider.py":'''import json, os, urllib.request, urllib.error\nfrom .config import CONFIG\n\ndef chat(messages):\n    cfg=CONFIG["provider"]; agent=CONFIG["agent"]\n    key=os.getenv(cfg["api_key_env"])\n    if not key: raise RuntimeError(f"Missing API key environment variable: {cfg['api_key_env']}")\n    payload={"model":agent["model"],"messages":messages,"temperature":agent["temperature"],"max_tokens":agent["max_tokens"]}\n    req=urllib.request.Request(cfg["base_url"]+"/chat/completions",data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")\n    try:\n        with urllib.request.urlopen(req,timeout=60) as response: data=json.loads(response.read().decode("utf-8"))\n    except urllib.error.HTTPError as exc:\n        detail=exc.read().decode("utf-8",errors="replace")[:1000]\n        raise RuntimeError(f"Provider HTTP {exc.code}: {detail}") from exc\n    choices=data.get("choices") or []\n    if not choices: raise RuntimeError("Provider response has no choices")\n    return choices[0].get("message",{}).get("content", "") or ""\n''',
          "app/tools.py":'''def calculate(expression: str) -> str:\n    """Evaluate basic arithmetic without eval/exec or access to Python objects."""\n    import ast, operator\n    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow,ast.USub:operator.neg,ast.UAdd:operator.pos}\n    def visit(node):\n        if isinstance(node,ast.Expression): return visit(node.body)\n        if isinstance(node,ast.Constant) and type(node.value) in (int,float): return node.value\n        if isinstance(node,ast.BinOp) and type(node.op) in ops:\n            right=visit(node.right)\n            if isinstance(node.op,ast.Pow) and abs(right)>8: raise ValueError("Exponent too large")\n            return ops[type(node.op)](visit(node.left),right)\n        if isinstance(node,ast.UnaryOp) and type(node.op) in ops: return ops[type(node.op)](visit(node.operand))\n        raise ValueError("Only basic arithmetic is allowed")\n    tree=ast.parse(expression,mode="eval")\n    result=visit(tree)\n    if abs(result)>10**12: raise ValueError("Result out of range")\n    return str(result)\n\nTOOLS={"calculator":calculate}\n''',
          "app/agent.py":'''from .provider import chat\nfrom .config import CONFIG\n\ndef run_agent(user_message: str, chat_fn=chat):\n    if not isinstance(user_message,str) or not user_message.strip(): raise ValueError("Message cannot be empty")\n    if CONFIG["agent"]["template"] == "tool_agent" and user_message.startswith("/calc "):\n        from .tools import calculate\n        return calculate(user_message[6:].strip())\n    messages=[{"role":"system","content":CONFIG["agent"]["system_prompt"]},{"role":"user","content":user_message}]\n    return chat_fn(messages)\n''',
          "app/main.py":'''import argparse\nfrom .agent import run_agent\n\ndef main():\n    parser=argparse.ArgumentParser(description="Standalone AI Agent")\n    parser.add_argument("message", nargs="?", help="Message to send to the agent")\n    args=parser.parse_args()\n    message=args.message or input("You: ")\n    try: print("Agent:",run_agent(message))\n    except Exception as exc: parser.exit(1,f"Error: {exc}\\n")\n\nif __name__ == "__main__": main()\n''',
          "tests/test_agent.py":'''from app.agent import run_agent\n\ndef test_agent_without_network():\n    def fake(messages):\n        assert messages[0]["role"]=="system"\n        assert messages[1]["content"]=="Hello"\n        return "Hello back"\n    assert run_agent("Hello",chat_fn=fake)=="Hello back"\n\ndef test_tool_agent_calculator():\n    from app.config import CONFIG\n    if CONFIG["agent"]["template"] == "tool_agent":\n        assert run_agent("/calc (12 + 8) * 3") == "60"\n''',
          "requirements.txt":"# Standard library only. No runtime dependencies.\n",
          ".env.example":f"{config['provider']['api_key_env']}=replace_with_your_api_key\n",
          ".gitignore":".venv/\n__pycache__/\n.pytest_cache/\n.env\n",
          "agent.json":json.dumps(config,ensure_ascii=False,indent=2)+"\n",
          "README.md":f'''# {project['name']}\n\nStandalone AI agent generated by Universal JSON AI Harness Agents Factory. It runs independently of the Harness.\n\n## Requirements\n- Python 3.10+\n- API key for an OpenAI-compatible Chat Completions endpoint\n\n## Setup (Windows PowerShell)\n```powershell\npy -3 -m venv .venv\n.\\.venv\\Scripts\\Activate.ps1\nCopy-Item .env.example .env\n$env:{config['provider']['api_key_env']}="YOUR_API_KEY"\npython -m app.main "Hello, agent"\n```\n\n## Setup (Linux/macOS)\n```bash\npython3 -m venv .venv\nsource .venv/bin/activate\nexport {config['provider']['api_key_env']}="YOUR_API_KEY"\npython -m app.main "Hello, agent"\n```\n\nConfigure endpoint and model in `agent.json`. Do not commit API keys. The generated project has no Harness runtime dependency.\n\n## Test offline\n```bash\npython -m pytest\n```\n'''
        }
        for rel,content in files.items(): (target/rel).write_text(content,encoding="utf-8")
        return {"status":"generated","project_id":project["id"],"template":config["agent"]["template"],"output_dir":str(target),"files_created":len(files),"standalone":True}
