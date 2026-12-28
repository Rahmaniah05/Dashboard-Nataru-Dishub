import base64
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
# 2. CUSTOM CSS
# ==========================================
st.markdown("""
<style>
    .stApp { background-color: #f1f5f9; }

    /* HEADER UTAMA */
    .header-banner {
        background: linear-gradient(110deg, #041c54 0%, #0a2f7c 50%, #041c54 100%);
        color: #ffffff;
        padding: 26px 36px;
        border-radius: 20px;
        border-bottom: 3px solid #d4af37;
        box-shadow: 0 12px 32px rgba(4, 28, 84, 0.28);
        margin-bottom: 14px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 24px;
    }
    .header-center { flex: 1; text-align: center; }
    .header-badge {
        display: inline-block;
        background: rgba(212, 175, 55, 0.16);
        border: 1px solid rgba(212, 175, 55, 0.55);
        color: #f3d57a;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 2px;
        text-transform: uppercase;
        padding: 4px 16px;
        border-radius: 999px;
        margin-bottom: 8px;
    }
    .header-title {
        font-size: 32px; font-weight: 800; color: #ffffff;
        margin: 0; line-height: 1.15; letter-spacing: 0.2px;
        text-shadow: 0 2px 12px rgba(0, 0, 0, 0.25);
    }
    .header-sub { font-size: 14px; color: #dbeafe; margin: 8px 0 0 0; }
    .header-logo-dishub { height: 88px; width: auto; display: block; border-radius: 50%; }
    .header-logo-aceh {
        height: 84px; width: 84px; object-fit: contain;
        background: #ffffff; padding: 6px; border-radius: 50%;
        border: 2.5px solid #d4af37;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25); display: block;
    }
    .update-pill {
        display: inline-block; background: #041c54; color: #f3d57a;
        border: 1px solid #d4af37; padding: 6px 20px; border-radius: 999px;
        font-size: 13px; font-weight: 700; margin: 0 auto 14px auto;
        box-shadow: 0 4px 12px rgba(4, 28, 84, 0.18);
    }

    /* STATUS KEPADATAN */
    .status-box {
        padding: 16px 22px; border-radius: 14px; margin-bottom: 18px;
        display: flex; align-items: center; justify-content: space-between;
        box-shadow: 0 4px 14px rgba(4, 28, 84, 0.06);
    }
    .status-lancar { background: #ecfdf5; border-left: 6px solid #10b981; color: #065f46; }
    .status-ramai { background: #fffbeb; border-left: 6px solid #d4af37; color: #78350f; }
    .status-padat { background: #fef2f2; border-left: 6px solid #ef4444; color: #991b1b; }
    .status-title { font-size: 18px; font-weight: 800; margin: 0; }
    .status-desc { font-size: 13px; margin: 4px 0 0 0; opacity: 0.92; }

    /* KARTU KPI */
    .kpi-card {
        background: #ffffff; padding: 18px 20px; border-radius: 16px;
        box-shadow: 0 4px 16px rgba(4, 28, 84, 0.06);
        border: 1px solid #e2e8f0;
        border-top: 4px solid #041c54;
        margin-bottom: 16px;
        transition: transform 0.15s ease;
    }
    .kpi-card:hover { transform: translateY(-2px); box-shadow: 0 8px 22px rgba(4, 28, 84, 0.10); }
    .kpi-label { font-size: 11px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.8px; }
    .kpi-value { font-size: 28px; font-weight: 800; color: #041c54; margin: 6px 0 6px 0; }
    .kpi-badge-up { display: inline-block; background: #dcfce7; color: #166534; padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight: 700; }
    .kpi-badge-down { display: inline-block; background: #fee2e2; color: #991b1b; padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight: 700; }
    .kpi-badge-neutral { display: inline-block; background: #f1f5f9; color: #041c54; border: 1px solid #e2e8f0; padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; }

    /* KOTAK RINGKASAN & TIPS */
    .insight-box {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #cbd5e1;
        border-left: 5px solid #d4af37;
        border-radius: 14px;
        padding: 16px 20px;
        margin-bottom: 18px;
        color: #041c54;
        box-shadow: 0 4px 14px rgba(4, 28, 84, 0.05);
    }

/* BAR JUDUL GRAFIK (NAVY–EMAS, MENYATU DENGAN KONTEN DI BAWAHNYA) */
    .chart-box {
        background: linear-gradient(110deg, #041c54 0%, #0a2f7c 100%);
        padding: 11px 18px;
        border-radius: 12px 12px 4px 4px;
        border-bottom: 3px solid #d4af37;
        box-shadow: 0 3px 10px rgba(4, 28, 84, 0.14);
        margin-bottom: 6px;
    }
    .chart-title {
        font-size: 15px;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
        letter-spacing: 0.3px;
        text-transform: uppercase;
    }
    /* KOTAK KETERANGAN VOLUME (TERPISAH & BERSIH) */
    .legend-kal {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 4px solid #d4af37;
        border-radius: 8px;
        padding: 8px 14px;
        font-size: 12px;
        color: #334155;
        margin-bottom: 10px;
        box-shadow: 0 1px 4px rgba(4, 28, 84, 0.04);
    }

    /* KARTU KONTAK DARURAT */
    .contact-card {
        background: #ffffff;
        border-radius: 14px;
        padding: 16px;
        border: 1px solid #e2e8f0;
        border-top: 4px solid #d4af37;
        box-shadow: 0 4px 14px rgba(4, 28, 84, 0.05);
        text-align: center;
    }
    .contact-name { font-size: 11px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.6px; }
    .contact-num { font-size: 24px; font-weight: 800; color: #041c54; margin-top: 4px; }

    /* PILIHAN MODA */
    div.row-widget.stRadio > div { flex-direction: row; gap: 10px; }
    div.row-widget.stRadio > div > label {
        background: #ffffff; padding: 8px 18px; border-radius: 12px;
        border: 1px solid #cbd5e1; font-weight: 600; color: #041c54;
        box-shadow: 0 2px 6px rgba(4, 28, 84, 0.04);
    }

/* TOMBOL KALENDER 2 BARIS */
    div.stButton > button {
        width: 100%;
        border-radius: 10px;
        border: 1.5px solid #cbd5e1;
        background: #f8fafc;
        color: #041c54;
        font-weight: 800;
        font-size: 11px;
        padding: 6px 2px;
        line-height: 1.3;
        box-shadow: 0 1px 3px rgba(4, 28, 84, 0.05);
    }
    div.stButton > button p {
        white-space: pre-line !important;
        margin: 0 !important;
        text-align: center;
    }
    div.stButton > button:hover {
        border-color: #d4af37;
        background: #fffbeb;
        color: #041c54;
    }
    /* TOMBOL TANGGAL YANG SEDANG AKTIF */
    div.stButton > button[kind="primary"] {
        background: #fffbeb;
        border: 2px solid #d4af37;
        color: #041c54;
        box-shadow: 0 2px 8px rgba(212, 175, 55, 0.35);
    }

    /* GRID KALENDER: 10 KOLOM DI LAPTOP, 5 KOLOM x 4 BARIS DI HP */
    .kal-grid {
        display: grid;
        grid-template-columns: repeat(10, minmax(0, 1fr));
        gap: 6px;
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 12px;
        padding: 8px;
        margin-bottom: 10px;
        box-shadow: 0 2px 8px rgba(4, 28, 84, 0.04);
    }
    @media (max-width: 640px) {
        .kal-grid {
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: 4px;
            padding: 6px;
        }
        .header-banner { padding: 16px 14px; gap: 10px; }
        .header-title { font-size: 20px; }
        .header-sub { font-size: 12px; }
        .header-logo-dishub { height: 52px; }
        .header-logo-aceh { height: 50px; width: 50px; }
    }
    /* Ratakan kiri label sumbu Y pada grafik batang Plotly */
    .js-plotly-plot .yaxislayer-above .ytick text {
        text-anchor: start !important;
        transform: translateX(-115px);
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

    # Buat kolom Rute dari PELABUHAN ASAL dan TUJUAN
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
    st.markdown("### ℹ️ Tentang Dashboard")
    st.caption("Data tersinkronisasi otomatis setiap 30 detik langsung dari Google Sheets Dishub Aceh.")
    if st.button("🔄 Refresh Data Sekarang"):
        st.cache_data.clear()
        st.rerun()

darat_daily, darat_loc, darat_last = process_darat()
laut_daily, laut_loc, laut_rute, laut_last = process_laut()
tol_daily, tol_loc, tol_last = process_tol()

# ==========================================
# 4. HEADER, INFO UPDATE, PILIH MODA & PERIODE
# ==========================================
logo_dishub_b64 = img_to_base64("logo dishub.jpg")
logo_aceh_b64 = img_to_base64("logo dinas pemerintahan.jpg")

img_kiri = f'<img class="header-logo" src="data:image/jpeg;base64,{logo_dishub_b64}" style="height:68px; width:auto; border-radius:8px;">' if logo_dishub_b64 else ""
img_kanan = f'<img class="header-logo" src="data:image/jpeg;base64,{logo_aceh_b64}" style="height:68px; width:auto; border-radius:6px; background:white; padding:4px;">' if logo_aceh_b64 else ""

st.markdown(f"""
<div class="header-banner">
    <div style="flex:0 0 auto;">{img_kiri}</div>
    <div class="header-center">
        <div class="header-title">Informasi Arus Libur Tahun Baru 2026</div>
        <div class="header-sub">Pantauan langsung pergerakan masyarakat pada periode H-7 (18 Des) s.d. H+12 (6 Jan)</div>
    </div>
    <div style="flex:0 0 auto;">{img_kanan}</div>
</div>
""", unsafe_allow_html=True)

# Placeholder info waktu update (di bawah header, di atas pilihan moda)
update_placeholder = st.empty()

col_m, col_p = st.columns([2.2, 1])
with col_m:
    moda = st.radio(
        "Pilih Moda Transportasi:",
        ["🚌 Moda Darat (Terminal)", "🚢 Moda Laut (Penyeberangan)", "🛣️ Tol Sibanceh (Kendaraan)"],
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
update_placeholder.markdown(f'<div class="update-pill">🕒 Data terakhir masuk: {last_str}</div>', unsafe_allow_html=True)

daftar_periode = sorted(df_all["Periode"].unique().tolist(), reverse=True)
with col_p:
    pilihan_periode = st.selectbox(
        "Filter Tahun / Periode:",
        ["Semua Periode (Perbandingan)"] + daftar_periode,
        label_visibility="collapsed"
    )

if pilihan_periode == "Semua Periode (Perbandingan)":
    df_plot = df_all.copy()
    p_utama = daftar_periode[0] if len(daftar_periode) > 0 else None
    p_banding = daftar_periode[1] if len(daftar_periode) > 1 else None
else:
    df_plot = df_all[df_all["Periode"] == pilihan_periode].copy()
    p_utama = pilihan_periode
    p_banding = None

df_utama = df_plot[df_plot["Periode"] == p_utama].sort_values("H") if p_utama else pd.DataFrame()
df_loc = df_loc_all[df_loc_all["Periode"] == p_utama].sort_values("Total", ascending=True).tail(10) if p_utama else pd.DataFrame()

tot_utama = df_utama["Total"].sum() if not df_utama.empty else 0
avg_utama = df_utama["Total"].mean() if not df_utama.empty else 0
h_val_map = dict(zip(df_utama["H"], df_utama["Total"])) if not df_utama.empty else {}

def get_dot(val, avg):
    if val is None:
        return "⚪"
    if avg <= 0:
        return "🟢"
    ratio = val / avg
    if ratio >= 1.2:
        return "🔴"
    elif ratio >= 0.85:
        return "🟡"
    return "🟢"

if "selected_h" not in st.session_state:
    st.session_state.selected_h = None

# ==========================================
# 5. INDIKATOR STATUS KEPADATAN
# ==========================================
if st.session_state.selected_h is not None and st.session_state.selected_h in h_val_map:
    fokus_h = format_h(st.session_state.selected_h)
    fokus_val = h_val_map[st.session_state.selected_h]
    label_waktu = f"Tanggal Dipilih ({fokus_h})"
elif not df_utama.empty:
    fokus_h = format_h(int(df_utama["H"].iloc[-1]))
    fokus_val = df_utama["Total"].iloc[-1]
    label_waktu = f"Terkini ({fokus_h})"
else:
    fokus_h, fokus_val, label_waktu = "-", 0, "Terkini"

if avg_utama > 0 and fokus_h != "-":
    ratio = fokus_val / avg_utama
    if ratio >= 1.2:
        st_cls, st_icon, st_label = "status-padat", "🔴", "PADAT / PUNCAK ARUS"
        st_desc = f"Volume {fokus_h} tercatat <b>{fmt_id(fokus_val)} {satuan.lower()}</b>, lebih tinggi dari rata-rata harian ({fmt_id(avg_utama)}). Mohon datang lebih awal atau pertimbangkan jadwal alternatif."
    elif ratio >= 0.85:
        st_cls, st_icon, st_label = "status-ramai", "🟡", "RAMAI LANCAR"
        st_desc = f"Volume {fokus_h} tercatat <b>{fmt_id(fokus_val)} {satuan.lower()}</b>, mendekati rata-rata harian ({fmt_id(avg_utama)}). Perjalanan relatif lancar namun mulai meningkat."
    else:
        st_cls, st_icon, st_label = "status-lancar", "🟢", "LANCAR / NORMAL"
        st_desc = f"Volume {fokus_h} tercatat <b>{fmt_id(fokus_val)} {satuan.lower()}</b>, di bawah rata-rata harian ({fmt_id(avg_utama)}). Waktu yang nyaman untuk bepergian."
else:
    st_cls, st_icon, st_label = "status-lancar", "🟢", "NORMAL"
    st_desc = "Belum ada lonjakan volume yang tercatat pada periode ini."

st.markdown(f"""
<div class="status-box {st_cls}">
    <div>
        <div class="status-title">{st_icon} Status {label_waktu}: {st_label}</div>
        <div class="status-desc">{st_desc}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 6. KARTU RINGKASAN UTAMA (KPI)
# ==========================================
max_row = df_utama.sort_values("Total", ascending=False).head(1) if not df_utama.empty else pd.DataFrame()
puncak_h = format_h(int(max_row["H"].values[0])) if not max_row.empty else "-"
puncak_val = max_row["Total"].values[0] if not max_row.empty else 0

kpi_style_base = "background:linear-gradient(145deg,#ffffff 0%,#f8fafc 100%);border:1px solid #e2e8f0;border-top:4px solid #041c54;position:relative;overflow:hidden;"
kpi_style_gold = "background:linear-gradient(145deg,#ffffff 0%,#fffbeb 100%);border:1px solid #fde68a;border-top:4px solid #d4af37;position:relative;overflow:hidden;"

c1, c2, c3, c4 = st.columns(4)
with c1:
    if p_banding:
        tot_banding = df_plot[df_plot["Periode"] == p_banding]["Total"].sum()
        pct = ((tot_utama - tot_banding) / tot_banding * 100) if tot_banding > 0 else 0
        b_cls = "kpi-badge-up" if pct >= 0 else "kpi-badge-down"
        arrow = "▲" if pct >= 0 else "▼"
        badge_html = f'<span class="{b_cls}">{arrow} {pct:+.1f}% vs {p_banding}</span>'
    else:
        badge_html = f'<span class="kpi-badge-neutral">{satuan}</span>'
    st.markdown(f"""
    <div class="kpi-card" style="{kpi_style_base}">
        <div style="position:absolute;right:14px;top:12px;font-size:26px;opacity:0.15;">📊</div>
        <div class="kpi-label">Total {satuan} ({p_utama})</div>
        <div class="kpi-value">{fmt_id(tot_utama)}</div>
        {badge_html}
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="kpi-card" style="{kpi_style_base}">
        <div style="position:absolute;right:14px;top:12px;font-size:26px;opacity:0.15;">📈</div>
        <div class="kpi-label">Rata-rata {satuan} / Hari</div>
        <div class="kpi-value">{fmt_id(avg_utama)}</div>
        <span class="kpi-badge-neutral">Selama periode {p_utama}</span>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="kpi-card" style="{kpi_style_gold}">
        <div style="position:absolute;right:14px;top:12px;font-size:26px;opacity:0.18;">🔥</div>
        <div class="kpi-label">Puncak Arus {satuan} ({p_utama})</div>
        <div class="kpi-value" style="color:#041c54;">{puncak_h}</div>
        <span style="display:inline-block;background:#fef3c7;color:#92400e;border:1px solid #fde68a;padding:3px 10px;border-radius:20px;font-size:12px;font-weight:700;">{fmt_id(puncak_val)} {satuan}</span>
    </div>
    """, unsafe_allow_html=True)

with c4:
    top_loc_name = df_loc.iloc[-1][loc_col] if not df_loc.empty else "-"
    top_loc_val = df_loc.iloc[-1]["Total"] if not df_loc.empty else 0
    label_titik = "Terminal Terpadat" if "Moda Darat" in moda else ("Kapal Terpadat" if "Moda Laut" in moda else "Gerbang Tol Terpadat")
    st.markdown(f"""
    <div class="kpi-card" style="{kpi_style_base}">
        <div style="position:absolute;right:14px;top:12px;font-size:26px;opacity:0.15;">📍</div>
        <div class="kpi-label">{label_titik}</div>
        <div class="kpi-value" style="font-size:17px; margin:10px 0 8px 0;">{top_loc_name}</div>
        <span class="kpi-badge-neutral">{fmt_id(top_loc_val)} {satuan}</span>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# 7. RINGKASAN & TIPS
# ==========================================
if not df_loc.empty and p_utama:
    puncak_banding_text = ""
    if p_banding:
        df_b = df_plot[df_plot["Periode"] == p_banding]
        if not df_b.empty:
            pb_row = df_b.sort_values("Total", ascending=False).head(1)
            pb_h = format_h(int(pb_row["H"].values[0]))
            puncak_banding_text = f" Sebagai acuan, pada Nataru sebelumnya ({p_banding}), puncak kepadatan terjadi pada <b>{pb_h}</b>."

    st.markdown(f"""
    <div class="insight-box">
        <div style="font-size:14.5px;font-weight:800;color:#041c54;margin-bottom:8px;">💡 Ringkasan & Tips Perjalanan</div>
        <ul style="margin:0;padding-left:20px;line-height:1.6;font-size:13.5px;color:#1e293b;">
            <li style="margin-bottom:4px;">Titik paling ramai pada periode <b>{p_utama}</b> adalah <b>{top_loc_name}</b> ({fmt_id(top_loc_val)} {satuan.lower()}).</li>
            <li>Puncak pergerakan tertinggi sejauh ini terjadi pada <b>{puncak_h}</b>.{puncak_banding_text} Untuk perjalanan lebih nyaman, pertimbangkan berangkat di luar hari puncak.</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# 8. KALENDER & GRAFIK TREN
# ==========================================
batas_bawah = avg_utama * 0.85
batas_atas = avg_utama * 1.2
sat_kecil = satuan.lower()

if avg_utama > 0:
    legend_text = (
        f"Keterangan volume per hari: &nbsp; "
        f"🟢 <b>Lancar</b> (&lt; {fmt_id(batas_bawah)} {sat_kecil}) &nbsp;&nbsp; "
        f"🟡 <b>Ramai Lancar</b> ({fmt_id(batas_bawah)} – {fmt_id(batas_atas)} {sat_kecil}) &nbsp;&nbsp; "
        f"🔴 <b>Padat / Puncak</b> (&gt; {fmt_id(batas_atas)} {sat_kecil}) &nbsp;&nbsp; "
        f"⚪ Belum ada data"
    )
else:
    legend_text = "Keterangan warna: &nbsp; 🟢 Lancar &nbsp;&nbsp; 🟡 Ramai Lancar &nbsp;&nbsp; 🔴 Padat / Puncak &nbsp;&nbsp; ⚪ Belum ada data"

st.markdown(f"""
<div class="chart-box">
    <div class="chart-title"> Kalender Kepadatan (Klik Tanggal untuk Sorot)</div>
</div>
<div class="legend-kal">{legend_text}</div>
""", unsafe_allow_html=True)

# Ambil tanggal yang diklik dari URL (?h=...)
qp_h = st.query_params.get("h")
if qp_h is not None:
    try:
        h_baru = int(qp_h)
        st.session_state.selected_h = None if st.session_state.selected_h == h_baru else h_baru
    except ValueError:
        pass
    st.query_params.clear()

# Deteksi tanggal hari ini (H+3) tanpa teks "HARI INI"
hari_ini = pd.Timestamp.now().normalize()
_, h_hari_ini = assign_nataru_label(hari_ini)

# Render grid kalender HTML murni (10x2 laptop, 5x4 HP)
items_html = ""
for h in range(-7, 13):
    tgl_num = (25 + h) if (25 + h) <= 31 else (25 + h - 31)
    lbl_h = format_h(h)
    val = h_val_map.get(h)
    is_aktif = (st.session_state.selected_h == h)
    is_today = (h == h_hari_ini)

    if val is None:
        chip_bg, chip_col = "#f1f5f9", "#64748b"
    elif avg_utama > 0 and (val / avg_utama) >= 1.2:
        chip_bg, chip_col = "#fee2e2", "#991b1b"
    elif avg_utama > 0 and (val / avg_utama) >= 0.85:
        chip_bg, chip_col = "#fef3c7", "#92400e"
    else:
        chip_bg, chip_col = "#dcfce7", "#166534"

    if is_aktif:
        box_style = "border:2px solid #d4af37;background:#fffbeb;box-shadow:0 2px 6px rgba(212,175,55,0.28);"
        chip_bg, chip_col = "#041c54", "#f3d57a"
    elif is_today:
        box_style = "border:2px solid #041c54;background:#eff6ff;"
    else:
        box_style = "border:1px solid transparent;background:#ffffff;"

    items_html += (
        f'<a href="?h={h}" target="_self" style="text-decoration:none;display:flex;flex-direction:column;'
        f'align-items:center;justify-content:center;padding:5px 2px;border-radius:10px;{box_style}">'
        f'<span style="font-size:12px;font-weight:800;color:#041c54;line-height:1.15;">{tgl_num:02d}</span>'
        f'<span style="font-size:10px;font-weight:700;background:{chip_bg};color:{chip_col};'
        f'padding:1px 6px;border-radius:999px;margin-top:2px;line-height:1.2;">{lbl_h}</span>'
        f'</a>'
    )
st.markdown(f'<div class="kal-grid">{items_html}</div>', unsafe_allow_html=True)

label_judul_tren = "KENDARAAN" if "Tol" in moda else "PENUMPANG"
st.markdown(
    f'<div class="chart-box" style="margin-top:14px;"><div class="chart-title"> PERBANDINGAN {label_judul_tren} HARIAN</div></div>',
    unsafe_allow_html=True
)

fig = go.Figure()
periode_list = sorted(df_plot["Periode"].unique(), reverse=True)
warna_periode = ["#0d6efd", "#ef4444", "#10b981", "#f59e0b", "#8b5cf6"]  # Biru, Merah, Hijau, Oranye, Ungu

for i, p in enumerate(periode_list):
    sub = df_plot[df_plot["Periode"] == p].sort_values("H").copy()

    # Buang angka 0 di akhir periode berjalan (biar garis tidak terjun bebas)
    if i == 0:
        sub = sub[sub["Total"] > 0]
        width, visible = 3.5, True         # 2026/2027 paling tebal
    else:
        width, visible = 2.2, True         # Tahun lainnya warna-warni & tampil semua

    color = warna_periode[i % len(warna_periode)]

    fig.add_trace(go.Scatter(
        x=[format_h(h) for h in sub["H"]],
        y=sub["Total"],
        mode="lines+markers",
        name=f"{p}",
        visible=visible,
        line=dict(color=color, width=width, dash="solid", shape="spline"),  # Semua solid (tidak putus-putus)
        marker=dict(size=8 if i == 0 else 5),
        hovertemplate=f"<b>%{{x}}</b><br>{p}: %{{y:,.0f}} {satuan}<extra></extra>"
    ))

if st.session_state.selected_h is not None:
    fig.add_vline(x=format_h(st.session_state.selected_h), line_width=2, line_dash="dot", line_color="#041c54")

fig.update_layout(
    hovermode="x unified",
    plot_bgcolor="white",
    paper_bgcolor="white",
    margin=dict(l=10, r=10, t=30, b=10),
    height=340,
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="center",
        x=0.5,
        title="",
        itemwidth=30,
        font=dict(size=11)
    ),
    yaxis=dict(title=f"Jumlah {satuan}", rangemode="tozero", gridcolor="#f1f5f9", fixedrange=True),
    xaxis=dict(title="", showgrid=False, fixedrange=True),
    hoverlabel=dict(bgcolor="#041c54", font_size=12.5, font_color="white")
)
st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})
st.caption("💡 **Tips:** Ketuk nama tahun di atas grafik untuk menyembunyikan atau memunculkan perbandingannya.")
st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# 9. BREAKDOWN & BERANGKAT VS DATANG (PERBANDINGAN ANTAR TAHUN)
# ==========================================
col_l, col_r = st.columns(2)
with col_l:
    st.markdown(f'<div class="chart-box"><div class="chart-title"> {loc_title} (Perbandingan Tahun)</div></div>', unsafe_allow_html=True)
    if not df_loc_all.empty and loc_col in df_loc_all.columns:
        import re
        def bersihkan_label(teks):
            return re.sub(r'^(Terminal|Gerbang\s+Tol|Gerbang)\s+', '', str(teks), flags=re.IGNORECASE).strip()

        df_loc_clean = df_loc_all.copy()
        df_loc_clean["Label_Bersih"] = df_loc_clean[loc_col].apply(bersihkan_label)

        urutan_loc = df_loc_clean.groupby("Label_Bersih")["Total"].sum().sort_values(ascending=True).tail(10).index.tolist()
        df_loc_top = df_loc_clean[df_loc_clean["Label_Bersih"].isin(urutan_loc)].copy()

        fig_bar = px.bar(
            df_loc_top,
            x="Total",
            y="Label_Bersih",
            color="Periode",
            barmode="group",
            orientation="h",
            category_orders={"Label_Bersih": urutan_loc},
        )
        fig_bar.update_traces(
            hovertemplate=f"%{{x:,.0f}} {satuan}<extra>%{{fullData.name}}</extra>"
        )
        fig_bar.update_layout(
            hovermode="y unified",
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=10, r=10, t=30, b=10),
            height=350,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5,
                title="",
                itemwidth=30,
                font=dict(size=11)
            ),
            xaxis=dict(title=f"Jumlah {satuan}", fixedrange=True, gridcolor="#f1f5f9"),
            yaxis=dict(
                title="",
                fixedrange=True,
                automargin=True,
                tickfont=dict(size=12, color="#041c54")
            ),
            hoverlabel=dict(bgcolor="#041c54", font_size=12.5, font_color="white")
        )
        st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})
        st.caption("💡 **Tips:** Ketuk nama tahun di atas grafik untuk menyembunyikan atau memunculkan perbandingannya.")
    st.markdown("</div>", unsafe_allow_html=True)

with col_r:
    if "Moda Laut" in moda:
        st.markdown(f'<div class="chart-box"><div class="chart-title"> Penumpang per Pelabuhan Asal → Tujuan ({p_utama})</div></div>', unsafe_allow_html=True)
        df_rute_p = laut_rute[laut_rute["Periode"] == p_utama].sort_values("Total", ascending=False).copy() if p_utama else pd.DataFrame()
        if not df_rute_p.empty:
            total_semua_rute = df_rute_p["Total"].sum()
            rows_html = ""
            for i, (_, r) in enumerate(df_rute_p.iterrows(), start=1):
                pct = (r["Total"] / total_semua_rute * 100) if total_semua_rute > 0 else 0
                badge_bg = "#fef3c7" if i <= 2 else "#f1f5f9"
                badge_col = "#92400e" if i <= 2 else "#475569"
                rows_html += (
                    f'<div style="display:flex;align-items:center;justify-content:space-between;padding:8px 12px;border-bottom:1px solid #f1f5f9;gap:10px;">'
                    f'<div style="display:flex;align-items:center;gap:8px;flex:1;min-width:0;">'
                    f'<span style="background:{badge_bg};color:{badge_col};font-size:11px;font-weight:800;padding:2px 7px;border-radius:6px;flex-shrink:0;">#{i}</span>'
                    f'<span style="font-size:12.5px;font-weight:700;color:#041c54;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{r["Rute"]}</span>'
                    f'</div>'
                    f'<div style="text-align:right;flex-shrink:0;">'
                    f'<span style="font-size:13px;font-weight:800;color:#041c54;">{fmt_id(r["Total"])}</span>'
                    f'<span style="font-size:11px;color:#64748b;margin-left:4px;">({pct:.1f}%)</span>'
                    f'</div></div>'
                )

            tabel_html = (
                '<div style="background:#ffffff;border:1px solid #cbd5e1;border-radius:10px;max-height:350px;overflow-y:auto;box-shadow:0 2px 8px rgba(4,28,84,0.04);">'
                '<div style="display:flex;justify-content:space-between;padding:8px 12px;background:#f8fafc;border-bottom:1.5px solid #e2e8f0;font-size:11px;font-weight:800;color:#64748b;text-transform:uppercase;letter-spacing:0.5px;">'
                '<span>Rute (Asal → Tujuan)</span><span>Penumpang (%)</span>'
                '</div>'
                f'{rows_html}'
                '</div>'
            )
            st.markdown(tabel_html, unsafe_allow_html=True)
            st.caption("💡 **Info:** Menampilkan peringkat total **Penumpang** dan persentase porsi per rute **Pelabuhan Asal → Tujuan**.")
        else:
            st.info("Belum ada data rute pelabuhan untuk periode ini.")

    elif has_flow and not df_loc.empty and "Berangkat" in df_loc.columns and "Datang" in df_loc.columns:
        label_var = "Penumpang" if "Penumpang" in satuan else "Angkutan"
        st.markdown(f'<div class="chart-box"><div class="chart-title"> Berangkat vs Datang per Terminal — {label_var} ({p_utama})</div></div>', unsafe_allow_html=True)
        df_flow_loc = df_loc.sort_values("Total", ascending=True).copy()
        df_flow_melt = df_flow_loc.melt(
            id_vars=loc_col,
            value_vars=["Berangkat", "Datang"],
            var_name="Arah",
            value_name="Jumlah"
        )
        fig_flow = px.bar(
            df_flow_melt,
            x="Jumlah",
            y=loc_col,
            color="Arah",
            barmode="group",
            orientation="h",
            category_orders={loc_col: df_flow_loc[loc_col].tolist()},
            color_discrete_map={"Berangkat": "#0d6efd", "Datang": "#10b981"},
            labels={"Jumlah": f"Jumlah {label_var} ({satuan})", loc_col: "Terminal", "Arah": f"Arus {label_var}"}
        )
        fig_flow.update_traces(
            hovertemplate=f"<b>%{{y}}</b><br>%{{fullData.name}} ({label_var}): %{{x:,.0f}} {satuan}<extra></extra>"
        )
        fig_flow.update_traces(
            hovertemplate=f"%{{x:,.0f}} {satuan}<extra>%{{fullData.name}}</extra>"
        )
        fig_flow.update_layout(
            hovermode="y unified",
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=10, r=10, t=30, b=10),
            height=350,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title=""),
            xaxis=dict(title=f"Jumlah {satuan}", rangemode="tozero", gridcolor="#f1f5f9", fixedrange=True),
            yaxis=dict(title="", fixedrange=True),
            hoverlabel=dict(bgcolor="#041c54", font_size=12.5, font_color="white")
        )
        st.plotly_chart(fig_flow, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})
        st.caption(f"💡 **Tips:** Ketuk **Berangkat** atau **Datang** di atas grafik untuk fokus pada salah satu arus {label_var.lower()}.")

    else:
        st.markdown(f'<div class="chart-box"><div class="chart-title"> Volume Kendaraan per Gerbang Tol ({p_utama})</div></div>', unsafe_allow_html=True)
        df_gerbang_p = tol_loc[tol_loc["Periode"] == p_utama].sort_values("Total", ascending=False).copy() if p_utama else pd.DataFrame()
        if not df_gerbang_p.empty:
            total_semua_gerbang = df_gerbang_p["Total"].sum()
            rows_html = ""
            for i, (_, r) in enumerate(df_gerbang_p.iterrows(), start=1):
                pct = (r["Total"] / total_semua_gerbang * 100) if total_semua_gerbang > 0 else 0
                badge_bg = "#fef3c7" if i <= 2 else "#f1f5f9"
                badge_col = "#92400e" if i <= 2 else "#475569"
                rows_html += (
                    f'<div style="display:flex;align-items:center;justify-content:space-between;padding:8px 12px;border-bottom:1px solid #f1f5f9;gap:10px;">'
                    f'<div style="display:flex;align-items:center;gap:8px;flex:1;min-width:0;">'
                    f'<span style="background:{badge_bg};color:{badge_col};font-size:11px;font-weight:800;padding:2px 7px;border-radius:6px;flex-shrink:0;">#{i}</span>'
                    f'<span style="font-size:12.5px;font-weight:700;color:#041c54;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{r["Gerbang"]}</span>'
                    f'</div>'
                    f'<div style="text-align:right;flex-shrink:0;">'
                    f'<span style="font-size:13px;font-weight:800;color:#041c54;">{fmt_id(r["Total"])}</span>'
                    f'<span style="font-size:11px;color:#64748b;margin-left:4px;">({pct:.1f}%)</span>'
                    f'</div></div>'
                )

            tabel_html = (
                '<div style="background:#ffffff;border:1px solid #cbd5e1;border-radius:10px;max-height:350px;overflow-y:auto;box-shadow:0 2px 8px rgba(4,28,84,0.04);">'
                '<div style="display:flex;justify-content:space-between;padding:8px 12px;background:#f8fafc;border-bottom:1.5px solid #e2e8f0;font-size:11px;font-weight:800;color:#64748b;text-transform:uppercase;letter-spacing:0.5px;">'
                '<span>Nama Gerbang Tol</span><span>Kendaraan (%)</span>'
                '</div>'
                f'{rows_html}'
                '</div>'
            )
            st.markdown(tabel_html, unsafe_allow_html=True)
            st.caption("💡 **Info:** Menampilkan peringkat total **Kendaraan** dan persentase porsi di tiap **Gerbang Tol**.")
        else:
            st.info("Belum ada data gerbang tol untuk periode ini.")

# ==========================================
# 10. KONTAK DARURAT
# ==========================================
st.markdown("### ☎️ Layanan Darurat & Informasi Perjalanan")
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown('<div class="contact-card"><div class="contact-name">Panggilan Darurat</div><div class="contact-num">112</div></div>', unsafe_allow_html=True)
with k2:
    st.markdown('<div class="contact-card"><div class="contact-name">Polisi / Laka Lantas</div><div class="contact-num">110</div></div>', unsafe_allow_html=True)
with k3:
    st.markdown('<div class="contact-card"><div class="contact-name">Basarnas / SAR</div><div class="contact-num">115</div></div>', unsafe_allow_html=True)
with k4:
    st.markdown('<div class="contact-card"><div class="contact-name">Ambulans / Medis</div><div class="contact-num">119</div></div>', unsafe_allow_html=True)
st.caption("Dashboard Layanan Informasi Publik • Dinas Perhubungan Aceh")
