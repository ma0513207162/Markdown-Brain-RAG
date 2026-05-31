#!/usr/bin/env python3
"""
Markdown-Brain-RAG — 跨平台一键启动脚本

在 Windows (CMD / PowerShell) 和 macOS / Linux 下均可运行。

用法:
    python run.py

流程:
    1. 检查 .env 文件, 不存在则从 .env.example 复制并退出提示
    2. 检查 DEEPSEEK_API_KEY 是否为占位符
    3. 并行启动后端 (uvicorn) 和前端 (npm run dev)
    4. 按 Ctrl+C 时优雅关闭所有子进程
"""

import os
import sys
import signal
import shutil
import subprocess
import time
import platform
from pathlib import Path

# ── 项目根目录 ──
ROOT_DIR = Path(__file__).resolve().parent
ENV_FILE = ROOT_DIR / ".env"
ENV_EXAMPLE = ROOT_DIR / ".env.example"


# ============================================================
#  环境检查
# ============================================================

def check_env() -> None:
    """检查 .env 配置, 不存在则从模板复制并退出"""
    if not ENV_FILE.exists():
        if ENV_EXAMPLE.exists():
            shutil.copy2(str(ENV_EXAMPLE), str(ENV_FILE))
            print()
            print("=" * 60)
            print("  🚀 检测到首次运行, 已为你生成 .env 模板文件!")
            print()
            print(f"  请编辑 {ENV_FILE} 填入你的 DEEPSEEK_API_KEY")
            print("  保存后重新运行: python run.py")
            print("=" * 60)
            print()
            sys.exit(0)
        else:
            print("[ERROR] 未找到 .env.example 模板文件")
            sys.exit(1)

    # 读取 DEEPSEEK_API_KEY
    with open(ENV_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    key = ""
    for line in content.splitlines():
        line = line.strip()
        if line.startswith("DEEPSEEK_API_KEY="):
            key = line.split("=", 1)[1].strip().strip('"').strip("'")
            break

    if not key or key == "sk-your-deepseek-api-key-here":
        print()
        print("=" * 60)
        print("  ⚠️  请先配置 DEEPSEEK_API_KEY!")
        print()
        print(f"  编辑 {ENV_FILE}, 将")
        print("    DEEPSEEK_API_KEY=sk-your-deepseek-api-key-here")
        print("  替换为你真实的 DeepSeek API Key")
        print()
        print("  保存后重新运行: python run.py")
        print("=" * 60)
        print()
        sys.exit(0)


# ============================================================
#  进程管理
# ============================================================

processes: list[subprocess.Popen] = []


def cleanup(signum=None, frame=None) -> None:
    """优雅关闭所有子进程"""
    print("\n\n正在关闭服务...")
    for proc in processes:
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
    print("所有服务已关闭。再见！")
    sys.exit(0)


def is_port_in_use(port: int) -> bool:
    """检查端口是否被占用 (跨平台)"""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
            return False
        except OSError:
            return True


# ============================================================
#  主流程
# ============================================================

def main():
    # 注册信号处理
    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    print()
    print("  🧠 Markdown-Brain-RAG 启动中...")
    print()

    # ── 1. 环境检查 ──
    check_env()

    # ── 2. 端口检查 ──
    if is_port_in_use(8000):
        print("  ⚠️  端口 8000 已被占用, 请先关闭占用程序")
        sys.exit(1)
    if is_port_in_use(5173):
        print("  ⚠️  端口 5173 已被占用, 请先关闭占用程序")
        sys.exit(1)

    # ── 3. 确保数据目录存在 ──
    (ROOT_DIR / "data" / "markdown").mkdir(parents=True, exist_ok=True)
    (ROOT_DIR / "data" / "chroma_db").mkdir(parents=True, exist_ok=True)

    # ── 4. 启动后端 ──
    print("  [1/2] 启动后端服务 (uvicorn)...")
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app",
         "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(ROOT_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        if platform.system() == "Windows" else 0,
    )
    processes.append(backend_proc)

    # ── 5. 启动前端 (pnpm run dev) ──
    print("  [2/2] 启动前端服务 (Vite)...")
    npm_cmd = "pnpm.cmd" if platform.system() == "Windows" else "pnpm"
    frontend_proc = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=str(ROOT_DIR / "frontend"),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        if platform.system() == "Windows" else 0,
    )
    processes.append(frontend_proc)

    # ── 6. 等待服务就绪 ──
    print()
    print("  ⏳ 等待服务就绪...")

    backend_ready = False
    frontend_ready = False
    start_time = time.time()
    timeout = 30  # 最多等 30 秒

    # 分别读取两个进程的输出, 检测就绪信号
    import threading

    def watch_output(proc: subprocess.Popen, ready_markers: list[str],
                     name: str, ready_flag: list[bool]) -> None:
        """在后台线程读取进程输出, 检测就绪信号"""
        if proc.stdout is None:
            return
        for line in iter(proc.stdout.readline, b""):
            text = line.decode("utf-8", errors="replace").strip()
            if text:
                print(f"  [{name}] {text}")
                for marker in ready_markers:
                    if marker in text:
                        ready_flag[0] = True
                        return

    be_ready = [False]
    fe_ready = [False]

    be_thread = threading.Thread(
        target=watch_output,
        args=(backend_proc, ["Uvicorn running on", "Application startup complete"],
              "backend", be_ready),
        daemon=True,
    )
    fe_thread = threading.Thread(
        target=watch_output,
        args=(frontend_proc, ["Local:", "ready in"],
              "frontend", fe_ready),
        daemon=True,
    )
    be_thread.start()
    fe_thread.start()

    # 等待就绪或超时
    while time.time() - start_time < timeout:
        if be_ready[0] and fe_ready[0]:
            break
        time.sleep(0.5)

    # ── 7. 打印访问信息 ──
    print()
    print("=" * 60)
    print("  🧠 Markdown-Brain-RAG 已就绪!")
    print()
    print("  🌐 前端界面:  http://localhost:5173")
    print("  🔧 API 地址:  http://127.0.0.1:8000")
    print("  📖 API 文档:  http://127.0.0.1:8000/docs")
    print()
    print("  按 Ctrl+C 停止所有服务")
    print("=" * 60)
    print()

    # ── 8. 保持运行 ──
    try:
        while True:
            # 检查子进程是否还活着
            if backend_proc.poll() is not None:
                print("\n[ERROR] 后端进程意外退出")
                cleanup()
            if frontend_proc.poll() is not None:
                print("\n[ERROR] 前端进程意外退出")
                cleanup()
            time.sleep(1)
    except KeyboardInterrupt:
        cleanup()


if __name__ == "__main__":
    main()
