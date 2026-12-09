"""Cisco Networking Academy (ITN / SRWE) コマンドリファレンス静的サイト生成スクリプト。

Python標準ライブラリのみを使用し、commands.json と template.html / style.css から
docs/ 配下に静的HTMLとCSSを一括出力する。
"""

from __future__ import annotations

import html
import json
import os
import shutil
from pathlib import Path
from typing import Any

# プロジェクトルートと入出力パス定義
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "commands.json"
TEMPLATE_FILE = BASE_DIR / "template.html"
STYLE_FILE = BASE_DIR / "style.css"
OUTPUT_DIR = BASE_DIR / "docs"

# 実行モードに対応するCSSクラス名マッピング
MODE_CLASS_MAP: dict[str, str] = {
    "User EXEC": "mode-user-exec",
    "Privileged EXEC": "mode-privileged-exec",
    "Global Config": "mode-global-config",
    "Interface Config": "mode-interface-config",
    "Line Config": "mode-line-config",
    "Router Config": "mode-router-config",
    "DHCP Config": "mode-dhcp-config",
    "VLAN Config": "mode-vlan-config",
}

# コピーボタン用のSVGアイコン
COPY_ICON_SVG = (
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>'
    '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>'
    "</svg>"
)

# 検索ボックス用の虫眼鏡SVGアイコン
SEARCH_ICON_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="11" cy="11" r="8"></circle>'
    '<line x1="21" y1="21" x2="16.65" y2="16.65"></line>'
    "</svg>"
)


def get_mode_class(mode: str) -> str:
    """実行モード名に対応するバッジ用CSSクラスを返す。"""
    return MODE_CLASS_MAP.get(mode, "mode-user-exec")


def module_filename(module_num: int) -> str:
    """モジュール番号を2桁ゼロ埋めのHTMLファイル名に変換する。"""
    return f"mod{module_num:02d}.html"


def render_template(template: str, context: dict[str, str]) -> str:
    """テンプレート文字列内のプレースホルダーを値で置換する。"""
    result = template
    for key, value in context.items():
        result = result.replace(f"{{{{{key}}}}}", value)
    return result


def render_code_block(label: str, code_text: str) -> str:
    """コピーボタン付きのコードブロックHTMLを生成する。"""
    escaped_label = html.escape(label)
    escaped_code = html.escape(code_text)
    return (
        '<div class="code-block">'
        '<div class="code-block-header">'
        f'<span class="code-block-label">{escaped_label}</span>'
        '<button type="button" class="copy-btn">'
        f'{COPY_ICON_SVG}<span class="copy-label">コピー</span>'
        "</button>"
        "</div>"
        f"<pre><code>{escaped_code}</code></pre>"
        "</div>"
    )


def render_command_card(cmd: dict[str, Any], card_id: str) -> str:
    """1つのコマンド定義からコマンドカードHTMLを生成する。"""
    command_name = str(cmd.get("command", ""))
    syntax = str(cmd.get("syntax", ""))
    mode = str(cmd.get("mode", "User EXEC"))
    prompt = str(cmd.get("prompt", ""))
    description = str(cmd.get("description", ""))
    example = str(cmd.get("example", ""))
    example_note = str(cmd.get("example_note", ""))
    parameters = cmd.get("parameters", [])
    tags = [str(t) for t in cmd.get("tags", [])]

    param_texts = [
        f"{p.get('name', '')} {p.get('desc', '')}"
        for p in parameters
        if isinstance(p, dict)
    ]

    # モジュール内検索で参照する検索対象文字列
    search_blob = " ".join(
        [command_name, syntax, mode, prompt, description, example, example_note, *param_texts, *tags]
    ).lower()
    mode_class = get_mode_class(mode)

    params_html = ""
    if parameters:
        items_html = "".join(
            '<div class="param-item">'
            f'<dt class="param-name">{html.escape(str(p.get("name", "")))}</dt>'
            f'<dd class="param-desc">{html.escape(str(p.get("desc", "")))}</dd>'
            "</div>"
            for p in parameters
            if isinstance(p, dict)
        )
        if items_html:
            params_html = (
                '<div class="param-section">'
                '<p class="param-section-title">パラメータ解説</p>'
                f'<dl class="param-list">{items_html}</dl>'
                "</div>"
            )

    note_html = ""
    if example_note:
        note_html = (
            '<div class="example-note">'
            '<span class="example-note-label">動作イメージ:</span>'
            f'{html.escape(example_note)}'
            "</div>"
        )

    tags_html = "".join(
        f'<button type="button" class="tag-chip" data-tag="{html.escape(tag)}">#{html.escape(tag)}</button>'
        for tag in tags
    )

    syntax_block = render_code_block("構文 (Syntax)", syntax)
    example_block = render_code_block("設定・確認例 (Example)", example)

    return (
        f'<article id="{html.escape(card_id)}" class="command-card" '
        f'data-mode="{html.escape(mode)}" data-search="{html.escape(search_blob)}">'
        '<div class="command-header">'
        '<div class="command-title-group">'
        f'<h2 class="command-name">{html.escape(command_name)}</h2>'
        f'<span class="prompt-badge" title="実行プロンプト例">{html.escape(prompt)}</span>'
        "</div>"
        '<div class="command-meta">'
        f'<span class="mode-badge {mode_class}">{html.escape(mode)}</span>'
        "</div>"
        "</div>"
        f'<p class="command-desc">{html.escape(description)}</p>'
        '<div class="code-blocks-grid">'
        f"{syntax_block}"
        f"{params_html}"
        f"{example_block}"
        "</div>"
        f"{note_html}"
        f'<div class="tag-list">{tags_html}</div>'
        "</article>"
    )


def render_module_nav(
    course_key: str,
    modules: list[dict[str, Any]],
    current_index: int,
) -> str:
    """同一コース内の前後モジュールおよびトップページへのナビゲーションHTMLを生成する。"""
    prev_mod = modules[current_index - 1] if current_index > 0 else None
    next_mod = modules[current_index + 1] if current_index < len(modules) - 1 else None

    if prev_mod:
        prev_num = int(prev_mod["module"])
        prev_title = html.escape(str(prev_mod.get("title_ja") or prev_mod.get("title", "")))
        prev_html = (
            f'<a href="{module_filename(prev_num)}" class="nav-card nav-card-prev">'
            '<span class="nav-dir">&larr; 前のモジュール</span>'
            f'<span class="nav-title">Module {prev_num}: {prev_title}</span>'
            "</a>"
        )
    else:
        prev_html = (
            '<div class="nav-card nav-card-prev is-disabled" aria-disabled="true">'
            '<span class="nav-dir">&larr; 前のモジュール</span>'
            '<span class="nav-title">最初のモジュールです</span>'
            "</div>"
        )

    home_html = (
        '<a href="../index.html" class="nav-card nav-card-home">'
        "コース・モジュール一覧へ"
        "</a>"
    )

    if next_mod:
        next_num = int(next_mod["module"])
        next_title = html.escape(str(next_mod.get("title_ja") or next_mod.get("title", "")))
        next_html = (
            f'<a href="{module_filename(next_num)}" class="nav-card nav-card-next">'
            '<span class="nav-dir">次のモジュール &rarr;</span>'
            f'<span class="nav-title">Module {next_num}: {next_title}</span>'
            "</a>"
        )
    else:
        next_html = (
            '<div class="nav-card nav-card-next is-disabled" aria-disabled="true">'
            '<span class="nav-dir">次のモジュール &rarr;</span>'
            '<span class="nav-title">最後のモジュールです</span>'
            "</div>"
        )

    return f'<nav class="module-nav" aria-label="前後モジュール移動">{prev_html}{home_html}{next_html}</nav>'


def build_module_page_script() -> str:
    """モジュール詳細ページ用のリアルタイム検索・フィルタリングJSを返す。"""
    return """<script>
    // モジュール内コマンドのリアルタイムフィルタリング
    (function () {
      var searchInput = document.getElementById('search-input');
      var clearBtn = document.getElementById('search-clear');
      var countEl = document.getElementById('result-count');
      var emptyEl = document.getElementById('empty-state');
      var cards = Array.prototype.slice.call(document.querySelectorAll('.command-card'));
      var modeButtons = Array.prototype.slice.call(document.querySelectorAll('.filter-pill'));
      var activeMode = 'all';

      function applyFilter() {
        var query = (searchInput ? searchInput.value : '').trim().toLowerCase();
        var terms = query ? query.split(/\\s+/) : [];
        var visibleCount = 0;

        if (clearBtn) {
          clearBtn.classList.toggle('is-visible', query.length > 0);
        }

        cards.forEach(function (card) {
          var cardMode = card.getAttribute('data-mode') || '';
          var searchBlob = card.getAttribute('data-search') || '';
          var modeMatch = activeMode === 'all' || cardMode === activeMode;
          var textMatch = terms.every(function (term) {
            return searchBlob.indexOf(term) !== -1;
          });
          var show = modeMatch && textMatch;
          card.style.display = show ? '' : 'none';
          if (show) visibleCount += 1;
        });

        if (countEl) {
          countEl.textContent = visibleCount + ' / ' + cards.length + ' 件表示';
        }
        if (emptyEl) {
          emptyEl.classList.toggle('is-visible', visibleCount === 0);
        }
      }

      if (searchInput) {
        searchInput.addEventListener('input', applyFilter);
      }

      if (clearBtn && searchInput) {
        clearBtn.addEventListener('click', function () {
          searchInput.value = '';
          searchInput.focus();
          applyFilter();
        });
      }

      modeButtons.forEach(function (btn) {
        btn.addEventListener('click', function () {
          activeMode = btn.getAttribute('data-filter-mode') || 'all';
          modeButtons.forEach(function (b) {
            b.classList.toggle('is-active', b === btn);
          });
          applyFilter();
        });
      });

      // タグクリックで検索ボックスに反映
      document.addEventListener('click', function (e) {
        var chip = e.target.closest('.tag-chip');
        if (!chip || !searchInput) return;
        searchInput.value = chip.getAttribute('data-tag') || '';
        applyFilter();
        searchInput.focus();
      });

      applyFilter();
    })();
  </script>"""


def build_module_page(
    template: str,
    site_title: str,
    course_key: str,
    course_data: dict[str, Any],
    modules: list[dict[str, Any]],
    mod_index: int,
) -> str:
    """1モジュール分のHTMLページ文字列を構築する。"""
    mod = modules[mod_index]
    mod_num = int(mod["module"])
    course_code = str(course_data.get("code", course_key.upper()))
    course_name = str(course_data.get("name", ""))
    mod_title = str(mod.get("title", ""))
    mod_title_ja = str(mod.get("title_ja", ""))
    mod_summary = str(mod.get("summary", ""))
    commands: list[dict[str, Any]] = mod.get("commands", [])

    # モジュール内で使用されている実行モードの一覧（定義順を保持）
    present_modes = [
        mode_name
        for mode_name in MODE_CLASS_MAP
        if any(cmd.get("mode") == mode_name for cmd in commands)
    ]

    mode_pills_html = '<button type="button" class="filter-pill is-active" data-filter-mode="all">すべて</button>'
    for mode_name in present_modes:
        mode_pills_html += (
            f'<button type="button" class="filter-pill" data-filter-mode="{html.escape(mode_name)}">'
            f"{html.escape(mode_name)}</button>"
        )

    cards_html = "".join(
        render_command_card(cmd, f"cmd-{idx + 1}")
        for idx, cmd in enumerate(commands)
    )

    nav_html = render_module_nav(course_key, modules, mod_index)

    main_content = (
        '<nav class="breadcrumb" aria-label="パンくずリスト">'
        '<a href="../index.html">トップ</a>'
        '<span class="breadcrumb-sep">/</span>'
        f'<a href="../index.html#course-{html.escape(course_key)}">{html.escape(course_code)}</a>'
        '<span class="breadcrumb-sep">/</span>'
        f"<span>Module {mod_num:02d}</span>"
        "</nav>"
        '<section class="page-hero">'
        '<div class="hero-badges">'
        f'<span class="course-badge course-{html.escape(course_key)}">{html.escape(course_code)}</span>'
        f'<span class="module-num-badge">Module {mod_num:02d} / {html.escape(course_name)}</span>'
        "</div>"
        f"<h1>{html.escape(mod_title)}</h1>"
        f'<p class="hero-subtitle">{html.escape(mod_title_ja)}</p>'
        f'<p class="hero-desc">{html.escape(mod_summary)}</p>'
        "</section>"
        '<section class="search-panel" aria-label="モジュール内コマンド検索">'
        '<div class="search-row">'
        '<div class="search-input-wrap">'
        f'<span class="search-icon">{SEARCH_ICON_SVG}</span>'
        '<input type="search" id="search-input" class="search-input" '
        'placeholder="モジュール内を検索（コマンド名・構文・解説・タグ）..." autocomplete="off">'
        '<button type="button" id="search-clear" class="search-clear" aria-label="検索語をクリア">&times;</button>'
        "</div>"
        f'<span id="result-count" class="result-count">{len(commands)} / {len(commands)} 件表示</span>'
        "</div>"
        f'<div class="filter-pills" role="group" aria-label="実行モード絞り込み">{mode_pills_html}</div>'
        "</section>"
        f'<section class="commands-list" aria-label="コマンド一覧">{cards_html}</section>'
        '<div id="empty-state" class="empty-state">'
        "<p>条件に一致するコマンドが見つかりませんでした。</p>"
        "</div>"
        f"{nav_html}"
    )

    header_nav = (
        '<a href="../index.html" class="header-link">トップ一覧</a>'
        f'<a href="../index.html#course-{html.escape(course_key)}" class="header-link is-active">{html.escape(course_code)}</a>'
    )

    return render_template(
        template,
        {
            "PAGE_TITLE": f"{html.escape(course_code)} Module {mod_num:02d}: {html.escape(mod_title)} | {html.escape(site_title)}",
            "META_DESCRIPTION": html.escape(mod_summary or mod_title_ja),
            "CSS_PATH": "../style.css",
            "HOME_PATH": "../index.html",
            "SITE_TITLE": html.escape(site_title),
            "HEADER_NAV": header_nav,
            "MAIN_CONTENT": main_content,
            "PAGE_SCRIPT": build_module_page_script(),
        },
    )


def build_index_page_script(search_index: list[dict[str, Any]]) -> str:
    """トップページ用の全モジュール横断インクリメンタル検索JSを返す。"""
    # </script> 閉じタグによるスクリプト破壊を防止して埋め込む
    index_json = json.dumps(search_index, ensure_ascii=False).replace("</", "<\\/")
    mode_map_json = json.dumps(MODE_CLASS_MAP, ensure_ascii=False).replace("</", "<\\/")
    copy_svg_json = json.dumps(COPY_ICON_SVG, ensure_ascii=False).replace("</", "<\\/")

    return f"""<script>
    // 全モジュール横断インクリメンタル検索
    (function () {{
      var SEARCH_INDEX = {index_json};
      var MODE_CLASS_MAP = {mode_map_json};
      var COPY_SVG = {copy_svg_json};

      var searchInput = document.getElementById('search-input');
      var clearBtn = document.getElementById('search-clear');
      var countEl = document.getElementById('result-count');
      var resultsSection = document.getElementById('search-results-section');
      var resultsList = document.getElementById('search-results-list');
      var emptyEl = document.getElementById('search-empty-state');
      var coursePills = Array.prototype.slice.call(document.querySelectorAll('[data-filter-course]'));
      var modePills = Array.prototype.slice.call(document.querySelectorAll('[data-filter-mode]'));

      var activeCourse = 'all';
      var activeMode = 'all';

      function escapeHtml(str) {{
        return String(str)
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;')
          .replace(/"/g, '&quot;')
          .replace(/'/g, '&#39;');
      }}

      function renderResultCard(item) {{
        var modeClass = MODE_CLASS_MAP[item.mode] || 'mode-user-exec';
        var tagsHtml = (item.tags || []).map(function (t) {{
          return '<button type="button" class="tag-chip" data-tag="' + escapeHtml(t) + '">#' + escapeHtml(t) + '</button>';
        }}).join('');

        var paramsHtml = '';
        if (item.parameters && item.parameters.length > 0) {{
          var itemsHtml = item.parameters.map(function (p) {{
            return (
              '<div class="param-item">' +
                '<dt class="param-name">' + escapeHtml(p.name || '') + '</dt>' +
                '<dd class="param-desc">' + escapeHtml(p.desc || '') + '</dd>' +
              '</div>'
            );
          }}).join('');
          paramsHtml = (
            '<div class="param-section">' +
              '<p class="param-section-title">パラメータ解説</p>' +
              '<dl class="param-list">' + itemsHtml + '</dl>' +
            '</div>'
          );
        }}

        var noteHtml = '';
        if (item.example_note) {{
          noteHtml = (
            '<div class="example-note">' +
              '<span class="example-note-label">動作イメージ:</span>' +
              escapeHtml(item.example_note) +
            '</div>'
          );
        }}

        return (
          '<article class="command-card">' +
            '<div class="command-header">' +
              '<div class="command-title-group">' +
                '<h3 class="command-name">' + escapeHtml(item.command) + '</h3>' +
                '<span class="prompt-badge">' + escapeHtml(item.prompt) + '</span>' +
              '</div>' +
              '<div class="command-meta">' +
                '<span class="course-badge course-' + escapeHtml(item.course_key) + '">' + escapeHtml(item.course_code) + '</span>' +
                '<a href="' + escapeHtml(item.url) + '" class="module-jump-link">Module ' + escapeHtml(item.module_pad) + ' を開く &rarr;</a>' +
                '<span class="mode-badge ' + modeClass + '">' + escapeHtml(item.mode) + '</span>' +
              '</div>' +
            '</div>' +
            '<p class="command-desc">' + escapeHtml(item.description) + '</p>' +
            '<div class="code-blocks-grid">' +
              '<div class="code-block">' +
                '<div class="code-block-header">' +
                  '<span class="code-block-label">構文 (Syntax)</span>' +
                  '<button type="button" class="copy-btn">' + COPY_SVG + '<span class="copy-label">コピー</span></button>' +
                '</div>' +
                '<pre><code>' + escapeHtml(item.syntax) + '</code></pre>' +
              '</div>' +
              paramsHtml +
              '<div class="code-block">' +
                '<div class="code-block-header">' +
                  '<span class="code-block-label">設定・確認例 (Example)</span>' +
                  '<button type="button" class="copy-btn">' + COPY_SVG + '<span class="copy-label">コピー</span></button>' +
                '</div>' +
                '<pre><code>' + escapeHtml(item.example) + '</code></pre>' +
              '</div>' +
            '</div>' +
            noteHtml +
            '<div class="tag-list">' + tagsHtml + '</div>' +
          '</article>'
        );
      }}

      function runSearch() {{
        var query = (searchInput ? searchInput.value : '').trim().toLowerCase();
        var terms = query ? query.split(/\\s+/) : [];
        var isFiltering = query.length > 0 || activeCourse !== 'all' || activeMode !== 'all';

        if (clearBtn) {{
          clearBtn.classList.toggle('is-visible', query.length > 0);
        }}

        if (!isFiltering) {{
          resultsSection.style.display = 'none';
          resultsList.innerHTML = '';
          emptyEl.classList.remove('is-visible');
          if (countEl) {{
            countEl.textContent = '全 ' + SEARCH_INDEX.length + ' コマンド収録';
          }}
          return;
        }}

        var matches = SEARCH_INDEX.filter(function (item) {{
          if (activeCourse !== 'all' && item.course_key !== activeCourse) return false;
          if (activeMode !== 'all' && item.mode !== activeMode) return false;
          return terms.every(function (term) {{
            return item.search_blob.indexOf(term) !== -1;
          }});
        }});

        resultsSection.style.display = 'block';
        if (countEl) {{
          countEl.textContent = matches.length + ' / ' + SEARCH_INDEX.length + ' 件ヒット';
        }}

        if (matches.length === 0) {{
          resultsList.innerHTML = '';
          emptyEl.classList.add('is-visible');
        }} else {{
          emptyEl.classList.remove('is-visible');
          resultsList.innerHTML = matches.map(renderResultCard).join('');
        }}
      }}

      if (searchInput) {{
        searchInput.addEventListener('input', runSearch);
      }}

      if (clearBtn && searchInput) {{
        clearBtn.addEventListener('click', function () {{
          searchInput.value = '';
          searchInput.focus();
          runSearch();
        }});
      }}

      coursePills.forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          activeCourse = btn.getAttribute('data-filter-course') || 'all';
          coursePills.forEach(function (b) {{
            b.classList.toggle('is-active', b === btn);
          }});
          runSearch();
        }});
      }});

      modePills.forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          activeMode = btn.getAttribute('data-filter-mode') || 'all';
          modePills.forEach(function (b) {{
            b.classList.toggle('is-active', b === btn);
          }});
          runSearch();
        }});
      }});

      document.addEventListener('click', function (e) {{
        var chip = e.target.closest('.tag-chip');
        if (!chip || !searchInput) return;
        searchInput.value = chip.getAttribute('data-tag') || '';
        runSearch();
        searchInput.focus();
      }});

      runSearch();
    }})();
  </script>"""


def build_index_page(
    template: str,
    data: dict[str, Any],
    search_index: list[dict[str, Any]],
) -> str:
    """コース別モジュール一覧と横断検索を備えたトップページHTMLを構築する。"""
    site_title = str(data.get("site_title", "Cisco NetAcad コマンドリファレンス"))
    site_description = str(data.get("site_description", ""))
    courses: dict[str, Any] = data.get("courses", {})

    # 全データ内で使用されているモード一覧を収集
    present_modes = [
        mode_name
        for mode_name in MODE_CLASS_MAP
        if any(item["mode"] == mode_name for item in search_index)
    ]

    course_pills_html = '<button type="button" class="filter-pill is-active" data-filter-course="all">全コース</button>'
    for course_key, course_data in courses.items():
        code = html.escape(str(course_data.get("code", course_key.upper())))
        course_pills_html += (
            f'<button type="button" class="filter-pill" data-filter-course="{html.escape(course_key)}">'
            f"{code}</button>"
        )

    mode_pills_html = '<button type="button" class="filter-pill is-active" data-filter-mode="all">全モード</button>'
    for mode_name in present_modes:
        mode_pills_html += (
            f'<button type="button" class="filter-pill" data-filter-mode="{html.escape(mode_name)}">'
            f"{html.escape(mode_name)}</button>"
        )

    # コース別モジュール一覧HTMLを生成
    course_sections_html = ""
    header_nav_links = ""
    for course_key, course_data in courses.items():
        code = str(course_data.get("code", course_key.upper()))
        name = str(course_data.get("name", ""))
        desc = str(course_data.get("description", ""))
        modules = sorted(course_data.get("modules", []), key=lambda m: int(m["module"]))

        header_nav_links += f'<a href="#course-{html.escape(course_key)}" class="header-link">{html.escape(code)}</a>'

        cards = ""
        for mod in modules:
            mod_num = int(mod["module"])
            mod_title = str(mod.get("title", ""))
            mod_title_ja = str(mod.get("title_ja", ""))
            mod_summary = str(mod.get("summary", ""))
            cmd_count = len(mod.get("commands", []))
            href = f"{course_key}/{module_filename(mod_num)}"
            cards += (
                f'<a href="{html.escape(href)}" class="module-card">'
                '<div class="module-card-top">'
                f'<span class="module-num-badge">Module {mod_num:02d}</span>'
                f'<span class="module-card-count">{cmd_count} コマンド</span>'
                "</div>"
                f'<h3 class="module-card-title">{html.escape(mod_title)}</h3>'
                f'<p class="module-card-title-ja">{html.escape(mod_title_ja)}</p>'
                f'<p class="module-card-summary">{html.escape(mod_summary)}</p>'
                "</a>"
            )

        course_sections_html += (
            f'<section id="course-{html.escape(course_key)}" class="course-section">'
            '<div class="course-header">'
            f'<span class="course-badge course-{html.escape(course_key)}">{html.escape(code)}</span>'
            f"<h2>{html.escape(name)}</h2>"
            "</div>"
            f'<p class="course-desc">{html.escape(desc)}</p>'
            f'<div class="module-grid">{cards}</div>'
            "</section>"
        )

    main_content = (
        '<section class="page-hero">'
        '<div class="hero-badges">'
        '<span class="course-badge course-itn">ITN</span>'
        '<span class="course-badge course-srwe">SRWE</span>'
        f'<span class="module-num-badge">全 {len(search_index)} コマンド収録</span>'
        "</div>"
        f"<h1>{html.escape(site_title)}</h1>"
        f'<p class="hero-desc">{html.escape(site_description)}</p>'
        "</section>"
        '<section class="search-panel" aria-label="全モジュール横断コマンド検索">'
        '<div class="search-row">'
        '<div class="search-input-wrap">'
        f'<span class="search-icon">{SEARCH_ICON_SVG}</span>'
        '<input type="search" id="search-input" class="search-input" '
        'placeholder="全モジュール横断検索（例: ip address, ssh, vlan, パスワード）..." autocomplete="off">'
        '<button type="button" id="search-clear" class="search-clear" aria-label="検索語をクリア">&times;</button>'
        "</div>"
        f'<span id="result-count" class="result-count">全 {len(search_index)} コマンド収録</span>'
        "</div>"
        f'<div class="filter-pills" role="group" aria-label="コース絞り込み">{course_pills_html}</div>'
        f'<div class="filter-pills" role="group" aria-label="実行モード絞り込み">{mode_pills_html}</div>'
        '<p class="search-hint">キーワード入力、またはコース・実行モードの選択で全モジュールを横断検索できます。</p>'
        "</section>"
        '<section id="search-results-section" class="search-results-section" style="display: none;" aria-label="横断検索結果">'
        '<div id="search-results-list" class="commands-list"></div>'
        '<div id="search-empty-state" class="empty-state">'
        "<p>条件に一致するコマンドが見つかりませんでした。</p>"
        "</div>"
        "</section>"
        f"{course_sections_html}"
    )

    return render_template(
        template,
        {
            "PAGE_TITLE": html.escape(site_title),
            "META_DESCRIPTION": html.escape(site_description),
            "CSS_PATH": "style.css",
            "HOME_PATH": "index.html",
            "SITE_TITLE": html.escape(site_title),
            "HEADER_NAV": header_nav_links,
            "MAIN_CONTENT": main_content,
            "PAGE_SCRIPT": build_index_page_script(search_index),
        },
    )


def build_site() -> None:
    """commands.json を読み込み、docs/ 配下へ静的サイト一式を生成する。"""
    with DATA_FILE.open("r", encoding="utf-8") as f:
        data: dict[str, Any] = json.load(f)

    with TEMPLATE_FILE.open("r", encoding="utf-8") as f:
        template = f.read()

    site_title = str(data.get("site_title", "Cisco NetAcad コマンドリファレンス"))
    courses: dict[str, Any] = data.get("courses", {})

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    shutil.copy2(STYLE_FILE, OUTPUT_DIR / "style.css")

    search_index: list[dict[str, Any]] = []
    generated_files: list[Path] = [OUTPUT_DIR / "style.css"]

    for course_key, course_data in courses.items():
        course_dir = OUTPUT_DIR / course_key
        os.makedirs(course_dir, exist_ok=True)
        # 古いモジュールHTMLが残らないよう既存のHTMLファイルのみ削除する（OneDrive等のフォルダロック回避）
        for old_file in course_dir.glob("*.html"):
            old_file.unlink()

        course_code = str(course_data.get("code", course_key.upper()))
        modules = sorted(course_data.get("modules", []), key=lambda m: int(m["module"]))

        for idx, mod in enumerate(modules):
            mod_num = int(mod["module"])
            mod_pad = f"{mod_num:02d}"
            filename = module_filename(mod_num)
            out_path = course_dir / filename

            page_html = build_module_page(
                template=template,
                site_title=site_title,
                course_key=course_key,
                course_data=course_data,
                modules=modules,
                mod_index=idx,
            )
            out_path.write_text(page_html, encoding="utf-8")
            generated_files.append(out_path)

            # トップページ横断検索用のインデックスデータを蓄積
            mod_title = str(mod.get("title", ""))
            mod_title_ja = str(mod.get("title_ja", ""))
            for cmd_idx, cmd in enumerate(mod.get("commands", [])):
                cmd_name = str(cmd.get("command", ""))
                syntax = str(cmd.get("syntax", ""))
                mode = str(cmd.get("mode", "User EXEC"))
                prompt = str(cmd.get("prompt", ""))
                description = str(cmd.get("description", ""))
                example = str(cmd.get("example", ""))
                example_note = str(cmd.get("example_note", ""))
                parameters = [
                    {"name": str(p.get("name", "")), "desc": str(p.get("desc", ""))}
                    for p in cmd.get("parameters", [])
                    if isinstance(p, dict)
                ]
                tags = [str(t) for t in cmd.get("tags", [])]

                param_texts = [f"{p['name']} {p['desc']}" for p in parameters]
                search_blob = " ".join(
                    [
                        course_code,
                        mod_title,
                        mod_title_ja,
                        cmd_name,
                        syntax,
                        mode,
                        prompt,
                        description,
                        example,
                        example_note,
                        *param_texts,
                        *tags,
                    ]
                ).lower()

                search_index.append(
                    {
                        "course_key": course_key,
                        "course_code": course_code,
                        "module_num": mod_num,
                        "module_pad": mod_pad,
                        "url": f"{course_key}/{filename}#cmd-{cmd_idx + 1}",
                        "command": cmd_name,
                        "syntax": syntax,
                        "mode": mode,
                        "prompt": prompt,
                        "description": description,
                        "example": example,
                        "example_note": example_note,
                        "parameters": parameters,
                        "tags": tags,
                        "search_blob": search_blob,
                    }
                )

    index_html = build_index_page(template=template, data=data, search_index=search_index)
    index_path = OUTPUT_DIR / "index.html"
    index_path.write_text(index_html, encoding="utf-8")
    generated_files.append(index_path)

    print(f"ビルド完了: {len(generated_files)} ファイルを出力しました ({len(search_index)} コマンド)")
    for path in generated_files:
        print(f"  - {path.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    build_site()
