# tanu-note-feed

[たぬの note](https://note.com/tank_ai) の最新記事 4 件を、JSON にして GitHub Pages で配信するリポジトリです。[tanu-ai.blog](https://tanu-ai.blog) のトップページにある「note の最新記事」欄が、この JSON を読み込んでいます。

```
https://tanuu5.github.io/tanu-note-feed/latest.json
```

認証や API キーは要りません。どのサイトからでも読み込めます（`Access-Control-Allow-Origin: *`）。

## JSON の形

UTF-8 の JSON で、トップレベルは配列です。新しい順に最大 4 件が入ります。

```json
[
  {
    "title": "記事のタイトル",
    "publishedAt": "2026-11-28T02:00:00+09:00",
    "url": "https://note.com/tank_ai/n/n572127cdecee"
  }
]
```

| 項目 | RSS の要素 | 形式 |
|---|---|---|
| `title` | `title` | 前後の空白を除いたプレーンテキスト |
| `publishedAt` | `pubDate` | タイムゾーン付きの ISO 8601 |
| `url` | `link` | `https://note.com/tank_ai/n/…` の記事 URL |

## しくみ

[`.github/workflows/feed.yml`](.github/workflows/feed.yml) が、[note の公開 RSS](https://note.com/tank_ai/rss) を取りにいき、[`scripts/build_feed.py`](scripts/build_feed.py) で `public/latest.json` を作って、GitHub Pages にデプロイします。

- 記事 URL でない項目や、タイトル・日時・URL のどれかが欠けている項目は除きます。同じ URL は 1 件にまとめます。
- 次のときは、デプロイせずに止まります（実行は失敗の印になります）。前回の配信はそのまま残ります。
  - RSS を取得できない、または XML を解析できない
  - 有効な記事が 0 件
  - RSS に項目が 4 件以上あるのに、有効な記事が 4 件そろわない
- `latest.json` の中身が変わったときだけ、`github-actions[bot]` がリポジトリにコミットします。

### 更新のタイミング

1 日 4 回、日本時間の 03:17・09:17・15:17・21:17 ごろに動きます（GitHub の混み具合で数分〜数十分遅れることがあります）。GitHub Pages は 10 分ほどキャッシュされるので、記事を公開してから欄に出るまで、最長で 6 時間あまりかかります。

すぐに更新したいときは、Actions の「Update note feed」から **Run workflow** を押します。

```bash
gh workflow run feed.yml --repo tanuu5/tanu-note-feed
```

## 定期実行が止まったとき

公開リポジトリでは、60 日間リポジトリに動きがないと、定期実行が自動で止まります。記事が変わるたびにコミットが入るので、ふだんは止まりませんが、60 日以上 note を更新しなかったときは止まることがあります。

止まったら、Actions の「Update note feed」を開き、上に出る **Enable workflow** を押します。そのあと **Run workflow** で 1 回動かしておくと確実です。

```bash
gh workflow enable feed.yml --repo tanuu5/tanu-note-feed
```

```bash
gh workflow run feed.yml --repo tanuu5/tanu-note-feed
```

## 手元で動かす

Python 3.8 以降の標準ライブラリだけで動きます。

```bash
python3 scripts/build_feed.py --out public/latest.json
```

`--input <ファイル>` を付けると、RSS を URL から取らずにファイルから読みます（試験用）。

## ライセンス

[MIT](LICENSE) © たぬ
