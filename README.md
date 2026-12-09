# Cisco NetAcad コマンドリファレンス

Cisco Networking Academy（ITN / SRWE）のモジュール別 Cisco IOS コマンドリファレンスを、静的HTMLサイトとして一括生成するプロジェクトです。

## 主な特徴

- 外部ライブラリ・CDNに一切依存しない構成（オフライン環境および GitHub Pages でそのまま動作）
- トップページ（`docs/index.html`）でのコース別モジュール一覧と全モジュール横断インクリメンタル検索
- 各モジュールページでのリアルタイム検索・実行モード絞り込み・タグクリック検索
- 構文（Syntax）・設定例（Example）のワンクリックコピーボタン（フィードバック表示付き）
- パラメータ解説および設定例の動作イメージ解説付き
- ライト / ダークテーマ切替（`localStorage` 保存対応）およびレスポンシブデザイン

## ファイル構成

- `commands.json`：コース・モジュール・コマンドのデータ定義（19モジュール / 130コマンド収録）
- `template.html`：共通HTMLテンプレート
- `style.css`：共通スタイルシート
- `build.py`：Python標準ライブラリのみを用いた静的HTML生成スクリプト
- `SPEC.md`：詳細なシステム仕様書
- `docs/`：ビルドで自動出力される公開用静的サイト一式

## 使い方

1. 静的サイトの生成（`commands.json` 更新時）

```powershell
python build.py
```

2. ローカルでのプレビュー確認

```powershell
python -m http.server -d docs 8000
```

ブラウザで `http://localhost:8000` を開くか、`docs/index.html` を直接開いて閲覧できます。

3. GitHub Pages での公開設定

GitHub リポジトリの Settings > Pages で、Source に `Deploy from a branch`、Branch に `main`、Folder に `/docs` を指定すると公開できます。
