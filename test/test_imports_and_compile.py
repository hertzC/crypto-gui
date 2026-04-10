"""Compile-time and import-time validation for all Python modules.

Catches:
- SyntaxError (Python version incompatibility, typos)
- Missing imports (NameError at import time)
- Circular imports
- Missing Qt class imports used in method bodies (via AST scan)
"""

import ast
import os
import sys
import unittest

# Use offscreen Qt platform so tests run without a display server
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# Ensure project root on path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

SKIP_DIRS = {".venv", "venv", "__pycache__", ".git", "test"}

# Qt / common classes that are frequently used but sometimes forgotten
# in import statements. Extend this list as new patterns emerge.
COMMON_CLASSES = {
    "QTimer", "QColor", "QBrush", "QFont", "QCursor", "QPushButton",
    "QLabel", "QVBoxLayout", "QHBoxLayout", "QMessageBox", "QAction",
    "QShortcut", "QKeySequence", "QMenu", "QSizePolicy", "QStyle",
    "QDialog", "QWidget", "QTableWidgetItem", "QComboBox",
    "QDoubleSpinBox", "QFormLayout", "QCheckBox",
}


def _collect_py_files() -> list[str]:
    result = []
    for root, dirs, files in os.walk(PROJECT_ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".py"):
                result.append(os.path.join(root, f))
    return sorted(result)


class TestAllModulesCompile(unittest.TestCase):
    """Every .py file must compile under the running Python version."""

    def test_compile_all(self) -> None:
        errors = []
        for path in _collect_py_files():
            try:
                with open(path) as fh:
                    compile(fh.read(), path, "exec")
            except SyntaxError as e:
                rel = os.path.relpath(path, PROJECT_ROOT)
                errors.append(f"{rel}:{e.lineno}: {e.msg}")
        if errors:
            self.fail("Compilation errors:\n" + "\n".join(errors))


class TestNoMissingImports(unittest.TestCase):
    """Catch uses of common classes that aren't imported in the same file.

    This is an AST-level check — it doesn't execute the code, so it works
    even if PyQt6 is not installed in the test environment. It catches the
    exact pattern that caused the QTimer bug: a class name is referenced
    as a bare Name or Attribute base in the code, but never appears in any
    import statement in the same file.
    """

    def test_no_missing_common_imports(self) -> None:
        issues = []
        for path in _collect_py_files():
            try:
                with open(path) as fh:
                    tree = ast.parse(fh.read(), filename=path)
            except SyntaxError:
                continue  # caught by TestAllModulesCompile

            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported.add(alias.asname or alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        imported.add(alias.asname or alias.name)

            for node in ast.walk(tree):
                name = None
                if isinstance(node, ast.Name) and node.id in COMMON_CLASSES:
                    name = node.id
                elif (isinstance(node, ast.Attribute)
                      and isinstance(node.value, ast.Name)
                      and node.value.id in COMMON_CLASSES):
                    name = node.value.id

                if name and name not in imported:
                    rel = os.path.relpath(path, PROJECT_ROOT)
                    issues.append(f"{rel}:{node.lineno}: "
                                  f"{name} used but not imported")

        if issues:
            self.fail("Missing imports:\n" + "\n".join(issues))


class TestImportAllModules(unittest.TestCase):
    """Actually import every module to catch runtime ImportErrors.

    Skipped if PyQt6 is not installed (e.g. in a lightweight CI env).
    """

    def test_import_all(self) -> None:
        try:
            import PyQt6  # noqa: F401
        except ImportError:
            self.skipTest("PyQt6 not installed")

        # Need a QApplication for any Qt widget imports
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication(sys.argv)  # noqa: F841

        errors = []
        for path in _collect_py_files():
            rel = os.path.relpath(path, PROJECT_ROOT)
            # Convert file path to module path
            module = rel.replace(os.sep, ".").removesuffix(".py")
            try:
                __import__(module)
            except Exception as e:
                errors.append(f"{rel}: {type(e).__name__}: {e}")

        if errors:
            self.fail("Import errors:\n" + "\n".join(errors))


if __name__ == "__main__":
    unittest.main()
