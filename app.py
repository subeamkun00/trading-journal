import streamlit as st
import pandas as pd
from datetime import datetime
import calendar
from supabase import create_client, Client

# ---------------- CONFIG ----------------
st.set_page_config(page_title="Trading Journal Pro", layout="wide")

# ---------------- SUPABASE ----------------
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------------- LOGIN ----------------
st.sidebar.title("🔐 Login")
user = st.sidebar.text_input("Username")

if not user:
    st.warning("กรุณาใส่ Username ก่อนใช้งาน")
    st.stop()

# ---------------- TITLE ----------------
st.title("📊 Trading Journal PRO")

# ---------------- LOAD DATA ----------------
response = supabase.table("trades").select("*").eq("user_id", user).execute()
data = response.data

df = pd.DataFrame(data) if data else pd.DataFrame()

# ---------------- CALC BALANCE ----------------
START_BALANCE = 1000

if not df.empty:
    balance = START_BALANCE + df["pnl"].sum()
else:
    balance = START_BALANCE

# ---------------- TOP RIGHT ----------------
col_left, col_right = st.columns([3,1])

with col_right:
    st.metric("💵 Balance", f"{balance:.2f} $")

# ---------------- INPUT ----------------
st.subheader("➕ เพิ่มรายการเทรด")

col1, col2, col3 = st.columns(3)

with col1:
    pair = st.selectbox("คู่เงิน", ["XAUUSD", "EURUSD", "BTCUSD"])
    order_type = st.radio("ประเภท", ["Buy", "Sell"])
    lot = st.number_input("Lot", min_value=0.01, value=0.01)

with col2:
    entry = st.number_input("Entry Price", value=2000.0)
    exit_price = st.number_input("Exit Price", value=2005.0)

with col3:
    tp = st.number_input("Take Profit", value=2010.0)
    sl = st.number_input("Stop Loss", value=1990.0)

reason = st.text_area("เหตุผลที่เข้าเทรด")

# ---------------- CALC FUNCTION ----------------
def calc_pnl(pair, order_type, lot, entry, exit_price):
    if order_type == "Buy":
        diff = exit_price - entry
    else:
        diff = entry - exit_price

    if pair == "XAUUSD":
        return diff * lot * 100
    else:
        return diff * lot * 10000

# ---------------- SAVE ----------------
if st.button("✅ บันทึก"):
    pnl = calc_pnl(pair, order_type, lot, entry, exit_price)

    supabase.table("trades").insert({
        "user_id": user,
        "time": str(datetime.now()),
        "pair": pair,
        "type": order_type,
        "lot": lot,
        "entry": entry,
        "exit": exit_price,
        "tp": tp,
        "sl": sl,
        "reason": reason,
        "pnl": pnl
    }).execute()

    st.success(f"{order_type} | PnL = {pnl:.2f} $")
    st.rerun()

# ---------------- DISPLAY ----------------
st.subheader("📅 ประวัติการเทรด")

if not df.empty:
    df["time"] = pd.to_datetime(df["time"])
    df["date"] = df["time"].dt.date

    today = datetime.now().date()
    today_pnl = df[df["date"] == today]["pnl"].sum()

    st.metric("💰 กำไรวันนี้", f"{today_pnl:.2f} $")

    def color_pnl(val):
        if val > 0:
            return "color: green"
        elif val < 0:
            return "color: red"
        return ""

    st.dataframe(df.style.applymap(color_pnl, subset=["pnl"]), use_container_width=True)

    # ---------------- CALENDAR ----------------
    st.subheader("📅 Calendar PnL")

    daily = df.groupby("date")["pnl"].sum().reset_index()
    daily["date"] = pd.to_datetime(daily["date"])

    selected_month = st.selectbox(
        "เลือกเดือน",
        sorted(daily["date"].dt.month.unique())
    )

    selected_year = st.selectbox(
        "เลือกปี",
        sorted(daily["date"].dt.year.unique())
    )

    cal = calendar.monthcalendar(selected_year, selected_month)

    pnl_map = {
        row["date"].day: row["pnl"]
        for _, row in daily[
            (daily["date"].dt.month == selected_month) &
            (daily["date"].dt.year == selected_year)
        ].iterrows()
    }

    for week in cal:
        cols = st.columns(7)

        for i, day in enumerate(week):
            with cols[i]:
                if day == 0:
                    st.write("")
                else:
                    pnl = pnl_map.get(day, 0)

                    if pnl > 0:
                        color = "#0f5132"
                    elif pnl < 0:
                        color = "#842029"
                    else:
                        color = "#1e1e1e"

                    st.markdown(f"""
                    <div style="
                        background:{color};
                        height:110px;
                        border-radius:15px;
                        padding:10px;
                        display:flex;
                        flex-direction:column;
                        justify-content:space-between;
                        align-items:center;
                        color:white;
                    ">
                        <div style="font-size:20px; font-weight:bold;">
                            {day}
                        </div>
                        <div style="font-size:14px;">
                            {pnl:.2f} $
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

else:
    st.info("ยังไม่มีข้อมูลเทรด")
