import os
import sys
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# Usage: python viz.py [year ...] [--team N]   (default: every year from 2024-2027 with a {yy}data.csv)
# Passing years writes e.g. fsm_2027_comparison.png. --team N plots only the events team N attends, grouped by year, with the team's own rating marked.
# Years are grouped by metric: Statbotics norm_epa years share one graph, FSM years get their own
# (FSM's scale is season-specific, so it can't share an axis with other years).
YEAR_COLORS = {2024: '#d62728', 2025: '#1f77b4', 2026: '#2ca02c', 2027: '#ff7f0e'}
LABEL_COLORS = {2024: 'pink', 2025: 'lightblue', 2026: 'lightgreen', 2027: 'moccasin'}
EXCLUDED_EVENTS = {'2024capt'}
EVENT_ORDER = ['caoc','caph','camb','cave','casf','cala','cada','capt','cabe','caav','cafr']
METRICS = {'norm_epa': ('Normalized EPA', 'norm_epa_comparison_combined.png'),
           'fsm': ('FSM', 'fsm_comparison_combined.png')}

args = sys.argv[1:]
team = int(args.pop(args.index('--team') + 1)) if '--team' in args else None
args = [a for a in args if a != '--team']
years = [int(y) for y in args] or [y for y in YEAR_COLORS if os.path.exists(f'{y-2000}data.csv')]
for y in [y for y in years if not os.path.exists(f'{y-2000}data.csv')]:
    print(f'Skipping {y}: {y-2000}data.csv not found (run extract.py {y} first)')
    years.remove(y)
if not years:
    sys.exit('No data files found')

PROJECTED = set()

def load(year):
    df = pd.read_csv(f'{year-2000}data.csv')
    metric = df.columns[2]
    if 'projected' in df.columns:
        PROJECTED.add(year)
    df = df.assign(value=pd.to_numeric(df[metric], errors='coerce'), event_name=df['event'].str[4:])
    return metric, df.query('value > 0 and value.notna() and event not in @EXCLUDED_EVENTS')

def plot(dfs, metric):
    label, outfile = METRICS[metric]
    if args:  # years chosen explicitly get their own file instead of overwriting the combined graph
        outfile = outfile.replace('comparison_combined', '_'.join(map(str, dfs)) + '_comparison')
    if team:
        dfs = {y: df[df['event'].isin(df.loc[df['team_num'] == team, 'event'])] for y, df in dfs.items()}
        dfs = {y: df for y, df in dfs.items() if len(df)}
        if not dfs:
            return print(f'Team {team} has no {label} events')
        outfile = outfile.replace('comparison_combined', f'team{team}')
    all_events = set().union(*(df['event_name'] for df in dfs.values()))
    events = [e for e in EVENT_ORDER if e in all_events] + sorted(all_events - set(EVENT_ORDER))
    pairs = [(e, y) for y in dfs for e in events] if team else [(e, y) for e in events for y in dfs]

    plot_data = [(dfs[year][dfs[year]['event_name'] == event], f'{event}\n{year}', YEAR_COLORS[year], year)
                 for event, year in pairs
                 if len(dfs[year][dfs[year]['event_name'] == event]) > 0]

    fig, ax = plt.subplots(figsize=(max(18, len(plot_data) * 0.8), 10))
    plt.style.use('seaborn-v0_8')

    bp = ax.boxplot([data['value'] for data, _, _, _ in plot_data], patch_artist=True,
                    showfliers=True, flierprops=dict(marker='o', markersize=6, alpha=0.7))

    for i, (patch, (data, _, color, year)) in enumerate(zip(bp['boxes'], plot_data)):
        patch.set_facecolor(color), patch.set_alpha(0.7)
        q1, q3 = data['value'].quantile([0.25, 0.75])
        outliers = data[(data['value'] < q1-1.5*(q3-q1)) | (data['value'] > q3+1.5*(q3-q1))]
        for _, row in outliers[outliers['team_num'] != team].iterrows():
            ax.annotate(f"Team {row['team_num']}", (i+1, row['value']), xytext=(5,5),
                       textcoords='offset points', fontsize=8, ha='left', va='bottom',
                       bbox=dict(boxstyle='round,pad=0.2', fc=LABEL_COLORS[year], alpha=0.7),
                       arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))

    if team:
        for i, (data, _, _, _) in enumerate(plot_data):
            own = data.loc[data['team_num'] == team, 'value']
            ax.scatter([i+1] * len(own), own, marker='*', s=250, color='gold', edgecolor='black', zorder=5)
            for v in own:
                ax.annotate(f'{team}: {v:.0f}', (i+1, v), xytext=(-10, 0), textcoords='offset points',
                            fontsize=9, fontweight='bold', ha='right', va='center')

    ax.set_xticklabels([l for _, l, _, _ in plot_data], rotation=45, ha='right')
    ax.legend([Patch(facecolor=YEAR_COLORS[y], alpha=0.7) for y in dfs], [f'{y} (projected)' if y in PROJECTED else str(y) for y in dfs], loc='upper right')
    ax.set(xlabel='Event', ylabel=label, title=f'{label} Distribution' + (f' at Team {team} Events' if team else ''))
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(outfile, dpi=300, bbox_inches='tight')
    print(f'Saved {outfile}')

by_metric = {}
for y in years:
    metric, df = load(y)
    by_metric.setdefault(metric, {})[y] = df
for metric, dfs in by_metric.items():
    plot(dfs, metric)
plt.show()
