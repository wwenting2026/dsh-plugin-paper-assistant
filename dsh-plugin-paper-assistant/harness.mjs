import { spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { existsSync } from 'node:fs'

export const name = 'literature-assistant'

/** 加载插件时启动仅本机可访问的界面，卸载时终止子进程。 */
export function apply(ctx) {
  const cwd = fileURLToPath(new URL('.', import.meta.url))
  const relative = process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python'
  const python = process.env.PAPER_PYTHON || fileURLToPath(new URL(relative, import.meta.url))
  if (!existsSync(python)) throw new Error('请先创建 .venv 或配置 PAPER_PYTHON')
  ctx.effect(() => {
    const child = spawn(python, ['-m', 'streamlit', 'run', 'app.py',
      '--server.address=127.0.0.1', '--server.port=8501', '--server.headless=true'],
      { cwd, windowsHide: true, stdio: 'inherit' })
    child.on('error', err => console.error('文献助手启动失败', err.message))
    child.on('exit', code => { if (code) console.error('文献助手已退出', code) })
    console.log('文献助手启动中 http://127.0.0.1:8501')
    return () => { child.kill() }
  })
}
