import os
import json

SETTINGS_DIR = os.path.join(os.path.dirname(__file__), 'settings')
SETTINGS_FILE = os.path.join(SETTINGS_DIR, 'last_settings.json')

DEFAULT_SETTINGS = {
    'type': 'text',
    'text': '',
    'font_size': 32,
    'color': [0, 0, 0, 128],
    'opacity': 0.5,
    'shadow': False,
    'outline': False,
    'scale': 1.0,
    'rotation': 0.0,
    'preset': 'bottom-right',
    'offset_x': 10,  
    'offset_y': 10, 
    'image_path': ''
}

def ensure_settings_dir():
    os.makedirs(SETTINGS_DIR, exist_ok=True)

def save_settings(settings: dict, file_path: str = None):
    ensure_settings_dir()
    if file_path is None:
        file_path = SETTINGS_FILE
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)

def load_settings(file_path: str = None) -> dict:
    if file_path is None:
        file_path = SETTINGS_FILE
    if not os.path.exists(file_path):
        return DEFAULT_SETTINGS.copy()
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    # 补全缺失字段
    for k, v in DEFAULT_SETTINGS.items():
        if k not in data:
            data[k] = v
    return data

def save_settings_to_file(settings_dict, parent=None):
    """弹窗输入文件名保存设置到settings/xxx.json"""
    from PyQt5 import QtWidgets
    import os
    SETTINGS_DIR = os.path.join(os.path.dirname(__file__), 'settings')
    text, ok = QtWidgets.QInputDialog.getText(parent, '保存设置', '请输入设置文件名（无需扩展名）:')
    if ok and text.strip():
        fname = text.strip() + '.json'
        path = os.path.join(SETTINGS_DIR, fname)
        save_settings(settings_dict, path)
        QtWidgets.QMessageBox.information(parent, '提示', f'设置已保存到 {fname}')

def load_settings_from_file(apply_func, parent=None):
    """弹窗选择settings/xxx.json并加载，apply_func为应用dict的方法"""
    from PyQt5 import QtWidgets
    import os
    SETTINGS_DIR = os.path.join(os.path.dirname(__file__), 'settings')
    if not os.path.exists(SETTINGS_DIR):
        os.makedirs(SETTINGS_DIR)
    path, _ = QtWidgets.QFileDialog.getOpenFileName(parent, '加载设置', SETTINGS_DIR, 'JSON Files (*.json)')
    if path:
        d = load_settings(path)
        apply_func(d)
        QtWidgets.QMessageBox.information(parent, '提示', f'设置已加载: {os.path.basename(path)}')