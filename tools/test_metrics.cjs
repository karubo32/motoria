const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const id = 'G-4VF5HRP6PB';
const urls = [...fs.readFileSync('sitemap.xml','utf8').matchAll(/<loc>(.*?)<\/loc>/g)];
let count = 0;
for (const [,url] of urls) {
  const html = fs.readFileSync('.'+new URL(url).pathname+'index.html','utf8');
  const script = html.split('<aside id="metrics"')[1].split('<script>')[1].split('</script>')[0];
  const links = [...html.matchAll(/<a [^>]*data-play="([^"]+)"[^>]*>/g)].map(([tag,play])=>{
    const target = new URL(tag.match(/href="([^"]+)"/)[1].replaceAll('&amp;','&'));
    assert.equal(target.origin+target.pathname,'https://play.google.com/store/apps/details');
    assert.equal(target.searchParams.get('id'),'com.tetoworks.motoria');
    const ref = new URLSearchParams(target.searchParams.get('referrer'));
    assert.equal(ref.get('utm_source'),'motoria_site');
    assert.equal(ref.get('utm_medium'),'referral');
    assert.equal(ref.get('utm_content'),play);
    return {dataset:{play},addEventListener(type,fn){assert.equal(type,'click');this.click=fn}};
  });
  assert(links.length >= 2);
  const buttons=['no','yes'].map(choice=>({dataset:{choice}}));
  const panel={querySelectorAll:()=>buttons};
  const scripts=[];
  const window={};
  const document={getElementById:()=>panel,querySelectorAll:()=>links,createElement:()=>({}),head:{append:s=>scripts.push(s)},cookie:''};
  vm.runInNewContext(script,{window,document,localStorage:{getItem(){},setItem(){}},location:{hostname:'motoria.pages.dev',reload(){}}});
  assert.equal(scripts.length,0);
  buttons[0].onclick();
  assert.equal(scripts.length,0);
  buttons[1].onclick();
  assert.equal(window['ga-disable-'+id],false);
  assert.equal(scripts[0].src,'https://www.googletagmanager.com/gtag/js?id='+id);
  for (const link of links) {
    link.click();
    const [type,event,params]=window.dataLayer.at(-1);
    assert.equal(type,'event');
    assert.equal(event,'play_store_click');
    assert.equal(params.link_position,link.dataset.play);
    assert.equal(params.send_to,id);
    count++;
  }
  buttons[0].onclick();
  assert.equal(window['ga-disable-'+id],true);
}
assert(urls.length>=102);
console.log(urls.length,'pages,',count,'Play links OK');
