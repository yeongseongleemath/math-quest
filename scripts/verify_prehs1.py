"""예비 고1 미리보기(H1a~H7e) 35문항 검산. 사용: python scripts/verify_prehs1.py  (pip install sympy)

정답을 questions.json에서 읽지 않고 문제 조건에서 SymPy로 따로 구한 뒤,
화면에 보이는 보기·칩 글자를 수식으로 바꿔 비교한다. 정답은 정확히 하나만 맞아야 한다.
"""
import itertools, json, os, re, sys
import sympy as sp
from sympy.parsing.sympy_parser import (parse_expr, standard_transformations,
                                        implicit_multiplication, convert_xor)

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, 'questions.json'), encoding='utf-8'))
Q, DAYS = D['Q'], D['EPX']['prehs1']
x, y, a, b, c, k, t = sp.symbols('x y a b c k t')
I = sp.I
NS = dict(x=x, y=y, a=a, b=b, c=c, k=k, t=t, i=I, sqrt=sp.sqrt, Integer=sp.Integer,
          Float=sp.Float, Rational=sp.Rational, Symbol=sp.Symbol)
SUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹', '0123456789')


def P(s):
    s = re.sub('[⁰¹²³⁴⁵⁶⁷⁸⁹]+', lambda m: '**' + m[0].translate(SUP), s)
    s = s.replace('−', '-').replace('×', '*').replace('÷', '/')
    s = re.sub(r'√(\d+)', r'sqrt(\1)', s).replace('√', 'sqrt')
    s = re.sub(r'(?<![a-z])([a-z])(?=[a-z](?![a-z]))', r'\1*', s)      # ab -> a*b
    s = re.sub(r'(?<![a-z])([a-z])\(', r'\1*(', s)                     # x( -> x*(
    return parse_expr(s, local_dict=NS, global_dict=NS, evaluate=True,
                      transformations=standard_transformations + (convert_xor, implicit_multiplication))


eq = lambda u, v: sp.simplify(sp.expand(u - v)) == 0
val = lambda s: P(s)
pair = lambda s: tuple(P(p.split('=')[1]) for p in s.split(','))       # 'a = 2, b = 3'
rem = lambda f, g: sp.rem(f, g, x)
ident = lambda e, *u: tuple(sp.solve(sp.Poly(sp.expand(e), x).coeffs(), u, dict=True)[0][v] for v in u)


def one(q, ok):
    """보기 하나하나를 판정해 맞는 번호 목록을 돌려준다"""
    return [i for i, o in enumerate(q['opts']) if ok(o)]


def expr(q, target): return one(q, lambda o: eq(val(o), target))
def pairs(q, target): return one(q, lambda o: '=' in o and pair(o) == target)


def factored(q, target):  # 식이 같고, 모든 인수가 유리수 범위에서 더 나뉘지 않아야 정답
    def full(o):
        fs = re.findall(r'\(([^)]*)\)', o)
        return eq(val(o), target) and all(sp.Poly(P(f), x).is_irreducible for f in fs)
    return one(q, full)


def fills(q, cond):
    """칩을 빈칸에 넣는 모든 방법 중 조건을 만족하는 것 (같은 글자는 한 번만)"""
    n = q['tpl'].count('□')
    return sorted({p for p in itertools.permutations(q['chips'], n) if cond(*map(val, p))})


xy = sp.solve([x + y - 4, x * y - 1], [x, y], dict=True)[0]
f3c, f3e, f7c = x**3 - 2*x + 1, 4*x**2 + 2*x - 1, x**3 + 2*x**2 - x + 3
r3d = sp.solve([a + b - 3, 2*a + b - 5], [a, b])
h4d = x**3 + a*x**2 + b*x + 2
r4d = sp.solve([h4d.subs(x, 1), h4d.subs(x, 2)], [a, b])
r7b = ident(x**2 + a*x + 6 - (x + 2)*(x + b), a, b)
s7a = sp.solve(x + 1/x - 3, x)[0]
g = sp.Function('f')
# H3b: 임의의 삼차식으로 f(x)를 x-2로 나눈 나머지를 구해 보기의 f(...)와 견준다
gen = a*x**3 + b*x**2 + c*x + k
H3B = {'f(−2)': gen.subs(x, -2), 'f(0)': gen.subs(x, 0), 'f(2)': gen.subs(x, 2), '−f(2)': -gen.subs(x, 2)}
# H4b: f(3)=0인 일반식 (x-3)(ax²+bx+c)를 언제나 나누는지
g4b = (x - 3)*(a*x**2 + b*x + c)

CHECK = {
 'H1a': lambda q: fills(q, lambda u, v: eq((x + 4)**2, x**2 + u*x + v)),
 'H1b': lambda q: expr(q, sp.expand((a + b + c)**2)),
 'H1c': lambda q: expr(q, sp.expand((x + 2)**3)),
 'H1d': lambda q: expr(q, sp.simplify((x**3 + y**3).subs(xy))),
 'H1e': lambda q: expr(q, sp.expand((x - 3)*(x**2 + 3*x + 9))),
 'H2a': lambda q: expr(q, sp.expand((x + 3)*(x - 5))),
 'H2b': lambda q: one(q, lambda o: eq(*map(val, o.split('=')))),
 'H2c': lambda q: fills(q, lambda u, v: (u, v) == ident(a*x + b - (3*x - 2), a, b)),
 'H2d': lambda q: pairs(q, ident(a*(x - 1) + b*(x + 2) - (5*x + 1), a, b)),
 'H2e': lambda q: pairs(q, ident((a - 2)*x + (b + 1), a, b)),
 'H3a': lambda q: expr(q, (x**2 - 3*x + 5).subs(x, 2)),
 'H3b': lambda q: one(q, lambda o: eq(H3B[o], rem(gen, x - 2))),
 'H3c': lambda q: fills(q, lambda u, v: u == sp.solve(x + 1, x)[0] and v == f3c.subs(x, u) == rem(f3c, x + 1)),
 'H3d': lambda q: expr(q, r3d[a]*x + r3d[b]),
 'H3e': lambda q: expr(q, rem(f3e, 2*x - 1)),
 'H4a': lambda q: factored(q, x**2 - 5*x + 6),
 'H4b': lambda q: one(q, lambda o: eq(rem(g4b, val(o)), 0)),
 'H4c': lambda q: fills(q, lambda u, v: u == 0 and v == sp.solve(rem(x**3 + k*x + 2, x - 1), k)[0]),
 'H4d': lambda q: pairs(q, (r4d[a], r4d[b])),
 'H4e': lambda q: expr(q, sp.solve(rem(x**3 + 2*x**2 + k*x + 4, x + 2), k)[0]),
 'H5a': lambda q: factored(q, 2*x**2 + 5*x + 3),
 'H5b': lambda q: fills(q, lambda u, v: eq(x**3 + 27, (x + 3)*(x**2 - u*x + v))),
 'H5c': lambda q: factored(q, x**4 - 5*x**2 + 4),
 'H5d': lambda q: factored(q, x**3 - 6*x**2 + 11*x - 6),
 'H5e': lambda q: factored(q, x**4 - 16),
 'H6a': lambda q: expr(q, sp.sqrt(12) - sp.sqrt(3)),
 'H6b': lambda q: fills(q, lambda u, v: (u, v) == (I**2, I**4)),
 'H6c': lambda q: expr(q, sp.expand((2 + I)*(3 - I))),
 'H6d': lambda q: expr(q, sp.simplify((1 + I)/(1 - I))),
 'H6e': lambda q: expr(q, sp.sqrt(-2)*sp.sqrt(-8)),
 'H7a': lambda q: fills(q, lambda u, v: u == 2 and v == 9 - u == sp.simplify(s7a**2 + 1/s7a**2)),
 'H7b': lambda q: expr(q, sum(r7b)),
 'H7c': lambda q: expr(q, rem(f7c, x + 2)),
 'H7d': lambda q: factored(q, x**3 - 3*x**2 + 4),
 # 세 번째 보기(f(3))는 일반 삼차식으로 f(x) ÷ (x+3)의 나머지와 견준다
 'H7e': lambda q: one(q, lambda o: eq(rem(gen, x + 3), gen.subs(x, 3)) if 'f(3)' in o else eq(*map(val, o.split('=')))),
}

errs, types = [], {'mc': 0, 'fill': 0}


def need(cond, qid, msg):
    if not cond: errs.append(f'{qid}: {msg}')


ids = [i for _, qs in DAYS for i in qs]
need(ids == [f'H{d}{s}' for d in range(1, 8) for s in 'abcde'], 'EPX', 'ID 순서·개수')
need(set(CHECK) == set(ids), 'CHECK', '검산식 누락')
need(sorted(i for i in Q if re.fullmatch(r'H\d+[a-e]', i)) == sorted(ids), 'Q', '목록 밖의 H 문항')
for qid in ids:
    q = Q[qid]; types[q['type']] += 1
    for f in ('tag', 'ctx', 'q', 'hint', 'exp', 'coach'):
        need(q.get(f) and q.get(f + '_en'), qid, f'{f}/{f}_en 없음')
        need(not re.search('[가-힣]', q.get(f + '_en', '')), qid, f'{f}_en에 한글')
    need(not re.search('선생|교사|학원|수강|강의|유료|결제|등록', json.dumps(q, ensure_ascii=False)), qid, '금지 표현')
    got = CHECK[qid](q)
    if q['type'] == 'mc':
        need(len(q['opts']) == 4 and len(set(q['opts'])) == 4, qid, '보기 4개·중복')
        need(q['ans'] in range(4), qid, 'ans 범위')
        need(len(q.get('opts_en', q['opts'])) == 4, qid, 'opts_en 길이')
        need(not re.search('[가-힣]', ''.join(q.get('opts_en', q['opts']))), qid, '영어 보기에 한글')
        need(got == [q['ans']], qid, f'정답 불일치/복수 정답: 검산 {got}, 데이터 {q["ans"]}')
        shown = f'{q["ans"] + 1}번 {q["opts"][q["ans"]]}'
        # 오답끼리도 값이 같은 보기가 없어야 한다
        try: vs = [H3B[o] if qid == 'H3b' else val(o) for o in q['opts']]
        except Exception: vs = None
        if vs: need(all(not eq(u, v) for u, v in itertools.combinations(vs, 2)) or qid == 'H5e', qid, '값이 같은 보기')
    else:
        need(len(set(q['chips'])) == len(q['chips']), qid, '칩 중복')
        need(q['tpl'].count('□') == len(q['ans']) == q.get('tpl_en', q['tpl']).count('□'), qid, '빈칸 수')
        need(got == [tuple(q['ans'])], qid, f'정답 불일치/복수 정답: 검산 {got}, 데이터 {q["ans"]}')
        shown = ', '.join(q['ans'])
    print(('OK  ' if not any(e.startswith(qid) for e in errs) else 'FAIL'), qid, q['type'].ljust(4), shown)
for n, (title, qs) in enumerate(DAYS, 1):
    m = sum(Q[i]['type'] == 'mc' for i in qs)
    need(m in (3, 4), f'Day {n}', f'mc {m}개')
print(f'\n문항 {len(ids)}개 (mc {types["mc"]} · fill {types["fill"]}), 정답 위치 {[sum(Q[i].get("ans") == n for i in ids) for n in range(4)]}, 오류 {len(errs)}건')
for e in errs: print('ERROR', e)
sys.exit(bool(errs))
