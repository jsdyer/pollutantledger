import {selectRows, sourceLink} from './model.mjs';
import {coordinates,community} from './map-model.mjs';
import {createMap} from './map.mjs';
let atlas;
const base = new URL('./', import.meta.url);
const $ = id => document.getElementById(id);
const group = $('group'), facet = $('facet'), query = $('query'), output = $('rows'), status = $('status');
const params = new URLSearchParams(location.search);
let rows = [], found = [], page = 0, serial = 0;
const take = 20;
const cached = new Map();

async function fetchJSON(path) {
  const response = await fetch(new URL(path, base));
  if (!response.ok) throw new Error('Download failed');
  return response.json();
}
function el(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}
function options(select, labels, first) {
  select.replaceChildren();
  if (first) select.add(new Option(first, ''));
  for (const label of labels) select.add(new Option(label, label));
}
function field(dl, label, value) {
  dl.append(el('dt', label), el('dd', String(value)));
}
function draw(cfg) {
  output.replaceChildren();
  for (const row of found.slice(page * take, (page + 1) * take)) {
    const item = el('li'), title = el('h3', row[0]), details = el('dl');
    for (const i of cfg.show) {
      if (row[i] !== '' && row[i] != null) field(details, cfg.columns[i], row[i]);
    }
    item.append(title, details);
    const warning=cfg.withheld[row[4]];
    const site={id:row[4],name:row[0],province:row[1],city:community(row[2]),company:row[3],geo:coordinates(row[10],row[11])};
    if (warning) item.append(el('p',warning));
    else if (atlas && site.geo) {
      const locate=el('button','Show on map');
      locate.onclick=()=>atlas.locate(site);
      item.append(locate,el('br'));
    }
    const reports=el('a','Search this NPRI ID in disposal, transfer and greenhouse gas filings');
    reports.href='./facility-reports/?npri='+encodeURIComponent(row[4]);
    item.append(reports);
    for (const [i,label] of cfg.links || []) {
      const url = sourceLink(row[i]);
      if (url) { const a=el('a', label); a.href=url; item.append(a, document.createTextNode(' ')); }
    }
    if (cfg.detailFile && row[cfg.detailFile]) {
      const more=el('details'); more.append(el('summary',cfg.detailLabel));
      more.addEventListener('toggle', async () => {
        if (!more.open || more.dataset.loaded) return;
        more.dataset.loaded='yes';
        try {
          const key = String(row[cfg.detailFile]);
          const bucket = [...key].reduce((sum, c) => sum + c.codePointAt(0), 0) % 257;
          const detail = (await fetchJSON('data/details/'+bucket+'.json'))[key];
          const wrapper=el('div'); wrapper.className='scroll';
          const table=el('table'), head=el('tr');
          for (const label of cfg.detailColumns) head.append(el('th',label));
          const thead=el('thead');
          thead.append(head);const tbody=el('tbody');
          for (const entry of detail) {const tr=el('tr');for (const val of entry) tr.append(el('td', val === null ? 'Unreported' : val));tbody.append(tr);}
          table.append(thead,tbody);wrapper.append(table);more.append(wrapper);
        } catch {delete more.dataset.loaded;more.append(el('p','Could not load this history. Reopen to retry.'));}
      }); item.append(more);
      if(params.get('npri')===row[4])more.open=true;
    }
    output.append(item);
  }
  status.textContent = found.length ? found.length.toLocaleString('en-CA')+' matches · Showing '+(page*take+1)+'–'+Math.min((page+1)*take,found.length) : 'No matches. Try another search or change the filters.';
  $('prev').disabled=page===0; $('next').disabled=(page+1)*take>=found.length;
}
async function main() {
  const [cfg,index] = await Promise.all([fetchJSON('config.json'),fetchJSON('data/index.json')]);
  try { atlas=createMap(); } catch { $('mapped').textContent='Map unavailable. Browse the list below.'; }
  options(group,index.groups.map(i=>i.label),cfg.allowAll?'All '+cfg.groupLabel.toLowerCase():'');
  const requested=params.get('group'); const defaults=cfg.defaultGroup;
  group.value=index.groups.some(g=>g.label===requested)?requested:(index.groups.some(g=>g.label===defaults)?defaults:(cfg.allowAll?'':index.groups.at(-1).label));
  let linkedNpri=params.get('npri')||'';
  query.value=params.get('q')||linkedNpri;
  function filter(updateURL) {
    page=0;
    const extra = $('extra')?.value;
    const near = $('radius')?.value;
    const lat = $('latitude')?.value, lon = $('longitude')?.value;
    if (near && (!lat || !lon)) {atlas?.set([]);$('mapped').textContent='Enter a location to show matches.';status.textContent='Enter latitude and longitude to search within this radius.'; output.replaceChildren(); found=[]; $('next').disabled=true; $('prev').disabled=true; return;}
    const rad = degree => degree * Math.PI / 180;
    function inRadius(row) {
      if (!near) return true;
      if (cfg.withheld[row[4]] || !coordinates(row[10],row[11])) return false;
      const a=Math.sin(rad(row[10]-Number(lat))/2)**2 + Math.cos(rad(Number(lat)))*Math.cos(rad(row[10]))*Math.sin(rad(row[11]-Number(lon))/2)**2;
      return 12742*Math.asin(Math.sqrt(Math.min(1,a)))<=Number(near);
    }
    if(query.value.trim()!==linkedNpri) linkedNpri='';
    found=selectRows(rows,query.value,facet.value,cfg.facetIndex,r=>(!linkedNpri||r[4]===linkedNpri)&&(!extra||r[cfg.extraFacet]===extra)&&inRadius(r));
    if(updateURL) {
      const url=new URL(location.href);
      for(const [key,val] of [['group',group.value],['facet',facet.value],['q',query.value.trim()],['extra',extra],['npri',linkedNpri]]) {
        if(val) url.searchParams.set(key,val); else url.searchParams.delete(key);
      }
      history.replaceState(null,'',url);
    }
    if(atlas){
      const mapped=atlas.set(found.map(row=>({id:row[4],name:row[0],province:row[1],city:community(row[2]),company:row[3],geo:cfg.withheld[row[4]]?null:coordinates(row[10],row[11])})));
      $('mapped').textContent=mapped.toLocaleString('en-CA')+' of '+found.length.toLocaleString('en-CA')+' matches mapped across all release years, including every results page. Missing or uncertain locations stay in the list.';
    }
    draw(cfg);
  }
  async function load(selectedFacet='', updateURL=true, selectedExtra='') {
    const seq=++serial;
    atlas?.set([]);if(atlas)$('mapped').textContent='';
    status.textContent='Loading records…'; output.replaceChildren(); $('prev').disabled=true; $('next').disabled=true;
    try {
      const list=index.groups.filter(g=>!group.value||g.label===group.value);
      const data=await Promise.all(list.map(async g=>{
        if(!cached.has(g.file)) cached.set(g.file,await fetchJSON('data/'+g.file));
        return cached.get(g.file);
      }));
      if(seq!==serial)return;
      rows=data.flat(); const values=[...new Set(rows.map(r=>String(r[cfg.facetIndex]??'')).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
      options(facet,values,'All'); facet.value=values.includes(selectedFacet)?selectedFacet:'';
      if ($('extra')) {
        const choices=[...new Set(rows.map(r=>r[cfg.extraFacet]).filter(Boolean))].sort();
        options($('extra'),choices,'All'); $('extra').value=choices.includes(selectedExtra)?selectedExtra:'';
      }
      filter(updateURL);
    } catch { if(seq===serial){ rows=[];found=[];status.textContent='Could not load these records. Choose another group or reload to retry.'; } }
  }
  group.addEventListener('change',()=>load());
  $('extra')?.addEventListener('change',()=>filter(true));
  facet.addEventListener('change',()=>filter(true));
  $('form').addEventListener('submit',e=>{e.preventDefault();filter(true);});
  $('clear').addEventListener('click',()=>{query.value='';facet.value='';if($('extra'))$('extra').value='';if($('radius'))$('radius').value='';filter(true);query.focus();});
  for(const [id,step] of [['prev',-1],['next',1]]) $(id).addEventListener('click',()=>{page+=step;draw(cfg);status.focus();});
  await load(params.get('facet')||'',false,params.get('extra')||'');
  if(location.hash==='#matching')$('matching').scrollIntoView();
}
main().catch(()=>{status.textContent='The search index could not be loaded. The saved results below are available.';});
