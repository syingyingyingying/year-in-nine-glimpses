"""Preserve date precision: explicit month is not an invented calendar day."""
from datetime import date
import re

def valid_date(asset):
    raw=str(asset.get('date') or '').strip()
    m=re.fullmatch(r'(\d{4})[-:](\d{2})[-:](\d{2})(?:[ T]\d{2}:\d{2}:\d{2})?',raw)
    if not m:return None
    try:return date(*(int(x) for x in m.groups())).isoformat()
    except ValueError:return None

def normalize_month(raw):
    value=str(raw or '').strip()
    if not value:return None
    m=re.fullmatch(r'(\d{4})-(\d{2})',value)
    if not m:raise ValueError('月份应为 YYYY-MM，不需要虚构日期')
    try:date(int(m[1]),int(m[2]),1)
    except ValueError as exc:raise ValueError('月份无效') from exc
    return value

def valid_month(asset):
    exact=valid_date(asset)
    if exact:return exact[:7]
    try:return normalize_month(asset.get('date_month') or asset.get('date'))
    except ValueError:return None

def sort_key(asset):
    exact=valid_date(asset)
    if exact:
        raw=str(asset.get('date') or '').strip()
        return exact+raw[10:]
    return valid_month(asset) or 'ZZ'
