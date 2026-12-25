#!/usr/bin/env python3
"""Fetch JMA warning status for Sasebo (excluding Uku) for signage."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

URL = 'https://www.jma.go.jp/bosai/warning/data/r8/420000.json'
AREA = '4220201'
OUTPUT = Path(__file__).resolve().parent / 'warning_emukae.json'
ACTIVE = {'発表', '継続'}
# Code labels are deliberately not guessed. The frontend can display the code
# until the complete official code table has been incorporated and tested.

def main():
    request = Request(URL, headers={'User-Agent': 'Emukae-Signage/1.0', 'Accept': 'application/json'})
    with urlopen(request, timeout=25) as response:
        records = json.load(response)
    if not isinstance(records, list) or not records:
        raise ValueError('Unexpected JMA response: empty/non-list')

    latest = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        dtype = record.get('dataTypeCode')
        issued = record.get('reportDatetime')
        if not isinstance(dtype, str) or not dtype.startswith('VPWW') or not isinstance(issued, str):
            continue
        if dtype not in latest or issued > latest[dtype]['reportDatetime']:
            latest[dtype] = record
    if not latest:
        raise ValueError('No recognized warning reports')

    alerts = []
    matched = 0
    for dtype, record in sorted(latest.items()):
        warning = record.get('warning')
        if not isinstance(warning, dict) or not isinstance(warning.get('class20Items'), list):
            raise ValueError(f'Missing class20Items in {dtype}')
        areas = [a for a in warning['class20Items'] if isinstance(a, dict) and a.get('areaCode') == AREA]
        if len(areas) != 1 or not isinstance(areas[0].get('kinds'), list):
            raise ValueError(f'Area {AREA} missing or ambiguous in {dtype}')
        matched += 1
        for kind in areas[0]['kinds']:
            if not isinstance(kind, dict):
                raise ValueError(f'Invalid kind in {dtype}')
            status = kind.get('status')
            if status in ACTIVE:
                code = kind.get('code')
                if code is None:
                    raise ValueError(f'Active warning missing code in {dtype}')
                alerts.append({'code': str(code), 'name': f'警報・注意報コード {code}',
                               'status': status, 'data_type': dtype})
            elif status not in ('解除', '発表警報・注意報はなし'):
                raise ValueError(f'Unknown warning status: {status}')
    if not matched:
        raise ValueError('No applicable area records')

    result = {
        'status': 'ok', 'area': '佐世保市（宇久地域を除く）', 'area_code': AREA,
        'source': '気象庁', 'source_url': URL,
        'fetched_at': datetime.now(timezone.utc).isoformat(),
        'latest_report_at': max(r['reportDatetime'] for r in latest.values()),
        'alerts': alerts,
        'note': '名称未照合のためコード表示。公式発表で種類を確認してください。'
    }
    tmp = OUTPUT.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(OUTPUT)
    print(f'Wrote {OUTPUT.name}: {len(alerts)} active entries')

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)

