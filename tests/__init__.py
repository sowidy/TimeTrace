"""测试包。

有这个文件，tests 目录才会被 Python 当成一个「包」，
测试之间就可以用 `from tests.xxx import ...` 的方式互相引用。

运行全部测试的方式（在项目根目录执行）：
    .venv/Scripts/python.exe -m unittest discover -s tests -t .

下面那段 sys.path 的作用：
    被测试的模块（storage、monitor、icons……）都放在 client/ 目录里，
    而这些测试文件自己位于 tests/ 目录，两边不在同一个文件夹。
    测试里写的是简单的 `import storage`，所以必须先把 client/ 加进模块搜索
    路径，否则会报 ModuleNotFoundError。

    为什么要放在 __init__.py 里：unittest discover 在加载任何测试模块之前
    会先导入 tests 这个包，所以这段代码一定是最先执行的，只写一处就够，
    不用在每个 test_*.py 顶部重复。
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 本文件在 tests/ 里，往上一级是项目根，再进去就是 client/
_CLIENT_DIR = os.path.join(_ROOT, "client")
# 放 0 号位置，保证优先用项目里的模块，而不是环境里可能存在的同名包
if _CLIENT_DIR not in sys.path:
    sys.path.insert(0, _CLIENT_DIR)
