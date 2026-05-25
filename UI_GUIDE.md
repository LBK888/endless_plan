# Ocean Probe Challenge UI Guide

## 目標

駕駛探測船在海圖中尋找寶藏(Treasure)，把寶藏帶回基地(Base)即可通過目前關卡。

## 操作

- 方向鍵或 WASD：移動
- Space：原地停留(STILL)
- M：開關背景音樂
- R：重新開始目前關卡
- Esc：離開遊戲

## 首頁

- `TUTORIAL 教學`：依序進入 `level -1`, `level -2`, `level -3` 三個教學關卡，完成後回到首頁。
- `START 開始`：從正式第 1 關開始挑戰。

## 板塊

- Base：基地，帶著寶藏回到這裡即可過關；沒有寶藏時可補滿燃料。
- Supply：補給站，位置一開始公開，抵達即可補滿燃料。
- Reef：暗礁，撞上會立刻 Game Over。
- Treasure s：小寶藏，價值 1 點。
- Treasure l：大寶藏，價值 2 點。
- Ocean：一般海洋。
- Mist：尚未探索的迷霧區域。
- Wall：地圖外牆，撞上會立刻 Game Over。

## 洋流(Current)

面板會顯示目前洋流(Current)與未來預測(Forecast)。順著洋流移動較省油，逆流移動較耗油；原地停留(STILL)不耗油。

## 失敗條件

遊戲有三種主要失敗原因：

- Fuel 用完。
- 撞上 Reef。
- 撞上 Wall。

## 計分

過關分數：

```text
(剩餘步數 - 已耗油量) x 寶藏點數 + Level
```

寶藏點數為目前帶回基地的寶藏總值：小寶藏 `s = 1`，大寶藏 `l = 2`。

## UI 提示

- 主畫面右側面板會顯示 Fuel、Steps、Current、Forecast、Score、Position 等資訊。
- 迷你地圖會標示船的位置與 Base，方便掌握自己在整張地圖中的相對位置。
- 看過的區域會保留開圖記憶，不會重新被 Mist 蓋住。
