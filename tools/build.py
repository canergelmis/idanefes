"""Build the SEO head of every page, the English pages under /en/, and sitemap.xml.

Run from the repo root after any change to index.html, bal.html, story.html or PAGES below:
    python -P tools/build.py          write the files
    python -P tools/build.py --check  exit 1 if the committed files are out of date

Edit the Turkish pages only. Each English text lives beside its Turkish one, in data-en="...".
Never edit en/*.html by hand: this script overwrites them.
"""
import json
import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://www.idanefes.com/'
ORG = SITE + '#organization'

# tr = source file, en = generated file under en/. Every fact here is already stated on the pages.
PAGES = {
    'home': {
        'tr': ('index.html', '', "Ida Nefes · Kaz Dağları'ndan bal",
               "Çanakkale'nin Yenice ilçesinde, Kaz Dağları'ndaki arazimizde kendi kolonilerimizden bal. Aynı arazide trüf aşılı meşeler, safran, salep ve aromatik bitkiler."),
        'en': ('index.html', '', 'Ida Nefes · Honey from Mount Ida, Türkiye',
               'Honey from our own colonies, on our land on Mount Ida (Kaz Dağları) in Yenice, Çanakkale. On the same land: truffle-inoculated oaks, saffron, salep and aromatic herbs.'),
    },
    'honey': {
        'tr': ('bal.html', 'bal.html', 'Kaz Dağları balı, 400 g · Ida Nefes',
               "Güz balı ve bahar balı. Yenice, Çanakkale'deki arazimizde kendi kolonilerimizden, 400 g cam kavanozda. 2026 ilkbahar hasadının analiz sonuçları bu sayfada."),
        'en': ('honey.html', 'honey.html', 'Mount Ida honey, 400 g · Ida Nefes',
               'Autumn honey and spring honey from our own colonies in Yenice, Çanakkale, in a 400 g glass jar. The analysis results of the spring 2026 harvest are on this page.'),
    },
    'story': {
        'tr': ('story.html', 'story.html', "Hikayemiz: Kaz Dağları'ndaki arazimiz · Ida Nefes",
               "Oğlanalanı köyünde, Kaz Dağları'nın ormanları içindeki arazimizde dört yıldır doğayla uyumlu üretim: bal, polen, safran, salep ve trüf aşılı meşeler."),
        'en': ('story.html', 'story.html', 'Our story: our land on Mount Ida · Ida Nefes',
               'In the village of Oğlanalanı, on our land inside the forests of Mount Ida, four years of producing in harmony with nature: honey, pollen, saffron, salep and truffle-inoculated oaks.'),
    },
}
OG_ALT = {'tr': 'IDA NEFES, ormanlı bir zirve ve bulutlar', 'en': 'IDA NEFES, a forested peak and clouds'}
ARIA = {'Adet': 'Quantity', 'Azalt': 'Decrease', 'Artır': 'Increase', 'TR / EN: English': 'TR / EN: Türkçe'}
LANG_TR, LANG_EN = '<b>TR</b> / EN', 'TR / <b>EN</b>'


def url(key, lang):
    return SITE + ('en/' if lang == 'en' else '') + PAGES[key][lang][1]


def schema(key, lang):
    tr = lang == 'tr'
    _, _, title, desc = PAGES[key][lang]
    here = url(key, lang)
    org = {
        '@type': 'Organization', '@id': ORG, 'name': 'Ida Nefes', 'alternateName': 'İda Nefes', 'url': SITE,
        'logo': SITE + 'ida-nefes-logo-label.svg', 'image': SITE + 'og.jpg', 'description': PAGES['home'][lang][3],
        'email': 'info@idanefes.com',
        'contactPoint': {'@type': 'ContactPoint', 'contactType': 'sales', 'email': 'siparis@idanefes.com',
                         'availableLanguage': ['tr', 'en']},
        'location': {'@type': 'Place', 'name': 'Kaz Dağları' if tr else 'Mount Ida (Kaz Dağları)',
                     'address': {'@type': 'PostalAddress', 'addressLocality': 'Oğlanalanı, Yenice',
                                 'addressRegion': 'Çanakkale', 'addressCountry': 'TR'}},
    }
    site = {'@type': 'WebSite', '@id': SITE + '#website', 'url': SITE, 'name': 'Ida Nefes',
            'inLanguage': ['tr', 'en'], 'publisher': {'@id': ORG}}
    page = {'@type': 'AboutPage' if key == 'story' else 'WebPage', '@id': here + '#webpage', 'url': here, 'name': title,
            'description': desc, 'inLanguage': lang, 'isPartOf': {'@id': SITE + '#website'}, 'about': {'@id': ORG}}
    graph = [org, site, page]
    if key != 'home':
        name = {'honey': ('Bal', 'Honey'), 'story': ('Hikayemiz', 'Our story')}[key][0 if tr else 1]
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Ida Nefes', 'item': url('home', lang)},
            {'@type': 'ListItem', 'position': 2, 'name': name, 'item': here}]})
    if key == 'honey':
        prop = lambda t, e, vt, ve: {'@type': 'PropertyValue', 'name': t if tr else e, 'value': vt if tr else ve}
        page['mainEntity'] = {'@id': SITE + 'bal.html#product'}
        # No offers: the price is deliberately not on the site. Add offers here once a price is published.
        graph.append({
            '@type': 'Product', '@id': SITE + 'bal.html#product', 'name': 'Ida Nefes Bal' if tr else 'Ida Nefes Honey',
            'url': here, 'image': SITE + 'img/bal-lg.webp', 'description': desc, 'category': 'Bal' if tr else 'Honey',
            'brand': {'@type': 'Brand', 'name': 'Ida Nefes'}, 'manufacturer': {'@id': ORG},
            'weight': {'@type': 'QuantitativeValue', 'value': 400, 'unitCode': 'GRM'},
            'countryOfOrigin': {'@type': 'Country', 'name': 'Türkiye'},
            'additionalProperty': [
                prop('Üretim yeri', 'Produced in', 'Yenice, Çanakkale · Kaz Dağları', 'Yenice, Çanakkale · Mount Ida'),
                prop('Hasat', 'Harvest', '2026 ilkbahar', 'Spring 2026'),
                prop('Ambalaj', 'Packaging', 'Cam kavanoz', 'Glass jar'),
                prop('Prolin', 'Proline', '914,76 mg/kg', '914.76 mg/kg'),
            ]})
    return {'@context': 'https://schema.org', '@graph': graph}


def head(key, lang):
    _, _, title, desc = PAGES[key][lang]
    here, t, d = url(key, lang), escape(title), escape(desc)
    other = 'en' if lang == 'tr' else 'tr'
    loc = {'tr': 'tr_TR', 'en': 'en_US'}
    ld = json.dumps(schema(key, lang), ensure_ascii=False, indent=1).replace('</', '<\\/')
    return f'''<!-- seo:start (written by tools/build.py) -->
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{here}">
<link rel="alternate" hreflang="tr" href="{url(key, 'tr')}">
<link rel="alternate" hreflang="en" href="{url(key, 'en')}">
<link rel="alternate" hreflang="x-default" href="{url(key, 'tr')}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Ida Nefes">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{here}">
<meta property="og:image" content="{SITE}og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{OG_ALT[lang]}">
<meta property="og:locale" content="{loc[lang]}">
<meta property="og:locale:alternate" content="{loc[other]}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}og.jpg">
<script type="application/ld+json">
{ld}
</script>
<!-- seo:end -->'''


def with_head(html, key, lang):
    out, n = re.subn(r'<!-- seo:start.*?<!-- seo:end -->', lambda _: head(key, lang), html, flags=re.S)
    assert n == 1, f'{key}: seo markers found {n} times'
    return out


def once(html, old, new):
    assert html.count(old) == 1, f'{old!r} found {html.count(old)} times'
    return html.replace(old, new)


def english(tr_html, key):
    h = with_head(tr_html, key, 'en')
    h = once(h, '<html lang="tr">', '<html lang="en">')
    h = re.sub(r'<!-- gift section.*?-->\n', '', h, flags=re.S)
    h = re.sub(r'<(\w+)([^>]*?) data-en="([^"]*)"([^>]*)>.*?</\1>', r'<\1\2\4>\3</\1>', h, flags=re.S)
    h = re.sub(r' alt="[^"]*" data-en-alt="([^"]*)"', r' alt="\1"', h)
    for a, b in ARIA.items():
        h = h.replace(f'aria-label="{a}"', f'aria-label="{b}"')
    # the language link points back to the Turkish page
    h, n = re.subn(r'(<a id="lang" )href="[^"]*" hreflang="en"', rf'\1href="../{PAGES[key]["tr"][1]}" hreflang="tr"', h)
    assert n == 1, f'{key}: language link'
    h = once(h, LANG_TR, LANG_EN)
    # pages live one folder down
    h = h.replace('href="bal.html"', 'href="honey.html"')
    h = re.sub(r'(src|href)="((?:img|fonts|frames-white)/|ida-nefes-)', r'\1="../\2', h)
    h = h.replace('url(fonts/', 'url(../fonts/').replace("DIR = 'frames-white'", "DIR = '../frames-white'")
    assert 'data-en' not in h, f'{key}: untranslated data-en left'
    return h


def sitemap():
    rows = []
    for key in PAGES:
        alts = ''.join(f'    <xhtml:link rel="alternate" hreflang="{l}" href="{url(key, g)}"/>\n'
                       for l, g in (('tr', 'tr'), ('en', 'en'), ('x-default', 'tr')))
        rows += [f'  <url>\n    <loc>{url(key, lang)}</loc>\n{alts}  </url>\n' for lang in ('tr', 'en')]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + ''.join(rows) + '</urlset>\n')


def main():
    out = {ROOT / 'sitemap.xml': sitemap()}
    for key, p in PAGES.items():
        src = ROOT / p['tr'][0]
        tr_html = with_head(src.read_text('utf-8'), key, 'tr')
        out[src] = tr_html
        out[ROOT / 'en' / p['en'][0]] = english(tr_html, key)
    stale = [f for f, s in out.items() if not f.exists() or f.read_text('utf-8') != s]
    if '--check' in sys.argv:
        print('out of date: ' + ', '.join(str(f.relative_to(ROOT)) for f in stale) if stale else 'up to date')
        sys.exit(bool(stale))
    for f in stale:
        f.parent.mkdir(exist_ok=True)
        f.write_text(out[f], 'utf-8', newline='\n')
    print(f'{len(stale)} written, {len(out) - len(stale)} unchanged')


if __name__ == '__main__':
    main()
