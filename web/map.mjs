import {bins,historyURL} from './map-model.mjs';
export const $ = id=>document.getElementById(id);
export const node = (tag,text='')=>Object.assign(document.createElement(tag),{textContent:text});
export const link = (text,href)=>Object.assign(node('a',text),{href});
export const num = n=>n.toLocaleString('en-CA');
export const quantity = value=>Number(value).toLocaleString('en-CA',{maximumSignificantDigits:20});
export const locationText = s=>s.city+' · '+s.province+' · NPRI '+s.id;
const labels = [['BC',54,-126],['AB',55,-115],['SK',55,-106],['MB',55,-97],['ON',51,-86],['QC',53,-72],['NB',46.6,-66.5],['NS',45,-63],['PE',46.5,-63],['NL',53,-60],['YT',64,-136],['NT',65,-120],['NU',66,-94]];
export function facilityLinks(site) {
  const p=node('p');
  p.append(link('Release history',historyURL(site)),' · ',link('Other filings',new URL('./facility-reports/?npri='+encodeURIComponent(site.id),import.meta.url)));
  return p;
}
export function createMap() {
  const map=L.map('map',{preferCanvas:true,scrollWheelZoom:false,maxZoom:18,minZoom:2,zoomSnap:0.25,worldCopyJump:true}).setView([55,-97],3);
  map.createPane('outlines').style.zIndex='175';
  const outlines=L.layerGroup().addTo(map), names=L.layerGroup().addTo(map), marks=L.layerGroup().addTo(map);
  const streets=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'});
  streets.on('tileerror',()=>{$('map-note').textContent='Some street tiles did not load. Turn off street detail to see the local outlines.';});
  $('streets').checked=false;
  $('streets').onchange=()=>{
    $('map-note').textContent='';
    if ($('streets').checked) { names.remove();streets.addTo(map); }
    else { streets.remove();names.addTo(map); }
    redraw();
  };
  map.attributionControl.addAttribution('<a href="https://www.naturalearthdata.com/">Natural Earth</a>');
  L.control.scale({imperial:false}).addTo(map);
  fetch(new URL('./basemap.json',import.meta.url)).then(r=>r.json()).then(data=>{
    L.geoJSON(data,{pane:'outlines',interactive:false,style:f=>({color:'#9bafaa',weight:1,fillColor:f.properties.country==='Canada'?'#f7f3df':'#e1e6de',fillOpacity:1})}).addTo(outlines);
  }).catch(()=>{$('map-note').textContent='The local outlines could not load. Retry or use the facility list.';});
  let sites=[],unit='',near=[],shown=0;
  function detail(s) {
    const card=node('div');
    card.append(node('strong',s.name),node('p',locationText(s)));
    if (s.company) card.append(node('p',s.company));
    card.append(node('p',s.geo.join(', ')));
    if (s.amount!=null) card.append(node('strong',quantity(s.amount)+' '+unit));
    card.append(facilityLinks(s));
    return card;
  }
  function more(){
    for (const s of near.slice(shown,shown+10)) {
      const li=node('li');li.append(detail(s));$('near-list').append(li);
    }
    shown+=10;$('more').hidden=shown>=near.length;
  }
  $('more').onclick=more;
  $('dismiss').onclick=()=>{$('nearby').hidden=true;$('map').focus();};
  function browse(group) {
    near=group;shown=0;$('near-list').replaceChildren();more();
    $('near-title').textContent=num(group.length)+' facilities in the selected group';
    $('nearby').hidden=false;map.closePopup();$('near-title').focus();
  }
  function fit(group=sites,maxZoom=12) {
    if (group.length) map.fitBounds(group.map(s=>s.geo),{padding:[27,28],maxZoom,animate:false});
    else map.setView([55,-97],3,{animate:false});
  }
  function popup(group,point) {
    const contents=node('div');
    if (group.length===1) contents.append(detail(group[0]));
    else {
      contents.append(node('strong',num(group.length)+' nearby facilities'));
      const same=group.every(s=>s.geo[0]===group[0].geo[0] && s.geo[1]===group[0].geo[1]);
      if (same) contents.append(node('p','These records share coordinates.'));
      else if (map.getZoom()<18) {
        const zoom=node('button','Zoom to group');
        zoom.onclick=()=>{map.closePopup();fit(group,18);};contents.append(zoom);
      }
      const list=node('button','Browse this group');list.onclick=()=>browse(group);contents.append(list);
    }
    L.popup({maxWidth:Math.max(145,Math.min(295,map.getSize().x-90)),minWidth:135}).setLatLng(point).setContent(contents).openOn(map);
  }
  function redraw(){
    marks.clearLayers();names.clearLayers();
    const centre=map.getCenter();
    $('scale-note').textContent=map.getZoom()>=8&&!$('streets').checked?
      'Map centre '+centre.lat.toFixed(4)+', '+centre.lng.toFixed(4)+'. For local roads, turn on street detail below.':'';
    const bounds=map.getBounds().pad(.15);
    const visible=sites.filter(s=>bounds.contains(s.geo));
    const groups=bins(visible,geo=>{const p=map.project(geo);return [p.x,p.y];});
    for (const group of groups) {
      if(group.length===1){
        const s=group[0];
        L.circleMarker(s.geo,{radius:6,color:'#fff',weight:1.4,fillColor:'#b04822',fillOpacity:1})
          .on('click',()=>popup(group,s.geo)).addTo(marks);
      } else {
        const point=L.latLngBounds(group.map(s=>s.geo)).getCenter();
        const width=group.length>999?44:34;
        L.marker(point,{title:num(group.length)+' facilities',alt:num(group.length)+' facilities',icon:L.divIcon({className:'group-pin',html:num(group.length),iconSize:[width,width]})})
          .on('click',()=>popup(group,point)).addTo(marks);
      }
    }
    const used=groups.map(g=>map.latLngToContainerPoint(L.latLngBounds(g.map(s=>s.geo)).getCenter()));
    function label(geo,text){
      if(!bounds.contains(geo))return;
      const p=map.latLngToContainerPoint(geo);
      if(used.some(q=>Math.abs(q.x-p.x)<65 && Math.abs(q.y-p.y)<25))return;
      used.push(p);
      L.marker(geo,{interactive:false,keyboard:false,icon:L.divIcon({className:'region-name',html:node('span',text),iconSize:[80,20]})}).addTo(names);
    }
    if(map.getZoom()<7) for(const [title,lat,lon] of labels) label([lat,lon],title);
    // Community text is anchored beside a reporting site, never treated as its city centre.
    if(map.getZoom()>=6) {
      const seen=new Set();
      for(const s of visible){
        if(seen.has(s.city)||s.city==='Community unavailable')continue;
        const p=map.latLngToContainerPoint(s.geo);
        label(map.containerPointToLatLng([p.x,p.y-31]),s.city);seen.add(s.city);
      }
    }
  }
  map.on('moveend resize',redraw);
  $('fit').onclick=()=>{map.closePopup();fit();};
  return {
    set(all,units=''){
      unit=units;sites=all.filter(s=>s.geo);map.closePopup();$('nearby').hidden=true;
      $('fit').disabled=!sites.length;fit();redraw();
      return sites.length;
    },
    locate(s){
      $('map').scrollIntoView({block:'center'});map.setView(s.geo,14,{animate:false});popup([s],s.geo);$('map').focus({preventScroll:true});
    }
  };
}
