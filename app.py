"""
Multimodal Diet Tracking & Instant Feedback
Pure-Python / Streamlit — no native DLL dependencies (no pandas, no plotly, no grpc).
"""
import streamlit as st
from google import genai
from google.genai import types
from PIL import Image
import json
import datetime
import re
import csv
import io

# ─── Page Configuration ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="🥗 Multimodal Diet Tracker",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Gemini API Configuration (pure REST — no gRPC) ───────────────────────────
GEMINI_API_KEY = "AQ.Ab8RN6KPkyHhT8XUky6SUNYND7vbOytASVt7lPoWMTeQVtpkfw"
GEMINI_MODEL   = "gemini-2.0-flash-lite"

client = genai.Client(api_key=GEMINI_API_KEY)

# ─── Global CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.stApp { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); min-height: 100vh; }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
    border-right: 1px solid rgba(255,255,255,0.1);
}
[data-testid="stSidebar"] * { color: #e0e0e0 !important; }

.hero-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border-radius: 20px; padding: 2rem 2.5rem;
    margin-bottom: 1.5rem; text-align: center;
    box-shadow: 0 20px 60px rgba(102,126,234,0.4);
}
.hero-header h1 { color:#fff; font-size:2.4rem; font-weight:700; margin:0; }
.hero-header p  { color:rgba(255,255,255,0.85); font-size:1.05rem; margin:0.5rem 0 0; }

.metric-card {
    background: rgba(255,255,255,0.07);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255,255,255,0.15);
    border-radius: 16px; padding: 1.4rem 1.6rem;
    text-align: center; transition: transform .2s;
}
.metric-card:hover { transform: translateY(-4px); }
.metric-card .value { font-size:2rem; font-weight:700; color:#a78bfa; }
.metric-card .label { font-size:0.82rem; color:rgba(255,255,255,0.6); margin-top:4px; }

.section-card {
    background: rgba(255,255,255,0.05);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 18px; padding: 1.8rem; margin-bottom: 1.2rem;
}
.section-title {
    font-size:1.15rem; font-weight:600; color:#c4b5fd;
    margin-bottom:1rem; display:flex; align-items:center; gap:8px;
}

.feedback-box {
    background: linear-gradient(135deg,rgba(102,126,234,.15),rgba(118,75,162,.15));
    border: 1px solid rgba(167,139,250,.4);
    border-radius:14px; padding:1.4rem; color:#e0e0e0; line-height:1.7;
}
.success-box {
    background:rgba(16,185,129,.12); border:1px solid rgba(16,185,129,.4);
    border-radius:14px; padding:1.2rem; color:#d1fae5;
}
.warning-box {
    background:rgba(245,158,11,.12); border:1px solid rgba(245,158,11,.4);
    border-radius:14px; padding:1.2rem; color:#fef3c7;
}

.stButton > button {
    background: linear-gradient(135deg,#667eea,#764ba2) !important;
    color:#fff !important; border:none !important; border-radius:12px !important;
    padding:0.6rem 1.6rem !important; font-weight:600 !important;
    font-size:0.9rem !important; transition:all .2s !important;
    box-shadow:0 4px 15px rgba(102,126,234,.3) !important;
}
.stButton > button:hover {
    transform:translateY(-2px) !important;
    box-shadow:0 8px 25px rgba(102,126,234,.5) !important;
}

.stTextArea textarea, .stTextInput input, .stNumberInput input {
    background:rgba(255,255,255,0.07) !important;
    border:1px solid rgba(255,255,255,0.2) !important;
    border-radius:10px !important; color:#e0e0e0 !important;
}

.stTabs [data-baseweb="tab-list"] {
    background:rgba(255,255,255,0.05); border-radius:12px; padding:4px;
}
.stTabs [data-baseweb="tab"] {
    color:rgba(255,255,255,0.6) !important; border-radius:10px !important; font-weight:500;
}
.stTabs [aria-selected="true"] {
    background:linear-gradient(135deg,#667eea,#764ba2) !important; color:#fff !important;
}

.meal-row {
    background:rgba(255,255,255,0.05); border-radius:10px;
    padding:0.9rem 1.1rem; margin-bottom:0.6rem;
    border-left:3px solid #7c3aed; color:#e0e0e0;
}

.progress-wrap { background:rgba(255,255,255,0.1); border-radius:999px; height:10px; margin:6px 0 12px; }
.progress-fill { height:10px; border-radius:999px; background:linear-gradient(90deg,#667eea,#a78bfa); }

.stMarkdown, .stText, label, p { color:#d1d5db !important; }
h1,h2,h3,h4 { color:#f3f4f6 !important; }
.stSpinner > div { border-top-color:#a78bfa !important; }

/* native st chart dark background */
[data-testid="stArrowVegaLiteChart"] { background:transparent !important; }
</style>
""", unsafe_allow_html=True)

# ─── Session-state init ────────────────────────────────────────────────────────
def _init():
    defaults = {
        "meal_log": [], "daily_calories": 0.0, "daily_protein": 0.0,
        "daily_carbs": 0.0, "daily_fat": 0.0, "water_intake": 0,
        "goal_calories": 2000, "goal_protein": 150, "goal_carbs": 250,
        "goal_fat": 65, "goal_water": 8,
        "user_name": "Health Enthusiast", "feedback_history": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init()

# ─── Gemini helpers ───────────────────────────────────────────────────────────
def _generate(parts: list) -> str:
    resp = client.models.generate_content(model=GEMINI_MODEL, contents=parts)
    return resp.text

def _parse_json(raw: str) -> dict:
    t = raw.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    return json.loads(t)

def _default_nutrition(msg: str) -> dict:
    return {
        "food_items": ["Unknown food"], "total_calories": 0,
        "protein_g": 0, "carbs_g": 0, "fat_g": 0,
        "fiber_g": 0, "sugar_g": 0, "sodium_mg": 0,
        "serving_size": "1 serving", "health_score": 5,
        "feedback": msg, "recommendations": ["Please try again."],
        "meal_type": "meal", "cuisine": "Unknown",
    }

NUTRITION_PROMPT = """Analyze the food and return ONLY valid JSON (no markdown fences):
{
  "food_items": ["item1"],
  "total_calories": 0,
  "protein_g": 0,
  "carbs_g": 0,
  "fat_g": 0,
  "fiber_g": 0,
  "sugar_g": 0,
  "sodium_mg": 0,
  "serving_size": "1 serving",
  "health_score": 7,
  "feedback": "Brief assessment",
  "recommendations": ["tip1","tip2","tip3"],
  "meal_type": "lunch",
  "cuisine": "General"
}
health_score 1-10 (10=healthiest). Be accurate with calories."""

def analyze_food_image(image: Image.Image) -> dict:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    img_part = types.Part.from_bytes(data=buf.getvalue(), mime_type="image/png")
    try:
        return _parse_json(_generate([NUTRITION_PROMPT, img_part]))
    except Exception as e:
        return _default_nutrition(f"Analysis error: {e}")

def analyze_food_text(description: str) -> dict:
    prompt = f'{NUTRITION_PROMPT}\n\nFood description: "{description}"'
    try:
        return _parse_json(_generate([prompt]))
    except Exception as e:
        return _default_nutrition(f"Parse error: {e}")

def get_diet_advice(meal_log: list, goals: dict) -> str:
    summary = json.dumps(meal_log[-10:], indent=2) if meal_log else "No meals logged yet."
    prompt = f"""You are a professional nutritionist AI. Based on the meal log, provide
personalised dietary advice, health insights, and actionable recommendations.

Daily Goals: Calories={goals['calories']} kcal, Protein={goals['protein']}g,
             Carbs={goals['carbs']}g, Fat={goals['fat']}g

Recent Meals:
{summary}

Provide:
1. Overall diet assessment
2. Nutrient gap analysis
3. 3-5 specific, actionable recommendations
4. Foods to add or avoid
5. Motivational closing message

Keep it friendly, practical, and under 300 words."""
    try:
        return _generate([prompt])
    except Exception as e:
        return f"Could not generate advice: {e}"

def get_recipe_suggestions(ingredients: str, pref: str) -> str:
    prompt = f"""As a professional chef and nutritionist, suggest 3 healthy recipes using:
Ingredients: {ingredients}
Dietary preference: {pref}

For each recipe:
- Recipe name & cuisine
- Estimated calories per serving
- Key nutritional benefits
- Brief cooking instructions (3-4 steps)
- Health rating out of 10

Format clearly with headers and bullet points."""
    try:
        return _generate([prompt])
    except Exception as e:
        return f"Could not generate recipes: {e}"

# ─── UI helpers ───────────────────────────────────────────────────────────────
def progress_bar(current, goal, label, color="#a78bfa"):
    pct = min(int(current / goal * 100), 100) if goal > 0 else 0
    over = current > goal
    bar_color = "#ef4444" if over else color
    st.markdown(f"""
<div style="display:flex;justify-content:space-between;color:#d1d5db;font-size:.82rem;">
  <span>{label}</span><span>{current:.0f} / {goal:.0f} {'⚠️' if over else ''}</span>
</div>
<div class="progress-wrap">
  <div class="progress-fill" style="width:{pct}%;background:{bar_color};"></div>
</div>""", unsafe_allow_html=True)

def metric_card(value, label, col):
    col.markdown(f"""
<div class="metric-card">
  <div class="value">{value}</div>
  <div class="label">{label}</div>
</div>""", unsafe_allow_html=True)

def health_score_badge(score: int):
    if score >= 8:   color, emoji = "#10b981", "🌟"
    elif score >= 6: color, emoji = "#f59e0b", "✅"
    elif score >= 4: color, emoji = "#f97316", "⚠️"
    else:            color, emoji = "#ef4444", "🚨"
    st.markdown(f"""
<div style="display:inline-block;background:{color}22;border:1px solid {color};
     border-radius:12px;padding:6px 18px;color:{color};font-weight:700;font-size:1.1rem;">
  {emoji} Health Score: {score}/10
</div>""", unsafe_allow_html=True)

def nutrition_grid(r: dict):
    n1,n2,n3,n4 = st.columns(4)
    metric_card(f"{r.get('total_calories',0):.0f}", "🔥 Calories", n1)
    metric_card(f"{r.get('protein_g',0):.0f}g",    "💪 Protein",  n2)
    metric_card(f"{r.get('carbs_g',0):.0f}g",      "🌾 Carbs",    n3)
    metric_card(f"{r.get('fat_g',0):.0f}g",        "🥑 Fat",      n4)
    st.markdown("<br>", unsafe_allow_html=True)
    n5,n6,n7 = st.columns(3)
    metric_card(f"{r.get('fiber_g',0):.0f}g",    "🌿 Fiber",  n5)
    metric_card(f"{r.get('sugar_g',0):.0f}g",    "🍬 Sugar",  n6)
    metric_card(f"{r.get('sodium_mg',0):.0f}mg", "🧂 Sodium", n7)

def result_detail_cards(r: dict):
    fc1, fc2 = st.columns(2)
    with fc1:
        items_html = "".join(
            f'<div style="color:#d1d5db;padding:4px 0;">• {i}</div>'
            for i in r.get("food_items", [])
        )
        st.markdown(f"""
<div class="section-card">
  <div class="section-title">🍽️ Detected Items</div>
  {items_html}
  <div style="color:#94a3b8;font-size:.8rem;margin-top:.8rem;">
    Serving: {r.get('serving_size','—')} &nbsp;|&nbsp;
    Type: {r.get('meal_type','—').title()} &nbsp;|&nbsp;
    Cuisine: {r.get('cuisine','—')}
  </div>
</div>""", unsafe_allow_html=True)
    with fc2:
        recs_html = "".join(
            f'<div style="color:#d1d5db;padding:4px 0;">✅ {rec}</div>'
            for rec in r.get("recommendations", [])
        )
        st.markdown(f"""
<div class="section-card">
  <div class="section-title">💡 AI Recommendations</div>
  {recs_html}
</div>""", unsafe_allow_html=True)
    st.markdown(
        f'<div class="feedback-box"><strong>🤖 AI Feedback:</strong><br>{r.get("feedback","")}</div>',
        unsafe_allow_html=True,
    )

def add_meal(data: dict, source: str):
    entry = {
        "time":   datetime.datetime.now().strftime("%I:%M %p"),
        "date":   datetime.datetime.now().strftime("%b %d, %Y"),
        "source": source,
        **data,
    }
    st.session_state.meal_log.append(entry)
    st.session_state.daily_calories += float(data.get("total_calories", 0))
    st.session_state.daily_protein  += float(data.get("protein_g", 0))
    st.session_state.daily_carbs    += float(data.get("carbs_g", 0))
    st.session_state.daily_fat      += float(data.get("fat_g", 0))

def meals_to_csv() -> bytes:
    """Convert meal_log to CSV bytes using stdlib only."""
    if not st.session_state.meal_log:
        return b""
    keys = ["date","time","source","food_items","total_calories",
            "protein_g","carbs_g","fat_g","fiber_g","sugar_g","sodium_mg",
            "health_score","meal_type","cuisine","feedback"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=keys, extrasaction="ignore")
    w.writeheader()
    for m in st.session_state.meal_log:
        row = dict(m)
        row["food_items"] = ", ".join(row.get("food_items", []))
        w.writerow(row)
    return buf.getvalue().encode("utf-8")

# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
<div style="text-align:center;padding:1.2rem 0 1rem;">
  <div style="font-size:3rem;">🥗</div>
  <div style="font-size:1.1rem;font-weight:700;color:#a78bfa;">Diet Tracker AI</div>
  <div style="font-size:0.75rem;color:rgba(255,255,255,0.4);margin-top:4px;">Powered by Gemini</div>
</div>""", unsafe_allow_html=True)
    st.divider()

    st.markdown("### ⚙️ Your Goals")
    st.session_state.user_name     = st.text_input("Your Name", st.session_state.user_name)
    st.session_state.goal_calories = st.number_input("Daily Calories (kcal)", 1000, 5000, int(st.session_state.goal_calories), 50)
    st.session_state.goal_protein  = st.number_input("Protein Goal (g)",      20,   300,  int(st.session_state.goal_protein),  5)
    st.session_state.goal_carbs    = st.number_input("Carbs Goal (g)",        50,   600,  int(st.session_state.goal_carbs),    10)
    st.session_state.goal_fat      = st.number_input("Fat Goal (g)",          20,   200,  int(st.session_state.goal_fat),      5)
    st.session_state.goal_water    = st.number_input("Water Goal (glasses)",  4,    20,   int(st.session_state.goal_water),    1)
    st.divider()

    st.markdown("### 💧 Water Intake")
    wc1, wc2 = st.columns(2)
    with wc1:
        if st.button("+ Glass"):
            st.session_state.water_intake += 1
    with wc2:
        if st.button("− Glass") and st.session_state.water_intake > 0:
            st.session_state.water_intake -= 1
    wpct = min(int(st.session_state.water_intake / st.session_state.goal_water * 100), 100)
    st.markdown(f"""
<div class="progress-wrap">
  <div class="progress-fill" style="width:{wpct}%;background:linear-gradient(90deg,#38bdf8,#0ea5e9);"></div>
</div>
<div style="color:#94a3b8;font-size:.8rem;text-align:center;">
  {st.session_state.water_intake} / {st.session_state.goal_water} glasses 💧
</div>""", unsafe_allow_html=True)
    st.divider()

    if st.button("🗑️ Reset Today's Log"):
        for k in ["meal_log","daily_calories","daily_protein","daily_carbs","daily_fat","water_intake"]:
            st.session_state[k] = [] if k == "meal_log" else 0
        st.rerun()

    st.markdown("""
<div style="margin-top:2rem;text-align:center;color:rgba(255,255,255,0.3);font-size:.72rem;">
  Gemini 2.0 Flash Lite · v1.0
</div>""", unsafe_allow_html=True)

# ─── Hero ─────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="hero-header">
  <h1>🥗 Multimodal Diet Tracking &amp; Instant Feedback</h1>
  <p>Welcome back, <strong>{st.session_state.user_name}</strong>!
     Track meals with photos or text — get AI-powered nutrition insights instantly.</p>
</div>""", unsafe_allow_html=True)

# ── Top metrics ───────────────────────────────────────────────────────────────
c1,c2,c3,c4,c5 = st.columns(5)
metric_card(f"{st.session_state.daily_calories:.0f}", "Calories Today", c1)
metric_card(f"{st.session_state.daily_protein:.0f}g", "Protein",        c2)
metric_card(f"{st.session_state.daily_carbs:.0f}g",   "Carbs",          c3)
metric_card(f"{st.session_state.daily_fat:.0f}g",     "Fat",            c4)
metric_card(str(len(st.session_state.meal_log)),       "Meals Logged",   c5)
st.markdown("<br>", unsafe_allow_html=True)

# ── Progress bars ─────────────────────────────────────────────────────────────
with st.expander("📊 Today's Progress", expanded=True):
    pc1, pc2 = st.columns(2)
    with pc1:
        progress_bar(st.session_state.daily_calories, st.session_state.goal_calories, "🔥 Calories")
        progress_bar(st.session_state.daily_protein,  st.session_state.goal_protein,  "💪 Protein",        "#34d399")
    with pc2:
        progress_bar(st.session_state.daily_carbs,    st.session_state.goal_carbs,    "🌾 Carbohydrates",  "#f59e0b")
        progress_bar(st.session_state.daily_fat,      st.session_state.goal_fat,      "🥑 Fat",            "#fb923c")

st.markdown("<br>", unsafe_allow_html=True)

# ─── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📸 Image Analysis", "✍️ Text Log", "📋 Meal History",
    "🤖 AI Diet Coach",  "🍳 Recipe Ideas",
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Image Analysis
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📸 Analyze Food from Photo</div>', unsafe_allow_html=True)
    st.markdown("Upload a food photo — Gemini AI identifies every item and estimates its full nutrition profile.")

    uploaded = st.file_uploader("Drop your food photo here", type=["jpg","jpeg","png","webp"])
    if uploaded:
        image = Image.open(uploaded)
        col_img, col_btn = st.columns([3,1])
        with col_img:
            st.image(image, caption="Uploaded food image", use_container_width=True)
        with col_btn:
            st.markdown("<br>", unsafe_allow_html=True)
            do_analyze = st.button("🔍 Analyze with AI", key="btn_analyze_img")

        if do_analyze:
            with st.spinner("🤖 Gemini is analyzing your meal…"):
                result = analyze_food_image(image)
            st.markdown("---")
            health_score_badge(result.get("health_score", 5))
            st.markdown("<br>", unsafe_allow_html=True)
            nutrition_grid(result)
            st.markdown("<br>", unsafe_allow_html=True)
            result_detail_cards(result)
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("➕ Add to Meal Log", key="btn_add_img"):
                add_meal(result, "📸 Image")
                st.markdown('<div class="success-box">✅ Meal added to your daily log!</div>', unsafe_allow_html=True)
                st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Text Log
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">✍️ Describe Your Meal</div>', unsafe_allow_html=True)

    tc1, tc2 = st.columns([2,1])
    with tc1:
        food_text = st.text_area(
            "What did you eat?",
            placeholder="e.g. 2 scrambled eggs with whole-wheat toast and a glass of orange juice",
            height=120,
        )
    with tc2:
        st.markdown("<br>", unsafe_allow_html=True)
        meal_type_sel = st.selectbox("Meal Type",
            ["Breakfast","Lunch","Dinner","Snack","Pre-workout","Post-workout"])
        portions = st.slider("Approximate portions", 0.5, 3.0, 1.0, 0.5)

    if st.button("🔍 Analyze Meal", key="btn_analyze_text"):
        if food_text.strip():
            query = f"{portions}x {food_text} ({meal_type_sel})"
            with st.spinner("🤖 Analyzing your meal description…"):
                result = analyze_food_text(query)
            # scale by portion (already multiplied into query but Gemini may not catch it perfectly)
            for field in ["total_calories","protein_g","carbs_g","fat_g","fiber_g","sugar_g","sodium_mg"]:
                if field in result:
                    result[field] = round(float(result[field]) * portions, 1)
            st.markdown("---")
            health_score_badge(result.get("health_score", 5))
            st.markdown("<br>", unsafe_allow_html=True)
            nutrition_grid(result)
            st.markdown("<br>", unsafe_allow_html=True)
            result_detail_cards(result)
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("➕ Add to Meal Log", key="btn_add_text"):
                add_meal(result, "✍️ Text")
                st.markdown('<div class="success-box">✅ Meal added to your daily log!</div>', unsafe_allow_html=True)
                st.rerun()
        else:
            st.markdown('<div class="warning-box">⚠️ Please describe your meal first.</div>', unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — Meal History
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown('<div class="section-title">📋 Today\'s Meal History</div>', unsafe_allow_html=True)

    if not st.session_state.meal_log:
        st.markdown("""
<div style="text-align:center;padding:3rem;color:rgba(255,255,255,0.4);">
  <div style="font-size:3rem;">🍽️</div>
  <div style="font-size:1rem;margin-top:.5rem;">No meals logged yet. Start tracking!</div>
</div>""", unsafe_allow_html=True)
    else:
        # Meal rows
        for meal in reversed(st.session_state.meal_log):
            items = ", ".join(meal.get("food_items", ["Unknown"]))
            score = meal.get("health_score", 5)
            stars = "⭐" * min(score, 10)
            st.markdown(f"""
<div class="meal-row">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <div>
      <span style="color:#a78bfa;font-weight:600;">
        {meal.get('source','—')} &nbsp;·&nbsp; {meal.get('time','')}
      </span>
      <div style="color:#e0e0e0;margin-top:4px;">{items}</div>
    </div>
    <div style="text-align:right;min-width:155px;">
      <div style="color:#fbbf24;font-weight:700;">{meal.get('total_calories',0):.0f} kcal</div>
      <div style="color:#94a3b8;font-size:.78rem;">
        P:{meal.get('protein_g',0):.0f}g &nbsp;
        C:{meal.get('carbs_g',0):.0f}g &nbsp;
        F:{meal.get('fat_g',0):.0f}g
      </div>
      <div style="font-size:.8rem;">{stars} {score}/10</div>
    </div>
  </div>
</div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Charts using Streamlit native (no plotly/pandas) ──────────────────
        ch1, ch2 = st.columns(2)

        with ch1:
            st.markdown('<div class="section-title">🥧 Macro Breakdown (g)</div>', unsafe_allow_html=True)
            macro_data = {
                "Protein (g)":       [round(st.session_state.daily_protein, 1)],
                "Carbohydrates (g)": [round(st.session_state.daily_carbs, 1)],
                "Fat (g)":           [round(st.session_state.daily_fat, 1)],
            }
            st.bar_chart(macro_data, use_container_width=True, height=260)

        with ch2:
            st.markdown('<div class="section-title">📊 Calories by Meal</div>', unsafe_allow_html=True)
            cal_data = {
                m.get("food_items",["Meal"])[0][:20] + f" ({m.get('time','')})":
                    [round(float(m.get("total_calories", 0)), 0)]
                for m in st.session_state.meal_log
            }
            st.bar_chart(cal_data, use_container_width=True, height=260)

        # ── Summary table ─────────────────────────────────────────────────────
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="section-title">📄 Summary Table</div>', unsafe_allow_html=True)
        hdr = "| # | Meal | Calories | Protein | Carbs | Fat | Score |"
        sep = "|---|------|----------|---------|-------|-----|-------|"
        rows = []
        for i, m in enumerate(st.session_state.meal_log, 1):
            name = ", ".join(m.get("food_items", ["?"])[:2])
            rows.append(
                f"| {i} | {name} | {m.get('total_calories',0):.0f} kcal "
                f"| {m.get('protein_g',0):.0f}g "
                f"| {m.get('carbs_g',0):.0f}g "
                f"| {m.get('fat_g',0):.0f}g "
                f"| {m.get('health_score',5)}/10 |"
            )
        st.markdown("\n".join([hdr, sep] + rows))

        # ── Export CSV ────────────────────────────────────────────────────────
        st.markdown("<br>", unsafe_allow_html=True)
        st.download_button(
            "⬇️ Export Meal Log (CSV)",
            data=meals_to_csv(),
            file_name="diet_log.csv",
            mime="text/csv",
        )

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — AI Diet Coach
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">🤖 Personal AI Diet Coach</div>', unsafe_allow_html=True)

    if st.button("🔮 Get Personalised Diet Advice", key="btn_advice"):
        goals = {
            "calories": st.session_state.goal_calories,
            "protein":  st.session_state.goal_protein,
            "carbs":    st.session_state.goal_carbs,
            "fat":      st.session_state.goal_fat,
        }
        with st.spinner("🤖 Gemini is crafting your personalised advice…"):
            advice = get_diet_advice(st.session_state.meal_log, goals)
        st.markdown(f'<div class="feedback-box">{advice}</div>', unsafe_allow_html=True)
        st.session_state.feedback_history.append({
            "time": datetime.datetime.now().strftime("%I:%M %p"),
            "advice": advice,
        })

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-title">💬 Ask a Nutrition Question</div>', unsafe_allow_html=True)
    user_q = st.text_input(
        "Ask anything about diet, nutrition, or health…",
        placeholder="e.g. How much protein do I need post-workout?",
    )
    if st.button("Ask AI 🚀", key="btn_ask"):
        if user_q.strip():
            with st.spinner("Thinking…"):
                ans = _generate([
                    f"You are a certified nutritionist. Answer concisely and accurately: {user_q}"
                ])
            st.markdown(f'<div class="feedback-box">{ans}</div>', unsafe_allow_html=True)

    if st.session_state.feedback_history:
        st.markdown("<br>", unsafe_allow_html=True)
        with st.expander("📜 Previous AI Advice"):
            for fb in reversed(st.session_state.feedback_history[-5:]):
                st.markdown(
                    f'<div class="meal-row"><strong>{fb["time"]}</strong><br>{fb["advice"]}</div>',
                    unsafe_allow_html=True,
                )

    st.markdown("</div>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — Recipe Ideas
# ══════════════════════════════════════════════════════════════════════════════
with tab5:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">🍳 AI Recipe Suggestions</div>', unsafe_allow_html=True)

    rc1, rc2 = st.columns(2)
    with rc1:
        ingredients = st.text_area(
            "Available Ingredients",
            placeholder="e.g. chicken breast, broccoli, olive oil, garlic, lemon",
            height=120,
        )
    with rc2:
        dietary_pref = st.selectbox("Dietary Preference", [
            "No restrictions","Vegetarian","Vegan","Keto",
            "Paleo","Gluten-Free","Dairy-Free","Low-Carb","High-Protein",
        ])
        calorie_target = st.slider("Target Calories per Serving (kcal)", 200, 1000, 500, 50)

    if st.button("🍳 Generate Recipes", key="btn_recipes"):
        if ingredients.strip():
            with st.spinner("🤖 Creating healthy recipes…"):
                recipes = get_recipe_suggestions(
                    ingredients,
                    f"{dietary_pref}, ~{calorie_target} kcal per serving",
                )
            st.markdown(f'<div class="feedback-box">{recipes}</div>', unsafe_allow_html=True)
        else:
            st.markdown(
                '<div class="warning-box">⚠️ Please enter some ingredients first.</div>',
                unsafe_allow_html=True,
            )

    st.markdown("</div>", unsafe_allow_html=True)

# ─── Footer ───────────────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center;padding:2.5rem 0 1rem;color:rgba(255,255,255,0.3);font-size:.8rem;">
  <div style="border-top:1px solid rgba(255,255,255,0.08);padding-top:1.2rem;">
    🥗 <strong style="color:rgba(255,255,255,0.5);">Multimodal Diet Tracker</strong> &nbsp;·&nbsp;
    Powered by <strong style="color:#a78bfa;">Google Gemini AI</strong> &nbsp;·&nbsp;
    Built with ❤️ using Streamlit
  </div>
</div>
""", unsafe_allow_html=True)
