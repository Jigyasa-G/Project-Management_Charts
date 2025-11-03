import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import matplotlib.pyplot as plt
import os

# --- Configuration & Data Loading (Simplified) ---

# Set the fixed path for the sprint burndown data
CSV_BURNDOWN_PATH = "/Users/jigyasagupta/Downloads/Jira Dashboard/sprint_burndown_data.csv"

@st.cache_data
def load_csv_data(csv_path):
    """Loads CSV data and sets 'SPRINT' column as index."""
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        st.error(f"FATAL ERROR: Burndown data file not found at: `{csv_path}`")
        return None
    
    if 'SPRINT' not in df.columns:
        st.error("CSV must have a 'SPRINT' column.")
        return None
    
    return df.set_index('SPRINT')


def calculate_burnup_metrics(data_series: pd.Series, ideal_series: pd.Series, total_scope: float) -> pd.DataFrame:
    """Calculates EV and PV from the Burndown data for a single sprint."""
    
    # 1. Earned Value (EV) / Actual Completion: Total Scope - Remaining Effort
    ev_series = total_scope - data_series.values
    
    # 2. Planned Value (PV) / Planned Completion: Total Scope - Ideal Remaining
    pv_series = total_scope - ideal_series.values
    
    # 3. Time Series (Index)
    dates = data_series.index
    
    return pd.DataFrame({
        'EV': ev_series,
        'PV': pv_series,
        'Remaining': data_series.values,
        'Ideal_Burndown': ideal_series.values
    }, index=dates)


# --- Plotting Functions ---

def plot_burnup(df_metrics: pd.DataFrame, total_scope: float, title_suffix: str):
    """Plots the PV vs EV chart using Plotly."""
    fig = go.Figure()

    # Planned Value (PV)
    fig.add_trace(go.Scatter(x=df_metrics.index, y=df_metrics["PV"], mode="lines+markers", name="PV (Planned Value)", line=dict(color='lime', width=2)))
    
    # Earned Value (EV) / Actual Completion
    fig.add_trace(go.Scatter(x=df_metrics.index, y=df_metrics["EV"], mode="lines+markers", name="EV (Earned Value / Actual)", line=dict(color='red', width=3)))
    
    # Total Scope
    fig.add_trace(go.Scatter(x=df_metrics.index, y=[total_scope] * len(df_metrics), mode="lines", name="Total Scope", line=dict(dash="dash", color='white')))

    fig.update_layout(
        title=f"EMV Chart: PV vs EV ({title_suffix})", 
        xaxis_title="Sprint Day", 
        yaxis_title="Story Points", 
        template="plotly_dark"
    )
    return fig


def plot_burndown(df_metrics: pd.DataFrame, title_suffix: str):
    """Plots the Stepwise Burndown chart using Plotly for a single sprint."""
    fig = go.Figure()

    # Ideal Burndown Line
    fig.add_trace(go.Scatter(
        x=df_metrics.index,
        y=df_metrics["Ideal_Burndown"],
        mode="lines",
        name="Ideal Burndown Line",
        line=dict(dash="dash", color='lime', width=2)
    ))

    # Stepwise Actual Remaining Scope
    fig.add_trace(go.Scatter(
        x=df_metrics.index,
        y=df_metrics["Remaining"],
        mode="lines+markers",
        name="Actual Remaining Scope",
        line=dict(shape='hv', color='red', width=3),
        marker=dict(size=8)
    ))
    
    fig.update_layout(
        title=f"Burndown Chart: Remaining Scope ({title_suffix})", 
        xaxis_title="Sprint Day", 
        yaxis_title="Story Points", 
        template="plotly_dark"
    )
    return fig


def plot_combined_burndown(df_csv: pd.DataFrame):
    """Generates the combined step-wise burndown chart using Matplotlib/Numpy from CSV data."""
    
    plt.style.use('dark_background')
    plt.figure(figsize=(12, 7))

    ideal_burndown = df_csv.loc['Ideal Burndown']
    sprints_to_plot = [idx for idx in df_csv.index if idx != 'Ideal Burndown']

    days_columns = df_csv.columns
    days = np.arange(len(days_columns))
    days_extended = np.append(days, days[-1] + 1)
    ideal_extended = np.append(ideal_burndown, 0)
    
    cmap = plt.get_cmap('tab10')
    max_effort = 0

    # Plotting Actual Burndown Lines
    for i, sprint_name in enumerate(sprints_to_plot):
        actual_burndown = df_csv.loc[sprint_name]
        actual_extended = np.append(actual_burndown, actual_burndown.iloc[-1])
        
        color = cmap(i % 10)
        
        plt.plot(days_extended, actual_extended, marker='o', linestyle='-', color=color,
                 label=f'{sprint_name} (Actual)', drawstyle='steps-post')
        
        max_effort = max(max_effort, actual_burndown.max())

    # Plotting Ideal Burndown on top
    plt.plot(days_extended, ideal_extended, marker='^', linestyle='--', color='white', linewidth=2, label='Ideal Burndown')

    # Final Layout
    plt.title('Combined Stepwise Burndown (All Sprints)', fontsize=16)
    plt.xlabel('Sprint Day', fontsize=12)
    plt.ylabel('Remaining Effort (Story Points/Tasks)', fontsize=12)

    plt.xticks(days, days_columns, rotation=45, ha='right')
    plt.grid(True, linestyle=':', alpha=0.5)
    plt.legend()

    plt.ylim(0, max_effort * 1.05)
    ax = plt.gca()
    ax.set_xlim(days_extended[0], days_extended[-1])
    plt.margins(x=0)

    plt.tight_layout()

    # Use st.pyplot to display the chart in Streamlit
    st.pyplot(plt.gcf())
    plt.close()


# --- Main Application Logic ---

def main():
    st.set_page_config(layout="wide")
    st.title("Jira Sprint Dashboard — Dynamic Burndown and EVM Charts")

    # --- Data Loading and Selection ---
    df_full = load_csv_data(CSV_BURNDOWN_PATH)
    if df_full is None:
        return

    # Determine available sprint options for the selector
    sprint_options = ["All Sprints"] + [idx for idx in df_full.index if idx != 'Ideal Burndown']
    
    st.sidebar.header("Burndown Chart Selector")
    # Store selected sprint in session state for persistence
    selected_sprint = st.sidebar.selectbox("Select View:", options=sprint_options)
    
    
    st.markdown("---")
    st.subheader(f"Dashboard View: {selected_sprint}")

    # --- Chart Generation ---
    if selected_sprint == "All Sprints":
        # 1. Combined Burndown Chart (uses Matplotlib)
        plot_combined_burndown(df_full)
        
    else:
        # 1. Single Sprint Logic (Dynamic Update for both charts)
        
        # Get data for selected sprint
        actual_series = df_full.loc[selected_sprint]
        ideal_series = df_full.loc['Ideal Burndown']
        total_scope = actual_series.iloc[0]

        # Calculate actual finished points
        final_remaining = actual_series.iloc[-1]
        finished_points = total_scope - final_remaining

        # Display the calculated metrics
        st.markdown(f"**Total Scope for {selected_sprint}:** {total_scope} points")
        st.markdown(f"**Actual Story Points Finished:** **{finished_points}** points (Remaining on Day 14: {final_remaining})")
        st.markdown("") # Add a spacer

        # Calculate metrics (PV/EV)
        df_metrics = calculate_burnup_metrics(actual_series, ideal_series, total_scope)

        # st.markdown(f"**Total Scope for {selected_sprint}:** {total_scope} points")
        
        col1, col2 = st.columns(2)
        
        # 2. PV/EV Burnup Chart (uses Plotly)
        with col1:
            st.plotly_chart(plot_burnup(df_metrics, total_scope, selected_sprint), use_container_width=True)
        
        # 3. Single Burndown Chart (uses Plotly for consistency/interactivity with Burnup)
        # Note: We use Plotly here instead of Matplotlib for the single view.
        with col2:
            st.plotly_chart(plot_burndown(df_metrics, selected_sprint), use_container_width=True)

if __name__ == "__main__":
    main()