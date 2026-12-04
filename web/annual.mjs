import {matches,selectedSeries} from './map-model.mjs';
import {$,node,link,num,quantity,createMap,locationText,facilityLinks} from './map.mjs';
const base=new URL('./data/map/',import.meta.url);
async function read(file) {
  const r=await fetch(new URL(file,base));
  if (!r.ok) throw Error('Unavailable edition');
  return r.json();
}
const year=$('year'),place=$('place'),province=$('province'),series=$('series');
const params=new URLSearchParams(location.search);
let atlas,index,rows=[],result=[],page=0,token=0;
const limit=20;
function renderList(){
  const chosen=series.value===''?null:Number(series.value);
  const unit=chosen===null?'':index.series[chosen][2];
  const max=Number(result[0]?.amount||0);
  $('list').replaceChildren();
  $('list-title').textContent=unit?'Largest reported amounts first':'Matching facilities';
  $('basis').textContent=unit?'Bars compare nonnegative quantities with the largest matching amount in '+unit+'. A reported zero has no filled bar.':'Choose a substance above to rank reported amounts in a single unit. Each facility appears once.';
  for (const s of result.slice(page*limit,(page+1)*limit)){
    const item=node('li'), heading=node('h3',s.name);
    item.append(heading,node('p',locationText(s)),node('p',s.company));
    if(unit){
      item.append(node('strong',quantity(s.amount)+' '+unit+' · '+year.value));
      const track=node('div'),bar=node('div');
      track.className='amount-track';bar.className='amount-fill';
      bar.style.width=(max>0?100*Math.max(0,Number(s.amount))/max:0)+'%';
      track.setAttribute('aria-hidden','true');track.append(bar);item.append(track);
    }
    if (s.geo){
      const locate=node('button','Show on map');locate.onclick=()=>atlas.locate(s);item.append(locate);
    } else item.append(node('p',index.withheld[s.id]||'No usable coordinates in this edition.'));
    const details=node('details');
    details.append(node('summary','All reported release categories for '+year.value+' ('+s.values.length+')'));
    details.ontoggle=()=>{
      if(!details.open||details.children.length>1)return;
      const list=node('ul');
      for (const [i,amount] of s.values){
        const [substance,medium,u]=index.series[i];
        const li=node('li');
        const url=new URL(location.href);
        for(const [k,v] of Object.entries({substance,medium,unit:u}))url.searchParams.set(k,v);
        url.searchParams.delete('q');
        li.append(link(substance+' · '+medium+' · '+quantity(amount)+' '+u,url));
        list.append(li);
      }
      details.append(node('p','Choose a row to compare facilities in the selected region. This clears the place search.'),list);
    };
    item.append(facilityLinks(s),details);$('list').append(item);
  }
  $('prev').disabled=!page;$('next').disabled=(page+1)*limit>=result.length;
  $('position').textContent=result.length?num(page*limit+1)+'–'+num(Math.min(result.length,(page+1)*limit))+' of '+num(result.length):'No matches';
}
function filter(){
  page=0;
  const selected=series.value===''?null:Number(series.value);
  const chosen=index.series[selected];
  const url=new URL(location.href);url.search='';url.hash='';
  for(const [key,val] of Object.entries({year:year.value,province:province.value,q:place.value.trim(),substance:chosen?.[0],medium:chosen?.[1],unit:chosen?.[2]})){
    if(val)url.searchParams.set(key,val);
  }
  history.replaceState(null,'',url);$('share').href=url;
  result=matches(rows,province.value,place.value,selected);
  const mapped=atlas.set(result,chosen?.[2]);
  $('headline').textContent=[year.value,province.value||'Canada',chosen?.join(' · ')||'All release categories'].join(' · ');
  $('summary').textContent=result.length?num(result.length)+' matching facilities. '+num(mapped)+' mapped. '+
    (mapped<result.length?num(result.length-mapped)+' in the list only because the location is missing or uncertain. ':'')+
    'Counts include reported zeros. Marker size and colour do not indicate danger.':'No matching reports. Try another year, place or substance. A missing report cannot establish zero releases.';
  renderList();
}
function failed(message){
  rows=[];result=[];page=0;atlas?.set([]);$('summary').textContent=message;
  $('headline').textContent='Map unavailable';$('list').replaceChildren();$('position').textContent='';$('basis').textContent='';
  $('prev').disabled=$('next').disabled=true;$('share').removeAttribute('href');
}
async function load(){
  const seq=++token;
  $('annual').setAttribute('aria-busy','true');
  place.disabled=province.disabled=series.disabled=true;
  failed('Loading '+year.value+' reports…');
  try{
    const data=await read(year.value+'.json');
    if(seq!==token)return;
    rows=data;filter();place.disabled=province.disabled=series.disabled=false;
  } catch{if(seq===token)failed('Could not load this year. Select another year or reload to try again.');}
  finally{if(seq===token)$('annual').removeAttribute('aria-busy');}
}
async function start(){
  atlas=createMap();index=await read('index.json');
  for(const y of index.years)year.add(new Option(y,y));
  province.add(new Option('All Canada',''));
  for(const p of index.regions)province.add(new Option(p,p));
  const options=index.series.map((r,i)=>[r.join(' · '),String(i)]).sort(([a],[b])=>a.localeCompare(b,'en-CA'));
  function narrow(){
    const selected=series.value,words=$('narrow').value.toLowerCase().trim().split(/\s+/);
    const filtered=options.filter(([v])=>words.every(w=>v.toLowerCase().includes(w)));
    const count=filtered.length;
    if(selected&&!filtered.some(([,i])=>i===selected))filtered.unshift(options.find(([,i])=>i===selected));
    series.replaceChildren(new Option('All release categories',''),...filtered.map(([v,i])=>new Option(v,i)));
    series.value=selected;
    $('choices').textContent=num(count)+' matching categories across all years. Select one to apply it.';
  }
  $('narrow').oninput=narrow;narrow();
  for(const {label,...choice} of index.examples){
    $('examples').append(link(label,'?'+new URLSearchParams({year:index.years[0],...choice})));
  }
  $('annual').onsubmit=e=>e.preventDefault();
  $('annual').onreset=e=>{e.preventDefault();location.href='./';};
  year.onchange=()=>{if(year.value)load();};
  province.onchange=series.onchange=filter;
  place.oninput=filter;
  for(const [id,step] of [['prev',-1],['next',1]])$(id).onclick=()=>{page+=step;renderList();$('list-title').focus();};
  const chosen=selectedSeries(index.series,params);
  if((params.has('year')&&!index.years.includes(params.get('year')))||
     (params.get('province')&&!index.regions.includes(params.get('province')))||chosen===-1){
    failed('That selection is unavailable in this edition. Choose a map example or reset to Canada.');
    year.disabled=province.disabled=place.disabled=series.disabled=true;return;
  }
  year.value=params.get('year')||index.years[0];province.value=params.get('province')||'';
  place.value=params.get('q')||'';series.value=chosen??'';
  await load();
}
start().catch(()=>failed('The map could not load. Retry or use the saved results.'));
