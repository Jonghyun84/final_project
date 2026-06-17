# 🚗 고객 맞춤 자동차 추천 서비스

예산 · 안전성 · 외관 · A/S 서비스 · 연료 선호도를 입력하면,
가중치 기반 점수 계산으로 **나에게 맞는 자동차 TOP 3**를 추천하는 웹 서비스입니다.

- **Frontend**: Streamlit (사용자 입력 + 결과 출력)
- **Backend**: FastAPI (추천 로직 + JSON 반환)
- **인프라**: Docker / docker-compose / AWS EC2

> 동작 흐름: **사용자 입력 → Streamlit → FastAPI 호출 → 추천 결과 반환 → Streamlit 화면 표시**
> 추천 계산은 전부 FastAPI에서 수행하며, Streamlit은 결과만 표시합니다.

## 폴더 구조
```
car-recommender/
├── front/              # Streamlit
│   ├── app.py
│   ├── Dockerfile
│   └── requirements.txt
├── back/               # FastAPI
│   ├── main.py
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml
└── .gitignore
```

## 1. 로컬 실행 (Docker)
```bash
docker compose up --build
```
- Streamlit: http://localhost:8501
- FastAPI 문서: http://localhost:8000/docs

종료: `docker compose down`

## 2. 로컬 실행 (Docker 없이, 디버깅용)
터미널 2개를 띄웁니다.
```bash
# 터미널 1 - 백엔드
cd back
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 터미널 2 - 프론트엔드
cd front
pip install -r requirements.txt
streamlit run app.py
```

## 3. AWS EC2 배포
1. EC2 인스턴스(Learner Lab)에 접속
2. **보안 그룹 인바운드 규칙에 8501 포트(TCP) 추가** ← 필수! 안 하면 외부 접속 불가
3. Docker / docker-compose 설치
4. 프로젝트 클론 후 실행
   ```bash
   git clone <레포지토리 주소>
   cd car-recommender
   docker compose up -d --build
   docker ps        # 컨테이너 2개(backend, frontend) 동작 확인
   ```
5. 브라우저에서 접속: `http://<EC2 퍼블릭 IP>:8501`

## API 명세
| Method | Path | 설명 |
|--------|------|------|
| GET | `/` | 헬스 체크 |
| GET | `/options` | 입력 선택지(스타일/용도/연료) 반환 |
| POST | `/recommend` | 추천 결과(매칭 점수 + 이유) 반환 |

**POST /recommend 요청 예시**
```json
{
  "budget": 3500,
  "use_case": "패밀리",
  "safety_weight": 5,
  "exterior_weight": 3,
  "exterior_style": "듬직",
  "service_weight": 4,
  "fuel_pref": "하이브리드"
}
```
