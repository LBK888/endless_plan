# Ocean Probe Challenge：海洋探勘 AI 挑戰

這是一個適合基礎 Python 程式設計課的 Colab 離線策略遊戲作業。

學生只需要撰寫自己的策略函數，控制探測船在無限生成、固定 random seed 的關卡中取得寶藏並返回基地。

## Windows UI exe打包版，直接可玩
<img width="1314" height="863" alt="image" src="https://github.com/user-attachments/assets/df78d2d7-3290-4367-baf2-9709e0731828" />
release v1.0

## 快速開始

```python
from ocean_games import game_ocean, print_view

state = game_ocean()          # 從第 1 關重新開始
state = game_ocean(level=-1)  # Demo -1
state = game_ocean(move="RIGHT")
print_view(state)
```

## 主要 API

```python
game_ocean(level=None, move=None, pic=False)
```

### 參數

| 參數 | 用法 |
|---|---|
| `level=None` | `game_ocean()` 代表從第 1 關重新開始 |
| `level=-1,-2,-3` | 三個內建教學 demo 關卡 |
| `level>=1` | 學生版會忽略指定正式關卡，統一從第 1 關開始 |
| `move="UP"` | 執行一步移動 |
| `pic=True` | 回傳 PIL 圖片在 `state["pic"]` |

合法 move：

```text
UP, DOWN, LEFT, RIGHT, STILL
```

## 回傳 dict 主要欄位

```python
{
    "level": 1,
    "status": "play",          # play, pass, end
    "last_level_score": 0,
    "total_score": 0,
    "passed_levels": 0,
    "position": (0, 0),
    "base": (0, 0),
    "supplies": [(7, 7), ...],
    "view": [[...], [...], [...]],
    "max_steps": 100,
    "remaining_steps": 100,
    "fuel_capacity": 25,
    "fuel": 25,
    "fuel_spent": 0,
    "carried_points": 0,
    "current_forecast": ["RIGHT", "RIGHT", "0", ...],
    "map_size": (8, 8),
    "message": "..."
}
```

## 遊戲符號

| 符號 | 意義 |
|---|---|
| `B` | 基地 |
| `S` | 補給站 |
| `R` | 暗礁，撞上會失敗 |
| `t` | 小寶藏，寶藏分 1 |
| `T` | 大寶藏，寶藏分 2 |
| `A` | 探測船 |
| `.` | 普通海域 |
| `#` | 視野外或地圖外 |

## 過關與失敗

過關條件：

```text
至少取得一個寶藏，並回到基地。
```

若沒有取得寶藏就回到基地：

```text
自動補滿油料，但不過關。
```

失敗條件：

```text
總步數用完
油料用完
航向暗礁
航出地圖
```

## 計分

每關成功通過時：

```text
關卡分數 = (剩餘總步數 - 總油料消耗) * 寶藏總分 + 關卡數
```

小寶藏 1 分，大寶藏 2 分。

遊戲總分是所有成功通過關卡的分數加總。失敗後遊戲結束。

## 關卡生成

正式關卡 `level >= 1`：

```python
size = 8 + (level - 1) // 23
max_steps = 100 + 2 * (level - 1)
view_size = 3 + 2 * ((level - 1) // 93)
supply_count = floor((size * size) ** 0.4)
reef_count = 8 + (level - 1) // 11
small_treasure_count = 2 + (level - 1) // 37
big_treasure_count = 1 + (level - 1) // 47
fuel_capacity = 25
```

注意：原始設計要求 8x8 一開始有 5 個補給站，且補給站彼此和基地距離都至少 8。這在數學上無法穩定成立，因此本引擎會先嘗試距離 8；若放不滿，逐步降低最小距離，但仍會盡量分散。

## 洋流

每回合可看到未來 6 個洋流方向：

```text
[current, next1, next2, next3, next4, next5]
```

方向共有：

```text
UP, DOWN, LEFT, RIGHT, 0
```

油耗：

```text
順洋流移動：0
逆洋流移動：2
不順不逆：1
STILL：0，但消耗一步
```

## 建議學生策略方向

初階：

```text
避開暗礁
看到寶藏就拿
拿到寶藏就回基地
油料不足就找補給站或基地
```

中階：

```text
記錄已知地圖
用 BFS 找寶藏、基地、補給站
用剩餘油料判斷是否返航
根據洋流判斷是否等待 STILL
```

進階：

```text
用 Dijkstra / A* 計算油耗成本
評估寶藏分數 / 路徑成本
建立補給站網絡
分析固定 seed 關卡規律，但避免硬編答案
```
