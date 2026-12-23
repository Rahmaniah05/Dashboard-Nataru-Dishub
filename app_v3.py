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

SHEET_MAP = {
    "Moda Darat (Terminal)": SHEET_DARAT_ID,
    "Moda Laut (Penyeberangan)": SHEET_LAUT_ID,
    "Tol Sibanceh (Kendaraan)": SHEET_TOL_ID,
}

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
    .admin-banner {
        background: #1e293b; color: #f8fafc; padding: 14px 20px; border-radius: 12px;
        margin-bottom: 16px; border-left: 6px solid #f59e0b;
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
# 3. KONEKSI GOOGLE SHEETS (AUTO-REFRESH 30 DETIK)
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
def get_sheet_tabs(sheet_id):
    client = get_gspread_client()
    sh = client.open_by_key(sheet_id)
    return [ws.title for ws in sh.worksheets()]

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

    # Rapikan header kosong / duplikat agar st.dataframe tidak pernah ValueError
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

def detect_date_col(df):
    for cand in ["Timestamp", "Cap waktu", "Tanggal"]:
        if cand in df.columns:
            return cand
    return None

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
    df["dt"] = pd.to_datetime(df.get("Timestamp", pd.Series(dtype=str)), dayfirst=True, format="mixed", errors="coerce")
    df = df.dropna(subset=["dt"]).copy()
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Berangkat"] = clean_num(df["Jumlah Penumpang Berangkat"])
    df["Datang"] = clean_num(df["Jumlah Penumpang Datang"])
    df["Total"] = df["Berangkat"] + df["Datang"]
    valid_rows = df[df["Total"] > 0]
    last_dt = valid_rows["dt"].max() if not valid_rows.empty else None
    daily = df.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    loc = df.groupby(["Periode", "Lokasi Terminal"], as_index=False)["Total"].sum()
    return daily, loc, last_dt

def process_laut():
    df = read_gsheet(SHEET_LAUT_ID, ["Data Manifes"])
    df["dt"] = pd.to_datetime(df["Timestamp"], dayfirst=True, format="mixed", errors="coerce")
    df = df.dropna(subset=["dt"]).copy()
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Total"] = clean_num(df["JUMLAH PENUMPANG"])
    df["Datang"] = clean_num(df["KEDATANGAN BALOHAN"]) if "KEDATANGAN BALOHAN" in df.columns else 0
    df["Berangkat"] = clean_num(df["KEBERANGKATAN BALOHAN"]) if "KEBERANGKATAN BALOHAN" in df.columns else 0
    valid_rows = df[df["Total"] > 0]
    last_dt = valid_rows["dt"].max() if not valid_rows.empty else None
    daily = df.groupby(["Periode", "H"], as_index=False)[["Berangkat", "Datang", "Total"]].sum()
    loc = df.groupby(["Periode", "NAMA KAPAL"], as_index=False)["Total"].sum()
    return daily, loc, last_dt

def process_tol():
    df = read_gsheet(SHEET_TOL_ID, ["Form_Responses1", "Form Responses 1"])
    dcol = detect_date_col(df)
    df["dt"] = pd.to_datetime(df[dcol], dayfirst=True, format="mixed", errors="coerce") if dcol else pd.NaT
    df = df.dropna(subset=["dt"]).copy()
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru_label(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    gerbang_cols = [c for c in df.columns if "Gerbang" in c]
    for c in gerbang_cols:
        df[c] = clean_num(df[c])
    df["Total"] = clean_num(df["Total"]) if "Total" in df.columns else df[gerbang_cols].sum(axis=1)
    valid_rows = df[df["Total"] > 0]
    last_dt = valid_rows["dt"].max() if not valid_rows.empty else None
    daily = df.groupby(["Periode", "H"], as_index=False)["Total"].sum()
    loc_list = []
    for p, grp in df.groupby("Periode"):
        s = grp[gerbang_cols].sum().reset_index()
        s.columns = ["Gerbang", "Total"]
        s["Periode"] = p
        loc_list.append(s)
    loc = pd.concat(loc_list, ignore_index=True) if loc_list else pd.DataFrame(columns=["Periode", "Gerbang", "Total"])
    return daily, loc, last_dt

# ==========================================
# 4. SIDEBAR & LOGIN ADMIN DISHUB
# ==========================================
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False

with st.sidebar:
    st.markdown("### ℹ️ Tentang Dashboard")
    st.caption("Data tersinkronisasi otomatis setiap 30 detik langsung dari Google Sheets Dishub Aceh.")
    if st.button("🔄 Refresh Data Sekarang"):
        st.cache_data.clear()
        st.rerun()

    st.markdown("---")
    st.markdown("### 🔐 Akses Admin Dishub")
    if not st.session_state.is_admin:
        with st.form("login_admin"):
            pwd = st.text_input("Password Admin", type="password", placeholder="Masukkan password...")
            submit = st.form_submit_button("Masuk Mode Admin")
            if submit:
                secret_pwd = st.secrets.get("admin_password", "")
                if secret_pwd and pwd == secret_pwd:
                    st.session_state.is_admin = True
                    st.rerun()
                else:
                    st.error("Password salah atau belum diatur di Secrets.")
    else:
        st.success("Anda masuk sebagai **Admin Dishub**")
        if st.button("Keluar Mode Admin"):
            st.session_state.is_admin = False
            st.rerun()

# ==========================================
# 5. PANEL KHUSUS ADMIN (HANYA MUNCUL SETELAH LOGIN)
# ==========================================
if st.session_state.is_admin:
    st.markdown("""
    <div class="admin-banner">
        <div style="font-size:18px; font-weight:800;">🛠️ Panel Khusus Admin Dishub Aceh</div>
        <div style="font-size:13px; opacity:0.85;">Filter detail file, nama sheet/tab, rentang tanggal bebas, dan unduh data mentah (tidak terlihat oleh masyarakat umum).</div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("🔍 Buka Filter Detail (Sheet, Tanggal & Lokasi)", expanded=True):
        c_f1, c_f2, c_f3 = st.columns([1.1, 1.1, 1.3])
        with c_f1:
            pilih_moda_admin = st.selectbox("1. Pilih File / Moda:", list(SHEET_MAP.keys()))
        sel_sheet_id = SHEET_MAP[pilih_moda_admin]

        daftar_tab = get_sheet_tabs(sel_sheet_id)
        with c_f2:
            pilih_tab = st.selectbox("2. Pilih Sheet / Tab:", daftar_tab)

        df_raw = read_gsheet(sel_sheet_id, pilih_tab)
        date_col = detect_date_col(df_raw)

        df_filtered = df_raw.copy()
        if date_col:
            df_filtered["_dt"] = pd.to_datetime(df_filtered[date_col], dayfirst=True, format="mixed", errors="coerce")
            valid_dt = df_filtered["_dt"].dropna()
            if not valid_dt.empty:
                min_d = valid_dt.min().date()
                max_d = valid_dt.max().date()
                with c_f3:
                    tgl_range = st.date_input(
                        f"3. Rentang Tanggal ({date_col}):",
                        value=(min_d, max_d),
                        min_value=min_d,
                        max_value=max_d
                    )
                if len(tgl_range) == 2:
                    start_d, end_d = tgl_range
                    df_filtered = df_filtered[
                        (df_filtered["_dt"].dt.date >= start_d) & (df_filtered["_dt"].dt.date <= end_d)
                    ]
            else:
                with c_f3:
                    st.info("Kolom tanggal kosong / tidak terbaca.")
        else:
            with c_f3:
                st.info("Tab ini tidak memiliki kolom tanggal standar.")

        # Filter lokasi / kapal / tujuan bila tersedia
        filter_candidates = [c for c in ["Lokasi Terminal", "NAMA KAPAL", "JENIS KAPAL", "PELABUHAN ASAL", "TUJUAN"] if c in df_filtered.columns]
        if filter_candidates:
            cols_fc = st.columns(len(filter_candidates))
            for idx, fc in enumerate(filter_candidates):
                opsi = sorted([x for x in df_filtered[fc].dropna().unique().tolist() if str(x).strip() != ""])
                with cols_fc[idx]:
                    pilih_fc = st.multiselect(f"Filter {fc}:", opsi, default=[])
                    if pilih_fc:
                        df_filtered = df_filtered[df_filtered[fc].isin(pilih_fc)]

        df_show = df_filtered.drop(columns=["_dt"], errors="ignore")
        st.caption(f"Menampilkan **{len(df_show):,}** baris dari tab **`{pilih_tab}`** ({pilih_moda_admin}).".replace(",", "."))
        st.dataframe(df_show, use_container_width=True, height=300)

        csv_admin = df_show.to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"⬇️ Download Data Filter ({pilih_tab}) — CSV",
            data=csv_admin,
            file_name=f"admin_{pilih_tab.lower().replace(' ', '_')}.csv",
            mime="text/csv"
        )
    st.markdown("---")

# ==========================================
# 6. TAMPILAN UTAMA (MASYARAKAT UMUM & ADMIN)
# ==========================================
darat_daily, darat_loc, darat_last = process_darat()
laut_daily, laut_loc, laut_last = process_laut()
tol_daily, tol_loc, tol_last = process_tol()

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

st.markdown(f"""
<div class="header-banner">
    <div class="header-title">🚦 Informasi Arus Libur Nataru — Dishub Aceh</div>
    <div class="header-sub">Pantauan langsung pergerakan masyarakat pada periode H-7 (18 Des) s.d. H+12 (6 Jan)</div>
    <div class="update-pill">🕒 Data terakhir masuk: {last_str}</div>
</div>
""", unsafe_allow_html=True)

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

# Status Kepadatan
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

# KPI Cards
max_row = df_utama.sort_values("Total", ascending=False).head(1) if not df_utama.empty else pd.DataFrame()
puncak_h = format_h(int(max_row["H"].values[0])) if not max_row.empty else "-"
puncak_val = max_row["Total"].values[0] if not max_row.empty else 0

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
    <div class="kpi-card" style="border-top-color:#0d6efd;">
        <div class="kpi-label">Total {p_utama}</div>
        <div class="kpi-value">{fmt_id(tot_utama)}</div>
        {badge_html}
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="kpi-card" style="border-top-color:#10b981;">
        <div class="kpi-label">Rata-rata Harian</div>
        <div class="kpi-value">{fmt_id(avg_utama)}</div>
        <span class="kpi-badge-neutral">{satuan} / hari</span>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="kpi-card" style="border-top-color:#f59e0b;">
        <div class="kpi-label">Puncak Arus ({p_utama})</div>
        <div class="kpi-value">{puncak_h}</div>
        <span class="kpi-badge-neutral">{fmt_id(puncak_val)} {satuan}</span>
    </div>
    """, unsafe_allow_html=True)

with c4:
    top_loc_name = df_loc.iloc[-1][loc_col] if not df_loc.empty else "-"
    top_loc_val = df_loc.iloc[-1]["Total"] if not df_loc.empty else 0
    st.markdown(f"""
    <div class="kpi-card" style="border-top-color:#6366f1;">
        <div class="kpi-label">Lokasi Terpadat</div>
        <div class="kpi-value" style="font-size:17px; margin:10px 0 8px 0;">{top_loc_name}</div>
        <span class="kpi-badge-neutral">{fmt_id(top_loc_val)} {satuan}</span>
    </div>
    """, unsafe_allow_html=True)

# Ringkasan & Tips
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
        <b>💡 Ringkasan & Tips Perjalanan:</b><br>
        • Titik paling ramai pada periode <b>{p_utama}</b> adalah <b>{top_loc_name}</b> ({fmt_id(top_loc_val)} {satuan.lower()}).<br>
        • Puncak pergerakan tertinggi sejauh ini terjadi pada <b>{puncak_h}</b>.{puncak_banding_text} Untuk perjalanan lebih nyaman, pertimbangkan berangkat di luar hari puncak.
    </div>
    """, unsafe_allow_html=True)

# Kalender & Grafik Tren (Dengan Kisaran Angka Jelas untuk Masyarakat)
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
    <div class="chart-title">📅 Kalender Kepadatan & Tren Harian (Klik Tanggal untuk Sorot)</div>
    <div class="legend-kal">{legend_text}</div>
""", unsafe_allow_html=True)

cols1 = st.columns(10)
for idx, h in enumerate(range(-7, 3)):
    dot = get_dot(h_val_map.get(h), avg_utama)
    with cols1[idx]:
        if st.button(f"{dot} {25 + h} Des\n{format_h(h)}", key=f"v2_btn_{h}"):
            st.session_state.selected_h = h if st.session_state.selected_h != h else None
            st.rerun()

cols2 = st.columns(10)
for idx, h in enumerate(range(3, 13)):
    tgl_num = (25 + h) if (25 + h) <= 31 else (25 + h - 31)
    bln = "Des" if (25 + h) <= 31 else "Jan"
    dot = get_dot(h_val_map.get(h), avg_utama)
    with cols2[idx]:
        if st.button(f"{dot} {tgl_num:02d} {bln}\n{format_h(h)}", key=f"v2_btn_{h}"):
            st.session_state.selected_h = h if st.session_state.selected_h != h else None
            st.rerun()

fig = go.Figure()
colors = ["#0d6efd", "#ef4444", "#10b981", "#f59e0b", "#8b5cf6"]
for i, p in enumerate(sorted(df_plot["Periode"].unique(), reverse=True)):
    sub = df_plot[df_plot["Periode"] == p].sort_values("H")
    fig.add_trace(go.Scatter(
        x=[format_h(h) for h in sub["H"]],
        y=sub["Total"],
        mode="lines+markers",
        name=f"Nataru {p}",
        line=dict(color=colors[i % len(colors)], width=3.5 if i == 0 else 2.5, dash="solid" if i == 0 else "dash", shape="spline"),
        marker=dict(size=8 if i == 0 else 6),
        hovertemplate=f"<b>%{{x}}</b><br>{p}: %{{y:,.0f}} {satuan}<extra></extra>"
    ))

if st.session_state.selected_h is not None:
    fig.add_vline(x=format_h(st.session_state.selected_h), line_width=2.5, line_dash="dot", line_color="#0b2e59")

fig.update_layout(
    hovermode="x unified", plot_bgcolor="white", paper_bgcolor="white",
    margin=dict(l=10, r=10, t=30, b=10), height=350,
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
    yaxis=dict(title=f"Jumlah {satuan}", rangemode="tozero", gridcolor="#f1f5f9"),
    xaxis=dict(title="", showgrid=False),
    hoverlabel=dict(bgcolor="#0b2e59", font_size=13, font_color="white")
)
st.plotly_chart(fig, use_container_width=True)
st.markdown("</div>", unsafe_allow_html=True)

# Breakdown & Berangkat vs Datang
col_l, col_r = st.columns(2)
with col_l:
    st.markdown(f'<div class="chart-box"><div class="chart-title">📍 {loc_title} ({p_utama})</div>', unsafe_allow_html=True)
    if not df_loc.empty:
        fig_bar = px.bar(
            df_loc, x="Total", y=loc_col, orientation="h",
            text_auto=",.0f", color="Total", color_continuous_scale="Blues"
        )
        fig_bar.update_layout(
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10, r=20, t=10, b=10), height=330,
            coloraxis_showscale=False, xaxis_title=satuan, yaxis_title=""
        )
        fig_bar.update_traces(textposition="outside")
        st.plotly_chart(fig_bar, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with col_r:
    if has_flow and not df_utama.empty:
        st.markdown(f'<div class="chart-box"><div class="chart-title">🔁 Perbandingan Berangkat vs Datang ({p_utama})</div>', unsafe_allow_html=True)
        tot_b = df_utama["Berangkat"].sum()
        tot_d = df_utama["Datang"].sum()
        fig_flow = go.Figure(data=[
            go.Bar(name="Berangkat (Keluar)", x=[format_h(h) for h in df_utama["H"]], y=df_utama["Berangkat"], marker_color="#0d6efd"),
            go.Bar(name="Datang (Masuk)", x=[format_h(h) for h in df_utama["H"]], y=df_utama["Datang"], marker_color="#10b981"),
        ])
        fig_flow.update_layout(
            barmode="group", plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10, r=10, t=10, b=10), height=300,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
            yaxis=dict(title=satuan, gridcolor="#f1f5f9")
        )
        st.plotly_chart(fig_flow, use_container_width=True)
        st.caption(f"Total Berangkat: **{fmt_id(tot_b)}** | Total Datang: **{fmt_id(tot_d)}**")
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="chart-box"><div class="chart-title">📋 Ringkasan Volume Harian ({p_utama})</div>', unsafe_allow_html=True)
        if not df_utama.empty:
            t_show = df_utama[["H", "Total"]].copy()
            t_show["Hari"] = t_show["H"].apply(format_h)
            t_show["Jumlah Kendaraan"] = t_show["Total"].apply(fmt_id)
            st.dataframe(t_show[["Hari", "Jumlah Kendaraan"]], use_container_width=True, height=330, hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)

# Kontak Darurat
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
