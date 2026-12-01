# MCP の CaptureEditorImage / CaptureViewport の結果（JSON に base64 の PNG）を PNG に保存する（見直し用）
#   python tools/unreal/save_capture.py <結果のファイル> <出力.png> [--full]
import base64, io, json, sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding="utf-8"))
d = d.get("returnValue", d)
img = d["image"] if "image" in d else d
im = Image.open(io.BytesIO(base64.b64decode(img["data"]))).convert("RGB")
im.save(dst)
print(dst, im.size)
