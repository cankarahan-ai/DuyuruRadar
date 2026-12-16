'use strict';
const $=id=>document.getElementById(id);
const labels={'teslim':['Teslim',''],'sınav':['Sınav','exam'],'sunum':['Sunum','talk']};
let cases=[],model='',saved=[];
function add(parent,tag,text,css=''){
  const el=document.createElement(tag);el.textContent=text;el.className=css;
  parent.append(el);return el;
}
function reset(){
  saved=[];$('download').hidden=true;
  $('count').textContent=Array.from($('text').value).length+' / 5000';
  $('out').replaceChildren();
  add($('out'),'p','Analiz ettiğinde tarihleri ve kaynak satırlarını burada göreceksin.','empty');
  $('hint').textContent=$('mode').value==='rules'?'Anahtar kelimelerle çalışır. Dil modeli kullanılmaz.':'Yerel model · '+model+' · Ollama açık olmalı.';
}
function choose(){
  $('text').value=cases[$('example').value]?.text || '';reset();
}
function render(result){
  const out=$('out'),events=result.events;
  const title=result.model?result.version.toUpperCase()+' · '+result.model:'Kurallı deneme';
  add(out,'p',title+'  /  '+events.length+' olay','status');
  if(events.some(e=>e.collision))add(out,'p','Aynı gün ve saatte birden fazla kayıt var. Teslimleri önceden tamamlamayı planla.','warn');
  if(!events.length)add(out,'p','Olay bulunamadı. Duyuruyu kontrol et.','empty');
  for(const e of events){
    const a=add(out,'article',''),line=add(a,'div','','line');
    const [kind,css]=labels[e.kind];
    add(line,'span',kind,'tag '+css);add(line,'span','Kaynak · Satır '+e.line,'secondary');
    const date=e.date?new Date(e.date+'T12:00:00').toLocaleDateString('tr-TR',{day:'numeric',month:'long',year:'numeric'}):'Tarih belirsiz';
    add(a,'h3',date+' · '+(e.time||'Saat belirsiz'));
    add(a,'blockquote',e.source);
    if(e.notes.length)add(a,'p',e.notes.join(' · '),'warn');
  }
}
async function run(){
  const text=$('text').value,mode=$('mode').value,out=$('out');
  reset();out.replaceChildren();
  const buttons=['run','example','text','clear','mode'];
  buttons.forEach(id=>$(id).disabled=true);
  try{
    for(const version of mode==='compare'?['v1','v2']:[mode]){
      const loading=add(out,'p',version.toUpperCase()+' çalışıyor…','empty');
      try{
        const r=await fetch('/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text,version})});
        const data=await r.json();
        if(!r.ok)throw new Error(data.error);
        saved.push(data);render(data);
      }catch(err){add(out,'p',version.toUpperCase()+' · '+err.message,'failure')}
      finally{loading.remove()}
    }
  }finally{
    buttons.forEach(id=>$(id).disabled=false);$('download').hidden=!saved.length;
  }
  if(innerWidth<801)out.parentElement.scrollIntoView({block:'start'});
}
$('run').onclick=run;
$('mode').onchange=reset;$('example').onchange=choose;
$('clear').onclick=()=>{$('example').value='';choose();$('text').focus()};
$('text').oninput=()=>{$('example').value='';reset()};
$('help').onclick=()=>$('info').showModal();
$('download').onclick=()=>{
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify(saved,null,2)],{type:'application/json'}));
  a.download='duyuru-radar.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
};
async function init(){
  const r=await fetch('/examples');({cases,model}=await r.json());
  $('example').add(new Option('Kendi duyurum',''));
  cases.forEach((c,i)=>$('example').add(new Option(c.name,i)));
  $('example').value='0';choose();
  if(innerWidth>=801)await run();
}
init().catch(()=>add($('out'),'p','Yerel sunucuyu başlatıp sayfayı yenile.','failure'));
