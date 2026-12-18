"""추천 로직 모듈

1) 손 길이와 그립으로 '적정 마우스 길이'를 계산한다. (ideal_length 함수)
2) 예산·손잡이(왼손)·연결 방식 같은 '꼭 지켜야 하는 조건'으로 후보를 거른다.
3) 남은 후보에 100점 만점 점수를 매겨 높은 순으로 보여준다.
   - 크기 적합도 60점 : 적정 길이와 똑같으면 60점, 1mm 차이마다 4점 감점
   - 모양 선호   20점 : 원하는 모양(대칭/비대칭)과 같으면 만점
   - 무게 선호   20점 : 원하는 무게 구간에 들어가면 만점, 벗어날수록 감점

※ 적정 길이 공식은 정확한 과학 공식이 아니라, 게이밍 커뮤니티에서 흔히 쓰는
   경험칙을 단순화한 것이다. 보고서에 한계로 적어 둔다.
"""

# 적정 길이 계산 기준
#   보통 손(18.25cm) + 클로 그립일 때 122mm 를 기준으로,
#   손이 1cm 커질 때마다 3.5mm 길게, 그립에 따라 팜 +4mm / 핑거팁 -5mm 보정한다.
BASE_HAND_CM = 18.25
BASE_LENGTH_MM = 122
MM_PER_CM = 3.5
GRIP_OFFSET = {
    "palm": 4,        # 팜: 손바닥 전체를 얹으므로 마우스가 길어야 편함
    "claw": 0,        # 클로: 손바닥 아랫부분만 닿음 (기준)
    "fingertip": -5,  # 핑거팁: 손끝으로만 잡으므로 짧은 마우스가 유리
}
GRIP_LABEL = {"palm": "팜 그립", "claw": "클로 그립", "fingertip": "핑거팁 그립"}

# 무게 선호 구간 (g)
WEIGHT_RANGE = {
    "ultralight": (0, 50, "초경량(50g 미만)"),
    "light": (50, 60, "경량(50~60g)"),
    "normal": (60, 200, "보통 이상(60g 이상)"),
    "any": (0, 200, "상관없음"),
}

# '작은 편/보통/큰 편'을 고른 경우 계산에 쓰는 대표 손 길이(cm)
HAND_PRESET = {"small": 16.5, "medium": 18.25, "large": 20.0}

TOLERANCE_MM = 3          # 적정 길이 ±3mm 를 '잘 맞는 범위'로 안내
SIZE_PENALTY_PER_MM = 4   # 적정 길이에서 1mm 멀어질 때마다 크기 점수 감점


def ideal_length(hand_cm, grip):
    """손 길이(cm)와 그립으로 적정 마우스 길이(mm)를 계산"""
    return round(BASE_LENGTH_MM + (hand_cm - BASE_HAND_CM) * MM_PER_CM + GRIP_OFFSET[grip], 1)


def size_label(hand_cm):
    if hand_cm < 17:
        return "작은 손"
    if hand_cm <= 19.5:
        return "보통 손"
    return "큰 손"


def fit_label(diff):
    """적정 길이와의 차이(mm)를 사람이 읽기 쉬운 적합도로 바꾼다. (화면에는 점수 대신 이것을 표시)"""
    if abs(diff) <= 1:
        return "매우 잘 맞음", "great"
    if abs(diff) <= TOLERANCE_MM:
        return "잘 맞음", "good"
    if diff > 0:
        return ("조금 커요", "near") if diff <= 7 else ("커요", "far")
    return ("조금 작아요", "near") if diff >= -7 else ("작아요", "far")


def score_mouse(m, ideal, shape_pref, weight_pref):
    """마우스 한 개의 점수와 항목별 점수, 설명 문장을 돌려준다."""
    reasons = []

    # 1. 크기 (60점): 적정 길이와 같으면 60점, 1mm 차이마다 4점 감점 (15mm 이상 차이 나면 0점)
    diff = m["length_mm"] - ideal
    size_score = max(0, 60 - abs(diff) * SIZE_PENALTY_PER_MM)
    if abs(diff) <= 1:
        reasons.append(f"길이 {m['length_mm']:g}mm로 적정 길이({ideal:g}mm)와 거의 같아요")
    elif abs(diff) <= TOLERANCE_MM:
        reasons.append(f"길이 {m['length_mm']:g}mm로 적정 범위(±{TOLERANCE_MM}mm) 안에 있어요")
    elif diff > 0:
        reasons.append(f"적정 길이보다 {diff:.1f}mm 길어요")
    else:
        reasons.append(f"적정 길이보다 {abs(diff):.1f}mm 짧아요")

    # 2. 모양 (20점)
    if shape_pref == "any" or m["shape"] == shape_pref:
        shape_score = 20
        if shape_pref != "any":
            reasons.append(f"원하시는 {m['shape']}형이에요")
    else:
        shape_score = 0
        reasons.append(f"원하시는 모양은 아니에요({m['shape']}형)")

    # 3. 무게 (20점): 구간 안이면 20점, 벗어난 1g마다 2점 감점
    lo, hi, label = WEIGHT_RANGE[weight_pref]
    w = m["weight_g"]
    if lo <= w < hi:
        weight_score = 20
        if weight_pref != "any":
            reasons.append(f"{w:g}g으로 {label}에 해당해요")
    else:
        gap = (lo - w) if w < lo else (w - hi + 1)
        weight_score = max(0, 20 - gap * 2)
        reasons.append(f"{w:g}g으로 원하시는 무게보다 {'가벼워요' if w < lo else '무거워요'}")

    total = round(size_score + shape_score + weight_score, 1)
    label, level = fit_label(diff)
    return {
        "fit": label,
        "fit_level": level,
        "total": total,
        "size": round(size_score, 1),
        "shape": shape_score,
        "weight": round(weight_score, 1),
        "diff": round(diff, 1),
        "reasons": reasons,
    }


def recommend(mice, hand_cm, grip, hand, budget, shape_pref, weight_pref, top_n=5):
    """조건으로 거른 뒤 점수순으로 정렬해 상위 top_n 개를 돌려준다."""
    ideal = ideal_length(hand_cm, grip)

    candidates = []
    excluded = {"budget": 0, "lefty": 0}
    for m in mice:
        # 꼭 지켜야 하는 조건 1: 예산 (가격 미확인 모델은 예산을 지정하면 제외)
        if budget and (m["price"] is None or m["price"] > budget):
            excluded["budget"] += 1
            continue
        # 꼭 지켜야 하는 조건 2: 왼손잡이는 오른손용 비대칭 마우스를 쓸 수 없음
        if hand == "left" and m["shape"] == "비대칭":
            excluded["lefty"] += 1
            continue
        s = score_mouse(m, ideal, shape_pref, weight_pref)
        candidates.append({**m, "score": s})

    # 점수 높은 순 → 같으면 적정 길이에 더 가까운 순 → 그래도 같으면 싼 순
    candidates.sort(key=lambda c: (-c["score"]["total"], abs(c["score"]["diff"]), c["price"] or 10**9))
    return {
        "ideal": ideal,
        "range": (round(ideal - TOLERANCE_MM, 1), round(ideal + TOLERANCE_MM, 1)),
        "results": candidates[:top_n],
        "candidate_count": len(candidates),
        "excluded": excluded,
    }
