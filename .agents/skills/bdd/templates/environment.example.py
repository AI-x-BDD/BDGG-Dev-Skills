import sys; sys.dont_write_bytecode = True  # 第一個敘述:之後 import 的產品碼與輔助模組都不會寫出 .pyc
import shutil
import tempfile
from pathlib import Path


def before_scenario(context, scenario):
    context.home = Path(tempfile.mkdtemp(prefix="quota-"))
    context.env = {"HOME": str(context.home), "PATH": "/usr/bin:/bin"}


def after_scenario(context, scenario):
    shutil.rmtree(context.home, ignore_errors=True)
