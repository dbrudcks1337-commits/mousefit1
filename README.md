# MouseFit (마우스핏) - 내 손에 맞는 게이밍 마우스 찾기

> 보고서는 작성 중이에요. 실행 방법만 먼저 적어 둡니다.

## 실행 방법
```bash
pip install -r requirements.txt
python app.py
# 브라우저에서 http://127.0.0.1:5000
```

## 폴더 구조
```
mousefit/
├── app.py            # Flask 라우트(화면 연결)
├── recommender.py    # 손 길이·그립 → 적정 길이 계산, 추천 점수
├── database.py       # SQLite: 마우스 테이블, 진단 기록 테이블
├── data/mice.csv     # 마우스 30종 데이터 (수정하면 재실행 시 반영)
├── templates/        # 화면(HTML, Jinja2)
└── static/           # CSS, Chart.js
```
