# Bagua · Chinese Metaphysics Platform

**English** · [简体中文](README.zh-CN.md) | [What changed](docs/updates/2026-12-05.en.md) · [Text catalogue (中文)](LIBRARY.md)

Bagua is a self-hosted workspace for reading the *Book of Changes* and exploring the chart traditions that grew up around Chinese classical texts. Cast a chart, ask about one feature of it, then open the passage behind the interpretation. You can calculate charts and read the library without a model key.

![A calculated Zi Wei Dou Shu chart with twelve palaces and the selected palace’s reading alongside it](docs/images/ziwei-en.webp)

*Zi Wei Dou Shu · A completed chart from fictional birth data. Select a palace to inspect its stars and read the accompanying interpretation.*

## Try it without installing anything

**What is the difference between a hexagram judgment and a line statement?** Open [Qián, the first hexagram, in the bundled Chinese text](knowledge/corpus/data/books/KR1a0001/KR1a0001_001.txt#L7-L12). The judgment, **元亨，利貞**, is attached to the hexagram as a whole. **潛龍勿用**, “a hidden dragon; do not act,” follows **初九**, the first yang line. The line label changes the scope of the statement. Both are visible in the same short passage.

In the app, open **Knowledge → Full-text library** to keep reading the volume. In Q&A you can ask the same question without entering birth details. For topics with reviewed passages, a citation leads back to the relevant edition and the words in context.

![The Book of Changes open at Qián in the reader, with the judgment and individual lines in their original Chinese](docs/images/zhouyi-en.webp)

*The interface can change language; the classical text you are checking stays in Chinese.*

## Choose a starting point

| If you want to… | Open… | What you get |
| --- | --- | --- |
| Read a birth chart | **BaZi** or **Zi Wei Dou Shu** | The Four Pillars and ten-year periods, or a twelve-palace chart with natal and time-period readings. |
| Work through a particular question | **Liu Yao** or **Qi Men Dun Jia** | A six-line hexagram with moving lines, or a nine-palace board with stars and doors. The interpretation uses the selected method and its calculated result. |
| Examine dates or directions | **Daily Almanac**, **Date Selection** or **Feng Shui** | The day’s calendar entries, candidate dates for an activity, or a directional chart. The daily view is calculated locally, not fetched from a horoscope feed. |
| Follow a text or a concept | **Q&A**, **Yi Jing atlas** or **Library** | Ask about a passage, follow related concepts, or read and search a whole recorded volume. **Sanqing** is a separate daily observance. |

![Daily almanac showing the lunar date and the project’s activity and calendar entries for the day](docs/images/almanac-en.webp)

*Daily Almanac · Read the date and activity entries together. The share image is generated separately from the same result.*

## What is in the library?

The [text catalogue](LIBRARY.md) distinguishes **14 electronic editions with 202 listed text units** from **29 OCR-transcribed volumes covering 3,121 scanned pages**. They are supplied as text, not as scanned images. The 38 reviewed thematic notes across nine works are a smaller, separate collection: a searchable page is not automatically a critically checked passage.

The chart engine, a quotation, an editor’s explanation and an optional model response are different things. For supported topics the reviewed-answer path checks the proposed answer against the question and its evidence. A failed review is not presented as a completed AI answer. The platform documents traditional methods; it does not validate them as predictions of real-world events.

<a name="运行"></a>

## Run locally

1. Install **Python 3.11 or 3.12** and **Node.js 22.12+** with npm. Download or clone the repository and enter the folder containing `main.py`.
2. **Windows:** run `start.bat`. **macOS / Linux:** run `bash start.sh`. The first run installs dependencies and builds the local text index from the bundled data.
3. Open [localhost:5173](http://localhost:5173) and register your own account. The API health check is at [127.0.0.1:8888/health](http://127.0.0.1:8888/health). Neither a shared password nor a model key is supplied.

For online model features, copy `.env.example` to `.env` and configure your own provider locally. If upgrading an existing installation, [back up your data and follow the upgrade notes](docs/updates/2026-12-05.en.md#upgrading-an-existing-installation).

**Developer:** [Sudo-Biao](https://github.com/Sudo-Biao) · [Release history](CHANGELOG.md) · [MIT code license](LICENSE) · [Text, image and audio credits](THIRD_PARTY.md)
