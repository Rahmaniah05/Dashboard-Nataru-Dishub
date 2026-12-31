import base64
import json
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
# 1. KONFIGURASI HALAMAN & ADMIN DEFAULT
# ==========================================
st.set_page_config(
    page_title="Informasi Arus Libur Tahun Baru 2026 — Dishub Aceh",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)

SHEET_DARAT_ID = "1qswWMmqKDFF-EXifrB70soPHsfOO3NFdqTIgiwN8kVo"
SHEET_LAUT_ID = "1lkMLuR2-dJvlwFbPm9CDBWD3qYsQ252YS-tlAaXe13g"
SHEET_TOL_ID = "1OaqhqOu3jCdRGWZhC0gkQ9nkkVdu_bJOWNEjI8Pzh3s"

CONFIG_PATH = Path("admin_config.json")

DEFAULT_CONFIG = {
    "h_start": -7,
    "h_end": 12,
    "selected_periodes": [],          # Kosong = otomatis 3 periode terbaru
    "selected_tabs": {                # Kosong/default = tab utama tiap moda
        "darat": "",
        "laut": "",
        "tol": "",
    },
    "selected_locs": {                # Kosong = semua lokasi
        "darat": [],
        "laut": [],
        "tol": [],
    },
    "announcement": "",
}

def load_public_config():
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cfg.update({k: v for k, v in data.items() if k in cfg})
                for sub_key in ("selected_tabs", "selected_locs"):
                    if isinstance(data.get(sub_key), dict):
                        cfg[sub_key].update(data[sub_key])
        except Exception:
            pass
    return cfg

def save_public_config(cfg):
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")

def reset_public_config():
    save_public_config(DEFAULT_CONFIG)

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
    .hdr-ann {
        font-size: 10.5px;
        color: #fef08a;
        font-weight: 700;
        margin: 3px 0 0 0;
        letter-spacing: 0.2px;
    }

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

    /* CUACA LAUT 3 KOLOM */
    .wx-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; text-align: center; }
    .wx-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-top: 3px solid #041c54;
        border-radius: 8px;
        padding: 10px 6px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        min-height: 122px;
    }
    .wx-day { font-size: 9.5px; font-weight: 800; color: #64748b; text-transform: uppercase; margin-bottom: 2px; }
    .wx-cond { font-size: 12px; font-weight: 800; color: #041c54; margin: 2px 0 6px 0; }
    .wx-meta { font-size: 9.5px; color: #475569; line-height: 1.35; }

    /* TABEL BERANGKAT & DATANG */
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

    /* KARTU STATUS TERKINI */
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
        padding: 10px 14px;
        border-bottom: 2.5px solid #d4af37;
        border-radius: 9px 9px 0 0;
        margin-top: 8px;
        margin-bottom: -1px;
        position: relative;
        z-index: 2;
        box-sizing: border-box;
    }

    /* TIPS DI BAWAH GRAFIK PERBANDINGAN */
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
    /* JARAK OTOMATIS ANTAR BLOK SAAT DIBUKA DI HP / LAYAR KECIL */
    @media (max-width: 768px) {
        div[data-testid="column"] {
            margin-bottom: 24px !important;
        }
        .status-box {
            margin-top: 6px !important;
        }
        .tips-box {
            margin-bottom: 10px !important;
        }
    }

    /* HILANGKAN EFEK PUDAR/KEDIP SAAT INTERAKSI */
    [data-testid="stAppViewContainer"] > .main { transition: none !important; }
    div[data-stale="true"] { opacity: 1 !important; transition: none !important; }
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
# 3. KONEKSI GOOGLE SHEETS (CACHE 15 MENIT)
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
def list_sheet_tabs(sheet_id):
    try:
        client = get_gspread_client()
        sh = client.open_by_key(sheet_id)
        return [ws.title for ws in sh.worksheets()]
    except Exception:
        return []

@st.cache_data(ttl=900)
def read_gsheet(sheet_id, tab_names):
    client = get_gspread_client()
    sh = client.open_by_key(sheet_id)
    ws = None
    if isinstance(tab_names, str):
        tab_names = [tab_names]
    for name in tab_names:
        if not name:
            continue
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

def process_darat(tab_override=""):
    tabs = [tab_override, "Form Responses 1", "Form_Responses1"] if tab_override else ["Form Responses 1", "Form_Responses1"]
    df = read_gsheet(SHEET_DARAT_ID, tabs)
    df["dt"] = pd.to_datetime(df.get("Timestamp", pd.Series(dtype=str)), dayfirst=True, errors="coerce")
    df = df.dropna(subset=["dt"]).copy()
    last_dt = df["dt"].max() if not df.empty else None
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Berangkat"] = clean_num(df["Jumlah Penumpang Berangkat"])
    df["Datang"] = clean_num(df["Jumlah Penumpang Datang"])
    df["Total"] = df["Berangkat"] + df["Datang"]
    return df, last_dt

def process_laut(tab_override=""):
    tabs = [tab_override, "Data Manifes"] if tab_override else ["Data Manifes"]
    df = read_gsheet(SHEET_LAUT_ID, tabs)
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
    return df, last_dt

def process_tol(tab_override=""):
    tabs = [tab_override, "Form_Responses1", "Form Responses 1"] if tab_override else ["Form_Responses1", "Form Responses 1"]
    df = read_gsheet(SHEET_TOL_ID, tabs)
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
    return df, gerbang_cols, last_dt

# ==========================================
# MUAT KONFIGURASI PUBLIK & STATE LOGIN ADMIN
# ==========================================
public_cfg = load_public_config()
if "admin_logged_in" not in st.session_state:
    st.session_state["admin_logged_in"] = False

is_admin_url = (str(st.query_params.get("admin", "")) == "1") or st.session_state["admin_logged_in"]

if is_admin_url:
    with st.expander("🔐 PANEL ADMIN (Klik untuk buka/tutup)", expanded=True):
        if not st.session_state["admin_logged_in"]:
            c_pw, c_btn = st.columns([3, 1])
            with c_pw:
                admin_pw_input = st.text_input(
                    "Password Admin",
                    type="password",
                    placeholder="Masukkan password admin...",
                    label_visibility="collapsed",
                )
            with c_btn:
                if st.button("Login Admin", type="primary", use_container_width=True):
                    real_pw = st.secrets.get("admin_password", "admin123")
                    if admin_pw_input == real_pw:
                        st.session_state["admin_logged_in"] = True
                        st.rerun()
                    else:
                        st.error("Password salah.")
        else:
            c_info, c_ref, c_out = st.columns([3, 1, 1])
            with c_info:
                st.success("Login Admin aktif — atur filter di bawah ini.")
            with c_ref:
                if st.button("Refresh Data", use_container_width=True):
                    st.cache_data.clear()
                    st.rerun()
            with c_out:
                if st.button("Logout", use_container_width=True):
                    st.session_state["admin_logged_in"] = False
                    st.query_params.clear()
                    st.rerun()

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
    mode_key = "darat"
    sheet_id_aktif = SHEET_DARAT_ID
    loc_col, satuan, loc_title = "Lokasi Terminal", "Penumpang", "Terminal Terpadat"
elif "Moda Laut" in moda:
    mode_key = "laut"
    sheet_id_aktif = SHEET_LAUT_ID
    loc_col, satuan, loc_title = "NAMA KAPAL", "Penumpang", "Kapal Terpadat"
else:
    mode_key = "tol"
    sheet_id_aktif = SHEET_TOL_ID
    loc_col, satuan, loc_title = "Gerbang", "Kendaraan", "Gerbang Tol Terpadat"

# Tab aktif yang tersimpan secara publik
tab_publik_aktif = public_cfg["selected_tabs"].get(mode_key, "")

# ==========================================
# PANEL KONTROL FILTER ADMIN (TANPA SIDEBAR)
# ==========================================
h_start = int(public_cfg.get("h_start", -7))
h_end = int(public_cfg.get("h_end", 12))
sel_periodes_cfg = list(public_cfg.get("selected_periodes", []))
sel_locs_cfg = list(public_cfg["selected_locs"].get(mode_key, []))
announcement_txt = public_cfg.get("announcement", "")
tab_terpilih = tab_publik_aktif

# Filter awal yang hanya butuh daftar tab sheet
if st.session_state["admin_logged_in"]:
    admin_filter_box = st.expander("⚙️ FILTER ADMIN (Klik untuk buka/tutup)", expanded=True)
    with admin_filter_box:
        f_col1, f_col2 = st.columns([2, 1])
        with f_col1:
            opsi_h = list(range(-7, 13))
            h_label_map = {h: f"{h_to_tgl(h)} ({format_h(h)})" for h in opsi_h}
            h_start, h_end = st.select_slider(
                "Rentang Hari (Kalender):",
                options=opsi_h,
                value=(max(-7, min(12, h_start)), max(-7, min(12, h_end))),
                format_func=lambda x: h_label_map[x],
            )
        with f_col2:
            daftar_tab = list_sheet_tabs(sheet_id_aktif)
            tab_options = ["(Default)"] + daftar_tab
            idx_tab = tab_options.index(tab_publik_aktif) if tab_publik_aktif in tab_options else 0
            pilihan_tab_ui = st.selectbox(
                f"Tab Sheet ({mode_key.upper()}):",
                options=tab_options,
                index=idx_tab,
            )
            tab_terpilih = "" if pilihan_tab_ui == "(Default)" else pilihan_tab_ui

# BACA DATA MENTAH SESUAI TAB TERPILIH
if mode_key == "darat":
    df_raw, last_dt = process_darat(tab_terpilih)
    semua_lokasi = sorted(df_raw["Lokasi Terminal"].astype(str).unique().tolist()) if not df_raw.empty else []
elif mode_key == "laut":
    df_raw, last_dt = process_laut(tab_terpilih)
    semua_lokasi = sorted(df_raw["NAMA KAPAL"].astype(str).unique().tolist()) if not df_raw.empty else []
else:
    df_raw, gerbang_cols, last_dt = process_tol(tab_terpilih)
    semua_lokasi = sorted(gerbang_cols)

semua_periode = sorted(df_raw["Periode"].unique().tolist(), reverse=True) if not df_raw.empty else []

# Lanjutan kontrol Admin (masuk ke dalam kotak expander yang sama)
if st.session_state["admin_logged_in"]:
    with admin_filter_box:
        f_col3, f_col4 = st.columns(2)
        with f_col3:
            default_per_ui = [p for p in sel_periodes_cfg if p in semua_periode] or semua_periode[:3]
            sel_periodes_cfg = st.multiselect(
                "Filter Tahun / Periode:",
                options=semua_periode,
                default=default_per_ui,
            )
        with f_col4:
            default_loc_ui = [l for l in sel_locs_cfg if l in semua_lokasi]
            sel_locs_cfg = st.multiselect(
                f"Filter {loc_col} (kosong = semua):",
                options=semua_lokasi,
                default=default_loc_ui,
            )

        announcement_txt = st.text_input(
            "Pengumuman / Info Header (opsional):",
            value=announcement_txt,
            placeholder="Contoh: Penyeberangan normal, cuaca cerah",
        )

        col_pub, col_rst, col_dl = st.columns([1.2, 1.2, 1.6])
        with col_pub:
            if st.button("✅ Terapkan Publik", type="primary", use_container_width=True):
                new_cfg = load_public_config()
                new_cfg["h_start"] = int(h_start)
                new_cfg["h_end"] = int(h_end)
                new_cfg["selected_periodes"] = list(sel_periodes_cfg)
                new_cfg["selected_tabs"][mode_key] = tab_terpilih
                new_cfg["selected_locs"][mode_key] = list(sel_locs_cfg)
                new_cfg["announcement"] = announcement_txt.strip()
                save_public_config(new_cfg)
                st.toast("Filter berhasil diterapkan ke Dashboard Publik!", icon="✅")
                st.rerun()

        with col_rst:
            if st.button("↩️ Reset Utama", use_container_width=True):
                reset_public_config()
                st.toast("Dashboard dikembalikan ke kondisi utama (default)!", icon="↩️")
                st.rerun()

# BACA DATA MENTAH SESUAI TAB TERPILIH
if mode_key == "darat":
    df_raw, last_dt = process_darat(tab_terpilih)
    semua_lokasi = sorted(df_raw["Lokasi Terminal"].astype(str).unique().tolist()) if not df_raw.empty else []
elif mode_key == "laut":
    df_raw, last_dt = process_laut(tab_terpilih)
    semua_lokasi = sorted(df_raw["NAMA KAPAL"].astype(str).unique().tolist()) if not df_raw.empty else []
else:
    df_raw, gerbang_cols, last_dt = process_tol(tab_terpilih)
    semua_lokasi = sorted(gerbang_cols)

semua_periode = sorted(df_raw["Periode"].unique().tolist(), reverse=True) if not df_raw.empty else []

# Lanjutan kontrol Admin (butuh daftar periode & lokasi)
if st.session_state["admin_logged_in"]:
    with st.sidebar:
        default_per_ui = [p for p in sel_periodes_cfg if p in semua_periode] or semua_periode[:3]
        sel_periodes_cfg = st.multiselect(
            "Filter Tahun / Periode:",
            options=semua_periode,
            default=default_per_ui,
        )

        default_loc_ui = [l for l in sel_locs_cfg if l in semua_lokasi]
        sel_locs_cfg = st.multiselect(
            f"Filter {loc_col} (kosong = semua):",
            options=semua_lokasi,
            default=default_loc_ui,
        )

        announcement_txt = st.text_input(
            "Pengumuman / Info Header (opsional):",
            value=announcement_txt,
            placeholder="Contoh: Penyeberangan normal, cuaca cerah",
        )

        col_pub, col_rst = st.columns(2)
        with col_pub:
            if st.button("✅ Terapkan Publik", type="primary", use_container_width=True):
                new_cfg = load_public_config()
                new_cfg["h_start"] = int(h_start)
                new_cfg["h_end"] = int(h_end)
                new_cfg["selected_periodes"] = list(sel_periodes_cfg)
                new_cfg["selected_tabs"][mode_key] = tab_terpilih
                new_cfg["selected_locs"][mode_key] = list(sel_locs_cfg)
                new_cfg["announcement"] = announcement_txt.strip()
                save_public_config(new_cfg)
                st.toast("Filter berhasil diterapkan ke Dashboard Publik!", icon="✅")
                st.rerun()

        with col_rst:
            if st.button("↩️ Reset Utama", use_container_width=True):
                reset_public_config()
                st.toast("Dashboard dikembalikan ke kondisi utama (default)!", icon="↩️")
                st.rerun()

# ==========================================
# TERAPKAN FILTER (PERIODE, LOKASI, & RENTANG HARI)
# ==========================================
daftar_periode = [p for p in sel_periodes_cfg if p in semua_periode] if sel_periodes_cfg else semua_periode[:3]
if not daftar_periode:
    daftar_periode = semua_periode[:3]

df_filtered = df_raw[df_raw["Periode"].isin(daftar_periode)].copy()

# Filter Lokasi
active_locs = [l for l in sel_locs_cfg if l in semua_lokasi]
if mode_key == "darat":
    if active_locs:
        df_filtered = df_filtered[df_filtered["Lokasi Terminal"].isin(active_locs)].copy()
    df_all_full = df_filtered.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    df_loc_base = df_filtered[df_filtered["H"].between(h_start, h_end)].copy()
    df_loc_all = df_loc_base.groupby(["Periode", "Lokasi Terminal"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    laut_rute = pd.DataFrame(columns=["Periode", "Rute", "Total"])
    tol_loc = pd.DataFrame(columns=["Periode", "Gerbang", "Total"])
elif mode_key == "laut":
    if active_locs:
        df_filtered = df_filtered[df_filtered["NAMA KAPAL"].isin(active_locs)].copy()
    df_all_full = df_filtered.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    df_loc_base = df_filtered[df_filtered["H"].between(h_start, h_end)].copy()
    df_loc_all = df_loc_base.groupby(["Periode", "NAMA KAPAL"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    laut_rute = df_loc_base.groupby(["Periode", "Rute"], as_index=False)["Total"].sum()
    tol_loc = pd.DataFrame(columns=["Periode", "Gerbang", "Total"])
else:
    cols_use = active_locs if active_locs else gerbang_cols
    df_filtered["Total"] = df_filtered[cols_use].sum(axis=1) if cols_use else 0
    df_all_full = df_filtered.groupby(["Periode", "H"], as_index=False)["Total"].sum()
    df_loc_base = df_filtered[df_filtered["H"].between(h_start, h_end)].copy()
    loc_list = []
    for p, grp in df_loc_base.groupby("Periode"):
        s = grp[cols_use].sum().reset_index()
        s.columns = ["Gerbang", "Total"]
        s["Periode"] = p
        loc_list.append(s)
    df_loc_all = pd.concat(loc_list, ignore_index=True) if loc_list else pd.DataFrame(columns=["Periode", "Gerbang", "Total"])
    tol_loc = df_loc_all.copy()
    laut_rute = pd.DataFrame(columns=["Periode", "Rute", "Total"])

# Data terfilter rentang tanggal (untuk KPI, grafik, tabel)
df_all = df_all_full[df_all_full["H"].between(h_start, h_end)].copy()

# Tombol Download CSV untuk Admin
if st.session_state["admin_logged_in"]:
    with col_dl:
        csv_data = df_loc_base.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Download Data Terfilter (CSV)",
            data=csv_data,
            file_name=f"laporan_{mode_key}_H{h_start:+d}_sd_H{h_end:+d}.csv",
            mime="text/csv",
            use_container_width=True,
        )

# ==========================================
# RENDER HEADER
# ==========================================
last_str = last_dt.strftime("%d %b %Y, %H:%M WIB") if pd.notna(last_dt) else "Belum tersedia"
logo_dishub_b64 = img_to_base64("logo dishub.jpg")
logo_aceh_b64 = img_to_base64("logo dinas pemerintahan.jpg")
img_kiri = f'<img src="data:image/jpeg;base64,{logo_dishub_b64}" style="height:40px;width:auto;border-radius:6px;display:block;">' if logo_dishub_b64 else ""
img_kanan = f'<img src="data:image/jpeg;base64,{logo_aceh_b64}" style="height:40px;width:auto;border-radius:6px;background:#fff;padding:2px;display:block;">' if logo_aceh_b64 else ""
ann_html = f'<div class="hdr-ann">📢 {announcement_txt.strip()}</div>' if announcement_txt.strip() else ""

hdr_slot.markdown(
    f'<div class="hdr-wrap">'
    f'{img_kiri}'
    f'<div class="hdr-center">'
    f'<div class="hdr-title">Informasi Arus Libur Tahun Baru {daftar_periode[0] if daftar_periode else ""}</div>'
    f'<div class="hdr-sub">Dishub Aceh • <span style="color:#f3d57a;font-weight:700;">Update: {last_str}</span></div>'
    f'{ann_html}'
    f'</div>'
    f'{img_kanan}'
    f'</div>',
    unsafe_allow_html=True,
)

df_plot = df_all.copy()
p_utama = daftar_periode[0] if len(daftar_periode) > 0 else None
p_banding = daftar_periode[1] if len(daftar_periode) > 1 else None

df_utama = df_plot[df_plot["Periode"] == p_utama].sort_values("H") if p_utama else pd.DataFrame()
df_utama_full = df_all_full[df_all_full["Periode"] == p_utama].sort_values("H") if p_utama else pd.DataFrame()
df_loc = df_loc_all[df_loc_all["Periode"] == p_utama].sort_values("Total", ascending=True).tail(10) if p_utama else pd.DataFrame()

tot_utama = df_utama["Total"].sum() if not df_utama.empty else 0
avg_utama = df_utama["Total"].mean() if not df_utama.empty else 0
h_val_map = dict(zip(df_utama_full["H"], df_utama_full["Total"])) if not df_utama_full.empty else {}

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
# BLOK 1 (KIRI) — KPI + TAHUNAN + DARURAT + (CUACA LAUT)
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

    rentang_ket = f"{format_h(h_start)} ({h_to_tgl(h_start)}) s.d. {format_h(h_end)} ({h_to_tgl(h_end)})"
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
                Pantauan {rentang_ket}
            </div>
        </div>
    </div>

    <div class="panel">
        <div class="panel-hdr">TOTAL TAHUNAN (PERIODE AKTIF)</div>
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
    sel_h_param = st.query_params.get("tgl", None)
    sel_h = int(sel_h_param) if (sel_h_param is not None and sel_h_param.lstrip("-").isdigit()) else None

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

    # KALENDER KEPADATAN (DESAIN AWAL + EFEK BURAM DI LUAR RENTANG FILTER ADMIN)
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
        in_range = (h_start <= h <= h_end)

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

        dim_style = "" if in_range else "opacity:0.25;filter:grayscale(100%);"
        if not in_range:
            tip += " (Di luar rentang filter)"

        href = f"?tgl={h}" if not is_sel else "?"
        items_html += (
            f'<a href="{href}" target="_self" title="{tip}" '
            f'style="text-decoration:none;cursor:pointer;display:flex;flex-direction:column;align-items:center;justify-content:center;'
            f'padding:3px 1px;border-radius:6px;{box_style}{dim_style}">'
            f'<span style="font-size:10px;font-weight:800;color:#041c54;line-height:1.1;">{tgl_num}</span>'
            f'<span style="font-size:8px;font-weight:700;background:{chip_bg};color:{chip_col};'
            f'padding:1px 4px;border-radius:99px;margin-top:1px;line-height:1.1;">{lbl_h}</span>'
            f'</a>'
        )

    st.markdown(
        '<div class="panel" style="margin-bottom:4px;">'
        '<div class="panel-hdr">KALENDER KEPADATAN</div>'
        '<div class="panel-body">'
        f'<div class="kal-legend">{legend_html}</div>'
        f'<div class="kal-grid">{items_html}</div>'
        '</div></div>',
        unsafe_allow_html=True,
    )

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
        margin=dict(l=42, r=14, t=22, b=46),   
        height=284,
        xaxis=dict(
            automargin=True,
            tickmode="auto",
            nticks=8,                         
            tickangle=-45,
            tickfont=dict(size=9),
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
            margin=dict(l=8, r=10, t=10, b=32),
            height=290,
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
            height=271,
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
