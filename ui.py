
"""
ui.py
基于 PyQt5 的图片水印处理应用界面主模块
"""
import sys
from PyQt5 import QtWidgets, QtCore, QtGui
from typing import List, Tuple
from watermark import ImageItem, TextWatermark, ImageWatermark, WatermarkLayout, apply_watermark, export_images
from setting import save_settings, load_settings

# -------------------- 数据结构定义 --------------------
class WatermarkParam:
    """水印参数数据结构"""
    def __init__(self):
        self.type = 'text'  # 'text' 或 'image'
        self.text = ''
        self.font_path = 'assets/simhei.ttf'
        self.font_size = 32
        self.color = QtGui.QColor(0, 0, 0, 128)
        self.opacity = 0.5
        self.shadow = False
        self.outline = False
        self.image_path = ''
        self.scale = 1.0
        self.rotation = 0.0

class LayoutParam:
    """布局参数数据结构"""
    def __init__(self):
        self.preset = 'bottom-right'
        self.offset = (10, 10)
        self.draggable = True

class ExportParam:
    """导出参数数据结构"""
    def __init__(self):
        self.output_dir = ''
        self.format = 'PNG'
        self.name_rule = 'suffix'
        self.prefix = ''
        self.suffix = '_wm'
        self.quality = 90

class ImageListWidget(QtWidgets.QListWidget):
    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    """
    支持拖拽导入图片的自定义 QListWidget
    """
    def __init__(self, parent=None, add_images_callback=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.add_images_callback = add_images_callback

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            import os
            if os.path.isdir(path):
                for fname in os.listdir(path):
                    if fname.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff')):
                        paths.append(os.path.join(path, fname))
            elif path.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff')):
                paths.append(path)
        if paths and self.add_images_callback:
            self.add_images_callback(paths)
        


# -------------------- 主窗口与核心面板 --------------------
class MainWindow(QtWidgets.QMainWindow):
    def closeEvent(self, event):
        # 退出时自动保存到last_settings.json
        from setting import save_settings
        save_settings(self.get_settings_dict())
        event.accept()
    """
    主窗口，负责整体布局与调度。
    包含图片列表、参数面板、预览区、导出设置、模板管理等核心组件。
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle('图片水印处理工具')
        self.resize(1200, 800)
        # 数据
        self.images: List[ImageItem] = []
        self.watermark_param = WatermarkParam()
        self.layout_param = LayoutParam()
        self.export_param = ExportParam()
        # UI 组件
        self.init_ui()
        # 启动时自动加载last_settings.json
        from setting import load_settings
        d = load_settings()
        self.apply_settings_dict(d)

    def init_ui(self):
        # 主分割布局
        central = QtWidgets.QWidget()
        hbox = QtWidgets.QHBoxLayout(central)
        # 左侧：图片列表及导入按钮
        left_vbox = QtWidgets.QVBoxLayout()
        self.add_img_btn = QtWidgets.QPushButton('添加图片/文件夹')
        self.add_img_btn.clicked.connect(self.open_file_dialog)
        left_vbox.addWidget(self.add_img_btn)
        self.image_list = ImageListWidget(add_images_callback=self.add_images)
        self.image_list.setIconSize(QtCore.QSize(64, 64))
        self.image_list.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.image_list.itemSelectionChanged.connect(self.on_image_selected)
        left_vbox.addWidget(self.image_list, 1)
        hbox.addLayout(left_vbox, 2)
        # 中间：预览区
        self.preview_label = QtWidgets.QLabel('预览区')
        self.preview_label.setAlignment(QtCore.Qt.AlignCenter)
        self.preview_label.setMinimumSize(400, 400)
        hbox.addWidget(self.preview_label, 5)
        # 右侧：参数与导出
        vbox = QtWidgets.QVBoxLayout()
        # 设置按钮区（最上方）
        btn_hbox = QtWidgets.QHBoxLayout()
        self.save_setting_btn = QtWidgets.QPushButton('保存设置')
        self.save_setting_btn.clicked.connect(self.save_settings_to_file)
        btn_hbox.addWidget(self.save_setting_btn)
        self.load_setting_btn = QtWidgets.QPushButton('加载设置')
        self.load_setting_btn.clicked.connect(self.load_settings_from_file)
        btn_hbox.addWidget(self.load_setting_btn)
        btn_hbox.addStretch(1)
        vbox.addLayout(btn_hbox)
        # 水印参数面板
        self.param_panel = self.create_param_panel()
        vbox.addWidget(self.param_panel)
        # 布局参数面板
        self.layout_panel = self.create_layout_panel()
        vbox.addWidget(self.layout_panel)
        # 导出面板
        self.export_panel = self.create_export_panel()
        vbox.addWidget(self.export_panel)
        vbox.addStretch(1)
        hbox.addLayout(vbox, 3)
        self.setCentralWidget(central)
    def get_settings_dict(self):
        # 获取当前界面参数，转为dict用于保存
        color = self.watermark_param.color
        return {
            'type': self.watermark_param.type,
            'text': self.watermark_param.text,
            'font_size': self.watermark_param.font_size,
            'color': [color.red(), color.green(), color.blue(), color.alpha()],
            'opacity': self.watermark_param.opacity,
            'shadow': self.watermark_param.shadow,
            'outline': self.watermark_param.outline,
            'scale': self.watermark_param.scale,
            'rotation': self.watermark_param.rotation,
            'preset': self.layout_param.preset,
            'offset_x': self.layout_param.offset[0],
            'offset_y': self.layout_param.offset[1],
            'image_path': self.watermark_param.image_path
        }

    def apply_settings_dict(self, d):
        # 应用dict到界面参数
        self.watermark_param.type = d.get('type', 'text')
        self.type_combo.setCurrentIndex(0 if self.watermark_param.type == 'text' else 1)
        self.watermark_param.text = d.get('text', '')
        self.text_edit.setText(self.watermark_param.text)
        self.watermark_param.font_size = d.get('font_size', 32)
        self.font_size_spin.setValue(self.watermark_param.font_size)
        c = d.get('color', [0,0,0,128])
        self.watermark_param.color = QtGui.QColor(*c)
        rgba = f'rgb({c[0]},{c[1]},{c[2]})'
        self.color_preview.setStyleSheet(f'background: {rgba}; border: 1px solid #888;')
        self.watermark_param.opacity = d.get('opacity', 0.5)
        self.opacity_slider.setValue(int(self.watermark_param.opacity*100))
        self.watermark_param.shadow = d.get('shadow', False)
        self.shadow_check.setChecked(self.watermark_param.shadow)
        self.watermark_param.outline = d.get('outline', False)
        self.outline_check.setChecked(self.watermark_param.outline)
        self.watermark_param.scale = d.get('scale', 1.0)
        self.scale_slider.setValue(int(self.watermark_param.scale*100))
        self.watermark_param.rotation = d.get('rotation', 0.0)
        self.rotation_slider.setValue(int(self.watermark_param.rotation))
        self.layout_param.preset = d.get('preset', 'bottom-right')
        self.preset_combo.setCurrentText(self.layout_param.preset)
        self.layout_param.offset = (d.get('offset_x', 10), d.get('offset_y', 10))
        self.offset_x_slider.setValue(self.layout_param.offset[0])
        self.offset_y_slider.setValue(self.layout_param.offset[1])
        self.watermark_param.image_path = d.get('image_path', '')
        if self.watermark_param.image_path:
            self.update_wmimg_preview(self.watermark_param.image_path)
        self.update_preview()

    def save_settings_to_file(self):
        from setting import save_settings_to_file
        save_settings_to_file(self.get_settings_dict(), self)

    def load_settings_from_file(self):
        from setting import load_settings_from_file
        load_settings_from_file(self.apply_settings_dict, self)

    def open_file_dialog(self):
        # 支持多选图片和选择文件夹
        files, _ = QtWidgets.QFileDialog.getOpenFileNames(self, '选择图片', '', '图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff)')
        # 选择文件夹
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, '选择文件夹')
        paths = []
        if files:
            paths.extend(files)
        if folder:
            # 遍历文件夹下所有支持的图片
            import os
            for fname in os.listdir(folder):
                if fname.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff')):
                    paths.append(os.path.join(folder, fname))
        if paths:
            self.add_images(paths)

    # 原 dragEnterEvent 和 dropEvent 已由 ImageListWidget 处理，无需在 MainWindow 中定义

    def create_param_panel(self):
        group = QtWidgets.QGroupBox('水印参数')
        layout = QtWidgets.QFormLayout(group)
        # 水印类型
        self.type_combo = QtWidgets.QComboBox()
        self.type_combo.addItems(['文本水印', '图片水印'])
        self.type_combo.currentIndexChanged.connect(self.on_type_changed)
        layout.addRow('类型', self.type_combo)
        # 文本内容
        self.text_edit = QtWidgets.QLineEdit()
        self.text_edit.textChanged.connect(self.on_param_changed)
        layout.addRow('文本', self.text_edit)
        # 字体大小
        self.font_size_spin = QtWidgets.QSpinBox()
        self.font_size_spin.setRange(8, 200)
        self.font_size_spin.setValue(32)
        self.font_size_spin.valueChanged.connect(self.on_param_changed)
        layout.addRow('字号', self.font_size_spin)
        # 颜色
        color_hbox = QtWidgets.QHBoxLayout()
        self.color_btn = QtWidgets.QPushButton('选择颜色')
        self.color_btn.clicked.connect(self.on_color_pick)
        color_hbox.addWidget(self.color_btn)
        self.color_preview = QtWidgets.QLabel()
        self.color_preview.setFixedSize(24, 24)
        self.color_preview.setStyleSheet('background: black; border: 1px solid #888;')
        color_hbox.addWidget(self.color_preview)
        color_hbox.addStretch(1)
        color_widget = QtWidgets.QWidget()
        color_widget.setLayout(color_hbox)
        layout.addRow('颜色', color_widget)
        # 选择水印图片按钮及缩略图
        wmimg_hbox = QtWidgets.QHBoxLayout()
        self.image_path_btn = QtWidgets.QPushButton('选择水印图片')
        self.image_path_btn.clicked.connect(self.on_image_pick)
        wmimg_hbox.addWidget(self.image_path_btn)
        self.wmimg_preview = QtWidgets.QLabel()
        self.wmimg_preview.setFixedSize(48, 48)
        self.wmimg_preview.setStyleSheet('border: 1px solid #888; background: #eee;')
        wmimg_hbox.addWidget(self.wmimg_preview)
        wmimg_hbox.addStretch(1)
        wmimg_widget = QtWidgets.QWidget()
        wmimg_widget.setLayout(wmimg_hbox)
        layout.addRow('水印图片', wmimg_widget)
        # 透明度
        opacity_hbox = QtWidgets.QHBoxLayout()
        self.opacity_min_label = QtWidgets.QLabel('0')
        opacity_hbox.addWidget(self.opacity_min_label)
        self.opacity_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(50)
        self.opacity_slider.valueChanged.connect(self.on_param_changed)
        opacity_hbox.addWidget(self.opacity_slider, 1)
        self.opacity_max_label = QtWidgets.QLabel('100')
        opacity_hbox.addWidget(self.opacity_max_label)
        opacity_widget = QtWidgets.QWidget()
        opacity_widget.setLayout(opacity_hbox)
        layout.addRow('透明度', opacity_widget)
        # 阴影
        self.shadow_check = QtWidgets.QCheckBox('阴影')
        self.shadow_check.stateChanged.connect(self.on_param_changed)
        layout.addRow(self.shadow_check)
        # 描边
        self.outline_check = QtWidgets.QCheckBox('描边')
        self.outline_check.stateChanged.connect(self.on_param_changed)
        layout.addRow(self.outline_check)
        # 缩放（带端点标签）
        scale_hbox = QtWidgets.QHBoxLayout()
        self.scale_min_label = QtWidgets.QLabel('10')
        scale_hbox.addWidget(self.scale_min_label)
        self.scale_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.scale_slider.setRange(10, 300)
        self.scale_slider.setValue(100)
        self.scale_slider.valueChanged.connect(self.on_param_changed)
        scale_hbox.addWidget(self.scale_slider, 1)
        self.scale_max_label = QtWidgets.QLabel('300')
        scale_hbox.addWidget(self.scale_max_label)
        scale_widget = QtWidgets.QWidget()
        scale_widget.setLayout(scale_hbox)
        layout.addRow('缩放', scale_widget)
        # 旋转（滑块）
        rot_hbox = QtWidgets.QHBoxLayout()
        self.rotation_min_label = QtWidgets.QLabel('0')
        rot_hbox.addWidget(self.rotation_min_label)
        self.rotation_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.rotation_slider.setRange(0, 360)
        self.rotation_slider.setValue(0)
        self.rotation_slider.valueChanged.connect(self.on_param_changed)
        rot_hbox.addWidget(self.rotation_slider, 1)
        self.rotation_max_label = QtWidgets.QLabel('360')
        rot_hbox.addWidget(self.rotation_max_label)
        rot_widget = QtWidgets.QWidget()
        rot_widget.setLayout(rot_hbox)
        layout.addRow('旋转', rot_widget)
        return group

    def create_layout_panel(self):
        group = QtWidgets.QGroupBox('布局参数')
        layout = QtWidgets.QFormLayout(group)
        # 九宫格预设
        self.preset_combo = QtWidgets.QComboBox()
        self.preset_combo.addItems(['top-left','top-center','top-right','center-left','center','center-right','bottom-left','bottom-center','bottom-right'])
        self.preset_combo.currentIndexChanged.connect(self.on_layout_changed)
        layout.addRow('预设', self.preset_combo)
        # X偏移（滑块）
        x_hbox = QtWidgets.QHBoxLayout()
        self.offset_x_min_label = QtWidgets.QLabel('-500')
        x_hbox.addWidget(self.offset_x_min_label)
        self.offset_x_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.offset_x_slider.setRange(-500, 500)
        self.offset_x_slider.setValue(10)
        self.offset_x_slider.valueChanged.connect(self.on_layout_changed)
        x_hbox.addWidget(self.offset_x_slider, 1)
        self.offset_x_max_label = QtWidgets.QLabel('500')
        x_hbox.addWidget(self.offset_x_max_label)
        x_widget = QtWidgets.QWidget()
        x_widget.setLayout(x_hbox)
        layout.addRow('X偏移', x_widget)
        # Y偏移（滑块）
        y_hbox = QtWidgets.QHBoxLayout()
        self.offset_y_min_label = QtWidgets.QLabel('-500')
        y_hbox.addWidget(self.offset_y_min_label)
        self.offset_y_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.offset_y_slider.setRange(-500, 500)
        self.offset_y_slider.setValue(10)
        self.offset_y_slider.valueChanged.connect(self.on_layout_changed)
        y_hbox.addWidget(self.offset_y_slider, 1)
        self.offset_y_max_label = QtWidgets.QLabel('500')
        y_hbox.addWidget(self.offset_y_max_label)
        y_widget = QtWidgets.QWidget()
        y_widget.setLayout(y_hbox)
        layout.addRow('Y偏移', y_widget)
        return group

    def create_export_panel(self):
        group = QtWidgets.QGroupBox('导出设置')
        layout = QtWidgets.QFormLayout(group)
        # 输出目录
        self.output_dir_edit = QtWidgets.QLineEdit()
        layout.addRow('输出目录', self.output_dir_edit)
        # 格式
        self.format_combo = QtWidgets.QComboBox()
        self.format_combo.addItems(['PNG', 'JPEG'])
        layout.addRow('格式', self.format_combo)
        # 命名规则
        self.name_rule_combo = QtWidgets.QComboBox()
        self.name_rule_combo.addItems(['suffix', 'prefix', 'origin'])
        layout.addRow('命名规则', self.name_rule_combo)
        # 前缀/后缀
        self.prefix_edit = QtWidgets.QLineEdit()
        self.suffix_edit = QtWidgets.QLineEdit('_wm')
        layout.addRow('前缀', self.prefix_edit)
        layout.addRow('后缀', self.suffix_edit)
        # JPEG质量
        self.quality_spin = QtWidgets.QSpinBox()
        self.quality_spin.setRange(10, 100)
        self.quality_spin.setValue(90)
        layout.addRow('JPEG质量', self.quality_spin)
        # 导出按钮
        self.export_btn = QtWidgets.QPushButton('批量导出')
        self.export_btn.clicked.connect(self.on_export)
        layout.addRow(self.export_btn)
        return group

    # -------------------- 事件处理 --------------------
    def on_image_selected(self):
        self.update_preview()

    def on_type_changed(self):
        self.watermark_param.type = 'text' if self.type_combo.currentIndex() == 0 else 'image'
        is_image = self.watermark_param.type == 'image'
        self.image_path_btn.setEnabled(is_image)
        # 文字水印时禁用旋转/缩放滑块，图片水印时启用
        self.scale_slider.setEnabled(is_image)
        self.rotation_slider.setEnabled(is_image)
        if not is_image:
            self.wmimg_preview.clear()
        else:
            if self.watermark_param.image_path:
                self.update_wmimg_preview(self.watermark_param.image_path)
        self.update_preview()

    def on_param_changed(self):
        self.watermark_param.text = self.text_edit.text()
        self.watermark_param.font_size = self.font_size_spin.value()
        self.watermark_param.opacity = self.opacity_slider.value() / 100.0
        self.watermark_param.shadow = self.shadow_check.isChecked()
        self.watermark_param.outline = self.outline_check.isChecked()
        if self.watermark_param.type == 'image':
            self.watermark_param.scale = self.scale_slider.value() / 100.0
            self.watermark_param.rotation = self.rotation_slider.value()
        else:
            self.watermark_param.scale = 1.0
            self.watermark_param.rotation = 0.0
        color = self.watermark_param.color
        rgba = f'rgb({color.red()},{color.green()},{color.blue()})'
        self.color_preview.setStyleSheet(f'background: {rgba}; border: 1px solid #888;')
        self.update_preview()

    def on_color_pick(self):
        color = QtWidgets.QColorDialog.getColor()
        if color.isValid():
            self.watermark_param.color = color
            rgba = f'rgb({color.red()},{color.green()},{color.blue()})'
            self.color_preview.setStyleSheet(f'background: {rgba}; border: 1px solid #888;')
            self.update_preview()

    def on_image_pick(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, '选择水印图片', '', 'PNG Images (*.png)')
        if path:
            self.watermark_param.image_path = path
            self.update_wmimg_preview(path)
            self.update_preview()

    def update_wmimg_preview(self, path):
        try:
            from PIL import Image
            img = Image.open(path).convert('RGBA')
            img.thumbnail((48, 48))
            data = img.tobytes('raw', 'RGBA')
            qimg = QtGui.QImage(data, img.size[0], img.size[1], QtGui.QImage.Format_RGBA8888)
            pixmap = QtGui.QPixmap.fromImage(qimg)
            self.wmimg_preview.setPixmap(pixmap)
        except Exception:
            self.wmimg_preview.clear()
        # 初始化水印图片按钮状态
        self.image_path_btn.setEnabled(False)

    def on_layout_changed(self):
        self.layout_param.preset = self.preset_combo.currentText()
        self.layout_param.offset = (self.offset_x_slider.value(), self.offset_y_slider.value())
        self.layout_param.rotation = self.rotation_slider.value()
        self.update_preview()

    def on_export(self):
        # 收集导出参数
        self.export_param.output_dir = self.output_dir_edit.text()
        self.export_param.format = self.format_combo.currentText()
        self.export_param.name_rule = self.name_rule_combo.currentText()
        self.export_param.prefix = self.prefix_edit.text()
        self.export_param.suffix = self.suffix_edit.text()
        self.export_param.quality = self.quality_spin.value()
        # 调用批量导出
        if not self.images:
            QtWidgets.QMessageBox.warning(self, '提示', '请先导入图片')
            return
        watermark = self.build_watermark()
        layout = WatermarkLayout(self.layout_param.preset, self.layout_param.offset)
        export_images(self.images, watermark, layout, self.export_param.output_dir, self.export_param.format, self.export_param.name_rule, self.export_param.suffix, self.export_param.quality)
        QtWidgets.QMessageBox.information(self, '完成', '图片批量导出完成！')

    # -------------------- 预览与水印构建 --------------------
    def update_preview(self):
        # 仅预览当前选中图片
        if not self.images or not self.image_list.selectedIndexes():
            self.preview_label.clear()
            return
        idx = self.image_list.selectedIndexes()[0].row()
        img_item = self.images[idx]
        watermark = self.build_watermark()
        layout = WatermarkLayout(self.layout_param.preset, self.layout_param.offset)
        preview_img = apply_watermark(img_item.image, watermark, layout)
        # 转为QPixmap显示
        qimg = self.pil2pixmap(preview_img)
        self.preview_label.setPixmap(qimg.scaled(self.preview_label.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))

    def build_watermark(self):
        # 根据参数构建水印对象
        if self.watermark_param.type == 'text':
            color = self.watermark_param.color
            rgba = (color.red(), color.green(), color.blue(), color.alpha())
            return TextWatermark(
                text=self.watermark_param.text,
                font_path=self.watermark_param.font_path,
                font_size=self.watermark_param.font_size,
                color=rgba,
                opacity=self.watermark_param.opacity,
                shadow=self.watermark_param.shadow,
                outline=self.watermark_param.outline,
                rotation=self.watermark_param.rotation
            )
        else:
            if not self.watermark_param.image_path:
                # 默认空水印
                return TextWatermark(text='', font_path=self.watermark_param.font_path)
            wm_img = ImageItem(self.watermark_param.image_path).image
            return ImageWatermark(
                watermark_image=wm_img,
                scale=self.watermark_param.scale,
                opacity=self.watermark_param.opacity,
                rotation=self.watermark_param.rotation
            )

    def pil2pixmap(self, im):
        # Pillow Image 转 QPixmap
        if im.mode != 'RGBA':
            im = im.convert('RGBA')
        data = im.tobytes('raw', 'RGBA')
        qimg = QtGui.QImage(data, im.size[0], im.size[1], QtGui.QImage.Format_RGBA8888)
        return QtGui.QPixmap.fromImage(qimg)

    # -------------------- 图片导入 --------------------
    def add_images(self, paths: List[str]):
        for path in paths:
            item = ImageItem(path)
            self.images.append(item)
            icon = QtGui.QIcon(self.pil2pixmap(item.thumbnail))
            lw_item = QtWidgets.QListWidgetItem(icon, item.filename)
            self.image_list.addItem(lw_item)
        self.update_preview()

# -------------------- 应用入口 --------------------
def main():
    app = QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())

if __name__ == '__main__': 
    main()
"""
【其他模块调用说明】
- 若需批量处理图片，可直接调用 MainWindow.add_images(paths) 导入图片，调用 on_export() 或 export_images() 进行批量导出。
- 若需自定义水印参数，可设置 MainWindow.watermark_param、layout_param、export_param 后调用 update_preview() 或 on_export()。
- 预览和导出均自动调用 watermark.py 中的 apply_watermark、export_images 等核心函数。
- 可根据需要扩展信号与槽，实现与其他业务模块的联动。
"""
