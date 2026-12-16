"""İki sistem promptunu çalıştırır, karşılaştırmayı rapora ekler ve repo ZIP'i üretir."""
import json
from pathlib import Path
import subprocess
import sys
import zipfile
from core import ROOT,MODEL

def summary(data):
    v1,v2 = [data['runs'][v]['rows'] for v in ('v1','v2')]
    def names(pairs):
        return ', '.join(pairs) or 'yok'
    improved = names(x['case']['name'] for x,y in zip(v1,v2) if not x['exact'] and y['exact'])
    lost = names(x['case']['name'] for x,y in zip(v1,v2) if x['exact'] and not y['exact'])
    issues=[r for r in v2 if not r['exact']]
    if any('error' in r for r in issues):
        action="Biçim hatalarını azaltmak için JSON şemasını model çağrısında da zorunlu tutmayı denerim."
    elif any(r['fp'] for r in issues):
        action="Fazladan kayıtları azaltmak için ikinci bir denetimde her satırın gerçekten bir yükümlülük içerip içermediğini sınarım."
    elif issues:
        action="Eksik kayıtlar için dolaylı emir örneklerini artırıp farklı duyurularda yeniden ölçerim."
    else:
        action="Tüm bu örnekler eşleşti. Sonraki deneyde bir olayın farklı satırlara yayıldığı uzun duyuruları sınarım."
    return f"""## Hata analizi

V2 ile düzeltilen senaryolar — {improved}.

V2 ile kaybedilen senaryolar — {lost}.

{action}

Aynı model ve çıktı denetimi kullanıldı. V2’de rol, örnek ve kısıtlar birlikte değişti. Her birinin etkisini ayrı ölçmek için bir sonraki deneyde her seferinde tek bileşeni kaldırmak gerekir.
"""

def package(data):
    if any(not any('result' in row for row in r['rows']) for r in data['runs'].values()):
        raise RuntimeError('Bir sürümde geçerli çıktı yok. results/comparison.json dosyasını incele.')
    s=(ROOT/'RAPOR.md').read_text(encoding='utf8').split('## Model deneyi')[0]
    comparison=(ROOT/'results/comparison.md').read_text(encoding='utf8')
    s+='## Model deneyi\n\n'+comparison.replace('# Aynı modelde','### Aynı modelde').replace('\n## ','\n### ')+'\n'+summary(data)
    (ROOT/'RAPOR.md').write_text(s,encoding='utf8')
    dest=ROOT.parent/'DuyuruRadar_Sonuc.zip'
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        paths=['app.py','core.py','evaluate.py','experiment.py','README.md','RAPOR.md','.gitignore','Baslat.bat','Deney.bat',
               'prompts/*.txt','web/*.html','web/*.css','web/*.js','tests/*.py','tests/*.json',
               'results/rules.*','results/tests.txt','results/comparison.*']
        for pattern in paths:
            for p in sorted(ROOT.glob(pattern)):
                z.write(p, 'DuyuruRadar/'+p.relative_to(ROOT).as_posix())
    print('Arşiv hazır:',dest)
    return dest

if __name__=='__main__':
    print('Model:',MODEL,'• 12 senaryo, 24 çağrı. İlk çağrıda model yüklenir.',flush=True)
    if MODEL!='qwen2.5:7b':
        raise SystemExit('Deney raporu qwen2.5:7b için hazırlanmıştır. RADAR_MODEL ayarını kaldırın.')
    subprocess.run([sys.executable,'evaluate.py','--llm'],cwd=ROOT,check=True)
    package(json.loads((ROOT/'results/comparison.json').read_text(encoding='utf8')))
