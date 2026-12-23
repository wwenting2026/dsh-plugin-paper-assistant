import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { join } from 'node:path'

export const name = 'paper-assistant'
const root = fileURLToPath(new URL('.', import.meta.url))

/** 启动本机 Streamlit 服务。 */
export function activate() {
  const python = process.env.PAPER_PYTHON || join(root, '.venv',
    process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
  if (!existsSync(python)) throw new Error('请先创建 .venv 或设置 PAPER_PYTHON')
  const child = spawn(python, [
    '-m', 'streamlit', 'run', 'app.py',
    '--server.address=127.0.0.1', '--server.port=8501',
    '--server.headless=true', '--browser.gatherUsageStats=false'
  ], { cwd: root, windowsHide: true, stdio: 'inherit' })
  child.on('error', e => console.error('[paper-assistant]', e.message))
  child.on('exit', code => {
    if (code) console.error('[paper-assistant] 服务退出', code)
  })
  return child
}

/** 仅关闭本实例启动的服务。 */
export function deactivate(child) {
  if (child && !child.killed && child.exitCode === null) child.kill()
}

/** 接入 DSH 的 Cordis 生命周期。 */
export function apply(ctx) {
  ctx.effect(() => {
    const child = activate()
    return () => deactivate(child)
  })
}
