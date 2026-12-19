import csv
import glob
import os
import sys
import pandas as pd

# Usage: python preseason.py [year]   (default 2027)
# Projects each event's field from team lists ({yy}data/*_teams.csv) before any matches are played,
# rating every team by its average FSM over the previous season's events ({yy-1}data.csv).
# Writes {yy}data.csv with projected=1; extract.py overwrites it once real results exist.
year = int(sys.argv[1]) if len(sys.argv) > 1 else 2027
yy = year - 2000
prev = pd.read_csv(f'{yy-1}data.csv')
metric = prev.columns[2]
ratings = prev.groupby('team_num')[metric].mean().round(2)

team_files = sorted(glob.glob(os.path.join(f'{yy}data', f'{year}*_teams.csv')))
if not team_files:
    sys.exit(f'No team lists in {yy}data/ (run fetch_tba_teams.py {year} first)')

unrated = set()
with open(f'{yy}data.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['event', 'team_num', metric, 'projected'])
    for path in team_files:
        event = os.path.basename(path).split('_')[0]
        teams = pd.read_csv(path)['num']
        rated = teams[teams.isin(ratings.index)]
        unrated |= set(teams) - set(rated)
        writer.writerows([event, t, ratings[t], 1] for t in rated)
        print(f'{event}: {len(rated)}/{len(teams)} teams rated')

print(f'Wrote {len(team_files)} events to {yy}data.csv; {len(unrated)} teams had no {year-1} {metric} '
      f'(rookies or out-of-state) and were left out')
