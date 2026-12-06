---
name: dd-psdfenceng
description: 把一张平面海报/位图按固定层级拆分为分层 PSD（01 文案、02 设计元素、03 主题物品、04 光影、05 背景），用背景色距离掩码 + 区域标注归类，输出多层 PSD 与透明底分层 PNG。触发场景：海报分层、PSD 拆解、位图分层抠图、把合成海报还原成可编辑图层、提取画面角色/照片/产品主体与装饰元素。
---

# 海报位图分层 PSD

## 概述

将单张合成海报拆成层级分明的分层 PSD：先做背景色检测与区域标注归类，再把各层导出为透明底栅格，最后打包成带中文层名的多层 PSD。分层口径与元素归类对照见 [references/layering-rules.md](references/layering-rules.md)。

## 工作流

### 1. 读图与标注

- 打开原图，记录尺寸与背景主色；若底部有横幅/色带，记录其深色。
- 逐区识别元素并归类：主体（角色/照片/包装盒/前景实物）、装饰 icon 与线条、独立文字与 logo。
- 确定主体是否需要贴合多边形轮廓；不规则主体用多边形，矩形主体用矩形框。

### 2. 配置分层脚本

编辑 `scripts/split_poster.py` 顶部 CONFIG：

- `SOURCE` / `OUT_DIR`：原图路径与输出目录；
- `BG_LIGHT` / `BG_DARK` / `BG_TOL`：背景主色、横幅色、判定阈值；
- `SUBJECT_RECTS`：主体矩形框 `(label, x1, y1, x2, y2)`；
- `SUBJECT_POLY`：不规则主体多边形顶点（无则留空）；
- `DECO_RECTS`：装饰元素框；`TEXT_RECTS`：文案框；
- `BANNER_FALLBACK_Y`：横幅区起始行，该区残余碎点归背景。

坐标以原图左上角为原点，可用带网格的参考图辅助定位。

### 3. 预览核对

运行 `python scripts/split_poster.py`，检查：

- `preview/composite_check.png`：重新合成是否与原图一致；
- `preview/layers/` 各层透明 PNG：主体完整、文字在位、装饰不串层；
- `preview/unknown.png`：残余像素是边缘碎边还是漏标元素；漏标则补框后重跑。

### 4. 打包 PSD

确认分层无误后，编辑 `scripts/package_psd.py` 中的 `PREV` / `OUT_DIR` / `PSD_NAME`，运行：

```bash
python scripts/package_psd.py
```

生成多层 PSD，并在 `分层PNG/` 目录导出各层透明底 PNG。

### 5. 验收

- PSD 面板自上而下为：01_文案 → 02_设计元素 → 03_主题物品 → 05_背景；光影层仅在图中有明显投影/明暗时建立，扁平画风忽略。
- 用 psd-tools 或 PS 打开复核：图层名正常、每层透明度通道存在、合成预览与原图一致。

## 脚本

- `scripts/psd_builder.py` — 多层 RGB PSD 写入器（透明通道 + Unicode 中文层名；内部已处理图层记录顺序反转，调用方按面板顶到底传层即可）。
- `scripts/split_poster.py` — 背景检测、区域归类、分层栅格与预览导出。
- `scripts/package_psd.py` — 读取分层数组，打包 PSD 并导出分层透明 PNG。

## 环境依赖

Python 3 + Pillow + numpy；打包 PSD 需 `pytoshop`（含 `six`）。可选 `psd-tools` 用于读回复核图层结构。

## 注意事项

- 这是位图自动分层底稿：毛发/轮廓边缘、相近色图标可能有残边，文字为位图不可编辑，需在 PS 中精修；详细局限见 [references/layering-rules.md](references/layering-rules.md)。
- 依附在主体/包装表面的印刷文字随主体保留，不拆到文案层。
