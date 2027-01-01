from __future__ import annotations
import json, sys
from pathlib import Path
from engine.generator import AgentGenerator
ROOT=Path(__file__).resolve().parent
GENERATOR=AgentGenerator()
class RPCError(Exception):
    def __init__(self,code,message,data=None): self.code,self.message,self.data=code,message,data

def dispatch(method,params):
    params=params or {}
    if method=="factory.describe": return json.loads((ROOT/"factory.json").read_text(encoding="utf-8"))
    if method=="factory.health": return {"status":"ok","factory":"agents_factory","version":"3.0.0"}
    if method=="factory.templates.list": return {"templates":GENERATOR.list_templates()}
    if method=="factory.validate":
        if "specification" not in params: raise RPCError(-32602,"Missing parameter: specification")
        return GENERATOR.validate(params["specification"])
    if method=="factory.generate":
        spec,out=params.get("specification"),params.get("output_dir")
        if spec is None or not out: raise RPCError(-32602,"Required parameters: specification, output_dir")
        try: return GENERATOR.generate(spec,Path(out))
        except Exception as exc: raise RPCError(-32021,str(exc))
    if method=="factory.status": return {"status":"idle","active_jobs":0}
    raise RPCError(-32601,f"Method not found: {method}")

def handle(req):
    if not isinstance(req,dict) or req.get("jsonrpc")!="2.0" or "method" not in req:
        return {"jsonrpc":"2.0","id":req.get("id") if isinstance(req,dict) else None,"error":{"code":-32600,"message":"Invalid Request"}}
    try:
        result=dispatch(req["method"],req.get("params",{}))
        return None if "id" not in req else {"jsonrpc":"2.0","id":req["id"],"result":result}
    except RPCError as exc:
        error={"code":exc.code,"message":exc.message}
        if exc.data is not None: error["data"]=exc.data
        return {"jsonrpc":"2.0","id":req.get("id"),"error":error}
    except Exception as exc:
        return {"jsonrpc":"2.0","id":req.get("id"),"error":{"code":-32603,"message":"Internal error","data":str(exc)}}

def main():
    for line in sys.stdin:
        if not line.strip(): continue
        try:
            response=handle(json.loads(line))
            if response is not None: print(json.dumps(response,ensure_ascii=False),flush=True)
        except Exception as exc: print(f"Request failed: {exc}",file=sys.stderr,flush=True)
if __name__=="__main__": main()
