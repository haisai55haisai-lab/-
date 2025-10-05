#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ヤフオク落札結果リサーチツール GUI版 (PyQt5)
"""

import sys
import csv
import os
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QTextEdit, QPushButton,
                             QProgressBar, QMessageBox, QFrame, QFileDialog)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont, QPalette, QColor
from yahoo_auction_research import YahooAuctionResearch


class SearchThread(QThread):
    """検索処理を行うスレッド"""
    progress = pyqtSignal(str)  # 進捗メッセージ
    result = pyqtSignal(dict)   # 検索結果
    error = pyqtSignal(str)     # エラーメッセージ
    finished = pyqtSignal()     # 完了通知

    def __init__(self, keywords, headless=False):
        super().__init__()
        self.keywords = keywords
        self.headless = headless

    def run(self):
        """検索実行"""
        try:
            with YahooAuctionResearch(headless=self.headless) as research:
                for i, keyword in enumerate(self.keywords, 1):
                    # 進捗通知
                    self.progress.emit(f"{i}/{len(self.keywords)}: '{keyword}' を検索中...\n")

                    try:
                        result = research.search_keyword(keyword)
                        if result:
                            self.result.emit(result)
                    except Exception as e:
                        self.error.emit(f"'{keyword}' の検索に失敗: {str(e)}")

        except Exception as e:
            self.error.emit(f"エラーが発生しました: {str(e)}")

        finally:
            self.finished.emit()


class YahooAuctionGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.search_thread = None
        self.headless_mode = False
        self.search_results = []  # 検索結果を保存
        self.init_ui()

    def init_ui(self):
        """UIの初期化"""
        self.setWindowTitle("ヤフオク落札結果リサーチツール")
        self.setGeometry(100, 100, 900, 700)

        # スタイルシート適用
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #1e3c72, stop:1 #2a5298);
            }
            QWidget {
                background-color: transparent;
                color: #ffffff;
            }
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #ffffff;
            }
            QTextEdit {
                background-color: rgba(255, 255, 255, 0.9);
                border: 2px solid #4a90e2;
                border-radius: 8px;
                padding: 10px;
                font-size: 13px;
                color: #2c3e50;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4a90e2, stop:1 #357abd);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 30px;
                font-size: 16px;
                font-weight: bold;
                min-height: 40px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #5ba3f5, stop:1 #4a90e2);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #357abd, stop:1 #2868a8);
            }
            QPushButton:disabled {
                background: #95a5a6;
            }
            QProgressBar {
                border: 2px solid #4a90e2;
                border-radius: 8px;
                background-color: rgba(255, 255, 255, 0.3);
                height: 25px;
                text-align: center;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4a90e2, stop:1 #5ba3f5);
                border-radius: 6px;
            }
        """)

        # メインウィジェット
        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        # レイアウト
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)

        # タイトル
        title_label = QLabel("🔍 ヤフオク落札結果リサーチツール")
        title_label.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #ffffff;
            padding: 10px;
            background-color: rgba(0, 0, 0, 0.2);
            border-radius: 10px;
        """)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # キーワード入力エリア
        keyword_label = QLabel("📝 検索キーワード（1行に1キーワード）")
        keyword_label.setStyleSheet("font-size: 16px; padding: 5px;")
        layout.addWidget(keyword_label)

        self.keyword_text = QTextEdit()
        self.keyword_text.setMaximumHeight(120)
        self.keyword_text.setPlaceholderText("例:\nAI美女\nA4ポスター\nヴィンテージ 時計")
        layout.addWidget(self.keyword_text)

        # ボタンエリア
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)

        # 通常検索ボタン
        self.search_button = QPushButton("🚀 検索開始（ブラウザ表示）")
        self.search_button.clicked.connect(self.start_search)
        self.search_button.setCursor(Qt.PointingHandCursor)
        button_layout.addWidget(self.search_button)

        # バックグラウンド検索ボタン
        self.bg_search_button = QPushButton("⚡ バックグラウンド検索")
        self.bg_search_button.clicked.connect(self.start_bg_search)
        self.bg_search_button.setCursor(Qt.PointingHandCursor)
        self.bg_search_button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #27ae60, stop:1 #229954);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 30px;
                font-size: 16px;
                font-weight: bold;
                min-height: 40px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2ecc71, stop:1 #27ae60);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #229954, stop:1 #1e8449);
            }
            QPushButton:disabled {
                background: #95a5a6;
            }
        """)
        button_layout.addWidget(self.bg_search_button)

        layout.addLayout(button_layout)

        # CSV出力ボタン
        self.csv_button = QPushButton("💾 CSV出力")
        self.csv_button.clicked.connect(self.export_csv)
        self.csv_button.setCursor(Qt.PointingHandCursor)
        self.csv_button.setEnabled(False)
        self.csv_button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #e67e22, stop:1 #d35400);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 30px;
                font-size: 16px;
                font-weight: bold;
                min-height: 40px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f39c12, stop:1 #e67e22);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #d35400, stop:1 #ba4a00);
            }
            QPushButton:disabled {
                background: #95a5a6;
            }
        """)
        layout.addWidget(self.csv_button)

        # プログレスバー
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 0)  # 不確定モード
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)

        # 結果表示エリア
        result_label = QLabel("📊 検索結果")
        result_label.setStyleSheet("font-size: 16px; padding: 5px;")
        layout.addWidget(result_label)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setPlaceholderText("検索結果がここに表示されます...")
        layout.addWidget(self.result_text)

        main_widget.setLayout(layout)

    def start_search(self):
        """検索開始（ブラウザ表示）"""
        self._start_search_internal(headless=False)

    def start_bg_search(self):
        """バックグラウンド検索開始"""
        self._start_search_internal(headless=True)

    def _start_search_internal(self, headless=False):
        """検索開始（内部処理）"""
        keywords_text = self.keyword_text.toPlainText().strip()

        if not keywords_text:
            QMessageBox.warning(self, "入力エラー", "検索キーワードを入力してください")
            return

        # 改行で分割してキーワードリストを作成
        keywords = [k.strip() for k in keywords_text.split('\n') if k.strip()]

        if not keywords:
            QMessageBox.warning(self, "入力エラー", "検索キーワードを入力してください")
            return

        # 検索結果をクリア
        self.search_results = []

        # UI更新
        self.search_button.setEnabled(False)
        self.bg_search_button.setEnabled(False)
        self.csv_button.setEnabled(False)
        self.progress_bar.show()
        self.result_text.clear()

        mode_text = "バックグラウンド" if headless else "ブラウザ表示"
        self.result_text.append(f"{len(keywords)}件のキーワードを{mode_text}モードで検索中...\n")

        # 検索スレッド起動
        self.search_thread = SearchThread(keywords, headless=headless)
        self.search_thread.progress.connect(self.on_progress)
        self.search_thread.result.connect(self.on_result)
        self.search_thread.error.connect(self.on_error)
        self.search_thread.finished.connect(self.on_finished)
        self.search_thread.start()

    def on_progress(self, message):
        """進捗メッセージ表示"""
        self.result_text.append(message)
        self.result_text.moveCursor(self.result_text.textCursor().End)

    def on_result(self, result):
        """検索結果表示"""
        # 結果を保存
        self.search_results.append(result)

        output = "=" * 50 + "\n"
        output += f"検索キーワード: {result['keyword']}\n"
        output += "=" * 50 + "\n"
        output += f"180日の落札件数: {result['count']}\n"
        output += f"最安値: {result['min_price']}\n"
        output += f"最高値: {result['max_price']}\n"
        output += f"平均価格: {result['avg_price']}\n"
        output += "=" * 50 + "\n\n"

        self.result_text.append(output)
        self.result_text.moveCursor(self.result_text.textCursor().End)

    def on_error(self, error_msg):
        """エラーメッセージ表示"""
        self.result_text.append(f"[エラー] {error_msg}\n")
        self.result_text.moveCursor(self.result_text.textCursor().End)

    def on_finished(self):
        """検索完了時の処理"""
        self.search_button.setEnabled(True)
        self.bg_search_button.setEnabled(True)
        self.progress_bar.hide()
        self.result_text.append("\n✅ 検索完了")

        # 検索結果がある場合、CSV出力ボタンを有効化
        if self.search_results:
            self.csv_button.setEnabled(True)

    def export_csv(self):
        """CSV出力"""
        if not self.search_results:
            QMessageBox.warning(self, "エラー", "出力する検索結果がありません")
            return

        try:
            # 出力フォルダを作成
            base_dir = os.path.dirname(os.path.abspath(__file__))
            output_dir = os.path.join(base_dir, "出力")
            os.makedirs(output_dir, exist_ok=True)

            # ファイル名生成
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"yahoo_auction_result_{timestamp}.csv"
            file_path = os.path.join(output_dir, filename)

            # CSV出力
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)

                # ヘッダー
                writer.writerow(['検索キーワード', '180日の落札件数', '最安値', '最高値', '平均価格'])

                # データ
                for result in self.search_results:
                    # 件数から数字だけを抽出（文末の数字を取得）
                    count_text = result['count']
                    import re
                    # 文末の数字を抽出（スペースや全角スペース、改行の後の数字）
                    count_match = re.search(r'[\s　]+(\d[\d,]*)\s*$', count_text)
                    if count_match:
                        count_number = count_match.group(1)
                        count_formatted = f"{count_number}件"
                    else:
                        # マッチしない場合は最後の数字を探す
                        all_numbers = re.findall(r'\d[\d,]*', count_text)
                        if all_numbers:
                            count_formatted = f"{all_numbers[-1]}件"
                        else:
                            count_formatted = count_text

                    writer.writerow([
                        result['keyword'],
                        count_formatted,
                        result['min_price'],
                        result['max_price'],
                        result['avg_price']
                    ])

            QMessageBox.information(self, "成功", f"CSVファイルを保存しました:\n{file_path}")

        except Exception as e:
            QMessageBox.critical(self, "エラー", f"CSV出力に失敗しました:\n{str(e)}")


def main():
    app = QApplication(sys.argv)
    gui = YahooAuctionGUI()
    gui.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
