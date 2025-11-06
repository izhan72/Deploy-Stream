import streamlit as st
import pymysql
import pandas as pd
from datetime import datetime, date, timedelta
import base64
from pathlib import Path
from typing import List, Optional, Tuple

# =========================
# CONFIG
# =========================
st.set_page_config(page_title="Manto Dashboard", page_icon="🧭", layout="wide")

# THEME COLORS
DARK_BG = "#0B0F17"         # base navy for components
PRIMARY_ORANGE = "#0fa4ee"  # Manto accent
NAVBAR_HEIGHT = 72
HIDE_ST_HEADER = True

# --- Read DB creds from Streamlit Secrets if present; else fallback to hard-coded (local dev) ---
if "mysql" in st.secrets:
    DB_CONFIG = {
        "host": st.secrets["mysql"]["host"],
        "user": st.secrets["mysql"]["user"],
        "password": st.secrets["mysql"]["password"],
        "database": st.secrets["mysql"]["database"],
    }
else:
    DB_CONFIG = {
        "host": "34.71.162.108",
        "user": "myuser",
        "password": "mypass",
        "database": "Manto_GCP",
    }

TABLE_NAME = "gtech_data"

# =========================
# UTILS
# =========================
def load_logo_base64(path_or_url: str = "manto_logo.png") -> str:
    """Load logo as base64; returns tiny transparent pixel if missing."""
    p = Path(path_or_url)
    try:
        if p.exists():
            return base64.b64encode(p.read_bytes()).decode()
    except Exception:
        pass
    # fallback 1x1 transparent pixel
    return ("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
            "/w8AAwMB/ek2jJkAAAAASUVORK5CYII=")

def get_connection():
    try:
        return pymysql.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
            cursorclass=pymysql.cursors.DictCursor,
            charset="utf8mb4",
            autocommit=True,
        )
    except Exception as e:
        st.error(f"Database connection failed: {e}")
        raise

def fmt_date(val):
    if pd.isna(val) or val is None:
        return ""
    try:
        if isinstance(val, datetime):
            return val.strftime("%Y-%m-%d")
        parsed = pd.to_datetime(val, errors="coerce")
        if pd.isna(parsed):
            return str(val)
        return parsed.strftime("%Y-%m-%d")
    except Exception:
        return str(val)

# =========================
# CSS
# =========================
hide_header_css = """
header[data-testid="stHeader"] { display: none; }
""" if HIDE_ST_HEADER else ""

st.markdown(
    f"""
    <style>
      {hide_header_css}

      /* Full-page gradient background */
      html, body, [class*="css"] {{
        background: linear-gradient(180deg, #0B0F17 0%, #141923 40%, #1A1F27 100%) !important;
        color: white !important;
      }}

      .block-container {{
        padding-top: 0.5rem;
      }}

      /* Sticky Navbar */
      .navbar {{
        display:flex; justify-content:center; align-items:center;
        position: sticky; top: 0; z-index: 9999;
        height: {NAVBAR_HEIGHT}px;
        background: {PRIMARY_ORANGE};
        padding: 0 42px;
        border-bottom: 1px solid rgba(255,255,255,0.15);
        box-shadow: 0 4px 18px rgba(0,0,0,0.25);
      }}
      .nav-brand {{
        display:flex; align-items:center; gap:12px;
      }}
      .nav-brand img {{ height: 36px; }}
      .brand-text {{
        font-weight: 900; letter-spacing: .6px; font-size: 20px;
        text-transform: uppercase;
        color: #ffffff;
        text-shadow: 0 1px 0 rgba(0,0,0,.2);
      }}

      /* Tabs */
      .stTabs [data-baseweb="tab-list"] {{ gap: 8px; }}
      .stTabs [data-baseweb="tab"] {{
        background: rgba(255,255,255,0.10);
        color: white;
        border-radius: 10px;
        padding: 10px 14px;
        font-weight: 600;
        border: 1px solid rgba(255,255,255,0.15);
      }}
      .stTabs [aria-selected="true"] {{
        background: #ffffff !important;
        color: {DARK_BG} !important;
      }}

      /* Cards / tables */
      .card {{
        background: rgba(11, 18, 32, 0.85);
        padding: 14px;
        border-radius: 12px;
        margin-bottom: 12px;
        border: 1px solid rgba(255,255,255,0.08);
        box-shadow: 0 8px 24px rgba(0,0,0,0.25);
      }}
      .dataframe {{ color: black; }}

      /* Buttons */
      .stButton > button[kind="primary"] {{
        background: {PRIMARY_ORANGE} !important;
        color: #0B0F17 !important;
        font-weight: 800 !important;
        border: none !important;
      }}
    </style>
    """,
    unsafe_allow_html=True
)

# =========================
# NAVBAR (Manto)
# =========================
logo_b64 = load_logo_base64("manto_logo.png")
st.markdown(
    f"""
    <div class="navbar">
      <div class="nav-brand">
        <img src="data:image/png;base64,{logo_b64}" alt="Manto">
        <div class="brand-text">MANTO DASHBOARD</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True
)

# Spacer to push content BELOW sticky navbar
st.markdown(f"<div style='height:{NAVBAR_HEIGHT}px'></div>", unsafe_allow_html=True)

# =========================
# DATA FUNCTIONS
# =========================
def fetch_customer(name: str, phone: str) -> pd.DataFrame:
    conn = get_connection()
    cur = conn.cursor()
    try:
        if name:
            q = f"SELECT * FROM {TABLE_NAME} WHERE Customer LIKE %s"
            cur.execute(q, (f"%{name}%",))
        elif phone:
            q = f"SELECT * FROM {TABLE_NAME} WHERE ContactNo LIKE %s"
            cur.execute(q, (f"%{phone}%",))
        else:
            return pd.DataFrame()
        rows = cur.fetchall()
        return pd.DataFrame(rows)
    finally:
        cur.close(); conn.close()

def fetch_by_barcode(barcode: str):
    conn = get_connection()
    cur = conn.cursor()
    try:
        query = f"""
            SELECT DesignNo, Sizes, Color, Brand, Price, Barcode, Location, Qty, BillDate
            FROM {TABLE_NAME}
            WHERE Barcode = %s
            ORDER BY BillDate DESC
        """
        cur.execute(query, (barcode,))
        return cur.fetchall()
    finally:
        cur.close(); conn.close()

def fetch_by_designno(designno: str):
    conn = get_connection()
    cur = conn.cursor()
    try:
        query = f"""
            SELECT DesignNo, Sizes, Color, Brand, Price, Barcode, Location, Qty, BillDate
            FROM {TABLE_NAME}
            WHERE DesignNo = %s
            ORDER BY Sizes, BillDate DESC
        """
        cur.execute(query, (designno,))
        return cur.fetchall()
    finally:
        cur.close(); conn.close()

def list_tables(schema: str) -> List[str]:
    sql = """
    SELECT TABLE_NAME
    FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'
    ORDER BY TABLE_NAME
    """
    conn = get_connection(); cur = conn.cursor()
    try:
        cur.execute(sql, (schema,))
        return [r["TABLE_NAME"] for r in cur.fetchall()]
    finally:
        cur.close(); conn.close()

def discover_date_columns(schema: str, table: str) -> List[Tuple[str, str]]:
    """Return [(col_name, data_type_sql)] of likely date/datetime columns."""
    sql = """
    SELECT COLUMN_NAME, DATA_TYPE
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s
    ORDER BY ORDINAL_POSITION
    """
    conn = get_connection(); cur = conn.cursor()
    try:
        cur.execute(sql, (schema, table))
        rows = cur.fetchall()
    finally:
        cur.close(); conn.close()

    candidates: List[Tuple[str, str]] = []
    preferred_prefix = ("billdate", "day", "date", "created", "orderdate", "created_at", "updated_at", "receivedate", "dcdate", "dc date")
    for r in rows:
        col = r["COLUMN_NAME"]
        dtype = str(r["DATA_TYPE"]).lower()
        name_l = col.lower()
        if dtype in {"date", "datetime", "timestamp"} or any(p in name_l for p in preferred_prefix):
            candidates.append((col, dtype))
    def sort_key(t):
        n = t[0].lower()
        rank = 50
        if n == "billdate":
            rank = 0
        elif n in ("day", "date"):
            rank = 1
        elif "dc" in n and "date" in n:   # NEW RULE
            rank = 1.5
        elif "created" in n:
            rank = 2
        elif "order" in n and "date" in n:
            rank = 3
        elif "receive" in n and "date" in n:
            rank = 4
        return (rank, n)

    candidates.sort(key=sort_key)
    return candidates

def fetch_between(schema: str, table: str, date_col: str, d_from: date, d_to: date, limit: Optional[int]=None) -> pd.DataFrame:
    q = f"SELECT * FROM `{schema}`.`{table}` WHERE `{date_col}` >= %s AND `{date_col}` < %s"
    if limit:
        q += " LIMIT %s"
    params = (d_from.strftime("%Y-%m-%d"), (d_to + timedelta(days=1)).strftime("%Y-%m-%d"))
    if limit:
        params = params + (int(limit),)
    conn = get_connection(); cur = conn.cursor()
    try:
        cur.execute(q, params)
        rows = cur.fetchall()
        return pd.DataFrame(rows)
    finally:
        cur.close(); conn.close()

# =========================
# TABS
# =========================
tab_customer, tab_sales, tab_fetch = st.tabs(["👤 Customer", "📦 Sales", "🗄️ Data Fetch"])

# ---------- Customer Tab ----------
with tab_customer:
    st.header("🔎 Customer Search")
    c1, c2, c3 = st.columns([2,2,1])
    with c1:
        name_input = st.text_input("Customer Name")
    with c2:
        phone_input = st.text_input("Phone Number")
    with c3:
        search_customer = st.button("Search")

    if search_customer:
        df = fetch_customer(name_input.strip(), phone_input.strip())
        if not df.empty:
            st.success(f"✅ Found {len(df)} result(s)")
            st.dataframe(df, use_container_width=True)
            st.info("Tip: Need product detail? Jump to Sales tab.")
        else:
            st.warning("❌ No matching records found.")

# ---------- Sales Tab ----------
with tab_sales:
    st.header("📦 Barcode & DesignNo Lookup (Auto Detect)")
    q = st.text_input(
        "Scan or enter barcode / design no",
        placeholder="e.g. 8901234567890 or D1099",
        key="sales_search_input"
    )
    search_sales = st.button("Search Product")

    if search_sales:
        query_str = q.strip()
        if query_str == "":
            st.warning("Please enter a barcode or DesignNo.")
        else:
            is_barcode = query_str.replace("-", "").isdigit()

            if is_barcode:
                rows = fetch_by_barcode(query_str)
                if not rows:
                    st.error("❌ No product found for this barcode.")
                else:
                    first = rows[0]
                    lc, rc = st.columns([2,3])
                    with lc:
                        st.markdown("<div class='card'>", unsafe_allow_html=True)
                        st.markdown(f"**🧾 Design No:** `{first.get('DesignNo','')}`")
                        st.markdown(f"**🏷 Brand:** `{first.get('Brand','')}`")
                        st.markdown(f"**🎨 Color:** `{first.get('Color','')}`")
                        st.markdown(f"**📦 Size:** `{first.get('Sizes','')}`")
                        st.markdown(f"**💰 Price:** `{first.get('Price','')}`")
                        st.markdown(f"**🎯 Barcode:** `{first.get('Barcode','')}`")
                        st.markdown("</div>", unsafe_allow_html=True)

                    with rc:
                        st.markdown("<div class='card'>", unsafe_allow_html=True)
                        st.markdown("### 📍 Location & Date Stock (this barcode)")
                        df = pd.DataFrame(rows)
                        if "BillDate" in df.columns:
                            df["BillDate"] = df["BillDate"].apply(fmt_date)
                        display_cols = ["Location", "BillDate", "Qty", "Barcode"]
                        available_cols = [c for c in display_cols if c in df.columns]
                        st.dataframe(df[available_cols].reset_index(drop=True), use_container_width=True)
                        st.markdown("</div>", unsafe_allow_html=True)

                        st.markdown("<div class='card'>", unsafe_allow_html=True)
                        st.markdown("### ✅ Totals by Location")
                        try:
                            df["Qty"] = pd.to_numeric(df["Qty"], errors="coerce").fillna(0)
                            sum_df = df.groupby("Location", as_index=False)["Qty"].sum()
                            sum_df = sum_df.rename(columns={"Qty": "TotalQty"})
                            st.dataframe(sum_df, use_container_width=True)
                        except Exception:
                            st.info("No numeric Qty to summarize.")
                        st.markdown("</div>", unsafe_allow_html=True)

            else:
                rows = fetch_by_designno(query_str)
                if not rows:
                    st.error("❌ No records found for this DesignNo.")
                else:
                    df_all = pd.DataFrame(rows)
                    if "BillDate" in df_all.columns:
                        df_all["BillDate"] = df_all["BillDate"].apply(fmt_date)

                    sample = df_all.iloc[0]
                    st.markdown("<div class='card'>", unsafe_allow_html=True)
                    st.markdown(f"**🧾 Design No:** `{sample.get('DesignNo','')}`")
                    st.markdown(f"**🏷 Brand:** `{sample.get('Brand','')}`")
                    st.markdown(f"**🎨 Color (sample):** `{sample.get('Color','')}`")
                    st.markdown("</div>", unsafe_allow_html=True)

                    try:
                        df_all["Qty"] = pd.to_numeric(df_all["Qty"], errors="coerce").fillna(0)
                        summary = (
                            df_all.groupby("Sizes", as_index=False)["Qty"]
                            .sum()
                            .rename(columns={"Qty": "TotalQty"})
                            .sort_values(by="Sizes")
                        )
                    except Exception:
                        summary = pd.DataFrame(columns=["Sizes", "TotalQty"])

                    st.subheader("🧵 Sizes available under this DesignNo")
                    st.dataframe(summary.reset_index(drop=True), use_container_width=True)

                    sizes_sorted = sorted(df_all["Sizes"].dropna().unique().tolist(), key=lambda s: str(s))
                    for size in sizes_sorted:
                        with st.expander(f"Size: {size} — details"):
                            df_size = df_all[df_all["Sizes"] == size].copy()
                            if df_size.empty:
                                st.info("No records for this size.")
                                continue
                            try:
                                grouped = (
                                    df_size.groupby(["Location", "BillDate"], as_index=False)["Qty"]
                                    .sum()
                                    .sort_values(["Location", "BillDate"], ascending=[True, False])
                                )
                            except Exception:
                                grouped = df_size[["Location", "BillDate", "Qty"]].copy()

                            st.markdown("**📊 Location | BillDate | Qty**")
                            st.dataframe(grouped.reset_index(drop=True), use_container_width=True)

                            if "Barcode" in df_size.columns:
                                br = df_size[["Barcode", "Location", "Qty", "BillDate"]].drop_duplicates()
                                st.markdown("**🔖 Related Barcodes (sample)**")
                                st.dataframe(br.reset_index(drop=True), use_container_width=True)

# ---------- Data Fetch Tab ----------
with tab_fetch:
    st.header("🗄️ Data Fetch — pick a table, a date column & date range")

    left, right = st.columns([2,3])

    with left:
        with st.spinner("Loading tables..."):
            all_tables = list_tables(DB_CONFIG["database"]) or []
        tbl = st.selectbox("Table", options=all_tables, index=all_tables.index(TABLE_NAME) if TABLE_NAME in all_tables else 0)

        date_cols = discover_date_columns(DB_CONFIG["database"], tbl)
        date_col_names = [c[0] for c in date_cols] or []
        default_idx = 0
        if "BillDate" in date_col_names:
            default_idx = date_col_names.index("BillDate")
        dcol = st.selectbox("Date column", options=date_col_names if date_col_names else ["<no date-like columns>"], index=default_idx if date_cols else 0, disabled=not bool(date_cols))

        if not date_cols:
            st.warning("No date-like columns found for this table. Try another table.")

    with right:
        today = date.today()
        last7 = today - timedelta(days=7)
        c1, c2, c3 = st.columns([1,1,1])
        with c1:
            d_from = st.date_input("From", value=last7)
        with c2:
            d_to = st.date_input("To", value=today)
        with c3:
            limit_rows = st.number_input("Row limit", min_value=0, value=2000, help="0 = no limit")

        run = st.button("Fetch Data", type="primary")

    if run:
        if not date_cols:
            st.stop()
        if d_from > d_to:
            st.error("❌ 'From' date must be on/before 'To' date.")
            st.stop()
        with st.spinner("Querying database..."):
            df = fetch_between(DB_CONFIG["database"], tbl, dcol, d_from, d_to, None if limit_rows == 0 else int(limit_rows))
        if df.empty:
            st.warning("No rows found for the selected range.")
        else:
            st.success(f"✅ {len(df):,} row(s) fetched from `{tbl}`")
            st.dataframe(df, use_container_width=True)

            with st.expander("Summary (first 20 cols)"):
                sub = df.iloc[:, : min(20, df.shape[1])]
                st.write(sub.describe(include='all').T)

            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="⬇️ Download CSV",
                data=csv,
                file_name=f"{tbl}_{d_from}_{d_to}.csv",
                mime="text/csv",
            )

            with st.expander("Show SQL used"):
                sql_preview = (
                    f"SELECT * FROM `{DB_CONFIG['database']}`.`{tbl}`\n"
                    f"WHERE `{dcol}` >= '{d_from:%Y-%m-%d}' AND `{dcol}` < '{(d_to + timedelta(days=1)):%Y-%m-%d}'\n"
                    + ("" if limit_rows == 0 else f"LIMIT {int(limit_rows)};")
                )
                st.code(sql_preview, language="sql")

# =========================
# FOOTER
# =========================
st.markdown("---")
st.caption("© 2025 Manto — All rights reserved.")
