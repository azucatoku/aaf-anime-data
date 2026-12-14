# A.A.F Anime Data

**한국어** · [English](README.en.md)

일본 애니 1만 6천여 편의 **한국어 제목, 원제, 공개일, 제작사, 장르**를 근거 링크와 함께 정리한 목록입니다. AI에게 작품 이름만 말하면 시즌과 극장판을 구분해 찾아 주고, 글에 쓸 이름과 출처를 보여 줍니다.

Python만 있으면 됩니다. API 키도, 로그인도 필요 없습니다.

## 하는 일과 하지 않는 일

| 합니다 | 하지 않습니다 |
|---|---|
| "내청코" 같은 줄임말과 옛 제목으로도 찾습니다 | 줄거리, 평점, 감상은 담지 않습니다 |
| 이름마다 근거 링크와 등급(A 공식, B 기관, C 통칭)을 적습니다 | 근거가 없는 칸을 추측으로 채우지 않습니다 |
| 매달 새로 방영을 시작한 작품을 자동으로 넣습니다 | 원자료에서 바뀐 제목과 날짜를 확인 없이 고치지 않습니다 |
| 작품과 시리즈의 번호를 계속 유지합니다 | 포스터와 이미지는 담지 않습니다 |

> 포스터는 [A.A.F Anime Visuals](https://github.com/azucatoku/aaf-anime-visuals)가 이 목록을 읽어 찾아 줍니다.

## 준비물

- Python 3.11 이상
- 작품을 추가하거나 고치려면 Git

웹을 읽을 수 있는 AI에게 물어보기만 할 때는 아무것도 필요 없습니다.

## 설치

저장소를 받습니다.

```sh
git clone https://github.com/azucatoku/aaf-anime-data.git
cd aaf-anime-data
```

<details>
<summary>Claude Code와 Codex에 도구로 연결하기</summary>

`C:\폴더`를 저장소를 받은 위치로 바꿔 터미널에 입력합니다.

```text
claude mcp add --scope user aaf-anime -- python "C:\폴더\aaf-anime-data\aaf.py" mcp
codex mcp add aaf-anime -- python "C:\폴더\aaf-anime-data\aaf.py" mcp
```

다른 AI는 [mcp.example.json](mcp.example.json)을 참고하세요. 연결한 도구는 읽기만 합니다.

</details>

<details>
<summary>설치 없이 채팅에서 쓰기</summary>

웹을 읽을 수 있는 AI에게 [안내문 한 파일](AI.md)을 주세요.

> https://raw.githubusercontent.com/azucatoku/aaf-anime-data/main/AI.md 를 읽고 2023년 ‘장송의 프리렌’ TV판의 제목, 제작사, 공개일을 근거와 함께 알려 줘.

</details>

## 작품 찾기

```sh
python aaf.py search "장송의 프리렌"
python aaf.py search --quarter 2025Q4 --format TVA --all
python aaf.py series 내청코 --all
python aaf.py brief AN-0681a4ed1eab16e3d3
```

`brief`는 글에 쓸 이름과 날짜를 근거 링크, 더 확인할 점과 함께 보여 줍니다. 표로 보려면 [전체 CSV](https://raw.githubusercontent.com/azucatoku/aaf-anime-data/main/data/catalog.csv)를 받으세요.

## 새 작품 추가

TV 작품은 방영을 시작하면 자동으로 들어옵니다. 빠진 극장판이나 OVA만 넣습니다.

```sh
git pull
python aaf.py add "일본어 원제" --date 2026-11-20 --format OVA --link "공식 사이트 주소" --ko "한국어 제목" --ko-link "한국어 제목을 확인한 주소"
```

- `--format`은 TVA, 극장판, OVA, ONA, "TV 스페셜" 가운데 하나입니다.
- 한국어 제목을 모르면 `--ko`와 `--ko-link`를 뺍니다.

## 한국어 제목 고치기

```sh
git pull
python aaf.py search "지금 제목"
python aaf.py title AN-0681a4ed1eab16e3d3 "새 제목" --link "제목을 확인한 주소"
```

`AN-`으로 시작하는 번호는 검색 결과의 `id`입니다.

`add`와 `title`은 검사까지 한 번에 끝냅니다. 문제가 있으면 이유를 알려 주고 원래대로 되돌립니다. 성공하면 올립니다.

```sh
git add -A
git commit -m "무엇을 고쳤는지"
git push
```

## 이렇게 요청할 수 있습니다

- **한 분기 전부**: "2025년 4분기에 시작한 TV 애니를 한국어 제목으로 정리해 줘."
- **시리즈 순서**: "내청코 시리즈를 나온 순서대로 알려 줘. OVA도 구분해 줘."
- **작품 추가**: "이 극장판이 목록에 없으면 추가해 줘: …"
- **제목 수정**: "이 작품 한국어 제목을 넷플릭스 표기로 고쳐 줘: …"

## 막혔을 때

| 이런 안내가 나오면 | 이렇게 하세요 |
|---|---|
| **이미 있습니다** | 함께 나온 작품과 같은지 보세요. 제목만 다르면 `title`로 고치고, 정말 다른 작품이면 `--new`를 붙여 다시 하세요. |
| **목록에서 일부러 뺀 작품입니다** | 재방송이나 홍보 영상 같은 것입니다. 넣지 않습니다. |
| **다음 자동 갱신 때 들어오는 작품입니다** | 넣지 않아도 됩니다. 매월 4일에 들어옵니다. |
| **아직 공개 전인 작품입니다** | 공개일이 지난 뒤에 넣으세요. |
| **검사에서 막혔습니다** | 바뀐 것은 없습니다. 나온 내용을 AI에게 그대로 보여 주세요. |
| **Excluded** | 재방송이나 홍보 영상처럼 목록에서 뺀 작품입니다. 사유는 [제외 기록](data/excluded.tsv)에 있습니다. |

## 알아두세요

- C등급 이름은 많이 쓰이는 표기일 뿐 정식 제목이 아닐 수 있습니다.
- `data/`, `index/`, `bangumi/`는 자동으로 만든 파일입니다. 직접 고치면 사라집니다.
- 자동 갱신이 실패하면 목록은 그대로 두고 이 저장소의 Issues에 알립니다.
- 원자료에서 사라지거나 제목, 날짜가 바뀐 작품은 [변경 목록](changes/)에 적어 둡니다.

## 참고 자료

- [AI용 안내문](AI.md) · [판본과 검색 규칙](RULES.md) · [버전별 기록](HISTORY.md)
- [지금 작품 수](manifest.json)(`rows`) · [빈칸 현황](data/coverage.json)

---

코드는 [MIT 라이선스](LICENSE)로 배포합니다. **목록의 자료는 여기에 들어가지 않습니다.** 원자료마다 조건이 다르고 비영리로만 쓸 수 있는 이름도 섞여 있으니, 다시 쓰기 전에 [출처와 이용 조건](SOURCES.md)을 확인하세요.

애니 제작사, 방송사, 원자료 제공자의 공식 자료가 아닙니다.
