import os
import random
from urllib.parse import quote
from typing import List
from pydantic import BaseModel, Field
import streamlit as st
from openai import OpenAI

# -----------------------------------------------------------------------------
# 1. 페이지 설정 및 세션 상태 초기화 (맨 위에서 한 번에 초기화)
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="냉장고 파먹기 AI 셰프",
    page_icon="🍳",
    layout="centered",
)

if "ingredients_input" not in st.session_state:
    st.session_state.ingredients_input = ""
if "last_audio_bytes" not in st.session_state:
    st.session_state.last_audio_bytes = None
if "last_recipe" not in st.session_state:
    st.session_state.last_recipe = None

# -----------------------------------------------------------------------------
# 2. 다국어 사전 (한국어 / English / 日本語 / 中文)
# -----------------------------------------------------------------------------
TRANSLATIONS = {
    "한국어": {
        "lang_name": "Korean",
        "title": "🍳 냉장고 파먹기 AI 셰프",
        "subtitle": "냉장고에 남아 있는 재료와 **오늘 당기는 맛**만 골라주세요.\n지금 바로 만들 수 있는 딱 맞는 집밥 레시피를 추천해 드립니다.",
        "api_caption": "Render 환경변수에 OPENAI_API_KEY가 있으면 자동 연결됩니다.",
        "tip_title": "💡 사용 팁",
        "tip_body": "- 말로 재료를 입력하면 입력창에 자동으로 채워집니다.\n- 글자로 직접 입력해도 리셋되지 않습니다.",
        "voice_label": "🎤 말로 재료 입력하기 (선택)",
        "voice_spinner": "음성을 글자로 바꾸는 중...",
        "voice_success": "인식된 재료: {text}",
        "voice_error": "음성 인식 오류",
        "form_header": "🥕 오늘의 재료와 당기는 맛",
        "ingredients_label": "가지고 있는 재료",
        "ingredients_placeholder": "예: 계란, 김치, 대파, 두부",
        "mood_label": "오늘 당기는 맛 / 분위기",
        "mood_options": ["얼큰하고 칼칼하게", "담백하고 깔끔하게", "달콤짭짤하게", "든든한 한 그릇", "초간단 10분 요리"],
        "servings_label": "인분",
        "submit_btn": "✨ AI 셰프에게 레시피 추천받기",
        "need_key": "사이드바에 OpenAI API Key를 입력하거나 환경변수를 설정해 주세요.",
        "need_ingredients": "재료를 한 가지 이상 입력해 주세요.",
        "recipe_spinner": "AI 셰프가 레시피를 고민하는 중...",
        "error_prefix": "오류가 발생했습니다",
    },
    "English": {
        "lang_name": "English",
        "title": "🍳 Fridge-Clean AI Chef",
        "subtitle": "Pick the ingredients in your fridge and **the flavor you crave today**.\nGet a tailored home-cooked recipe right away.",
        "api_caption": "Automatically connected if OPENAI_API_KEY is set in environment variables.",
        "tip_title": "💡 Tips",
        "tip_body": "- Speak your ingredients to auto-fill the box.\n- Typing directly works without resetting.",
        "voice_label": "🎤 Speak ingredients (Optional)",
        "voice_spinner": "Transcribing your voice...",
        "voice_success": "Recognized: {text}",
        "voice_error": "Voice input error",
        "form_header": "🥕 Ingredients & Craving",
        "ingredients_label": "Available Ingredients",
        "ingredients_placeholder": "e.g., eggs, kimchi, green onion, tofu",
        "mood_label": "Flavor / Mood",
        "mood_options": ["Spicy & Hearty", "Light & Clean", "Sweet & Savory", "One-Bowl Comfort", "Quick 10-Min Meal"],
        "servings_label": "Servings",
        "submit_btn": "✨ Get AI Recipe",
        "need_key": "Please enter your OpenAI API Key in the sidebar.",
        "need_ingredients": "Please enter at least one ingredient.",
        "recipe_spinner": "AI Chef is creating your recipe...",
        "error_prefix": "An error occurred",
    },
    "日本語": {
        "lang_name": "Japanese",
        "title": "🍳 冷蔵庫スッキリ AIシェフ",
        "subtitle": "冷蔵庫の残り食材と**今日の気分**を選ぶだけ。\n今すぐ作れる家庭料理レシピをご提案します。",
        "api_caption": "環境変数にOPENAI_API_KEYがあれば自動接続されます。",
        "tip_title": "💡 ヒント",
        "tip_body": "- 音声で話すと入力欄に自動で入ります。\n- 文字入力でもリセットされません。",
        "voice_label": "🎤 音声で食材を入力（任意）",
        "voice_spinner": "音声を文字に変換中...",
        "voice_success": "認識された食材: {text}",
        "voice_error": "音声認識エラー",
        "form_header": "🥕 今日の食材と気分",
        "ingredients_label": "持っている食材",
        "ingredients_placeholder": "例：卵、キムチ、長ねぎ、豆腐",
        "mood_label": "今日の味・気分",
        "mood_options": ["ピリ辛でしっかり", "あっさり・さっぱり", "甘辛い味", "満足のワンボウル", "超簡単10分料理"],
        "servings_label": "人分",
        "submit_btn": "✨ AIシェフにレシピを聞く",
        "need_key": "サイドバーにOpenAI API Keyを入力してください。",
        "need_ingredients": "食材を1つ以上入力してください。",
        "recipe_spinner": "AIシェフがレシピを考えています...",
        "error_prefix": "エラーが発生しました",
    },
    "中文": {
        "lang_name": "Chinese",
        "title": "🍳 清空冰箱 AI大厨",
        "subtitle": "只需输入冰箱里的食材和**今天想吃的口味**，\n立刻为您推荐合适的家常菜谱。",
        "api_caption": "如环境变量已设置 OPENAI_API_KEY 将自动连接。",
        "tip_title": "💡 使用小贴士",
        "tip_body": "- 语音输入会自动填入食材框。\n- 直接打字输入也不会重置。",
        "voice_label": "🎤 语音输入食材（可选）",
        "voice_spinner": "正在将语音转换为文字...",
        "voice_success": "识别到的食材：{text}",
        "voice_error": "语音识别错误",
        "form_header": "🥕 今日食材与口味",
        "ingredients_label": "现有食材",
        "ingredients_placeholder": "例：鸡蛋、泡菜、大葱、豆腐",
        "mood_label": "今天想吃的口味",
        "mood_options": ["香辣过瘾", "清淡爽口", "咸甜下饭", "满足一碗饭", "10分钟快手菜"],
        "servings_label": "份量（人份）",
        "submit_btn": "✨ 让AI大厨推荐菜谱",
        "need_key": "请在侧边栏输入 OpenAI API Key。",
        "need_ingredients": "请至少输入一种食材。",
        "recipe_spinner": "AI大厨正在构思菜谱...",
        "error_prefix": "发生错误",
    },
}

RESULT_TEXTS = {
    "한국어": {
        "time": "조리 시간",
        "difficulty": "난이도",
        "ingredients": "필요한 재료",
        "steps": "조리 순서",
        "tip": "셰프의 꿀팁",
        "tts_btn": "🔊 레시피 음성으로 듣기",
        "tts_spinner": "목소리를 생성하는 중...",
        "tts_error": "음성 생성 오류",
    },
    "English": {
        "time": "Time",
        "difficulty": "Difficulty",
        "ingredients": "Ingredients",
        "steps": "Steps",
        "tip": "Chef's Tip",
        "tts_btn": "🔊 Listen to Recipe",
        "tts_spinner": "Generating audio...",
        "tts_error": "Audio generation error",
    },
    "日本語": {
        "time": "調理時間",
        "difficulty": "難易度",
        "ingredients": "必要な材料",
        "steps": "作り方",
        "tip": "シェフのコツ",
        "tts_btn": "🔊 レシピを音声で聞く",
        "tts_spinner": "音声を生成中...",
        "tts_error": "音声生成エラー",
    },
    "中文": {
        "time": "烹饪时间",
        "difficulty": "难度",
        "ingredients": "所需食材",
        "steps": "烹饪步骤",
        "tip": "大厨小贴士",
        "tts_btn": "🔊 语音收听菜谱",
        "tts_spinner": "正在生成语音...",
        "tts_error": "语音生成错误",
    },
}

# -----------------------------------------------------------------------------
# 3. 데이터 모델 & 음식 이미지 URL 생성
# -----------------------------------------------------------------------------
class Recipe(BaseModel):
    dish_name: str = Field(description="Dish name in the target language")
    english_dish_name: str = Field(description="Simple English dish name for image generation")
    one_line_intro: str = Field(description="Short appetizing one-line intro")
    cook_time: str = Field(description="Estimated cooking time, e.g., 15분 / 15 min")
    difficulty: str = Field(description="Difficulty level")
    ingredients_list: List[str] = Field(description="List of ingredients with approximate amounts")
    steps: List[str] = Field(description="Clear step-by-step cooking instructions")
    chef_tip: str = Field(description="One practical chef tip")


def get_food_image_url(english_dish_name: str) -> str:
    prompt = f"delicious {english_dish_name} food photography"
    seed = random.randint(1, 99999)
    return f"https://image.pollinations.ai/prompt/{quote(prompt)}?seed={seed}&nologo=true"
# -----------------------------------------------------------------------------
# 4. 사이드바 (언어 선택 & API Key)
# -----------------------------------------------------------------------------
with st.sidebar:
    selected_lang = st.selectbox("Language / 언어", list(TRANSLATIONS.keys()))
    t = TRANSLATIONS[selected_lang]
    rt = RESULT_TEXTS[selected_lang]

    st.divider()
    env_key = os.getenv("OPENAI_API_KEY", "")
    if env_key:
        api_key = env_key
        st.caption(t["api_caption"])
    else:
        api_key = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
        st.caption(t["api_caption"])

    st.divider()
    st.markdown(t["tip_title"])
    st.markdown(t["tip_body"])

# -----------------------------------------------------------------------------
# 5. 메인 화면 & 음성 재료 입력 (STT)
# -----------------------------------------------------------------------------
st.title(t["title"])
st.markdown(t["subtitle"])
st.divider()

with st.expander(t["voice_label"], expanded=False):
    audio_value = st.audio_input(t["voice_label"], label_visibility="collapsed")
    if audio_value is not None:
        audio_bytes = audio_value.getvalue()
        # 같은 녹음을 다시 처리하지 않도록 체크
        if audio_bytes != st.session_state.last_audio_bytes:
                if not api_key:
                    st.warning(t["need_key"])
                else:
                    with st.spinner(t["voice_spinner"]):
                        try:
                            client = OpenAI(api_key=api_key)
                            transcript = client.audio.transcriptions.create(
                                model="whisper-1",
                                file=("voice.wav", audio_bytes),
                                language="ko",
                            )
                            st.session_state.last_audio_bytes = audio_bytes
                            st.session_state.ingredients_input = transcript.text
                            st.success(t["voice_success"].format(text=transcript.text))
                        except Exception as e:
                            st.error(f"{t['voice_error']}: {e}")
# -----------------------------------------------------------------------------
# 6. 사용자 입력 폼 (글자 입력 & 음성 결과 자동 표시)
# -----------------------------------------------------------------------------
with st.form("recipe_input_form"):
    st.subheader(t["form_header"])
    ingredients = st.text_input(
        t["ingredients_label"],
        key="ingredients_input",
        placeholder=t["ingredients_placeholder"],
    )
    mood = st.selectbox(t["mood_label"], t["mood_options"])
    servings = st.slider(t["servings_label"], min_value=1, max_value=4, value=2)
    submitted = st.form_submit_button(
        t["submit_btn"],
        type="primary",
        use_container_width=True,
    )

# -----------------------------------------------------------------------------
# 7. AI 레시피 생성
# -----------------------------------------------------------------------------
if submitted:
    if not api_key:
        st.warning(t["need_key"])
    elif not ingredients.strip():
        st.warning(t["need_ingredients"])
    else:
        with st.spinner(t["recipe_spinner"]):
            try:
                client = OpenAI(api_key=api_key)
                completion = client.beta.chat.completions.parse(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                f"You are a warm, practical home-cooking chef. "
                                f"Always respond in {t['lang_name']} except for english_dish_name (which must be simple English)."
                            ),
                        },
                        {
                            "role": "user",
                            "content": (
                                f"Ingredients: {ingredients}\n"
                                f"Mood/Flavor: {mood}\n"
                                f"Servings: {servings}\n"
                                f"Create a delicious, easy-to-follow home recipe using these ingredients."
                            ),
                        },
                    ],
                    response_format=Recipe,
                )
                recipe = completion.choices[0].message.parsed
                st.session_state.last_recipe = recipe
            except Exception as e:
                st.error(f"{t['error_prefix']}: {e}")

# -----------------------------------------------------------------------------
# 8. 결과 출력 & 레시피 음성으로 듣기 (TTS)
# -----------------------------------------------------------------------------
if st.session_state.last_recipe is not None:
    r = st.session_state.last_recipe
    st.divider()
    st.header(r.dish_name)
    st.write(r.one_line_intro)
    st.caption(f"⏱ {rt['time']}: {r.cook_time}  |  {rt['difficulty']}: {r.difficulty}")

    def get_food_image_url(english_dish_name: str) -> str:
        prompt = f"appetizing home-cooked {english_dish_name}, natural food photography, warm lighting, served on ceramic plate"
        seed = random.randint(1, 99999)
        return f"https://image.pollinations.ai/prompt/{quote(prompt)}?width=800&height=500&model=flux&seed={seed}&nologo=true"

    col_step, col_ing = st.columns([2, 1])

    with col_step:
        st.subheader(rt["steps"])
        for idx, step in enumerate(r.steps, start=1):
            st.markdown(f"**{idx}.** {step}")

    with col_ing:
        st.subheader(rt["ingredients"])
        for item in r.ingredients_list:
            st.markdown(f"- {item}")

    st.success(f"**{rt['tip']}:** {r.chef_tip}")

    st.image(get_food_image_url(r.english_dish_name), use_container_width=True)
    st.caption("사진이 'Busy'로 뜨면 몇 초 뒤 다시 눌러보세요.")

    if api_key:
        if st.button(rt["tts_btn"], use_container_width=True):
            with st.spinner(rt["tts_spinner"]):
                try:
                    client = OpenAI(api_key=api_key)
                    steps_text = " ".join([f"{i}. {s}" for i, s in enumerate(r.steps, start=1)])
                    read_text = f"{r.dish_name}. {r.one_line_intro}. {steps_text}"
                    speech = client.audio.speech.create(
                        model="tts-1",
                        voice="nova",
                        input=read_text,
                        language="ko",
                    )
                    st.audio(speech.content, format="audio/mp3")
                except Exception as e:
                    st.error(f"{rt['tts_error']}: {e}")