"""
Generate a waterfall chart from owner_earnings_output.csv.
Saves the plot as owner_earnings_waterfall.png in the output directory.
"""

import pandas as pd
import matplotlib.pyplot as plt
import os

def plot_owner_earnings_waterfall(csv_path, output_path=None, periods_to_show=20):
    # Add a horizontal line at y=0
    """
    Generate a per-quarter waterfall chart showing how Net Income, Depreciation & Amortization,
    Capital Expenditures, and Buffett NWC Change combine to yield Owner Earnings for each period.
    Args:
        csv_path (str): Path to the owner_earnings_output.csv file.
        output_path (str, optional): Path to save the PNG file. If None, saves in the same directory as csv_path.
        periods_to_show (int): Number of most recent periods to show (default: 8).
    """
    df = pd.read_csv(csv_path, index_col=0)
    # Infer ticker from filename (e.g., LNC_owner_earnings_output.csv -> LNC)
    base = os.path.basename(csv_path)
    ticker = base.split('_')[0].upper() if '_' in base else 'TICKER'
    # Only keep the most recent periods_to_show periods, and reverse for left-to-right recency
    df = df.iloc[:periods_to_show][::-1]
    periods = df.index.astype(str)
    n_periods = len(periods)
    bar_width = 0.2
    fig, ax = plt.subplots(figsize=(max(10, n_periods*1), 8))
    colors = ['#2196F3', '#4CAF50', '#FFC107', '#F44336', '#9C27B0']
    legend_labels = ['Net Income', 'Depreciation & Amortization', 'Capital Expenditures', 'Buffett NWC Change', 'Owner Earnings']
    x_centers = []
    group_spacing = 1.7  # Increase for more space between periods
    for i, period in enumerate(periods):
        group_center = i * group_spacing
        # Alternate background shading for each period
        if i % 2 == 0:
            ax.axvspan(group_center - group_spacing/2, group_center + group_spacing/2, color='#f0f0f0', alpha=0.5, zorder=0)
        ni = df.loc[period, 'Net Income']
        da = df.loc[period, 'Depreciation & Amortization']
        capex = df.loc[period, 'Capital expenditures']
        nwc = df.loc[period, 'Buffett NWC Change']
        oe = df.loc[period, 'Owner Earnings']
        # Sequential waterfall steps
        steps = [0, ni, ni + da, ni + da + capex]
        vals = [ni, da, capex, -nwc]
        # Group bars closely for each period
        bar_x = [group_center + (j-2)*bar_width for j in range(5)]
        # Plot each step with transparency and marker for negative values
        for j in range(4):
            if vals[j] < 0:
                bar = ax.bar(bar_x[j], vals[j], bottom=steps[j], width=bar_width, color=colors[j], edgecolor='black', alpha=0.4)
                ax.plot(bar_x[j], steps[j] + vals[j] - 0.03 * abs(vals[j]), marker='v', color=colors[j], markersize=8)
            else:
                ax.bar(bar_x[j], vals[j], bottom=steps[j], width=bar_width, color=colors[j], edgecolor='black', alpha=1.0)
        # Plot Owner Earnings as a summary/total bar (starts at 0)
        if oe < 0:
            ax.bar(bar_x[4], oe, width=bar_width, color=colors[4], edgecolor='black', alpha=0.4)
            ax.plot(bar_x[4], oe - 0.03 * abs(oe), marker='v', color=colors[4], markersize=8)
        else:
            ax.bar(bar_x[4], oe, width=bar_width, color=colors[4], edgecolor='black', alpha=0.7)
        # Annotate Owner Earnings
        bar_tops = [steps[0] + vals[0], steps[1] + vals[1], steps[2] + vals[2], steps[3] + vals[3], oe]
        if oe > 0:
            label_y = max(bar_tops) + 0.1 * abs(max(bar_tops))
            va = 'bottom'
        else:
            label_y = min(bar_tops) - 0.1 * abs(min(bar_tops))
            va = 'top'
        ax.text(
            bar_x[4],
            label_y,
            f"{int(oe/1e6)}M",
            ha='center',
            va=va,
            fontsize=8
        )
        x_centers.append(group_center)
    # Set x-ticks at group centers with period labels
    ax.set_xticks(x_centers)
    ax.set_xticklabels(periods, rotation=45)
    ax.set_xlabel('Quarter')
    ax.set_ylabel('$ USD')
    ax.set_title(f'{ticker} Owner Earnings Waterfall by Quarter')
    ax.axhline(0, color='black', linewidth=1, linestyle='-', alpha=0.7)
    ymin, ymax = ax.get_ylim()
    y_range = ymax - ymin
    ax.set_ylim(ymin - 0.2 * y_range, ymax + 0.2 * y_range)
    legend_handles = [plt.Rectangle((0,0),1,1, color=c) for c in colors]
    ax.legend(legend_handles, legend_labels, loc='best')
    from matplotlib.ticker import MaxNLocator, AutoMinorLocator, FuncFormatter
    ax.yaxis.set_major_locator(MaxNLocator(nbins='auto'))
    ax.yaxis.set_minor_locator(AutoMinorLocator())
    ax.tick_params(axis='y', which='minor', length=4, color='gray')
    # Suppress scientific notation and offset (like 1e9) on y-axis
    ax.yaxis.get_offset_text().set_visible(False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f'{x:,.0f}'))
    plt.tight_layout()
    if output_path is None:
        output_path = os.path.join(os.path.dirname(csv_path), f'{ticker}_owner_earnings_waterfall.png')
    plt.savefig(output_path)
    plt.close(fig)
    print(f"Waterfall chart saved to {output_path}")

if __name__ == "__main__":
    # Automatically use the most recent *_owner_earnings_output.csv in output directory
    import glob
    base_dir = os.path.dirname(__file__)
    output_dir = os.path.join(base_dir, 'output')
    csv_files = sorted(glob.glob(os.path.join(output_dir, '*_owner_earnings_output.csv')))
    if not csv_files:
        raise FileNotFoundError("No owner earnings output CSV found in output directory.")
    csv_path = csv_files[-1]
    plot_owner_earnings_waterfall(csv_path)
