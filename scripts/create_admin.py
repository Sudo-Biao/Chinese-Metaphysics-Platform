"""Interactively create an administrator for the private operations console."""
from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.user_db import create_admin  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="创建八卦推演管理控制台账号")
    parser.add_argument("username", help="管理员登录名（2-30 个字符）")
    parser.add_argument("--display-name", default="", help="管理端显示名称")
    args = parser.parse_args()

    password = getpass.getpass("管理员密码（至少6位，含大小写字母和数字）: ")
    confirmation = getpass.getpass("再次输入管理员密码: ")
    if password != confirmation:
        print("创建失败：两次输入的密码不一致", file=sys.stderr)
        return 2

    result = create_admin(args.username, password, args.display_name)
    if not result["success"]:
        print(f"创建失败：{result['error']}", file=sys.stderr)
        return 1

    user = result["user"]
    print(f"管理员已创建：{user['display_name']} (@{user['username']})")
    print("请启动后端后，通过 /admin 直接访问管理控制台。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
