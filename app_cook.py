import os
import urllib.parse
import streamlit as st
from openai import OpenAI
from pydantic import BaseModel, Field

# 다국어 UI 텍스트 사전
TRANSLATIONS = {
    "한국어": {
        "page_title": "냉장고 파먹기 AI 셰프",
        "subtitle": "냉장고에 남아 있는 재료와 **오늘 당기는 맛**만 골라주세요.  \n지금 바로 만들 수 있는 딱 맞는 집밥 레시피를 추천해 드립니다.",
        "settings": "⚙️ 설정",
        "lang_label": "언어 선택 (Language)",
        "api_connected": "✅ API 키가 자동으로 연결되었습니다.",
        "api_caption": "입력한 API 키는 저장되지 않으며, 현재 브라우저 세션에서만 사용됩니다.",
        "tip_title": "**💡 입력 팁**",
        "tip_body": "- 냉장고에 있는 재료를 쉼표(,)로 구분해 적어보세요.\n- 예: 계란, 대파, 스팸, 김치, 두부",
        "form_title": "🥕 오늘의 재료와 당기는 맛",
        "ingredients_label": "가지고 있는 재료",
        "ingredients_placeholder": "예: 돼지고기 앞다리살, 양파, 김치, 두부",
        "taste_label": "오늘 당기는 맛",
        "tastes": [
            "🌶️ 얼큰·매콤한 맛 (스트레스 풀릴 때)",
            "🍯 단짠단짠 밥도둑 (밑반찬·메인)",
            "🧈 고소·담백한 맛 (속 편하게)",
            "🍋 새콤달콤 입맛 돋우기 (무침·비빔)",
            "🎲 상관없음 (AI 셰프 추천)",
        ],
        "time_label": "조리 시간",
        "times": ["15분 이내 초간단", "30분 이내", "시간 상관없음"],
        "submit_btn": "✨ 맞춤 레시피 추천받기",
    },
    "English": {
        "page_title": "Fridge Raid AI Chef",
        "subtitle": "Just pick the ingredients left in your fridge and **the flavor you crave today**.  \nWe'll recommend a fitting home-cooked recipe you can make right now.",
        "settings": "⚙️ Settings",
        "lang_label": "Language",
        "api_connected": "✅ API key connected automatically.",
        "api_caption": "Your API key is not saved and is only used in this browser session.",
        "tip_title": "**💡 Input Tips**",
        "tip_body": "- Separate ingredients with commas (,).\n- Ex: eggs, green onion, spam, kimchi, tofu",
        "form_title": "🥕 Today's Ingredients & Craving",
        "ingredients_label": "Available Ingredients",
        "ingredients_placeholder": "Ex: pork, onion, kimchi, tofu",
        "taste_label": "Flavor You Crave",
        "tastes": [
            "🌶️ Spicy & Hot (Stress relief)",
            "🍯 Sweet & Savory (Side or Main)",
            "🧈 Nutty & Mild (Comfort food)",
            "🍋 Sweet & Tangy (Refreshing)",
            "🎲 Anything (AI Chef's pick)",
        ],
        "time_label": "Cooking Time",
        "times": ["Under 15 mins (Quick)", "Under 30 mins", "Any time"],
        "submit_btn": "✨ Get Recipe Recommendation",
    },
    "日本語": {
        "page_title": "冷蔵庫お掃除 AIシェフ",
        "subtitle": "冷蔵庫に残っている食材と**今日の気分**を選ぶだけ。  \n今すぐ作れるぴったりの家庭料理レシピを提案します。",
        "settings": "⚙️ 設定",
        "lang_label": "言語選択 (Language)",
        "api_connected": "✅ APIキーが自動接続されました。",
        "api_caption": "入力したAPIキーは保存されず、現在のブラウザセッションでのみ使用されます。",
        "tip_title": "**💡 入力のヒント**",
        "tip_body": "- 冷蔵庫にある食材をカンマ(,)で区切って入力してください。\n- 例：卵、長ねぎ、スパム、キムチ、豆腐",
        "form_title": "🥕 今日の食材と気分",
        "ingredients_label": "持っている食材",
        "ingredients_placeholder": "例：豚肉、玉ねぎ、キムチ、豆腐",
        "taste_label": "今日の気分・味",
        "tastes": [
            "🌶️ ピリ辛・激辛（ストレス解消）",
            "🍯 甘辛（ごはんが進むおかず）",
            "🧈 香ばしい・あっさり（胃に優しい）",
            "🍋 甘酸っぱい（さっぱり）",
            "🎲 おまかせ（AIシェフおすすめ）",
        ],
        "time_label": "調理時間",
        "times": ["15分以内（超簡単）", "30分以内", "時間問わず"],
        "submit_btn": "✨ おすすめレシピを見る",
    },
    "中文": {
        "page_title": "清冰箱 AI 大厨",
        "subtitle": "只需选择冰箱里剩余的食材和**今天想吃的口味**。  \n立即为您推荐现在就能做的家常食谱。",
        "settings": "⚙️ 设置",
        "lang_label": "选择语言 (Language)",
        "api_connected": "✅ 已自动连接 API 密钥。",
        "api_caption": "输入的 API 密钥不会被保存，仅在当前浏览器会话中使用。",
        "tip_title": "**💡 输入提示**",
        "tip_body": "- 请用逗号(,)分隔冰箱里的食材。\n- 例：鸡蛋、大葱、午餐肉、泡菜、豆腐",
        "form_title": "🥕 今日食材与口味",
        "ingredients_label": "现有食材",
        "ingredients_placeholder": "例：猪肉、洋葱、泡菜、豆腐",
        "taste_label": "今天想吃的口味",
        "tastes": [
            "🌶️ 香辣过瘾（解压）",
            "🍯 咸甜下饭（配菜·主菜）",
            "🧈 香浓清淡（暖胃）",
            "🍋 酸甜开胃（凉拌·拌饭）",
            "🎲 随便（AI 大厨推荐）",
        ],
        "time_label": "烹饪时间",
        "times": ["15分钟以内（超简单）", "30分钟以内", "不限时间"],
        "submit_btn": "✨ 获取专属食谱",
    },
}

# 1. AI가 반환할 레시피 데이터 구조 정의 (다국어 지원)
class RecipeOutput(BaseModel):
    dish_name: str = Field(description="먹음직스럽고 매력적인 요리 이름 (선택된 언어로 작성)")
    one_line_intro: str = Field(description="이 요리의 맛과 매력을 한 줄로 소개 (선택된 언어로 작성)")
    image_prompt: str = Field(
        description="완성된 요리의 모습을 먹음직스럽게 묘사한 짧은 영어 문장 (항상 영어로 작성)"
    )
    cooking_time: str = Field(description="예상 조리 시간 (선택된 언어로 작성, 예: 약 15분 / About 15 mins)")
    difficulty: str = Field(description="요리 난이도 (선택된 언어로 작성, 예: 초보 가능 / Easy)")
    main_ingredients: list[str] = Field(description="필요한 주재료 및 계량 목록 (선택된 언어로 작성)")
    seasonings: list[str] = Field(description="필요한 양념/소스 목록 (선택된 언어로 작성)")
    steps: list[str] = Field(description="초보자도 따라 하기 쉬운 단계별 조리 순서 4~6단계 (선택된 언어로 작성)")
    chef_tip: str = Field(description="선택한 맛을 제대로 살리는 셰프의 꿀팁 1가지 (선택된 언어로 작성)")


# 무료 이미지 생성 URL 함수 (Pollinations AI)
def get_food_image_url(english_prompt: str) -> str:
    full_prompt = (
        f"delicious Korean home cooked food, {english_prompt}, "
        "appetizing, warm lighting, food photography, high quality"
    )
    encoded_prompt = urllib.parse.quote(full_prompt)
    return f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=600&height=600&nologo=true"


# 2. 페이지 기본 설정
st.set_page_config(
    page_title="냉장고 파먹기 AI 셰프",
    page_icon="🍳",
    layout="centered",
)

# 3. 사이드바 (언어 선택 및 API 키 입력)
env_api_key = os.getenv("OPENAI_API_KEY", "")

with st.sidebar:
    st.header("⚙️ 설정 / Settings")
    selected_lang = st.selectbox(
        "언어 선택 / Language",
        ["한국어", "English", "日本語", "中文"],
    )
    t = TRANSLATIONS[selected_lang]

    if env_api_key:
        api_key = env_api_key
        st.success(t["api_connected"])
    else:
        api_key = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
        st.caption(t["api_caption"])
    st.divider()
    st.markdown(t["tip_title"])
    st.markdown(t["tip_body"])

# 4. 상단 헤더 영역
st.title(f"🍳 {t['page_title']}")
st.markdown(t["subtitle"])
st.divider()

if "voice_ingredients" not in st.session_state:
    st.session_state.voice_ingredients = ""

# 음성으로 입력한 재료를 기억할 공간
if "voice_ingredients" not in st.session_state:
    st.session_state.voice_ingredients = ""

# 4-1. 말로 재료 입력하기 (STT)
audio_value = st.audio_input("🎤 말로 재료 입력하기 (선택)")
if audio_value and api_key:
    with st.spinner("음성을 글자로 바꾸는 중..."):
        try:
            client = OpenAI(api_key=api_key)
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=("voice.wav", audio_value.getvalue()),
            )
            st.session_state.voice_ingredients = transcript.text
            st.success(f"인식된 재료: {transcript.text}")
        except Exception as e:
            st.error(f"음성 인식 오류: {e}")

# 5. 사용자 입력 폼
with st.form("recipe_input_form"):
    st.subheader(t["form_title"])
    ingredients = st.text_input(
        t["ingredients_label"],
        key="ingredients_input",
        placeholder=t["ingredients_placeholder"],
    )
    ingredients = st.text_input(
        t["ingredients_label"],          # ← 195번 줄 (그대로 두기)
        key="ingredients_input",         # ← value=st.session_state.voice_ingredients 대신 이렇게 되어 있으면 OK
        placeholder=t["ingredients_placeholder"],
    )

    col1, col2 = st.columns(2)
    with col1:
        taste_mood = st.selectbox(t["taste_label"], t["tastes"])
    with col2:
        time_limit = st.selectbox(t["time_label"], t["times"])

    submitted = st.form_submit_button(t["submit_btn"], type="primary")
# 6. 레시피 생성 및 결과 출력
RESULT_TEXTS = {
    "한국어": {
        "warn_api": "왼쪽 사이드바에 OpenAI API Key를 먼저 입력해 주세요.",
        "warn_ing": "가지고 있는 재료를 한 가지 이상 입력해 주세요.",
        "spinner": "셰프가 냉장고 재료와 입맛에 딱 맞는 레시피를 짜고 있습니다...",
        "chosen_taste": "선택한 맛",
        "time_metric": "⏱️ 예상 시간",
        "diff_metric": "🔥 난이도",
        "img_caption": "📸 AI 완성 예상 사진",
        "ing_header": "#### 🛒 준비할 재료",
        "main_ing": "**주재료**",
        "seasonings": "**양념/소스**",
        "steps_header": "#### 👩‍🍳 만드는 순서",
        "chef_tip": "셰프의 꿀팁",
        "error_prefix": "레시피 생성 중 오류가 발생했습니다",
    },
    "English": {
        "warn_api": "Please enter your OpenAI API Key in the left sidebar first.",
        "warn_ing": "Please enter at least one ingredient you have.",
        "spinner": "The AI chef is creating a recipe tailored to your fridge and taste...",
        "chosen_taste": "Selected Flavor",
        "time_metric": "⏱️ Est. Time",
        "diff_metric": "🔥 Difficulty",
        "img_caption": "📸 AI Generated Food Photo",
        "ing_header": "#### 🛒 Ingredients",
        "main_ing": "**Main Ingredients**",
        "seasonings": "**Seasonings / Sauce**",
        "steps_header": "#### 👩‍🍳 Instructions",
        "chef_tip": "Chef's Tip",
        "error_prefix": "An error occurred while generating the recipe",
    },
    "日本語": {
        "warn_api": "先に左側のサイドバーでOpenAI API Keyを入力してください。",
        "warn_ing": "持っている食材を1つ以上入力してください。",
        "spinner": "シェフが冷蔵庫の食材と好みに合ったレシピを作成しています...",
        "chosen_taste": "選んだ味",
        "time_metric": "⏱️ 予想時間",
        "diff_metric": "🔥 難易度",
        "img_caption": "📸 AI 完成予想写真",
        "ing_header": "#### 🛒 用意する食材",
        "main_ing": "**主な食材**",
        "seasonings": "**調味料・ソース**",
        "steps_header": "#### 👩‍🍳 作り方",
        "chef_tip": "シェフのコツ",
        "error_prefix": "レシピ作成中にエラーが発生しました",
    },
    "中文": {
        "warn_api": "请先在左侧边栏输入 OpenAI API Key。",
        "warn_ing": "请至少输入一种现有食材。",
        "spinner": "AI 大厨正在根据您的食材和口味生成食谱...",
        "chosen_taste": "所选口味",
        "time_metric": "⏱️ 预计时间",
        "diff_metric": "🔥 难度",
        "img_caption": "📸 AI 成品效果图",
        "ing_header": "#### 🛒 准备食材",
        "main_ing": "**主料**",
        "seasonings": "**调味料 / 酱汁**",
        "steps_header": "#### 👩‍🍳 制作步骤",
        "chef_tip": "大厨小贴士",
        "error_prefix": "生成食谱时发生错误",
    },
}

rt = RESULT_TEXTS[selected_lang]

if submitted:
    if not api_key:
        st.warning(rt["warn_api"])
    elif not ingredients.strip():
        st.warning(rt["warn_ing"])
    else:
        with st.spinner(rt["spinner"]):
            try:
                client = OpenAI(api_key=api_key)

                system_prompt = f"""
당신은 한국 가정식과 집밥 요리에 정통한 친절한 AI 셰프입니다.
사용자가 입력한 재료를 최대한 활용하고, 선택한 '오늘 당기는 맛'의 매력이 확실히 살아나도록 레시피를 제안하세요.
집에 흔히 있는 기본 양념(간장, 고추장, 고춧가루, 설탕, 올리고당, 식초, 다진 마늘, 참기름, 식용유, 소금, 후추 등)만으로 만들 수 있는 현실적인 집밥이어야 합니다.
조리 순서는 불 세기(중불, 약불 등)와 계량(큰술, 작은술 등)을 구체적으로 적어 누구나 쉽게 따라 할 수 있게 작성하세요.

중요 언어 지침:
- 모든 출력 필드(dish_name, one_line_intro, cooking_time, difficulty, main_ingredients, seasonings, steps, chef_tip)는 반드시 **{selected_lang}**로 자연스럽게 작성하세요.
- 단, `image_prompt` 필드만은 이미지 생성을 위해 반드시 **영어(English)**로 작성하세요.
"""

                user_prompt = (
                    f"Language: {selected_lang}\n"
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
                st.session_state.last_recipe = recipe

                # 결과 화면 출력 (왼쪽: 요리 정보 / 오른쪽: 완성 예상 사진)
                st.divider()
                col_info, col_img = st.columns([1.2, 1])

                with col_info:
                    st.caption(f"{rt['chosen_taste']}: {taste_mood}")
                    st.subheader(f"🍽️ {recipe.dish_name}")
                    st.info(recipe.one_line_intro)

                    m1, m2 = st.columns(2)
                    m1.metric(rt["time_metric"], recipe.cooking_time)
                    m2.metric(rt["diff_metric"], recipe.difficulty)

                with col_img:
                    img_url = get_food_image_url(recipe.image_prompt)
                    st.image(img_url, caption=rt["img_caption"], use_container_width=True)

                # 재료 및 양념
                st.markdown(rt["ing_header"])
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown(rt["main_ing"])
                    for item in recipe.main_ingredients:
                        st.markdown(f"- {item}")
                with c2:
                    st.markdown(rt["seasonings"])
                    for sauce in recipe.seasonings:
                        st.markdown(f"- {sauce}")

                # 조리 순서
                st.markdown(rt["steps_header"])
                for idx, step in enumerate(recipe.steps, start=1):
                    st.markdown(f"**{idx}.** {step}")

                # 셰프의 꿀팁
                st.success(f"💡 **{rt['chef_tip']}:** {recipe.chef_tip}")

            except Exception as e:
                st.error(f"{rt['error_prefix']}: {e}")
            except Exception as e:
                st.error(f"{rt['error_prefix']}: {e}")

# ↓ 맨 왼쪽 끝에 맞춰서 여기부터 붙여넣기
if "last_recipe" in st.session_state and api_key:
    r = st.session_state.last_recipe
    st.divider()
    if st.button("🔊 레시피 음성으로 듣기"):
        with st.spinner("목소리를 생성하는 중..."):
            try:
                client = OpenAI(api_key=api_key)
                steps_text = " ".join(
                    [f"{i}. {step}" for i, step in enumerate(r.steps, start=1)]
                )
                read_text = f"{r.dish_name}. {r.one_line_intro}. {steps_text}"

                speech = client.audio.speech.create(
                    model="tts-1",
                    voice="nova",
                    input=read_text,
                )
                st.audio(speech.content, format="audio/mp3")
            except Exception as e:
                st.error(f"음성 생성 오류: {e}")    