import streamlit as st
import random
from supabase import create_client, Client
import os
from quotes_data import DEFAULT_QUOTES

# --- ページ設定 ---
st.set_page_config(
    page_title="マイ名言アプリ",
    page_icon="💬",
    layout="centered"
)

# --- ★デザイン（CSS）の定義 ---
st.markdown("""
<style>
    .quote-container {
        display: flex;
        flex-direction: column;
        align-items: center;
        margin-bottom: 20px;
        position: relative;
    }

    .char-image {
        display: block;
        height: auto;
        z-index: 1;
    }

    .bubble {
        position: relative;
        background: #f0f2f6;
        border: 2px solid #454d5c;
        border-radius: 20px;
        padding: 20px;
        width: 90%;
        max-width: 600px;
        margin-top: -10px;
        z-index: 2;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.1);
    }

    .bubble:after, .bubble:before {
        bottom: 100%;
        left: 50%;
        border: solid transparent;
        content: " ";
        height: 0;
        width: 0;
        position: absolute;
        pointer-events: none;
    }

    .bubble:after {
        border-color: rgba(240, 242, 246, 0);
        border-bottom-color: #f0f2f6;
        border-width: 15px;
        margin-left: -15px;
    }

    .bubble:before {
        border-color: rgba(69, 77, 92, 0);
        border-bottom-color: #454d5c;
        border-width: 18px;
        margin-left: -18px;
    }

    .quote-text {
        font-size: 20px;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        line-height: 1.4;
        margin-bottom: 10px;
    }

    .quote-author {
        font-size: 14px;
        color: #454d5c;
        text-align: right;
        font-style: italic;
    }
</style>
""", unsafe_allow_html=True)

# --- Supabase 接続初期化 ---
@st.cache_resource
def init_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

supabase = init_supabase()

GENRES = ["すべて", "モチベーション", "挑戦・成功", "人間関係", "その他"]

# --- Supabase 操作関数 ---
def load_all_quotes():
    try:
        response = supabase.table("quotes").select("*").order("created_at", desc=True).execute()
        user_quotes = response.data or []

        # 初期データにも一意のキーとセッション内のいいね数を付与
        default_with_likes = []
        if "default_likes" not in st.session_state:
            st.session_state.default_likes = {}

        for idx, q in enumerate(DEFAULT_QUOTES):
            item = q.copy()
            key_id = f"default_{idx}"
            item["_like_key"] = key_id
            item["likes"] = st.session_state.default_likes.get(key_id, 0)
            default_with_likes.append(item)

        normalized_user_quotes = []
        for q in user_quotes:
            item = q.copy()
            item["_like_key"] = f"db_{item.get('id')}"
            item["likes"] = item.get("likes") or 0
            normalized_user_quotes.append(item)

        return default_with_likes + normalized_user_quotes
    except Exception as e:
        st.error(f"データの読み込みに失敗しました: {e}")
        return DEFAULT_QUOTES

def increment_like(quote_item):
    like_key = quote_item.get("_like_key")
    quote_id = quote_item.get("id")
    current_likes = int(quote_item.get("likes") or 0)
    next_likes = current_likes + 1

    # Supabase 登録済みデータの場合は DB を更新
    if quote_id is not None:
        try:
            supabase.table("quotes").update({"likes": next_likes}).eq("id", quote_id).execute()
            return True
        except Exception as e:
            st.error(f"いいねの更新に失敗しました: {e}")
            return False

    # 初期データ（DEFAULT_QUOTES）の場合はセッション内で保持
    if like_key:
        st.session_state.default_likes[like_key] = next_likes
        return True
    return False

def save_quote(quote, author, comment, genre):
    try:
        data = {
            "quote": quote,
            "author": author,
            "comment": comment,
            "genre": genre,
            "likes": 0
        }
        supabase.table("quotes").insert(data).execute()
        return True
    except Exception as e:
        st.error(f"保存に失敗しました: {e}")
        return False

# --- 山札（シャッフル）管理関数 ---
def create_shuffled_deck(items, last_item=None):
    """リストをシャッフルして山札を作る（直前のアイテムと先頭がかぶらないよう調整）"""
    deck = items.copy()
    random.shuffle(deck)
    if len(deck) > 1 and last_item is not None and deck[-1] == last_item:
        deck[0], deck[-1] = deck[-1], deck[0]
    return deck

def draw_next_quote(filtered_quotes, filter_key):
    """山札から次の名言を1枚引く"""
    last_quote = st.session_state.get("current_quote")
    if st.session_state.get("last_filter_key") != filter_key or not st.session_state.get("quote_deck"):
        st.session_state.quote_deck = create_shuffled_deck(filtered_quotes, last_quote)
        st.session_state.last_filter_key = filter_key

    st.session_state.current_quote = st.session_state.quote_deck.pop()

def draw_next_image():
    """画像リストの山札から次の画像を1枚引く"""
    if not os.path.exists("images"):
        st.session_state.current_image = None
        return
    image_files = [f for f in os.listdir("images") if f.endswith(('.png', '.jpg', '.jpeg'))]
    if not image_files:
        st.session_state.current_image = None
        return

    last_image = st.session_state.get("current_image")
    if not st.session_state.get("image_deck"):
        st.session_state.image_deck = create_shuffled_deck(image_files, last_image)

    st.session_state.current_image = st.session_state.image_deck.pop()

# --- アプリタイトル ---
st.title("💬 マイ名言アプリ")
st.write("心に響く言葉をコレクションして、毎日の原動力にしよう！")

# データを読み込み
all_quotes = load_all_quotes()
def toggle_like(quote_item):
    """1人1回までいいねできる（再押下で取り消し）"""
    if "liked_quotes" not in st.session_state:
        st.session_state.liked_quotes = set()

    like_key = quote_item.get("_like_key")
    quote_id = quote_item.get("id")
    current_likes = int(quote_item.get("likes") or 0)

    is_already_liked = like_key in st.session_state.liked_quotes
    next_likes = max(0, current_likes - 1) if is_already_liked else current_likes + 1

    # Supabase 登録済みデータの場合は DB を更新
    if quote_id is not None:
        try:
            supabase.table("quotes").update({"likes": next_likes}).eq("id", quote_id).execute()
        except Exception as e:
            st.error(f"いいねの更新に失敗しました: {e}")
            return False
    # 初期データ（DEFAULT_QUOTES）の場合はセッション内で保持
    elif like_key:
        st.session_state.default_likes[like_key] = next_likes

    # いいね済み状態の記録を更新
    if is_already_liked:
        st.session_state.liked_quotes.remove(like_key)
    else:
        st.session_state.liked_quotes.add(like_key)
    return True
# --- タブの設定 ---
tab1, tab2 = st.tabs(["🎲 今日の名言", "📚 みんなの名言一覧"])

# --- タブ1：今日の名言 ---
with tab1:
    col_genre, col_search = st.columns([1, 2])
    with col_genre:
        selected_genre = st.selectbox("ジャンルで絞り込み", GENRES, key="tab1_genre")
    with col_search:
        search_keyword = st.text_input("キーワード検索", placeholder="単語を入力...", key="tab1_search")

    # フィルタリング処理
    filtered_quotes = all_quotes
    if selected_genre != "すべて":
        filtered_quotes = [q for q in filtered_quotes if q.get("genre") == selected_genre]
    if search_keyword:
        filtered_quotes = [
            q for q in filtered_quotes
            if search_keyword.lower() in q.get("quote", "").lower() or search_keyword.lower() in q.get("author", "").lower()
        ]

    st.divider()

    if filtered_quotes:
        current_filter_key = f"{selected_genre}_{search_keyword}_{len(filtered_quotes)}"

        if "current_quote" not in st.session_state or st.session_state.get("last_filter_key") != current_filter_key:
            draw_next_quote(filtered_quotes, current_filter_key)
            draw_next_image()

        col_btn, col_remain = st.columns([1, 2])
        with col_btn:
            if st.button("🎲 別の名言をひく", type="primary"):
                draw_next_quote(filtered_quotes, current_filter_key)
                draw_next_image()
                st.rerun()
        with col_remain:
            remain = len(st.session_state.get("quote_deck", []))
            st.caption(f"（この1周の残り: {remain} / {len(filtered_quotes)} 件）")

        quote_data = st.session_state.current_quote
        image_name = st.session_state.current_image

        # --- HTML/CSSによる吹き出し表示 ---
        if image_name:
            image_path = f"images/{image_name}"
            st.markdown('<div class="quote-container">', unsafe_allow_html=True)

            col_img, col_empty = st.columns([1, 2])
            with col_img:
                st.image(image_path, width=150)

            st.markdown(f"""
                <div class="bubble">
                    <div class="quote-text">『 {quote_data.get('quote')} 』</div>
                    <div class="quote-author">— {quote_data.get('author')}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"### 『 {quote_data.get('quote')} 』")
            st.caption(f"— **{quote_data.get('author')}**")

        if quote_data.get("comment"):
            st.info(f"💡 メモ: {quote_data.get('comment')}")

        st.caption(f"（ジャンル: {quote_data.get('genre', '未設定')}）")

    else:
        st.warning("該当する名言が見つかりませんでした。")

# --- タブ2：みんなの名言一覧 ---
with tab2:
    st.subheader("📚 登録されている名言一覧")
    st.write(f"現在 **{len(all_quotes)}件** の名言が登録されています。")

    if "liked_quotes" not in st.session_state:
        st.session_state.liked_quotes = set()

    for idx, q in enumerate(all_quotes):
        like_key = q.get("_like_key", f"item_{idx}")
        like_count = int(q.get("likes") or 0)
        is_liked = like_key in st.session_state.liked_quotes

        with st.expander(f"『{q.get('quote')}』 — {q.get('author')}  （👍 {like_count}）"):
            st.write(f"**ジャンル:** {q.get('genre', '未設定')}")
            if q.get("comment"):
                st.write(f"**メモ:** {q.get('comment')}")

            col_like_btn, col_like_count = st.columns([1, 3])
            with col_like_btn:
                button_label = "👍 いいね済み" if is_liked else "👍 いいね"
                button_type = "secondary" if is_liked else "primary"
                if st.button(button_label, key=f"like_btn_{like_key}_{idx}", type=button_type):
                    if toggle_like(q):
                        st.rerun()
            with col_like_count:
                st.markdown(f"**現在のいいね数: 👍 {like_count}**")
# --- サイドバー：名言追加フォーム ---
with st.sidebar:
    st.header("⚙️ 設定")
    st.subheader("📝 名言を追加")

    with st.form("my_quote_form", clear_on_submit=True):
        new_quote = st.text_area("名言", placeholder="例：頑張る君が一番可愛い！")
        new_author = st.text_input("発言者", placeholder="例：応援ちゃん")
        new_genre = st.selectbox("ジャンル", GENRES[1:])
        new_comment = st.text_area("メモ", placeholder="例：元気が出る言葉")

        submitted = st.form_submit_button("💾 保存する")
        if submitted:
            if new_quote and new_author:
                if save_quote(new_quote, new_author, new_comment, new_genre):
                    st.success("クラウドに追加しました！")
                    st.session_state.quote_deck = []
                    st.session_state.last_filter_key = None
                    st.rerun()
            else:
                st.error("「名言」と「発言者」の両方を入力してください！")