const $ = id => document.getElementById(id);
const format = value => value.toLocaleString('en-CA');
const url = new URL(location.href);
const text = (tag,value) => {
  const el=document.createElement(tag);
  el.textContent=value;
  return el;
};
const link = (label,params) => {
  const a=text('a',label);
  a.href='?'+new URLSearchParams(params);
  return a;
};
async function load(path) {
  const response=await fetch(new URL('data/facility-reports/'+path,import.meta.url));
  if (!response.ok) throw new Error('Could not load facility records');
  return response.json();
}
function table(head,rows) {
  const wrap=document.createElement('div'), t=document.createElement('table');
  wrap.className='scroll';
  const tr=t.createTHead().insertRow();
  for (const h of head) tr.append(text('th',h));
  const body=t.createTBody();
  for (const row of rows) {
    const data=body.insertRow();
    for (const value of row) data.append(text('td',value ?? 'Unreported'));
  }
  wrap.append(t);
  return wrap;
}
function dropdown(caption,values,first) {
  const label=text('label',caption), select=document.createElement('select');
  if (first) select.add(new Option(first,''));
  for (const [key,title] of values) select.add(new Option(title,key));
  label.append(select);
  return [label,select];
}
const buckets=new Map();
let index,releaseGroups,rows,exact,npri,shown=20;
function details(f,open) {
  const gh=f[0].startsWith('G');
  const li=document.createElement('li'), detail=document.createElement('details'), box=document.createElement('div');
  li.append(text('h3',f[1]),text('p',[gh?'GHGRP':'NPRI',f[0],f[3],f[4],f[5]+'–'+f[6]].filter(Boolean).join(' · ')),detail);
  detail.append(text('summary',gh?'Greenhouse gas history':'Disposal and transfer routes'),box);
  detail.addEventListener('toggle',async()=>{
    if (!detail.open || box.dataset.state) return;
    box.dataset.state='loading';
    const bucket=[...f[0]].reduce((sum,c)=>sum+c.codePointAt(0),0)%127;
    try {
      if (!buckets.has(bucket)) buckets.set(bucket,load(bucket+'.json'));
      const records=(await buckets.get(bucket))[f[0]];
      const earlier=Number(f[5]), latest=Number(f[6]);
      if (gh) {
        const [control,select]=dropdown('Indicator',[['total','Total emissions (tonnes CO₂e)'],...index.indicators.map((label,i)=>[String(i),label])]);
        const view=document.createElement('div');
        const draw=()=>{
          const values=records.map(r=>[r[0],select.value==='total'?r[2]:r[3].find(([i])=>String(i)===select.value)?.[1],r[1]||'Unreported']);
          view.replaceChildren(table(['Reporting year',select.selectedOptions[0].textContent,'NPRI ID in filing'],values));
        };
        select.onchange=draw;
        box.replaceChildren(control,view);
        draw();
        for (const id of f[8]) {
          if (releaseGroups[id]) {
            const release=text('a','NPRI releases for '+id);
            release.href='../?'+new URLSearchParams({group:releaseGroups[id],npri:id});
            box.append(release,document.createTextNode(' '));
          }
          if (index.facilities.some(p=>p[0]===id)) box.append(link('NPRI disposal and transfer history for '+id,{id}),document.createTextNode(' '));
        }
      } else {
        const sortLabels=ids=>[...new Set(ids)].sort((a,b)=>index.labels[a].localeCompare(index.labels[b])).map(i=>[String(i),index.labels[i]]);
        const [sLabel,sub]=dropdown('Substance',sortLabels(records.map(r=>r[1])),'All substances');
        const [rLabel,route]=dropdown('Management route',sortLabels(records.map(r=>r[3])),'All routes');
        const [yLabel,year]=dropdown('Reporting year',[...new Set(records.map(r=>r[0]))].map(y=>[String(y),String(y)]),'All years');
        const view=document.createElement('div'),more=text('button','More route records');
        let limit=50;
        function draw(){
          const selected=records.filter(r=>(!sub.value||sub.value===String(r[1]))&&(!route.value||route.value===String(r[3]))&&(!year.value||year.value===String(r[0])));
          const values=selected.slice(0,limit).map(r=>[r[0],index.labels[r[1]],index.labels[r[2]],index.labels[r[3]],r[5],index.labels[r[4]]]);
          view.replaceChildren(text('p',format(selected.length)+' quantified substance and route records, '+earlier+'–'+latest+' facility coverage.'),table(['Year','Substance','Management group','Route','Quantity','Reported unit'],values));
          more.hidden=limit>=selected.length;
        }
        for (const control of [sub,route,year]) control.onchange=()=>{limit=50;draw();};
        more.onclick=()=>{limit+=50;draw();};
        box.replaceChildren(sLabel,rLabel,yLabel,view,more);
        draw();
        for (const r of index.facilities.filter(r=>r[8].includes(f[0]))) box.append(link('GHGRP '+r[0]+' · '+r[1],{id:r[0]}),document.createTextNode(' '));
      }
    } catch {
      buckets.delete(bucket);
      delete box.dataset.state;
      box.textContent='Could not read this history. Close and reopen it to retry.';
    }
  });
  if(open) detail.open=true;
  return li;
}
function draw() {
  const city=$('city').value.trim().toLowerCase();
  const program=$('program').value, province=$('province').value, term=$('term').value.trim().toLowerCase();
  const found=rows.filter(({f,search})=>(!exact||f[0]===exact)&&(!npri||f[0]===npri||f[8].includes(npri))&&(!province||f[4]===province)&&(!city||f[3].toLowerCase()===city)
    &&(program==='all'||(program==='ghgrp')===f[0].startsWith('G'))&&(!term||term.split(/\s+/).every(word=>search.includes(word))));
  $('report-status').textContent=format(found.length)+' matching facilities. Showing '+format(Math.min(shown,found.length))+'.';
  $('matches').replaceChildren(...found.slice(0,shown).map(({f})=>details(f,!!exact)));
  $('more-facilities').hidden=shown>=found.length;
}
async function start(){
  [index,releaseGroups]=await Promise.all([load('index.json'),load('release-links.json')]);
  for(const p of [...new Set(index.facilities.map(f=>f[4]).filter(Boolean))].sort()) $('province').add(new Option(p,p));
  for(const key of ['program','province']) {
    const requested=url.searchParams.get(key);
    if([...$(key).options].some(o=>o.value===requested)) $(key).value=requested;
  }
  const updateCities=()=>{
    const province=$('province').value;
    const names=index.facilities.filter(f=>!province||f[4]===province).map(f=>f[3]).filter(Boolean);
    $('communities').replaceChildren(...[...new Set(names)].sort().map(name=>new Option(name)));
  };
  $('province').addEventListener('change',updateCities);
  updateCities();
  $('city').value=url.searchParams.get('city')||'';
  exact=url.searchParams.get('id');
  npri=url.searchParams.get('npri');
  $('term').value=url.searchParams.get('q')||exact||npri||'';
  rows=index.facilities.map(f=>({f,search:[...f.slice(0,5),...f[7].map(k=>index.labels[k]),...f[8]].join(' ').toLowerCase()}));
  $('facility-search').onsubmit=event=>{
    event.preventDefault();shown=20;exact=null;npri=null;
    for(const [param,value] of [['q',$('term').value.trim()],['province',$('province').value],['city',$('city').value.trim()],['program',$('program').value==='all'?'':$('program').value],['id',''],['npri','']]) {
      if(value) url.searchParams.set(param,value);else url.searchParams.delete(param);
    }
    history.replaceState(null,'',url);draw();
  };
  $('more-facilities').onclick=()=>{shown+=20;draw();};draw();
}
start().catch(()=>{$('report-status').textContent='Could not load the facility index. Open a saved facility result below.';});
