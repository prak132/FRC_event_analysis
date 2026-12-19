import csv
import json
import os
import sys
import urllib.request

# Usage: TBA_API_KEY=... python fetch_tba_teams.py [year]   (default 2027)
# Downloads the registered team list for every FIRST California district event
# from The Blue Alliance into {yy}data/{event}_teams.csv
year = int(sys.argv[1]) if len(sys.argv) > 1 else 2027
yy = year - 2000
key = os.environ.get('TBA_API_KEY') or sys.exit('Set TBA_API_KEY')

def get(path):
    req = urllib.request.Request('https://www.thebluealliance.com/api/v3' + path, headers={'X-TBA-Auth-Key': key, 'User-Agent': 'FRC_event_analysis'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)

os.makedirs(f'{yy}data', exist_ok=True)
for event in sorted(get(f'/district/{year}ca/events/keys')):
    teams = sorted(int(t[3:]) for t in get(f'/event/{event}/teams/keys'))
    if not teams:
        print(f'Skipping {event}: no teams registered yet')
        continue
    with open(os.path.join(f'{yy}data', f'{event}_teams.csv'), 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['num'])
        writer.writerows([t] for t in teams)
    print(f'{event}: {len(teams)} teams')
