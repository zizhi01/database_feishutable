# 图标文件说明

请在此目录下放置扩展图标文件。

## 图标要求

- 文件名：`icon.png`
- 格式：PNG
- 尺寸：建议 128x128 像素（Chrome 会自动缩放）

## 图标获取方式

1. **在线图标生成器**：
   - https://www.favicon-generator.org/
   - https://realfavicongenerator.net/

2. **设计工具**：
   - Figma
   - Sketch
   - Photoshop

3. **图标库**：
   - Flaticon
   - Icons8
   - Material Icons

## 临时方案

如果没有图标文件，扩展仍然可以正常工作，只是会显示默认的 Chrome 扩展图标。

## 快速创建

可以使用以下命令创建一个简单的占位图标（需要 ImageMagick）：

```bash
convert -size 128x128 xc:#667eea -fill white -gravity center -pointsize 72 -annotate +0+0 "📝" icon.png
```

或者使用 Python（需要 Pillow）：

```python
from PIL import Image, ImageDraw, ImageFont

img = Image.new('RGB', (128, 128), color='#667eea')
draw = ImageDraw.Draw(img)
# 添加文字或图标
img.save('icon.png')
```

