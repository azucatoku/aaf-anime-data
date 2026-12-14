# a.a.f · 일본 애니메이션 한국어 제목 추가판

이 폴더는 [bangumi-data v0.3.240](https://github.com/bangumi-data/bangumi-data/tree/v0.3.240)의 [배포 데이터](https://raw.githubusercontent.com/bangumi-data/bangumi-data/v0.3.240/dist/data.json)에 한국어 이름을 추가한 독립 편집판이다. 원본 제공자의 공식판이나 보증을 의미하지 않는다.

- **bangumi-ko.json**은 일본어 원제 행을 선택해 기존 영어·일본어 번역과 사이트 연결 정보를 유지한다. 중국어 번역과 주석은 제외하고 일부 사이트 표시명을 식별자로 바꿨다. 한국어 명칭이 있으면 `items[].titleTranslate.ko` 배열의 첫 값이 대표명이고 나머지는 별칭이다. 미확인일 때 키를 만들지 않는다. 원본 검증기에서 허용한 언어에 ko가 없으므로 이 파일을 읽을 때는 한국어 키를 허용해야 한다.
- **ko-overlay.json**은 원본 파일을 그대로 유지하려는 사용자를 위한 별도 색인이다. meta.upstream과 meta.sha256LF로 원본 판본과 줄바꿈을 LF로 맞춘 파일의 해시를 확인한다. items의 sourceRow는 해당 판본의 원본 배열에서 **1부터** 센 위치다. ja와 일치하는지 확인한 후 ko를 읽는다. 다른 판본의 배열 위치에 적용하지 않는다. key는 편성 레코드의 키이며 work는 a.a.f 원장 ID다.
- **검수 상태**는 별도 색인의 grade와 source에 기록한다. A는 국내 유통 등 개별 대조, B는 기관·학술 등의 확인 자료, C는 자동 연결 또는 통칭 후보다. 고정은 편집 승인값이다. 대표명이 한국 서비스의 공식 제목으로 모두 검증된 것은 아니다. 한국어판 전용 표기이므로 라틴 문자로 유통되는 제목도 있다. 원작의 한국어 이름, 추정 번역, 제작국 판정은 이 배열에 자동으로 넣지 않는다.

## 출처와 이용 조건

원자료 **bangumi-data**는 [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)로 제공된다. 변경 내용은 위와 같다. 원본에 적용되는 저작자 표시와 변경 고지, 라이선스 안내 및 [보증 부인](https://creativecommons.org/licenses/by/4.0/legalcode#s5)을 유지한다. 원데이터의 권리를 제한하지 않는다.

한국어명에는 [Wikidata의 CC0 구조화 데이터](https://www.wikidata.org/wiki/Wikidata:Licensing)를 사용했다. 국내 정식 유통, 영화제, 기관, 기타 개별 확인 표기의 근거는 ko-overlay.json의 source에 연결했다. 같은 판본에서 승인명, 정식명, 기관 표기, 검토된 통칭·외부 레이블 순으로 적용한다. 일부 원본 표기의 괄호 안 매체 설명과 HTML 엔티티를 정리했다.

사이트 식별자와 링크는 연결용이다. 외부 사이트의 원문, 이미지, 영상 또는 상표까지 이용 허락을 주지 않는다. 제3자의 조건은 각 자료에 그대로 적용된다. 이 고지는 a.a.f가 자체 편집분까지 일괄적으로 별도 라이선스로 허락한다는 뜻을 담지 않는다. 재공유할 때는 이 안내와 근거 색인을 함께 보존한다.
