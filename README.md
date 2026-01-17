# TermLog for OpenCode

OpenCodeのAIチャットセッションをMarkdown形式で保存・要約するツール

## 概要

OpenCodeとの会話を抽出し、要約してObsidianに保存する。コマンドやシステム出力は除外し、**会話部分のみ**を構造化して保存。SQLiteデータベースから直接セッションを読み取ることも可能。

## 対象AIツール

- OpenCode (`opencode`) - メイン対象
- Claude CLI (`claude`) - レガシーサポート

## 機能要件

### コア機能

1. **セッションログ取得**
   - `script`コマンドまたはtmuxログから取得
   - ターミナル出力全体をキャプチャ

2. **会話抽出**
   - User/Assistant発言のみ抽出
   - コマンド、システム出力、プロンプトを除外
   - ツール別パーサーで対応

3. **AI要約**
   - 抽出した会話をローカルLLMで要約
   - 長い会話はチャンク分割 → 階層的要約

4. **Markdown保存**
   - 要約 + 会話ログをMarkdown形式で保存
   - Obsidianに直接保存（Local REST API）

### 抽出ロジック

各AIツールの出力フォーマットに対応したパーサー：

| ツール | User発言の識別 | Assistant発言の識別 |
|--------|---------------|-------------------|
| Claude CLI | `You:` or `>` | 応答ブロック |
| OpenCode | `❯` プロンプト後 | AIの応答部分 |

※ ツールごとに出力形式が異なるため、パーサーを個別実装

## 保存テンプレート

```markdown
---
source: {{tool_name}}
date: {{date}}
session_id: {{session_id}}
tags: [terminal-chat, {{tool_name}}]
---

# {{title}}

## 要約

{{summary}}

## 会話ログ

{{conversation}}
```

## 技術スタック

- **言語**: Python or Node.js
- **ログ取得**: `script`コマンド / tmux `pipe-pane`
- **要約生成**: ローカルLLM（Ollama等）
- **Obsidian連携**: Obsidian Local REST API

### 保存先

- **Obsidian Vault内**: `Apps/Tools/TermLog/logs/`
- ※ 将来的に変更の可能性あり

## 使用フロー

### 方法1: データベースから直接読み取り（推奨）

```bash
# OpenCodeのデータベースから最新セッションを自動取得
$ python src/main.py --from-db

# 出力ファイルを指定
$ python src/main.py --from-db -o session.md

# 要約なしで出力
$ python src/main.py --from-db --no-summary -o session.md
```

### 方法2: ログファイルから読み取り

```
1. ターミナルセッション開始時にログ記録を開始
   $ script -q session.log  # または tmux logging

2. OpenCodeとの会話を実行
   $ opencode
   > こんにちは...

3. セッション終了後、TermLogを実行
   $ python src/main.py session.log

4. 会話を抽出 → 要約生成 → Obsidianに保存
```

## フォルダ構成（予定）

```
TermLog/
├── README.md
├── logs/                    # 保存されたMarkdownファイル
├── src/
│   ├── main.py             # エントリーポイント
│   ├── parsers/
│   │   ├── claude_cli.py   # Claude CLI用パーサー
│   │   ├── opencode.py     # OpenCode用パーサー
│   │   └── base.py         # 共通パーサーインターフェース
│   ├── summarizer.py       # ローカルLLM要約
│   └── obsidian.py         # Obsidian REST API連携
├── config.yaml             # 設定ファイル
└── requirements.txt
```

## 開発フェーズ

### Phase 1: MVP
- [ ] Claude CLI対応（1ツールのみ）
- [ ] 基本的な会話抽出
- [ ] Markdown保存（ローカルファイル）

### Phase 2: 拡張
- [ ] OpenCode対応
- [ ] ローカルLLM要約機能
- [ ] Obsidian REST API連携

### Phase 3: 完成
- [ ] 他ツール対応
- [ ] 自動ログ記録（シェル統合）
- [ ] リアルタイム処理オプション

## 決定事項

- [x] 要約生成 → **ローカルLLM**
- [x] Obsidian連携 → **Obsidian Local REST API**
- [x] 保存先 → `Apps/Tools/TermLog/logs/`（変更可能性あり）

## 未決定事項

- [ ] ローカルLLMの具体的な選定（Ollama + モデル名）
- [ ] 実装言語（Python vs Node.js）
- [ ] ログ取得方式（script vs tmux vs カスタム）
- [ ] 自動ログ開始のシェル統合方法

## 参考

- SessionVault（姉妹プロジェクト）: Web版AIチャット保存
