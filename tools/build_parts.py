"""fitments.csv を更新後、python tools/build_parts.py で静的ページを再生成。"""
import csv
import os
import shutil
import sys
from urllib.parse import urlencode
import re
from collections import defaultdict
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://motoria.pages.dev/'
home = (ROOT / 'index.html').read_text(encoding='utf8')
pages = sys.argv[1:] == ['--pages']
redirect = home[home.index('<script id="github-pages-redirect">'):].split('</script>', 1)[0] + '</script>'
output = ROOT
if pages:
    # Cloudflare Pages の本番ホストを指定。プレビュー固有のURLを正規URLにしない。
    host = os.environ['PAGES_HOST']
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*[.]pages[.]dev', host):
        raise ValueError('PAGES_HOST must be a production pages.dev hostname')
    output = ROOT / 'dist'
    if output.exists() and any(output.iterdir()):
        raise ValueError('Build in a clean checkout or move dist aside first')
    output.mkdir(exist_ok=True)
    home = home.replace(BASE, f'https://{host}/').replace('/motoria/', '/')
    BASE = f'https://{host}/'
    home = home.replace(redirect, '')
    home = home.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="google-site-verification" content="qrXvdUyeZKaJaG2irs2mv9xIWCAVjpZVov1bbN1AaXc">')
    (output / 'index.html').write_text(home, encoding='utf8')
    for asset in ['metrics.css', 'parts/parts.css', 'parts/parts.js']:
        (output / asset).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / asset, output / asset)
    shutil.copytree(ROOT / 'img', output / 'img')
    (output / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n', encoding='utf8')
    (output / '404.html').write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><title>404 | Motoria</title><h1>ページが見つかりません</h1><a href="/">Motoria トップへ</a></html>', encoding='utf8')

consent = home[home.index('<aside id="metrics"'):home.index('</body>')]
models = defaultdict(list)
with (ROOT / 'tools/fitments.csv').open(encoding='utf8') as f:
    for row in csv.DictReader(f):
        slug = row['slug']
        assert re.fullmatch('[a-z0-9-]+', slug)
        assert (row['make'] in ('Suzuki','Yamaha') and not row['source']) or row['source'].startswith(('https://global.honda/jp/news/', 'https://pws.ktivs.net/'))
        assert row['code'] and row['year'].isdigit()
        assert bool(row['front']) == bool(row['rear'])
        assert row['front'] or row['plug'] not in ('', '-') or any(row[k] for k in ('battery','oil_filter','chain'))
        assert not row['chain'] or re.fullmatch(r'(420|428|520|525)-[0-9]{2,3}', row['chain'])
        assert not row['oil_filter'] or re.fullmatch('[0-9]{5}', row['oil_filter'])
        assert not row['battery'] or re.fullmatch('DY[A-Z0-9-]+', row['battery'])
        service = ('oil','with_filter','viscosity','pressure','oil_pages','air_page')
        if any(row[k] for k in service):
            assert all(row[k] for k in service) and row['make']=='Kawasaki'
            assert 0 < float(row['oil']) < float(row['with_filter']) < 5
            assert re.fullmatch(r'\d+W-\d+', row['viscosity'])
            assert re.fullmatch(r'\d{3}/\d{3}(/\d{3})?', row['pressure'])
            assert all(100 <= int(x) <= 350 for x in row['pressure'].split('/'))
        models[slug].append({k: escape(v) for k, v in row.items()})

def write(path, content):
    dest = output / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding='utf8', newline='\n')

def render(slug, title, desc, body):
    path = 'parts/' + (slug + '/' if slug else '')
    root = '../../' if slug else '../'
    ref = 'parts_' + (slug or 'search')
    play = ('https://play.google.com/store/apps/details?id=com.tetoworks.motoria'
            '&amp;referrer=utm_source%3Dmotoria_site%26utm_medium%3Dreferral%26utm_content%3D' + ref)
    write(path + 'index.html', f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Motoria</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{BASE}{path}">
{'' if pages else redirect}
<meta property="og:url" content="{BASE}{path}">
<meta property="og:title" content="{title} | Motoria">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{BASE}img/ogp.jpg">
<link rel="icon" href="{root}img/icon.png">
<link rel="stylesheet" href="{root}parts/parts.css">
<link rel="stylesheet" href="{root}metrics.css">
<script defer src="{root}parts/parts.js"></script>
</head>
<body>
<header><div class="wrap"><a class="brand" href="{root}"><img width="32" height="32" src="{root}img/icon.png" alt="">Motoria</a>
<a href="{root}">アプリ紹介</a><a class="orange" href="{play}_header" data-play="{ref}_header">無料ダウンロード</a></div></header>
<main>{body}
<section class="app wrap">
<div><h2>次の交換時期も、忘れずに。</h2>
<p>Motoriaで交換日と走行距離を記録すると、次の交換時期が近づいたときに通知が届きます。</p></div>
<a class="orange" data-play="{ref}_bottom" href="{play}_bottom">Google Play で無料ダウンロード</a></section>
</main>
<footer class="wrap"><a href="{root}">Motoria トップ</a><a href="https://karubo32.github.io/bike-log-legal/">プライバシーポリシー</a>
<button id="metrics-settings" hidden>アクセス解析の設定</button></footer>
{consent}</body></html>
""")

def unique(rows, field):
    return list(dict.fromkeys(r[field] for r in rows))

MAKERS = {'Honda':'ホンダ', 'Kawasaki':'カワサキ', 'Yamaha':'ヤマハ', 'Suzuki':'スズキ'}
TYPES = {'battery':'バッテリー', 'oil_filter':'オイルフィルター', 'chain':'チェーン',
         'front':'タイヤ', 'plug':'プラグ', 'oil':'オイル量', 'viscosity':'粘度', 'pressure':'空気圧'}
DAYTONA = 'https://www.daytona.co.jp/files/pv/9/webcatalog/'
# 公式サイトの媒体登録を確認した後にのみ有効化する。
TAG = 'motoria-22' if not pages or (host == 'motoria.pages.dev' and os.getenv('CF_PAGES_BRANCH', 'main') == 'main') else ''

def shopping_links(fields):
    if not TAG:
        return ''
    links = []
    for label, value in fields:
        query = label + ' ' + value
        if label == 'チェーン':
            query = 'バイク チェーン ' + value.replace('番・', ' ').replace('リンク', 'L')
        url = 'https://www.amazon.co.jp/s?' + urlencode({'k':query, 'tag':TAG})
        links.append(f'<a rel="sponsored nofollow noopener" target="_blank" href="{escape(url)}">{label}を探す ↗</a>')
    return ('<details><summary>Amazon.co.jp で部品を探す（広告）</summary>'
            '<p>検索結果には適合しない商品も含まれます。購入前に商品説明と現車をご確認ください。</p>'
            + '<div class="buy">' + ''.join(links) + '</div></details>')

def search_variant(i, row):
    labels = [label for key,label in TYPES.items() if row[key] not in ('','-')]
    values = [row[k].replace(' ', '') for k in (*TYPES, 'rear', 'with_filter')]
    return ':'.join([i, *labels, *values])

cards = []
for slug, rows in models.items():
    rows.sort(key=lambda r: (r['year'], r['code']), reverse=True)
    first = rows[0]
    name, make, alias = (first[k] for k in ('name','make','alias'))
    honda = make == 'Honda'
    maker = MAKERS[make]
    year_type = '発表年' if honda else 'モデル年'
    parts = '・'.join(label for key,label in TYPES.items() if any(r[key] not in ('','-') for r in rows))
    codes = ' / '.join(unique(rows, 'code'))
    ids = [r['code'] + '-' + r['year'] for r in rows]
    assert len(ids) == len(set(ids))
    keys = [make, maker, name.replace(' ', ''), alias.replace(' ', ''), slug]
    variants = ' '.join(search_variant(i, r) for i,r in zip(ids,rows))
    cards.append(f"""<li data-make="{make}" data-search="{' '.join(keys)}" data-variants="{variants}">
<a href="{slug}/"><small>{make}</small><strong>{name}</strong>
<span>{codes}</span><em>{parts}</em></a></li>""")
    options = ''.join(f'<option value="{i}">{r["year"]}年　{r["code"]}</option>' for i, r in zip(ids, rows))
    hint = 'Hondaの発表年を表示しています。初度登録年と異なる場合があります。' if honda else 'モデル年と型式・モデルコードで照合してください。'
    if slug in ('gb350','gb350s'):
        hint += 'GB350とGB350 Sは同じ型式でも後輪サイズが異なります。'
    if slug == 'ct125':
        hint += 'JA55とJA65で後輪の荷重指数と部品番号が異なります。'
    sections = []
    for i, r in zip(ids, rows):
        fields = []
        sources = []
        if r['battery']:
            fields.append(('バッテリー', 'デイトナ ' + r['battery']))
            sources.append(f'<a href="{DAYTONA}battery2026.pdf">デイトナ バッテリー（PDF）↗</a>')
        if r['oil_filter']:
            fields.append(('オイルフィルター', 'デイトナ ' + r['oil_filter']))
            sources.append(f'<a href="{DAYTONA}oil_f2026.pdf">デイトナ フィルター（PDF）↗</a>')
        if r['chain']:
            size, links = r['chain'].split('-')
            fields.append(('チェーン', f'{size}番・{links}リンク'))
            sources.append(f'<a href="https://didmc.com/chain/maker_{make.lower()}/">D.I.D チェーン適合表 ↗</a>')
        if r['front']:
            fields += [('フロントタイヤ', r['front']), ('リアタイヤ', r['rear'])]
            sources.append(f'<a href="{r["source"]}">Honda 主要諸元 ↗</a>')
        if r['plug'] != '-':
            fields.append(('スパークプラグ', 'NGK ' + r['plug']))
            if honda:
                cc = '300-399' if slug.startswith('gb350') else '200-299' if '250' in slug else '100-199'
                sources.append(f'<a href="https://www.ngk-sparkplugs.jp/ngk/sparkplugs/search/vehicle_type/result?cc={cc}&amp;maker=%E3%83%9B%E3%83%B3%E3%83%80&amp;type=5">NGK 適応品番検索 ↗</a>')
            else:
                sources.append(f'<a href="https://faq.kawasaki-motors.com/faq/show/1332?site_domain=default">Kawasaki 取扱説明書の閲覧方法 ↗</a>　該当箇所は{r["page"]}ページ')
        service_info = ''
        if r['oil']:
            front, rear, *dual = r['pressure'].split('/')
            rear_note = f'（1人）／{dual[0]} kPa（2人）' if dual else ''
            service_info = f'''<section class="maintenance"><h3>エンジンオイル</h3>
<dl><div><dt>通常交換</dt><dd>{r['oil']} L</dd></div>
<div><dt>フィルター同時交換</dt><dd>{r['with_filter']} L</dd></div>
<div><dt>粘度（SAE）</dt><dd>{r['viscosity']}</dd></div></dl>
<p>交換量は目安です。外気温・指定規格と交換後の油面を取扱説明書の手順で確認してください。</p>
<h3>タイヤ空気圧（冷間時）</h3>
<dl><div><dt>前輪</dt><dd>{front} kPa</dd></div><div><dt>後輪</dt><dd>{rear} kPa{rear_note}</dd></div></dl>
<p>純正仕様の数値です。乗車人数・積載条件に合わせ、車体の指定ラベルも確認してください。</p>
<p><a href="{r['source']}">Kawasaki 取扱説明書 ↗</a>　電子版の掲載ページ　オイル {r['oil_pages']} ／ 空気圧 {r['air_page']}</p></section>'''
        values = ''.join(f'<div><dt>{label}</dt><dd>{val}</dd></div>' for label,val in fields)
        sections.append(f"""<article id="{i}"><h2>{r['code']} <small>{r['year']}年{year_type.removesuffix('年')}</small></h2>
<dl>{values}</dl>{service_info}<div class="sources">出典　{'　'.join(sources)}</div>{shopping_links(fields)}</article>""")
    disclosure = ('<p class="ad">広告を含みます。Amazonのアソシエイトとして、Motoriaは適格販売により収入を得ています。</p>' if TAG else '')
    details = f"""<div class="hero"><div class="wrap"><a href="../">← 適合パーツ検索</a>
<h1>{name}</h1><p>{maker}　国内仕様　/　{parts}</p></div></div>
<div class="wrap spec"><form hidden><label for="variant">{year_type}・型式を選ぶ</label>
<select id="variant"><option value="">すべての仕様を比較</option>{options}</select></form>
<p>{hint} 掲載のない年や改造車への適合は未確認です。購入前に現車と取扱説明書、部品メーカーの適合表をご確認ください。</p>
<p>掲載品番は交換候補の一例です。記載のない部品は未確認です。チェーンは純正スプロケットを前提とし、強度やシールの指定も適合表でご確認ください。</p>{disclosure}
{''.join(sections)}<a href="../">← ほかの車種を探す</a></div>"""
    render(slug, f'{name}の適合パーツ（{parts}）', f'{maker} {name}（{codes}）の{parts}の規格・品番を{year_type}別に確認。メーカー資料へのリンク付き。', details)

render('', 'バイクの車種別適合パーツ検索・オイル量・空気圧', '車種名・型式・部品番号から、国内仕様のバイクのバッテリー、オイルフィルター、チェーン、タイヤ、プラグや一部車種のオイル量・粘度・空気圧を検索できます。', f"""
<div class="hero finder"><div class="wrap">
<span class="eyebrow">MOTORIA　 /　 PARTS FINDER</span>
<h1>車種別<span>適合パーツ検索</span></h1>
<p>国内{len(cards)}車種の消耗品を検索。オイル量・粘度・空気圧は掲載のある車種に絞り込めます。</p>
<form hidden role="search"><label class="query"><input id="q" aria-label="車種名・型式・部品番号" type="search" placeholder="車種名・型式・部品番号" maxlength="80"></label>
<div class="quick">例 <button type="button">レブル250</button><button type="button">PCX</button><button type="button">JA65</button><button type="button">Ninja 400</button></div></form>
</div></div>
<section class="wrap results"><div class="bar"><h2>掲載車種 <span id="count" aria-live="polite">{len(cards)}件</span></h2>
<div id="filters" hidden><select id="make" aria-label="メーカー"><option value="">全メーカー</option>{''.join(f'<option>{m}</option>' for m in MAKERS)}</select>
<select id="kind" aria-label="掲載項目"><option value="">全項目</option>{''.join(f'<option>{k}</option>' for k in TYPES.values())}</select></div></div>
<p>国内仕様が対象です。Hondaは発表年、その他はモデル年を掲載しています。</p>
<ul>{''.join(cards)}</ul>
<div id="empty" hidden>該当する車種がありません。型式の一部でも検索できます。<br><button type="button">条件をクリア</button></div></section>""")
urls = ['', 'parts/'] + [f'parts/{slug}/' for slug in models]
if pages:
    write('sitemap.txt', ''.join(BASE + u + '\n' for u in urls))
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + ''.join(f'  <url><loc>{BASE}{url}</loc></url>\n' for url in urls) + '</urlset>\n')
