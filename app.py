"""World Cup 2022 shot dashboard.

Run it with:  streamlit run app.py
"""

import warnings

import pandas as pd
import plotly.express as px
import streamlit as st
from statsbombpy import sb

# statsbombpy warns every time you use the free data without an account.
warnings.filterwarnings("ignore", message=".*credentials were not supplied.*")

# Change these two numbers to switch tournament.
# World Cup 2022 = competition 43, season 106.
COMPETITION_ID = 43
SEASON_ID = 106

# Period 5 is the penalty shootout. Those kicks aren't normal shots, so we leave them out.
SHOOTOUT_PERIOD = 5


@st.cache_data
def load_matches(competition_id: int, season_id: int) -> pd.DataFrame:
    """Download the list of matches in a tournament (cached so it only downloads once)."""
    matches = sb.matches(competition_id=competition_id, season_id=season_id)
    matches["label"] = (
        matches["match_date"]
        + "  ·  "
        + matches["competition_stage"]
        + "  ·  "
        + matches["home_team"]
        + " "
        + matches["home_score"].astype(str)
        + "–"
        + matches["away_score"].astype(str)
        + " "
        + matches["away_team"]
    )
    return matches.sort_values("match_date", ascending=False)


@st.cache_data
def load_shots(match_id: int) -> pd.DataFrame:
    """Download every event in one match and keep only the shots."""
    events = sb.events(match_id=match_id)
    shots = events[(events["type"] == "Shot") & (events["period"] != SHOOTOUT_PERIOD)]
    shots = shots[["minute", "team", "player", "shot_outcome", "shot_statsbomb_xg"]]
    shots = shots.rename(
        columns={
            "minute": "Minute",
            "team": "Team",
            "player": "Player",
            "shot_outcome": "Outcome",
            "shot_statsbomb_xg": "xG",
        }
    )
    return shots.sort_values("Minute").reset_index(drop=True)


def summarise_by_team(shots: pd.DataFrame) -> pd.DataFrame:
    """Count shots, goals and total xG for each team."""
    return (
        shots.assign(Goal=shots["Outcome"] == "Goal")
        .groupby("Team")
        .agg(Shots=("Player", "count"), Goals=("Goal", "sum"), xG=("xG", "sum"))
        .round({"xG": 2})
        .reset_index()
    )


st.set_page_config(page_title="World Cup 2022 Shots", page_icon="⚽", layout="wide")
st.title("⚽ World Cup 2022: Shot Dashboard")
st.caption("Data: StatsBomb Open Data. Penalty shootouts are not counted.")

matches = load_matches(COMPETITION_ID, SEASON_ID)
chosen_label = st.selectbox("Choose a match", matches["label"])
match_id = int(matches.loc[matches["label"] == chosen_label, "match_id"].iloc[0])

shots = load_shots(match_id)
summary = summarise_by_team(shots)

left, right = st.columns(2)
with left:
    st.subheader("Team summary")
    st.dataframe(summary, hide_index=True, width="stretch")
with right:
    st.subheader("Shots vs expected goals (xG)")
    chart_data = summary.melt(id_vars="Team", value_vars=["Shots", "xG"], var_name="Stat")
    fig = px.bar(chart_data, x="Stat", y="value", color="Team", barmode="group")
    fig.update_layout(yaxis_title=None, xaxis_title=None, legend_title=None)
    st.plotly_chart(fig, width="stretch")

st.subheader("Every shot")
st.dataframe(shots.round({"xG": 3}), hide_index=True, width="stretch")
