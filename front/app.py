"""
고객 맞춤 자동차 추천 - Streamlit 프론트엔드
- 사용자 입력을 받아 FastAPI(/recommend)에 요청을 보내고
- 반환된 추천 결과를 화면에 표시한다.
- 추천 계산은 절대 이 파일에서 하지 않고, 반드시 FastAPI 결과를 사용한다.
"""

import os
import requests
import streamlit as st

# Docker/EC2 환경에서는 환경변수 API_URL 로 백엔드 주소를 주입한다.
# 로컬 단독 실행 시 기본값(localhost) 사용.
API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="고객 맞춤 자동차 추천", page_icon="🚗", layout="centered")

st.title("🚗 고객 맞춤 자동차 추천 서비스")
st.caption("예산 · 안전성 · 외관 · A/S 서비스 등을 종합해 나에게 맞는 차를 추천해 드려요.")

# --- 백엔드에서 선택지 불러오기 (실패 시 기본값 사용) ---
default_styles = ["스포티", "세련", "듬직", "무난", "귀여운", "고급", "도심형"]
default_uses = ["출퇴근", "패밀리", "레저", "비즈니스", "데일리"]
default_fuels = ["상관없음", "가솔린", "하이브리드", "전기", "LPG"]
try:
    opt = requests.get(f"{API_URL}/options", timeout=5).json()
    styles = opt.get("styles", default_styles)
    uses = opt.get("uses", default_uses)
    fuels = opt.get("fuels", default_fuels)
except Exception:
    styles, uses, fuels = default_styles, default_uses, default_fuels

st.subheader("1. 조건을 입력하세요")

col1, col2 = st.columns(2)
with col1:
    budget = st.slider("최대 예산 (만원)", min_value=1400, max_value=7000, value=3000, step=100)
    use_case = st.selectbox("주요 용도", uses, index=default_uses.index("데일리"))
    fuel_pref = st.selectbox("선호 연료", fuels)
with col2:
    exterior_style = st.selectbox("선호 외관 스타일", styles, index=styles.index("세련") if "세련" in styles else 0)

st.markdown("**중요도 설정** (1: 별로 안 중요 ~ 5: 매우 중요)")
c1, c2, c3 = st.columns(3)
with c1:
    safety_weight = st.slider("🛡️ 안전성", 1, 5, 4)
with c2:
    exterior_weight = st.slider("✨ 외관", 1, 5, 3)
with c3:
    service_weight = st.slider("🔧 A/S 서비스", 1, 5, 3)

st.subheader("2. 추천 받기")

if st.button("🔍 나에게 맞는 자동차 추천받기", type="primary", use_container_width=True):
    payload = {
        "budget": budget,
        "use_case": use_case,
        "safety_weight": safety_weight,
        "exterior_weight": exterior_weight,
        "exterior_style": exterior_style,
        "service_weight": service_weight,
        "fuel_pref": fuel_pref,
    }
    try:
        with st.spinner("FastAPI 서버에서 추천 결과를 계산하는 중..."):
            res = requests.post(f"{API_URL}/recommend", json=payload, timeout=10)
            res.raise_for_status()
            data = res.json()

        st.success(data.get("note", "추천 결과입니다."))

        results = data.get("results", [])
        if not results:
            st.warning("추천 결과가 없습니다. 조건을 조정해 보세요.")
        for i, car in enumerate(results, start=1):
            with st.container(border=True):
                top, side = st.columns([3, 1])
                with top:
                    badge = " ⚠️예산초과" if car["over_budget"] else ""
                    st.markdown(f"### {i}. {car['name']}{badge}")
                    st.write(f"💰 {car['price']:,}만원 · 🚙 {car['body']} · ⛽ {car['fuel']}")
                with side:
                    st.metric("매칭 점수", f"{car['match']}점")
                st.write("**추천 이유**")
                for r in car["reasons"]:
                    st.write(f"- {r}")
    except requests.exceptions.RequestException as e:
        st.error(f"FastAPI 서버 연결에 실패했습니다: {e}")
        st.info(f"현재 API 주소: {API_URL}")

st.divider()
st.caption(f"Backend API: {API_URL}  |  입력 → Streamlit → FastAPI → 추천 결과 반환 구조")
