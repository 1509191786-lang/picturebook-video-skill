# 出图 prompt 模板

模型：`agnes-image-2.5-flash`，`--size 2K --ratio 16:9`，出 2624×1472 PNG。

## 风格块（每条 prompt 都带，一字不改）

```
1920s British children's picture-book illustration, fine pen-and-ink line work with soft
transparent watercolour washes, warm cream paper texture, muted low-saturation palette,
gentle hand-drawn hatching, no outlines thicker than a hair, calm and quiet mood.
```

## 设定图模板

```
<Character sheet: one character, full body, three-quarter view>.
<特征串>, no clothing, no accessories.
[风格块]
Plain cream background, soft even light. Single character only, centered, whole body in frame.
No text, no letters, no logo, no watermark, no border, no frame.
```

特征串示例（小兔子）：`a small rabbit with short pale grey-brown fur, a white belly, round black eyes, and a left ear tip that droops slightly`

产出存 `images/00_character.png`，只当参考图，不进片。

## 分镜模板

```
<One scene: 主体 + 动作 + 环境 + 光线>.
The same rabbit as the reference image: short pale grey-brown fur, white belly, round black
eyes, left ear tip drooping slightly. NOT orange, NOT a bear, NOT wearing clothes.
[风格块]
One single scene, full frame composition, subject small in the frame with generous empty
paper around it, 16:9. No character sheet, no repeated copies of the character, no panels,
no grid, no second character unless named above. No text, no letters, no signature, no
watermark, no border.
```

### 已跑通的分镜写法（《勇敢的小兔子》）

| # | 画面句 |
|---|---|
| 1 | The rabbit crouches at the mouth of a hollow in an old tree, only its two ears showing, a single leaf falling in front of it; overcast late-autumn light |
| 2 | Evening, low rain clouds; a fallen branch pins a small brown field mouse; the rabbit stands a few steps away looking at it |
| 3 | In light rain the rabbit stands still, legs trembling, ears pressed flat along its back, staring at the branch |
| 4 | The rabbit grips the branch with its teeth and drags it aside, the field mouse squeezing out from underneath |
| 5 | The rain has stopped; the two small animals sit side by side at the tree hollow, a thin scratch line on the rabbit's paw |
| 6 | Night, clear starry sky; the rabbit stands at the hollow looking into the distance, both ears standing up |

## 必须重画的情况

- 画面出现 2~6 格排版，或同一角色出现两份以上。
- 出现角色设定图里没有的配饰、衣服、颜色（模型爱把参考图的版式一起抄）。
- 出现任何文字、数字、签名、水印、边框。
- 主体占满画面、没有留白（推拉会撞边）。
- 儿童不宜：尖牙、血、黑影、夸张的惊恐表情。

重画时存 `0X_name_v2.png`，用新文件名，别覆盖。
