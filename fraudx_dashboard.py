# fraudx_dashboard_final.py
import streamlit as st
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime

# ---------- CONFIG ----------
RESULTS_DIR = r"D:\FraudX\results"
ALERTS_PATH = os.path.join(RESULTS_DIR, "alerts.csv")
METRICS_PATH = os.path.join(RESULTS_DIR, "metrics_summary.csv")
BLOCKCHAIN_PATH = os.path.join(RESULTS_DIR, "fraud_blockchain.json")
COMBINED_ROC = os.path.join(RESULTS_DIR, "Combined_ROC.png")
INDIV_ROCS = {
    "CreditCard": os.path.join(RESULTS_DIR, "CreditCard_ROC.png"),
    "PaySim": os.path.join(RESULTS_DIR, "PaySim_ROC.png"),
    "POS": os.path.join(RESULTS_DIR, "POS_ROC.png"),
}

# UI tuning (you chose medium height)
TABLE_CARD_HEIGHT = 450  # px (medium)
NORMAL_BG = "#f7fbff"

# ---------- PAGE & STYLE ----------
st.set_page_config(page_title="FRAUD-X Dashboard", layout="wide", initial_sidebar_state="collapsed")

# CSS: blurred bg, white cards, scrollable fixed table body
page_css = f"""
<style>
/* background */
[data-testid="stAppViewContainer"] {{
  background-image: linear-gradient(rgba(0,0,0,0.65),rgba(0,0,0,0.65)), url('https://plus.unsplash.com/premium_photo-1681398842383-25f5613873b1?w=600&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxzZWFyY2h8MTd8fHRlY2hub2xvZ3l8ZW58MHx8MHx8fDA%3D');
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
}}

/* card look */
.block-card {{
  background: rgba(255,255,255,0.85);
  border-radius: 12px;
  padding: 18px;
  box-shadow: 0 6px 18px rgba(0,0,0,0.06);
  
}}

.kpi {{
  background: linear-gradient(90deg, #ffffff, #f3fbff);
  border-radius: 10px;
  padding: 14px;
  text-align: center;
  box-shadow: 0 4px 10px rgba(0,0,0,0.04);
}}

.table-fixed-head {{
  border: 1px solid #e6eef9;
  border-radius: 8px;
  overflow: hidden;
}}

.table-header {{
  display: grid;
  grid-template-columns: 2fr 2fr 1fr 1fr 1.5fr 2fr;
  padding: 10px 12px;
  background: linear-gradient(90deg,#eef8ff,#ffffff);
  font-weight: 600;
  color: #1f2d3d;
  border-bottom: 1px solid #eef2f7;
}}

.table-row {{
  display: grid;
  grid-template-columns: 2fr 2fr 1fr 1fr 1.5fr 2fr;
  padding: 10px 12px;
  align-items: center;
  border-bottom: 1px solid #f2f6fb;
}}

.table-body {{
  max-height: {TABLE_CARD_HEIGHT}px;
  overflow-y: auto;
}}

.btn-inline {{
  display:flex;
  gap:8px;
  align-items:center;
  justify-content:flex-start;
}}

.small-muted {{
  color: #6b7280;
  font-size: 0.9rem;
}}

/* responsive tweak */
@media (max-width: 900px) {{
  .table-header, .table-row {{
    grid-template-columns: 1fr 1fr 1fr 1fr 1fr 1fr;
    font-size: 0.9rem;
  }}
}}
</style>
"""
st.markdown(page_css, unsafe_allow_html=True)

# ---------- HELPERS ----------
def load_alerts():
    """Load alerts.csv and return dataframe. Ensure expected columns and types."""
    if not os.path.exists(ALERTS_PATH):
        return pd.DataFrame()
    df = pd.read_csv(ALERTS_PATH, low_memory=False)
    # ensure columns exist
    for c in ["tx_id","dataset","risk_score","severity","timestamp","decision","flagged","decision_timestamp"]:
        if c not in df.columns:
            df[c] = np.nan
    # normalize
    df["risk_score"] = pd.to_numeric(df["risk_score"], errors="coerce").fillna(0.0)
    # unify severity: treat >=0.8 as CRITICAL else NORMAL (defensive)
    try:
        df.loc[df["risk_score"] >= 0.8, "severity"] = "CRITICAL"
        df.loc[df["risk_score"] < 0.8, "severity"] = df.loc[df["risk_score"] < 0.8, "severity"].fillna("NORMAL")
    except Exception:
        pass
    # fill decisions
    df["decision"] = df["decision"].fillna("PENDING")
    # parse timestamp
    try:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    except Exception:
        pass
    return df

def save_alerts(df):
    try:
        df.to_csv(ALERTS_PATH, index=False)
        return True, None
    except Exception as e:
        return False, str(e)

def append_blockchain(entry: dict):
    """Append a block-like entry into the JSON blockchain file."""
    chain = []
    if os.path.exists(BLOCKCHAIN_PATH):
        try:
            with open(BLOCKCHAIN_PATH, "r") as f:
                chain = json.load(f)
        except Exception:
            chain = []
    # create simple block wrapper with index and previous_hash (hash optional)
    idx = (chain[-1].get("index", -1) + 1) if chain and isinstance(chain, list) and isinstance(chain[-1], dict) and "index" in chain[-1] else len(chain)
    block = {
        "index": idx,
        "timestamp": str(datetime.now()),
        "data": entry
    }
    # append and write
    chain.append(block)
    try:
        with open(BLOCKCHAIN_PATH, "w") as f:
            json.dump(chain, f, indent=4, default=str)
        return True, None
    except Exception as e:
        return False, str(e)

def load_metrics():
    if not os.path.exists(METRICS_PATH):
        return pd.DataFrame()
    df = pd.read_csv(METRICS_PATH, low_memory=False)
    # keep latest per dataset
    if "timestamp" in df.columns and "dataset" in df.columns:
        df = df.sort_values("timestamp").drop_duplicates(subset=["dataset"], keep="last").reset_index(drop=True)
    return df

# ---------- TOP: Title & ROC images ----------
st.markdown("<div class='block-card'><h1 style='color:#000000;'>A unified Cybersecurity Framework with Early warning system for financial fraud detection - FraudX Dashboard</h1></div>", unsafe_allow_html=True)
st.write(" ")

# ROC row
with st.container():
    cols = st.columns([3,1,1,1])
    # combined
    if os.path.exists(COMBINED_ROC):
        try:
            cols[0].image(COMBINED_ROC, caption="Combined ROC", width='stretch')
        except Exception:
            cols[0].image(COMBINED_ROC, caption="Combined ROC")
    else:
        cols[0].info("Combined ROC not found. Run pipeline.")

    # individual rocs
    for i, (name, path) in enumerate(INDIV_ROCS.items(), start=1):
        if os.path.exists(path):
            try:
                cols[i].image(path, caption=name, width='stretch')
            except Exception:
                cols[i].image(path, caption=name)
        else:
            cols[i].info(f"{name} ROC not found.")

st.markdown("<br>", unsafe_allow_html=True)

# ---------- Load data ----------
df_all = load_alerts()
if df_all.empty:
    st.warning("alerts.csv not found or empty. Run pipeline first.")
    st.stop()

# ---------- OVERVIEW CARDS ----------
total_tx = len(df_all)
critical_total = int((df_all["severity"] == "CRITICAL").sum())
pending_crit = int(((df_all["severity"] == "CRITICAL") & (df_all["decision"] == "PENDING")).sum())

c1, c2, c3 = st.columns(3)
c1.markdown(f"<div class='kpi'><div style='font-size:18px;color:#000000'>Total transactions processed</div><div style='font-size:28px;font-weight:700;color:#000000'>{total_tx}</div></div>", unsafe_allow_html=True)
c2.markdown(f"<div class='kpi'><div style='font-size:18px;color:#000000'>Total CRITICAL</div><div style='font-size:28px;font-weight:700;color:#000000'>{critical_total}</div></div>", unsafe_allow_html=True)
c3.markdown(f"<div class='kpi'><div style='font-size:18px;color:#000000'>Pending critical</div><div style='font-size:28px;font-weight:700;color:#000000'>{pending_crit}</div></div>", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# ---------- REVIEW SUSPICIOUS TRANSACTIONS (only CRITICAL & PENDING) ----------
st.markdown("<div class='block-card'><h3 style='color:#000000;'>Review Suspicious (critical) Transactions (action to be taken)</h3>", unsafe_allow_html=True)

# actionable df: CRITICAL and still PENDING
view_df = df_all[(df_all["severity"] == "CRITICAL") & (df_all["decision"] == "PENDING")].sort_values(by="risk_score", ascending=False).reset_index(drop=True)

st.markdown("<div class='table-fixed-head'>", unsafe_allow_html=True)
# header
st.markdown("<div class='table-header'><div>dataset</div><div>tx_id</div><div>risk_score</div><div>severity</div><div>timestamp</div><div>decision</div></div>", unsafe_allow_html=True)
# body wrapper (scroll)
st.markdown("<div class='table-body'>", unsafe_allow_html=True)

if view_df.empty:
    st.markdown("<div class='table-row'><div style='grid-column:1/-1'>No critical pending transactions to review.</div></div>", unsafe_allow_html=True)
else:
    # iterate rows: display using st.columns for buttons to work
    for idx, row in view_df.iterrows():
        tx_id = row.get("tx_id", "")
        dataset = row.get("dataset", "")
        risk = float(row.get("risk_score", 0.0))
        severity = row.get("severity", "")
        ts = row.get("timestamp", "")
        # display row layout with columns
        cols = st.columns([2,3,1,1,2,2])
        cols[0].markdown(f"`{dataset}`")
        cols[1].markdown(f"`{tx_id}`")
        cols[2].markdown(f"{risk:.4f}")
        cols[3].markdown(f"{severity}")
        # timestamp friendly
        try:
            ts_text = pd.to_datetime(ts).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            ts_text = str(ts)
        cols[4].markdown(f"<span class='small-muted'>{ts_text}</span>", unsafe_allow_html=True)

        # action buttons in cols[5], placed adjacent
        with cols[5]:
            # make keys unique using tx_id
            allow_key = f"allow__{tx_id}"
            block_key = f"block__{tx_id}"

            # Display both buttons side-by-side using columns inside
            a1, a2 = st.columns([1,1])
            allow_clicked = a1.button("ALLOW", key=allow_key)
            block_clicked = a2.button("BLOCK", key=block_key)

            if allow_clicked:
                # update master df_all
                df_all.loc[df_all["tx_id"] == tx_id, "decision"] = "ALLOWED"
                df_all.loc[df_all["tx_id"] == tx_id, "decision_timestamp"] = str(datetime.now())
                ok, err = save_alerts(df_all)
                # append blockchain entry
                append_blockchain({
                    "tx_id": tx_id,
                    "dataset": dataset,
                    "decision": "ALLOWED",
                    "risk_score": float(risk),
                    "timestamp": str(datetime.now())
                })
                if not ok:
                    st.error(f"Failed to save alerts.csv: {err}")
                else:
                    st.success(f"{tx_id} marked ALLOWED and logged.")
                st.rerun()

            if block_clicked:
                df_all.loc[df_all["tx_id"] == tx_id, "decision"] = "BLOCKED"
                df_all.loc[df_all["tx_id"] == tx_id, "decision_timestamp"] = str(datetime.now())
                ok, err = save_alerts(df_all)
                append_blockchain({
                    "tx_id": tx_id,
                    "dataset": dataset,
                    "decision": "BLOCKED",
                    "risk_score": float(risk),
                    "timestamp": str(datetime.now())
                })
                if not ok:
                    st.error(f"Failed to save alerts.csv: {err}")
                else:
                    st.error(f"{tx_id} marked BLOCKED and logged.")
                st.rerun()


st.markdown("</div></div>", unsafe_allow_html=True)  # close body and table

st.markdown("</div>", unsafe_allow_html=True)  # close card

st.markdown("<br>", unsafe_allow_html=True)

# ---------- Recent Blockchain Log ----------
st.markdown("<div class='block-card'><h3 style='color:#000000;'>Recent Blockchain Actions recorded and logged</h3>", unsafe_allow_html=True)
if os.path.exists(BLOCKCHAIN_PATH):
    try:
        with open(BLOCKCHAIN_PATH, "r") as f:
            chain = json.load(f)
    except Exception:
        chain = []
    logs = []
    # read last entries (reverse)
    for b in reversed(chain[-100:]):
        d = b.get("data", {}) if isinstance(b, dict) else {}
        if isinstance(d, dict) and ("tx_id" in d or "decision" in d):
            logs.append({
                "index": b.get("index", ""),
                "timestamp": b.get("timestamp", ""),
                "tx_id": d.get("tx_id", d.get("txn_id", "")),
                "decision": d.get("decision", d.get("action", "")),
                "dataset": d.get("dataset", "")
            })
        if len(logs) >= 15:
            break
    if logs:
        st.table(pd.DataFrame(logs))
    else:
        st.info("No blockchain actions recorded yet.")
else:
    st.info("Blockchain file not found yet.")

st.markdown("</div>", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ---------- Metrics Summary ----------
st.markdown("<div class='block-card'><h3 style='color:#000000;'>Model Performance Summary (latest)</h3>", unsafe_allow_html=True)
metrics_df = load_metrics()
if metrics_df.empty:
    st.info("metrics_summary.csv not found or empty. Run pipeline.")
else:
    display = metrics_df.copy()
    # convert decimals to percent if needed
    for col in ["accuracy","precision","recall","f1_score","roc_auc","auc"]:
        if col in display.columns:
            try:
                vals = display[col].astype(float)
                # heuristic: if max <=1 treat as fraction
                if vals.max() <= 1.01:
                    display[col] = (vals * 100).map("{:.2f}%".format)
                else:
                    display[col] = vals.map("{:.2f}%".format)
            except Exception:
                pass
    st.dataframe(display.reset_index(drop=True), height=220)

st.markdown("</div>", unsafe_allow_html=True)

# ---------- Footer note ----------
st.info("Workflow: Dashboard shows only CRITICAL + PENDING transactions. Click ALLOW or BLOCK per transaction. Once actioned, the transaction is removed from list and an entry is appended to the blockchain.")