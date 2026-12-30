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
# 2. CUSTOM CSS (COMPACT LANDSCAPE MODE)
# ==========================================
st.markdown("""
<style>
    .stApp { background-color: #f1f5f9; }

    /* COMPACT LANDSCAPE MODE — ZERO SCROLL (1 LAYAR PENUH) */
    header[data-testid="stHeader"] { display: none; }
    .block-container {
        padding: 0.45rem 0.9rem 0.3rem 0.9rem !important;
        max-width: 100% !important;
    }
    div[data-testid="stVerticalBlock"] { gap: 0.35rem !important; }
    div[data-testid="stHorizontalBlock"] { gap: 0.55rem !important; }
    .kpi-card { padding: 6px 10px !important; margin-bottom: 0 !important; }
    .kpi-value { font-size: 18px !important; margin: 1px 0 2px 0 !important; }
    .chart-box { padding: 4px 10px !important; margin-bottom: 2px !important; }
    .chart-title { font-size: 11.5px !important; }
    .kal-grid { padding: 3px !important; gap: 3px !important; margin-bottom: 2px !important; }
    .legend-kal { padding: 3px 8px !important; font-size: 10.5px !important; margin-bottom: 3px !important; }
    .contact-card { padding: 5px !important; }
    .contact-num { font-size: 16px !important; }
    .insight-box { padding: 6px 10px !important; margin: 0 !important; }

    /* HEADER UTAMA */
    .header-banner {
        background: linear-gradient(110deg, #041c54 0%, #0a2f7c 50%, #041c54 100%);
        color: #ffffff;
        padding: 12px 24px;
        border-radius: 14px;
        border-bottom: 3px solid #d4af37;
        box-shadow: 0 8px 24px rgba(4, 28, 84, 0.22);
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 20px;
    }
    .header-center { flex: 1; text-align: center; }
    .header-title {
        font-size: 22px; font-weight: 800; color: #ffffff;
        margin: 0; line-height: 1.15; letter-spacing: 0.2px;
        text-shadow: 0 2px 12px rgba(0, 0, 0, 0.25);
    }
    .header-sub { font-size: 12px; color: #dbeafe; margin: 4px 0 0 0; }
    .update-pill {
        display: inline-block; background: #041c54; color: #f3d57a;
        border: 1px solid #d4af37; padding: 4px 16px; border-radius: 999px;
        font-size: 11.5px; font-weight: 700; margin: 0 auto 8px auto;
        box-shadow: 0 2px 8px rgba(4, 28, 84, 0.16);
    }

    /* KARTU KPI */
    .kpi-card {
        background: #ffffff; padding: 10px 14px; border-radius: 12px;
        box-shadow: 0 3px 12px rgba(4, 28, 84, 0.06);
        border: 1px solid #e2e8f0;
        border-top: 4px solid #041c54;
        margin-bottom: 8px;
    }
    .kpi-label { font-size: 10.5px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.6px; }
    .kpi-value { font-size: 21px; font-weight: 800; color: #041c54; margin: 2px 0 4px 0; }
    .kpi-badge-up { display: inline-block; background: #dcfce7; color: #166534; padding: 2px 8px; border-radius: 20px; font-size: 11px; font-weight: 700; }
    .kpi-badge-down { display: inline-block; background: #fee2e2; color: #991b1b; padding: 2px 8px; border-radius: 20px; font-size: 11px; font-weight: 700; }
    .kpi-badge-neutral { display: inline-block; background: #f1f5f9; color: #041c54; border: 1px solid #e2e8f0; padding: 2px 8px; border-radius: 20px; font-size: 11px; font-weight: 600; }

    /* KOTAK RINGKASAN & TIPS */
    .insight-box {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #cbd5e1;
        border-left: 5px solid #d4af37;
        border-radius: 12px;
        padding: 10px 16px;
        margin-top: 8px;
        margin-bottom: 8px;
        color: #041c54;
        box-shadow: 0 3px 10px rgba(4, 28, 84, 0.05);
    }

    /* BAR JUDUL GRAFIK (NAVY–EMAS) */
    .chart-box {
        background: linear-gradient(110deg, #041c54 0%, #0a2f7c 100%);
        padding: 7px 14px;
        border-radius: 10px 10px 3px 3px;
        border-bottom: 3px solid #d4af37;
        box-shadow: 0 2px 8px rgba(4, 28, 84, 0.12);
        margin-bottom: 4px;
    }
    .chart-title {
        font-size: 13px;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
        letter-spacing: 0.3px;
        text-transform: uppercase;
    }

    /* KOTAK KETERANGAN VOLUME */
    .legend-kal {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 4px solid #d4af37;
        border-radius: 8px;
        padding: 5px 10px;
        font-size: 11px;
        color: #334155;
        margin-bottom: 6px;
    }

    /* KARTU KONTAK DARURAT */
    .contact-card {
        background: #ffffff;
        border-radius: 12px;
        padding: 8px;
        border: 1px solid #e2e8f0;
        border-top: 4px solid #d4af37;
        box-shadow: 0 3px 10px rgba(4, 28, 84, 0.05);
        text-align: center;
    }
    .contact-name { font-size: 10.5px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
    .contact-num { font-size: 20px; font-weight: 800; color: #041c54; margin-top: 2px; }

    /* PILIHAN MODA */
    div.row-widget.stRadio > div { flex-direction: row; justify-content: center; gap: 10px; }
    div.row-widget.stRadio > div > label {
        background: #ffffff; padding: 6px 14px; border-radius: 10px;
        border: 1px solid #cbd5e1; font-weight: 600; color: #041c54;
        font-size: 13px;
    }

    /* GRID KALENDER: 10 KOLOM x 2 BARIS */
    .kal-grid {
        display: grid;
        grid-template-columns: repeat(10, minmax(0, 1fr));
        gap: 4px;
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 10px;
        padding: 5px;
        margin-bottom: 8px;
    }
    @media (max-width: 640px) {
        .kal-grid { grid-template-columns: repeat(5, minmax(0, 1fr)); }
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
# 4. HEADER, INFO UPDATE & PILIH MODA (TENGAH)
# ==========================================
logo_dishub_b64 = img_to_base64("logo dishub.jpg")
logo_aceh_b64 = img_to_base64("logo dinas pemerintahan.jpg")

img_kiri = f'<img class="header-logo" src="data:image/jpeg;base64,{logo_dishub_b64}" style="height:52px; width:auto; border-radius:8px;">' if logo_dishub_b64 else ""
img_kanan = f'<img class="header-logo" src="data:image/jpeg;base64,{logo_aceh_b64}" style="height:52px; width:auto; border-radius:6px; background:white; padding:3px;">' if logo_aceh_b64 else ""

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

st.markdown(f"""
<div class="header-banner" style="padding:8px 18px; margin-bottom:4px;">
    <div style="flex:0 0 auto;">{img_kiri}</div>
    <div class="header-center">
        <div class="header-title" style="font-size:19px;">Informasi Arus Libur Tahun Baru 2026</div>
        <div class="header-sub" style="font-size:11px; margin-top:2px;">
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
blok_kiri, blok_kanan = st.columns([1.05, 1], gap="medium")

# ------------------------------------------
# BLOK 1 (KIRI): TOTAL -> KALENDER -> GRAFIK HARIAN
# ------------------------------------------
with blok_kiri:
    k1, k2 = st.columns(2)
    with k1:
        if p_banding:
            tot_banding = df_plot[df_plot["Periode"] == p_banding]["Total"].sum()
            pct = ((tot_utama - tot_banding) / tot_banding * 100) if tot_banding > 0 else 0
            b_cls = "kpi-badge-up" if pct >= 0 else "kpi-badge-down"
            arrow = "▲" if pct >= 0 else "▼"
            badge_html = f'<span class="{b_cls}">{arrow} {pct:+.1f}% vs {p_banding}</span>'
        else:
            badge_html = f'<span class="kpi-badge-neutral">{satuan}</span>'
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Total {satuan} ({p_utama})</div>
            <div class="kpi-value">{fmt_id(tot_utama)}</div>
            {badge_html}
        </div>
        """, unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Rata-rata / Hari & Puncak ({puncak_h})</div>
            <div class="kpi-value">{fmt_id(avg_utama)}</div>
            <span class="kpi-badge-neutral">Puncak: {fmt_id(puncak_val)} {satuan}</span>
        </div>
        """, unsafe_allow_html=True)

    # Kalender Kepadatan (tanpa emote & tanpa klik sorot)
    batas_bawah = avg_utama * 0.85
    batas_atas = avg_utama * 1.2
    if avg_utama > 0:
        legend_text = (
            f'<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:10px;height:10px;border-radius:3px;background:#16a34a;display:inline-block;"></span><b>Lancar</b> (&lt; {fmt_id(batas_bawah)})</span> &nbsp;&nbsp; '
            f'<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:10px;height:10px;border-radius:3px;background:#eab308;display:inline-block;"></span><b>Sedang</b> ({fmt_id(batas_bawah)}–{fmt_id(batas_atas)})</span> &nbsp;&nbsp; '
            f'<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:10px;height:10px;border-radius:3px;background:#dc2626;display:inline-block;"></span><b>Padat</b> (&gt; {fmt_id(batas_atas)})</span> &nbsp;&nbsp; '
            f'<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:10px;height:10px;border-radius:3px;background:#cbd5e1;display:inline-block;"></span>Belum ada data</span>'
        )
    else:
        legend_text = (
            '<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:10px;height:10px;border-radius:3px;background:#16a34a;display:inline-block;"></span><b>Lancar</b></span> &nbsp;&nbsp; '
            '<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:10px;height:10px;border-radius:3px;background:#eab308;display:inline-block;"></span><b>Sedang</b></span> &nbsp;&nbsp; '
            '<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:10px;height:10px;border-radius:3px;background:#dc2626;display:inline-block;"></span><b>Padat</b></span> &nbsp;&nbsp; '
            '<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:10px;height:10px;border-radius:3px;background:#cbd5e1;display:inline-block;"></span>Belum ada data</span>'
        )

    st.markdown(f"""
    <div class="chart-box"><div class="chart-title">KALENDER KEPADATAN</div></div>
    <div class="legend-kal">{legend_text}</div>
    """, unsafe_allow_html=True)

    hari_ini = pd.Timestamp.now().normalize()
    _, h_hari_ini = assign_nataru_label(hari_ini)

    items_html = ""
    for h in range(-7, 13):
        tgl_num = (25 + h) if (25 + h) <= 31 else (25 + h - 31)
        lbl_h = format_h(h)
        val = h_val_map.get(h)
        is_today = (h == h_hari_ini)

        if val is None:
            chip_bg, chip_col = "#f1f5f9", "#64748b"
        elif avg_utama > 0 and (val / avg_utama) >= 1.2:
            chip_bg, chip_col = "#fee2e2", "#991b1b"
        elif avg_utama > 0 and (val / avg_utama) >= 0.85:
            chip_bg, chip_col = "#fef3c7", "#92400e"
        else:
            chip_bg, chip_col = "#dcfce7", "#166534"

        box_style = "border:2px solid #041c54;background:#eff6ff;" if is_today else "border:1px solid transparent;background:#ffffff;"
        items_html += (
            f'<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;'
            f'padding:3px 1px;border-radius:8px;{box_style}">'
            f'<span style="font-size:11px;font-weight:800;color:#041c54;line-height:1.1;">{tgl_num:02d}</span>'
            f'<span style="font-size:9px;font-weight:700;background:{chip_bg};color:{chip_col};'
            f'padding:1px 5px;border-radius:999px;margin-top:2px;line-height:1.15;">{lbl_h}</span>'
            f'</div>'
        )
    st.markdown(f'<div class="kal-grid">{items_html}</div>', unsafe_allow_html=True)

    # Grafik Perbandingan Harian (tanpa emote, semua garis solid)
    label_judul_tren = "KENDARAAN" if "Tol" in moda else "PENUMPANG"
    st.markdown(
        f'<div class="chart-box"><div class="chart-title">PERBANDINGAN {label_judul_tren} HARIAN</div></div>',
        unsafe_allow_html=True
    )

    fig = go.Figure()
    periode_list = sorted(df_plot["Periode"].unique(), reverse=True)
    warna_periode = ["#0d6efd", "#ef4444", "#10b981", "#f59e0b", "#8b5cf6"]

    for i, p in enumerate(periode_list):
        sub = df_plot[df_plot["Periode"] == p].sort_values("H").copy()
        if i == 0:
            sub = sub[sub["Total"] > 0]
            width = 3.2
        else:
            width = 2.0
        color = warna_periode[i % len(warna_periode)]
        fig.add_trace(go.Scatter(
            x=[format_h(h) for h in sub["H"]],
            y=sub["Total"],
            mode="lines+markers",
            name=f"{p}",
            line=dict(color=color, width=width, dash="solid", shape="spline"),
            marker=dict(size=6 if i == 0 else 4),
            hovertemplate=f"<b>%{{x}}</b><br>{p}: %{{y:,.0f}} {satuan}<extra></extra>"
        ))

    fig.update_layout(
        hovermode="x unified",
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=10, r=10, t=22, b=5),
        height=230,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title="", font=dict(size=10)),
        yaxis=dict(title="", rangemode="tozero", gridcolor="#f1f5f9", fixedrange=True),
        xaxis=dict(title="", showgrid=False, fixedrange=True),
        hoverlabel=dict(bgcolor="#041c54", font_size=12, font_color="white")
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})

# ------------------------------------------
# BLOK 2 (KANAN): TOTAL TAHUNAN -> 2 GRAFIK PERBANDINGAN
# ------------------------------------------
with blok_kanan:
    tot_tahunan = df_all.groupby("Periode")["Total"].sum().sort_index(ascending=False)
    st.markdown('<div class="chart-box"><div class="chart-title">TOTAL TAHUNAN</div></div>', unsafe_allow_html=True)
    cols_th = st.columns(len(tot_tahunan) if len(tot_tahunan) > 0 else 1)
    for idx, (per, val_th) in enumerate(tot_tahunan.items()):
        with cols_th[idx]:
            st.markdown(f"""
            <div class="kpi-card" style="text-align:center;">
                <div class="kpi-label">{per}</div>
                <div class="kpi-value" style="font-size:16px;">{fmt_id(val_th)}</div>
            </div>
            """, unsafe_allow_html=True)

    # Grafik 1: Lokasi Terpadat (tanpa emote & tanpa awalan Terminal/Gerbang)
    st.markdown(f'<div class="chart-box"><div class="chart-title">{loc_title.upper()} (PERBANDINGAN TAHUN)</div></div>', unsafe_allow_html=True)
    if not df_loc_all.empty and loc_col in df_loc_all.columns:
        df_loc_clean = df_loc_all.copy()
        df_loc_clean["Label_Bersih"] = df_loc_clean[loc_col].astype(str).apply(
            lambda x: re.sub(r'^(Terminal|Gerbang\s+Tol|Gerbang)\s+', '', x, flags=re.IGNORECASE).strip()
        )
        urutan_loc = df_loc_clean.groupby("Label_Bersih")["Total"].sum().sort_values(ascending=True).tail(8).index.tolist()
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
            margin=dict(l=10, r=10, t=22, b=5),
            height=210,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title="", font=dict(size=10)),
            xaxis=dict(title="", fixedrange=True, gridcolor="#f1f5f9"),
            yaxis=dict(title="", fixedrange=True, automargin=True, tickfont=dict(size=11, color="#041c54")),
            hoverlabel=dict(bgcolor="#041c54", font_size=12, font_color="white")
        )
        st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})

    # Grafik 2: Berangkat vs Datang (tanpa emote)
    st.markdown('<div class="chart-box"><div class="chart-title">PERBANDINGAN BERANGKAT VS DATANG</div></div>', unsafe_allow_html=True)
    if has_flow and "Berangkat" in df_all.columns and "Datang" in df_all.columns:
        df_flow = df_all.groupby("Periode", as_index=False)[["Berangkat", "Datang"]].sum().sort_values("Periode", ascending=False)
        fig_flow = go.Figure()
        fig_flow.add_trace(go.Bar(name="Berangkat", x=df_flow["Periode"], y=df_flow["Berangkat"], marker_color="#041c54"))
        fig_flow.add_trace(go.Bar(name="Datang", x=df_flow["Periode"], y=df_flow["Datang"], marker_color="#d4af37"))
        fig_flow.update_layout(
            barmode="group",
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=10, r=10, t=22, b=5),
            height=180,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title="", font=dict(size=10)),
            xaxis=dict(title="", fixedrange=True),
            yaxis=dict(title="", fixedrange=True, gridcolor="#f1f5f9"),
        )
        st.plotly_chart(fig_flow, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})
    else:
        st.info(f"Total kendaraan tertinggi pada periode {p_utama} terjadi di **{top_loc_name}** ({fmt_id(top_loc_val)} {satuan}).")

# ==========================================
# 6. BAWAH: LAYANAN INFORMASI (KIRI) & TIPS PERJALANAN (KANAN)
# ==========================================
bawah_kiri, bawah_kanan = st.columns([1.1, 1], gap="medium")

with bawah_kiri:
    st.markdown('<div class="chart-box" style="margin-top:8px;"><div class="chart-title">LAYANAN DARURAT & INFORMASI PERJALANAN</div></div>', unsafe_allow_html=True)
    ct1, ct2, ct3, ct4 = st.columns(4)
    with ct1:
        st.markdown('<div class="contact-card"><div class="contact-name">Darurat</div><div class="contact-num">112</div></div>', unsafe_allow_html=True)
    with ct2:
        st.markdown('<div class="contact-card"><div class="contact-name">Polisi</div><div class="contact-num">110</div></div>', unsafe_allow_html=True)
    with ct3:
        st.markdown('<div class="contact-card"><div class="contact-name">Basarnas</div><div class="contact-num">115</div></div>', unsafe_allow_html=True)
    with ct4:
        st.markdown('<div class="contact-card"><div class="contact-name">Info Tol</div><div class="contact-num">14080</div></div>', unsafe_allow_html=True)

with bawah_kanan:
    puncak_banding_text = ""
    if p_banding:
        df_b = df_plot[df_plot["Periode"] == p_banding]
        if not df_b.empty:
            pb_row = df_b.sort_values("Total", ascending=False).head(1)
            pb_h = format_h(int(pb_row["H"].values[0]))
            puncak_banding_text = f" Pada Nataru sebelumnya ({p_banding}), puncak terjadi di <b>{pb_h}</b>."

    st.markdown(f"""
    <div class="insight-box" style="margin-top:8px; height:calc(100% - 8px);">
        <div style="font-size:13px;font-weight:800;color:#041c54;margin-bottom:4px;">TIPS PERJALANAN</div>
        <ul style="margin:0;padding-left:18px;line-height:1.45;font-size:12px;color:#1e293b;">
            <li>Titik terpadat periode <b>{p_utama}</b>: <b>{top_loc_name}</b> ({fmt_id(top_loc_val)} {satuan.lower()}).</li>
            <li>Puncak tertinggi terjadi pada <b>{puncak_h}</b>.{puncak_banding_text} Pertimbangkan berangkat di luar hari puncak.</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
