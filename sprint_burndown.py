import argparse
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import sys
import os

# --- Helper Functions (No Change) ---

def sanitize_filename(name: str) -> str:
    """Return a filesystem-safe filename based on sprint name."""
    return "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in name).strip().replace(' ', '_')


def load_data(csv_path: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        raise

    if 'SPRINT' not in df.columns:
        raise ValueError("CSV must have a 'SPRINT' column as the first column with sprint names and 'Ideal Burndown'.")

    df = df.set_index('SPRINT')
    return df


# --- Plotting Functions (Changes Applied Here) ---

def plot_burndowns(df: pd.DataFrame, out_dir: str = '.') -> list:
    """Generate and save one burndown PNG per sprint. Returns list of file paths."""
    if 'Ideal Burndown' not in df.index:
        raise ValueError("'Ideal Burndown' row not found in the data. Cannot generate charts.")

    ideal_burndown = df.loc['Ideal Burndown']
    sprints_to_plot = [index for index in df.index if index != 'Ideal Burndown']

    days_columns = df.columns
    days = np.arange(len(days_columns))
    
    # 1. Plotting data arrays must still be extended to enable the final step
    days_extended = np.append(days, days[-1] + 1)
    
    saved_files = []

    for sprint_name in sprints_to_plot:
        plt.figure(figsize=(10, 6))
        actual_burndown = df.loc[sprint_name]

        # Extend actual and ideal lines by one point (the final value)
        actual_extended = np.append(actual_burndown, actual_burndown.iloc[-1])
        ideal_extended = np.append(ideal_burndown, 0)
        
        # Plot using extended arrays
        plt.plot(days_extended, actual_extended, marker='o', linestyle='-', color='red',
                 label='Actual Burndown (Remaining Effort)', drawstyle='steps-post')

        plt.plot(days_extended, ideal_extended, marker='^', linestyle='--', color='lime', label='Ideal Burndown Line')

        plt.title(f'Burndown Chart: {sprint_name}', fontsize=16)
        plt.xlabel('Sprint Day', fontsize=12)
        plt.ylabel('Remaining Effort (Story Points/Tasks)', fontsize=12)

        # 2. Set ticks using ONLY the original days and labels
        plt.xticks(days, days_columns, rotation=45, ha='right') 
        plt.grid(True, linestyle=':', alpha=0.5)
        plt.legend()

        ax = plt.gca()
        # 3. Manually set X-limit to include the extra step space
        ax.set_xlim(days_extended[0], days_extended[-1])
        # This keeps the ticks aligned to the days but extends the plotting area to the right.
        
        max_effort = max(actual_burndown.max(), ideal_burndown.max())
        plt.ylim(0, max_effort * 1.05)
        plt.margins(x=0) # Keeps the "Start" point aligned with the Y-axis

        plt.tight_layout()

        filename = sanitize_filename(sprint_name) + '_Burndown_Chart_StepNew.png'
        out_path = os.path.join(out_dir, filename)
        plt.savefig(out_path)
        plt.close()
        saved_files.append(out_path)

    return saved_files


def plot_combined_burndown(df: pd.DataFrame, out_dir: str = '.', filename: str = 'All_Sprints_Burndown.png') -> str:
    """Plot all sprints on a single chart together with the ideal burndown. Returns saved file path."""
    if 'Ideal Burndown' not in df.index:
        raise ValueError("'Ideal Burndown' row not found in the data. Cannot generate combined chart.")

    ideal_burndown = df.loc['Ideal Burndown']
    sprints_to_plot = [index for index in df.index if index != 'Ideal Burndown']

    days_columns = df.columns
    days = np.arange(len(days_columns))

    # 1. Plotting data arrays must still be extended
    days_extended = np.append(days, days[-1] + 1)
    
    plt.figure(figsize=(12, 7))

    cmap = plt.get_cmap('tab10')
    for i, sprint_name in enumerate(sprints_to_plot):
        actual_burndown = df.loc[sprint_name]
        
        # Extend the Actual Burndown line by one point
        actual_extended = np.append(actual_burndown, actual_burndown.iloc[-1])
        
        color = cmap(i % 10)
        # Plot using extended arrays
        plt.plot(days_extended, actual_extended, marker='o', linestyle='-', color=color,
                 label=f'{sprint_name} (Actual)', drawstyle='steps-post')

    # Extend the Ideal Burndown line by one point
    ideal_extended = np.append(ideal_burndown, 0)
    
    # Plot ideal burndown on top using extended arrays
    plt.plot(days_extended, ideal_extended, marker='^', linestyle='--', color='white', linewidth=2, label='Ideal Burndown')

    plt.title('Combined Sprint Burndown (All Sprints)', fontsize=16)
    plt.xlabel('Sprint Day', fontsize=12)
    plt.ylabel('Remaining Effort (Story Points/Tasks)', fontsize=12)
    
    # 2. Set ticks using ONLY the original days and labels
    plt.xticks(days, days_columns, rotation=45, ha='right') 
    plt.grid(True, linestyle=':', alpha=0.5)
    plt.legend()

    max_effort = max(df.drop('Ideal Burndown').max().max(), ideal_burndown.max())
    plt.ylim(0, max_effort * 1.05)

    ax = plt.gca()
    # 3. Manually set X-limit to include the extra step space
    ax.set_xlim(days_extended[0], days_extended[-1])
    plt.margins(x=0)

    plt.tight_layout()

    base, ext = os.path.splitext(filename)
    if ext == '':
        ext = '.png'
    out_filename = sanitize_filename(base) + '_Step_Dark' + ext
    out_path = os.path.join(out_dir, out_filename)
    plt.savefig(out_path)
    plt.close()
    return out_path


# --- Main Function (No Change) ---

def main(argv=None):
    plt.style.use('dark_background')

    parser = argparse.ArgumentParser(description='Generate sprint-wise burndown charts from a CSV file.')
    parser.add_argument('--csv', '-c', default='sprint_burndown_data.csv', help='Path to CSV file (default: sprint_burndown_data.csv)')
    parser.add_argument('--outdir', '-o', default='.', help='Directory to save generated charts')
    parser.add_argument('--combined', action='store_true', help='Generate a single combined chart with all sprints')

    args = parser.parse_args(argv)

    try:
        df = load_data(args.csv)
    except FileNotFoundError:
        print(f"Error: The file '{args.csv}' was not found. Please provide a valid path with --csv.")
        sys.exit(2)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(2)

    try:
        os.makedirs(args.outdir, exist_ok=True)
        if args.combined:
            combined_path = plot_combined_burndown(df, out_dir=args.outdir)
            print('Script execution complete. Generated combined chart:')
            print(f' - {combined_path}')
        else:
            saved = plot_burndowns(df, out_dir=args.outdir)
            print('Script execution complete. Generated files:')
            for p in saved:
                print(f' - {p}')
    except Exception as e:
        print(f"Failed to generate charts: {e}")
        sys.exit(3)


if __name__ == '__main__':
    main()