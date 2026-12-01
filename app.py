import altair as alt
import pandas as pd
import streamlit as st

from model import (COMPOUNDS, DEFAULT_PARAMS, all_strategies, describe,
                   is_legal, lap_time, race_time)

TOTAL_LAPS = 50  # Las Vegas GP race distance
TYRE_COLOURS = {"SOFT": "#E10600", "MEDIUM": "#FFD12E", "HARD": "#F0F0EC"}

st.set_page_config(page_title="Pit Wall: Las Vegas 2026", page_icon="🏁",
                   layout="wide")

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem;}
    .tyre {display:inline-block; padding:2px 10px; margin-right:6px;
           border-radius:12px; font-weight:700; font-size:0.85rem; color:#111;}
    </style>
    """,
    unsafe_allow_html=True,
)


def tyre_badge(compound: str, laps: int | None = None) -> str:
    """Return an HTML badge coloured like the real F1 tyre."""
    text = compound.title() if laps is None else f"{compound.title()} · {laps} laps"
    return f'<span class="tyre" style="background:{TYRE_COLOURS[compound]}">{text}</span>'


def badges(strategy) -> str:
    return " ".join(tyre_badge(c, laps) for c, laps in strategy)


def format_time(seconds: float) -> str:
    minutes, secs = divmod(seconds, 60)
    hours, minutes = divmod(int(minutes), 60)
    return f"{hours}:{minutes:02d}:{secs:06.3f}"


# ---------- Sidebar: race and tyre settings ----------
st.sidebar.title("⚙️ Race engineer settings")
base = st.sidebar.slider("Base lap time (s)", 90.0, 100.0, 95.0, 0.1,
                         help="Lap time on brand-new hard tyres.")
pit_loss = st.sidebar.slider("Pit stop time loss (s)", 15.0, 35.0, 20.0, 0.5,
                             help="Time lost driving through the pit lane and stopping.")

params = {}
for compound in COMPOUNDS:
    default_offset, default_deg = DEFAULT_PARAMS[compound]
    with st.sidebar.expander(f"{compound.title()} tyre", expanded=False):
        offset = st.slider("Pace vs hard (s)", -2.0, 1.0, default_offset, 0.05,
                           key=f"{compound}_offset",
                           help="Negative = faster than the hard tyre when new.")
        deg = st.slider("Wear (s lost per lap)", 0.0, 0.30, default_deg, 0.005,
                        key=f"{compound}_deg")
    params[compound] = (offset, deg)


@st.cache_data
def score_all(params_items: tuple, pit_loss: float, base: float):
    """Return every legal strategy with its race time, fastest first."""
    p = dict(params_items)
    scored = [(s, race_time(s, p, pit_loss, base)) for s in all_strategies(TOTAL_LAPS)]
    scored.sort(key=lambda pair: pair[1])
    return scored


def unique_top(scored, n: int):
    """Top n strategies, skipping mirror images that use the same stints in a
    different order (they take identical time in this model)."""
    seen, result = set(), []
    for strategy, t in scored:
        key = tuple(sorted(strategy))
        if key not in seen:
            seen.add(key)
            result.append((strategy, t))
        if len(result) == n:
            break
    return result


def stint_rows(strategy, label: str) -> list[dict]:
    rows, start = [], 0
    for compound, laps in strategy:
        rows.append({"Strategy": label, "Tyre": compound, "Start": start,
                     "End": start + laps, "Laps": laps})
        start += laps
    return rows


def lap_rows(strategy, label: str) -> list[dict]:
    rows, lap = [], 1
    for stint_number, (compound, laps) in enumerate(strategy, start=1):
        offset, deg = params[compound]
        for age in range(1, laps + 1):
            rows.append({"Lap": lap, "Lap time (s)": lap_time(base, offset, deg, age),
                         "Tyre": compound, "Stint": f"{label} {stint_number}",
                         "Strategy": label})
            lap += 1
    return rows


tyre_scale = alt.Scale(domain=COMPOUNDS, range=[TYRE_COLOURS[c] for c in COMPOUNDS])

scored = score_all(tuple(sorted(params.items())), pit_loss, base)
top = unique_top(scored, 5)
best_strategy, best_time = top[0]
best_by_stops = {}
for strategy, t in scored:
    best_by_stops.setdefault(len(strategy) - 1, (strategy, t))

# ---------- Header ----------
st.title("🏁 Pit Wall: Las Vegas Grand Prix 2026")
st.caption(f"{TOTAL_LAPS} laps · {len(scored):,} legal strategies simulated every time "
           "you move a slider")

tab_optimal, tab_strategist, tab_about = st.tabs(
    ["🏆 Optimal strategy", "🎧 Be the strategist", "📘 About the model"])

# ---------- Tab 1: optimal strategy ----------
with tab_optimal:
    col1, col2, col3 = st.columns(3)
    col1.metric("Fastest strategy", f"{len(best_strategy) - 1}-stop")
    col2.metric("Predicted race time", format_time(best_time))
    one_stop_t = best_by_stops[1][1]
    two_stop_t = best_by_stops[2][1]
    if one_stop_t <= two_stop_t:
        col3.metric("1-stop advantage over 2-stop", f"{two_stop_t - one_stop_t:.1f} s")
    else:
        col3.metric("2-stop advantage over 1-stop", f"{one_stop_t - two_stop_t:.1f} s")

    st.markdown(f"**Optimal plan:** {badges(best_strategy)}", unsafe_allow_html=True)

    st.subheader("Top 5 strategies")
    labels = [f"P{i}  ·  +{t - best_time:.2f} s" for i, (_, t) in enumerate(top, start=1)]
    rows = []
    for label, (strategy, _) in zip(labels, top):
        rows += stint_rows(strategy, label)
    stint_chart = (
        alt.Chart(pd.DataFrame(rows))
        .mark_bar(stroke="#111", strokeWidth=2, cornerRadius=3)
        .encode(
            x=alt.X("Start:Q", title="Lap", scale=alt.Scale(domain=[0, TOTAL_LAPS])),
            x2="End:Q",
            y=alt.Y("Strategy:N", sort=labels, title=None),
            color=alt.Color("Tyre:N", scale=tyre_scale, legend=alt.Legend(title="Tyre")),
            tooltip=["Strategy", "Tyre", "Laps"],
        )
        .properties(height=260)
    )
    st.altair_chart(stint_chart)

    st.subheader("Lap times on the optimal strategy")
    lap_chart = (
        alt.Chart(pd.DataFrame(lap_rows(best_strategy, "Optimal")))
        .mark_line(strokeWidth=3)
        .encode(
            x=alt.X("Lap:Q", scale=alt.Scale(domain=[1, TOTAL_LAPS])),
            y=alt.Y("Lap time (s):Q", scale=alt.Scale(zero=False)),
            color=alt.Color("Tyre:N", scale=tyre_scale, legend=None),
            detail="Stint:N",
            tooltip=["Lap", "Tyre", alt.Tooltip("Lap time (s):Q", format=".3f")],
        )
        .properties(height=300)
    )
    st.altair_chart(lap_chart)
    st.caption("Lap times rise as tyres wear, then drop after each pit stop "
               "onto fresh tyres.")

# ---------- Tab 2: be the strategist ----------
with tab_strategist:
    st.markdown("You're on the pit wall. Choose a plan and see how it compares "
                "with the optimal strategy.")
    stops = st.radio("Number of pit stops", [1, 2], horizontal=True)

    if stops == 1:
        c1, c2 = st.columns(2)
        first = c1.selectbox("Start on", COMPOUNDS, index=1)
        second = c2.selectbox("Switch to", COMPOUNDS, index=2)
        pit_lap = st.slider("Pit on lap", 1, TOTAL_LAPS - 1, 20)
        mine = [(first, pit_lap), (second, TOTAL_LAPS - pit_lap)]
    else:
        c1, c2, c3 = st.columns(3)
        first = c1.selectbox("Stint 1", COMPOUNDS, index=1)
        second = c2.selectbox("Stint 2", COMPOUNDS, index=2)
        third = c3.selectbox("Stint 3", COMPOUNDS, index=0)
        pit1, pit2 = st.slider("Pit on laps", 1, TOTAL_LAPS - 1, (16, 34))
        mine = [(first, pit1), (second, pit2 - pit1), (third, TOTAL_LAPS - pit2)]

    if not is_legal(mine, TOTAL_LAPS):
        st.error("Not a legal strategy: use at least two different compounds, "
                 "and keep every stint at least 5 laps long.")
    else:
        my_time = race_time(mine, params, pit_loss, base)
        gap = my_time - best_time
        m1, m2 = st.columns(2)
        m1.metric("Your race time", format_time(my_time),
                  delta=f"{gap:+.2f} s vs optimal", delta_color="inverse")
        m2.metric("Optimal race time", format_time(best_time))

        st.markdown(f"**Your plan:** {badges(mine)}", unsafe_allow_html=True)
        st.markdown(f"**Optimal plan:** {badges(best_strategy)}", unsafe_allow_html=True)

        if gap < 0.01:
            st.success("Perfect call! Your strategy matches the optimal one.")
        elif gap < 2:
            st.info(f"Close! You'd lose only {gap:.2f} s to the optimal strategy.")
        else:
            st.warning(f"That plan costs {gap:.2f} s. In a close race, that's "
                       "positions lost.")

        compare = pd.DataFrame(lap_rows(mine, "Your strategy")
                               + lap_rows(best_strategy, "Optimal"))
        compare_chart = (
            alt.Chart(compare)
            .mark_line(strokeWidth=3)
            .encode(
                x=alt.X("Lap:Q", scale=alt.Scale(domain=[1, TOTAL_LAPS])),
                y=alt.Y("Lap time (s):Q", scale=alt.Scale(zero=False)),
                color=alt.Color("Strategy:N",
                                scale=alt.Scale(domain=["Your strategy", "Optimal"],
                                                range=["#E10600", "#8A8A8A"])),
                detail="Stint:N",
                tooltip=["Strategy", "Lap", "Tyre",
                         alt.Tooltip("Lap time (s):Q", format=".3f")],
            )
            .properties(height=320)
        )
        st.altair_chart(compare_chart)

# ---------- Tab 3: about ----------
with tab_about:
    st.subheader("How it works")
    st.markdown(
        """
        - **Lap time** = base lap time + tyre pace offset + (wear rate × tyre age)
        - **Race time** = sum of all lap times + (pit stop loss × number of stops)
        - Every legal 1-stop and 2-stop strategy is simulated and ranked.
        - **Rules:** at least two different compounds; every stint at least 5 laps.
        """
    )
    st.subheader("Assumptions and limitations")
    st.markdown(
        """
        - Tyre values are estimates, adjustable in the sidebar.
        - Fuel burn is not modelled, so stint order does not affect race time.
        - Traffic, overtaking difficulty and safety cars are not included.
        """
    )
    st.subheader("Roadmap")
    st.markdown(
        """
        - Fit tyre wear from real 2026 Las Vegas lap data (FastF1), separating
          fuel burn from tyre wear
        - Safety car scenarios
        - Race recap comparing real team strategies with the optimal one
        """
    )