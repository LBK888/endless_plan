# 學生指南：如何寫自己的海洋探勘 AI

## 1. 你的任務

你要寫一個策略函數，根據遊戲狀態 `state` 回傳下一步動作。

```python
def my_policy(state):
    return "RIGHT"
```

## 2. 最重要的 state 欄位

```python
state["position"]          # 船的位置，例如 (0, 0)
state["base"]              # 基地位置
state["supplies"]          # 補給站位置 list
state["view"]              # 目前可見視野
state["fuel"]              # 剩餘油料
state["remaining_steps"]   # 剩餘步數
state["current_forecast"]  # 目前與未來 5 回合洋流
state["carried_points"]    # 目前身上寶藏分
```

## 3. 最簡單策略

```python
def my_policy(state):
    r, c = state["position"]
    br, bc = state["base"]

    # 如果已經拿到寶藏，立刻回基地
    if state["carried_points"] > 0:
        if c > bc:
            return "LEFT"
        if r > br:
            return "UP"
        if c < bc:
            return "RIGHT"
        if r < br:
            return "DOWN"
        return "STILL"

    # 否則簡單探索
    view = state["view"]
    k = len(view) // 2

    if view[k][k+1] not in ["R", "#"]:
        return "RIGHT"
    if view[k+1][k] not in ["R", "#"]:
        return "DOWN"
    if view[k][k-1] not in ["R", "#"]:
        return "LEFT"
    if view[k-1][k] not in ["R", "#"]:
        return "UP"
    return "STILL"
```

這個策略只能當起點。你需要改得更聰明。

## 4. 改良方向

### 方向 A：避開暗礁

看 `view` 中的上下左右，不要走向 `R` 或 `#`。

### 方向 B：拿到寶藏就回家

如果 `state["carried_points"] > 0`，就用座標差往基地移動。

### 方向 C：判斷油料

不要等油料快沒才回家。可以先用曼哈頓距離估算：

```python
dist = abs(r - br) + abs(c - bc)
if state["fuel"] <= dist + 5:
    # 應該回家或找補給站
```

### 方向 D：利用洋流

如果要往右，而現在洋流是 RIGHT，油耗是 0。  
如果現在洋流是 LEFT，往右油耗是 2，可能考慮 STILL 等一回合。

### 方向 E：記憶地圖

你可以在函數外建立全域變數：

```python
memory = {}
```

每次把看到的格子記下來，逐漸建立已知地圖。

### 方向 F：BFS 路徑搜尋

中後期最重要的進階技巧是 BFS：

```text
從目前位置出發
找最近的寶藏、基地或補給站
避開暗礁與地圖外
回傳路徑的第一步
```

## 5. 實驗建議

請不要只跑一次。你應該記錄：

```text
通過幾關
總分多少
在哪一關失敗
失敗原因是油料、撞礁、步數還是出界
改良前後分數是否提高
```
