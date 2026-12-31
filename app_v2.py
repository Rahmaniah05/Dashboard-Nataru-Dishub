import base64
import re
from pathlib import Path

import gspread
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from google.oauth2.service_account import Credentials

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="Informasi Arus Libur Tahun Baru 2026 — Dishub Aceh",
    page_icon="🚦",
    layout="wide"
)

SHEET_DARAT_ID = "1qswWMmqKDFF-EXifrB70soPHsfOO3NFdqTIgiwN8kVo"
SHEET_LAUT_ID = "1lkMLuR2-dJvlwFbPm9CDBWD3qYsQ252YS-tlAaXe13g"
SHEET_TOL_ID = "1OaqhqOu3jCdRGWZhC0gkQ9nkkVdu_bJOWNEjI8Pzh3s"

# ==========================================
# 2. CUSTOM CSS (FINAL — RAPI, LEGA & SEIMBANG)
# ==========================================
st.markdown("""
<style>
    .stApp { background-color: #eef2f6; }
    header[data-testid="stHeader"] { display: none; }
    footer { display: none; }

    .block-container {
        padding: 0.5rem 0.9rem 0.4rem 0.9rem !important;
        max-width: 100% !important;
    }
    div[data-testid="stVerticalBlock"] { gap: 0.55rem !important; }
    div[data-testid="stHorizontalBlock"] { gap: 0.75rem !important; }

    /* HEADER UTAMA FULL WIDTH */
    .hdr-wrap {
        background: linear-gradient(110deg, #041c54 0%, #0a2f7c 50%, #041c54 100%);
        color: #ffffff;
        padding: 8px 20px;
        border-radius: 12px;
        border-bottom: 3px solid #d4af37;
        box-shadow: 0 3px 10px rgba(4, 28, 84, 0.16);
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        width: 100%;
    }
    .hdr-center { flex: 1; text-align: center; }
    .hdr-title { font-size: 19px; font-weight: 800; color: #fff; margin: 0; line-height: 1.15; }
    .hdr-sub { font-size: 11px; color: #dbeafe; margin: 2px 0 0 0; }

    /* PILIHAN MODA TENGAH & BERJARAK */
    div[data-testid="stRadio"] {
        margin-top: 8px !important;
        margin-bottom: 6px !important;
        display: flex;
        justify-content: center;
    }
    div[data-testid="stRadio"] > div {
        flex-direction: row;
        justify-content: center;
        gap: 10px;
    }
    div[data-testid="stRadio"] > div > label {
        background: #ffffff;
        padding: 5px 16px;
        border-radius: 8px;
        border: 1.5px solid #cbd5e1;
        font-weight: 700;
        color: #041c54;
        font-size: 11.5px;
        box-shadow: 0 2px 5px rgba(4, 28, 84, 0.05);
    }

    /* PANEL UTAMA */
    .panel {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 9px;
        overflow: hidden;
        box-shadow: 0 2px 6px rgba(4, 28, 84, 0.05);
        margin-bottom: 9px;
    }
    .panel-hdr {
        background: linear-gradient(110deg, #041c54 0%, #0a2f7c 100%);
        color: #ffffff;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 0.4px;
        text-transform: uppercase;
        padding: 7px 14px;
        border-bottom: 2.5px solid #d4af37;
    }
    .panel-body { padding: 8px 11px; }

    /* KPI DALAM PANEL */
    .kpi-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .kpi-mini {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-top: 3px solid #041c54;
        border-radius: 7px;
        padding: 7px 9px;
    }
    .kpi-lbl { font-size: 9px; font-weight: 700; color: #64748b; text-transform: uppercase; }
    .kpi-val { font-size: 18.5px; font-weight: 800; color: #041c54; margin: 2px 0 3px 0; line-height: 1.1; }
    .bdg-up { display: inline-block; background: #dcfce7; color: #166534; padding: 2px 7px; border-radius: 99px; font-size: 9.5px; font-weight: 700; }
    .bdg-dn { display: inline-block; background: #fee2e2; color: #991b1b; padding: 2px 7px; border-radius: 99px; font-size: 9.5px; font-weight: 700; }
    .bdg-nt { display: inline-block; background: #e2e8f0; color: #041c54; padding: 2px 7px; border-radius: 99px; font-size: 9.5px; font-weight: 700; }

    /* TABEL TAHUNAN & TABEL RUTE/GERBANG */
    .tbl-th { width: 100%; border-collapse: collapse; font-size: 11px; }
    .tbl-th th {
        background: #f8fafc; color: #64748b; font-size: 9.5px;
        text-transform: uppercase; padding: 6px 10px;
        border-bottom: 1.5px solid #e2e8f0; text-align: left;
    }
    .tbl-th td { padding: 7px 12px; border-bottom: 1px solid #f1f5f9; color: #041c54; }
    .tbl-th tr:last-child td { border-bottom: none; }
    .tbl-th .aktif { background: #fffbeb; font-weight: 800; }

    /* KONTAK 2 BARIS x 2 KOLOM */
    .ct-grid-4 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 7px; }
    .ct-box {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-top: 2.5px solid #d4af37;
        border-radius: 6px;
        padding: 9px 4px;
        text-align: center;
    }
    .ct-name { font-size: 8px; font-weight: 700; color: #64748b; text-transform: uppercase; }
    .ct-num { font-size: 13.5px; font-weight: 800; color: #041c54; line-height: 1.2; margin-top: 2px; }

    /* CUACA LAUT 3 KOLOM (LEBIH LEGA KE BAWAH) */
    .wx-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; text-align: center; }
    .wx-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-top: 3px solid #041c54;
        border-radius: 8px;
        padding: 10px 6px;            /* <--- Turunkan dari 18px ke 10px */
        display: flex;
        flex-direction: column;
        justify-content: center;
        min-height: 122px;            /* <--- Turunkan dari 155px ke 122px */
    }
    .wx-day { font-size: 9.5px; font-weight: 800; color: #64748b; text-transform: uppercase; margin-bottom: 2px; }
    .wx-cond { font-size: 12px; font-weight: 800; color: #041c54; margin: 2px 0 6px 0; }
    .wx-meta { font-size: 9.5px; color: #475569; line-height: 1.35; }

    /* TABEL BERANGKAT & DATANG (LEGA KE BAWAH) */
    .tbl-bd td { padding: 7px 12px; border-bottom: 1px solid #f1f5f9; color: #041c54; font-size: 11px; }
    .tbl-bd tr:last-child td { border-bottom: none; }

    /* KALENDER */
    .kal-legend {
        font-size: 10px; color: #334155;
        display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
        padding-bottom: 6px; margin-bottom: 6px;
        border-bottom: 1px solid #e2e8f0;
    }
    .kal-grid { display: grid; grid-template-columns: repeat(10, minmax(0, 1fr)); gap: 4px; }

    /* KARTU STATUS TERKINI (RINGKAS + JARAK KE KALENDER) */
    .status-box {
        border-radius: 9px;
        padding: 10px 14px;
        margin-bottom: 14px;
        border: 1px solid #e2e8f0;
        border-left: 4.5px solid #f59e0b;
        box-shadow: 0 2px 5px rgba(4, 28, 84, 0.04);
    }
    .status-title {
        font-size: 13px;
        font-weight: 800;
        margin: 0;
        line-height: 1.25;
    }

    /* BAR JUDUL UNTUK GRAFIK PLOTLY */
    .chart-hdr {
        background: linear-gradient(110deg, #041c54 0%, #0a2f7c 100%);
        color: #ffffff;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 0.4px;
        text-transform: uppercase;
        padding: 10px 14px;        /* <--- Naikkan dari 7px ke 10px/11px */
        border-bottom: 2.5px solid #d4af37;
        border-radius: 9px 9px 0 0;
        margin-top: 8px;
        margin-bottom: -1px;
        position: relative;
        z-index: 2;
        box-sizing: border-box;
    }

    /* TIPS DI BAWAH GRAFIK PERBANDINGAN (BLOK 2) */
    .tips-box {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #cbd5e1;
        border-left: 4.5px solid #d4af37;
        border-radius: 9px;
        padding: 8px 14px;
        font-size: 10.5px;
        color: #1e293b;
        line-height: 1.45;
        margin-top: 4px;
        position: relative;
        z-index: 2;
    }
    .tips-box ul { margin: 4px 0 0 0; padding-left: 16px; }
    .tips-box li { margin-bottom: 3px; }
    .tips-box li:last-child { margin-bottom: 0; }
    
    /* SEMBUNYIKAN TOMBOL "MANAGE APP" BAWAAN STREAMLIT CLOUD */
    [data-testid="manage-app-button"],
    .stDeployButton,
    footer {
        display: none !important;
        visibility: hidden !important;
    }
    /* HILANGKAN EFEK PUDAR/KEDIP SAAT INTERAKSI */
    [data-testid="stAppViewContainer"] > .main { transition: none !important; }
    div[data-stale="true"] { opacity: 1 !important; transition: none !important; }

    /* TOMBOL KALENDER: RINGKAS, 2 BARIS PENUH, BEBAS TITIK-TITIK */
    div[data-testid="stButton"] { margin-bottom: -10px !important; }
    div[data-testid="stButton"] > button[kind="secondary"],
    div[data-testid="stButton"] > button[kind="primary"] {
        padding: 3px 0px !important;
        min-height: 36px !important;
        height: 36px !important;
        border-radius: 6px !important;
        box-shadow: none !important;
        width: 100% !important;
        min-width: 0 !important;
    }
    div[data-testid="stButton"] > button > div,
    div[data-testid="stButton"] > button > div > p {
        font-size: 9px !important;
        font-weight: 800 !important;
        white-space: pre-line !important;
        text-align: center !important;
        line-height: 1.15 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: visible !important;
        text-overflow: clip !important;
    }
    div[data-testid="stButton"] > button[kind="secondary"] {
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        color: #041c54 !important;
    }
    div[data-testid="stButton"] > button[kind="primary"] {
        background: #fffbeb !important;
        border: 2px solid #d4af37 !important;
        color: #041c54 !important;
    }
    
</style>
""", unsafe_allow_html=True)

def img_to_base64(path):
    p = Path(path)
    if p.exists():
        return base64.b64encode(p.read_bytes()).decode()
    return ""

def short_periode(p):
    return str(p)

# ==========================================
# 2B. KONDISI CUACA LAUT (OPEN-METEO — GRATIS)
# ==========================================
def wmo_to_text(code):
    if code == 0:
        return "Cerah"
    elif code in (1, 2):
        return "Cerah Berawan"
    elif code == 3:
        return "Berawan"
    elif code in (45, 48):
        return "Berkabut"
    elif code in (51, 53, 55, 56, 57):
        return "Gerimis"
    elif code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "Hujan"
    elif code in (95, 96, 99):
        return "Badai Petir"
    return "Berawan"

@st.cache_data(ttl=1800)
def get_cuaca_laut(lat=5.593, lon=95.302):
    """Ambil prakiraan cuaca & gelombang 3 hari di perairan Ulee Lheue – Sabang."""
    labels = ["Hari Ini", "Besok", "Lusa"]
    hasil = [{"hari": h, "kondisi": "-", "suhu": "-", "angin": "-", "gel": "-"} for h in labels]
    try:
        r_wx = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "weather_code,temperature_2m_max,wind_speed_10m_max",
                "wind_speed_unit": "kn",
                "timezone": "Asia/Jakarta",
                "forecast_days": 3,
            },
            timeout=6,
        )
        wx = r_wx.json().get("daily", {})
        for i in range(3):
            hasil[i]["kondisi"] = wmo_to_text(wx["weather_code"][i])
            hasil[i]["suhu"] = f"{round(wx['temperature_2m_max'][i])}°C"
            hasil[i]["angin"] = f"{round(wx['wind_speed_10m_max'][i])} kt"
    except Exception:
        pass

    try:
        r_mr = requests.get(
            "https://marine-api.open-meteo.com/v1/marine",
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "wave_height_max",
                "timezone": "Asia/Jakarta",
                "forecast_days": 3,
            },
            timeout=6,
        )
        mr = r_mr.json().get("daily", {})
        for i in range(3):
            hasil[i]["gel"] = f"±{mr['wave_height_max'][i]:.1f} m"
    except Exception:
        pass
    return hasil

# ==========================================
# 3. KONEKSI GOOGLE SHEETS (AUTO-UPDATE 30 DETIK)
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

@st.cache_data(ttl=900)
def read_gsheet(sheet_id, tab_names):
    client = get_gspread_client()
    sh = client.open_by_key(sheet_id)
    ws = None
    if isinstance(tab_names, str):
        tab_names = [tab_names]
    for name in tab_names:
        try:
            ws = sh.worksheet(name)
            break
        except gspread.WorksheetNotFound:
            continue
    if ws is None:
        ws = sh.get_worksheet(0)
    data = ws.get_all_values()
    if not data:
        return pd.DataFrame()

    cols, seen = [], {}
    for i, c in enumerate(data[0]):
        name = c.strip() if c.strip() != "" else f"Kolom_{i+1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        cols.append(name)
    return pd.DataFrame(data[1:], columns=cols)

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

def h_to_tgl(h, short=True):
    dt = pd.Timestamp(2025, 12, 25) + pd.Timedelta(days=int(h))
    bln = "Des" if dt.month == 12 else "Jan"
    return f"{dt.day:02d} {bln}" if short else f"{dt.day:02d}"

def fmt_id(val):
    return f"{val:,.0f}".replace(",", ".")

def process_darat():
    df = read_gsheet(SHEET_DARAT_ID, ["Form Responses 1", "Form_Responses1"])
    df["dt"] = pd.to_datetime(df.get("Timestamp", pd.Series(dtype=str)), dayfirst=True, errors="coerce")
    df = df.dropna(subset=["dt"]).copy()
    last_dt = df["dt"].max() if not df.empty else None
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Berangkat"] = clean_num(df["Jumlah Penumpang Berangkat"])
    df["Datang"] = clean_num(df["Jumlah Penumpang Datang"])
    df["Total"] = df["Berangkat"] + df["Datang"]
    daily = df.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    loc = df.groupby(["Periode", "Lokasi Terminal"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    return daily, loc, last_dt

def process_laut():
    df = read_gsheet(SHEET_LAUT_ID, ["Data Manifes"])
    df["dt"] = pd.to_datetime(df["Timestamp"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["dt"]).copy()
    last_dt = df["dt"].max() if not df.empty else None
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Total"] = clean_num(df["JUMLAH PENUMPANG"])
    df["Datang"] = clean_num(df["KEDATANGAN BALOHAN"]) if "KEDATANGAN BALOHAN" in df.columns else 0
    df["Berangkat"] = clean_num(df["KEBERANGKATAN BALOHAN"]) if "KEBERANGKATAN BALOHAN" in df.columns else 0

    asal = df["PELABUHAN ASAL"].astype(str).str.strip() if "PELABUHAN ASAL" in df.columns else "-"
    tujuan = df["TUJUAN"].astype(str).str.strip() if "TUJUAN" in df.columns else "-"
    df["Rute"] = asal + " → " + tujuan

    daily = df.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    loc = df.groupby(["Periode", "NAMA KAPAL"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    rute = df.groupby(["Periode", "Rute"], as_index=False)["Total"].sum()
    return daily, loc, rute, last_dt

def process_tol():
    df = read_gsheet(SHEET_TOL_ID, ["Form_Responses1", "Form Responses 1"])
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
    st.markdown("### Tentang Dashboard")
    st.caption("Data tersinkronisasi otomatis setiap 30 detik langsung dari Google Sheets Dishub Aceh.")
    if st.button("Refresh Data Sekarang"):
        st.cache_data.clear()
        st.rerun()

darat_daily, darat_loc, darat_last = process_darat()
laut_daily, laut_loc, laut_rute, laut_last = process_laut()
tol_daily, tol_loc, tol_last = process_tol()

# ==========================================
# 4. HEADER FULL WIDTH & PILIH MODA
# ==========================================
hdr_slot = st.empty()

_, col_mid, _ = st.columns([0.8, 2.4, 0.8])
with col_mid:
    moda = st.radio(
        "Pilih Moda:",
        ["Moda Darat (Terminal)", "Moda Laut (Penyeberangan)", "Tol Sibanceh (Kendaraan)"],
        horizontal=True,
        label_visibility="collapsed"
    )

if "Moda Darat" in moda:
    df_all, df_loc_all, loc_col, satuan, loc_title, last_dt = darat_daily, darat_loc, "Lokasi Terminal", "Penumpang", "Terminal Terpadat", darat_last
    mode_key = "darat"
elif "Moda Laut" in moda:
    df_all, df_loc_all, loc_col, satuan, loc_title, last_dt = laut_daily, laut_loc, "NAMA KAPAL", "Penumpang", "Kapal Terpadat", laut_last
    mode_key = "laut"
else:
    df_all, df_loc_all, loc_col, satuan, loc_title, last_dt = tol_daily, tol_loc, "Gerbang", "Kendaraan", "Gerbang Tol Terpadat", tol_last
    mode_key = "tol"

# ==========================================
# FILTER: TAHUN TERKINI + 2 TAHUN KE BELAKANG (MAKS. 3 PERIODE)
# ==========================================
daftar_periode = sorted(df_all["Periode"].unique().tolist(), reverse=True)[:3]
df_all = df_all[df_all["Periode"].isin(daftar_periode)].copy()
df_loc_all = df_loc_all[df_loc_all["Periode"].isin(daftar_periode)].copy()

last_str = last_dt.strftime("%d %b %Y, %H:%M WIB") if pd.notna(last_dt) else "Belum tersedia"
logo_dishub_b64 = img_to_base64("logo dishub.jpg")
logo_aceh_b64 = img_to_base64("logo dinas pemerintahan.jpg")
img_kiri = f'<img src="data:image/jpeg;base64,{logo_dishub_b64}" style="height:40px;width:auto;border-radius:6px;display:block;">' if logo_dishub_b64 else ""
img_kanan = f'<img src="data:image/jpeg;base64,{logo_aceh_b64}" style="height:40px;width:auto;border-radius:6px;background:#fff;padding:2px;display:block;">' if logo_aceh_b64 else ""

hdr_slot.markdown(f"""
<div class="hdr-wrap">
    {img_kiri}
    <div class="hdr-center">
        <div class="hdr-title">Informasi Arus Libur Tahun Baru {daftar_periode[0] if daftar_periode else ''}</div>
        <div class="hdr-sub">Dishub Aceh • <span style="color:#f3d57a;font-weight:700;">Update: {last_str}</span></div>
    </div>
    {img_kanan}
</div>
""", unsafe_allow_html=True)

df_plot = df_all.copy()
p_utama = daftar_periode[0] if len(daftar_periode) > 0 else None
p_banding = daftar_periode[1] if len(daftar_periode) > 1 else None

df_utama = df_plot[df_plot["Periode"] == p_utama].sort_values("H") if p_utama else pd.DataFrame()
df_loc = df_loc_all[df_loc_all["Periode"] == p_utama].sort_values("Total", ascending=True).tail(10) if p_utama else pd.DataFrame()

tot_utama = df_utama["Total"].sum() if not df_utama.empty else 0
avg_utama = df_utama["Total"].mean() if not df_utama.empty else 0
h_val_map = dict(zip(df_utama["H"], df_utama["Total"])) if not df_utama.empty else {}

max_row = df_utama.sort_values("Total", ascending=False).head(1) if not df_utama.empty else pd.DataFrame()
puncak_h = format_h(int(max_row["H"].values[0])) if not max_row.empty else "-"
puncak_val = max_row["Total"].values[0] if not max_row.empty else 0
top_loc_name = df_loc.iloc[-1][loc_col] if not df_loc.empty else "-"
top_loc_val = df_loc.iloc[-1]["Total"] if not df_loc.empty else 0

puncak_banding_text = ""
if p_banding:
    df_b = df_plot[df_plot["Periode"] == p_banding]
    if not df_b.empty:
        pb_row = df_b.sort_values("Total", ascending=False).head(1)
        pb_h = format_h(int(pb_row["H"].values[0]))
        puncak_banding_text = f" Sebelumnya ({short_periode(p_banding)}): <b>{pb_h}</b>."

# ==========================================
# 5. LAYOUT UTAMA 3 BLOK
# ==========================================
b1, b2, b3 = st.columns([0.92, 1.48, 1.25], gap="small")

# ------------------------------------------
# BLOK 1 (KIRI) — KPI + TAHUNAN + DARURAT + (CUACA LAUT) + TIPS
# ------------------------------------------
with b1:
    if p_banding:
        tot_banding = df_plot[df_plot["Periode"] == p_banding]["Total"].sum()
        pct = ((tot_utama - tot_banding) / tot_banding * 100) if tot_banding > 0 else 0
        b_cls = "bdg-up" if pct >= 0 else "bdg-dn"
        arrow = "▲" if pct >= 0 else "▼"
        badge_html = f'<span class="{b_cls}">{arrow} {pct:+.1f}% vs {short_periode(p_banding)}</span>'
    else:
        badge_html = f'<span class="bdg-nt">{satuan}</span>'

    tot_tahunan = df_all.groupby("Periode")["Total"].sum().sort_index(ascending=False)
    rows_th = ""
    for i, (per, val_th) in enumerate(tot_tahunan.items()):
        cls = ' class="aktif"' if i == 0 else ""
        rows_th += f'<tr{cls}><td>{per}</td><td style="text-align:right;font-weight:800;">{fmt_id(val_th)}</td></tr>'

    # PANEL BAWAH BLOK 1 (SESUAI MODA)
    if mode_key == "laut":
        data_wx = get_cuaca_laut()
        wx_cards = ""
        for w in data_wx:
            wx_cards += (
                f'<div class="wx-card">'
                f'<div class="wx-day">{w["hari"]}</div>'
                f'<div class="wx-cond">{w["kondisi"]}</div>'
                f'<div class="wx-meta">Gelombang<br><b>{w["gel"]}</b><br>Angin<br><b>{w["angin"]}</b> • <b>{w["suhu"]}</b></div>'
                f'</div>'
            )
        bottom_b1_html = (
            '<div class="panel" style="margin-bottom:0;">'
            '<div class="panel-hdr">KONDISI CUACA PERAIRAN</div>'
            '<div class="panel-body" style="padding:10px 9px;">'
            f'<div class="wx-grid">{wx_cards}</div>'
            '</div>'
            '</div>'
        )
    elif mode_key == "darat":
        df_bd = df_all.groupby("Periode", as_index=False)[["Berangkat", "Datang", "Total"]].sum().sort_values("Periode", ascending=False)
        rows_bd = ""
        for i, row in df_bd.iterrows():
            cls = ' class="aktif"' if row["Periode"] == p_utama else ""
            rows_bd += (
                f'<tr{cls}>'
                f'<td>{short_periode(row["Periode"])}</td>'
                f'<td style="text-align:right;font-weight:700;">{fmt_id(row["Berangkat"])}</td>'
                f'<td style="text-align:right;font-weight:700;">{fmt_id(row["Datang"])}</td>'
                f'</tr>'
            )
        bottom_b1_html = (
            '<div class="panel" style="margin-bottom:0;">'
            '<div class="panel-hdr">ANGKUTAN BERANGKAT & DATANG</div>'
            '<table class="tbl-th tbl-bd">'
            '<thead><tr><th>Periode</th><th style="text-align:right;">Berangkat</th><th style="text-align:right;">Datang</th></tr></thead>'
            f'<tbody>{rows_bd}</tbody>'
            '</table>'
            '</div>'
        )
    else:
        bottom_b1_html = (
            '<div class="panel" style="margin-bottom:0;">'
            '<div class="panel-hdr">INFO & FASILITAS TOL SIBANCEH</div>'
            '<div class="panel-body" style="padding:9px 9px;">'
            '<div class="ct-grid-4">'
            '<div class="ct-box" style="padding:12px 6px;border-top:3px solid #041c54;">'
            '<div class="ct-name">Rest Area</div>'
            '<div class="ct-num" style="font-size:12px;">KM 54 (A & B)</div>'
            '</div>'
            '<div class="ct-box" style="padding:12px 6px;border-top:3px solid #041c54;">'
            '<div class="ct-name">Batas Kecepatan</div>'
            '<div class="ct-num" style="font-size:12px;">60–100 km/j</div>'
            '</div>'
            '<div class="ct-box" style="padding:12px 6px;border-top:3px solid #041c54;">'
            '<div class="ct-name">Pembayaran</div>'
            '<div class="ct-num" style="font-size:12px;">Non-Tunai (E-Toll)</div>'
            '</div>'
            '<div class="ct-box" style="padding:12px 6px;border-top:3px solid #041c54;">'
            '<div class="ct-name">Derek / Layanan</div>'
            '<div class="ct-num" style="font-size:12px;">14080 / 24 Jam</div>'
            '</div>'
            '</div>'
            '</div>'
            '</div>'
        )
        
    st.markdown(f"""
    <div class="panel">
        <div class="panel-hdr">RINGKASAN {p_utama}</div>
        <div class="panel-body">
            <div class="kpi-row">
                <div class="kpi-mini">
                    <div class="kpi-lbl">Total {satuan}</div>
                    <div class="kpi-val">{fmt_id(tot_utama)}</div>
                    {badge_html}
                </div>
                <div class="kpi-mini">
                    <div class="kpi-lbl">Rata2/Hari • {puncak_h}</div>
                    <div class="kpi-val">{fmt_id(avg_utama)}</div>
                    <span class="bdg-nt">Puncak {fmt_id(puncak_val)}</span>
                </div>
            </div>
            <div style="font-size:9.5px;color:#64748b;text-align:center;margin-top:6px;">
                Pantauan langsung H-7 (18 Des) s.d. H+12 (6 Jan)
            </div>
        </div>
    </div>

    <div class="panel">
        <div class="panel-hdr">TOTAL TAHUNAN (3 PERIODE)</div>
        <table class="tbl-th" style="margin-bottom:0;">{rows_th}</table>
    </div>

    <div class="panel">
        <div class="panel-hdr">LAYANAN DARURAT & INFO</div>
        <div class="panel-body" style="padding:3px 8px;">
            <div class="ct-grid-4">
                <div class="ct-box"><div class="ct-name">Darurat</div><div class="ct-num">112</div></div>
                <div class="ct-box"><div class="ct-name">Polisi</div><div class="ct-num">110</div></div>
                <div class="ct-box"><div class="ct-name">Basarnas</div><div class="ct-num">115</div></div>
                <div class="ct-box"><div class="ct-name">Info Tol</div><div class="ct-num">14080</div></div>
            </div>
        </div>
    </div>

    {bottom_b1_html}
    """, unsafe_allow_html=True)

# ------------------------------------------
# BLOK 2 (TENGAH) — STATUS RINGKAS + KALENDER RAPI + GRAFIK TANGGAL
# ------------------------------------------
with b2:
    # BACA TANGGAL YANG SEDANG DIKLIK (DARI QUERY PARAM)
    if "sel_h" not in st.session_state:
        st.session_state["sel_h"] = None
    sel_h = st.session_state["sel_h"]

    # TENTUKAN HARI YANG DITAMPILKAN DI KARTU STATUS TERKINI
    if sel_h is not None and -7 <= sel_h <= 12:
        h_int_show = sel_h
        is_filtered = True
    elif not df_utama.empty:
        row_terbaru = df_utama[df_utama["Total"] > 0].sort_values("H", ascending=False).head(1)
        h_int_show = int(row_terbaru["H"].values[0]) if not row_terbaru.empty else None
        is_filtered = False
    else:
        h_int_show = None
        is_filtered = False

    # STATUS TERKINI 
    if h_int_show is not None:
        h_show = format_h(h_int_show)
        tgl_show = h_to_tgl(h_int_show)
        val_show = h_val_map.get(h_int_show)
        if val_show is None:
            st_bg, st_bdr, st_col = "#f1f5f9", "#64748b", "#334155"
            st_ico, st_status = "⚪", "Belum ada data"
            st_sub = "Belum ada laporan yang masuk pada tanggal ini."
        elif avg_utama > 0 and (val_show / avg_utama) >= 1.2:
            st_bg, st_bdr, st_col = "#fef2f2", "#dc2626", "#991b1b"
            st_ico, st_status = "🔴", "PADAT"
            st_sub = f"Total tercatat <b>{fmt_id(val_show)} {satuan.lower()}</b>"
        elif avg_utama > 0 and (val_show / avg_utama) >= 0.85:
            st_bg, st_bdr, st_col = "#fffbeb", "#f59e0b", "#92400e"
            st_ico, st_status = "🟡", "RAMAI LANCAR"
            st_sub = f"Total tercatat <b>{fmt_id(val_show)} {satuan.lower()}</b>"
        else:
            st_bg, st_bdr, st_col = "#f0fdf4", "#16a34a", "#166534"
            st_ico, st_status = "🟢", "LANCAR"
            st_sub = f"Total tercatat <b>{fmt_id(val_show)} {satuan.lower()}</b>"

        label_hdr = "Status Tanggal" if is_filtered else "Status Terkini"

        st.markdown(
            f'<div class="status-box" style="background:{st_bg};border-left-color:{st_bdr};">'
            f'<div class="status-title" style="color:{st_col};margin-bottom:2px;">{st_ico} {label_hdr} ({tgl_show} / {h_show}): {st_status}</div>'
            f'<div style="font-size:11px;color:{st_col};line-height:1.3;">{st_sub}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        
    # KALENDER KEPADATAN 
    batas_bawah = avg_utama * 0.85
    batas_atas = avg_utama * 1.2
    if avg_utama > 0:
        legend_html = (
            f'<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:9px;height:9px;border-radius:2px;background:#16a34a;display:inline-block;"></span><b>Lancar</b> (&lt;{fmt_id(batas_bawah)})</span>'
            f'<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:9px;height:9px;border-radius:2px;background:#eab308;display:inline-block;"></span><b>Sedang</b> ({fmt_id(batas_bawah)}–{fmt_id(batas_atas)})</span>'
            f'<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:9px;height:9px;border-radius:2px;background:#dc2626;display:inline-block;"></span><b>Padat</b> (&gt;{fmt_id(batas_atas)})</span>'
            f'<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:9px;height:9px;border-radius:2px;background:#cbd5e1;display:inline-block;"></span>Belum ada data</span>'
        )
    else:
        legend_html = "Hijau: Lancar | Kuning: Sedang | Merah: Padat | Abu: Belum ada data"

    hari_ini = pd.Timestamp.now().normalize()
    _, h_hari_ini = assign_nataru_label(hari_ini)

    items_html = ""
    for h in range(-7, 13):
        tgl_num = h_to_tgl(h, short=False)
        tgl_full = h_to_tgl(h, short=True)
        lbl_h = format_h(h)
        val = h_val_map.get(h)
        is_today = (h == h_hari_ini)
        is_sel = (h == sel_h)

        if val is None:
            chip_bg, chip_col = "#f1f5f9", "#64748b"
            tip = f"{tgl_full} ({lbl_h}): Belum ada data"
        elif avg_utama > 0 and (val / avg_utama) >= 1.2:
            chip_bg, chip_col = "#fee2e2", "#991b1b"
            tip = f"{tgl_full} ({lbl_h}): {fmt_id(val)} {satuan.lower()} • Padat"
        elif avg_utama > 0 and (val / avg_utama) >= 0.85:
            chip_bg, chip_col = "#fef3c7", "#92400e"
            tip = f"{tgl_full} ({lbl_h}): {fmt_id(val)} {satuan.lower()} • Sedang"
        else:
            chip_bg, chip_col = "#dcfce7", "#166534"
            tip = f"{tgl_full} ({lbl_h}): {fmt_id(val)} {satuan.lower()} • Lancar"

        if is_sel:
            box_style = "border:2px solid #d4af37;background:#fffbeb;"
        elif is_today:
            box_style = "border:2px solid #041c54;background:#eff6ff;"
        else:
            box_style = "border:1px solid #f1f5f9;background:#fff;"

        href = f"?tgl={h}" if not is_sel else "?"
        items_html += (
            f'<a href="{href}" target="_self" title="{tip}" '
            f'style="text-decoration:none;cursor:pointer;display:flex;flex-direction:column;align-items:center;justify-content:center;'
            f'padding:3px 1px;border-radius:6px;{box_style}">'
            f'<span style="font-size:10px;font-weight:800;color:#041c54;line-height:1.1;">{tgl_num}</span>'
            f'<span style="font-size:8px;font-weight:700;background:{chip_bg};color:{chip_col};'
            f'padding:1px 4px;border-radius:99px;margin-top:1px;line-height:1.1;">{lbl_h}</span>'
            f'</a>'
        )

    st.markdown(
        '<div class="panel" style="margin-bottom:4px;">'
        '<div class="panel-hdr">KALENDER KEPADATAN</div>'
        '<div class="panel-body" style="padding:6px 11px;">'
        f'<div class="kal-legend" style="margin-bottom:2px;padding-bottom:4px;">{legend_html}</div>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    daftar_h = list(range(-7, 13))
    for baris_h in [daftar_h[:10], daftar_h[10:20]]:
        cols_kal = st.columns(10, gap="small")
        for i, h in enumerate(baris_h):
            tgl_num = h_to_tgl(h, short=False)
            tgl_full = h_to_tgl(h, short=True)
            lbl_h = format_h(h)
            val = h_val_map.get(h)
            is_sel = (h == sel_h)

            if val is None:
                status_txt = "Belum ada data"
            elif avg_utama > 0 and (val / avg_utama) >= 1.2:
                status_txt = f"{fmt_id(val)} {satuan.lower()} • Padat"
            elif avg_utama > 0 and (val / avg_utama) >= 0.85:
                status_txt = f"{fmt_id(val)} {satuan.lower()} • Sedang"
            else:
                status_txt = f"{fmt_id(val)} {satuan.lower()} • Lancar"

            tip = f"{tgl_full} ({lbl_h}): {status_txt}"

            with cols_kal[i]:
                if st.button(
                    f"{tgl_num}\n{lbl_h}",
                    key=f"kal_{mode_key}_{h}",
                    help=tip,
                    type="primary" if is_sel else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["sel_h"] = None if is_sel else h
                    st.rerun()
                    
    # GRAFIK PERBANDINGAN HARIAN (SUMBU X = TANGGAL)
    label_judul_tren = "KENDARAAN" if mode_key == "tol" else "PENUMPANG"
    st.markdown(f'<div class="chart-hdr">PERBANDINGAN {label_judul_tren} HARIAN</div>', unsafe_allow_html=True)

    fig = go.Figure()
    warna_periode = ["#0d6efd", "#ef4444", "#10b981"]

    for i, p in enumerate(daftar_periode):
        sub = df_plot[df_plot["Periode"] == p].sort_values("H").copy()
        if i == 0:
            sub = sub[sub["Total"] > 0]
            width = 3.0
        else:
            width = 2.0
        color = warna_periode[i % len(warna_periode)]
        fig.add_trace(go.Scatter(
            x=[h_to_tgl(h) for h in sub["H"]],
            y=sub["Total"],
            mode="lines+markers",
            name=short_periode(p),
            line=dict(color=color, width=width, dash="solid", shape="spline"),
            marker=dict(size=5.5 if i == 0 else 4),
            hovertemplate=f"<b>%{{x}}</b><br>{p}: %{{y:,.0f}} {satuan}<extra></extra>"
        ))

    fig.update_layout(
        hovermode="x unified",
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=42, r=14, t=22, b=36),   # <--- Hapus ruang kosong kiri & bawah berlebih
        height=284,                             # <--- Naikkan dikit dari 245 ke ~272 biar sejajar Blok 1
        xaxis=dict(
            automargin=False,
            tickangle=-25,
            tickfont=dict(size=9.5),
            fixedrange=True,
        ),
        yaxis=dict(
            automargin=False,
            tickfont=dict(size=10),
            fixedrange=True,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            font=dict(size=10.5),
        ),
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})
    # TIPS & PANDUAN PERJALANAN (DI BAWAH GRAFIK PERBANDINGAN)
    tips_items = (
        f'<li>Lokasi terpadat saat ini berada di <b>{top_loc_name}</b> dengan total <b>{fmt_id(top_loc_val)} {satuan.lower()}</b>.</li>'
        f'<li>Puncak arus sementara terjadi pada <b>{puncak_h}</b>.{puncak_banding_text}</li>'
        '<li>Disarankan berangkat lebih awal di luar jam/hari puncak serta pastikan kondisi kendaraan dan jadwal keberangkatan sebelum menuju lokasi.</li>'
    )
    st.markdown(f"""
    <div class="tips-box">
        <b style="color:#041c54;text-transform:uppercase;font-size:10px;letter-spacing:0.3px;">Tips & Panduan Perjalanan</b>
        <ul>{tips_items}</ul>
    </div>
    """, unsafe_allow_html=True)
    
# ------------------------------------------
# BLOK 3 (KANAN)
# ------------------------------------------
with b3:
    st.markdown(f'<div class="chart-hdr" style="margin-top:0;">{loc_title.upper()}</div>', unsafe_allow_html=True)
    if not df_loc_all.empty and loc_col in df_loc_all.columns:
        df_loc_clean = df_loc_all.copy()
        df_loc_clean["Label_Bersih"] = df_loc_clean[loc_col].astype(str).apply(
            lambda x: re.sub(r'^(Terminal|Gerbang\s+Tol|Gerbang)\s+', '', x, flags=re.IGNORECASE).strip()
        )
        df_loc_clean["Thn"] = df_loc_clean["Periode"].apply(short_periode)
        urutan_loc = df_loc_clean.groupby("Label_Bersih")["Total"].sum().sort_values(ascending=True).tail(8).index.tolist()
        df_loc_top = df_loc_clean[df_loc_clean["Label_Bersih"].isin(urutan_loc)].copy()

        fig_bar = px.bar(
            df_loc_top,
            x="Total",
            y="Label_Bersih",
            color="Thn",
            barmode="group",
            orientation="h",
            category_orders={
                "Label_Bersih": urutan_loc,
                "Thn": [short_periode(p) for p in daftar_periode],
            },
            color_discrete_sequence=["#0d6efd", "#ef4444", "#10b981"],
        )
        fig_bar.update_traces(hovertemplate=f"%{{x:,.0f}} {satuan}<extra>%{{fullData.name}}</extra>")
        fig_bar.update_layout(
            hovermode="y unified",
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=8, r=10, t=10, b=32),   # <--- Rapetin dikit atas & bawahnya
            height=290,                            # <--- Turunkan dari 310 ke 290 (atau 285)
            legend=dict(orientation="h", yanchor="top", y=-0.10, xanchor="center", x=0.5, title="", font=dict(size=9.5, color="#041c54")),
            xaxis=dict(title="", fixedrange=True, gridcolor="#f1f5f9", tickformat=",.0f", separatethousands=True, tickfont=dict(size=9, color="#041c54")),
            yaxis=dict(title="", fixedrange=True, automargin=True, dtick=1, tickfont=dict(size=10, color="#041c54")),
            hoverlabel=dict(bgcolor="#041c54", font_size=11, font_color="white")
        )
        st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})

    # PANEL TERAKHIR SESUAI MODA
    if mode_key == "darat":
        st.markdown('<div class="chart-hdr">PENUMPANG BERANGKAT VS DATANG</div>', unsafe_allow_html=True)
        df_flow = df_all.groupby("Periode", as_index=False)[["Berangkat", "Datang"]].sum().sort_values("Periode", ascending=False)
        fig_flow = go.Figure()
        fig_flow.add_trace(go.Bar(name="Berangkat", x=[short_periode(p) for p in df_flow["Periode"]], y=df_flow["Berangkat"], marker_color="#041c54", hovertemplate="Berangkat: %{y:,.0f}<extra></extra>"))
        fig_flow.add_trace(go.Bar(name="Datang", x=[short_periode(p) for p in df_flow["Periode"]], y=df_flow["Datang"], marker_color="#d4af37", hovertemplate="Datang: %{y:,.0f}<extra></extra>"))
        fig_flow.update_layout(
            barmode="group",
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=8, r=10, t=26, b=22),
            height=271,   # <--- UBAH INI dari height=195 menjadi height=290
            legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="center", x=0.5, title="", font=dict(size=9.5)),
            xaxis=dict(title="", fixedrange=True, tickfont=dict(size=9.5, color="#041c54")),
            yaxis=dict(title="", fixedrange=True, gridcolor="#f1f5f9", tickformat=",.0f", separatethousands=True, tickfont=dict(size=9, color="#041c54")),
        )
        st.plotly_chart(fig_flow, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})

    elif mode_key == "laut":
        df_rute = laut_rute[laut_rute["Periode"] == p_utama].sort_values("Total", ascending=False).head(6) if p_utama else pd.DataFrame()
        rows_r = ""
        for _, row in df_rute.iterrows():
            rows_r += f'<tr><td style="padding:10px 12px;">{row["Rute"]}</td><td style="padding:10px 12px;text-align:right;font-weight:800;">{fmt_id(row["Total"])}</td></tr>'
        if not rows_r:
            rows_r = '<tr><td colspan="2" style="text-align:center;color:#64748b;padding:12px;">Belum ada data rute</td></tr>'
        st.markdown(f"""
        <div class="panel" style="margin-top:4px;margin-bottom:0;">
            <div class="panel-hdr">RUTE ASAL → TUJUAN ({short_periode(p_utama)})</div>
            <table class="tbl-th">
                <thead><tr><th style="padding:7px 12px;">Rute</th><th style="padding:7px 12px;text-align:right;">Penumpang</th></tr></thead>
                <tbody>{rows_r}</tbody>
            </table>
        </div>
        """, unsafe_allow_html=True)

    else:
        df_gt = tol_loc[tol_loc["Periode"] == p_utama].sort_values("Total", ascending=False).head(6) if p_utama else pd.DataFrame()
        rows_g = ""
        for _, row in df_gt.iterrows():
            nama_g = re.sub(r'^(Gerbang\s+Tol|Gerbang)\s+', '', str(row["Gerbang"]), flags=re.IGNORECASE).strip()
            rows_g += f'<tr><td style="padding:9px 12px;">{nama_g}</td><td style="padding:9px 12px;text-align:right;font-weight:800;">{fmt_id(row["Total"])}</td></tr>'
        if not rows_g:
            rows_g = '<tr><td colspan="2" style="text-align:center;color:#64748b;padding:12px;">Belum ada data gerbang</td></tr>'
        st.markdown(
            '<div class="panel" style="margin-top:4px;margin-bottom:0;">'
            f'<div class="panel-hdr">RINCIAN GERBANG TOL ({short_periode(p_utama)})</div>'
            '<table class="tbl-th">'
            '<thead><tr><th style="padding:7px 12px;">Gerbang</th><th style="padding:7px 12px;text-align:right;">Kendaraan</th></tr></thead>'
            f'<tbody>{rows_g}</tbody>'
            '</table>'
            '</div>',
            unsafe_allow_html=True,
        )
