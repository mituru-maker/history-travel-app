import streamlit as st
import google.generativeai as genai
import re
from urllib.parse import quote

# ページ設定
st.set_page_config(
    page_title="AI歴史タイムトラベル写真館",
    page_icon="⏰",
    layout="wide"
)

# APIキー設定
def setup_api_key():
    api_key = None
    
    # secretsからAPIキーを取得（エラー時はNone）
    try:
        api_key = st.secrets.get("GOOGLE_API_KEY", None)
    except Exception:
        api_key = None
    
    # secretsにない場合はサイドバーから入力
    if not api_key:
        api_key = st.sidebar.text_input(
            "Google API Keyを入力してください",
            type="password",
            help="Google AI Studioから取得したAPIキーを入力してください"
        )
    
    # APIキーが設定されている場合のみconfigure
    if api_key:
        genai.configure(api_key=api_key)
        return True
    
    return False

# メインアプリ
def main():
    st.title("🕰️ AI歴史タイムトラベル写真館")
    st.markdown("---")
    
    # APIキー設定
    api_key_available = setup_api_key()
    if not api_key_available:
        st.warning("⚠️ Google API Keyが必要です。サイドバーから入力してください。")
    
    # 入力フォーム
    col1, col2 = st.columns(2)
    
    with col1:
        era = st.text_input(
            "📅 行き先の時代",
            placeholder="例：平安時代、昭和30年代、中世ヨーロッパなど",
            help="タイムトラベルしたい時代を入力してください"
        )
    
    with col2:
        place = st.text_input(
            "📍 行き先の場所",
            placeholder="例：京都、ニューヨーク、ジャングルなど",
            help="訪問したい場所を入力してください"
        )
    
    # 実行ボタン
    if st.button("🚀 タイムトラベル開始！", type="primary", disabled=not (era and place) or not api_key_available):
        with st.spinner("⏳ 時空を越えています..."):
            try:
                # Gemini 3 Flash Previewモデルを使用
                model = genai.GenerativeModel('gemini-3-flash-preview')
                
                # システムプロンプト
                system_prompt = """あなたは「時空旅行のガイド」です。指定された時代と場所にユーザーを案内してください。

その時代の雰囲気、音、匂い、人々が何をしているかを、まるでその場にいるような臨場感のある文章で解説してください。

出力形式：
① 【タイムトラベル到着！】という見出し
② AIによる現地の様子実況（400文字程度）
③ その時代に合わせた「おすすめの土産話」"""
                
                # ユーザープロンプト
                user_prompt = f"時代：{era}\n場所：{place}\n\n上記の時代と場所にタイムトラベルしたとして、時空旅行ガイドとして案内してください。"
                
                # Gemini API呼び出し
                # 安全設定を緩和してブロックを最小限に
                safety_settings = [
                    {
                        "category": "HARM_CATEGORY_HARASSMENT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_HATE_SPEECH", 
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    }
                ]
                
                model = genai.GenerativeModel(
                    'gemini-3-flash-preview',
                    safety_settings=safety_settings
                )
                
                response = model.generate_content(f"{system_prompt}\n\n{user_prompt}")
                
                # レスポンスの検証
                if not response.candidates:
                    st.warning("🤖 AIがこの時代への案内を控えました。別の時代を試してください。")
                    return
                
                candidate = response.candidates[0]
                if candidate.finish_reason != 1:  # STOP = 1
                    if candidate.finish_reason == 2:  # SAFETY = 2
                        st.warning("🤖 AIがこの時代への案内を控えました。別の時代を試してください。")
                    else:
                        st.warning(f"🤖 AI応答が完了しませんでした (finish_reason: {candidate.finish_reason})。別の時代を試してください。")
                    return
                
                if not candidate.content.parts:
                    st.warning("🤖 AIがこの時代への案内を控えました。別の時代を試してください。")
                    return
                
                result = response.text
                
                # 結果表示
                st.success("✅ タイムトラベル完了！")
                
                # レスポンスを解析して表示
                lines = result.split('\n')
                current_section = ""
                content = []
                
                for line in lines:
                    line = line.strip()
                    if line.startswith("【タイムトラベル到着！】"):
                        if content:
                            st.write('\n'.join(content))
                            content = []
                        st.header(line)
                    elif line.startswith("おすすめの土産話"):
                        if content:
                            st.write('\n'.join(content))
                            content = []
                        st.subheader("🎁 " + line)
                    elif line:
                        content.append(line)
                
                if content:
                    st.write('\n'.join(content))
                
                # Google画像検索ボタン
                search_query = f"{era} {place} 様子 歴史 画像"
                encoded_query = quote(search_query)
                google_search_url = f"https://www.google.com/search?q={encoded_query}&tbm=isch"
                
                st.markdown("---")
                col1, col2, col3 = st.columns([1, 2, 1])
                with col2:
                    st.markdown(
                        f'<a href="{google_search_url}" target="_blank" style="text-decoration: none;">'
                        f'<button style="background-color: #4CAF50; color: white; padding: 12px 24px; '
                        f'border: none; border-radius: 8px; font-size: 16px; cursor: pointer; width: 100%; '
                        f'box-shadow: 0 4px 6px rgba(0,0,0,0.1);">'
                        f'📷 当時の風景をのぞき見る'
                        f'</button></a>',
                        unsafe_allow_html=True
                    )
                
                # 完了演出
                if st.button("🎉 タイムトラベルを祝う！"):
                    st.snow()
                
            except Exception as e:
                st.error(f"❌ エラーが発生しました: {str(e)}")
                st.info("💡 APIキーが正しいか、またはインターネット接続を確認してください。")
    
    # 使い方
    with st.expander("📖 使い方"):
        st.markdown("""
        1. **時代を入力**: 訪問したい時代（例：平安時代、江戸時代、昭和30年代など）
        2. **場所を入力**: 訪問したい場所（例：京都、江戸、ニューヨークなど）
        3. **タイムトラベル開始**: ボタンをクリックしてAIガイドと一緒に時代旅行！
        4. **画像検索**: 生成された説明に基づいて当時の画像を検索
        5. **お祝い**: タイムトラベル完了を雪や風船で祝う
        
        **注意点**:
        - Google AI StudioからAPIキーを取得してください
        - 歴史的な正確性はAIの生成内容に依存します
        - 画像検索はGoogle検索にリンクします
        """)

if __name__ == "__main__":
    main()
