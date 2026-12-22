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
    page_title="Dashboard Nataru — Dishub Aceh",
    page_icon="🚢",
    layout="wide")

# ID Google Sheets (sudah terhubung)
SHEET_DARAT_ID = "1qswWMmqKDFF-EXifrB70soPHsfOO3NFdqTIgiwN8kVo"
SHEET_LAUT_ID = "1lkMLuR2-dJvlwFbPm9CDBWD3qYsQ252YS-tlAaXe13g"
SHEET_TOL_ID = "1OaqhqOu3jCdRGWZhC0gkQ9nkkVdu_bJOWNEjI8Pzh3s"

# ==========================================
# 2. CUSTOM CSS
# ==========================================
st.markdown("""
<style>
    .stApp { background-color: #f0f4f8; }
    .header-banner {
        background: linear-gradient(135deg, #0b2e59 0%, #0b5ed7 100%);
        color: white; padding: 22px 28px; border-radius: 16px;
        box-shadow: 0 4px 15px rgba(11, 46, 89, 0.15); margin-bottom: 20px;
    }
    .header-title { font-size: 26px; font-weight: 800; margin: 0; }
    .header-sub { font-size: 14px; opacity: 0.9; margin: 5px 0 0 0; }
    .kpi-card {
        background: white; padding: 18px 20px; border-radius: 14px;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05); border-top: 4px solid #0b5ed7;
        margin-bottom: 16px;
    }
    .kpi-label { font-size: 12px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
    .kpi-value { font-size: 28px; font-weight: 800; color: #0b2e59; margin: 6px 0 4px 0; }
    .kpi-badge-up { display: inline-block; background: #dcfce7; color: #166534; padding: 3px 8px; border-radius: 20px; font-size: 12px; font-weight: 700; }
    .kpi-badge-down { display: inline-block; background: #fee2e2; color: #991b1b; padding: 3px 8px; border-radius: 20px; font-size: 12px; font-weight: 700; }
    .kpi-badge-neutral { display: inline-block; background: #f1f5f9; color: #475569; padding: 3px 8px; border-radius: 20px; font-size: 12px; font-weight: 600; }
    .chart-box {
        background: white; padding: 16px 20px 8px 20px; border-radius: 16px;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05); margin-bottom: 16px;
    }
    .chart-title { font-size: 16px; font-weight: 800; color: #0b2e59; margin-bottom: 10px; }
    div.row-widget.stRadio > div { flex-direction: row; gap: 10px; }
    div.row-widget.stRadio > div > label {
        background: white; padding: 8px 18px; border-radius: 10px;
        border: 1px solid #cbd5e1; font-weight: 600; color: #0b2e59;
    }
    div.stButton > button {
        width: 100%; border-radius: 10px; border: 1px solid #e2e8f0;
        background: white; color: #0b2e59; font-weight: 700; font-size: 12px; padding: 6px 2px;
    }
    div.stButton > button:hover { border-color: #0b5ed7; color: #0b5ed7; background: #eff6ff; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. KONEKSI GOOGLE SHEETS (AUTO-UPDATE 1 MENIT)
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

@st.cache_data(ttl=60)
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

    # Rapikan header kosong / duplikat agar tidak error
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
    """Membersihkan format angka (titik ribuan Indonesia / koma) menjadi float."""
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
    # format="mixed" agar bisa membaca tanggal dengan jam maupun tanpa jam
    df["dt"] = pd.to_datetime(
        df.get("Timestamp", pd.Series(dtype=str)),
        dayfirst=True,
        format="mixed",
        errors="coerce"
    )
    df = df.dropna(subset=["dt"]).copy()
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Berangkat"] = clean_num(df["Jumlah Penumpang Berangkat"])
    df["Datang"] = clean_num(df["Jumlah Penumpang Datang"])
    df["Total"] = df["Berangkat"] + df["Datang"]
    daily = df.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    loc = df.groupby(["Periode", "Lokasi Terminal"], as_index=False)["Total"].sum()
    return daily, loc

def process_laut():
    df = read_gsheet(SHEET_LAUT_ID, ["Data Manifes"])
    df["dt"] = pd.to_datetime(
        df["Timestamp"],
        dayfirst=True,
        format="mixed",
        errors="coerce"
    )
    df = df.dropna(subset=["dt"]).copy()
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Total"] = clean_num(df["JUMLAH PENUMPANG"])
    df["Datang"] = clean_num(df["KEDATANGAN BALOHAN"]) if "KEDATANGAN BALOHAN" in df.columns else 0
    df["Berangkat"] = clean_num(df["KEBERANGKATAN BALOHAN"]) if "KEBERANGKATAN BALOHAN" in df.columns else 0
    daily = df.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    loc = df.groupby(["Periode", "NAMA KAPAL"], as_index=False)["Total"].sum()
    return daily, loc

def process_tol():
    df = read_gsheet(SHEET_TOL_ID, ["Form_Responses1", "Form Responses 1"])
    df["dt"] = pd.to_datetime(
        df["Cap waktu"],
        dayfirst=True,
        format="mixed",
        errors="coerce"
    )
    df = df.dropna(subset=["dt"]).copy()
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
    return daily, loc

# Load semua data dari Google Sheets
with st.sidebar:
    st.markdown("### 🔄 Status Koneksi")
    st.success("Terhubung ke Google Sheets (Auto-update tiap 1 menit)")
    if st.button("🔄 Refresh Data Sekarang"):
        st.cache_data.clear()
        st.rerun()

darat_daily, darat_loc = process_darat()
laut_daily, laut_loc = process_laut()
tol_daily, tol_loc = process_tol()

# ==========================================
# 4. HEADER & FILTER MODA + TAHUN
# ==========================================
st.markdown("""
<div class="header-banner">
    <div class="header-title">📊 Informasi Pergerakan Libur Nataru — Dishub Aceh</div>
    <div class="header-sub">Data Real-Time dari Google Sheets • Rentang Pantauan H-7 (18 Des) s.d. H+12 (6 Jan)</div>
</div>
""", unsafe_allow_html=True)

col_m, col_p = st.columns([2.2, 1])
with col_m:
    moda = st.radio(
        "Pilih Moda Transportasi:",
        ["🚌 Moda Darat (Terminal)", "🚢 Moda Laut (Penyeberangan)", "🛣️ Tol Sibanceh (Kendaraan)"],
        horizontal=True,
        label_visibility="collapsed"
    )

if "Moda Darat" in moda:
    df_all, df_loc_all, loc_col, satuan, loc_title = darat_daily, darat_loc, "Lokasi Terminal", "Penumpang", "Top Terminal"
elif "Moda Laut" in moda:
    df_all, df_loc_all, loc_col, satuan, loc_title = laut_daily, laut_loc, "NAMA KAPAL", "Penumpang", "Top 10 Kapal Penyeberangan"
else:
    df_all, df_loc_all, loc_col, satuan, loc_title = tol_daily, tol_loc, "Gerbang", "Kendaraan", "Volume per Gerbang Tol"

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

df_loc = df_loc_all[df_loc_all["Periode"] == p_utama].sort_values("Total", ascending=True).tail(10) if p_utama else pd.DataFrame()
loc_label = f"{loc_title} ({p_utama})" if p_utama else loc_title

# ==========================================
# 5. KARTU METRIK (KPI)
# ==========================================
tot_utama = df_plot[df_plot["Periode"] == p_utama]["Total"].sum() if p_utama else 0
avg_utama = df_plot[df_plot["Periode"] == p_utama]["Total"].mean() if p_utama else 0
max_row = df_plot[df_plot["Periode"] == p_utama].sort_values("Total", ascending=False).head(1) if p_utama else pd.DataFrame()
puncak_h = format_h(int(max_row["H"].values[0])) if len(max_row) > 0 else "-"
puncak_val = max_row["Total"].values[0] if len(max_row) > 0 else 0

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
    <div class="kpi-card" style="border-top-color:#0b5ed7;">
        <div class="kpi-label">Total Nataru {p_utama}</div>
        <div class="kpi-value">{fmt_id(tot_utama)}</div>
        {badge_html}
    </div>
    """, unsafe_allow_html=True)

with c2:
    if p_banding:
        tot_banding = df_plot[df_plot["Periode"] == p_banding]["Total"].sum()
        st.markdown(f"""
        <div class="kpi-card" style="border-top-color:#64748b;">
            <div class="kpi-label">Total Nataru {p_banding}</div>
            <div class="kpi-value">{fmt_id(tot_banding)}</div>
            <span class="kpi-badge-neutral">{satuan} (Pembanding)</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        jml_hari = df_plot[df_plot["Periode"] == p_utama]["H"].nunique() if p_utama else 0
        st.markdown(f"""
        <div class="kpi-card" style="border-top-color:#64748b;">
            <div class="kpi-label">Jumlah Hari Tercatat</div>
            <div class="kpi-value">{jml_hari} Hari</div>
            <span class="kpi-badge-neutral">Periode {p_utama}</span>
        </div>
        """, unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="kpi-card" style="border-top-color:#10b981;">
        <div class="kpi-label">Rata-rata Harian ({p_utama})</div>
        <div class="kpi-value">{fmt_id(avg_utama)}</div>
        <span class="kpi-badge-neutral">{satuan} / hari</span>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown(f"""
    <div class="kpi-card" style="border-top-color:#f59e0b;">
        <div class="kpi-label">Puncak Arus ({p_utama})</div>
        <div class="kpi-value">{puncak_h}</div>
        <span class="kpi-badge-neutral">{fmt_id(puncak_val)} {satuan}</span>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# 6. GRID TANGGAL INTERAKTIF & GRAFIK GARIS
# ==========================================
if "selected_h" not in st.session_state:
    st.session_state.selected_h = None

st.markdown('<div class="chart-box"><div class="chart-title">📈 GRAFIK TREN HARIAN (KLIK TANGGAL UNTUK SOROT)</div>', unsafe_allow_html=True)

cols1 = st.columns(10)
for idx, h in enumerate(range(-7, 3)):
    with cols1[idx]:
        if st.button(f"{25 + h} Des\n{format_h(h)}", key=f"btn_{h}"):
            st.session_state.selected_h = h if st.session_state.selected_h != h else None

cols2 = st.columns(10)
for idx, h in enumerate(range(3, 13)):
    tgl_num = (25 + h) if (25 + h) <= 31 else (25 + h - 31)
    bln = "Des" if (25 + h) <= 31 else "Jan"
    with cols2[idx]:
        if st.button(f"{tgl_num:02d} {bln}\n{format_h(h)}", key=f"btn_{h}"):
            st.session_state.selected_h = h if st.session_state.selected_h != h else None

fig = go.Figure()
colors = ["#10b981", "#ef4444", "#0b5ed7", "#f59e0b", "#8b5cf6"]
for i, p in enumerate(sorted(df_plot["Periode"].unique(), reverse=True)):
    sub = df_plot[df_plot["Periode"] == p].sort_values("H")
    fig.add_trace(go.Scatter(
        x=[format_h(h) for h in sub["H"]],
        y=sub["Total"],
        mode="lines+markers",
        name=f"Nataru {p}",
        line=dict(color=colors[i % len(colors)], width=3.5 if i == 0 else 2.5, dash="solid" if i == 0 else "dash", shape="spline"),
        marker=dict(size=8 if i == 0 else 7),
        hovertemplate=f"<b>%{{x}}</b><br>{p}: %{{y:,.0f}}<extra></extra>"
    ))

if st.session_state.selected_h is not None:
    fig.add_vline(x=format_h(st.session_state.selected_h), line_width=2, line_dash="dot", line_color="#0b5ed7")

fig.update_layout(
    hovermode="x unified", plot_bgcolor="white", paper_bgcolor="white",
    margin=dict(l=10, r=10, t=35, b=10), height=380,
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, font=dict(size=13)),
    yaxis=dict(title=f"Jumlah {satuan}", rangemode="tozero", gridcolor="#f1f5f9", zerolinecolor="#cbd5e1"),
    xaxis=dict(title="", showgrid=False),
    hoverlabel=dict(bgcolor="#0b2e59", font_size=13, font_color="white", bordercolor="#0b2e59")
)
st.plotly_chart(fig, use_container_width=True)
st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# 7. BREAKDOWN LOKASI, TABEL & DOWNLOAD CSV
# ==========================================
col_left, col_right = st.columns([1.4, 1])

with col_left:
    st.markdown(f'<div class="chart-box"><div class="chart-title">📍 {loc_label}</div>', unsafe_allow_html=True)
    if not df_loc.empty:
        fig_bar = px.bar(
            df_loc, x="Total", y=loc_col, orientation="h",
            text_auto=",.0f", color="Total", color_continuous_scale="Blues"
        )
        fig_bar.update_layout(
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10, r=20, t=10, b=10), height=320,
            coloraxis_showscale=False, xaxis_title=satuan, yaxis_title=""
        )
        fig_bar.update_traces(textposition="outside")
        st.plotly_chart(fig_bar, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with col_right:
    st.markdown('<div class="chart-box"><div class="chart-title">📋 Ringkasan Data Harian</div>', unsafe_allow_html=True)
    if not df_plot.empty:
        pivot_tbl = df_plot.pivot(index="H", columns="Periode", values="Total").reset_index()
        pivot_tbl["Hari"] = pivot_tbl["H"].apply(format_h)
        pivot_tbl = pivot_tbl.drop(columns=["H"])
        cols = ["Hari"] + [c for c in pivot_tbl.columns if c != "Hari"]
        st.dataframe(pivot_tbl[cols], use_container_width=True, height=270, hide_index=True)

        csv_data = pivot_tbl[cols].to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download Data Harian (CSV)",
            data=csv_data,
            file_name=f"nataru_{moda.split()[1].lower()}.csv",
            mime="text/csv",
            use_container_width=True
        )
    st.markdown("</div>", unsafe_allow_html=True)
