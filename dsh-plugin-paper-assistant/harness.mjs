import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

export const name = 'paper-assistant'

const root = fileURLToPath(
  new URL('.', import.meta.url)
)

/** 启动本机阅读界面，返回当前实例的进程。 */
export function activate() {
  const bin = process.platform === 'win32'
    ? 'Scripts/python.exe'
    : 'bin/python'

  const python = process.env.PAPER_PYTHON
    || join(root, '.venv', bin)

  if (!existsSync(python)) {
    throw new Error(
      '请创建 .venv 或设置 PAPER_PYTHON'
    )
  }

  const child = spawn(
    python,
    [
      '-m',
      'streamlit',
      'run',
      'app.py',
      '--server.address=127.0.0.1',
      '--server.port=8501',
      '--server.headless=true',
      '--browser.gatherUsageStats=false'
    ],
    {
      cwd: root,
      windowsHide: true,
      stdio: 'inherit'
    }
  )

  child.on('error', err => {
    console.error(name, err.message)
  })

  child.on('exit', code => {
    if (code && !child.killed) {
      console.error(name, '服务退出', code)
    }
  })

  return child
}

/** 只停止当前实例启动的服务。 */
export function deactivate(child) {
  if (
    child &&
    !child.killed &&
    child.exitCode === null
  ) {
    child.kill()
  }
}

/** DSH 加载时启动服务，卸载时清理。 */
export function apply(ctx) {
  ctx.effect(() => {
    const child = activate()

    return () => deactivate(child)
  })
}
