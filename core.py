"""Duyuru Radar • dil modeli olay seçer, Python kaynak metinden zamanı okur."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parent
MODEL = os.getenv("RADAR_MODEL", "qwen2.5:7b")
URL = "http://127.0.0.1:11434/api/chat"
TEMP = 0
MONTHS = "ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık".split()
DATE = re.compile(r'(?<!\d)(\d{1,2})(?:[./-](\d{1,2})[./-]|\s+('+'|'.join(MONTHS)+r')\s+)(\d{4})(?!\d)')
TIME = re.compile(r'(?<![\d./])([01]?\d|2[0-3])[:.]([0-5]\d)(?![\d.]\d|\d)')
KINDS = {"teslim":r"\b(?:teslim|son gönder|son yükle|son tarih|yükleme son)",
         "sınav":r"\b(?:final|vize|sınav|quiz|bütünleme)", "sunum":r"\bsunum"}
SKIP = r"\b(?:iptal|eski|önceki talimat|örnek|uydur|yoktur|yapılmayacak|sınav kapsam|teslim biçimi)"

def lower(text):
    return text.translate(str.maketrans("İI","iı")).lower()

def lines_of(text):
    if not isinstance(text,str) or len(text)>5000:
        raise ValueError("En fazla 5000 karakterlik bir duyuru gir.")
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    if not 1 <= len(lines) <= 60:
        raise ValueError("1–60 dolu satır gir. Her olayı tarihiyle birlikte aynı satıra yaz.")
    return lines

def rules(lines):
    events = []
    for i, line in enumerate(lines,1):
        s = lower(line)
        if not re.search(SKIP,s):
            for kind, pattern in KINDS.items():
                if re.search(pattern,s):
                    events.append({"kind":kind,"line":i})
    return {"events":events}

def ask_model(lines,version):
    system = (ROOT/'prompts'/f'{version}.txt').read_text(encoding="utf-8")
    data = "\n".join(f"{i} | {s}" for i,s in enumerate(lines,1))
    payload = dict(model=MODEL,stream=False,format="json",
                   options=dict(temperature=TEMP,num_ctx=8192,num_predict=2048,seed=42),
                   messages=[dict(role="system",content=system),dict(role="user",content=data)])
    request = urllib.request.Request(URL,json.dumps(payload,ensure_ascii=False).encode(),
                                     {"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(request,timeout=360) as response:
            body = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Ollama HTTP {exc.code}. Model adını ve kurulumu kontrol et: {MODEL}") from exc
    except (OSError,TimeoutError) as exc:
        raise RuntimeError("Ollama'ya ulaşılamadı. Yerel servisi başlat veya kurallı denemeyi seç.") from exc
    try:
        if body.get("done_reason")=="length":
            raise ValueError("Model yanıtı kesildi. Daha kısa bir duyuru ile tekrar dene.")
        return json.loads(body["message"]["content"])
    except (KeyError,TypeError,json.JSONDecodeError,AttributeError) as exc:
        raise ValueError("Model okunabilir bir JSON yanıtı üretmedi.") from exc

def parse_time(line):
    s = lower(line)
    dates = list(DATE.finditer(s))
    times = list(TIME.finditer(DATE.sub(" ",s)))
    day = hour = None
    notes = []
    if len(dates)==1:
        d,m,name,y = dates[0].groups()
        try:
            day = dt.date(int(y),int(m) if m else MONTHS.index(name)+1,int(d)).isoformat()
        except ValueError:
            notes.append("Geçersiz takvim tarihi")
    elif dates:
        notes.append("Birden çok tarih var. Satırları ayır")
    else:
        notes.append("Tam tarih bulunamadı")
    if len(times)==1:
        hour = f"{int(times[0][1]):02}:{times[0][2]}"
    elif times:
        notes.append("Birden çok saat var")
    else:
        notes.append("Saat bulunamadı")
    return day,hour,notes

def validate(raw,lines):
    if type(raw)!=dict or set(raw)!={"events"} or type(raw["events"])!=list:
        raise ValueError("Beklenen events dizisi yok.")
    events, seen = [], set()
    for e in raw["events"]:
        if type(e)!=dict or set(e)!={"kind","line"}:
            raise ValueError("Olay şeması geçersiz.")
        kind, n = e["kind"],e["line"]
        if type(n)!=int or not 1<=n<=len(lines) or type(kind)!=str or kind not in KINDS:
            raise ValueError("Geçersiz tür veya kaynak satırı.")
        if (kind,n) in seen:
            continue
        seen.add((kind,n))
        line = lines[n-1]
        date,time,notes = parse_time(line)
        events.append(dict(kind=kind,line=n,source=line,date=date,time=time,notes=notes))
    for e in events:
        e["collision"]=bool(e["date"] and e["time"] and any(
            o is not e and (o["date"],o["time"])==(e["date"],e["time"]) for o in events))
    return sorted(events,key=lambda e:(e["date"] or "9999",e["time"] or "99",e["line"],e["kind"]))

def analyze(text,version):
    if version not in ("rules","v1","v2"):
        raise ValueError("Geçersiz analiz yöntemi.")
    lines = lines_of(text)
    raw = rules(lines) if version=="rules" else ask_model(lines,version)
    return dict(version=version,model=None if version=="rules" else MODEL,
                events=validate(raw,lines),raw=raw)
