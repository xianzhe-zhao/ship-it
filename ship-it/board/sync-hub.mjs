#!/usr/bin/env node
// ship-it 看板设计资产同步（v5.5.0 C10 / issue #25 H2：快照 + 锁）
// 用法:
//   node ship-it/board/sync-hub.mjs            # 按 hub.json 从 hub 拉 dist 资产，校验指纹后原子写本地副本
//   node ship-it/board/sync-hub.mjs --check    # 只校验不写：hub.json.css_sha256 == 本地 board.css；联网可达时再对 manifest
//
// 锁机制：hub dist/manifest.json 记 sha256 → 本脚本校验后才落盘 → hub.json 记 css_sha256/synced_at
// → check_board.py S10 校验 hub.json == 本地 board.css == design.lock.json 三方一致。
// 网络失败：--check 降级为本地一致性校验（WARN 注明）；同步模式零文件改动退出码 1（P4 降级预案）。

import { readFileSync, writeFileSync, renameSync, existsSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'

const HERE = dirname(fileURLToPath(import.meta.url))
const HUB_JSON = join(HERE, 'hub.json')
const CSS = join(HERE, 'board.css')
const LOCK = join(HERE, 'design.lock.json')
const checkOnly = process.argv.includes('--check')

const fail = (msg) => { console.error(`sync-hub: ${msg}`); process.exit(1) }
const sha256 = (buf) => createHash('sha256').update(buf).digest('hex')
// C2（v6.0.1）：与 check_board 同一规则——去 BOM、CRLF/CR 归一为 LF 后再算 sha
const normalize = (buf) => Buffer.from(
  buf.toString('utf8').replace(/^\uFEFF/, '').replace(/\r\n/g, '\n').replace(/\r/g, '\n'), 'utf8')
const normSha = (buf) => sha256(normalize(buf))

// 拉取通道：优先匿名 raw（公开仓库 / H3 发布后可用）；失败回退 gh api（私有仓库用本机 gh 凭据，
// contents API 单文件上限 1MB——board.css 量级远低于此，超限即应拆资产）。
async function fetchAsset(rawUrl, apiPath) {
  try {
    const r = await fetch(rawUrl)
    if (!r.ok) throw new Error(`HTTP ${r.status}`)
    return { buf: Buffer.from(await r.arrayBuffer()), via: 'raw' }
  } catch (e) {
    const g = spawnSync('gh', ['api', apiPath], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 })
    if (g.status !== 0) {
      throw new Error(`raw(${e.message}) 与 gh api(${(g.stderr || g.stdout || 'gh 不可用').trim().slice(0, 160)}) 均失败`)
    }
    let data
    try { data = JSON.parse(g.stdout) } catch { throw new Error('gh api 返回不是合法 JSON') }
    if (!data.content) throw new Error('gh api 返回缺 content 字段')
    return { buf: Buffer.from(data.content, 'base64'), via: 'gh-api' }
  }
}

if (!existsSync(HUB_JSON)) fail('缺 hub.json（快照锁不存在；先按 board/README.md 建立）')
let hub
try { hub = JSON.parse(readFileSync(HUB_JSON, 'utf8')) } catch (e) { fail(`hub.json 解析失败：${e.message}`) }
for (const k of ['repo', 'ref', 'path', 'css_sha256']) if (!hub[k]) fail(`hub.json 缺字段 ${k}`)

const rawBase = `https://raw.githubusercontent.com/${hub.repo}/${hub.ref}`
const localCss = existsSync(CSS) ? readFileSync(CSS) : null
const localSha = localCss ? normSha(localCss) : ''

if (checkOnly) {
  if (!localCss) fail('本地 board.css 不存在')
  if (hub.css_sha256 !== localSha) {
    fail(`指纹不一致：hub.json=${hub.css_sha256.slice(0, 12)}… 本地 board.css=${localSha.slice(0, 12)}…（跑 sync-hub.mjs 同步）`)
  }
  try {
    const { buf, via } = await fetchAsset(`${rawBase}/dist/manifest.json`,
      `repos/${hub.repo}/contents/dist/manifest.json?ref=${hub.ref}`)
    const manifest = JSON.parse(buf.toString('utf8'))
    const entry = (manifest.files || []).find((f) => f.path === hub.path)
    if (!entry) fail(`hub manifest 缺 ${hub.path}`)
    if (manifest.ref && manifest.ref !== hub.ref) console.warn(`WARN: manifest.ref=${manifest.ref} 与 hub.json.ref=${hub.ref} 不一致`)
    if (entry.sha256 !== localSha) fail(`hub 已更新：manifest sha256=${entry.sha256.slice(0, 12)}… != 本地 ${localSha.slice(0, 12)}…（跑 sync-hub.mjs 同步）`)
    console.log(`sync-hub --check: PASS（sha256=${localSha.slice(0, 12)}… repo=${hub.repo} ref=${hub.ref} via=${via}，本地/锁/manifest 三方一致）`)
  } catch (e) {
    console.warn(`WARN: 在线 manifest 校验跳过（${e.message}）；本地一致性 PASS（sha256=${localSha.slice(0, 12)}…）`)
  }
  process.exit(0)
}

// 同步模式：拉 manifest → 校验 ref → 拉 css → 校验 sha256 → 原子写
let manifest, mVia
try {
  const got = await fetchAsset(`${rawBase}/dist/manifest.json`,
    `repos/${hub.repo}/contents/dist/manifest.json?ref=${hub.ref}`)
  manifest = JSON.parse(got.buf.toString('utf8'))
  mVia = got.via
} catch (e) { fail(`拉取 manifest 失败，零文件改动：${e.message}`) }
const entry = (manifest.files || []).find((f) => f.path === hub.path)
if (!entry) fail(`manifest 缺 ${hub.path}（零文件改动）`)
if (manifest.ref && manifest.ref !== hub.ref) fail(`manifest.ref=${manifest.ref} 与 hub.json.ref=${hub.ref} 不符，拒绝同步`)
let cssBuf
try {
  const got2 = await fetchAsset(`${rawBase}/${hub.path}`,
    `repos/${hub.repo}/contents/${hub.path}?ref=${hub.ref}`)
  cssBuf = got2.buf
} catch (e) { fail(`拉取 css 失败，零文件改动：${e.message}`) }
const got = sha256(cssBuf)
if (got !== entry.sha256) fail(`拉到的 css 指纹不符：manifest=${entry.sha256} 实际=${got}（零文件改动）`)

const tmpCss = CSS + '.tmp'
writeFileSync(tmpCss, cssBuf)
renameSync(tmpCss, CSS) // 原子替换
hub.css_sha256 = got
hub.synced_at = new Date().toISOString()
const tmpHub = HUB_JSON + '.tmp'
writeFileSync(tmpHub, JSON.stringify(hub, null, 2) + '\n')
renameSync(tmpHub, HUB_JSON)
console.log(`sync-hub: 已同步 ${hub.repo}@${hub.ref} ${hub.path} → board.css（sha256=${got.slice(0, 12)}… via=${mVia}）`)

if (existsSync(LOCK)) {
  try {
    const lock = JSON.parse(readFileSync(LOCK, 'utf8'))
    if (lock.board_css_sha256 && lock.board_css_sha256 !== got) {
      console.warn('WARN: design.lock.json 指纹与新 css 不同——样式变更须过设计评审并更新 design_version，否则 check_board 判红')
    }
  } catch { /* lock 解析失败由 check_board 负责报 */ }
}
