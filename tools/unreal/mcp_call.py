# エディタの外から、ローカルの unreal-mcp サーバー（.mcp.json の http://127.0.0.1:8000/mcp）の道具を呼ぶ小さなクライアント
#   エディタの中の Python から toolset_registry の execute_tool を asyncio.run で呼ぶと、ゲームスレッドを止めたまま待つので、
#   次のコマを待つ道具（Niagara の RemoveModule など）でエディタが固まる（2026-12-03 に 2 回）。外から呼べばそうならない
#   使い方: from mcp_call import Mcp; m = Mcp(); m.tool("NiagaraToolsets.NiagaraToolset_System", "GetSystemSummary", {...})
#   サーバーはエディタのコンソールで ModelContextProtocol.StartServer を実行して起動しておく。ポートは外に公開しない
import json
import urllib.request

URL = "http://127.0.0.1:8000/mcp"


class McpError(Exception):
    pass


class Mcp:
    def __init__(self, url=URL, timeout=600):
        self.url = url
        self.timeout = timeout
        self.sid = None
        self.n = 0
        r = self._post({"jsonrpc": "2.0", "id": self._id(), "method": "initialize",
                        "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "sot-tools", "version": "1"}}})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, expect=False)

    def _id(self):
        self.n += 1
        return self.n

    def _post(self, body, expect=True):
        req = urllib.request.Request(self.url, data=json.dumps(body).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
        if self.sid:
            req.add_header("Mcp-Session-Id", self.sid)
        with urllib.request.urlopen(req, timeout=self.timeout) as res:
            self.sid = res.headers.get("Mcp-Session-Id") or self.sid
            raw = res.read().decode("utf-8")
        if not expect or not raw.strip():
            return None
        if raw.lstrip().startswith("{"):
            return json.loads(raw)
        last = None
        for line in raw.splitlines():   # text/event-stream: data: {...}
            if line.startswith("data:"):
                last = json.loads(line[5:].strip())
        return last

    def tool(self, toolset, tool, arguments):
        r = self._post({"jsonrpc": "2.0", "id": self._id(), "method": "tools/call",
                        "params": {"name": "call_tool", "arguments": {"toolset_name": toolset, "tool_name": tool, "arguments": arguments}}})
        if r is None:
            raise McpError("no response")
        if "error" in r:
            raise McpError(json.dumps(r["error"], ensure_ascii=False)[:2000])
        res = r["result"]
        text = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
        if res.get("isError"):
            raise McpError(text[:2000])
        try:
            return json.loads(text) if text else None
        except ValueError:
            return text
