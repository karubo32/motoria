const assert=require('node:assert/strict'),fs=require('fs'), vm=require('vm');
const cards=[...fs.readFileSync('parts/index.html','utf8').matchAll(/data-make="([^"]+)" data-search="([^"]+)" data-variants="([^"]+)">\s*<a href="([^/]+)\/"/g)].map(([,make,search,variants,slug])=>({dataset:{make,search,variants,slug},link:{},querySelector(){return this.link}}));
const elements={q:{value:'',form:{}},make:{value:''},kind:{value:''},filters:{},count:{},empty:{}};
const document={querySelector:()=>null,querySelectorAll:s=>s==='[data-search]'?cards:[],getElementById:k=>elements[k]};
vm.runInNewContext(fs.readFileSync('parts/parts.js','utf8'),{document,window:{addEventListener(){}}});
function search(value,n){elements.q.value=value;elements.q.oninput();const result=cards.filter(c=>!c.hidden);assert.equal(result.length,n,value);return result[0]?.link.hash}
search('',100);search('れぶる',3);search('ＧＢ３５０ Ｓ',1);search('ニンジャ400',1);search('JA55 CPR7EA-9S',0);search('JA65 2021',0);assert.equal(search('JA65 2024',1),'8BJ-JA65-2024');assert(!search('JA55',1).includes('JA65'));search('ZZZ',0);elements.make.value='Kawasaki';search('',11);elements.kind.value='タイヤ';search('',0);
for(const {dataset:d} of cards)for(const variant of d.variants.split(' ')){
 const [id,plug]=variant.split(':');const html=fs.readFileSync('parts/'+d.slug+'/index.html','utf8');
 assert(html.includes('id="'+id+'"'));
}


elements.make.value = '';
elements.kind.value = 'オイルフィルター';
search('JA55', 0);
assert.equal(search('CT125 25124', 1), '8BJ-JA65-2023,8BJ-JA65-2022');
elements.kind.value = 'チェーン';
search('PCX', 0);
search('ヤマハ 520-112', 2);
search('スズキ 428-132', 1);
elements.kind.value = 'バッテリー';
search('MC49 DYTZ8V', 1);
search('GB350 C 2021', 0);
search('Ninja 400', 0);
elements.kind.value = '';
search('JA65 2026 25124', 0);
search('GSX250R 2024 520-116', 0);
search('PCX160 2025 DYTZ8V', 0);
search('JA65',1);
search('CB400SF',1);search('スーパーカブ C125',1);
for(const kind of ['オイル量','粘度','空気圧']){
 elements.kind.value=kind;search('',11);search('Ninja400 2018',1);search('ADV160',0);
}
search('10W-40',11);
console.log('Search tests passed');
