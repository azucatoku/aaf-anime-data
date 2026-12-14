# A.A.F Anime Data

[한국어](README.md) · **English**

A catalogue of about 16,000 Japanese anime with **Korean titles, original titles, dates, studios and genres**, each with its source link. Seasons, films and OVAs are separate entries, and abbreviations work in search.

It needs Python 3.11 or later. There is no API key and no sign-in.

## What it does and does not do

| Does | Does not |
|---|---|
| Finds works by Korean, original or English title | Give plots, ratings or reviews |
| Grades every name: A official, B institution, C common usage | Fill gaps with guesses |
| Adds works that started airing, every month | Apply upstream title or date changes unchecked |
| Keeps work and series IDs working | Include posters. See [A.A.F Anime Visuals](https://github.com/azucatoku/aaf-anime-visuals) |

## Use

```sh
git clone https://github.com/azucatoku/aaf-anime-data.git
cd aaf-anime-data
python aaf.py search "Frieren"
python aaf.py search --quarter 2025Q4 --format TVA --all
python aaf.py brief AN-0681a4ed1eab16e3d3
```

`python aaf.py mcp` starts a read-only MCP server. [mcp.example.json](mcp.example.json) shows the settings. An AI that can only read the web can start from [AI.md](AI.md).

## Files

| Path | Content |
|---|---|
| [data/catalog.csv](data/catalog.csv), [catalog.jsonl](data/catalog.jsonl) | Every work |
| `index/quarters/2025Q4.tsv` | Works by broadcast quarter |
| `index/works/<3 hex>.json`, `index/series/<2 hex>.json` | One work or series, by the characters after `AN-` or `AS-` |

---

The code is released under the [MIT License](LICENSE). **It does not cover the data.** Terms differ by source and some Korean titles are for non-commercial use only, so check [SOURCES.md](SOURCES.md) before reusing it.

This is not an official product of any studio, broadcaster or data provider.
