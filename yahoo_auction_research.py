#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ヤフオク落札結果リサーチツール
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
import sys


class YahooAuctionResearch:
    def __init__(self, headless=False):
        """初期化"""
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')

        # ChromeDriverのパスを取得して修正
        driver_path = ChromeDriverManager().install()
        # パスにchromedriver実行ファイルが含まれているか確認
        import os
        if os.path.isdir(driver_path):
            # ディレクトリの場合、chromedriverファイルを探す
            chromedriver_file = os.path.join(driver_path, 'chromedriver')
        else:
            # ファイルパスの場合、親ディレクトリでchromedriverを探す
            driver_dir = os.path.dirname(driver_path)
            chromedriver_file = os.path.join(driver_dir, 'chromedriver')

        self.driver = webdriver.Chrome(
            service=Service(chromedriver_file),
            options=options
        )
        self.wait = WebDriverWait(self.driver, 10)

    def search_keyword(self, keyword):
        """
        キーワードで落札結果を検索

        Args:
            keyword (str): 検索キーワード

        Returns:
            dict: 検索結果（落札件数、最安値、最高値、平均価格）
        """
        try:
            # キーワードをURLエンコードして検索URLを生成
            import urllib.parse
            encoded_keyword = urllib.parse.quote(keyword)
            search_url = f"https://auctions.yahoo.co.jp/closedsearch/closedsearch?va={encoded_keyword}&b=1&n=50&auccat=&tab_ex=commerce&ei=utf-8&aq=-1&oq=&sc_i=&x=51&y=9"

            print(f"検索URL: {search_url}")

            # 検索結果ページに直接アクセス
            self.driver.get(search_url)

            # 結果ページが読み込まれるまで待機
            time.sleep(3)

            # 結果を取得
            result = self._extract_results()
            result['keyword'] = keyword

            return result

        except Exception as e:
            print(f"エラーが発生しました: {e}")
            return None

    def _extract_results(self):
        """
        検索結果から情報を抽出

        Returns:
            dict: 抽出した結果
        """
        result = {}

        try:
            # 180日の落札件数確認
            count_element = self.wait.until(
                EC.presence_of_element_located((
                    By.CSS_SELECTOR,
                    "#allContents > div.l-wrapper.cf > div.l-contents > div.l-contentsMain > div.l-contentsBody > div > div.Result__header > div.SearchMode > div.SearchMode__info > h2"
                ))
            )
            count_text = count_element.text
            # テキストから数字を抽出（例: "1,234件" -> "1,234"）
            if '件' in count_text:
                result['count'] = count_text.split('件')[0].strip()
            else:
                result['count'] = count_text.strip()

        except Exception as e:
            print(f"落札件数の取得に失敗: {e}")
            result['count'] = "取得失敗"

        try:
            # 最安値確認
            min_price_element = self.driver.find_element(
                By.CSS_SELECTOR,
                "#allContents > div.l-wrapper.cf > div.l-contents > div.l-contentsMain > div.l-contentsBody > div > div.Result__header > div.SearchMode > div.SearchMode__info > dl > dd > a:nth-child(2)"
            )
            result['min_price'] = min_price_element.text.strip()

        except Exception as e:
            print(f"最安値の取得に失敗: {e}")
            result['min_price'] = "取得失敗"

        try:
            # 最高値確認
            max_price_element = self.driver.find_element(
                By.CSS_SELECTOR,
                "#allContents > div.l-wrapper.cf > div.l-contents > div.l-contentsMain > div.l-contentsBody > div > div.Result__header > div.SearchMode > div.SearchMode__info > dl > dd > a:nth-child(4)"
            )
            result['max_price'] = max_price_element.text.strip()

        except Exception as e:
            print(f"最高値の取得に失敗: {e}")
            result['max_price'] = "取得失敗"

        try:
            # 平均価格確認
            avg_price_element = self.driver.find_element(
                By.CSS_SELECTOR,
                "#allContents > div.l-wrapper.cf > div.l-contents > div.l-contentsMain > div.l-contentsBody > div > div.Result__header > div.SearchMode > div.SearchMode__info > dl > dd > a:nth-child(6)"
            )
            result['avg_price'] = avg_price_element.text.strip()

        except Exception as e:
            print(f"平均価格の取得に失敗: {e}")
            result['avg_price'] = "取得失敗"

        return result

    def close(self):
        """ブラウザを閉じる"""
        if self.driver:
            self.driver.quit()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def main():
    """メイン処理"""
    # 検索キーワード
    if len(sys.argv) > 1:
        keyword = " ".join(sys.argv[1:])
    else:
        keyword = input("検索キーワードを入力してください: ")

    # リサーチツールを使用
    with YahooAuctionResearch(headless=False) as research:
        print(f"\n'{keyword}' を検索中...")
        result = research.search_keyword(keyword)

        if result:
            print("\n" + "="*50)
            print(f"検索キーワード: {result['keyword']}")
            print("="*50)
            print(f"180日の落札件数: {result['count']}")
            print(f"最安値: {result['min_price']}")
            print(f"最高値: {result['max_price']}")
            print(f"平均価格: {result['avg_price']}")
            print("="*50)
        else:
            print("検索に失敗しました。")


if __name__ == "__main__":
    main()
