import os
from typing import Literal
import urllib.parse
import streamlit as st
from openai import OpenAI
from pydantic import BaseModel, Field

# 1. AI가 반환할 레시피 데이터 구조 정의
class RecipeOutput(BaseModel):
    dish_name: str = Field(description="먹음직스럽고 매력적인 요리 이름")
    one_line_intro: str = Field(description="이 요리의 맛과 매력을 한 줄로 소개")
    image_prompt: str = Field(
        description="완성된 요리의 모습을 먹음직스럽게 묘사한 짧은 영어 문장 (예: crispy Korean sweet potato and egg rice pancake topped with melted cheese and chopped green onions on a ceramic plate)"
    )
    cooking_time: str = Field(description="예상 조리 시간 (예: 약 15분)")
    difficulty: Literal["초보 가능", "보통", "조금 어려움"] = Field(description="요리 난이도")
    main_ingredients: list[str] = Field(description="필요한 주재료 및 계량 목록")
    seasonings: list[str] = Field(description="필요한 양념/소스 목록")
    steps: list[str] = Field(description="초보자도 따라 하기 쉬운 단계별 조리 순서 (4~6단계)")
    chef_tip: str = Field(description="선택한 맛을 제대로 살리는 셰프의 꿀팁 1가지")


# 무료 이미지 생성 URL 함수 (Pollinations AI)
def get_food_image_url(english_prompt: str) -> str:
    full_prompt = (
        f"delicious Korean home cooked food, {english_prompt}, "
        "rich vibrant colors, appetizing, warm lighting, realistic DSLR food photography, high quality"
    )
    encoded_prompt = urllib.parse.quote(full_prompt)
    return f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=600&height=600&nologo=true"


# 2. 페이지 기본 설정
st.set_page_config(
    page_title="냉장고 파먹기 AI 셰프",
    page_icon="🍳",
    layout="centered",
)

# 3. 상단 헤더 영역
st.title("🍳 냉장고 파먹기 AI 셰프")
st.markdown(
    "냉장고에 남아 있는 재료와 **오늘 당기는 맛**만 골라주세요.  \n"
    "지금 바로 만들 수 있는 딱 맞는 집밥 레시피를 추천해 드립니다."
)
st.divider()

# 4. 사이드바 (API 키 입력)
env_api_key = os.getenv("OPENAI_API_KEY", "")

with st.sidebar:
    st.header("⚙️ 설정")
    if env_api_key:
        api_key = env_api_key
        st.success("✅ API 키가 자동으로 연결되었습니다.")
    else:
        api_key = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
        st.caption("입력한 API 키는 저장되지 않으며, 현재 브라우저 세션에서만 사용됩니다.")
    st.divider()
    st.markdown("**💡 입력 팁**")
    st.markdown(
        "- 냉장고에 있는 재료를 쉼표(,)로 구분해 적어보세요.\n"
        "- 예: 계란, 대파, 스팸, 김치, 두부"
    )

# 5. 사용자 입력 폼
with st.form("recipe_input_form"):
    st.subheader("🥕 오늘의 재료와 당기는 맛")
    ingredients = st.text_input(
        "가지고 있는 재료",
        placeholder="예: 돼지고기 앞다리살, 양파, 김치, 두부",
    )

    col1, col2 = st.columns(2)
    with col1:
        taste_mood = st.selectbox(
            "오늘 당기는 맛",
            [
                "🌶️ 얼큰·매콤한 맛 (스트레스 풀릴 때)",
                "🍯 단짠단짠 밥도둑 (밑반찬·메인)",
                "🧈 고소·담백한 맛 (속 편하게)",
                "🍋 새콤달콤 입맛 돋우기 (무침·비빔)",
                "🎲 상관없음 (AI 셰프 추천)",
            ],
        )
    with col2:
        time_limit = st.selectbox(
            "조리 시간",
            ["15분 이내 초간단", "30분 이내", "시간 상관없음"],
        )

    submitted = st.form_submit_button("✨ 맞춤 레시피 추천받기", type="primary")

# 6. 레시피 생성 및 결과 출력
if submitted:
    if not api_key:
        st.warning("왼쪽 사이드바에 OpenAI API Key를 먼저 입력해 주세요.")
    elif not ingredients.strip():
        st.warning("가지고 있는 재료를 한 가지 이상 입력해 주세요.")
    else:
        with st.spinner("셰프가 냉장고 재료와 입맛에 딱 맞는 레시피를 짜고 있습니다..."):
            try:
                client = OpenAI(api_key=api_key)

                system_prompt = """
당신은 한국 가정식과 집밥 요리에 정통한 친절한 AI 셰프입니다.
사용자가 입력한 재료를 최대한 활용하고, 선택한 '오늘 당기는 맛'의 매력이 확실히 살아나도록 레시피를 제안하세요.
집에 흔히 있는 기본 양념(간장, 고추장, 고춧가루, 설탕, 올리고당, 식초, 다진 마늘, 참기름, 식용유, 소금, 후추 등)만으로 만들 수 있는 현실적인 집밥이어야 합니다.
조리 순서는 불 세기(중불, 약불 등)와 계량(큰술, 작은술 등)을 구체적으로 적어 누구나 쉽게 따라 할 수 있게 작성하세요.
"""

                user_prompt = (
                    f"보유 재료: {ingredients}\n"
                    f"오늘 당기는 맛: {taste_mood}\n"
                    f"희망 조리 시간: {time_limit}"
                )

                completion = client.beta.chat.completions.parse(
                    model="gpt-4.1-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format=RecipeOutput,
                    temperature=0.7,
                )

                recipe = completion.choices[0].message.parsed

                # 결과 화면 출력 (왼쪽: 요리 정보 / 오른쪽: 완성 예상 사진)
                st.divider()
                col_info, col_img = st.columns([1.2, 1])

                with col_info:
                    st.caption(f"선택한 맛: {taste_mood}")
                    st.subheader(f"🍽️ {recipe.dish_name}")
                    st.info(recipe.one_line_intro)

                    m1, m2 = st.columns(2)
                    m1.metric("⏱️ 예상 시간", recipe.cooking_time)
                    m2.metric("🔥 난이도", recipe.difficulty)

                with col_img:
                    img_url = get_food_image_url(recipe.image_prompt)
                    st.image(img_url, caption="📸 AI 완성 예상 사진", use_container_width=True)

                # 재료 및 양념
                st.markdown("#### 🛒 준비할 재료")
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**주재료**")
                    for item in recipe.main_ingredients:
                        st.markdown(f"- {item}")
                with c2:
                    st.markdown("**양념/소스**")
                    for sauce in recipe.seasonings:
                        st.markdown(f"- {sauce}")

                # 조리 순서
                st.markdown("#### 👩‍🍳 만드는 순서")
                for idx, step in enumerate(recipe.steps, start=1):
                    st.markdown(f"**{idx}.** {step}")

                # 셰프의 꿀팁
                st.success(f"💡 **셰프의 꿀팁:** {recipe.chef_tip}")

            except Exception as e:
                st.error(f"레시피 생성 중 오류가 발생했습니다: {e}")