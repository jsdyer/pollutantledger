import test from 'node:test';
import assert from 'node:assert/strict';
import {coordinates,bins,matches,selectedSeries} from '../web/map-model.mjs';

test('Reject missing and invalid positions and keep offshore coordinates',()=>{
  for (const row of [['',''],[0,0],[91,-70],[45,190],['bad',-90]])assert.equal(coordinates(...row),null);
  assert.deepEqual(coordinates('46.7','-48.1'),[46.7,-48.1]);
});
test('Group overlapping markers across grid edges and preserve every site',()=>{
  const rows=[[41,1],[42,1],[42,1],[80,90]].map(geo=>({geo}));
  const result=bins(rows,p=>p);
  assert.deepEqual(result.map(g=>g.length).sort(),[1,3]);
  assert.equal(new Set(result.flat()).size,4);
});
test('Rank one exact measure, preserving a reported zero and missing coordinates',()=>{
  const rows=[['1','Plant','QC','Montréal','A',null,[[0,'0'],[1,'300']]],['2','Site','QC','Montréal','B',[45,-73],[[0,'1.2']]],['3','Mill','QC','Montréal','C',null,[[1,'2']]]];
  assert.deepEqual(matches(rows,'QC','montreal',0).map(s=>s.amount),['1.2','0']);
  assert.equal(matches(rows,'ON','',null).length,0);
  assert.equal(matches(rows,'','',null).length,3);
  const series=[['Lead','Air','kg'],['Lead','Water','kg']];
  assert.equal(selectedSeries(series,new URLSearchParams('substance=Lead&medium=Water&unit=kg')),1);
  assert.equal(selectedSeries(series,new URLSearchParams('substance=Lead')),-1);
  assert.equal(selectedSeries(series,new URLSearchParams()),null);
});
