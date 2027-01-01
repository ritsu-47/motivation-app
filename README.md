# マイ名言アプリ（motivation-app）

- **公開アプリ（デモ）**: https://motivation-app-m4tagmg2afustjdsfjvvao.streamlit.app/
- **リポジトリ**: https://github.com/ritsu-47/motivation-app

※ 初回アクセス時はスリープ解除のため起動に数十秒かかる場合があります。

日々のモチベーションを高めるための、Python / Streamlit 製の個人Webアプリケーションです。  
365件の初期名言データに加え、Supabase（PostgreSQL）と連携した名言の追加・保存、および一覧画面での「いいね」機能を備えています。

## 主な機能
- **今日の名言（非重複シャッフル）**: ジャンル絞り込み・キーワード検索に対応し、山札方式で連続重複を抑えながら名言とキャラクター画像（`images/`）を表示
- **みんなの名言一覧**: 登録済み名言の一覧表示と「いいね」機能（初期データはセッション管理、Supabase 登録データは DB の `likes` カラムを更新、同一セッションでの連打防止・再押下での解除に対応）
- **名言の追加**: サイドバーのフォームから名言・発言者・ジャンル・メモを Supabase へ登録

## 技術スタック
- **フロントエンド / ロジック**: Python, Streamlit
- **バックエンド / DB**: Supabase（PostgreSQL）
- **バージョン管理**: Git / GitHub

## ディレクトリ構成
```text
motivation-app/
├── app.py              # アプリ本体（UI・山札シャッフル・Supabase連携・いいね制御）
├── quotes_data.py      # 初期名言データ（365件）
├── images/             # 吹き出し表示用の画像アセット
├── .gitignore          # 秘密情報やキャッシュの除外設定
└── .streamlit/
    └── secrets.toml    # Supabase接続情報（Git管理外）
