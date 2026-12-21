import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="Dashboard Nataru — Dishub Aceh",
    page_icon="🚢",
    layout="wide"
)

# ==========================================
# 2. CUSTOM CSS (Biar Modern & Mirip Referensi)
# ==========================================
st.markdown("""
<style>
    /* Latar belakang halaman */
    .stApp {
        background-color: #f0f4f8;
    }
    
    /* Header Banner */
    .header-banner {
        background: linear-gradient(135deg, #0b2e59 0%, #0b5ed7 100%);
        color: white;
        padding: 22px 28px;
        border-radius: 16px;
        box-shadow: 0 4px 15px rgba(11, 46, 89, 0.15);
        margin-bottom: 20px;
    }
    .header-title {
        font-size: 26px;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.3px;
    }
    .header-sub {
        font-size: 14px;
        opacity: 0.9;
        margin: 5px 0 0 0;
    }

    /* Kartu Metrik (KPI) */
    .kpi-card {
        background: white;
        padding: 18px 20px;
        border-radius: 14px;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
        border-top: 4px solid #0b5ed7;
        margin-bottom: 16px;
        transition: transform 0.2s;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
    }
    .kpi-label {
        font-size: 12px;
        font-weight: 700;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .kpi-value {
        font-size: 28px;
        font-weight: 800;
        color: #0b2e59;
        margin: 6px 0 4px 0;
    }
    .kpi-badge-up {
        display: inline-block;
        background: #dcfce7;
        color: #166534;
        padding: 3px 8px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 700;
    }
    .kpi-badge-down {
        display: inline-block;
        background: #fee2e2;
        color: #991b1b;
        padding: 3px 8px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 700;
    }
    .kpi-badge-neutral {
        display: inline-block;
        background: #f1f5f9;
        color: #475569;
        padding: 3px 8px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
    }

    /* Kotak Putih untuk Grafik */
    .chart-box {
        background: white;
        padding: 16px 20px 8px 20px;
        border-radius: 16px;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
        margin-bottom: 16px;
    }
    .chart-title {
        font-size: 16px;
        font-weight: 800;
        color: #0b2e59;
        margin-bottom: 10px;
    }

    /* Styling Radio Button biar jadi seperti Tombol Tab */
    div.row-widget.stRadio > div {
        flex-direction: row;
        gap: 10px;
    }
    div.row-widget.stRadio > div > label {
        background: white;
        padding: 8px 18px;
        border-radius: 10px;
        border: 1px solid #cbd5e1;
        font-weight: 600;
        color: #0b2e59;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }

    /* Merapikan tombol grid tanggal */
    div.stButton > button {
        width: 100%;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        background: white;
        color: #0b2e59;
        font-weight: 700;
        font-size: 12px;
        padding: 6px 2px;
        transition: all 0.15s;
    }
    div.stButton > button:hover {
        border-color: #0b5ed7;
        color: #0b5ed7;
        background: #eff6ff;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. FUNGSI LOAD & OLAH DATA
# ==========================================
def assign_nataru_label(dt):
    if pd.isna(dt): return None, None
    if pd.Timestamp('2025-12-18') <= dt <= pd.Timestamp('2026-01-06'):
        return '2025/2026', (dt.normalize() - pd.Timestamp('2025-12-25')).days
    elif pd.Timestamp('2024-12-18') <= dt <= pd.Timestamp('2025-01-06'):
        return '2024/2025', (dt.normalize() - pd.Timestamp('2024-12-25')).days
    return None, None

def format_h(h):
    return "H" if h == 0 else f"H{h:+d}"

def fmt_id(val):
    return f"{val:,.0f}".replace(",", ".")

@st.cache_data
def load_all_data():
    # --- 1. MODA DARAT ---
    df_d = pd.read_excel('_moda darat.xlsx', sheet_name='Form Responses 1')
    df_d['dt'] = pd.to_datetime(df_d['Tanggal'], errors='coerce').fillna(pd.to_datetime(df_d['Timestamp'], errors='coerce'))
    df_d = df_d.dropna(subset=['dt']).copy()
    df_d[['Periode', 'H']] = df_d['dt'].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df_d = df_d.dropna(subset=['Periode']).copy()
    df_d['H'] = df_d['H'].astype(int)
    df_d['Berangkat'] = pd.to_numeric(df_d['Jumlah Penumpang Berangkat'], errors='coerce').fillna(0)
    df_d['Datang'] = pd.to_numeric(df_d['Jumlah Penumpang Datang'], errors='coerce').fillna(0)
    df_d['Total'] = df_d['Berangkat'] + df_d['Datang']
    darat_daily = df_d.groupby(['Periode', 'H'], as_index=False)[['Berangkat', 'Datang', 'Total']].sum()
    darat_loc = df_d[df_d['Periode'] == '2025/2026'].groupby('Lokasi Terminal', as_index=False)['Total'].sum().sort_values('Total', ascending=True)

    # --- 2. MODA LAUT ---
    df_l = pd.read_excel('DATA MANIFES ANGKUTAN PENYEBERANGAN.xlsx', sheet_name='Data Manifes')
    df_l['dt'] = pd.to_datetime(df_l['Timestamp'], errors='coerce')
    df_l = df_l.dropna(subset=['dt']).copy()
    df_l[['Periode', 'H']] = df_l['dt'].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df_l = df_l.dropna(subset=['Periode']).copy()
    df_l['H'] = df_l['H'].astype(int)
    df_l['Total'] = pd.to_numeric(df_l['JUMLAH PENUMPANG'], errors='coerce').fillna(0)
    df_l['Datang'] = pd.to_numeric(df_l['KEDATANGAN BALOHAN'], errors='coerce').fillna(0)
    df_l['Berangkat'] = pd.to_numeric(df_l['KEBERANGKATAN BALOHAN'], errors='coerce').fillna(0)
    laut_daily = df_l.groupby(['Periode', 'H'], as_index=False)[['Berangkat', 'Datang', 'Total']].sum()
    laut_loc = df_l[df_l['Periode'] == '2025/2026'].groupby('NAMA KAPAL', as_index=False)['Total'].sum().sort_values('Total', ascending=True).tail(10)

    # --- 3. TOL SIBANCEH ---
    df_t = pd.read_excel('data Tol SIbanceh.xlsx', sheet_name='Form Responses 1')
    df_t['dt'] = pd.to_datetime(df_t['Cap waktu'], errors='coerce')
    df_t = df_t.dropna(subset=['dt']).copy()
    df_t[['Periode', 'H']] = df_t['dt'].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df_t = df_t.dropna(subset=['Periode']).copy()
    df_t['H'] = df_t['H'].astype(int)
    df_t['Total'] = pd.to_numeric(df_t['Total'], errors='coerce').fillna(0)
    tol_daily = df_t.groupby(['Periode', 'H'], as_index=False)['Total'].sum()
    
    gerbang_cols = [c for c in df_t.columns if 'Gerbang' in c]
    tol_25 = df_t[df_t['Periode'] == '2025/2026'][gerbang_cols].sum().reset_index()
    tol_25.columns = ['Gerbang', 'Total']
    tol_loc = tol_25.sort_values('Total', ascending=True)

    return darat_daily, darat_loc, laut_daily, laut_loc, tol_daily, tol_loc

darat_daily, darat_loc, laut_daily, laut_loc, tol_daily, tol_loc = load_all_data()

# ==========================================
# 4. HEADER & PILIHAN MODA
# ==========================================
st.markdown("""
<div class="header-banner">
    <div class="header-title">📊 Informasi Pergerakan Libur Nataru — Dishub Aceh</div>
    <div class="header-sub">Acuan Data: Nataru 2025/2026 vs 2024/2025 • Rentang H-7 (18 Des) s.d. H+12 (6 Jan)</div>
</div>
""", unsafe_allow_html=True)

moda = st.radio(
    "Pilih Moda Transportasi:",
    ["🚌 Moda Darat (Terminal)", "🚢 Moda Laut (Penyeberangan)", "🛣️ Tol Sibanceh (Kendaraan)"],
    horizontal=True,
    label_visibility="collapsed"
)

if "Moda Darat" in moda:
    df_plot, df_loc, loc_col, satuan, loc_title = darat_daily, darat_loc, 'Lokasi Terminal', 'Penumpang', 'Top Terminal (2025/2026)'
elif "Moda Laut" in moda:
    df_plot, df_loc, loc_col, satuan, loc_title = laut_daily, laut_loc, 'NAMA KAPAL', 'Penumpang', 'Top 10 Kapal Penyeberangan (2025/2026)'
else:
    df_plot, df_loc, loc_col, satuan, loc_title = tol_daily, tol_loc, 'Gerbang', 'Kendaraan', 'Volume per Gerbang Tol (2025/2026)'

# ==========================================
# 5. KARTU METRIK (KPI)
# ==========================================
tot_25 = df_plot[df_plot['Periode'] == '2025/2026']['Total'].sum()
tot_24 = df_plot[df_plot['Periode'] == '2024/2025']['Total'].sum()
avg_25 = df_plot[df_plot['Periode'] == '2025/2026']['Total'].mean()
max_row = df_plot[df_plot['Periode'] == '2025/2026'].sort_values('Total', ascending=False).head(1)
puncak_h = format_h(int(max_row['H'].values[0])) if len(max_row) > 0 else "-"
puncak_val = max_row['Total'].values[0] if len(max_row) > 0 else 0

pct = ((tot_25 - tot_24) / tot_24 * 100) if tot_24 > 0 else 0
badge_class = "kpi-badge-up" if pct >= 0 else "kpi-badge-down"
arrow = "▲" if pct >= 0 else "▼"

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""
    <div class="kpi-card" style="border-top-color:#0b5ed7;">
        <div class="kpi-label">Total Nataru 2025/2026</div>
        <div class="kpi-value">{fmt_id(tot_25)}</div>
        <span class="{badge_class}">{arrow} {pct:+.1f}% vs 2024/2025</span>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="kpi-card" style="border-top-color:#64748b;">
        <div class="kpi-label">Total Nataru 2024/2025</div>
        <div class="kpi-value">{fmt_id(tot_24)}</div>
        <span class="kpi-badge-neutral">{satuan} (Pembanding)</span>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="kpi-card" style="border-top-color:#10b981;">
        <div class="kpi-label">Rata-rata Harian (25/26)</div>
        <div class="kpi-value">{fmt_id(avg_25)}</div>
        <span class="kpi-badge-neutral">{satuan} / hari</span>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown(f"""
    <div class="kpi-card" style="border-top-color:#f59e0b;">
        <div class="kpi-label">Puncak Arus (25/26)</div>
        <div class="kpi-value">{puncak_h}</div>
        <span class="kpi-badge-neutral">{fmt_id(puncak_val)} {satuan}</span>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# 6. GRID TANGGAL INTERAKTIF (H-7 s.d. H+12)
# ==========================================
if 'selected_h' not in st.session_state:
    st.session_state.selected_h = None

st.markdown('<div class="chart-box"><div class="chart-title">📈 GRAFIK TREN HARIAN (KLIK TANGGAL UNTUK SOROT)</div>', unsafe_allow_html=True)

# Baris 1: H-7 s.d. H+2 (10 tombol)
cols1 = st.columns(10)
for idx, h in enumerate(range(-7, 3)):
    tgl_num = 25 + h
    label = f"{tgl_num} Des\n{format_h(h)}"
    with cols1[idx]:
        if st.button(label, key=f"btn_{h}"):
            st.session_state.selected_h = h if st.session_state.selected_h != h else None

# Baris 2: H+3 s.d. H+12 (10 tombol)
cols2 = st.columns(10)
for idx, h in enumerate(range(3, 13)):
    tgl_num = (25 + h) if (25 + h) <= 31 else (25 + h - 31)
    bln = "Des" if (25 + h) <= 31 else "Jan"
    label = f"{tgl_num:02d} {bln}\n{format_h(h)}"
    with cols2[idx]:
        if st.button(label, key=f"btn_{h}"):
            st.session_state.selected_h = h if st.session_state.selected_h != h else None

# ==========================================
# 7. GRAFIK GARIS UTAMA (PLOTLY)
# ==========================================
p_25 = df_plot[df_plot['Periode'] == '2025/2026'].sort_values('H')
p_24 = df_plot[df_plot['Periode'] == '2024/2025'].sort_values('H')

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=[format_h(h) for h in p_25['H']],
    y=p_25['Total'],
    mode='lines+markers',
    name='Nataru 2025/2026',
    line=dict(color='#10b981', width=3.5, shape='spline'),
    marker=dict(size=8, color='#10b981'),
    hovertemplate='<b>%{x}</b><br>2025/2026: %{y:,.0f}<extra></extra>'
))

fig.add_trace(go.Scatter(
    x=[format_h(h) for h in p_24['H']],
    y=p_24['Total'],
    mode='lines+markers',
    name='Nataru 2024/2025',
    line=dict(color='#ef4444', width=2.5, dash='dash', shape='spline'),
    marker=dict(size=7, color='#ef4444'),
    hovertemplate='<b>%{x}</b><br>2024/2025: %{y:,.0f}<extra></extra>'
))

# Garis vertikal sorotan jika pengguna mengklik tombol tanggal
if st.session_state.selected_h is not None:
    sel_lbl = format_h(st.session_state.selected_h)
    fig.add_vline(x=sel_lbl, line_width=2, line_dash="dot", line_color="#0b5ed7")

fig.update_layout(
    hovermode='x unified',
    plot_bgcolor='white',
    paper_bgcolor='white',
    margin=dict(l=10, r=10, t=35, b=10),
    height=380,
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, font=dict(size=13)),
    yaxis=dict(title=f"Jumlah {satuan}", rangemode='tozero', gridcolor='#f1f5f9', zerolinecolor='#cbd5e1'),
    xaxis=dict(title="", showgrid=False),
    hoverlabel=dict(bgcolor="#0b2e59", font_size=13, font_color="white", bordercolor="#0b2e59")
)

st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# 8. BREAKDOWN LOKASI & TABEL RINGKAS
# ==========================================
col_left, col_right = st.columns([1.4, 1])

with col_left:
    st.markdown(f'<div class="chart-box"><div class="chart-title">📍 {loc_title}</div>', unsafe_allow_html=True)
    fig_bar = px.bar(
        df_loc, x='Total', y=loc_col, orientation='h',
        text_auto=',.0f', color='Total', color_continuous_scale='Blues'
    )
    fig_bar.update_layout(
        plot_bgcolor='white', paper_bgcolor='white',
        margin=dict(l=10, r=20, t=10, b=10), height=320,
        coloraxis_showscale=False, xaxis_title=satuan, yaxis_title=""
    )
    fig_bar.update_traces(textposition='outside')
    st.plotly_chart(fig_bar, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col_right:
    st.markdown('<div class="chart-box"><div class="chart-title">📋 Ringkasan Data Harian</div>', unsafe_allow_html=True)
    pivot_tbl = df_plot.pivot(index='H', columns='Periode', values='Total').reset_index()
    pivot_tbl['Hari'] = pivot_tbl['H'].apply(format_h)
    pivot_tbl = pivot_tbl.drop(columns=['H'])
    cols = ['Hari'] + [c for c in pivot_tbl.columns if c != 'Hari']
    st.dataframe(pivot_tbl[cols], use_container_width=True, height=320, hide_index=True)
    st.markdown('</div>', unsafe_allow_html=True)