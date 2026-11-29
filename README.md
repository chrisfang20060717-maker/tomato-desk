# 🍅 番茄讀書桌（Tomato Desk）

把番茄鐘和待辦清單綁在一起的讀書工具：先選今天要做的事，再一顆一顆番茄把它做完。

**👉 線上使用：https://chrisfang20060717-maker.github.io/tomato-desk/**

## 功能
- 大圓環番茄計時器：專注 25 分／短休息 5 分／每 4 輪長休息 15 分（都可以改）
- 待辦清單：預估每件事要幾顆番茄，點任務設為「目前任務」，完成的番茄會自動記在它身上
- 專注統計：今天幾顆、幾分鐘，以及最近 7 天長條圖
- 時間到提醒：提示音、分頁標題倒數、系統通知（需同意）、畫面提示
- 資料存在瀏覽器裡，關掉再開還在；計時中重新整理也會接著跑
- 鍵盤快捷鍵：空白鍵開始／暫停、R 重設、S 跳過、N 新增任務、? 說明
- 電腦、手機都能用

## 檔案
| 檔案 | 內容 |
|---|---|
| [index.html](index.html) | 作品本體（HTML／CSS／JavaScript 都在這一個檔案） |
| [SPEC.md](SPEC.md) | 規格書：功能、畫面、資料格式、13 條驗收標準、和 AI 的討論紀錄 |
| [CHANGELOG.md](CHANGELOG.md) | v1 → v5 每一版發現什麼問題、怎麼改 |
| [tests/acceptance.py](tests/acceptance.py) | 依規格書逐條自動驗收的測試腳本（Playwright） |

## 自己跑驗收
```bash
pip install playwright && playwright install chromium
python3 tests/acceptance.py
```
