import os, time, math, torch
from datasets import load_dataset
from ortak import profil, PROFILLER, dev, modeli_yukle, lora_ekle

TOKEN_HEDEF = 5_000_000      # CPU testi: 5M. GPU'da 100M-300M
BLOCK = 512
BATCH = 2
GRAD_ACC = 8
LR = 1e-4
OUT = "iobor_base"

p = profil()
tok, model = modeli_yukle(PROFILLER[p]["taban"], tok_id=PROFILLER[p]["sohbet"])
model = lora_ekle(model, r=64)

KAYNAKLAR = [("wikimedia/wikipedia", "20231101.tr"), ("HuggingFaceFW/fineweb-2", "tur_Latn")]


def metin_akisi():
    its = []
    for ad, cfg in KAYNAKLAR:
        try:
            its.append(iter(load_dataset(ad, cfg, split="train", streaming=True)))
            print("Kaynak:", ad)
        except Exception as e:
            print("Olmadı:", ad, "-", type(e).__name__)
    if os.path.exists("ham_veri.txt"):
        def yerel():
            with open("ham_veri.txt", encoding="utf-8") as f:
                for par in f.read().split("\n\n"):
                    yield {"text": par}
        its.append(yerel())
        print("Kaynak: ham_veri.txt")
    if not its:
        raise SystemExit("Kaynak açılmadı. ham_veri.txt koy (paragraflar arası boş satır).")
    while its:
        for it in list(its):
            try:
                yield next(it)["text"]
            except StopIteration:
                its.remove(it)


print("Token hazırlanıyor...")
bloklar, buf = [], []
for t in metin_akisi():
    if not t or len(t) < 200:
        continue
    buf += tok(t, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    while len(buf) >= BLOCK:
        bloklar.append(buf[:BLOCK])
        buf = buf[BLOCK:]
    if len(bloklar) * BLOCK >= TOKEN_HEDEF:
        break
print(f"{len(bloklar) * BLOCK:,} token hazır")
data = torch.tensor(bloklar, dtype=torch.long)
perm = torch.randperm(len(data))

opt = torch.optim.AdamW([q for q in model.parameters() if q.requires_grad], lr=LR, weight_decay=0.01)
toplam = len(data) // (BATCH * GRAD_ACC)


def lr_at(s):
    w = max(1, int(toplam * 0.05))
    if s < w:
        return LR * (s + 1) / w
    return LR * 0.5 * (1 + math.cos(math.pi * (s - w) / max(1, toplam - w)))


model.train()
t0 = time.time()
for s in range(toplam):
    for g in range(GRAD_ACC):
        i = (s * GRAD_ACC + g) * BATCH
        xb = data[perm[i:i + BATCH]].to(dev)
        loss = model(input_ids=xb, labels=xb).loss
        (loss / GRAD_ACC).backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    for pg in opt.param_groups:
        pg["lr"] = lr_at(s)
    opt.step()
    opt.zero_grad(set_to_none=True)
    if (s + 1) % 10 == 0:
        print(f"Adım {s+1}/{toplam} | Kayıp {loss.item():.4f} | {time.time()-t0:.0f} sn")

model = model.merge_and_unload()
model.config.use_cache = True
model.save_pretrained(OUT)
tok.save_pretrained(OUT)
print("Bitti ->", OUT)