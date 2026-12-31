"""Hands-on examples are evergreen. Only new posts enter the daily edition."""
import json
from pathlib import Path

CASES=json.loads(Path('practitioners.json').read_text())
AUTHORS={r['author'] for r in CASES}
VIDEO_IDS={(r['platform'],r['author']):r['account'] for r in CASES if 'account' in r}
HANDLES={r['handle']:r['author'] for r in CASES if 'handle' in r}
BILI=[(account,name) for (platform,name),account in VIDEO_IDS.items() if platform=='B站']
SNAPSHOT_ROOT='https://github.com/muchensu77-create/hotspot-tracker/blob/fe609fab1accba1b1a863a913547ad521301abab/'
