"""RafiStruct desktop interface (PySide6 + PyVista).

Run:  python -m rafistruct.gui   or the command  rafistruct-gui
"""


def main(argv=None) -> int:
    import sys

    from PySide6.QtCore import QCoreApplication, QSettings, Qt
    from PySide6.QtWidgets import QApplication, QMessageBox

    from .. import APP_NAME
    from . import opengl
    from .former_name import copy_settings
    from .icons import icon
    from .main_window import MainWindow

    argv = list(sys.argv if argv is None else argv)
    if "--smoke-test" in argv:
        from .smoke_test import main as smoke_test
        return smoke_test(argv)
    if sys.platform == "win32":
        # without its own id the Windows taskbar shows the icon of python.exe
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_NAME)
    from .errors import ErrorBox
    sys.excepthook = ErrorBox(sys.excepthook)
    # Qt must ask the same OpenGL as VTK, not its own software replacement
    QCoreApplication.setAttribute(Qt.AA_UseDesktopOpenGL)
    app = QApplication.instance() or QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    app.setStyle("Fusion")
    app.setWindowIcon(icon("app"))
    message = opengl.problem()
    if message is not None:
        QMessageBox.critical(None, APP_NAME, message)
        return 1
    copy_settings(QSettings(APP_NAME, APP_NAME))
    w = MainWindow()
    w.show()
    w._safe(w.take_over_former_files)
    w.start_automatic_save()
    w.start(argv[1] if len(argv) > 1 else None)
    return app.exec()
