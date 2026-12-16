"""Aynı on iki duyuruda kurallı sistem veya iki prompt sürümünü değerlendirir."""
import json
import argparse
import datetime
import hashlib
import time
from core import ROOT,MODEL,TEMP,analyze

def score(expected,events):
    gold={tuple(t) for t in expected}
    actual={(e["kind"],e["line"],e["date"],e["time"]) for e in events}
    return dict(exact=gold==actual,tp=len(gold&actual),fp=len(actual-gold),fn=len(gold-actual))

def metrics(rows):
    tp,fp,fn=(sum(r[k] for r in rows) for k in ('tp','fp','fn'))
    return dict(exact=sum(r['exact'] for r in rows),count=len(rows),
                errors=sum("error" in r for r in rows),tp=tp,fp=fp,fn=fn,
                f1=round(2*tp/(2*tp+fp+fn),3) if tp+fp+fn else None)

def run(version,cases):
    rows=[]
    for c in cases:
        start=time.monotonic()
        try:
            result=analyze(c['text'],version)
            row=dict(result=result,**score(c['expected'],result['events']))
        except ValueError as err:
            row=score(c['expected'],[])
            row.update(exact=False,error=str(err))
        row.update(case=c,ms=round(1000*(time.monotonic()-start)))
        rows.append(row)
        print(version,c['name'],'OK' if row['exact'] else 'FARK',flush=True)
    return dict(rows=rows,metrics=metrics(rows))

def report(data):
    versions=list(data['runs'])
    title='Kurallı sistem • Dil modeli kullanılmadı' if versions==['rules'] else 'Aynı modelde prompt karşılaştırması'
    lines=['# '+title,'',data['timestamp'],'']
    if data['model']:
        lines+=['Model etiketi `'+data['model']+'` · temperature 0 · seed 42','']
    lines+=['| Yöntem | Tam eşleşme | Olay F1 | Fazla | Eksik | Biçim hatası |',
           '| --- | --- | --- | --- | --- | --- |']
    for v,r in data['runs'].items():
        m=r['metrics']
        lines.append(f"| {v} | {m['exact']}/{m['count']} | {m['f1']} | {m['fp']} | {m['fn']} | {m['errors']} |")
    lines+=['','| Senaryo | '+' | '.join(versions)+' |','| --- |'+' --- |'*len(versions)]
    for rows in zip(*(r['rows'] for r in data['runs'].values())):
        lines.append('| '+rows[0]['case']['name']+' | '+' | '.join(
          'Geçti' if r['exact'] else ('Hata' if 'error' in r else f"+{r['fp']} / −{r['fn']}") for r in rows)+' |')
    lines+=['','## Ayrı kümelerde tam eşleşme','','| Yöntem | Geliştirme | Sınama |','|---|---|---|']
    for v,r in data['runs'].items():
        scores=[]
        for part in ('geliştirme','sınama'):
            selected=[row for row in r['rows'] if row['case']['split']==part]
            scores.append(str(sum(row['exact'] for row in selected))+'/'+str(len(selected)))
        lines+=['| '+v+' | '+' | '.join(scores)+' |']
    if data['model']:
        a,b=(data['runs'][v] for v in versions)
        diff=b['metrics']['exact']-a['metrics']['exact']
        lines+=['','## Gözlem','',f"V2 ile V1 arasındaki tam eşleşme farkı {diff:+d} senaryo. " +
           "Sonuç yalnızca bu küçük veri kümesine aittir. Birden çok prompt değişikliği birlikte denenmiştir.",'']
        for x,y in zip(a['rows'],b['rows']):
            if x is a['rows'][0] or not (x['exact'] and y['exact']):
                lines+=['### '+x['case']['name'],'',x['case']['text'],'',
                        'Beklenen kayıtlar `'+json.dumps(x['case']['expected'],ensure_ascii=False)+'`','']
                for name,row in [('V1',x),('V2',y)]:
                    raw=row['error'] if 'error' in row else row['result']['raw']
                    lines+=[name+' · `'+json.dumps(raw,ensure_ascii=False)+'`','']
    return '\n'.join(lines+['','+ fazla, − eksik olay sayısını gösterir. Tam eşleşme için tür, satır, tarih ve saat birlikte doğru olmalıdır.',''])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--llm',action='store_true')
    args=parser.parse_args()
    cases=json.loads((ROOT/'tests/cases.json').read_text(encoding='utf8'))
    versions=['v1','v2'] if args.llm else ['rules']
    data=dict(timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
              model=MODEL if args.llm else None,temperature=TEMP if args.llm else None,
              prompts={v:hashlib.sha256((ROOT/'prompts'/f'{v}.txt').read_bytes()).hexdigest()
                       for v in versions if v!='rules'},runs={})
    try:
        for version in versions:
            data['runs'][version]=run(version,cases)
    except RuntimeError as err:
        raise SystemExit(str(err)+' Bu çalışma için sonuç dosyası oluşturulmadı.')
    path=ROOT/'results'/('comparison' if args.llm else 'rules')
    path.parent.mkdir(exist_ok=True)
    path.with_suffix('.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
    path.with_suffix('.md').write_text(report(data),encoding='utf8')
    print('Sonuçlar',path.with_suffix('.md'))

if __name__=='__main__':
    main()
