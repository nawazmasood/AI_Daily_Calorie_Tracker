"""
Daily Calorie Tracker for Pakistani meals
Streamlit UI + free Groq model (optional AI helpers)
"""

import json
import os
import uuid
from datetime import date, timedelta

import pandas as pd
import streamlit as st
from groq import Groq

# ---------------------------------------------------------------
# 1. SETTINGS
# ---------------------------------------------------------------
DATA_FILE = "data.json"
GROQ_MODEL = "openai/gpt-oss-120b"  # if Groq retires it, pick a new one at console.groq.com/docs/models

MEALS = ["Breakfast", "Lunch", "Dinner", "Snacks"]

ACTIVITY = {
    "Sedentary (little or no exercise)": 1.2,
    "Light (exercise 1-3 days a week)": 1.375,
    "Moderate (exercise 3-5 days a week)": 1.55,
    "Active (exercise 6-7 days a week)": 1.725,
    "Very active (hard daily exercise or physical job)": 1.9,
}

GOALS = {"Maintain": 0, "Gradual loss": -500, "Gradual gain": 300}

SAFE_MIN = {"Male": 1500, "Female": 1200}  # never set a target below these

# ---------------------------------------------------------------
# 2. FOOD DATABASE  (average home-cooked values per portion)
# name: (portion, grams, kcal, protein g, carbs g, fat g)
# ---------------------------------------------------------------
FOODS = {
    # Breads
    "Roti / chapati (whole wheat)": ("1 medium", 40, 120, 4, 24, 1),
    "Paratha (plain)": ("1 medium", 80, 265, 5, 32, 13),
    "Aloo paratha": ("1 medium", 120, 300, 6, 40, 13),
    "Naan": ("1 piece", 90, 260, 8, 45, 5),
    "Puri": ("1 piece", 30, 110, 2, 12, 6),
    "Bread slice": ("1 slice", 30, 80, 3, 14, 1),
    "Rusk (papay)": ("2 pieces", 30, 125, 3, 20, 4),
    # Rice
    "Plain boiled rice (chawal)": ("1 cup cooked", 160, 205, 4, 45, 0.5),
    "Chicken biryani": ("1 plate", 250, 445, 20, 55, 16),
    "Chicken pulao": ("1 plate", 250, 400, 18, 52, 13),
    "Kheer": ("1 small bowl", 150, 230, 6, 35, 7),
    # Daal & beans
    "Daal chana": ("1 bowl", 200, 230, 11, 30, 7),
    "Daal masoor": ("1 bowl", 200, 200, 11, 26, 6),
    "Daal mash": ("1 bowl", 200, 240, 12, 26, 10),
    "Chana masala (cholay)": ("1 bowl", 200, 280, 12, 36, 10),
    "Lobia / rajma": ("1 bowl", 200, 250, 13, 33, 7),
    # Meat & salan
    "Chicken salan": ("1 bowl", 200, 300, 25, 8, 19),
    "Chicken karahi": ("1 bowl", 200, 380, 28, 6, 27),
    "Mutton salan": ("1 bowl", 200, 400, 26, 6, 30),
    "Aloo gosht": ("1 bowl", 250, 375, 22, 20, 23),
    "Qeema (beef)": ("1 bowl", 150, 330, 22, 6, 24),
    "Nihari": ("1 bowl", 250, 450, 30, 10, 32),
    "Haleem": ("1 bowl", 250, 400, 24, 35, 18),
    "Chicken tikka": ("1 leg piece", 150, 250, 32, 3, 12),
    "Seekh kabab": ("1 piece", 50, 140, 9, 2, 11),
    "Shami kabab": ("1 piece", 50, 130, 7, 7, 8),
    "Fried fish": ("1 piece", 100, 230, 20, 8, 13),
    "Boiled egg": ("1 large", 50, 78, 6, 0.6, 5),
    "Fried egg / omelette": ("1 egg", 60, 120, 7, 1, 10),
    # Vegetables
    "Aloo sabzi": ("1 bowl", 150, 180, 3, 22, 9),
    "Mixed vegetable sabzi": ("1 bowl", 150, 150, 4, 14, 9),
    "Saag": ("1 bowl", 150, 160, 5, 10, 11),
    "Bhindi masala": ("1 bowl", 150, 170, 3, 12, 12),
    "Kachumber salad": ("1 plate", 150, 35, 1.5, 7, 0.3),
    # Dairy & drinks
    "Dahi (plain yogurt)": ("1 cup", 245, 150, 8, 11, 8),
    "Raita": ("1 small bowl", 100, 60, 3, 5, 3),
    "Lassi (sweet)": ("1 glass", 250, 220, 8, 32, 7),
    "Chai (milk + sugar)": ("1 cup", 150, 90, 3, 12, 3),
    "Milk (full cream)": ("1 glass", 250, 160, 8, 12, 9),
    "Soft drink (cola)": ("1 can", 330, 140, 0, 35, 0),
    # Snacks & sweets
    "Samosa (aloo)": ("1 piece", 60, 250, 4, 25, 15),
    "Pakora": ("4 pieces", 80, 230, 6, 20, 14),
    "Chana chaat": ("1 plate", 200, 250, 10, 40, 6),
    "Dahi bhallay": ("1 plate", 200, 280, 9, 40, 9),
    "Suji halwa": ("1 small bowl", 100, 330, 4, 45, 15),
    "Gulab jamun": ("1 piece", 40, 150, 2, 20, 7),
    "Jalebi": ("2 pieces", 50, 190, 1, 30, 7),
    "Mixed nuts": ("1 handful", 28, 170, 5, 6, 15),
    # Fruit
    "Banana": ("1 medium", 118, 105, 1.3, 27, 0.4),
    "Apple": ("1 medium", 180, 95, 0.5, 25, 0.3),
    "Mango": ("1 cup sliced", 165, 100, 1.4, 25, 0.6),
    "Kinnow / orange": ("1 medium", 130, 60, 1.2, 15, 0.2),
    "Dates (khajoor)": ("3 pieces", 24, 70, 0.6, 18, 0.1),
    # Fats & sugar
    "Ghee / butter": ("1 tbsp", 14, 125, 0, 0, 14),
    "Cooking oil": ("1 tbsp", 14, 120, 0, 0, 14),
    "Sugar": ("1 tsp", 4, 16, 0, 4, 0),
}

CUSTOM_DEFAULTS = {
    "cf_name": "", "cf_portion": "1 serving", "cf_grams": 100.0, "cf_kcal": 0.0,
    "cf_protein": 0.0, "cf_carbs": 0.0, "cf_fat": 0.0,
}


# ---------------------------------------------------------------
# 3. SAVING & LOADING DATA
# ---------------------------------------------------------------
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            pass
    return {"profile": {}, "custom_foods": [], "log": {}, "dark": False}


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(st.session_state.data, f, indent=2)


def all_foods(data):
    """Built-in foods + the user's own foods, in one dictionary."""
    foods = {}
    for name, (portion, grams, kcal, p, c, f) in FOODS.items():
        foods[name] = {"portion": portion, "grams": grams, "kcal": kcal,
                       "protein": p, "carbs": c, "fat": f}
    for item in data["custom_foods"]:
        foods[f"{item['name']} (my food)"] = item
    return foods


# ---------------------------------------------------------------
# 4. CALCULATIONS
# ---------------------------------------------------------------
def calc_target(p):
    """Returns (target kcal or None, list of explanation lines)."""
    if p["age"] < 18:
        return None, ["Daily targets are for adults only. For under-18s, please speak to "
                      "a registered dietitian or doctor. You can still log your meals."]
    if p.get("pregnant"):
        return None, ["During pregnancy or breastfeeding your needs change, so the app "
                      "doesn't set a target. Please ask a registered dietitian. "
                      "You can still log your meals."]

    w, h, a, sex = p["weight"], p["height_cm"], p["age"], p["sex"]
    s = 5 if sex == "Male" else -161
    bmr = 10 * w + 6.25 * h - 5 * a + s
    factor = ACTIVITY[p["activity"]]
    tdee = bmr * factor
    change = GOALS[p["goal"]]
    raw = tdee + change
    minimum = SAFE_MIN[sex]
    target = max(raw, minimum)

    sign = "+" if s > 0 else "−"
    steps = [
        f"**Step 1 · Resting energy (Mifflin-St Jeor)**  \n"
        f"10 × {w:g} kg + 6.25 × {h:.1f} cm − 5 × {a} years {sign} {abs(s)} = **{bmr:.0f} kcal**",
        f"**Step 2 · Add daily activity**  \n"
        f"{bmr:.0f} × {factor} (activity factor) = **{tdee:.0f} kcal**",
        f"**Step 3 · Goal: {p['goal']}**  \n"
        f"{tdee:.0f} {change:+d} kcal = **{raw:.0f} kcal**",
    ]
    if raw < minimum:
        steps.append(f"**Step 4 · Safety check**  \n{raw:.0f} kcal is below the safe minimum of "
                     f"{minimum} kcal, so your target is set to **{minimum} kcal**.")
    else:
        steps.append(f"**Step 4 · Safety check**  \nAbove the safe minimum of {minimum} kcal ✓")
    return round(target), steps


def day_totals(entries):
    totals = {"kcal": 0, "protein": 0, "carbs": 0, "fat": 0}
    for e in entries:
        for k in totals:
            totals[k] += e[k] * e["qty"]
    return totals


# ---------------------------------------------------------------
# 5. GROQ AI HELPERS (optional)
# ---------------------------------------------------------------
def get_api_key():
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return None


def ask_groq(system, prompt):
    client = Groq(api_key=get_api_key())
    reply = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return reply.choices[0].message.content


def ai_estimate_food():
    """Button callback: ask Groq to estimate a food, then fill the form."""
    s = st.session_state
    desc = s.ai_food.strip()
    if not desc:
        s.cf_msg = ("warning", "Type a food first, e.g. 'shami kabab burger'.")
        return
    system = ("You are a nutrition assistant for Pakistani home cooking. Estimate nutrition "
              "for ONE household portion. Reply with ONLY a JSON object with keys: "
              "name, portion, grams, kcal, protein, carbs, fat. Numbers must be plain numbers.")
    try:
        text = ask_groq(system, f"Food: {desc}")
        d = json.loads(text[text.find("{"): text.rfind("}") + 1])
        s.cf_name = str(d.get("name", desc))
        s.cf_portion = str(d.get("portion", "1 serving"))
        for key in ["grams", "kcal", "protein", "carbs", "fat"]:
            s[f"cf_{key}"] = float(d.get(key, 0))
        s.cf_msg = ("info", "AI estimate added below. Please check the numbers before saving.")
    except Exception as err:
        s.cf_msg = ("error", f"Couldn't get an estimate right now ({err}). Enter values yourself.")


def save_custom_food():
    """Button callback: save the custom food form."""
    s = st.session_state
    name = s.cf_name.strip()
    if not name or s.cf_kcal <= 0:
        s.cf_msg = ("warning", "Please add a name and the calories.")
        return
    data = s.data
    data["custom_foods"] = [f for f in data["custom_foods"] if f["name"].lower() != name.lower()]
    data["custom_foods"].append({
        "name": name, "portion": s.cf_portion, "grams": s.cf_grams, "kcal": s.cf_kcal,
        "protein": s.cf_protein, "carbs": s.cf_carbs, "fat": s.cf_fat,
    })
    save_data()
    s.cf_msg = ("success", f"Saved “{name}”. You'll find it in the Food log.")
    for k, v in CUSTOM_DEFAULTS.items():
        s[k] = v


# ---------------------------------------------------------------
# 6. LOOK & FEEL (light / dark, large buttons)
# ---------------------------------------------------------------
def apply_style(dark):
    if dark:
        bg, card, text, muted, border, accent = "#14201B", "#1D2B25", "#E9F0EC", "#A9B8B0", "#2E3F37", "#4FB58A"
    else:
        bg, card, text, muted, border, accent = "#F4F7F5", "#FFFFFF", "#1E2B25", "#5B6B63", "#DCE5E0", "#1F7A55"
    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Lexend:wght@400;600&display=swap');
    html, body, .stApp p, .stApp label, .stApp input, .stApp button, .stApp textarea,
    .stApp h1, .stApp h2, .stApp h3, .stApp li {{ font-family: 'Lexend', sans-serif; }}
    .stApp {{ background: {bg}; color: {text}; }}
    [data-testid="stSidebar"] {{ background: {card}; }}
    .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp li,
    [data-testid="stMarkdownContainer"] {{ color: {text}; }}
    [data-testid="stCaptionContainer"] {{ color: {muted}; }}
    .stApp input, .stApp textarea, div[data-baseweb="select"] > div {{
        background: {card}; color: {text}; border-color: {border}; }}
    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {{
        min-height: 3.2rem; width: 100%; font-size: 1.05rem; font-weight: 600;
        border-radius: 12px; border: 1px solid {accent}; background: {accent}; color: #fff; }}
    .stButton > button:hover, .stFormSubmitButton > button:hover {{ filter: brightness(1.08); color: #fff; }}
    [data-testid="stMetric"] {{ background: {card}; border: 1px solid {border};
        border-radius: 14px; padding: 12px 16px; }}
    [data-testid="stExpander"] {{ background: {card}; border-radius: 12px; }}
    .stTabs [data-baseweb="tab"] {{ font-size: 1.05rem; padding: 10px 14px; }}
    </style>
    """, unsafe_allow_html=True)


# ---------------------------------------------------------------
# 7. APP START
# ---------------------------------------------------------------
st.set_page_config(page_title="Calorie Tracker", page_icon="🥗", layout="centered")

if "data" not in st.session_state:
    st.session_state.data = load_data()
for key, value in CUSTOM_DEFAULTS.items():
    st.session_state.setdefault(key, value)

data = st.session_state.data
profile = data["profile"]
ai_ready = get_api_key() is not None

# Sidebar: theme + backup
with st.sidebar:
    dark = st.toggle("🌙 Dark mode", value=data.get("dark", False))
    if dark != data.get("dark", False):
        data["dark"] = dark
        save_data()
    st.divider()
    st.subheader("Backup")
    st.caption("Download a backup now and then. You can restore it any time.")
    st.download_button("⬇️ Download backup", json.dumps(data, indent=2),
                       file_name="calorie_tracker_backup.json", mime="application/json")
    upload = st.file_uploader("Restore from backup", type="json")
    if upload and st.button("♻️ Restore"):
        try:
            restored = json.load(upload)
            if {"profile", "custom_foods", "log"} <= restored.keys():
                st.session_state.data = restored
                save_data()
                st.rerun()
            else:
                st.error("This file isn't a calorie tracker backup.")
        except json.JSONDecodeError:
            st.error("This file couldn't be read.")

apply_style(data.get("dark", False))

st.title("🥗 Daily Calorie Tracker")
st.caption("Pakistani meals in everyday portions. Values are averages; home recipes vary.")

target, steps = calc_target(profile) if profile else (None, [])

tab_dash, tab_log, tab_foods, tab_profile = st.tabs(
    ["📊 Today", "🍽️ Food log", "🥘 Foods", "👤 Profile"])

# ---------------------------------------------------------------
# TAB: DASHBOARD
# ---------------------------------------------------------------
with tab_dash:
    today_entries = data["log"].get(date.today().isoformat(), [])
    t = day_totals(today_entries)

    if not profile:
        st.info("Start by filling in your **Profile** tab to get a daily target.")

    c1, c2, c3 = st.columns(3)
    c1.metric("Eaten", f"{t['kcal']:.0f} kcal")
    if target:
        remaining = target - t["kcal"]
        c2.metric("Target", f"{target} kcal")
        c3.metric("Remaining" if remaining >= 0 else "Above target", f"{abs(remaining):.0f} kcal")
        st.progress(min(t["kcal"] / target, 1.0))
        if remaining < 0:
            st.caption("A little above today's target, and that's okay. "
                       "Progress comes from the overall pattern, not one day.")
    elif profile:
        st.info(steps[0])

    st.subheader("Macros today")
    m1, m2, m3 = st.columns(3)
    m1.metric("Protein", f"{t['protein']:.0f} g")
    m2.metric("Carbs", f"{t['carbs']:.0f} g")
    m3.metric("Fat", f"{t['fat']:.0f} g")
    if t["kcal"] > 0:
        pct = lambda grams, per_g: round(grams * per_g / t["kcal"] * 100)
        st.caption(f"Share of calories: protein {pct(t['protein'], 4)}% · "
                   f"carbs {pct(t['carbs'], 4)}% · fat {pct(t['fat'], 9)}%  "
                   f"(protein & carbs = 4 kcal/g, fat = 9 kcal/g)")

    st.subheader("Last 7 days")
    days = [date.today() - timedelta(days=i) for i in range(6, -1, -1)]
    eaten = [day_totals(data["log"].get(d.isoformat(), []))["kcal"] for d in days]
    chart = {"Eaten": eaten}
    if target:
        chart["Target"] = [target] * 7
    st.line_chart(pd.DataFrame(chart, index=pd.to_datetime(days)))
    logged = [e for e in eaten if e > 0]
    if logged:
        st.caption(f"Average on days you logged: {sum(logged) / len(logged):.0f} kcal")

    if ai_ready and today_entries:
        if st.button("💡 Get a friendly tip"):
            foods_today = ", ".join(f"{e['qty']:g} × {e['name']}" for e in today_entries)
            system = ("You are a kind, supportive nutrition helper for Pakistani adults. "
                      "Give 3 short, practical tips using local foods. Never use shaming "
                      "or judgemental words. No medical advice. Never suggest eating below "
                      "the target.")
            prompt = (f"Goal: {profile.get('goal', 'not set')}. Target: {target or 'not set'} kcal. "
                      f"Eaten today: {t['kcal']:.0f} kcal, protein {t['protein']:.0f} g, "
                      f"carbs {t['carbs']:.0f} g, fat {t['fat']:.0f} g. Foods: {foods_today}.")
            with st.spinner("Thinking..."):
                try:
                    st.session_state.tip = ask_groq(system, prompt)
                except Exception as err:
                    st.session_state.tip = f"Tips aren't available right now ({err})."
        if "tip" in st.session_state:
            st.info(st.session_state.tip)

# ---------------------------------------------------------------
# TAB: FOOD LOG
# ---------------------------------------------------------------
with tab_log:
    log_day = st.date_input("Day", value=date.today(), max_value=date.today())
    day_key = log_day.isoformat()
    foods = all_foods(data)

    with st.form("add_food", clear_on_submit=True):
        st.subheader("Add food")
        meal = st.selectbox("Meal", MEALS)
        name = st.selectbox("Food", list(foods),
                            format_func=lambda n: f"{n} · {foods[n]['portion']} · {foods[n]['kcal']:g} kcal")
        qty = st.number_input("How many portions?", min_value=0.5, max_value=20.0, value=1.0, step=0.5)
        if st.form_submit_button("➕ Add to log"):
            f = foods[name]
            data["log"].setdefault(day_key, []).append({
                "id": uuid.uuid4().hex[:8], "meal": meal, "name": name, "qty": qty,
                **{k: f[k] for k in ["portion", "grams", "kcal", "protein", "carbs", "fat"]},
            })
            save_data()
            st.session_state.added_msg = f"Added {qty:g} × {name} to {meal}."
            st.rerun()  # refresh so the Today tab updates straight away

    if "added_msg" in st.session_state:
        st.success(st.session_state.pop("added_msg"))

    entries = data["log"].get(day_key, [])
    st.metric("Total for this day", f"{day_totals(entries)['kcal']:.0f} kcal")

    for m in MEALS:
        items = [e for e in entries if e["meal"] == m]
        st.subheader(f"{m} · {sum(e['kcal'] * e['qty'] for e in items):.0f} kcal")
        if not items:
            st.caption("Nothing added yet.")
        for e in items:
            label = f"{e['name']} · {e['qty']:g} × {e['portion']} · {e['kcal'] * e['qty']:.0f} kcal"
            with st.expander(label):
                c1, c2 = st.columns(2)
                new_meal = c1.selectbox("Meal", MEALS, index=MEALS.index(e["meal"]), key=f"m_{e['id']}")
                new_qty = c2.number_input("Portions", 0.5, 20.0, float(e["qty"]), 0.5, key=f"q_{e['id']}")
                b1, b2 = st.columns(2)
                if b1.button("💾 Save changes", key=f"s_{e['id']}"):
                    e["meal"], e["qty"] = new_meal, new_qty
                    save_data()
                    st.rerun()
                if b2.button("🗑️ Delete", key=f"d_{e['id']}"):
                    entries.remove(e)
                    save_data()
                    st.rerun()

# ---------------------------------------------------------------
# TAB: FOODS (database + custom foods)
# ---------------------------------------------------------------
with tab_foods:
    st.subheader("Add your own food")

    if ai_ready:
        st.text_input("Not sure of the numbers? Describe the food and let AI estimate",
                      key="ai_food", placeholder="e.g. 1 plate chicken haleem")
        st.button("✨ Estimate with AI", on_click=ai_estimate_food)

    if "cf_msg" in st.session_state:
        kind, msg = st.session_state.pop("cf_msg")
        getattr(st, kind)(msg)

    with st.form("custom_food"):
        c1, c2 = st.columns(2)
        c1.text_input("Food name", key="cf_name")
        c2.text_input("Portion (e.g. 1 bowl)", key="cf_portion")
        c1.number_input("Grams per portion", min_value=0.0, step=5.0, key="cf_grams")
        c2.number_input("Calories (kcal)", min_value=0.0, step=5.0, key="cf_kcal")
        c3, c4, c5 = st.columns(3)
        c3.number_input("Protein (g)", min_value=0.0, step=0.5, key="cf_protein")
        c4.number_input("Carbs (g)", min_value=0.0, step=0.5, key="cf_carbs")
        c5.number_input("Fat (g)", min_value=0.0, step=0.5, key="cf_fat")
        st.form_submit_button("💾 Save food", on_click=save_custom_food)

    if data["custom_foods"]:
        st.subheader("My foods")
        for i, item in enumerate(data["custom_foods"]):
            c1, c2 = st.columns([4, 1])
            c1.write(f"**{item['name']}** · {item['portion']} · {item['kcal']:g} kcal")
            if c2.button("🗑️", key=f"del_cf_{i}"):
                data["custom_foods"].pop(i)
                save_data()
                st.rerun()

    st.subheader("Food list")
    search = st.text_input("Search foods", placeholder="e.g. daal")
    table = pd.DataFrame([{"Food": n, "Portion": f["portion"], "Grams": f["grams"], "kcal": f["kcal"],
                           "Protein g": f["protein"], "Carbs g": f["carbs"], "Fat g": f["fat"]}
                          for n, f in all_foods(data).items()])
    if search:
        table = table[table["Food"].str.contains(search, case=False)]
    st.dataframe(table, hide_index=True)

# ---------------------------------------------------------------
# TAB: PROFILE
# ---------------------------------------------------------------
with tab_profile:
    with st.form("profile"):
        st.subheader("Your details")
        c1, c2 = st.columns(2)
        age = c1.number_input("Age (years)", 10, 100, int(profile.get("age", 30)))
        sex = c2.selectbox("Sex", ["Female", "Male"],
                           index=["Female", "Male"].index(profile.get("sex", "Female")))
        c3, c4 = st.columns(2)
        h_unit = c3.radio("Height unit", ["cm", "inch"], horizontal=True,
                          index=["cm", "inch"].index(profile.get("height_unit", "cm")))
        h_value = c4.number_input("Height", 40.0, 250.0, float(profile.get("height_value", 160.0)), 0.5)
        weight = st.number_input("Weight (kg)", 30.0, 250.0, float(profile.get("weight", 65.0)), 0.5)
        activity = st.selectbox("Activity level", list(ACTIVITY),
                                index=list(ACTIVITY).index(profile.get("activity", list(ACTIVITY)[0])))
        goal = st.radio("Goal", list(GOALS), horizontal=True,
                        index=list(GOALS).index(profile.get("goal", "Maintain")))
        pregnant = st.checkbox("I am pregnant or breastfeeding", value=profile.get("pregnant", False))

        if st.form_submit_button("💾 Save profile"):
            height_cm = h_value * 2.54 if h_unit == "inch" else h_value
            data["profile"] = {
                "age": int(age), "sex": sex, "height_unit": h_unit, "height_value": h_value,
                "height_cm": round(height_cm, 1), "weight": weight, "activity": activity,
                "goal": goal, "pregnant": pregnant,
            }
            save_data()
            st.rerun()

    if profile:
        st.subheader("How your target is worked out")
        for line in steps:
            st.markdown(line)
        if target:
            st.success(f"Your daily target: **{target} kcal**")
            st.caption("Gradual loss = 500 kcal less per day (about 0.5 kg a week). "
                       "Gradual gain = 300 kcal more per day. This is a general estimate, "
                       "not medical advice.")
