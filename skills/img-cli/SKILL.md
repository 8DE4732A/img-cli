---
name: img-cli
description: 当用户需要生成图片、创建图片、用文字描述画图、修改图片、编辑图片、给图片加元素、替换图片背景时使用本技能，包括"生成图片"、"画一张"、"文生图"、"改图"、"编辑图片"、"img-cli"、"image generation"、"image edit"等请求。
allowed-tools:
  - Bash(img-cli generate *)
  - Bash(img-cli edit *)
---

# 图片生成与编辑（img-cli）

通过 `img-cli` 调用 OpenAI Images API 生成或编辑图片。

## 安装说明

使用 `uv`（推荐）或 `pip` 进行安装：

```bash
# 使用 uv 工具安装（推荐）
uv tool install img-cli

# 或通过 pip 安装
pip install img-cli
```

> **认证说明：** 所有命令需要 `~/.img_gen/auth.json` 中配置 `api_key` 和 `api_base`。
> 若报错"未找到认证文件"，请创建该文件：
> ```bash
> mkdir -p ~/.img_gen
> echo '{"api_key":"sk-xxx","api_base":"https://api.openai.com/v1"}' > ~/.img_gen/auth.json
> ```

---

## 命令总览

| 命令 | 说明 |
|---|---|
| `img-cli generate <prompt>` | 文字描述生成图片 |
| `img-cli edit <prompt>` | 根据描述修改已有图片 |

---

## 命令参考

### `img-cli generate`

根据文字描述生成图片。

```bash
img-cli generate <prompt> [OPTIONS]
```

| 参数 | 默认值 | 说明 |
|---|---|---|
| `prompt` | 必填 | 图片描述，支持中文和英文 |
| `--model` / `-m` | `gpt-image-2` | 模型（目前仅支持 `gpt-image-2`） |
| `--size` / `-s` | `1024x1024` | 尺寸，见下方支持列表 |
| `--quality` / `-q` | 无 | 质量，见下方支持列表 |
| `--n` / `-n` | `1` | 生成数量（`dall-e-3` 固定为 1） |
| `--output` / `-o` | `.`（当前目录） | 输出目录 |
| `--format` | `png` | 输出格式：`png` / `jpeg` / `webp`（仅 `gpt-image-1` 有效） |

**gpt-image-2 支持的尺寸：** `1024x1024` / `1536x1024` / `1024x1536` / `auto`

**gpt-image-2 支持的 quality：** `low` / `medium` / `high` / `auto`

**示例：**

```bash
# 使用默认模型（dall-e-3）生成
img-cli generate "一只戴墨镜的猫坐在沙滩上" --output ~/Desktop

# 生成横版高清图
img-cli generate "a futuristic city at sunset" -m dall-e-3 -s 1792x1024 -q hd -o ~/Desktop

# 使用 gpt-image-1 生成高质量图片
img-cli generate "产品白底宣传图，简洁风格" -m gpt-image-1 -q high -o ~/Desktop
```

---

### `img-cli edit`

根据文字描述修改已有图片。支持本地文件路径和网络图片 URL。

```bash
img-cli edit <prompt> --image <路径或URL> [OPTIONS]
```

| 参数 | 默认值 | 说明 |
|---|---|---|
| `prompt` | 必填 | 修改描述 |
| `--image` / `-i` | 必填 | 原图：本地文件路径或 HTTP URL |
| `--mask` | 无 | 蒙版图（PNG，透明区域为待编辑区域）：本地路径或 URL |
| `--model` / `-m` | `gpt-image-2` | 模型（目前仅支持 `gpt-image-2`） |
| `--size` / `-s` | `auto` | 尺寸 |
| `--quality` / `-q` | `auto` | 质量（仅 `gpt-image-1`） |
| `--n` / `-n` | `1` | 生成数量 |
| `--output` / `-o` | `.`（当前目录） | 输出目录 |
| `--format` | `png` | 输出格式（仅 `gpt-image-1`） |

**关于蒙版（mask）：**
- 蒙版为 PNG 格式，尺寸必须与原图相同
- **透明区域（alpha=0）** = 需要编辑的区域
- **不透明区域** = 保持原样的区域
- 不传 mask 时，模型自动判断需要修改的区域

**示例：**

```bash
# 修改本地图片（全图编辑）
img-cli edit "给猫戴上一顶帽子" --image ~/Desktop/cat.png --output ~/Desktop

# 修改网络图片
img-cli edit "替换背景为星空" --image https://example.com/photo.jpg -o ~/Desktop

# 带蒙版的精确编辑（只修改透明区域）
img-cli edit "用一朵玫瑰替换这里" --image ~/photo.png --mask ~/mask.png -o ~/Desktop

# 使用 dall-e-2 编辑（低成本场景）
img-cli edit "remove the background" --image ~/item.png -m dall-e-2 -o ~/Desktop
```

---

## 标准使用流程

### 场景一：文字生成图片

```bash
# 1. 直接生成，保存到当前目录
img-cli generate "一只在雪地里奔跑的柴犬，卡通风格"

# 2. 指定输出目录和更高质量
img-cli generate "一只在雪地里奔跑的柴犬，卡通风格" -q hd -o ~/Desktop/output
```

### 场景二：修改已有图片

```bash
# 1. 先确认图片路径可访问
ls ~/Desktop/photo.png   # 本地文件

# 2. 执行编辑
img-cli edit "将背景替换为办公室环境" --image ~/Desktop/photo.png -o ~/Desktop/output
```

### 场景三：网络图片直接编辑

```bash
# 直接传入图片 URL，无需手动下载
img-cli edit "添加一个太阳" --image https://example.com/landscape.jpg -o ~/Desktop
```

---

## 输出说明

- 生成的图片保存到 `--output` 指定目录，文件名格式为 `img_<时间戳>_<序号>.<格式>`
- 每次调用在 `~/.img_gen/img.log` 写入审计记录（JSON Lines 格式）
- `dall-e-3` 会输出 **修订后的 prompt**（模型对原始描述的优化版本）
- 输出耗时可能较长比如3-4分钟

---

## 常见问题

| 问题 | 原因 | 解决方式 |
|---|---|---|
| "未找到认证文件" | `~/.img_gen/auth.json` 不存在 | 按提示创建配置文件 |
| `dall-e-3` 只能生成 1 张 | API 限制，`n` 固定为 1 | 多次执行命令 |
| 图片 URL 下载超时 | 网络问题或 URL 失效 | 先手动下载为本地文件再使用 |
| "invalid size" 错误 | 尺寸与模型不匹配 | 参考上方模型能力对比表 |
