"""Use AIHOT's public JSON feed when the RSS is empty or unavailable."""
from datetime import datetime, timedelta
from email.utils import format_datetime, parsedate_to_datetime
from html import escape
import json
import re
import subprocess
import xml.etree.ElementTree as ET

API = 'https://aihot.news/api/v1/items?mode=selected&window=24h&by=published&limit=100'

def recent(items, now):
    for item in items:
        try:
            age = now - parsedate_to_datetime(item.findtext('pubDate'))
        except (TypeError, ValueError):
            continue
        if timedelta(0) <= age < timedelta(days=1):
            return True
    return False

def parse_json(raw):
    rows = []
    for data in json.loads(raw)['items']:
        try:
            link, original = data['links']['aihot'], data['links']['original']
            stamp = datetime.fromisoformat(data['publishedAt'].replace('Z', '+00:00'))
            if not link.startswith('https://aihot.news/items/') or not original.startswith('https://'):
                continue
            name = re.sub(r'^X：|\s*\(@.*$', '', data['source']['name'])
            fields = dict(title=data['title'], link=link, pubDate=format_datetime(stamp),
                          author=f'AIHOT ({name})',
                          description=f'<p>{escape(data["summary"])}</p><a href="{escape(original)}">阅读原文</a>')
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        item = ET.Element('item')
        for tag, value in fields.items():
            ET.SubElement(item, tag).text = value
        rows.append(item)
    return rows

def supplement(items, now):
    if not recent(items, now):
        try:
            raw = subprocess.check_output(['curl','-fsSL','--compressed','--max-time','18',API])
            extra = parse_json(raw)
            print('AIHOT 备用接口', len(extra))
            return extra + items
        except (subprocess.CalledProcessError, KeyError, TypeError, ValueError) as error:
            print('AIHOT 备用接口不可用', error)
    return items
