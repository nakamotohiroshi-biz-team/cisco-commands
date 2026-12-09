# Cisco NetAcad コマンドリファレンス サイト仕様書

## 1. 概要

本プロジェクトは、Cisco Networking Academy（ITN および SRWE）のモジュール別 Cisco IOS コマンドリファレンスを、静的HTMLサイトとして一括生成するシステムです。

- 外部ライブラリ・CDNに一切依存しない構成（素の HTML / CSS / JavaScript および Python 標準ライブラリのみ）
- オフライン環境（`file://` プロトコル直接閲覧）および GitHub Pages 等の静的ホスティングの双方でそのまま動作
- コマンドデータ（`commands.json`）を編集してビルドスクリプト（`build.py`）を実行するだけで全ページを再生成可能

---

## 2. ディレクトリ・ファイル構成

```text
cisco-commands/
├── SPEC.md             # 本仕様書
├── commands.json       # コース・モジュール・コマンド定義データ
├── template.html       # 全ページ共通のHTML5シェルテンプレート
├── style.css           # 共通スタイルシート（ライト/ダーク両対応）
├── build.py            # 静的HTML/CSS生成スクリプト
└── docs/               # 自動生成される静的サイト公開ディレクトリ
    ├── index.html      # トップページ（コース別一覧＋全モジュール横断検索）
    ├── style.css       # style.css のコピー
    ├── itn/
    │   └── modXX.html  # ITN モジュール詳細ページ（XXは2桁ゼロ埋め）
    └── srwe/
        └── modXX.html  # SRWE モジュール詳細ページ（XXは2桁ゼロ埋め）
```

---

## 3. 動作環境・技術スタック

- ビルド環境：Python 3（標準ライブラリ `html`, `json`, `os`, `shutil`, `pathlib`, `typing` のみ使用）
- フロントエンド：HTML5 / CSS3（CSSカスタムプロパティ、Grid、Flexbox）/ Vanilla JavaScript（ES5互換構文、イベント委譲使用）
- 外部通信：なし（フォント、アイコンSVG、検索インデックス、スクリプトすべてがローカル完結）

---

## 4. データ仕様（`commands.json`）

### 4.1 全体スキーマ

```json
{
  "site_title": "サイトタイトル文字列",
  "site_description": "サイト説明文",
  "courses": {
    "<course_key>": {
      "code": "コース略称（ITN / SRWE）",
      "name": "コース正式名",
      "description": "コース概要説明",
      "modules": [
        {
          "module": 2,
          "title": "英語モジュールタイトル",
          "title_ja": "日本語モジュールタイトル",
          "summary": "モジュール概要",
          "commands": [ ... ]
        }
      ]
    }
  }
}
```

### 4.2 コマンドオブジェクトのキー定義

| キー名 | 必須 | 型 | 内容 |
| --- | --- | --- | --- |
| `command` | 必須 | string | コマンド名（見出し表示用） |
| `syntax` | 必須 | string | コマンド構文（`<...>`、`[...]`、`{...}` 等を含む） |
| `mode` | 必須 | string | 実行モード（下記8種類のいずれか） |
| `prompt` | 必須 | string | プロンプト例（例：`Router(config-if)#`） |
| `description` | 必須 | string | コマンドの役割・仕様の技術解説（日本語） |
| `example` | 必須 | string | 実際の設定・確認例（`\n` による複数行可） |
| `tags` | 必須 | string[] | 検索・タグクリック用のキーワード配列 |
| `parameters` | 任意 | object[] | パラメータ解説リスト（`{"name": "パラメータ表記", "desc": "説明"}`） |
| `example_note` | 任意 | string | 設定・確認例の具体的な動作イメージ解説 |

### 4.3 実行モードとバッジCSSクラス対応（`MODE_CLASS_MAP`）

| `mode` の値 | CSSクラス | 用途の例 |
| --- | --- | --- |
| `User EXEC` | `mode-user-exec` | ユーザーEXECモード / ホスト端末コマンド |
| `Privileged EXEC` | `mode-privileged-exec` | 特権EXECモード（`show`, `copy`, `debug` 等） |
| `Global Config` | `mode-global-config` | グローバルコンフィギュレーションモード |
| `Interface Config` | `mode-interface-config` | インターフェース / サブインターフェース設定モード |
| `Line Config` | `mode-line-config` | コンソール / VTYライン設定モード |
| `Router Config` | `mode-router-config` | ルーティングプロトコル設定モード |
| `DHCP Config` | `mode-dhcp-config` | DHCPv4 / DHCPv6プール設定モード |
| `VLAN Config` | `mode-vlan-config` | VLANデータベース設定モード |

未定義の値が指定された場合、`get_mode_class()` はデフォルトとして `mode-user-exec` にフォールバックします。

---

## 5. 静的サイト生成仕様（`build.py`）

### 5.1 テンプレート置換

`template.html` 内の以下プレースホルダーを置換して各HTMLを生成します。

- `{{PAGE_TITLE}}`：`<title>` に設定するページタイトル
- `{{META_DESCRIPTION}}`：`<meta name="description">` の内容
- `{{CSS_PATH}}`：`style.css` への相対パス（トップは `style.css`、モジュールページは `../style.css`）
- `{{HOME_PATH}}`：トップページへの相対パス（`index.html` または `../index.html`）
- `{{SITE_TITLE}}`：ヘッダーに表示するサイト名
- `{{HEADER_NAV}}`：ヘッダー右側のナビゲーションリンク群
- `{{MAIN_CONTENT}}`：ページ本文HTML
- `{{PAGE_SCRIPT}}`：ページ固有のインライン `<script>`（検索ロジック等）

### 5.2 ページ出力ルールと安全性

1. モジュールファイル命名
   - `module_filename(module_num)` により `mod{module_num:02d}.html`（例：`mod02.html`）として出力します。
2. コース内モジュールソートと前後ナビゲーション
   - 各コースの `modules` は `int(m["module"])` 昇順でソートされます。
   - `render_module_nav()` により、同一コース内の前のモジュールへのリンク、トップ一覧リンク、次のモジュールへのリンクを生成します。先頭/末尾では `.is-disabled` の無効カードを表示します。
3. エスケープ処理
   - すべての文字列データは `html.escape()` でHTMLエスケープされ、`<ip-address>` 等の構文記号がHTMLタグとして誤解釈されるのを防ぎます。
   - `index.html` の `<script>` に埋め込むJSONデータは `json.dumps(..., ensure_ascii=False).replace("</", "<\\/")` によりスクリプト閉じタグ混入を防止します。
4. 出力ディレクトリの更新方式
   - `docs/style.css` は `shutil.copy2` で上書きコピーします。
   - 各コースディレクトリ（`docs/itn/`, `docs/srwe/`）はディレクトリ自体は削除せず、既存の `*.html` ファイルのみを `unlink()` で削除してから再生成します（OneDrive同期フォルダ等でのフォルダロックによる `PermissionError` を回避するため）。

---

## 6. 画面・フロントエンド機能仕様

### 6.1 共通機能（`template.html`）

- カラーテーマ切替
  - `<head>` 内の即時実行スクリプトで `localStorage` の `cisco-ref-theme`（未保存時はOSの `prefers-color-scheme: dark` 判定）を読み取り、`document.documentElement` に `data-theme="light"` または `"dark"` を付与して描画時のちらつきを防止します。
  - `#theme-toggle` ボタン押下でテーマをトグルし、`localStorage` に保存します。
- ワンクリックコピー機能
  - `document` に対するクリックイベント委譲で `.copy-btn` を検知し、同 `.code-block` 内の `<code>`（または `data-copy` 属性値）をコピーします。
  - `navigator.clipboard && window.isSecureContext` が利用可能な場合は Clipboard API を使用し、`file://` 等では一時 `<textarea>` と `document.execCommand('copy')` にフォールバックします。
  - コピー成功時は `.is-copied` クラスを付与してボタン表示を「コピー完了!」に変更し、`1800ms` 後に元の表記へ戻します。
- キーボードショートカット
  - 入力欄（`INPUT` / `TEXTAREA`）以外にフォーカスがある状態で `/` キーを押下すると、`#search-input` へフォーカス移動します。

### 6.2 トップページ（`docs/index.html`）

- コース別モジュール一覧
  - `ITN` / `SRWE` の各コースセクションに、モジュール番号・収録コマンド数・英語タイトル・日本語タイトル・概要を含むカードリンクをグリッド表示します。
- 全モジュール横断インクリメンタル検索
  - ビルド時に全コマンドの検索インデックス配列 `SEARCH_INDEX` をHTML内に直接埋め込みます。
  - 検索テキストボックス入力（スペース区切りによる全キーワードAND検索、対象：`search_blob`）、コース絞り込みボタン（`all` / `itn` / `srwe`）、実行モード絞り込みボタンのいずれかが指定された場合、`#search-results-section` に該当コマンドカード（コースバッジ・`Module XX を開く` アンカーリンク `#cmd-N`・コピーボタン・パラメータ解説・動作イメージ・タグ付き）を動的描画します。
  - タグチップ（`.tag-chip`）クリックでそのタグ文字列を検索欄へ反映します。

### 6.3 モジュール詳細ページ（`docs/<course>/modXX.html`）

- パンくずリスト（トップ / コース / Module XX）およびモジュール概要ヒーローヘッダー
- モジュール内リアルタイムフィルタリング
  - `#search-input` によるスペース区切りAND検索（各 `.command-card` の `data-search` 属性を参照）
  - 当該モジュール内に存在する実行モードのみを抽出したフィルタピル群（`すべて` ＋各モード）
  - タグチップクリックによる検索語反映、一致件数表示（`X / Y 件表示`）、0件時の `#empty-state` 表示
- 各コマンドカードには `#cmd-1`, `#cmd-2`, ... のアンカーIDが付与され、CSSの `:target` 擬似クラスでハイライトされます。

### 6.4 レスポンシブ仕様（`style.css`）

- 最大コンテンツ幅：`1100px`（`20px` 左右パディング）
- `@media (max-width: 768px)`：コンテナ余白縮小（`14px`）、前後モジュールナビゲーションを1カラム縦積み、テーマボタン文字ラベル非表示
- `@media (max-width: 640px)`：パラメータ解説行（`.param-item`）を2カラムグリッドから1カラム縦積みに変更
- コードブロック（`<pre>`）は `overflow-x: auto` により横長コマンドでもレイアウト崩れを防止します。

---

## 7. 収録モジュール・コマンド構成（現行バージョン）

合計：19モジュール / 130コマンド（パラメータ解説 127項目）

### ITN（Introduction to Networks）：6モジュール / 44コマンド

- Module 02（`docs/itn/mod02.html`）：スイッチとエンドデバイスの基本設定（14コマンド）
- Module 07（`docs/itn/mod07.html`）：イーサネットスイッチング（2コマンド）
- Module 10（`docs/itn/mod10.html`）：ルータの基本設定（11コマンド）
- Module 11（`docs/itn/mod11.html`）：IPv4アドレッシング（5コマンド）
- Module 12（`docs/itn/mod12.html`）：IPv6アドレッシング（3コマンド）
- Module 16（`docs/itn/mod16.html`）：ネットワークセキュリティの基礎（9コマンド）

### SRWE（Switching, Routing, and Wireless Essentials）：13モジュール / 86コマンド

- Module 01（`docs/srwe/mod01.html`）：デバイスの基本設定（7コマンド）
- Module 03（`docs/srwe/mod03.html`）：VLAN（12コマンド）
- Module 04（`docs/srwe/mod04.html`）：VLAN間ルーティング（4コマンド）
- Module 05（`docs/srwe/mod05.html`）：STPの概念（6コマンド）
- Module 06（`docs/srwe/mod06.html`）：EtherChannel（5コマンド）
- Module 07（`docs/srwe/mod07.html`）：DHCPv4（10コマンド）
- Module 08（`docs/srwe/mod08.html`）：SLAACとDHCPv6（9コマンド）
- Module 09（`docs/srwe/mod09.html`）：FHRPの概念（HSRP）（6コマンド）
- Module 10（`docs/srwe/mod10.html`）：LANセキュリティの概念（7コマンド）
- Module 11（`docs/srwe/mod11.html`）：スイッチセキュリティの設定（11コマンド）
- Module 14（`docs/srwe/mod14.html`）：ルーティングの概念（3コマンド）
- Module 15（`docs/srwe/mod15.html`）：IPスタティックルーティング（4コマンド）
- Module 16（`docs/srwe/mod16.html`）：スタティックルートとデフォルトルートのトラブルシューティング（2コマンド）

---

## 8. 運用手順（更新・ビルド・プレビュー・公開）

1. データ編集
   - `commands.json` にモジュールやコマンドを追記・修正します。
2. 静的サイトの生成
   - プロジェクトルートで以下を実行し、`docs/` 配下を再生成します。
     ```powershell
     python build.py
     ```
3. ローカルプレビュー
   - ブラウザで `docs/index.html` を直接開くか、以下のコマンドで簡易HTTPサーバーを起動し `http://localhost:8000` で確認します。
     ```powershell
     python -m http.server -d docs 8000
     ```
4. GitHub Pages 公開
   - GitHub リポジトリの Settings > Pages にて、Source を `Deploy from a branch`、公開ディレクトリを `/docs` に設定することでそのまま公開できます。
