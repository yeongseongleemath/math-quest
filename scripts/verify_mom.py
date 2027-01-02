"""엄마표 학습지(mom.html, data/mom-sheets.json, sitemap.xml) 검산. 사용: python scripts/verify_mom.py

그림 데이터에서 정답을 따로 구해 ans와 비교하고, 공개 페이지에 신분이 드러나는 낱말이 없는지 본다.
새 tag를 추가하면 CHECK에도 검산식을 추가한다.
"""
import json, os, re, sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
read = lambda p: open(os.path.join(ROOT, p), encoding='utf-8').read()
KO = {'circle': '동그라미', 'triangle': '세모', 'square': '네모'}
nums = lambda s: [int(n) for n in re.findall(r'\d+', s)]


def pattern(p):
    items = p['fig']['items']
    known = [i for i in items if i]
    size = next(n for n in range(1, len(known)) if all(known[i] == known[i % n] for i in range(len(known))))
    return p['ans'] == ', '.join(KO[known[i % size]] for i in range(len(known), len(items)))


def make_ten(p):
    a, b = p['fig']['counts']
    return nums(p['ans']) == [a, 10 - a, b - (10 - a), a + b] and nums(p['q'])[:2] == [a, b]


def split(p):
    n, v = p['fig']['count'], nums(p['ans'])
    return v[-1] == n == nums(p['q'])[0] and all(a + b == n for a, b in zip(v[:-1:2], v[1:-1:2]))


CHECK = {
    '10 만들기': lambda p: nums(p['ans']) == [10 - p['fig']['counts'][0]] and nums(p['q'])[0] == p['fig']['counts'][0],
    '가르기': split,
    '받아올림 덧셈': make_ten,
    '규칙 찾기': pattern,
    '시계 보기': lambda p: nums(p['ans']) == [p['fig']['hour'], p['fig']['minute']],
    '똑같이 나누기': lambda p: p['fig']['count'] == nums(p['q'])[0] and nums(p['ans'])[0] * 3 == p['fig']['count'] and '세 사람' in p['q'],
}

errors = []
sheets = json.loads(read('data/mom-sheets.json'))['sheets']
if [s['no'] for s in sheets] != list(range(1, len(sheets) + 1)):
    errors.append('회차 번호가 1부터 이어지지 않음')
for s in sheets:
    if len(s['problems']) != 6:
        errors.append(f"{s['no']}회: A4 한 장은 6문제")
    for i, p in enumerate(s['problems'], 1):
        if p['tag'] not in CHECK or not CHECK[p['tag']](p):
            errors.append(f"{s['no']}회 {i}번({p['tag']}): 정답 검산 실패")

html = read('mom.html')
for word in ('교사', '선생', '학교', '교육청', '재직', '담임'):
    if word in html + read('data/mom-sheets.json'):
        errors.append('신분이 드러날 수 있는 낱말: ' + word)
for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
    json.loads(m)
locs = [e.text for e in ET.fromstring(read('sitemap.xml').encode()).iter() if e.tag.endswith('}loc')]
if len(locs) != len(set(locs)) or not any(u.endswith('/mom.html') for u in locs):
    errors.append('sitemap.xml: 중복 주소가 있거나 mom.html 이 없음')

print('\n'.join(errors) or f'오류 0건 (학습지 {len(sheets)}회, {sum(len(s["problems"]) for s in sheets)}문제, sitemap {len(locs)}개)')
sys.exit(bool(errors))
