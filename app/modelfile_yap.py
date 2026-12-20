import os, json
from iobor_prompt import SYSTEM_PROMPT

try:
    ad = json.load(open(os.path.join(".iobor", "durum.json"), encoding="utf-8"))["model"]
    d = os.path.join("gguf", ad)
    kaynak = "./" + d.replace("\\", "/") + "/" + open(os.path.join(d, ".hazir"), encoding="utf-8").read().strip().replace("\\", "/")
except Exception:
    kaynak = "./iobor_model"
if os.path.exists("iobor.gguf"):
    kaynak = "./iobor.gguf"
with open("Modelfile", "w", encoding="utf-8") as f:
    f.write(f"FROM {kaynak}\n")
    f.write(f'SYSTEM """{SYSTEM_PROMPT}"""\n')
    f.write("PARAMETER temperature 0.6\n")
    f.write("PARAMETER top_p 0.9\n")
print("Modelfile hazır, kaynak:", kaynak)
