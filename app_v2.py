import base64
import re
from pathlib import Path

import gspread
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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
# 2. CUSTOM CSS (COMPACT LANDSCAPE — 1 LAYAR PENUH)
# ==========================================
st.markdown("""
<style>
    .stApp { background-color: #f1f5f9; }
    header[data-testid="stHeader"] { display: none; }

    .block-container {
        padding: 0.45rem 0.9rem 0.3rem 0.9rem !important;
        max-width: 100% !important;
    }
    div[data-testid="stVerticalBlock"] { gap: 0.35rem !important; }
    div[data-testid="stHorizontalBlock"] { gap: 0.55rem !important; }

    /* HEADER UTAMA */
    .header-banner {
        background: linear-gradient(110deg, #041c54 0%, #0a2f7c 50%, #041c54 100%);
        color: #ffffff;
        padding: 8px 18px;
        border-radius: 12px;
        border-bottom: 3px solid #d4af37;
        box-shadow: 0 4px 14px rgba(4, 28, 84, 0.18);
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
    }
    .header-center { flex: 1; text-align: center; }
    .header-title {
        font-size: 19px; font-weight: 800; color: #ffffff;
        margin: 0; line-height: 1.15; letter-spacing: 0.2px;
    }
    .header-sub { font-size: 11px; color: #dbeafe; margin: 2px 0 0 0; }

    /* KARTU KPI */
    .kpi-card {
        background: #ffffff; padding: 6px 10px; border-radius: 10px;
        box-shadow: 0 2px 8px rgba(4, 28, 84, 0.05);
        border: 1px solid #e2e8f0;
        border-top: 3px solid #041c54;
    }
    .kpi-label { font-size: 10px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
    .kpi-value { font-size: 18px; font-weight: 800; color: #041c54; margin: 1px 0 2px 0; }
    .kpi-badge-up { display: inline-block; background: #dcfce7; color: #166534; padding: 1px 7px; border-radius: 20px; font-size: 10.5px; font-weight: 700; }
    .kpi-badge-down { display: inline-block; background: #fee2e2; color: #991b1b; padding: 1px 7px; border-radius: 20px; font-size: 10.5px; font-weight: 700; }
    .kpi-badge-neutral { display: inline-block; background: #f1f5f9; color: #041c54; border: 1px solid #e2e8f0; padding: 1px 7px; border-radius: 20px; font-size: 10.5px; font-weight: 600; }

    /* BAR JUDUL GRAFIK (NAVY–EMAS) */
    .chart-box {
        background: linear-gradient(110deg, #041c54 0%, #0a2f7c 100%);
        padding: 4px 10px;
        border-radius: 8px 8px 2px 2px;
        border-bottom: 2.5px solid #d4af37;
    }
    .chart-title {
        font-size: 11.5px; font-weight: 800; color: #ffffff;
        margin: 0; letter-spacing: 0.3px; text-transform: uppercase;
    }

    /* KOTAK KETERANGAN VOLUME */
    .legend-kal {
        background: #ffffff; border: 1px solid #cbd5e1;
        border-left: 3.5px solid #d4af37; border-radius: 6px;
        padding: 3px 8px; font-size: 10.5px; color: #334155;
    }

    /* GRID KALENDER: 10 KOLOM x 2 BARIS */
    .kal-grid {
        display: grid;
        grid-template-columns: repeat(10, minmax(0, 1fr));
        gap: 3px;
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        padding: 3px;
    }

    /* KARTU KONTAK DARURAT */
    .contact-card {
        background: #ffffff; border-radius: 8px; padding: 5px;
        border: 1px solid #e2e8f0; border-top: 3px solid #d4af37;
        box-shadow: 0 2px 6px rgba(4, 28, 84, 0.04);
        text-align: center;
    }
    .contact-name { font-size: 9.5px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.4px; }
    .contact-num { font-size: 16px; font-weight: 800; color: #041c54; margin-top: 1px; }

    /* KOTAK TIPS */
    .insight-box {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #cbd5e1; border-left: 4px solid #d4af37;
        border-radius: 8px; padding: 6px 12px; color: #041c54;
        box-shadow: 0 2px 6px rgba(4, 28, 84, 0.04);
        height: 100%;
    }

    /* PILIHAN MODA */
    div.row-widget.stRadio > div { flex-direction: row; justify-content: center; gap: 8px; }
    div.row-widget.stRadio > div > label {
        background: #ffffff; padding: 4px 12px; border-radius: 8px;
        border: 1px solid #cbd5e1; font-weight: 600; color: #041c54;
        font-size: 12px;
    }
</style>
""", unsafe_allow_html=True)

def img_to_base64(path):
    p = Path(path)
    if p.exists():
        return base64.b64encode(p.read_bytes()).decode()
    return ""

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

@st.cache_data(ttl=30)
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

    cols = []
    seen = {}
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
# 4. PILIH MODA & HEADER (1 HEADER SAJA, TIDAK DOBEL)
# ==========================================
_, col_mid, _ = st.columns([1, 2.4, 1])
with col_mid:
    moda = st.radio(
        "Pilih Moda Transportasi:",
        ["Moda Darat (Terminal)", "Moda Laut (Penyeberangan)", "Tol Sibanceh (Kendaraan)"],
        horizontal=True,
        label_visibility="collapsed"
    )

if "Moda Darat" in moda:
    df_all, df_loc_all, loc_col, satuan, loc_title, last_dt = darat_daily, darat_loc, "Lokasi Terminal", "Penumpang", "Terminal Terpadat", darat_last
    has_flow = True
elif "Moda Laut" in moda:
    df_all, df_loc_all, loc_col, satuan, loc_title, last_dt = laut_daily, laut_loc, "NAMA KAPAL", "Penumpang", "Kapal Penyeberangan Terpadat", laut_last
    has_flow = True
else:
    df_all, df_loc_all, loc_col, satuan, loc_title, last_dt = tol_daily, tol_loc, "Gerbang", "Kendaraan", "Gerbang Tol Terpadat", tol_last
    has_flow = False

last_str = last_dt.strftime("%d %b %Y, %H:%M WIB") if pd.notna(last_dt) else "Belum tersedia"
logo_dishub_b64 = img_to_base64("logo dishub.jpg")
logo_aceh_b64 = img_to_base64("logo dinas pemerintahan.jpg")
img_kiri = f'<img src="data:image/jpeg;base64,{logo_dishub_b64}" style="height:44px; width:auto; border-radius:6px; display:block;">' if logo_dishub_b64 else ""
img_kanan = f'<img src="data:image/jpeg;base64,{logo_aceh_b64}" style="height:44px; width:auto; border-radius:6px; background:white; padding:2px; display:block;">' if logo_aceh_b64 else ""

st.markdown(f"""
<div class="header-banner">
    <div style="flex:0 0 auto;">{img_kiri}</div>
    <div class="header-center">
        <div class="header-title">Informasi Arus Libur Tahun Baru 2026</div>
        <div class="header-sub">
            Pantauan langsung periode H-7 (18 Des) s.d. H+12 (6 Jan) &nbsp;•&nbsp;
            <span style="color:#f3d57a; font-weight:700;">Update: {last_str}</span>
        </div>
    </div>
    <div style="flex:0 0 auto;">{img_kanan}</div>
</div>
""", unsafe_allow_html=True)

# Langsung tampilkan semua periode (perbandingan)
daftar_periode = sorted(df_all["Periode"].unique().tolist(), reverse=True)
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

# ==========================================
# 5. LAYOUT UTAMA 2 BLOK (LANDSCAPE)
# ==========================================
blok_kiri, blok_kanan = st.columns([1.05, 1], gap="small")

# ------------------------------------------
