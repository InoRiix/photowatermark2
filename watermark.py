"""
watermark.py
水印处理核心逻辑实现
主要功能：图片导入、缩略图生成、水印（文本/图片）添加、布局、批量导出、模板管理等
依赖：Pillow
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
import json
from typing import Tuple, List, Optional

# -------------------- 图片管理 --------------------
class ImageItem:
    """
    图片对象，包含原图、缩略图、文件名等信息
    path: 图片文件路径
    filename: 文件名
    image: Pillow Image对象，原图
    thumbnail: Pillow Image对象，缩略图
    """
    def __init__(self, path: str):
        self.path = path  # 图片文件路径
        self.filename = os.path.basename(path)  # 文件名
        self.image = Image.open(path).convert('RGBA')  # 读取原图，转为RGBA
        self.thumbnail = self.image.copy()  # 生成缩略图
        self.thumbnail.thumbnail((128, 128))

# -------------------- 水印基类 --------------------
class WatermarkBase:
    """
    水印基类，定义通用属性和接口
    opacity: 透明度（0~1）
    position: 水印左上角坐标
    rotation: 旋转角度
    """
    def __init__(self, opacity: float = 1.0, position: Tuple[int, int] = (0, 0), rotation: float = 0):
        self.opacity = opacity  # 透明度
        self.position = position  # 位置
        self.rotation = rotation  # 旋转角度

    def apply(self, image: Image.Image) -> Image.Image:
        """将水印应用到图片，子类需实现"""
        raise NotImplementedError

# -------------------- 文本水印 --------------------
class TextWatermark(WatermarkBase):
    """
    文本水印对象
    text: 水印文本内容
    font_path: 字体路径
    font_size: 字号
    color: RGBA颜色元组
    shadow: 是否有阴影
    outline: 是否有描边
    """
    def __init__(self, text: str, font_path: str, font_size: int = 32, color: Tuple[int, int, int, int] = (0,0,0,255),
                 shadow: bool = False, outline: bool = False, **kwargs):
        super().__init__(**kwargs)
        self.text = text  # 文本内容
        self.font_path = font_path  # 字体路径
        self.font_size = font_size  # 字号
        self.color = color  # 颜色
        self.shadow = shadow  # 阴影
        self.outline = outline  # 描边

    def apply(self, image: Image.Image) -> Image.Image:
        # 创建透明图层用于绘制水印
        txt_layer = Image.new('RGBA', image.size, (255,255,255,0))
        draw = ImageDraw.Draw(txt_layer)
        font = ImageFont.truetype(self.font_path, self.font_size)
        x, y = self.position
        # 阴影效果
        if self.shadow:
            draw.text((x+2, y+2), self.text, font=font, fill=(0,0,0,int(self.color[3]*self.opacity*0.5)))
        # 描边效果
        if self.outline:
            for dx in [-1,0,1]:
                for dy in [-1,0,1]:
                    if dx != 0 or dy != 0:
                        draw.text((x+dx, y+dy), self.text, font=font, fill=(0,0,0,int(self.color[3]*self.opacity)))
        # 正文
        draw.text((x, y), self.text, font=font, fill=(self.color[0], self.color[1], self.color[2], int(self.color[3]*self.opacity)))
        # 旋转水印图层
        if self.rotation:
            txt_layer = txt_layer.rotate(self.rotation, expand=1)
        # 合成到原图
        return Image.alpha_composite(image.convert('RGBA'), txt_layer)

# -------------------- 图片水印 --------------------
class ImageWatermark(WatermarkBase):
    """
    图片水印对象
    watermark_image: Pillow Image对象，水印图片
    scale: 缩放比例
    """
    def __init__(self, watermark_image: Image.Image, scale: float = 1.0, **kwargs):
        super().__init__(**kwargs)
        self.watermark_image = watermark_image.convert('RGBA')  # 水印图片
        self.scale = scale  # 缩放比例

    def apply(self, image: Image.Image) -> Image.Image:
        wm = self.watermark_image.copy()  # 复制水印图片
        # 缩放水印
        w, h = wm.size
        wm = wm.resize((int(w*self.scale), int(h*self.scale)), Image.Resampling.LANCZOS)
        # 透明度处理
        alpha = wm.split()[3].point(lambda p: int(p * self.opacity))
        wm.putalpha(alpha)
        # 旋转水印
        if self.rotation:
            wm = wm.rotate(self.rotation, expand=1)
        # 粘贴到原图
        x, y = self.position
        base = image.convert('RGBA')
        base.paste(wm, (x, y), wm)
        return base

# -------------------- 布局与样式 --------------------
class WatermarkLayout:
    """
    水印布局与样式
    preset: 九宫格预设位置
    offset: 偏移量
    draggable: 是否可拖拽
    """
    PRESETS = {
        'top-left': (20, 20),
        'top-center': (0.5, 0),
        'top-right': (-20, 20),
        'center-left': (20, 0.5),
        'center': (0.5, 0.5),
        'center-right': (-20, 0.5),
        'bottom-left': (20, -20),
        'bottom-center': (0.5, -20),
        'bottom-right': (-20, -20),
    }
    def __init__(self, preset: str = 'bottom-right', offset: Tuple[int, int] = (0,0), draggable: bool = True):
        self.preset = preset  # 预设位置
        self.offset = offset  # 偏移量
        self.draggable = draggable  # 是否可拖拽

    def calc_position(self, image_size: Tuple[int, int], wm_size: Tuple[int, int]) -> Tuple[int, int]:
        """
        根据图片和水印尺寸、预设和偏移，计算水印左上角坐标
        image_size: (W, H)
        wm_size: (w, h)
        """
        W, H = image_size
        w, h = wm_size
        px, py = self.PRESETS.get(self.preset, (0,0))
        # 百分比支持（如0.5表示居中）
        x = int(px*W) if isinstance(px, float) else (W-w+px if px<0 else px)
        y = int(py*H) if isinstance(py, float) else (H-h+py if py<0 else py)
        x += self.offset[0]
        y += self.offset[1]
        return x, y

# -------------------- 模板配置 --------------------
class WatermarkTemplate:
    """
    水印模板对象
    name: 模板名
    type: 'text' 或 'image'
    config: 水印参数配置
    """
    def __init__(self, name: str, type_: str, config: dict):
        self.name = name  # 模板名
        self.type = type_  # 类型
        self.config = config  # 配置参数

    def to_dict(self):
        """序列化为字典"""
        return {'name': self.name, 'type': self.type, 'config': self.config}

    @staticmethod
    def from_dict(d):
        """从字典反序列化"""
        return WatermarkTemplate(d['name'], d['type'], d['config'])

class TemplateManager:
    """
    模板管理器，负责模板的保存、加载、删除等
    template_dir: 模板存储目录
    """
    def __init__(self, template_dir: str = 'templates'):
        self.template_dir = template_dir
        os.makedirs(template_dir, exist_ok=True)

    def save(self, template: WatermarkTemplate):
        """保存模板到本地json文件"""
        path = os.path.join(self.template_dir, f'{template.name}.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(template.to_dict(), f, ensure_ascii=False, indent=2)

    def load(self, name: str) -> Optional[WatermarkTemplate]:
        """加载指定模板"""
        path = os.path.join(self.template_dir, f'{name}.json')
        if not os.path.exists(path):
            return None
        with open(path, 'r', encoding='utf-8') as f:
            d = json.load(f)
        return WatermarkTemplate.from_dict(d)

    def list_templates(self) -> List[str]:
        """列出所有模板名"""
        return [f[:-5] for f in os.listdir(self.template_dir) if f.endswith('.json')]

    def delete(self, name: str):
        """删除指定模板"""
        path = os.path.join(self.template_dir, f'{name}.json')
        if os.path.exists(path):
            os.remove(path)

# -------------------- 批量处理与导出 --------------------
def apply_watermark(image: Image.Image, watermark: WatermarkBase, layout: WatermarkLayout) -> Image.Image:
    """
    计算水印位置并应用到图片，返回合成后的新图片
    image: Pillow Image对象，原图
    watermark: 水印对象
    layout: 布局对象
    """
    # 计算文本水印的实际像素尺寸，确定位置
    if isinstance(watermark, TextWatermark):
        font = ImageFont.truetype(watermark.font_path, watermark.font_size)
        bbox = font.getbbox(watermark.text)
        text_size = (bbox[2] - bbox[0], bbox[3] - bbox[1])
        pos = layout.calc_position(image.size, text_size)
        watermark.position = pos
    # 计算图片水印的缩放后尺寸，确定位置
    elif isinstance(watermark, ImageWatermark):
        wm = watermark.watermark_image.copy()
        w, h = wm.size
        w, h = int(w*watermark.scale), int(h*watermark.scale)
        pos = layout.calc_position(image.size, (w, h))
        watermark.position = pos
    # 应用水印，返回新图片
    return watermark.apply(image)

def export_images(images: List[ImageItem], watermark: WatermarkBase, layout: WatermarkLayout,
                   export_dir: str, fmt: str = 'PNG', name_rule: str = 'suffix', suffix: str = '_wm', quality: int = 90):
    """
    批量为图片添加水印并导出到指定目录。

    参数：
        images: List[ImageItem] - 需要处理的图片对象列表。
        watermark: WatermarkBase - 水印对象（文本或图片水印）。
        layout: WatermarkLayout - 水印布局参数。
        export_dir: str - 导出图片的目标文件夹。
        fmt: str - 导出图片格式，'PNG' 或 'JPEG'。
        name_rule: str - 文件命名规则，'suffix'（后缀）、'prefix'（前缀）、'origin'（原名）。
        suffix: str - 文件名后缀（如 '_wm'）。
        quality: int - JPEG 格式下的图片质量（1-100）。
    """
    # 创建导出目录（如果不存在则自动创建）
    os.makedirs(export_dir, exist_ok=True)
    # 遍历所有图片对象
    for img_item in images:
        # 对每张图片应用水印，返回处理后的新图片
        out_img = apply_watermark(img_item.image, watermark, layout)
        # 拆分原文件名和扩展名
        name, ext = os.path.splitext(img_item.filename)
        # 根据命名规则生成新文件名
        if name_rule == 'suffix':
            # 原名+后缀
            out_name = f'{name}{suffix}.{fmt.lower()}'
        elif name_rule == 'prefix':
            # 前缀+原名
            out_name = f'{suffix}{name}.{fmt.lower()}'
        else:
            # 保留原名
            out_name = f'{name}.{fmt.lower()}'
        # 拼接导出文件的完整路径
        out_path = os.path.join(export_dir, out_name)
        # 保存图片
        if fmt.upper() == 'JPEG':
            # JPEG 不支持透明通道，需转为 RGB
            out_img = out_img.convert('RGB')
            # 保存为 JPEG，指定压缩质量
            out_img.save(out_path, fmt, quality=quality)
        else:
            # 其他格式（如 PNG）直接保存
            out_img.save(out_path, fmt)

# -------------------- 示例 --------------------
# 具体UI层调用时可参考如下：
# images = [ImageItem(path) for path in image_paths]
# watermark = TextWatermark(text='示例', font_path='assets/simhei.ttf', font_size=32, color=(255,0,0,128), opacity=0.5)
# layout = WatermarkLayout(preset='bottom-right', offset=(10,10))
# export_images(images, watermark, layout, export_dir='output', fmt='PNG')
