# A.A.F 출처와 이용 조건

판본별 근거 링크는 각 작품의 `sources`에 있습니다. 조사 과정은 [버전별 기록](HISTORY.md)에 남겼습니다.

A.A.F가 여러 출처의 사실을 판본별로 연결하고 표기·역할·형식을 정리한 독립 편집본입니다. 원자료 제공자의 공식판이나 보증을 의미하지 않습니다. [필드별 대조 순서](rules/source-priority.csv)를 따릅니다. 출처가 많아도 같은 판본인지 확인할 수 없으면 병합을 보류합니다.

| 코드 | 자료 및 조건 | 사용과 편집 |
|---|---|---|
| BG | [bangumi-data](https://github.com/bangumi-data/bangumi-data) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [보증 부인](https://creativecommons.org/licenses/by/4.0/legalcode#s5) | [적용 버전과 원본](bangumi/README.md). 일본어 원제 행 선택, 중국어 번역 및 주석 제거, 사이트 표기 정리, 한국어명·별칭·근거 추가, 날짜와 형식 변환 및 작품 연결. 변경 고지와 원저작자 표시를 보존하세요. |
| BASE:WD | [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) · CC0 구조화 데이터 | 작품 식별자, 레이블, 제작국·연도·관련사·장르 후보를 연결하고 장르를 표준화했습니다. 외부 링크의 콘텐츠는 별도입니다. |
| MADB | 일본 국립미술관 [미디어예술 데이터베이스 데이터셋 1.2.22](https://github.com/mediaarts-db/dataset/releases/tag/1.2.22) · [이용 안내](https://github.com/mediaarts-db/dataset#12-データセットの権利) | 원데이터는 자유롭게 2차 이용할 수 있습니다. 애니메이션의 제목·일자·형식 및 제작 역할을 추출·재분류했습니다. |
| ANI | [Anilogia Anime DB](https://github.com/anilogia/animedb/tree/1993e9254dc36e1abd52bd9b40d79c2e5e61dbd2) · [MIT 저작권 및 허가 전문](licenses/Anilogia-MIT.txt) | 과거 작품과 연도·형식 단서를 대조했습니다. 해당 제공자가 명시한 미디어예술 데이터베이스 조건도 유지합니다. |
| cal.syoboi.jp | [しょぼいカレンダー](https://docs.cal.syoboi.jp/about/) · [자동 이용 안내](https://docs.cal.syoboi.jp/rule/bot/) | 복사를 허용하는 안내에 따라 제목과 제작 크레딧에서 역할별 명칭을 선별했습니다. |
| ADD, OFFICIAL 및 개별 링크 | 각 작품의 공식 사이트, 배급사, 방송사, 영화제, 기관 등 | 판본·공개 기록·한국어 표기·제작 역할 등의 개별 사실을 확인했습니다. 근거 링크는 각 작품의 sources에 있습니다. |

원본 고지와 라이선스 및 변경 표시를 보존하세요. CC BY 4.0은 bangumi-data의 해당 자료에 적용됩니다. 이 저장소의 공개로 외부 사이트의 이미지, 소개문, 영상, 상표까지 재사용할 권리가 부여되지는 않습니다. 코드는 [MIT 라이선스](LICENSE)입니다. A.A.F의 자체 편집분에는 일괄 라이선스를 지정하지 않았습니다.

글에 사용한다면 ‘A.A.F 일본 애니메이션 카탈로그, 작품 ID, 데이터 기준일’과 실제 대조한 원출처를 함께 남겨 주세요. 특정 시점의 기록은 GitHub에서 해당 커밋으로 고정한 파일을 링크하면 재현할 수 있습니다.

## 장르 보완 자료

[판본별 근거](rules/fields.json)에는 작품·시즌과 발표 형식을 구별할 수 있는 자료만 사용합니다. 한국 정식 서비스의 장르는 `ko-service`로, 일본어와 영어 자료는 `ja-genre`, `en-genre` 후보로 기록합니다. 블로그 감상에서 선정한 장르는 표준 장르와 검색 집계에서 제외합니다. 다른 시즌의 장르를 복사하지 않습니다.

판본의 identity를 대조한 뒤 빈 genres에만 근거 주소와 원표기, 출처 종류, 등급과 순위를 기록합니다. 묶음 분류는 공통으로 확인되는 범위만 반영합니다. 판본이나 장르가 모호하면 보류합니다. `python -B -X utf8 build.py index --as-of YYYY-MM-DD`로 다시 생성한 뒤 `python -B -X utf8 -m unittest test_catalog test_studios`로 확인합니다.

## 위키에서 확인한 이름과 분류

나무위키 [방영일 기준 목록](https://namu.wiki/w/애니메이션/방영일%20기준%20목록)에서 연결되는 2000년 1월~2026년 10월 108개 분기 문서를 참고해 일본 원제와 판본을 대조했습니다. `ko-common` 3,684건은 해당 분기의 한국어권 표기를 참고한 C 후보입니다. [각 판본의 출처](rules/fields.json)에서 연결한 문서의 ‘역사’에 참여자가 표시됩니다. 예를 들어 [2014년 1월 문서 기여자](https://namu.wiki/activity/애니메이션/2014년%201월)를 확인할 수 있습니다.

나무위키 각 문서 기여자들의 원문에는 [CC BY-NC-SA 2.0 KR](https://creativecommons.org/licenses/by-nc-sa/2.0/kr/)이 표시됩니다. 작품 식별과 명칭을 대조해 기수·부제·공백을 조정했습니다. 위키의 설명문·이미지·편성표 원문은 담지 않았습니다. 이 자료 중 나무위키의 보호되는 표현을 이용한 부분에는 같은 저작자표시·비영리·동일조건변경허락 조건을 적용합니다. 상업적 이용 전 해당 출처의 권리를 별도 확인하세요. 다른 출처의 이용 조건은 각각 유지됩니다.

한국어·일본어·영어 위키백과 기여자들의 문서와 애니메이션 분류에서 명칭, 역할, 분류 등 개별 사실을 선별해 판본과 연결하고 표기를 정규화했습니다. 각 oldid 링크에서 해당 판본과 문서 역사의 기여자를 확인할 수 있습니다. 분류는 수집 당시 기준이며 나중에 달라질 수 있습니다. 원문은 [위키미디어 이용 약관](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use/en)과 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 등 각 문서의 고지를 확인하세요. 문서 본문, 줄거리, 리뷰 및 이미지는 수록하지 않습니다.
