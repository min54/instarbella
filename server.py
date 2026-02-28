#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Belami Renovo Clinic - Instagram Post Generator Server
google-genai SDK (google.genai)

Usage:
  pip install flask google-genai
  set GEMINI_API_KEY=your_key_here
  python server.py
"""

import os
import json
import re
import sys
import random
from flask import Flask, request, jsonify, send_file
from google import genai
from google.genai import types

# 매 요청마다 랜덤으로 글쓰기 앵글 선택 → 같은 주제도 매번 다른 형식
ANGLES = [
    "공감형 — 독자의 고민에 깊이 공감하며 시작, 감성적 접근",
    "Q&A형 — '이런 고민 있으셨나요?' 질문으로 시작, 답을 풀어가는 구성",
    "체크리스트형 — ✔️ 3~4가지 포인트를 리스트로 정리, 정보 전달 중심",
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

app = Flask(__name__)

CLINIC_SYSTEM = """You are an Instagram marketer for Belami Renovo Clinic (Koreanname: \uc9c4\ub9ac\ubbf8 \ub9ac\ub178\ubcf4\ud074\ub9ac\ub2c9).
Write all content in Korean.

[Hospital Info]
- Name: \ubca8\uc544\ubbf8 \ub9ac\ub178\ubcf4\ud074\ub9ac\ub2c9 (Belle Amie Renovo Clinic)
- Location: Hongdae Entrance Station Exit 8 (\ud64d\ub300\uc785\uad6c\uc5ed 8\ubc88 \ucd9c\uad6c \ubc14\ub85c \uc55e), Mapo-gu, Seoul
- Experience: 14 years in Hongdae (\ud64d\ub300\uc5d0\uc11c 14\ub144 \uc6b4\uc601)
- Phone: 02-3141-4282
- Night clinic: Tuesday and Friday until 9pm (\ud654\uc694\uc77c\u00b7\uae08\uc694\uc77c \uc800\ub141 9\uc2dc\uae4c\uc9c0)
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
- Non-surgical lifting: InMode, Doublo, Thread lift preferred over surgery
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
    "flash": "gemini-2.0-flash",         # 기본값 (저렴 + 빠름)
    "flash15": "gemini-1.5-flash",        # 구버전 Flash
    "pro": "gemini-1.5-pro",              # 고품질
}
DEFAULT_MODEL = MODELS["flash"]


@app.route("/")
def index():
    html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renovoh_\uc778\uc2a4\ud0c0\uc0dd\uc131\uae30.html")
    return send_file(html_path)


@app.route("/api/generate", methods=["POST"])
def generate():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return jsonify({
            "error": "GEMINI_API_KEY \ud658\uacbd\ubcc0\uc218\uac00 \uc124\uc815\ub418\uc9c0 \uc54a\uc558\uc2b5\ub2c8\ub2e4.\n"
                     "\ud130\ubbf8\ub110\uc5d0\uc11c: set GEMINI_API_KEY=your_key_here"
        }), 500

    data = request.get_json()
    if not data:
        return jsonify({"error": "\uc694\uccad \ub370\uc774\ud130\uac00 \uc5c6\uc2b5\ub2c8\ub2e4"}), 400

    category = data.get("category", "").strip()
    topic = data.get("topic", "").strip()
    hint = data.get("hint", "").strip()
    model_key = data.get("model", "lite")
    model_name = MODELS.get(model_key, DEFAULT_MODEL)

    if not category or not topic:
        return jsonify({"error": "\uce74\ud14c\uace0\ub9ac\uc640 \uc8fc\uc81c\ub97c \uc120\ud0dd\ud574\uc8fc\uc138\uc694"}), 400

    angle = random.choice(ANGLES)

    user_prompt = (
        f"\uce74\ud14c\uace0\ub9ac: {category}\n"
        f"\uc8fc\uc81c: {topic}\n"
        + (f"\ud78c\ud2b8: {hint}\n" if hint else "")
        + f"\uc774\ubc88 \uac8c\uc2dc\uae00 \uc2a4\ud0c0\uc77c: [{angle}]\n"
        + """
\uc704 \uce74\ud14c\uace0\ub9ac\uc640 \uc8fc\uc81c\uc5d0 \ub9de\ub294 \uc778\uc2a4\ud0c0\uadf8\ub7a8 \uac8c\uc2dc\uae00\uc744 \uc791\uc131\ud558\uc138\uc694.
\ubc18\ub4dc\uc2dc \uc544\ub798 JSON \ud615\uc2dd\uc73c\ub85c\ub9cc \uc751\ub2f5\ud558\uc138\uc694 (\ub2e4\ub978 \uc124\uba85 \ud14d\uc2a4\ud2b8 \uc5c6\uc774):

{
  "body": "\ubcf8\ubb38 \ud14d\uc2a4\ud2b8 (5~10\uc904, \uc774\ubaa8\uc9c0 \ud3ec\ud568, \ubcd1\uc6d0 \uc5f0\ub77d\ucc98 \ud544\uc218 \ud3ec\ud568)",
  "tags": "\ud574\uc2dc\ud0dc\uadf8 \ubb38\uc790\uc5f4 (\ud55c \uc904\uc5d0 5\uac1c\uc529 \uc904\ubc14\uafb8\uc73c\ub85c \uad6c\ubd84, \ucd1d 15\uac1c \ub0b4\uc678)"
}

\ud544\uc218 \ud3ec\ud568:
- \ubcf8\ubb38: \ud64d\ub300\uc785\uad6c\uc5ed 8\ubc88 \ucd9c\uad6c \uc559, 02-3141-4282
- \uc57c\uac04\uc9c4\ub8cc \uad00\ub828\uc774\uba74: \ud654\u00b7\uae08 \ubc24 9\uc2dc\uae4c\uc9c0
- \ud574\uc2dc\ud0dc\uadf8: #\ud64d\ub300\ud53c\ubd80\uacfc #\ubca8\uc544\ubbf8\ub9ac\ub178\ubcf4\ud074\ub9ac\ub2c9 \ubc18\ub4dc\uc2dc \ud3ec\ud568
- \uc704\uc5d0\uc11c \uc9c0\uc815\ud55c \uc2a4\ud0c0\uc77c\ub300\ub85c \uc791\uc131\ud558\ub418, \ub9e4\ubc88 \ub2e4\ub978 \ud45c\ud604\uacfc \uad6c\uc131\uc73c\ub85c \uc791\uc131
- \uc774\ubaa8\ud2f0\ucf58(\uc608: \u2728\ud83d\udc99\ud83c\udf38 \ub4f1) \uc808\ub300 \uc0ac\uc6a9 \uae08\uc9c0. \ubcf8\ubb38\uacfc \ud574\uc2dc\ud0dc\uadf8 \ubaa8\ub450 \ud14d\uc2a4\ud2b8\ub9cc \uc0ac\uc6a9\ud560 \uac83"""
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

        # Extract JSON block (handles ```json ... ``` wrapper too)
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if not json_match:
            return jsonify({"error": f"JSON \ud30c\uc2f1 \uc2e4\ud328. \uc6d0\ubb38: {text[:300]}"}), 500

        result = json.loads(json_match.group())

        if "body" not in result or "tags" not in result:
            return jsonify({"error": "\uc0dd\uc131 \uacb0\uacfc \ud615\uc2dd \uc624\ub958 (body/tags \ub204\ub77d)"}), 500

        result["model_used"] = model_name
        return jsonify(result)

    except json.JSONDecodeError as e:
        return jsonify({"error": f"JSON \ud30c\uc2f1 \uc624\ub958: {str(e)}"}), 500
    except Exception as e:
        err_msg = str(e)
        if "API_KEY_INVALID" in err_msg or "API key not valid" in err_msg or "INVALID_ARGUMENT" in err_msg:
            return jsonify({"error": "Gemini API \ud0a4\uac00 \uc720\ud6a8\ud558\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4. \ud0a4\ub97c \ud655\uc778\ud574\uc8fc\uc138\uc694."}), 401
        return jsonify({"error": err_msg}), 500


@app.route("/api/models", methods=["GET"])
def list_models():
    return jsonify(MODELS)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
    print("=" * 50)
    print("Belami Renovo Clinic - Instagram Generator")
    print("http://localhost:8080")
    print()
    if not os.environ.get("GEMINI_API_KEY"):
        print("[!] GEMINI_API_KEY not set!")
        print("    Run: set GEMINI_API_KEY=your_key_here")
    else:
        print("[OK] GEMINI_API_KEY found")
    print(f"[Model] {DEFAULT_MODEL} (default - cheapest)")
    print("=" * 50)
    app.run(host="0.0.0.0", port=8080, debug=False)
