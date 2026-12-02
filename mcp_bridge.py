"""Local WeftCut stdio MCP bridge; no remote URLs or automatic approval."""
import json, os, queue, subprocess, threading
from pathlib import Path

class MCP:
    def __init__(self,executable):
        p=Path(executable).resolve(strict=True)
        self.proc=subprocess.Popen([str(p),'mcp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',bufsize=1)
        self.lines=queue.Queue(); self.ident=0
        def read():
            for line in self.proc.stdout: self.lines.put(line)
            self.lines.put(None)
        threading.Thread(target=read,daemon=True).start()
        try:
            self.call('initialize',{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'ManarahStudio','version':'0.4.0'}})
            self.send({'jsonrpc':'2.0','method':'notifications/initialized'})
        except Exception:
            self.close(); raise
    def send(self,obj):
        self.proc.stdin.write(json.dumps(obj,ensure_ascii=False)+'\n'); self.proc.stdin.flush()
    def call(self,method,params=None):
        self.ident+=1; ident=self.ident
        self.send({'jsonrpc':'2.0','id':ident,'method':method,'params':params or {}})
        import time
        deadline=time.monotonic()+120
        while time.monotonic()<deadline:
            try: line=self.lines.get(timeout=max(.1,deadline-time.monotonic()))
            except queue.Empty: raise TimeoutError('MCP server timeout')
            if line is None: raise RuntimeError('MCP server exited')
            try: obj=json.loads(line)
            except json.JSONDecodeError: continue
            if obj.get('id')!=ident: continue
            if 'error' in obj: raise RuntimeError(str(obj['error']))
            return obj['result']
        raise TimeoutError('MCP server timeout')
    def close(self):
        self.proc.terminate()
        try: self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired: self.proc.kill(); self.proc.wait()
    def __enter__(self): return self
    def __exit__(self,*args): self.close()

def catalog(executable):
    with MCP(executable) as m:
        return m.call('tools/list')

def tool_call(executable,name,args):
    if not isinstance(args,dict): raise ValueError('Arguments must be JSON object')
    with MCP(executable) as m:
        names={t['name'] for t in m.call('tools/list').get('tools',[])}
        if name not in names: raise ValueError('Tool not offered by current WeftCut session')
        result=m.call('tools/call',{'name':name,'arguments':args})
        if result.get('isError'): raise RuntimeError(str(result))
        return result
