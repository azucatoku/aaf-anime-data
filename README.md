# a.a.f · 일본 애니메이션 카탈로그

일본 애니메이션을 연도와 판본별로 찾고 한국어 글에 쓸 이름·날짜·제작 크레딧의 근거를 확인하는 공개 데이터입니다. 2000년 이후 작품을 우선 검토하며 이전 작품도 수록합니다.

**[AI 연결 및 글쓰기](AI.md) · [전체 CSV](https://raw.githubusercontent.com/azucatoku/aaf-anime-data/main/data/catalog.csv) · [최신 집계](manifest.json) · [출처와 이용 조건](SOURCES.md)**

## 2.2 국내 편성·유통 자료로 확인한 한국어명

2026년 12월 14일 기준 2000년 이후 12,450개 판본 중 **2,806건(22.54%)**에 한국어 대표명이 있습니다. 2.1에서 비어 있던 309건을 공식 프로그램 108건, 주간 편성표 48건, 국내 정식 서비스 153건으로 대조했습니다. 기존 표기는 유지했습니다.

| 형식 | 전체 판본 | 2.1 한국어명 | 2.2 한국어명 | 추가 | 수록률 |
|---|---:|---:|---:|---:|---:|
| TVA | 7,320 | 1,751 | 1,988 | 237 | 27.16% |
| 극장판 | 2,170 | 532 | 566 | 34 | 26.08% |
| OVA | 1,913 | 59 | 78 | 19 | 4.08% |
| ONA | 589 | 92 | 111 | 19 | 18.85% |

위 네 형식 외의 판본도 전체 분모에 포함합니다. 2000년 이후 A 등급 한국어명은 116건에서 425건으로 늘었습니다. 등급 A는 해당 국내 자료에서 같은 판본의 표기를 확인했다는 뜻입니다. 다른 유통처의 표기나 최초 국내 방영일은 별도 대조가 필요합니다. [출처와 표본 범위](SOURCES.md) · [판본별 근거](rules/fields.json) · [전체 집계](data/coverage.json)

## 2.1 당시 한국어명·제작사·장르 수록 현황

2026년 12월 14일 기준 2000년 이후 **12,450개 판본**을 대조했습니다. 이 중 2,359개 판본에서 2,801개 빈칸을 보강했습니다. 같은 판본의 기존 값은 유지했습니다.

| 2000년 이후 | 보강 전 | 보강 후 | 수록률 |
|---|---:|---:|---:|
| 한국어 대표명 | 1,668 | 2,497 | 20.1% |
| 애니메이션 제작사 | 5,163 | 6,082 | 48.9% |
| 표준 장르 | 2,898 | 3,951 | 31.7% |
| 세 항목 모두 | 585 | 1,469 | 11.8% |

보강한 값 중 87건은 공식 자료를 개별 확인한 A, 2,714건은 자동 대조한 C 후보입니다. 수록률은 미확인 후보를 포함한 목록에서 값이 있는 비율입니다. [연도·형식·등급별 집계](data/coverage.json)와 [필드별 보강 근거](rules/fields.json)를 함께 확인하세요. CSV 끝에는 제작사와 장르의 근거 등급을 추가했습니다. 제작사 등급이 비어 있는 이전 값은 제작 근거 링크에서 확인합니다.

## 판본과 시리즈 검색

**[한국어 약칭·영문명 찾기](index/aliases.tsv) · [분기별 목록](index/quarters/) · [시리즈·중복·편성 규칙](RULES.md)**

2026년 12월 14일 기준 원장 18,817행에 별도 대조한 6건을 추가하고, 472개 중복 ID를 대표 ID로 연결했습니다. 검색용 목록은 **18,351건**이며 2000년 이후는 12,450건입니다. 2,131개 시리즈 후보에 7,398건을 연결했습니다. 수동 사전은 112개 항목으로 시작합니다. 나머지 작품은 개별 ID로 찾을 수 있습니다. [최신 통계와 해시](manifest.json)에서 갱신된 수치를 확인하세요.

| 예시 | 조회 방법 |
|---|---|
| 내청코 TV 3기와 OVA 3편 | [시리즈 AS-9ecbbe624ad4aac8cc](index/series/9e.json) 또는 `python aaf.py series 내청코` |
| 2013년 2분기 TV 신작 | [2013Q2 색인](index/quarters/2013Q2.tsv)에서 new와 TVA로 필터 |
| 같은 분기에 계속 방영된 TV 작품 | 같은 파일에서 continuing과 TVA로 필터 |
| 이전 ID로 대표 판본 찾기 | [이전 ID 색인](data/redirects.json) 또는 기존 get 명령 |

## 원하는 자료 고르기

| 용도 | 파일 | 읽는 법 |
|---|---|---|
| 작품 목록, 표 계산 | [catalog.csv](data/catalog.csv) | 한글 열 이름, UTF-8 BOM. 복수값은 ` | `로 구분 |
| AI 검색·가공 | [catalog.jsonl](data/catalog.jsonl) | 한 줄에 판본 하나. 정확한 문자열과 출처는 이 파일을 기준으로 사용 |
| 작은 파일만 조회 | [연도별 색인](index/years/) | 연도 TSV에서 ID를 찾고 ID의 첫 세 자리로 상세 JSON 조회 |
| 기존 bangumi-data 연동 | [한국어 추가판과 별도 색인](bangumi/) | 일본어 원제 행에 한국어명과 근거를 연결한 별도 편성 자료. 작품 목록과 합산 금지 |
| 편집 규칙 | [출처 우선순위](rules/source-priority.csv) · [장르 표기](rules/genre-aliases.csv) · [외부 분류](rules/genre-map.csv) | 표기 충돌과 복합 장르 처리 |

연도나 원제가 없는 자료는 별도 관리합니다. 제작국, 실제 공개 여부와 시리즈 연결에는 검토 중인 후보가 있습니다. 원장 발췌와 편성 원본은 중복을 포함하므로 일반 검색과 집계는 catalog 파일을 사용하세요.

## 검색해 보기

Python 3.11 이상으로 실행합니다. 별도 패키지나 API 키는 필요 없습니다.

```sh
git clone https://github.com/azucatoku/aaf-anime-data.git
cd aaf-anime-data
python aaf.py search "장송의 프리렌" --year 2023
python aaf.py series 내청코 --all
python aaf.py search --quarter 2013Q2 --format TVA --status new --all
python aaf.py search --quarter 2013Q2 --format TVA --status continuing --all
python aaf.py search --year 2024 --format TVA --genre 코미디 --limit 5
python aaf.py get AN-0681a4ed1eab16e3d3
python aaf.py brief AN-0681a4ed1eab16e3d3
```

## 작품과 근거를 읽는 법

- `id`는 판본을 연결하는 키입니다. 재방송과 동일 판본의 온라인 재공개는 새 작품으로 세지 않습니다. 리메이크와 시즌은 원제·매체·회차 범위를 함께 대조합니다. 날짜는 연도, 연월, 일자 중 알려진 정밀도까지 기록합니다. `quarter`는 달력 기준 분기 후보입니다. 영화제 최초 상영 근거와 일본 일반 개봉은 각각 `premiere`, `japan_theatrical`에서 확인하세요.
- `format`은 TVA, OVA, ONA, 극장판, TV 스페셜, 행사, 기타 상영, MV, CM 등을 구별합니다. `detail`에는 세부 유형이 들어갑니다. 상충하는 자료는 판정 보류로 남깁니다.
- `ko`는 대표명 하나, `aliases`는 다른 한국어 표기, `original`은 원제, `english`는 영어 표기입니다. `related_ko`는 원작·관련작 검색에만 사용합니다. 중국어 번역 필드는 배포하지 않습니다.
- `grades`의 A는 같은 판본의 공식·직접 근거, B는 기관 등 보조 근거, C는 자동 연결·통칭 후보입니다. 개별 대조는 수동으로 대조한 값입니다. 등급은 필드별로만 적용합니다. 미확인·보류 또는 빈 값은 부재가 입증됐다는 의미가 없습니다.
- `studios`는 애니메이션 제작, `committee`는 제작위원회, `companies`는 역할을 한정하지 않은 제작 관련사입니다. `grades.companies`는 관련사에 적용됩니다. 제작 역할은 `sources.credits`에서 대조하세요.
- `genres`와 `genre_codes`는 표준 장르와 코드입니다. 코메디는 **코미디**로 통일합니다. 러브 코미디가 명시되면 기본 장르는 로맨스와 코미디, `subgenres`는 러브 코미디로 기록합니다. 두 장르가 각각 있으면 세부 장르를 추론하지 않습니다. 범죄 스릴러도 이 규칙을 따릅니다. 청춘 코미디의 청춘은 `themes`로 분리합니다.
- `sources.records`는 원본 키, `work`는 작품 참고 링크, `ko`, `credits`, `genres`는 항목별 근거입니다. `sources.date`는 출처 코드나 URL입니다. [출처표](SOURCES.md)와 대조하세요. 표에서 수식처럼 읽힐 문자열은 앞에 작은따옴표를 붙일 수 있습니다.

## 관리와 갱신

[GitHub Actions](https://github.com/azucatoku/aaf-anime-data/actions/workflows/refresh.yml)가 매월 4일 한국 시간 오전 11시 37분에 최신 배포 및 라이선스 표시를 점검합니다. 1·4·7·10월에는 편성과 새 작품 후보도 반영합니다. 수동 실행은 어느 달이든 전체 갱신을 시도합니다. 결과는 [점검 기록](upstream.json)과 [변경 목록](changes/)에 남습니다.

기존 판본의 검토 결과를 유지하고, 새 편성은 기준일이 지난 뒤 후보로 추가합니다. 원본 수정·누락과 유사 제목은 검토 대상으로 남깁니다. 한국어 정식명·장르·제작사와 타 출처 보강은 별도로 대조해 반영합니다. 단일 편성 자료에는 미수록 작품이 있을 수 있습니다. 스키마·라이선스 이상과 대량 변동, 테스트 실패 시 자동 배포하지 않습니다.

로컬에서 `python build.py health`로 원본을 확인하고 `python build.py update`로 갱신합니다. 편집 규칙을 수정한 뒤에는 `python build.py index --as-of YYYY-MM-DD`와 `python test_catalog.py`를 실행합니다. 기존 ID와 근거는 보존하고 수정 내용은 Git 이력에 남겨 주세요.

원자료에 **bangumi-data** ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), Wikidata, 미디어예술 데이터베이스, Anilogia, しょぼいカレンダー 등을 사용했습니다. 재배포 시 [출처와 변경 내역](SOURCES.md) 및 해당 고지를 함께 확인하세요.
