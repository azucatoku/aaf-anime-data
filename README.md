# a.a.f · 일본 애니메이션 카탈로그

일본 애니메이션의 한국어 제목, 원제, 공개일, 제작사, 장르를 근거 링크와 함께 정리한 공개 목록입니다. 2000년 이후 작품을 먼저 다듬고 있고 그 이전 작품도 있습니다. 지금 몇 편인지는 [manifest.json](manifest.json)의 `rows`, 빈칸이 얼마나 남았는지는 [coverage.json](data/coverage.json)에 있습니다.

**[AI에게 시키기](AI.md) · [전체 CSV](https://raw.githubusercontent.com/azucatoku/aaf-anime-data/main/data/catalog.csv) · [규칙](RULES.md) · [출처와 이용 조건](SOURCES.md) · [버전별 기록](HISTORY.md)**

## 찾기

Python 3.11 이상만 있으면 됩니다.

```sh
python aaf.py search "장송의 프리렌"
python aaf.py search --quarter 2025Q4 --format TVA --all
python aaf.py series 내청코 --all
python aaf.py brief AN-0681a4ed1eab16e3d3
```

## 새 작품 추가

TV 작품은 방영을 시작하면 자동으로 들어옵니다. 빠진 극장판, OVA 같은 작품만 넣습니다.

```sh
git pull
python aaf.py add "일본어 원제" --date 2026-11-20 --format OVA --link "공식 사이트 주소" --ko "한국어 제목" --ko-link "한국어 제목을 확인한 주소"
```

- `--format`은 TVA, 극장판, OVA, ONA, "TV 스페셜" 가운데 하나입니다.
- 한국어 제목을 모르면 `--ko`와 `--ko-link`를 뺍니다. 지어내지 않습니다.

## 한국어 제목 고치기

```sh
git pull
python aaf.py title AN-0681a4ed1eab16e3d3 "새 제목" --link "제목을 확인한 주소"
```

두 명령 모두 검색 파일을 다시 만들고 검사까지 합니다. 문제가 있으면 이유를 알려 주고 원래대로 되돌립니다. 성공하면 올립니다.

```sh
git add -A
git commit -m "무엇을 고쳤는지"
git push
```

## 자동 갱신

[GitHub Actions](https://github.com/azucatoku/aaf-anime-data/actions/workflows/refresh.yml)가 매월 4일에 새로 방영을 시작한 작품을 넣고 검사한 뒤 올립니다. 실패하면 목록은 그대로 두고 이 저장소의 Issues에 알립니다. 원자료에서 제목이나 날짜가 바뀐 작품은 자동으로 고치지 않고 [변경 목록](changes/)에 적습니다.

## 파일

| 폴더 | 내용 |
|---|---|
| `data/` | 전체 목록(CSV, JSONL), 합치거나 제외한 기록 |
| `index/` | 연도, 분기, 시리즈, 작품별로 나눈 작은 파일 |
| `rules/` | 사람이 정한 제목과 판본, 필드별 근거 |
| `bangumi/` | 원자료 bangumi-data에 한국어를 더한 판 |

`data/`, `index/`, `bangumi/`는 만들어진 파일이라 직접 고치면 사라집니다.
