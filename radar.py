# 新聞雷達：抓取關鍵字的最新新聞，組成一則訊息，送到你的 LINE。

# 載入 Python 內建的模組，下面的程式會用到。
# 匯入 json 模組，用於處理 JSON 資料格式的編碼與解碼
import json
# 匯入 os 模組，用於讀取作業系統環境變數
import os
# 匯入 urllib.parse 模組，用於進行 URL 網址字元編碼
import urllib.parse
# 匯入 urllib.request 模組，用於發送 HTTP 網路請求
import urllib.request
# 匯入 xml.etree.ElementTree 模組並簡稱為 ET，用於解析 XML 格式資料
import xml.etree.ElementTree as ET

# 你關注的主題。課堂上先用這個，最後一堂會換成你自己的。
# 設定關鍵字全域常數，指定搜尋新聞的主題
KEYWORD = "ETF"

# 一則訊息最多列幾條新聞，減少訊息過多。
# 設定最大顯示條數全域常數，限制一則訊息的新聞數量
MAX_ITEMS = 5


# 組網址：把關鍵字接進 Google News 的 RSS 查詢網址（中文要先編碼）。
# 定義產生 Google News RSS 網址的函式
def make_feed_url(keyword):
    # 將關鍵字進行 URL 百分比編碼
    query = urllib.parse.quote(keyword)
    # 回傳組合後的完整 RSS 訂閱網址
    return (
        # 拼接 Google News RSS 搜尋 API 的基礎 URL 與編碼後的查詢關鍵字
        "https://news.google.com/rss/search?q=" + query
        # 拼接語言與地區設定參數（台灣繁體中文）
        + "&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"
    )


# 抓新聞：把 RSS 內容抓回來，整理成一筆一筆的新聞（標題與連結）。
# 定義抓取並解析 RSS 新聞資料的函式
def fetch_news(url):
    # 建立 HTTP Request 物件並設定 User-Agent 請求標頭
    req = urllib.request.Request(url, headers={"User-Agent": "news-radar/1.0"})
    # 開啟 HTTP 連線並發送請求，設定逾時時間為 30 秒
    with urllib.request.urlopen(req, timeout=30) as resp:
        # 讀取回應的 XML 內容字串
        xml_text = resp.read()
    # 將 XML 字串解析為 ElementTree 根節點物件
    root = ET.fromstring(xml_text)
    # 初始化用於儲存新聞項目的清單
    items = []
    # 遍歷 XML 中所有名為 item 的新聞節點
    for item in root.iter("item"):
        # 將抽取的新聞標題與連結組成字典並加入清單
        items.append({
            # 取得 item 節點下的 title 文字內容，若不存在則給予空字串
            "title": item.findtext("title", ""),
            # 取得 item 節點下的 link 文字內容，若不存在則給予空字串
            "link": item.findtext("link", ""),
        })
    # 回傳新聞項目字典清單
    return items


# 組訊息：把新聞清單組成一則通知訊息。
# 定義組合通知訊息文字的函式
def build_message(keyword, items):
    # 切片取得前 MAX_ITEMS 條新聞
    picked = items[:MAX_ITEMS]
    # 初始化訊息行清單並加入標頭行
    lines = ["【新聞雷達】「" + keyword + "」有 " + str(len(picked)) + " 則新消息"]
    # 遍歷選出的新聞項目
    for item in picked:
        # 將每條新聞的標題與連結網址格式化後加入訊息行清單
        lines.append("・" + item["title"] + "\n  " + item["link"])
    # 使用換行符號將所有訊息行連接成完整訊息字串並回傳
    return "\n".join(lines)


# 送通知：用 LINE 的 broadcast API，把訊息廣播給這個 bot 的所有好友。
# 定義發送 LINE 廣播通知的函式
def send_notification(message, token):
    # 將訊息結構轉為 JSON 字串並編碼為 UTF-8 位元組
    body = json.dumps(
        # 建立符合 LINE API 要求的訊息 Payload 字典
        {"messages": [{"type": "text", "text": message}]}
    ).encode("utf-8")
    # 建立發送至 LINE 廣播端點的 HTTP Request 物件
    req = urllib.request.Request(
        # LINE 廣播 API 的 URL 端點
        "https://api.line.me/v2/bot/message/broadcast",
        # 代入 JSON 格式的位元組請求資料
        data=body,
        # 設定 HTTP 標頭
        headers={
            # 指定請求的內容類型為 JSON
            "Content-Type": "application/json",
            # 設定權杖驗證標頭
            "Authorization": "Bearer " + token,
        },
    )
    # 開啟 HTTP 連線發送請求，設定逾時時間為 30 秒
    with urllib.request.urlopen(req, timeout=30) as resp:
        # 回傳 HTTP 回應狀態碼
        return resp.status


# 主流程：組網址、抓新聞、組訊息，最後送通知。
# 定義主程式執行流程函式
def main():
    # 呼叫 make_feed_url 取得關鍵字的 RSS 網址
    url = make_feed_url(KEYWORD)
    # 呼叫 fetch_news 抓取新聞清單
    items = fetch_news(url)
    # 判斷是否未抓到任何新聞
    if not items:
        # 印出無新聞提示訊息
        print("這次沒有抓到任何新聞。")
        # 結束函式執行
        return
    # 呼叫 build_message 組合通知訊息字串
    message = build_message(KEYWORD, items)
    # 從環境變數讀取 LINE_TOKEN，預設為空字串
    token = os.environ.get("LINE_TOKEN", "")
    # 判斷權杖是否未設定（空字串）
    if token == "":
        # 印出未設定權杖提示
        print("（還沒設定存取權杖，先把訊息印出來看看）")
        # 印出組好的訊息內容
        print(message)
        # 結束函式執行
        return
    # 呼叫 send_notification 發送通知訊息至 LINE
    send_notification(message, token)
    # 印出成功送出通知訊息
    print("已送出通知。")


# 執行這個檔案時，從 main() 開始跑。
# 判斷是否直接執行此指令稿檔案
if __name__ == "__main__":
    # 呼叫主流程函式
    main()
