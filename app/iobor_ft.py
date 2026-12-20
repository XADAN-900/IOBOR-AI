import os, json, time, random, torch
from datasets import load_dataset
from ortak import profil, PROFILLER, dev, modeli_yukle, lora_ekle
from iobor_prompt import SYSTEM_PROMPT

N_ORNEK = 500          # çalıştığını görünce 5000, GPU'da 20000
MAX_LEN = 1024
BATCH = 2
GRAD_ACC = 4
EPOCH = 1
LR = 2e-4
TABAN_KLASOR = None    # pretrain_tr.py yaptıysan: "iobor_base"

model_id = TABAN_KLASOR or PROFILLER[profil()]["sohbet"]
tok, model = modeli_yukle(model_id, tok_id=PROFILLER[profil()]["sohbet"])
model = lora_ekle(model, r=32)


# ---------------- VERİ ----------------
def satirlari_ver():
    if os.path.exists("veri.jsonl"):
        print("Veri: veri.jsonl (yerel)")
        with open("veri.jsonl", encoding="utf-8") as f:
            for l in f:
                if l.strip():
                    yield json.loads(l)
        return
    for ad in ["TFLai/Turkish-Alpaca", "malhajar/alpaca-gpt4-tr", "merve/turkish_instructions"]:
        try:
            it = iter(load_dataset(ad, split="train", streaming=True))
            ilk = next(it)
            print("Veri seti:", ad)
            yield ilk
            yield from it
            return
        except Exception as e:
            print("Olmadı:", ad, "-", type(e).__name__)
    raise SystemExit('Veri açılmadı. veri.jsonl koy: {"instruction": "...", "output": "..."}')


def sablon(msgs, **kw):
    return tok.apply_chat_template(msgs, tokenize=False, enable_thinking=False, **kw)


def ornek_yap(soru, cevap):
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": soru}]
    p_text = sablon(msgs, add_generation_prompt=True)
    f_text = sablon(msgs + [{"role": "assistant", "content": cevap}])
    k = 0
    for a, b in zip(p_text, f_text):
        if a != b:
            break
        k += 1
    p_ids = tok(f_text[:k], add_special_tokens=False)["input_ids"]
    f_ids = tok(f_text, add_special_tokens=False)["input_ids"][:MAX_LEN]
    n = min(len(p_ids), len(f_ids))
    labels = [-100] * n + f_ids[n:]
    if all(l == -100 for l in labels):
        return None            # cevap kesilmiş, atla
    return f_ids, labels


print("Veri hazırlanıyor...")
ornekler = []
for s in satirlari_ver():
    soru = (s.get("instruction") or "").strip()
    ek = (s.get("input") or "").strip()
    if ek:
        soru += "\n" + ek
    cevap = (s.get("output") or "").strip()
    if soru and cevap:
        o = ornek_yap(soru, cevap)
        if o:
            ornekler.append(o)
    if len(ornekler) >= N_ORNEK:
        break
print(len(ornekler), "örnek hazır")
random.shuffle(ornekler)


def batch_yap(liste):
    m = max(len(x[0]) for x in liste)
    ids = torch.full((len(liste), m), tok.pad_token_id, dtype=torch.long)
    lab = torch.full((len(liste), m), -100, dtype=torch.long)
    att = torch.zeros((len(liste), m), dtype=torch.long)
    for i, (a, b) in enumerate(liste):
        ids[i, :len(a)] = torch.tensor(a)
        lab[i, :len(b)] = torch.tensor(b)
        att[i, :len(a)] = 1
    return ids.to(dev), att.to(dev), lab.to(dev)


# ---------------- EĞİTİM ----------------
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR)
model.train()
toplam = EPOCH * (len(ornekler) // (BATCH * GRAD_ACC))
t0, adim, mikro, son_kayip = time.time(), 0, 0, []

for ep in range(EPOCH):
    for i in range(0, len(ornekler) - BATCH + 1, BATCH):
        ids, att, lab = batch_yap(ornekler[i:i + BATCH])
        loss = model(input_ids=ids, attention_mask=att, labels=lab).loss
        (loss / GRAD_ACC).backward()
        son_kayip.append(loss.item())
        mikro += 1
        if mikro % GRAD_ACC == 0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            opt.zero_grad(set_to_none=True)
            adim += 1
            if adim % 5 == 0:
                ort = sum(son_kayip[-20:]) / len(son_kayip[-20:])
                print(f"Adım {adim}/{toplam} | Kayıp {ort:.4f} | {time.time()-t0:.0f} sn")

model = model.merge_and_unload()
model.config.use_cache = True
model.save_pretrained("iobor_model")
tok.save_pretrained("iobor_model")
print("Bitti -> iobor_model/")

# hızlı test
model.eval()
msgs = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": "Sen kimsin?"}]
x = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt",
                            return_dict=True, enable_thinking=False).to(dev)
with torch.no_grad():
    out = model.generate(**x, max_new_tokens=60, do_sample=False)
print("Test:", tok.decode(out[0][x["input_ids"].shape[1]:], skip_special_tokens=True))