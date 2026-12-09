from datetime import datetime
import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st


class FitnessTracker:
  COLUMNS = ["date", "activity type", "duration", "calories burned"]

  def __init__(self, filename="exam/fitness_tracker.csv"):
    self.filename = filename
    self.data = self._load_or_init_df()

  def _load_or_init_df(self):
    folder = os.path.dirname(self.filename)
    if folder:
      os.makedirs(folder, exist_ok=True)
    if os.path.exists(self.filename):
      df = pd.read_csv(self.filename)
      if list(df.columns) == self.COLUMNS:
        return df
    df = pd.DataFrame(columns=self.COLUMNS)
    df.to_csv(self.filename, index=False)
    return df

  def log_activity(self, activity_type, duration, calories):
    if duration < 0 or calories < 0:
      if duration < 0:
        st.error("Duration cannot be negative")
      if calories < 0:
        st.error("Calories burned cannot be negative")
      return False

    current = datetime.now().strftime("%Y-%m-%d")
    new_row = {
        "date": current,
        "activity type": activity_type,
        "duration": float(duration),
        "calories burned": float(calories),
    }

    self.data = self._load_or_init_df()
    self.data = pd.concat([self.data, pd.DataFrame([new_row])], ignore_index=True)
    self.data.to_csv(self.filename, index=False)
    return True

  def load_data(self):
    self.data = self._load_or_init_df()
    return self.data

  def filter_activities(self, condition):
    df = self.load_data()
    if df.empty:
      return df
    if isinstance(condition, str):
      if condition == "All":
        return df
      return df[df["activity type"] == condition]
    if isinstance(condition, tuple) and len(condition) == 2:
      start, end = condition
      return df[(df["date"] >= str(start)) & (df["date"] <= str(end))]
    return df

  def get_charts(self):
    df = self.load_data()
    if df.empty:
      return []

    df_plot = df.copy()
    df_plot["duration"] = pd.to_numeric(df_plot["duration"], errors="coerce")
    df_plot["calories burned"] = pd.to_numeric(
        df_plot["calories burned"], errors="coerce"
    )
    df_plot = df_plot.dropna(subset=["duration", "calories burned"])
    if df_plot.empty:
      return []

    figs = []

    # 1. Bar chart: Time spent per activity
    fig1, ax1 = plt.subplots(figsize=(6, 4))
    df_plot.groupby("activity type")["duration"].sum().plot(kind="bar", ax=ax1)
    ax1.set_title("Time Spent on Activities")
    ax1.set_ylabel("Time (in minutes)")
    plt.tight_layout()
    figs.append(fig1)

    # 2. Bar chart: Calories burned per date
    fig2, ax2 = plt.subplots(figsize=(6, 4))
    daily_cal = df_plot.groupby("date")["calories burned"].sum()
    ax2.bar(daily_cal.index.astype(str), daily_cal.values)
    ax2.set_title("Calories Burned Over Time")
    ax2.set_xlabel("Date")
    ax2.set_ylabel("Calories Burned (in kcal)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    figs.append(fig2)

    # 3. Pie chart: Activity distribution
    fig3, ax3 = plt.subplots(figsize=(6, 4))
    df_plot.groupby("activity type")["duration"].sum().plot(
        kind="pie", autopct="%1.1f%%", ax=ax3
    )
    ax3.set_title("Activity Distribution")
    ax3.set_ylabel("")
    plt.tight_layout()
    figs.append(fig3)

    # 4. Heatmap: Correlation (only when at least 2 numeric columns have data)
    fig4, ax4 = plt.subplots(figsize=(5, 4))
    sns.heatmap(
        df_plot[["duration", "calories burned"]].corr(),
        annot=True,
        cmap="coolwarm",
        ax=ax4,
    )
    ax4.set_title("Heatmap Correlation")
    plt.tight_layout()
    figs.append(fig4)

    return figs


st.set_page_config(page_title="Fitness Tracker", layout="wide")
st.title("Fitness Tracker")

tracker = FitnessTracker()
df = tracker.load_data()

# Sidebar: Log a new activity
st.sidebar.header("Log Activity")
with st.sidebar.form("log_form", clear_on_submit=True):
  activity_type = st.text_input("Activity Type", placeholder="e.g., Running")
  duration = st.number_input("Duration (minutes)", min_value=0.0, step=5.0)
  calories = st.number_input("Calories Burned (kcal)", min_value=0.0, step=10.0)
  submitted = st.form_submit_button("Add Activity")

  if submitted:
    if not activity_type.strip():
      st.sidebar.warning("Please enter an activity type.")
    elif tracker.log_activity(activity_type.strip(), duration, calories):
      st.sidebar.success("Activity logged successfully!")
      st.rerun()

# Refresh data after any form submission
df = tracker.load_data()

# Top metrics
col1, col2, col3 = st.columns(3)
total_calories = (
    pd.to_numeric(df["calories burned"], errors="coerce").sum()
    if not df.empty
    else 0
)
avg_duration = (
    pd.to_numeric(df["duration"], errors="coerce").mean()
    if not df.empty
    else 0
)
total_sessions = len(df)

col1.metric("Total Calories Burned", f"{total_calories:.0f} kcal")
col2.metric("Average Duration", f"{avg_duration:.1f} min" if not df.empty else "0.0 min")
col3.metric("Logged Activities", total_sessions)

st.divider()

# Filter & Report
st.subheader("Activity Report")
activities = ["All"] + sorted(
    df["activity type"].dropna().astype(str).unique().tolist()
)
selected_activity = st.selectbox("Filter by Activity Type", activities)
filtered_df = tracker.filter_activities(selected_activity)
st.dataframe(filtered_df, use_container_width=True)

st.divider()

# Charts
st.subheader("Visualizations")
charts = tracker.get_charts()
if not charts:
  st.info("Log at least one activity from the sidebar to see charts.")
else:
  c1, c2 = st.columns(2)
  with c1:
    st.pyplot(charts[0])
    plt.close(charts[0])
    if len(charts) > 2:
      st.pyplot(charts[2])
      plt.close(charts[2])
  with c2:
    if len(charts) > 1:
      st.pyplot(charts[1])
      plt.close(charts[1])
    if len(charts) > 3:
      st.pyplot(charts[3])
      plt.close(charts[3])
