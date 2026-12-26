"""questions.json -> scripts/tags.json(표준 태그) + scripts/questions.index.json(경량 목차) 생성.

사용: python scripts/build_index.py
- 문항에 `tags` 배열이 있으면 그대로 쓰고(표준 태그 검사), 없으면 `tag`(개념) 매핑 + 지문 키워드(장면)로 자동 부여한다.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QPATH = os.path.join(ROOT, 'questions.json')
TAGS_PATH = os.path.join(ROOT, 'scripts', 'tags.json')
INDEX_PATH = os.path.join(ROOT, 'scripts', 'questions.index.json')

# 개념 표준 태그 <- 기존 자유 태그
CONCEPT = {
    '#할인율': ['할인 계산', '중복 할인', '할인 비교', '할인율 계산', '실질 할인율'],
    '#단가비교': ['단가 비교', '1+1 비교', '묶음 가격'],
    '#퍼센트': ['퍼센트', '%와 %p', '비율', '달성률', '비중 변화', '상대 위험'],
    '#증감률': ['인상률', '연속 인상', '증가율', '감소율', '변화율의 기준', '연평균 성장률',
              '손실 회복', '연속 변화', '기하평균', '변동성', '실질 증가율'],
    '#이자·저축': ['예금과 적금', '단리 이자', '저금', '대출 이자', '복리', '72의 법칙',
               '예금 이자', '연금 계산', '복리 비용'],
    '#세금·수수료': ['부가세', '이자 세금', '수수료'],
    '#환율': ['환율'],
    '#손익·예산': ['손익분기점', '손익 판단', '시간 비용', '예산 짜기'],
    '#비례': ['비례', '반비례', '복용량', '일의 양', '닮음'],
    '#단위환산': ['단위 환산', '평수 환산', '단위 시간 환산', '시차'],
    '#어림셈': ['어림셈', '암산', '곱셈 요령', '짝 지어 더하기'],
    '#사칙연산': ['거스름돈', '돈 세기', '덧셈', '뺄셈', '곱셈', '나눗셈', '소수 곱셈',
              '나머지 처리', '정수 계산', '분배법칙', '거듭제곱', '온도 차'],
    '#분수·소수': ['분수 덧셈', '분수', '분수만큼', '소수와 분수', '분수 나눗셈', '분수 비교', '소수'],
    '#평균·통계': ['평균과 중앙값', '평균', '그래프 축', '표본 편향', '상관과 인과', '비교 기준',
               '1인당 지표', '확률과 통계'],
    '#확률': ['기댓값', '독립 사건', '기저율', '여사건', '적어도', '비복원 추출', '전체 확률', '누적 위험'],
    '#경우의수': ['곱의 법칙', '경우의 수', '조합 직관', '악수 세기', '순서 세기', '비둘기집 원리'],
    '#시간계산': ['시각 계산', '시계', '시간 더하기', '걸린 시간', '복용 시간'],
    '#날짜·달력': ['날짜 세기', '요일', '요일 계산', '날짜 간격', '영업일', '나이 계산'],
    '#속력·거리': ['속력', '거리와 시간'],
    '#규칙찾기': ['규칙 찾기', '반복 규칙', '뛰어 세기', '두 배 규칙', '나무 심기', '기억력',
              '최소공배수', '소인수분해'],
    '#수열': ['수열', '등비수열', '수열의 합', '등차수열', '피보나치'],
    '#방정식': ['일차방정식', '연립방정식', '방정식 활용', '방정식과 부등식', '일차부등식',
             '나이 퍼즐', '저울 퍼즐', '인수분해', '다항식',
             '곱셈공식', '항등식', '나머지정리', '인수정리', '복소수'],
    '#함수·그래프': ['함숫값', '이차함수', '기울기', '일차함수', '좌표'],
    '#지수·로그': ['제곱근 계산', '지수와 로그', '지수법칙', '로그', '반감기', '로그의 성질'],
    '#도형': ['둘레', '넓이', '원의 넓이', '피타고라스 정리', '삼각형의 각', '도형 세기', '쌓기나무', '방향 찾기'],
    '#논리': ['거꾸로 생각하기', '논리 퍼즐', '명제와 대우'],
}

# 장면 표준 태그 <- 지문 키워드
SCENE = {
    '#장보기': ['마트', '장보기', '시장', '봉지', '진열', '과일', '우유', '채소'],
    '#카페·외식': ['카페', '커피', '식당', '음식점', '아메리카노', '배달', '외식', '치킨'],
    '#금융': ['은행', '예금', '적금', '대출', '이자', '투자', '주식', '연금', '펀드', '환율', '카드', '수익률'],
    '#직장·월급': ['월급', '연봉', '회사', '회의', '출근', '팀', '보고서', '매출', '프로젝트', '성과급', '직원'],
    '#건강·약': ['복용', '약을', '약은', '알약', '시럽', '혈압', '병원', '건강', '걷기', '운동', '칼로리', '체중', '혈당', '걸음'],
    '#교통·여행': ['버스', '지하철', '택시', '기차', '여행', 'km', '비행기', '운전', '주유', '항공'],
    '#집·생활비': ['전기', '관리비', '수도', '가스', '평수', '아파트', '이사', '월세', '전세', '고지서', '보일러', '난방'],
    '#요리': ['인분', '요리', '레시피', '큰술', '김장', '반찬', '된장국', '밥을'],
    '#취미·여가': ['텃밭', '화분', '뜨개', '게임', '영화', '등산', '바둑', '사진', '공연'],
    '#명절·경조사': ['축의금', '조의', '명절', '설날', '추석', '세뱃돈', '모임', '생일', '결혼'],
    '#뉴스·통계': ['뉴스', '기사', '조사', '통계', '그래프', '지지율', '발표', '설문'],
    '#쇼핑': ['할인', '세일', '쿠폰', '쇼핑', '1+1', '옷', '정가', '포인트'],
    '#학교·공부': ['학교', '시험 점수', '반 ', '학생', '수업', '문제집', '교실'],
    '#계절·날씨': ['겨울', '여름', '봄', '가을', '기온', '날씨', '장마', '연말', '눈이', '폭염'],
}

STANDARD = list(CONCEPT) + list(SCENE)
TAG2STD = {t: s for s, ts in CONCEPT.items() for t in ts}


def auto_tags(q):
    tags = []
    c = TAG2STD.get(q.get('tag', ''))
    if c:
        tags.append(c)
    text = q.get('ctx', '') + ' ' + q.get('q', '')
    hits = sorted(((sum(text.count(k) for k in ks), s) for s, ks in SCENE.items()), reverse=True)
    tags += [s for n, s in hits if n > 0][:2]
    return tags


def main():
    d = json.load(open(QPATH, encoding='utf-8'))
    aud_of, ep_of = {}, {}
    for aud, eps in d['EPX'].items():
        for i, (title, ids) in enumerate(eps):
            for qid in ids:
                aud_of[qid], ep_of[qid] = aud, (f'Day {i + 1} {title}' if aud == 'prehs1' else f'{i + 3}회 {title}')
    unmapped, bad = set(), []
    index = []
    for qid, q in d['Q'].items():
        if 'tags' in q:
            tags = q['tags']
            bad += [(qid, t) for t in tags if t not in STANDARD]
        else:
            tags = auto_tags(q)
            if q.get('tag') not in TAG2STD:
                unmapped.add(q.get('tag'))
        topic = re.sub(r'\s+', ' ', q.get('ctx', ''))[:40]
        index.append({'id': qid, 'aud': aud_of.get(qid, 'core'), 'ep': ep_of.get(qid, '1·2회(코드)'),
                      'topic': topic, 'tags': tags})
    json.dump({'concept': list(CONCEPT), 'scene': list(SCENE), 'all': STANDARD,
               'legacy_map': TAG2STD}, open(TAGS_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(INDEX_PATH, 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(e, ensure_ascii=False) for e in index) + '\n]\n')
    print(f'standard tags: {len(STANDARD)}, indexed: {len(index)}')
    if unmapped:
        print('WARN unmapped legacy tags:', unmapped)
    if bad:
        print('ERROR non-standard tags:', bad)
        sys.exit(1)


if __name__ == '__main__':
    main()
