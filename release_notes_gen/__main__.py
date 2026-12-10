"""支持 ``python3 -m release_notes_gen`` 直接运行（无需安装）。"""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
