# 🏁 Pit Wall: F1 Pit Strategy Simulator (Las Vegas GP 2026)

Finds the fastest pit stop strategy for the 2026 Las Vegas Grand Prix and lets you play race strategist.

## Features
- Simulates every legal 1-stop and 2-stop strategy and ranks the fastest
- Adjustable tyre pace, tyre wear and pit stop loss
- "Be the strategist" mode: build your own plan and compare it with the optimal one

## How it works
Lap time = base pace + tyre offset + (wear rate × tyre age).
Race time = sum of lap times + pit stop losses.

## Run it
pip install -r requirements.txt
streamlit run app.py

## Built with
Python, pandas, Streamlit, Altair, FastF1