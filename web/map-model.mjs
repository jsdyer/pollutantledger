export function coordinates(lat, lon) {
  return +lat > 0 && +lat <= 90 && +lon < 0 && +lon >= -180 ? [+lat,+lon] : null;
}
export function community(city) {
  return /^(?:n\/?a|nan|unspecified)?$/i.test(city.trim()) ? 'Community unavailable' : city.trim();
}
export function historyURL(site) {
  return new URL('./?' + new URLSearchParams({group:site.province,npri:site.id}) + '#matching', import.meta.url).href;
}
export function bins(sites, project, size=42) {
  const groups = new Map();
  for (const site of sites) {
    const [x,y] = project(site.geo);
    const key = Math.floor(x/size) + '/' + Math.floor(y/size);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(site);
  }
  // Merge adjacent cells when their labels would cover each other.
  const visible=[];
  for (const group of groups.values()) {
    let sites=group;
    for (;;) {
      const xy=sites.map(s=>project(s.geo));
      const centre=[0,1].map(i=>(Math.min(...xy.map(p=>p[i]))+Math.max(...xy.map(p=>p[i])))/2);
      const radius=sites.length===1?7:sites.length>999?22:17;
      const overlap=visible.findIndex(g=>Math.hypot(g.centre[0]-centre[0],g.centre[1]-centre[1])<g.radius+radius+2);
      if(overlap===-1){visible.push({sites,centre,radius});break;}
      sites=sites.concat(visible.splice(overlap,1)[0].sites);
    }
  }
  return visible.map(g=>g.sites);
}
const fold = s => s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
export function matches(rows, province, query, series) {
  const words = fold(query).trim().split(/\s+/);
  const result = [];
  for (const [id,name,region,city,company,geo,values] of rows) {
    if (province && region !== province) continue;
    const text = fold([id,name,city,company].join(' '));
    if (!words.every(w=>text.includes(w))) continue;
    const amount = series === null ? null : values.find(([i])=>i===series)?.[1];
    if (amount === undefined) continue;
    result.push({id,name,province:region,city:community(city),company,geo,amount,values});
  }
  return result.sort((a,b)=> Number(b.amount)-Number(a.amount) || a.name.localeCompare(b.name,'en-CA'));
}
export function selectedSeries(series, params) {
  const parts = ['substance','medium','unit'].map(k=>params.get(k));
  if (parts.every(v=>v===null)) return null;
  return series.findIndex(row=>row.every((v,i)=>v===parts[i]));
}
