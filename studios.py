"""Apply reviewed credit spellings, preserving the credited wording for verification."""
import csv
import re
from pathlib import Path

TABLE = Path(__file__).resolve().parent / 'rules' / 'studios.tsv'
# These isolated joiners sometimes arrive as separate items in multi-studio credits.
SEPARATORS = {'×', '/', '―――――'}


def studio_names(path=TABLE, *, korean=False):
    """Return an exact spelling lookup. Punctuation can distinguish different studios."""
    names = {}
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t')
        if reader.fieldnames != ['대표표기', '한국어표기', '원자료표기', '예시작품', '참고자료']:
            raise ValueError('Check studio table header')
        for row in reader:
            name = row['대표표기']
            if (not name or not re.search('[가-힣]', row['한국어표기'])
                    or not re.fullmatch('AN-[a-f0-9]{18}', row['예시작품'])
                    or not row['참고자료'].startswith('https://') or None in row):
                raise ValueError(f'Check studio table row {reader.line_num}')
            variants = row['원자료표기'].split(' · ') if row['원자료표기'] else []
            for raw in [name, *variants]:
                if not raw or raw.strip() != raw or raw in names or raw in SEPARATORS:
                    raise ValueError(f'Invalid or repeated studio spelling {raw!r} at row {reader.line_num}')
                names[raw] = row['한국어표기'] if korean else name
    return names


def normalize_studios(records):
    """Normalize after merging credits. Leave unknown studios and episode ranges intact."""
    names = studio_names()
    for row in records:
        original = row['studios']
        if not original:
            continue
        labels = list(dict.fromkeys(names.get(s, s) for s in original if s not in SEPARATORS))
        if labels and labels != original:
            row['edition'].setdefault('studio_credits', original)
            row['studios'] = labels
