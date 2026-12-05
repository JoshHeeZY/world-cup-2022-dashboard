"""World Cup 2022 shot dashboard.

Run it with:  streamlit run app.py
"""

import warnings

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import streamlit as st
from mplsoccer import Pitch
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
    shots = shots[["minute", "team", "player", "shot_outcome", "shot_statsbomb_xg", "location"]]
    shots = shots.rename(
        columns={
            "minute": "Minute",
            "team": "Team",
            "player": "Player",
            "shot_outcome": "Outcome",
            "shot_statsbomb_xg": "xG",
            "location": "Location",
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


def draw_shot_map(shots: pd.DataFrame, home_team: str):
    """Draw every shot on a pitch. Home team shoots right, away team shoots left.

    Bigger dot = higher xG. Goals are stars.
    """
    pitch = Pitch(pitch_type="statsbomb", pitch_color="#1f5f3a", line_color="white")
    fig, ax = pitch.draw(figsize=(10, 6.5))

    for team, colour in zip(shots["Team"].unique(), ["#4fc3f7", "#ffb74d"]):
        team_shots = shots[shots["Team"] == team]
        # StatsBomb records every shot as if attacking left to right (pitch is 120 x 80).
        # Flip the away team so the two sides face each other.
        x = team_shots["Location"].str[0]
        y = team_shots["Location"].str[1]
        if team != home_team:
            x, y = 120 - x, 80 - y

        is_goal = team_shots["Outcome"] == "Goal"
        sizes = team_shots["xG"] * 900 + 40
        pitch.scatter(x[~is_goal], y[~is_goal], s=sizes[~is_goal], color=colour,
                      edgecolors="white", alpha=0.7, ax=ax, label=team)
        pitch.scatter(x[is_goal], y[is_goal], s=sizes[is_goal], color=colour,
                      edgecolors="white", marker="*", ax=ax)

    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.08), ncol=2, frameon=False)
    return fig


st.set_page_config(page_title="World Cup 2022 Shots", page_icon="⚽", layout="wide")
st.title("⚽ World Cup 2022: Shot Dashboard")
st.caption("Data: StatsBomb Open Data. Penalty shootouts are not counted.")

matches = load_matches(COMPETITION_ID, SEASON_ID)
chosen_label = st.selectbox("Choose a match", matches["label"])
match = matches[matches["label"] == chosen_label].iloc[0]
match_id = int(match["match_id"])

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

st.subheader("Shot map")
st.caption("Bigger dot = better chance (higher xG). ★ = goal.")
shot_map = draw_shot_map(shots, match["home_team"])
st.pyplot(shot_map)
plt.close(shot_map)  # free the memory once it's shown

st.subheader("Every shot")
st.dataframe(shots.drop(columns="Location").round({"xG": 3}), hide_index=True, width="stretch")
