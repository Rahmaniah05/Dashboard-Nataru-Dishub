import os
import json
from datetime import datetime, timezone, timedelta
import pandas as pd
import gspread
import tomllib
from google.oauth2.service_account import Credentials

# ID Google Sheets
SHEET_DARAT_ID = "1qswWMmqKDFF-EXifrB70soPHsfOO3NFdqTIgiwN8kVo"
SHEET_LAUT_ID = "1lkMLuR2-dJvlwFbPm9CDBWD3qYsQ252YS-tlAaXe13g"
SHEET_TOL_ID = "1OaqhqOu3jCdRGWZhC0gkQ9nkkVdu_bJOWNEjI8Pzh3s"

def get_client():
    raw_secret = os.environ.get("GCP_SERVICE_ACCOUNT", "").strip()
    if not raw_secret:
        raise ValueError("Environment variable GCP_SERVICE_ACCOUNT belum diatur di GitHub Secrets!")
    try:
        info = json.loads(raw_secret)
    except json.JSONDecodeError:
        try:
            parsed = tomllib.loads(raw_secret)
            info = parsed.get("gcp_service_account", parsed)
        except Exception:
            # Fallback: ambil bagian JSON mulai dari '{' pertama sampai '}' terakhir
            start = raw_secret.find("{")
            end = raw_secret.rfind("}")
            if start != -1 and end != -1:
                info = json.loads(raw_secret[start:end + 1])
            else:
                raise
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets.readonly",
        "https://www.googleapis.com/auth/drive.readonly",
    ]
    creds = Credentials.from_service_account_info(info, scopes=scopes)
    return gspread.authorize(creds)

def read_tab(client, sheet_id, tab_names):
    sh = client.open_by_key(sheet_id)
    ws = None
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
        n = c.strip() if c.strip() else f"Kolom_{i+1}"
        if n in seen:
            seen[n] += 1
            n = f"{n}_{seen[n]}"
        else:
            seen[n] = 0
        cols.append(n)
    return pd.DataFrame(data[1:], columns=cols)

def clean_num(series):
    s = series.astype(str).str.strip().str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(s, errors="coerce").fillna(0)

def assign_nataru(dt):
    if pd.isna(dt):
        return None, None
    y, m, d = dt.year, dt.month, dt.day
    if m == 12 and d >= 18:
        return f"{y}/{y+1}", (dt.normalize() - pd.Timestamp(y, 12, 25)).days
    if m == 1 and d <= 6:
        return f"{y-1}/{y}", (dt.normalize() - pd.Timestamp(y - 1, 12, 25)).days
    return None, None

def fmt_h(h):
    return "H" if h == 0 else f"H{h:+d}"

def fmt_id(val):
    return f"{val:,.0f}".replace(",", ".")

def calc_pct(cur, prev):
    if prev and prev > 0:
        pct = (cur - prev) / prev * 100
        arrow = "▲" if pct >= 0 else "▼"
        return f"{arrow} {pct:+.1f}%"
    return "-"

def load_darat(client):
    df = read_tab(client, SHEET_DARAT_ID, ["Form Responses 1", "Form_Responses1"])
    df["dt"] = pd.to_datetime(df.get("Timestamp", pd.Series(dtype=str)), dayfirst=True, format="mixed", errors="coerce")
    df = df.dropna(subset=["dt"]).copy()
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Total"] = clean_num(df["Jumlah Penumpang Berangkat"]) + clean_num(df["Jumlah Penumpang Datang"])
    return df, "Lokasi Terminal", "Penumpang"

def load_laut(client):
    df = read_tab(client, SHEET_LAUT_ID, ["Data Manifes"])
    df["dt"] = pd.to_datetime(df["Timestamp"], dayfirst=True, format="mixed", errors="coerce")
    df = df.dropna(subset=["dt"]).copy()
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    df["Total"] = clean_num(df["JUMLAH PENUMPANG"])
    return df, "NAMA KAPAL", "Penumpang"

def load_tol(client):
    df = read_tab(client, SHEET_TOL_ID, ["Form_Responses1", "Form Responses 1"])
    dcol = next((c for c in ["Timestamp", "Cap waktu", "Tanggal"] if c in df.columns), None)
    df["dt"] = pd.to_datetime(df[dcol], dayfirst=True, format="mixed", errors="coerce") if dcol else pd.NaT
    df = df.dropna(subset=["dt"]).copy()
    df[["Periode", "H"]] = df["dt"].apply(lambda x: pd.Series(assign_nataru(x)))
    df = df.dropna(subset=["Periode"]).copy()
    df["H"] = df["H"].astype(int)
    gerbang_cols = [c for c in df.columns if "Gerbang" in c]
    for c in gerbang_cols:
        df[c] = clean_num(df[c])
    df["Total"] = clean_num(df["Total"]) if "Total" in df.columns else df[gerbang_cols].sum(axis=1)
    return df, gerbang_cols, "Kendaraan"

def summarize_moda(name, df, loc_info, satuan):
    periodes = sorted(df["Periode"].unique().tolist(), reverse=True)
    p0 = periodes[0] if len(periodes) > 0 else None
    p1 = periodes[1] if len(periodes) > 1 else None
    p2 = periodes[2] if len(periodes) > 2 else None

    def get_total(p):
        return df[df["Periode"] == p]["Total"].sum() if p else 0

    t0, t1, t2 = get_total(p0), get_total(p1), get_total(p2)
    pct_p1 = calc_pct(t0, t1) if p1 else "-"
    pct_p2 = calc_pct(t0, t2) if p2 else "-"

    puncak_str, top_loc_str = "-", "-"
    if p0:
        d0 = df[df["Periode"] == p0]
        daily = d0.groupby("H")["Total"].sum()
        if not daily.empty and daily.max() > 0:
            pk_h = int(daily.idxmax())
            puncak_str = f"{fmt_h(pk_h)} ({fmt_id(daily.max())} {satuan.lower()})"
        if isinstance(loc_info, str):
            loc_sum = d0.groupby(loc_info)["Total"].sum()
            if not loc_sum.empty:
                top_loc_str = f"{loc_sum.idxmax()} ({fmt_id(loc_sum.max())} {satuan.lower()})"
        else:
            sums = {c: d0[c].sum() for c in loc_info}
            if sums:
                top_k = max(sums, key=sums.get)
                top_loc_str = f"{top_k} ({fmt_id(sums[top_k])} {satuan.lower()})"

    return {
        "name": name, "satuan": satuan,
        "p0": p0, "p1": p1, "p2": p2,
        "t0": t0, "t1": t1, "t2": t2,
        "pct_p1": pct_p1, "pct_p2": pct_p2,
        "puncak": puncak_str, "top_loc": top_loc_str
    }

def main():
    client = get_client()
    d_df, d_loc, d_sat = load_darat(client)
    l_df, l_loc, l_sat = load_laut(client)
    t_df, t_loc, t_sat = load_tol(client)

    summaries = [
        summarize_moda("🚌 Moda Darat", d_df, d_loc, d_sat),
        summarize_moda("🚢 Moda Laut", l_df, l_loc, l_sat),
        summarize_moda("🛣️ Tol Sibanceh", t_df, t_loc, t_sat),
    ]

    wib = timezone(timedelta(hours=7))
    now_str = datetime.now(wib).strftime("%d %b %Y, %H:%M WIB")
    p0 = summaries[0]["p0"] or "Terbaru"
    p1 = summaries[0]["p1"] or "Tahun-1"
    p2 = summaries[0]["p2"] or "Tahun-2"

    lines = [
        "# 📊 Dashboard Pergerakan Libur Nataru — Dishub Aceh",
        "",
        f"> *Ringkasan ini diperbarui otomatis dari Google Sheets pada **{now_str}**.*",
        "",
        f"## Ringkasan Perbandingan ({p0} vs {p1} vs {p2})",
        "",
        f"| Moda Transportasi | {p2} | {p1} | **{p0} (Terbaru)** | Tren vs {p1} | Tren vs {p2} |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for s in summaries:
        lines.append(
            f"| **{s['name']}** ({s['satuan']}) | {fmt_id(s['t2'])} | {fmt_id(s['t1'])} | **{fmt_id(s['t0'])}** | {s['pct_p1']} | {s['pct_p2']} |"
        )

    lines.extend(["", f"## Kesimpulan Utama ({p0})", ""])
    for s in summaries:
        lines.append(f"* **{s['name']}:** Puncak arus tercatat pada **{s['puncak']}**, dengan lokasi/unit terpadat di **{s['top_loc']}**.")

    lines.extend([
        "",
        "---",
        "*Catatan: Dashboard interaktif (Streamlit) membaca data langsung dari Google Sheets secara real-time, bukan dari file statis di repository ini.*",
    ])

    with open("README.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()
