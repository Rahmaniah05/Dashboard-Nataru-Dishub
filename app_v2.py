import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import gspread
from google.oauth2.service_account import Credentials

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="Info Pergerakan Nataru — Dishub Aceh (V2)",
    page_icon="🚦",
    layout="wide"
)

SHEET_DARAT_ID = "1qswWMmqKDFF-EXifrB70soPHsfOO3NFdqTIgiwN8kVo"
SHEET_LAUT_ID = "1lkMLuR2-dJvlwFbPm9CDBWD3qYsQ252YS-tlAaXe13g"
SHEET_TOL_ID = "1OaqhqOu3jCdRGWZhC0gkQ9nkkVdu_bJOWNEjI8Pzh3s"

# ==========================================
# 2. CUSTOM CSS
# ==========================================
st.markdown("""
<style>
    .stApp { background-color: #f4f7fb; }
    .header-banner {
        background: linear-gradient(135deg, #0b2e59 0%, #0d6efd 100%);
        color: white; padding: 24px 28px; border-radius: 16px;
        box-shadow: 0 4px 18px rgba(11, 46, 89, 0.16); margin-bottom: 18px;
    }
    .header-title { font-size: 26px; font-weight: 800; margin: 0; }
    .header-sub { font-size: 14px; opacity: 0.92; margin: 6px 0 0 0; }
    .update-pill {
        display: inline-block; background: rgba(255,255,255,0.18);
        padding: 4px 12px; border-radius: 20px; font-size: 12px;
        margin-top: 10px; font-weight: 600;
    }
    .status-box {
        padding: 16px 22px; border-radius: 14px; margin-bottom: 18px;
        display: flex; align-items: center; justify-content: space-between;
        box-shadow: 0 2px 10px rgba(0,0,0,0.04);
    }
    .status-lancar { background: #ecfdf5; border-left: 6px solid #10b981; color: #065f46; }
    .status-ramai { background: #fffbeb; border-left: 6px solid #f59e0b; color: #92400e; }
    .status-padat { background: #fef2f2; border-left: 6px solid #ef4444; color: #991b1b; }
    .status-title { font-size: 18px; font-weight: 800; margin: 0; }
    .status-desc { font-size: 13px; margin: 4px 0 0 0; opacity: 0.9; }
    .kpi-card {
        background: white; padding: 18px 20px; border-radius: 14px;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05); border-top: 4px solid #0d6efd;
        margin-bottom: 16px;
    }
    .kpi-label { font-size: 12px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
    .kpi-value { font-size: 27px; font-weight: 800; color: #0b2e59; margin: 6px 0 4px 0; }
    .kpi-badge-up { display: inline-block; background: #dcfce7; color: #166534; padding: 3px 8px; border-radius: 20px; font-size: 12px; font-weight: 700; }
    .kpi-badge-down { display: inline-block; background: #fee2e2; color: #991b1b; padding: 3px 8px; border-radius: 20px; font-size: 12px; font-weight: 700; }
    .kpi-badge-neutral { display: inline-block; background: #f1f5f9; color: #475569; padding: 3px 8px; border-radius: 20px; font-size: 12px; font-weight: 600; }
    .chart-box {
        background: white; padding: 16px 20px 10px 20px; border-radius: 16px;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05); margin-bottom: 16px;
    }
    .chart-title { font-size: 16px; font-weight: 800; color: #0b2e59; margin-bottom: 8px; }
    .legend-kal { font-size: 12px; color: #475569; margin-bottom: 10px; }
    .insight-box {
        background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 14px;
        padding: 16px 20px; margin-bottom: 16px; color: #1e3a8a;
    }
    .contact-card {
        background: white; border-radius: 12px; padding: 14px 16px;
        border: 1px solid #e2e8f0; text-align: center;
    }
    .contact-name { font-size: 12px; font-weight: 700; color: #64748b; text-transform: uppercase; }
    .contact-num { font-size: 18px; font-weight: 800; color: #0b2e59; margin-top: 4px; }
    div.row-widget.stRadio > div { flex-direction: row; gap: 10px; }
    div.row-widget.stRadio > div > label {
        background: white; padding: 8px 18px; border-radius: 10px;
        border: 1px solid #cbd5e1; font-weight: 600; color: #0b2e59;
    }
    div.stButton > button {
        width: 100%; border-radius: 10px; border: 1px solid #e2e8f0;
        background: white; color: #0b2e59; font-weight: 700; font-size: 11px;
        padding: 6px 2px; line-height: 1.3;
    }
    div.stButton > button:hover { border-color: #0d6efd; color: #0d6efd; background: #eff6ff; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. KONEKSI GOOGLE SHEETS (CACHE 5 MENIT)
# ==========================================
@st.cache_resource
def get_gspread_client():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets.readonly",
        "https://www.googleapis.com/auth/drive.readonly",
    ]
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=scopes
    )
    return gspread.authorize(creds)

@st.cache_data(ttl=300)
def read_gsheet(sheet_id, tab_name):
    client = get_gspread_client()
    ws = client.open_by_key(sheet_id).worksheet(tab_name)
    data = ws.get_all_values()
    if not data:
        return pd.DataFrame()
    return pd.DataFrame(data[1:], columns=data[0])

def clean_num(series):
    s = series.astype(str).str.strip().str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(s, errors="coerce").fillna(0)

def assign_nataru_label(dt):
    if pd.isna(dt):
        return None, None
    y, m, d = dt.year, dt.month, dt.day
    if m == 12 and d >= 18:
        return f"{y}/{y+1}", (dt.normalize() - pd.Timestamp(y, 12, 25)).days
    elif m == 1 and d <= 6:
        return f"{y-1}/{y}", (dt.normalize() - pd.Timestamp(y - 1, 12, 25)).days
    return None, None

def format_h(h):
    return "H" if h == 0 else f"H{h:+d}"

def fmt_id(val):
    return f"{val:,.0f}".replace(",", ".")

def process_darat():
    df = read_gsheet(SHEET_DARAT_ID, "Form Responses 1")
    df["dt"] = pd.to_datetime(df.get("Tanggal", pd.Series(dtype=str)), dayfirst=True, errors="coerce").fillna(
        pd.to_datetime(df.get("Timestamp", pd.Series(dtype=str)), dayfirst=True, errors="coerce")
    )
    df = df.dropna(subset=["dt"]).copy()
    last_dt = df["dt"].max() if not df.empty else None
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Berangkat"] = clean_num(df["Jumlah Penumpang Berangkat"])
    df["Datang"] = clean_num(df["Jumlah Penumpang Datang"])
    df["Total"] = df["Berangkat"] + df["Datang"]
    daily = df.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    loc = df.groupby(["Periode", "Lokasi Terminal"], as_index=False)["Total"].sum()
    return daily, loc, last_dt

def process_laut():
    df = read_gsheet(SHEET_LAUT_ID, "Data Manifes")
    df["dt"] = pd.to_datetime(df["Timestamp"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["dt"]).copy()
    last_dt = df["dt"].max() if not df.empty else None
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Total"] = clean_num(df["JUMLAH PENUMPANG"])
    df["Datang"] = clean_num(df["KEDATANGAN BALOHAN"])
    df["Berangkat"] = clean_num(df["KEBERANGKATAN BALOHAN"])
    daily = df.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    loc = df.groupby(["Periode", "NAMA KAPAL"], as_index=False)["Total"].sum()
    return daily, loc, last_dt

def process_tol():
    df = read_gsheet(SHEET_TOL_ID, "Form Responses 1")
    df["dt"] = pd.to_datetime(df["Cap waktu"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["dt"]).copy()
    last_dt = df["dt"].max() if not df.empty else None
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    gerbang_cols = [c for c in df.columns if "Gerbang" in c]
    for c in gerbang_cols:
        df[c] = clean_num(df[c])
    df["Total"] = clean_num(df["Total"]) if "Total" in df.columns else df[gerbang_cols].sum(axis=1)
    daily = df.groupby(["Periode", "H"], as_index=False)["Total"].sum()
    loc_list = []
    for p, grp in df.groupby("Periode"):
        s = grp[gerbang_cols].sum().reset_index()
        s.columns = ["Gerbang", "Total"]
        s["Periode"] = p
        loc_list.append(s)
    loc = pd.concat(loc_list, ignore_index=True) if loc_list else pd.DataFrame(columns=["Periode", "Gerbang", "Total"])
    return daily, loc, last_dt

with st.sidebar:
    st.markdown("### ℹ️ Tentang Dashboard")
    st.caption("Versi 2 — Dilengkapi kalender interaktif H-7 s.d. H+12 dengan tanda kepadatan otomatis agar mudah dipahami masyarakat.")
    if st.button("🔄 Perbarui Data Sekarang"):
        st.cache_data.clear()
        st.rerun()

darat_daily, darat_loc, darat_last = process_darat()
laut_daily, laut_loc, laut_last = process_laut()
tol_daily, tol_loc, tol_last = process_tol()

# ==========================================
# 4. PILIH MODA & PERIODE
# ==========================================
col_m, col_p = st.columns([2.2, 1])
with col_m:
