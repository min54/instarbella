import json
import os
import re
import random
from google import genai
from google.genai import types

ANGLES = [
    "공감형 — 독자의 고민에 깊이 공감하며 시작, 감성적 접근",
    "Q&A형 — '이런 고민 있으셨나요?' 질문으로 시작, 답을 풀어가는 구성",
    "체크리스트형 — 3~4가지 포인트를 리스트로 정리, 정보 전달 중심",
    "Before/After형 — 시술 전 고민 → 시술 후 변화 스토리텔링",
    "숫자 훅형 — 숫자(14년, 10분, 1년 등)로 시작해 신뢰감·임팩트 전달",
    "트렌드 연결형 — 2025-2026 뷰티 트렌드와 연결지어 '지금 왜 이 시술인가' 설명",
    "계절·시즌형 — 현재 계절/시기와 연결 (봄 자외선, 겨울 건조함 등)",
    "의외의 사실형 — '사실 이런 분들께 특히 효과적이에요'로 시작, 의외성 강조",
    "한 줄 훅형 — 임팩트 있는 짧은 한 문장으로 시작, 호기심 유발",
    "미니 스토리형 — 짧은 가상 고객 스토리('30대 직장인 A씨는...')로 시작",
    "원장님 시점형 — '원장으로서 솔직하게 말씀드려요' 진정성 있는 톤",
    "비교형 — '시술 A vs 시술 B' 또는 '혼자 관리 vs 클리닉 관리' 비교",
]

CLINIC_SYSTEM = """You are an Instagram marketer for Belami Renovo Clinic (Korean name: 벨아미 리노보클리닉).
Write all content in Korean.

[Hospital Info]
- Name: 벨아미 리노보클리닉 (Belle Amie Renovo Clinic)
- Location: 홍대입구역 8번 출구 바로 앞, Mapo-gu, Seoul
- Experience: 홍대에서 14년 운영
- Phone: 02-3141-4282
- Night clinic: 화요일·금요일 저녁 9시까지
- Saturday: 10am to 3pm, Sunday closed

[Treatments]
Skin Booster:
- Rejuran Healer (PDRN salmon DNA): skin regeneration, elasticity, moisture
- Rejuran Eye Healer: under-eye wrinkles, dark circles, eye-area skin renewal
- Juvelook (PDRN+HA): collagen stimulation, skin elasticity and hydration

Lifting / Tightening:
- Ulthera (HIFU): deep SMAS layer ultrasound, strongest lifting effect
- InMode Lifting: FDA approved, fat cell targeting, double chin / face lift, lasts 1-1.5 years
- Exilis Lifting: RF+ultrasound combo, skin tightening and elasticity
- Coregi Lifting: RF-based lifting, natural results
- Thread Lifting (PDO): immediate lift, collagen regeneration, up to 2 years

Pigmentation / Whitening:
- Mole removal: laser, quick procedure, clean results
- Age spots / Seborrheic keratosis: laser treatment, skin tone improvement

Botox / Filler / Injections:
- Restylane Filler (basic/kiss/aegyo): nasolabial folds, lips, under-eye aegyo volume
- Belotero Filler: tear trough, fine lines, natural result
- Full face filler: overall face volume and contour balance
- Jaw / Wrinkle / Temple / Salivary gland Botox: slim face, natural expression
- Hyperhidrosis / Body Botox: armpit, hands, feet excessive sweating
- Skin Botox (Dermotoxin): intradermal micro-injection, pore reduction, skin texture
- Tightening injection / Super egg injection: elasticity, brightness, hydration glow
- Babycol injection: skin elasticity and moisture improvement

Skin Care:
- LaraFill / Aquapeel / New Aladdin Peel: deep cleansing, exfoliation, pore care
- Acne scaling & extraction: professional acne treatment, skin purification
- Markview skin diagnosis: AI skin analysis, customized care plan
- Anti-aging injection: anti-aging compounds, skin vitality and brightness

[2025-2026 Beauty Trends]
- Slow-aging: preventive skincare rising among 20-30s
- Non-surgical lifting: InMode, Ulthera, Thread lift preferred over surgery
- Natural results: subtle, natural-looking procedures trending
- Wellness: demand for evening/weekend clinic hours growing
- MZ generation entering clinics: starting skincare in their 20s

[Writing Style]
- Friendly, sincere Korean (not salesy or exaggerated)
- DO NOT use any emojis or emoticons at all. Zero emojis in body and tags.
- Include practical info (night clinic hours, location, phone)
- Fresh angle each time, different from previous posts
"""

MODELS = {
    "flash": "gemini-2.0-flash",
    "flash15": "gemini-1.5-flash",
    "pro": "gemini-1.5-pro",
}

def handler(event, context):
    if event.get("httpMethod") != "POST":
        return {"statusCode": 405, "body": "Method not allowed"}

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "GEMINI_API_KEY 환경변수가 설정되지 않았습니다. Netlify 대시보드에서 설정해주세요."})
        }

    try:
        data = json.loads(event.get("body") or "{}")
    except Exception:
        return {"statusCode": 400, "body": json.dumps({"error": "Invalid JSON"})}

    category = data.get("category", "").strip()
    topic    = data.get("topic", "").strip()
    hint     = data.get("hint", "").strip()
    model_key = data.get("model", "flash")
    model_name = MODELS.get(model_key, "gemini-2.0-flash")

    if not category or not topic:
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "카테고리와 주제를 선택해주세요"})
        }

    angle = random.choice(ANGLES)

    user_prompt = (
        f"카테고리: {category}\n"
        f"주제: {topic}\n"
        + (f"힌트: {hint}\n" if hint else "")
        + f"이번 게시글 스타일: [{angle}]\n"
        + """
위 카테고리와 주제에 맞는 인스타그램 게시글을 작성하세요.
반드시 아래 JSON 형식으로만 응답하세요 (다른 설명 텍스트 없이):

{
  "body": "본문 텍스트 (5~10줄, 이모지 없음, 병원 연락처 필수 포함)",
  "tags": "해시태그 문자열 (한 줄에 5개씩 줄바꿈으로 구분, 총 15개 내외)"
}

필수 포함:
- 본문: 홍대입구역 8번 출구 앞, 02-3141-4282
- 야간진료 관련이면: 화·금 밤 9시까지
- 해시태그: #홍대피부과 #벨아미리노보클리닉 반드시 포함
- 위에서 지정한 스타일대로 작성하되, 매번 다른 표현과 구성으로 작성
- 이모티콘(예: 이모지 등) 절대 사용 금지. 본문과 해시태그 모두 텍스트만 사용"""
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=CLINIC_SYSTEM,
                temperature=0.9,
                max_output_tokens=1024,
            ),
        )
        text = response.text.strip()

        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if not json_match:
            return {
                "statusCode": 500,
                "headers": {"Content-Type": "application/json"},
                "body": json.dumps({"error": f"JSON 파싱 실패. 원문: {text[:300]}"})
            }

        result = json.loads(json_match.group())

        if "body" not in result or "tags" not in result:
            return {
                "statusCode": 500,
                "headers": {"Content-Type": "application/json"},
                "body": json.dumps({"error": "생성 결과 형식 오류 (body/tags 누락)"})
            }

        result["model_used"] = model_name
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps(result, ensure_ascii=False)
        }

    except json.JSONDecodeError as e:
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": f"JSON 파싱 오류: {str(e)}"})
        }
    except Exception as e:
        err_msg = str(e)
        if "API_KEY_INVALID" in err_msg or "API key not valid" in err_msg:
            return {
                "statusCode": 401,
                "headers": {"Content-Type": "application/json"},
                "body": json.dumps({"error": "Gemini API 키가 유효하지 않습니다."})
            }
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": err_msg})
        }
