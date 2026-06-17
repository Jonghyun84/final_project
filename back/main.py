"""
고객 맞춤 자동차 추천 API (FastAPI)
- Streamlit이 보낸 입력값(예산/용도/안전성/외관/서비스/연료 가중치)을 받아
- 내부 자동차 DB를 가중치 기반으로 점수화한 뒤
- 매칭 점수 + 추천 이유를 JSON 으로 반환한다.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List

app = FastAPI(title="고객 맞춤 자동차 추천 API", version="1.0")

# Streamlit(다른 출처)에서 호출하므로 CORS 허용
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# 1) 자동차 데이터베이스 (국내 시판 차량 기준, 가격 단위: 만원 / 점수: 0~100)
# ---------------------------------------------------------------------------
CARS = [
    {"name": "현대 캐스퍼",   "price": 1500, "body": "경차",     "fuel": "가솔린",   "safety": 75, "service": 90, "styles": ["귀여운", "도심형"],        "uses": ["출퇴근", "데일리"]},
    {"name": "기아 모닝",     "price": 1400, "body": "경차",     "fuel": "가솔린",   "safety": 72, "service": 90, "styles": ["귀여운", "도심형"],        "uses": ["출퇴근", "데일리"]},
    {"name": "쉐보레 트랙스", "price": 2100, "body": "소형SUV",  "fuel": "가솔린",   "safety": 80, "service": 72, "styles": ["스포티", "도심형"],        "uses": ["출퇴근", "데일리"]},
    {"name": "현대 아반떼",   "price": 2200, "body": "준중형세단","fuel": "가솔린",   "safety": 85, "service": 92, "styles": ["스포티", "무난"],          "uses": ["출퇴근", "데일리"]},
    {"name": "기아 셀토스",   "price": 2400, "body": "소형SUV",  "fuel": "가솔린",   "safety": 82, "service": 90, "styles": ["스포티", "세련"],          "uses": ["데일리", "레저"]},
    {"name": "르노 QM6",      "price": 2900, "body": "중형SUV",  "fuel": "LPG",      "safety": 80, "service": 75, "styles": ["무난", "듬직"],            "uses": ["패밀리", "데일리"]},
    {"name": "기아 K5",       "price": 2900, "body": "중형세단", "fuel": "하이브리드","safety": 88, "service": 92, "styles": ["스포티", "세련"],          "uses": ["비즈니스", "데일리"]},
    {"name": "현대 투싼",     "price": 3100, "body": "준중형SUV","fuel": "하이브리드","safety": 87, "service": 92, "styles": ["세련", "듬직"],            "uses": ["패밀리", "데일리"]},
    {"name": "현대 쏘나타",   "price": 3200, "body": "중형세단", "fuel": "하이브리드","safety": 88, "service": 92, "styles": ["세련", "무난"],            "uses": ["비즈니스", "데일리"]},
    {"name": "기아 쏘렌토",   "price": 3800, "body": "중형SUV",  "fuel": "하이브리드","safety": 90, "service": 92, "styles": ["듬직", "세련"],            "uses": ["패밀리", "레저"]},
    {"name": "현대 싼타페",   "price": 3900, "body": "중형SUV",  "fuel": "하이브리드","safety": 90, "service": 92, "styles": ["듬직", "세련"],            "uses": ["패밀리", "레저"]},
    {"name": "현대 아이오닉5","price": 5000, "body": "준중형SUV","fuel": "전기",     "safety": 92, "service": 90, "styles": ["세련", "도심형"],          "uses": ["패밀리", "데일리"]},
    {"name": "기아 EV6",      "price": 5200, "body": "준중형SUV","fuel": "전기",     "safety": 92, "service": 88, "styles": ["스포티", "세련"],          "uses": ["데일리", "레저"]},
    {"name": "테슬라 모델3",  "price": 5500, "body": "중형세단", "fuel": "전기",     "safety": 93, "service": 70, "styles": ["스포티", "세련"],          "uses": ["비즈니스", "데일리"]},
    {"name": "제네시스 G80",  "price": 6500, "body": "대형세단", "fuel": "가솔린",   "safety": 95, "service": 88, "styles": ["고급", "세련"],            "uses": ["비즈니스"]},
]

STYLE_OPTIONS = ["스포티", "세련", "듬직", "무난", "귀여운", "고급", "도심형"]
USE_OPTIONS = ["출퇴근", "패밀리", "레저", "비즈니스", "데일리"]
FUEL_OPTIONS = ["상관없음", "가솔린", "하이브리드", "전기", "LPG"]


# ---------------------------------------------------------------------------
# 2) 요청 / 응답 모델
# ---------------------------------------------------------------------------
class RecommendRequest(BaseModel):
    budget: int = Field(..., description="최대 예산(만원)")
    use_case: str = Field(..., description="주요 용도")
    safety_weight: int = Field(3, ge=1, le=5, description="안전성 중요도 1~5")
    exterior_weight: int = Field(3, ge=1, le=5, description="외관 중요도 1~5")
    exterior_style: str = Field("세련", description="선호 외관 스타일")
    service_weight: int = Field(3, ge=1, le=5, description="A/S·서비스망 중요도 1~5")
    fuel_pref: str = Field("상관없음", description="선호 연료")


class CarResult(BaseModel):
    name: str
    price: int
    body: str
    fuel: str
    match: int           # 0~100 매칭 점수
    over_budget: bool    # 예산 초과 여부
    reasons: List[str]   # 추천 이유


class RecommendResponse(BaseModel):
    count: int
    note: str
    results: List[CarResult]


# ---------------------------------------------------------------------------
# 3) 점수 계산 로직
# ---------------------------------------------------------------------------
USE_WEIGHT = 3   # 용도 적합도 고정 가중치
FUEL_WEIGHT = 2  # 연료 선호 고정 가중치


def score_car(car: dict, req: RecommendRequest):
    # 외관: 선호 스타일이 차량 태그에 있으면 만점, 아니면 부분 점수
    ex_score = 100 if req.exterior_style in car["styles"] else 55
    # 용도: 일치하면 만점, 아니면 부분 점수
    use_score = 100 if req.use_case in car["uses"] else 45
    # 연료: 상관없음이면 영향 없음, 지정 시 일치하면 만점 / 불일치면 낮음
    if req.fuel_pref == "상관없음":
        fuel_score = 100
    else:
        fuel_score = 100 if car["fuel"] == req.fuel_pref else 30

    numerator = (
        car["safety"] * req.safety_weight
        + ex_score * req.exterior_weight
        + car["service"] * req.service_weight
        + use_score * USE_WEIGHT
        + fuel_score * FUEL_WEIGHT
    )
    denom = (
        req.safety_weight
        + req.exterior_weight
        + req.service_weight
        + USE_WEIGHT
        + FUEL_WEIGHT
    ) * 100
    match = round(numerator / denom * 100)

    # 추천 이유 생성
    reasons = []
    if req.safety_weight >= 4 and car["safety"] >= 88:
        reasons.append(f"안전성을 중시하는 조건에 맞춰 안전 평가({car['safety']}점)가 우수합니다.")
    if req.exterior_style in car["styles"]:
        reasons.append(f"선호하신 '{req.exterior_style}' 스타일과 잘 어울리는 디자인입니다.")
    if req.use_case in car["uses"]:
        reasons.append(f"'{req.use_case}' 용도에 적합한 차종입니다.")
    if req.service_weight >= 4 and car["service"] >= 90:
        reasons.append("전국 A/S 서비스망과 정비 접근성이 뛰어납니다.")
    if req.fuel_pref != "상관없음" and car["fuel"] == req.fuel_pref:
        reasons.append(f"{car['fuel']} 모델로 선호 연료 조건을 충족합니다.")
    if car["price"] <= req.budget:
        reasons.append(f"예산 {req.budget}만원 이내에서 선택 가능합니다 (가격 {car['price']}만원).")
    if not reasons:
        reasons.append("입력 조건을 전반적으로 균형 있게 충족하는 모델입니다.")

    return match, reasons


# ---------------------------------------------------------------------------
# 4) 엔드포인트
# ---------------------------------------------------------------------------
@app.get("/")
def health():
    """헬스 체크 (Docker/EC2 동작 확인용)"""
    return {"status": "ok", "message": "Car Recommender API is running"}


@app.get("/options")
def options():
    """Streamlit 입력 위젯 구성을 위한 선택지 제공"""
    return {"styles": STYLE_OPTIONS, "uses": USE_OPTIONS, "fuels": FUEL_OPTIONS}


@app.post("/recommend", response_model=RecommendResponse)
def recommend(req: RecommendRequest):
    in_budget = [c for c in CARS if c["price"] <= req.budget]

    if in_budget:
        pool, note, over = in_budget, "예산 범위 내 추천 결과입니다.", False
    else:
        # 예산 내 차량이 없으면 가장 저렴한 차량들을 대안으로 제시
        pool = sorted(CARS, key=lambda c: c["price"])
        note = "입력하신 예산 내 차량이 없어, 예산에 가장 근접한 대안을 추천합니다."
        over = True

    scored = []
    for car in pool:
        match, reasons = score_car(car, req)
        scored.append(
            CarResult(
                name=car["name"],
                price=car["price"],
                body=car["body"],
                fuel=car["fuel"],
                match=match,
                over_budget=over or car["price"] > req.budget,
                reasons=reasons,
            )
        )

    scored.sort(key=lambda r: r.match, reverse=True)
    top = scored[:3]

    return RecommendResponse(count=len(top), note=note, results=top)
