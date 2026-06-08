"""开机自启动管理（Windows）"""
import os
import sys
import winreg


APP_NAME = "记忆板"


def get_startup_registry_path() -> str:
    """获取当前用户的启动项注册表路径"""
    return r"Software\Microsoft\Windows\CurrentVersion\Run"


def is_auto_start_enabled() -> bool:
    """检查是否已设置为开机自启"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            get_startup_registry_path(),
            0, winreg.KEY_READ
        )
        value, _ = winreg.QueryValueEx(key, APP_NAME)
        winreg.CloseKey(key)
        return bool(value)
    except FileNotFoundError:
        return False
    except Exception:
        return False


def enable_auto_start():
    """启用开机自启动（带 --hidden 参数后台启动）"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            get_startup_registry_path(),
            0, winreg.KEY_WRITE
        )
        if getattr(sys, 'frozen', False):
            exe_path = sys.executable
            cmd = f'"{exe_path}" --hidden'
        else:
            import os as _os
            main_py = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "main.py")
            cmd = f'pythonw "{main_py}" --hidden'
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
        winreg.CloseKey(key)
        return True
    except Exception:
        return False


def disable_auto_start():
    """禁用开机自启动"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            get_startup_registry_path(),
            0, winreg.KEY_WRITE
        )
        try:
            winreg.DeleteValue(key, APP_NAME)
        except FileNotFoundError:
            pass
        winreg.CloseKey(key)
        return True
    except Exception:
        return False
