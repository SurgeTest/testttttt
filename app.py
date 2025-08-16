
# StFx MBB Tagging App — Streamlit
# ---------------------------------------------------------------
# How to run locally:
#   1) pip install streamlit pandas plotly
#   2) streamlit run app.py
#
# Deploy on Streamlit Community Cloud / GitHub:
#   - Put this file in your repo as app.py
#   - In Streamlit Cloud, set the app entrypoint to "app.py"
#
# Notes:
#   - "Plays" are the custom tagging buttons you define.
#   - Each click opens a prompt for the result: 0, 1, 2, 3, or Foul.
#   - Data is kept in session memory while the app is open. Use the
#     CSV export buttons to save summaries and raw events.
# ---------------------------------------------------------------

import streamlit as st
import pandas as pd
from datetime import date
import plotly.express as px

st.set_page_config(page_title="StFx MBB Tagging App", layout="wide")

# -----------------------------
# Helper / State Initialization
# -----------------------------
def init_state():
    if "plays" not in st.session_state:
        st.session_state["plays"] = []  # list of play names (button labels)
    if "events" not in st.session_state:
        st.session_state["events"] = []  # list of dict rows (raw event log)
    if "opponent" not in st.session_state:
        st.session_state["opponent"] = ""
    if "game_date" not in st.session_state:
        st.session_state["game_date"] = date.today()
    if "active_play" not in st.session_state:
        st.session_state["active_play"] = None  # the play just clicked
    if "show_prompt" not in st.session_state:
        st.session_state["show_prompt"] = False  # controls modal visibility
    if "result_choice" not in st.session_state:
        st.session_state["result_choice"] = "0"

init_state()

# -------------
# App Title
# -------------
st.title("StFx MBB Tagging App")

# -----------------------------
# Sidebar: Game & Play Controls
# -----------------------------
with st.sidebar:
    st.header("Game Info")
    st.session_state["opponent"] = st.text_input("Opponent", value=st.session_state["opponent"], placeholder="e.g., Dalhousie")
    st.session_state["game_date"] = st.date_input("Date", value=st.session_state["game_date"])

    st.markdown("---")
    st.header("Manage Plays")
    new_play = st.text_input("Create a play button", placeholder="e.g., Horns Flare, Drag, ATO-1")
    col_add, col_clear_all = st.columns([2,1])
    with col_add:
        if st.button("➕ Add Play", use_container_width=True):
            name = (new_play or "").strip()
            if name and name not in st.session_state["plays"]:
                st.session_state["plays"].append(name)
                st.success(f'Added play: "{name}"')
            elif name in st.session_state["plays"]:
                st.warning("That play already exists.")
            else:
                st.warning("Please enter a name for the play.")
    with col_clear_all:
        if st.button("🗑️ Clear All Plays", use_container_width=True):
            st.session_state["plays"].clear()
            st.info("All plays removed.")

    if st.session_state["plays"]:
        st.markdown("#### Delete a specific play")
        play_to_delete = st.selectbox("Select play to delete", ["—"] + st.session_state["plays"], index=0)
        if st.button("Delete Selected Play"):
            if play_to_delete != "—":
                st.session_state["plays"] = [p for p in st.session_state["plays"] if p != play_to_delete]
                # Also remove its events
                st.session_state["events"] = [e for e in st.session_state["events"] if e["Play"] != play_to_delete]
                st.success(f'Deleted play and its events: "{play_to_delete}"')

    st.markdown("---")
    st.header("Data")
    if st.button("🧹 Clear ALL Event Data"):
        st.session_state["events"] = []
        st.info("All event data cleared.")

    # Export buttons inside sidebar as well
    if st.session_state["events"]:
        # Prepare dataframes for export
        raw_df = pd.DataFrame(st.session_state["events"])
        # Summary DF computed later, but we can re-compute here safely
        def summarize(df):
            if df.empty:
                return pd.DataFrame(columns=["Play","Attempts","Points","PPP","Frequency","Success Rate"])
            # For metrics we need counts and sums per play
            g = df.groupby("Play", dropna=False)
            attempts = g.size().rename("Attempts")
            points = g["Points"].sum().rename("Points")
            successes = g["Success"].sum().rename("Successes")  # True counts
            total_attempts = attempts.sum()
            ppp = (points / attempts).rename("PPP")
            freq = ((attempts / total_attempts) * 100).rename("Frequency")
            sr = ((successes / attempts) * 100).rename("Success Rate")
            out = pd.concat([attempts, points, ppp, freq, sr], axis=1).reset_index()
            # rounding
            out["PPP"] = out["PPP"].round(3)
            out["Frequency"] = out["Frequency"].round(1)
            out["Success Rate"] = out["Success Rate"].round(1)
            # reorder & ensure types
            out = out[["Play","Attempts","Points","PPP","Frequency","Success Rate"]]
            return out

        sum_df = summarize(raw_df)

        st.download_button(
            "⬇️ Export Summary CSV",
            data=sum_df.to_csv(index=False).encode("utf-8"),
            file_name=f"stfx_summary_{st.session_state['game_date']}_{st.session_state['opponent']}.csv",
            mime="text/csv"
        )
        st.download_button(
            "⬇️ Export Raw Events CSV",
            data=raw_df.to_csv(index=False).encode("utf-8"),
            file_name=f"stfx_raw_events_{st.session_state['game_date']}_{st.session_state['opponent']}.csv",
            mime="text/csv"
        )

# ----------------------------
# Main: Tagging & Visualization
# ----------------------------
st.subheader("Tag Plays")

# Render dynamic buttons for each play
if st.session_state["plays"]:
    cols = st.columns(3)
    for i, play in enumerate(st.session_state["plays"]):
        with cols[i % 3]:
            if st.button(play, key=f"btn_{play}", use_container_width=True):
                st.session_state["active_play"] = play
                st.session_state["result_choice"] = "0"
                st.session_state["show_prompt"] = True
else:
    st.info("Add some plays in the sidebar to start tagging.")

# Result Prompt (Modal) after clicking a play button
if st.session_state["show_prompt"] and st.session_state["active_play"]:
    with st.modal(f'Result for "{st.session_state["active_play"]}"'):
        st.write("Choose the outcome (points scored on the play):")
        st.session_state["result_choice"] = st.radio(
            "Result",
            options=["0","1","2","3","Foul"],
            index=["0","1","2","3","Foul"].index(st.session_state["result_choice"]),
            horizontal=True
        )

        c1, c2 = st.columns(2)
        with c1:
            if st.button("✅ Confirm"):
                # Map selection to numeric points; 'Foul' counts as 0 points by default
                sel = st.session_state["result_choice"]
                points = 0 if sel == "Foul" else int(sel)
                event = {
                    "Timestamp": pd.Timestamp.utcnow().tz_localize("UTC").isoformat(),
                    "Date": st.session_state["game_date"].isoformat(),
                    "Opponent": st.session_state["opponent"],
                    "Play": st.session_state["active_play"],
                    "Result": sel,
                    "Points": points,
                    "Success": points > 0,
                }
                st.session_state["events"].append(event)

                # Reset modal state
                st.session_state["active_play"] = None
                st.session_state["show_prompt"] = False
                st.rerun()
        with c2:
            if st.button("❌ Cancel"):
                st.session_state["active_play"] = None
                st.session_state["show_prompt"] = False
                st.rerun()

st.markdown("---")

# -----------------
# Data Aggregation
# -----------------
raw_events_df = pd.DataFrame(st.session_state["events"])

def make_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["Play","Attempts","Points","PPP","Frequency","Success Rate"])
    g = df.groupby("Play", dropna=False)
    attempts = g.size().rename("Attempts")
    points = g["Points"].sum().rename("Points")
    successes = g["Success"].sum().rename("Successes")
    total_attempts = attempts.sum()

    ppp = (points / attempts).rename("PPP")
    freq = ((attempts / total_attempts) * 100).rename("Frequency")
    sr = ((successes / attempts) * 100).rename("Success Rate")

    out = pd.concat([attempts, points, ppp, freq, sr], axis=1).reset_index()
    out["PPP"] = out["PPP"].round(3)
    out["Frequency"] = out["Frequency"].round(1)
    out["Success Rate"] = out["Success Rate"].round(1)
    out = out[["Play","Attempts","Points","PPP","Frequency","Success Rate"]]
    out = out.sort_values(by=["Attempts","Points"], ascending=[False, False]).reset_index(drop=True)
    return out

summary_df = make_summary(raw_events_df)

# -----------------
# Tables & Charts
# -----------------
st.subheader("Summary Table")
st.caption("Columns: Play · Attempts · Points · PPP · Frequency (%) · Success Rate (%)")
st.dataframe(summary_df, use_container_width=True)

# Chart: choose metric to visualize
st.subheader("Summary Chart")
metric = st.selectbox("Choose metric for chart", ["Attempts","Points","PPP","Frequency","Success Rate"], index=2)

if not summary_df.empty:
    fig = px.bar(summary_df, x="Play", y=metric, text=metric, title=f"{metric} by Play")
    fig.update_traces(texttemplate="%{text}", textposition="outside")
    fig.update_layout(xaxis_title="", yaxis_title=metric, uniformtext_minsize=8, uniformtext_mode="hide", bargap=0.3)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No data yet. Click a play button and confirm a result to start building your chart.")

# -----------------
# Raw Event Log
# -----------------
with st.expander("Raw Event Log"):
    st.dataframe(raw_events_df, use_container_width=True)

# ---------------
# Footer
# ---------------
st.markdown("""
    <div style="opacity:0.6; font-size: 0.9rem; margin-top: 1rem;">
    Tip: Use the sidebar to set Opponent and Date before tagging. Export summary/raw CSVs from the sidebar anytime.
    </div>
""", unsafe_allow_html=True)
