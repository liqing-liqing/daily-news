"""Allow limited catch-up on delayed daily runs, before archive deduplication."""
import json
from datetime import datetime,timedelta
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=8)
def window(now, folder=Path('archive')):
    previous=folder / f'{now.date()-timedelta(days=1)}.json'
    try:
        stamp=json.loads(previous.read_text())['date']
        then=datetime.strptime(stamp,'%Y.%m.%d · %H:%M').replace(tzinfo=now.tzinfo)
        return min(timedelta(hours=36),max(timedelta(days=1),now-then))
    except (OSError,ValueError,KeyError,TypeError):
        return timedelta(days=1)
