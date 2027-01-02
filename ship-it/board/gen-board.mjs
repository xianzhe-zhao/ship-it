// ship-it 看板生成器（schema 2 · 主题：Ant Design）
// 用法: node gen-board.mjs <board.json> [--out <目录>]
//
// 主题依据 https://ant.design 的 Design Token 与组件规范：
//   · 三层表面：bg-layout #F5F5F5 / bg-container #FFF / bg-elevated #FFF（靠阴影区分）
//   · 文字四档：0.88 #1F1F1F / 0.65 #595959 / 0.45 #8C8C8C / 0.25 #BFBFBF
//   · 边框：outline #D9D9D9、outline-variant #F0F0F0
//   · 圆角：控件 6 / 卡片 8 / 标签 4 / 药丸 9999
//   · 间距：4px 网格，4/8/12/16/24/32/48
//   · 字号：base 14/22，标题 16/600，表头 14/600；只用 400 与 600 两档字重
//   · 扁平优先：层级靠描边与底色，阴影只给浮层
//   · Tabs：激活 = 主色文字 + 2px 下划线，无背景填充
//   · Steps：圆形序号；Alert：浅色底 + 图标 + 正常文字色

import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync, realpathSync } from 'node:fs'
import { dirname, join, resolve, relative, sep, basename } from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'

// 无参数时默认读当前目录的 docs/board/board.json
let argv = process.argv.slice(2)
if (!argv.length) {
  const fallback = join(process.cwd(), 'docs', 'board', 'board.json')
  if (existsSync(fallback)) argv = [fallback]
}
if (!argv.length) {
  console.error('usage: node gen-board.mjs [<board.json>] [--out <dir>]   # 省略时读 docs/board/board.json')
  process.exit(2)
}
const jsonPath = argv[0]
let outDir = ''
let forceDegrade = false
for (let i = 1; i < argv.length; i++) {
  if (argv[i] === '--out') outDir = argv[++i]
  else if (argv[i] === '--degrade') forceDegrade = true
  else {
    console.error(`未知参数: ${argv[i]}`)
    process.exit(2)
  }
}
const HERE = dirname(fileURLToPath(import.meta.url))
const CSS = readFileSync(join(HERE, 'board.css'), 'utf8')

const src = resolve(jsonPath)
const out = outDir ? resolve(outDir) : dirname(src)

let b
try {
  b = JSON.parse(readFileSync(src, 'utf8').replace(/^\uFEFF/, ''))
} catch (e) {
  console.error(`读取失败 ${src}: ${e.message}`)
  process.exit(1)
}

const esc = (s = '') =>
  String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))

const meta = b.meta ?? {}
// C9（v8.2.0）：schema 3 的 board.json 顶层没有 current / rings / conflicts——
// 首屏数据在 firstWs 确定后从 workspaces[] 覆写（见下方「首屏数据源」段）。
// 这两个声明用 let 以便覆写；legacy 形状（无 workspaces[]）保持顶层值，行为不变。
let cur = b.current ?? {}
let rings = Array.isArray(b.rings) ? b.rings : []
let gates = Array.isArray(b.gates) ? b.gates : []
let decisions = Array.isArray(b.decisions) ? b.decisions : []
let patrol = Array.isArray(b.patrol) ? b.patrol : []
let pauses = Array.isArray(b.pauses) ? b.pauses : []
let reviews = Array.isArray(b.reviews) ? b.reviews : []
let tests = Array.isArray(b.tests) ? b.tests : []
let blocks = Array.isArray(b.blocks) ? b.blocks : []
let backlog = Array.isArray(b.backlog) ? b.backlog : []
let blocksClosed = Array.isArray(b.blocks_closed) ? b.blocks_closed : []
let backlogClosed = Array.isArray(b.backlog_closed) ? b.backlog_closed : []
let conflicts = Array.isArray(b.conflicts) ? b.conflicts : []
const allRecent = Array.isArray(b.recent) ? b.recent : []
let recent = allRecent
let stats = b.stats ?? {}
// C3（#24）：工作区分组。board.json 有 workspaces[] 才渲染切换器；没有时整页行为不变。
const wsList = Array.isArray(b.workspaces) ? b.workspaces.filter((w) => w && w.name) : []
// curWs 改为运行时从 git 取（C2），定义在 repoRoot / gitProbe 之后
const showWsPicker = wsList.length > 1

// ---------------- C2（v5.5.0）：体积阈值守护 ----------------
// 实测基线：157 事件 = 60KB 嵌入 JSON → 148KB HTML（系数 ≈ 2.5，见 board/README.md 实测表）。
// 预估产物超 SIZE_LIMIT_KB → 退化：事件驱动的视图只渲染最近 EMBED_LIMIT 条，
// 嵌入 JSON 只保留 recent 最近 EMBED_LIMIT 条 + 骨架字段；board.json 始终是全量真源（derive 不截断）。
// 预估失准时由构建后的实测兜底：超限未退化 → 以 --degrade 强制重建第二遍。
const SIZE_LIMIT_KB = 300
const EMBED_LIMIT = 200
const recentTotal = recent.length
let degraded = false
let droppedCount = 0
{
  const estimated = Math.round(Buffer.byteLength(JSON.stringify(b)) * 2.5)
  if ((forceDegrade || estimated > SIZE_LIMIT_KB * 1024) && recentTotal > EMBED_LIMIT) {
    degraded = true
    droppedCount = recentTotal - EMBED_LIMIT
    recent = recent.slice(-EMBED_LIMIT)
    gates = gates.slice(-EMBED_LIMIT)
    decisions = decisions.slice(-EMBED_LIMIT)
    patrol = patrol.slice(-EMBED_LIMIT)
    pauses = pauses.slice(-EMBED_LIMIT)
    reviews = reviews.slice(-EMBED_LIMIT)
    tests = tests.slice(-EMBED_LIMIT)
    blocks = blocks.slice(-EMBED_LIMIT)
    backlog = backlog.slice(-EMBED_LIMIT)
    blocksClosed = blocksClosed.slice(-EMBED_LIMIT)
    backlogClosed = backlogClosed.slice(-EMBED_LIMIT)
  }
}
// 退化模式下长文本再截一刀，保证「单文件 ≤ 阈值 + 5%」不被超大字段击穿
const clip = (s, n = 60) => {
  const t = String(s ?? '')
  return degraded && t.length > n ? `${t.slice(0, n)}…` : t
}

// Ant Steps 的四种状态：finish / process / wait / error
const STEP_STATE = {
  done: { kind: 'finish', icon: '✓', text: '完成' },
  concerns: { kind: 'finish', icon: '!', text: '有保留' },
  active: { kind: 'process', icon: '▶', text: '进行中' },
  fail: { kind: 'error', icon: '✕', text: '未过' },
  stale: { kind: 'process', icon: '⟳', text: '待重验' },
  pending: { kind: 'wait', icon: null, text: '未开始' },
  skip: { kind: 'wait', icon: '–', text: '跳过' },
}
const stepOf = (s) => STEP_STATE[s] ?? STEP_STATE.pending
const tagType = (r) => (r === 'PASS' ? 'green' : r === 'FAIL' ? 'red' : r === 'SKIP' ? 'default' : 'gold')
const KIND = { user: '我拍的板', agent: 'agent 自主' }
// C9（v8.2.0）：rings 会在「首屏数据源」段被覆写，这两个值随之后重算（见 refreshRingDerived）
let doneCount = rings.filter((r) => r.state === 'done' || r.state === 'skip').length
let pct = rings.length ? Math.round((doneCount / rings.length) * 100) : 0
// 时间一律按北京时间渲染（+08:00），与浏览者所在时区无关：先转毫秒、加 8 小时，再取 UTC 字段
const BJ_OFFSET_MS = 8 * 3600 * 1000
const pad2 = (n) => String(n).padStart(2, '0')
const toBeijing = (t) => {
  const d = new Date(String(t ?? ''))
  if (isNaN(d.getTime())) return null
  return new Date(d.getTime() + BJ_OFFSET_MS)
}
const fmt = (t) => {
  const d = toBeijing(t)
  if (!d) return String(t ?? '').replace('T', ' ').slice(0, 16)
  return `${d.getUTCFullYear()}-${pad2(d.getUTCMonth() + 1)}-${pad2(d.getUTCDate())} ${pad2(d.getUTCHours())}:${pad2(d.getUTCMinutes())}`
}
const short = (t) => {
  const d = toBeijing(t)
  if (!d) return String(t ?? '').slice(11, 16)
  return `${pad2(d.getUTCHours())}:${pad2(d.getUTCMinutes())}`
}

// ---------------- BOARD.md（已前移到首屏数据源之后：C9 v8.2.0）----------------

// ---------------- 片段 ----------------
const tag = (text, type) => `<span class="tag tag-${esc(type)}">${esc(text)}</span>`

// ---------------- v6.1.0 C8/C9：任务树 / 四段进度 / 定时摘要 / 交付物 ----------------
// C15（v6.3.0）：路径 containment —— 所有文件读写与 href 都必须落在仓库根内。
// 越界（含 ../ 与指向仓库外的符号链接）一律按「缺失」处理：不读、不给链接。
//
// Windows 短名（8.3）：process.cwd() 可能返回 `C:\Users\XIANZH~1.ZHA\...`，
// 而 git 输出的是长名 `C:\Users\xianzhe.zhao\...`。realpathSync 不展开短名、
// realpathSync.native 会展开——两条路径语义相同却字符串不等，containment 的
// `abs === r` / `startsWith(r + sep)` 就判成越界（实测：worktree 根被整个判掉）。
//
// 因此所有参与比较与 relative() 的路径都必须走同一个规范化函数（含 `out` 产物目录）：
// 只规范化一侧会让 relative(out, abs) 跨两种写法，href 变成 `../../../../../xianzhe.zhao/...`。
// 目标不存在时（如还没建的 --out 目录）规范化最长的存在前缀，再拼回剩余段。
const realpathFn = realpathSync.native ?? realpathSync
const realOrResolve = (p) => {
  const abs = resolve(p)
  let head = abs
  const tail = []
  for (;;) {
    try {
      const real = realpathFn(head)
      return tail.length ? join(real, ...tail) : real
    } catch {
      const up = dirname(head)
      if (up === head) return abs
      tail.unshift(basename(head))
      head = up
    }
  }
}
// 当前工作区根（gen-board 在哪个工作区跑，就是哪个）；board.json 里的相对路径都以它为基准
const repoRoot = realOrResolve(process.cwd())

// ---------------- C2（2026-12-22 checkout-purity）：运行时 git 探针 ----------------
// 所有调 git 的 spawnSync 都必须设 timeout 与 maxBuffer：坏仓库 / 网络盘 / 被占用的 index
// 都可能让 git 长时间不返回，裸 spawnSync 会把整个看板生成挂死（口径同 ledger.py 的 _git_run）。
const GIT_TIMEOUT_MS = 15000
const GIT_MAX_BUFFER = 1024 * 1024
// 先找 `.git`（目录，或 worktree 的 gitfile）再启动 git：Windows 上起一次 git 约 1.2s，
// 非 git 夹具（如 ship-it/board/example）不必付这个代价（同 ledger.py 的 _has_dot_git）。
const hasGitMarker = (dir) => {
  let p = dir
  for (let i = 0; i < 64; i++) {
    if (existsSync(join(p, '.git'))) return true
    const up = dirname(p)
    if (up === p) break
    p = up
  }
  return false
}
// gitProbe：跑一条 git 子命令，成功返回去掉首尾空白的 stdout；
// 不可用 / 不在仓库内 / 超时 / 非 0 退出码一律返回 ''（由调用方决定回退值）
const gitProbe = (dir, args) => {
  try {
    const r = spawnSync('git', ['-C', dir, ...args], {
      encoding: 'utf8',
      timeout: GIT_TIMEOUT_MS,
      maxBuffer: GIT_MAX_BUFFER,
      windowsHide: true,
    })
    if (r.error || r.status !== 0 || !r.stdout) return ''
    return String(r.stdout).trim()
  } catch {
    return ''
  }
}
const gitOk = hasGitMarker(repoRoot)

// 当前工作区（分支名）：优先 git，取不到回退 board.json 的 current_workspace，再回退空串
// （C2 失败行为①：git 不可用或不在仓库内时退出码仍为 0，只影响显示层）
// 三条 rev-parse 统一带 --path-format=absolute（C2 补充说明）：abbrev-ref 的输出不是路径，
// 带上它不影响结果，但保证「所有 rev-parse 同一形态」，不留下需要逐个判断的例外。
const curWs =
  (gitOk ? gitProbe(repoRoot, ['rev-parse', '--path-format=absolute', '--abbrev-ref', 'HEAD']) : '') ||
  String(b.current_workspace ?? '')

// C4（#24）：主仓库根。单工作区 / 非 git 环境没有它，此时主仓库根 = 当前工作区根（旧行为不变）。
//
// 信任锚（安全评审 R-9，C2 不变式②）：根**只能由 git rev-parse 输出与当前目录推导**，
// 不得从 board.json 的任何字段取值——meta.root 是派生数据、A6 幂等会排除它，
// 手改就能把 containment 放宽到任意父目录，产出物链接随之越界。
// 取法：`git rev-parse --path-format=absolute --git-common-dir` 输出路径的父目录。
// 必须带 --path-format=absolute：裸命令在仓库根返回 `.git`、在 docs/ 返回 `../.git`，
// 两种都是相对当前目录的，dirname 之后得不到主仓库根。worktree 里 common dir 指向
// 主仓库的 .git，其父目录即主仓库根。取不到回退当前目录（C2 失败行为①）。
const commonDirOf = (dir) => {
  const out = gitOk ? gitProbe(dir, ['rev-parse', '--path-format=absolute', '--git-common-dir']) : ''
  return out ? realOrResolve(out) : ''
}
const ownCommonDir = (() => {
  try {
    return commonDirOf(repoRoot)
  } catch {
    return ''
  }
})()
const mainRoot = (() => {
  if (!ownCommonDir) return repoRoot
  const parent = realOrResolve(dirname(ownCommonDir))
  if (parent === repoRoot) return repoRoot
  // 父目录必须仍是「同一个仓库的根」：cwd 落在裸仓库里时 common dir 的父目录在仓库外，
  // 把它放进 allowedRoots 就是拓宽 containment（复现 R-9）。判据是 common dir 同源。
  return commonDirOf(parent) === ownCommonDir ? parent : repoRoot
})()
// containment 允许的根：当前工作区根 ∪ 主仓库根（spec C4「主仓库根 ∪ 各工作区根」；
// 工作区若嵌套在主仓库内，主仓库根已覆盖全部工作区，两根本质是同一个）。
//
// C2 不变式②「只能保持或收窄」：只有 cwd 本身就是工作区根（git toplevel == cwd）时才
// 追加主仓库根。cwd 落在仓库子目录（如 docs/）时，v8.0.4 的根只有 cwd 这一条；
// 若此时仍追加 git 推出来的主仓库根，就比改动前更宽——那是放宽，不是收窄。
const atWorkspaceRoot = (() => {
  const top = gitOk ? gitProbe(repoRoot, ['rev-parse', '--path-format=absolute', '--show-toplevel']) : ''
  return Boolean(top) && realOrResolve(top) === repoRoot
})()
const allowedRoots =
  atWorkspaceRoot && mainRoot !== repoRoot ? [repoRoot, mainRoot] : [repoRoot]
const underAllowed = (abs) => allowedRoots.some((r) => abs === r || abs.startsWith(r + sep))
const inRepo = (p) => {
  const raw = String(p ?? '').trim()
  if (!raw) return null
  const abs = realOrResolve(resolve(repoRoot, raw))
  return underAllowed(abs) ? abs : null
}
// 别的工区的产出物：`wsRootRel` 是该工作区相对主仓库根的路径（"." = 主仓库本身），
// `p` 是它自己目录下的相对路径。解析成绝对路径后再走同一套 containment。
const inWorkspace = (wsRootRel, p) => {
  const raw = String(p ?? '').trim()
  if (!raw) return null
  const base = String(wsRootRel ?? '.').trim() || '.'
  const abs = realOrResolve(resolve(mainRoot, base, raw))
  return underAllowed(abs) ? abs : null
}
const existsInRepo = (p) => {
  const abs = inRepo(p)
  return Boolean(abs) && existsSync(abs)
}
const readInRepo = (p) => {
  const abs = inRepo(p)
  if (!abs) return ''
  try {
    return readFileSync(abs, 'utf8')
  } catch {
    return ''
  }
}
const ringWeight = 1
const isDone = (r) => r.state === 'done' || r.state === 'skip'
// C4（v6.3.0）：9 环全部 done/skip（skip 视为完成）= 交付完成
// C9（v8.2.0）：这几个都依赖 rings，而 rings 在「首屏数据源」段才被覆写为
// workspaces[] 选中项——所以用 let 并在那里重算（见下方 refreshRingDerived）。
let isDelivered = rings.length > 0 && rings.every(isDone)
let segCounts = { done: 0, active: 0, pending: 0, blocked: 0 }
let segPct = (n) => (rings.length ? Math.round((n / rings.length) * 100) : 0)
const refreshRingDerived = () => {
  isDelivered = rings.length > 0 && rings.every(isDone)
  segCounts = {
    done: rings.filter(isDone).length,
    active: rings.filter((r) => ['active', 'concerns', 'stale', 'fail'].includes(r.state)).length,
    pending: rings.filter((r) => !r.state || r.state === 'pending').length,
    blocked: 0,
  }
  segPct = (n) => (rings.length ? Math.round((n / rings.length) * 100) : 0)
  doneCount = rings.filter(isDone).length
  pct = rings.length ? Math.round((doneCount / rings.length) * 100) : 0
}
refreshRingDerived()
const nowMs = Date.parse(meta.updated || '') || Date.now()
const inWindow = (t, ms) => { const d = Date.parse(String(t || '')); return !isNaN(d) && d >= nowMs - ms }
const windowRows = [
  { label: '最近 15m', gates: gates.filter((g) => inWindow(g.at, 15 * 60 * 1000)), decisions: decisions.filter((d) => inWindow(d.at, 15 * 60 * 1000)) },
  { label: '最近 1h', gates: gates.filter((g) => inWindow(g.at, 60 * 60 * 1000)), decisions: decisions.filter((d) => inWindow(d.at, 60 * 60 * 1000)) },
]
const latestTitles = (arr, key, n = 3) => arr.slice(-n).map((e) => e[key] || e.id || '').filter(Boolean)
const summaryRows = windowRows
  .map((w) => {
    const titles = [...latestTitles(w.gates, 'name'), ...latestTitles(w.decisions, 'question')].slice(-3)
    return `<tr><td>${esc(w.label)}</td><td class="num">${w.gates.length}</td><td class="num">${w.decisions.length}</td><td>${titles.length ? titles.map((t) => esc(clip(t, 40))).join(' · ') : '无'}</td></tr>`
  })
  .join('')

// 交付物发现（C2 v6.3.0：恰好六项；C15：路径全部走 containment）
const specText = readInRepo(meta.spec)

// C9（v8.2.0）：每个工作区 spec 的 front matter 关键字段（status / sign_hash / revision）。
// schema 3 的 board.json 不再把这三项存进产物（它们随 checkout 变），渲染层按需现读。
// 读不到文件时返回空对象——冲突判据据此自然跳过，不臆测。
const wsSpecInfo = new Map()
const wsSpecInfoOf = (ws) => {
  const key = String(ws?.name ?? '')
  if (wsSpecInfo.has(key)) return wsSpecInfo.get(key)
  const wsRoot = String(ws?.artifacts?.root ?? ws?.path ?? '.').trim() || '.'
  // C4：workspaces[].spec 已经是「相对主仓库根」的完整路径（derive 用 _ws_rel 拼好了），
  // 不能再叠一层 wsRoot，否则会得到 .claude/worktrees/x/.claude/worktrees/x/... 这种双前缀。
  const specRel = String(ws?.spec ?? '')
  let info = {}
  const abs = specRel ? inWorkspace('.', specRel) : null
  if (abs && existsSync(abs)) {
    try {
      const body = readFileSync(abs, 'utf8')
      const fm = (body.match(/^---\r?\n([\s\S]*?)\r?\n---/) || [])[1] || ''
      const field = (name) => {
        const m = fm.match(new RegExp('^' + name + ':\\s*(.*)$', 'm'))
        return m ? m[1].trim().replace(/^["']|["']$/g, '') : ''
      }
      info = { status: field('status'), sign_hash: field('sign_hash'), revision: field('spec_revision') }
    } catch {
      info = {}
    }
  }
  wsSpecInfo.set(key, info)
  return info
}
for (const w of wsList) wsSpecInfoOf(w)
// C4（#24）：非当前工作区的交付物从该工作区自己的目录读（同一条 containment 口径）
const wsArtifactCache = new Map()
const wsArtifactsOf = (ws) => {
  const key = String(ws?.name ?? '')
  if (wsArtifactCache.has(key)) return wsArtifactCache.get(key)
  const root = String(ws?.artifacts?.root ?? ws?.path ?? '.').trim() || '.'
  const specRel = String(ws?.artifacts?.spec ?? ws?.spec ?? '')
  const specAbs = inWorkspace(root, specRel)
  const specBody = specAbs && existsSync(specAbs) ? readFileSync(specAbs, 'utf8') : ''
  const date = (specRel.match(/(\d{4}-\d{2}-\d{2})/) || [])[1] || ''
  const pick = (re) => (specBody.match(re) || [])[1] || ''
  const reviewsAbs = inWorkspace(root, 'docs/reviews')
  const files = []
  if (reviewsAbs && existsSync(reviewsAbs)) {
    const walk = (abs, rel) => {
      let entries = []
      try {
        entries = readdirSync(abs, { withFileTypes: true })
      } catch {
        return
      }
      for (const ent of entries) {
        const childRel = `${rel}/${ent.name}`
        if (ent.isDirectory()) walk(join(abs, ent.name), childRel)
        else files.push(childRel)
      }
    }
    walk(reviewsAbs, 'docs/reviews')
  }
  const latest = (re) => {
    let list = files.filter((f) => re.test(f))
    if (date) {
      const sameDay = list.filter((f) => (f.split('/').pop().match(/^(\d{4}-\d{2}-\d{2})/) || [])[1] === date)
      if (sameDay.length) list = sameDay
    }
    list.sort((a, b) => a.localeCompare(b))
    return list.length ? list[list.length - 1] : ''
  }
  // spec 里写了分析页就按 spec 指；没写（该工作区还没锁 spec）就退回扫 docs/reviews 里最新的 html
  const analysisFromSpec = pick(/(docs\/reviews\/[^\s`"')\]]+\.html)/)
  const found = {
    spec: specRel,
    discovery: latest(/-discovery\.md$/),
    analysis: analysisFromSpec || latest(/\.html$/),
    preview: pick(/(docs\/specs\/[^\s`"')\]]*preview[^\s`"')\]]*\.html)/),
    testReport: latest(/-test-report\.md$/),
    gateLog: String(ws?.artifacts?.gate_log ?? ''),
    root,
  }
  wsArtifactCache.set(key, found)
  return found
}
// 一个工作区产出物 → {label, rel(相对主仓库根), href, exists}
const wsArtifactRows = (ws) => {
  const found = wsArtifactsOf(ws)
  const rows = [
    { label: '契约 spec', rel: found.spec },
    { label: '立项记录', rel: found.discovery },
    { label: '方案分析', rel: found.analysis },
    { label: '前端演示', rel: found.preview },
    { label: '测试报告', rel: found.testReport },
    { label: '门禁日志', rel: found.gateLog },
  ]
  return rows.map((row) => {
    const abs = row.rel ? inWorkspace(found.root, row.rel) : null
    const exists = Boolean(abs) && existsSync(abs)
    const relOut = abs ? relative(mainRoot, abs).replace(/\\/g, '/') : ''
    return {
      label: row.label,
      rel: relOut,
      href: exists ? relHrefAbs(abs) : '',
      exists,
      inside: Boolean(abs),
    }
  })
}
const pickArtifact = (re) => {
  const m = specText.match(re)
  return m ? m[1] : ''
}
const analysisPath = pickArtifact(/(docs\/reviews\/[^\s`"')\]]+\.html)/)
const previewPath = pickArtifact(/(docs\/specs\/[^\s`"')\]]*preview[^\s`"')\]]*\.html)/)
const specDate = (String(meta.spec || '').match(/(\d{4}-\d{2}-\d{2})/) || [])[1] || ''
// 证据目录按批次分子目录（如 r3/），必须递归扫
const walkFiles = (relDir) => {
  const base = inRepo(relDir)
  const found = []
  if (!base || !existsSync(base)) return found
  const walk = (abs, rel) => {
    let entries = []
    try {
      entries = readdirSync(abs, { withFileTypes: true })
    } catch {
      return
    }
    for (const ent of entries) {
      const childRel = `${rel}/${ent.name}`
      if (ent.isDirectory()) walk(join(abs, ent.name), childRel)
      else found.push(childRel)
    }
  }
  walk(base, relDir.replace(/\/+$/, ''))
  return found
}
const fileDate = (f) => {
  const m = String(f).split('/').pop().match(/^(\d{4}-\d{2}-\d{2})/)
  return m ? m[1] : ''
}
// 「最新」= 文件名日期最大；优先与 spec 同日期前缀（避免取到上一轮旧报告）；
// 同日期按路径升序取最后一个 —— 批次目录 r3/ 排在 r2/ 之后，天然优先当前批次。
const pickLatest = (files, re) => {
  let list = files.filter((f) => re.test(f))
  if (specDate) {
    const sameDay = list.filter((f) => fileDate(f) === specDate)
    if (sameDay.length) list = sameDay
  }
  list.sort((a, b) => (fileDate(a) + '|' + a).localeCompare(fileDate(b) + '|' + b))
  return list.length ? list[list.length - 1] : ''
}
const reviewFiles = walkFiles('docs/reviews')
const discoveryPath = pickLatest(reviewFiles, /-discovery\.md$/)
const testReportPath = pickLatest(reviewFiles, /-test-report\.md$/)
const lastGateLog = gates.length ? String(gates[gates.length - 1].log || '') : ''
const artifactEntries = [
  { label: '契约 spec', path: String(meta.spec || '') },
  { label: '立项记录', path: discoveryPath },
  { label: '方案分析', path: analysisPath },
  { label: '前端演示', path: previewPath },
  { label: '测试报告', path: testReportPath },
  { label: '门禁日志', path: lastGateLog },
]
const relHref = (p) => {
  const abs = inRepo(p)
  if (!abs) return ''
  return relHrefAbs(abs)
}
const relHrefAbs = (abs) => {
  // out 也走同一规范化：否则短名 cwd 与长名 abs 之间会算出跨盘符形状的相对路径
  let rel = relative(realOrResolve(out), abs).replace(/\\/g, '/')
  if (!rel.startsWith('.')) rel = './' + rel
  return rel
}
const artifactState = (a) => {
  const abs = inRepo(a.path)
  const exists = Boolean(abs) && existsSync(abs)
  return { exists, inside: Boolean(abs), href: exists ? relHref(a.path) : '' }
}
const artifactRowHtml = artifactEntries
  .map((a) => {
    const st = artifactState(a)
    const cell = st.exists ? `<a href="${esc(st.href)}">${esc(a.path)}</a>` : st.inside ? esc(a.path) : '还没有'
    return `<tr><td>${esc(a.label)}</td><td class="mono path">${cell}</td><td>${st.exists ? tag('存在', 'green') : tag('缺失', 'gold')}</td></tr>`
  })
  .join('')
// C2（v6.3.0）：概览「交付物 · 快速链接」卡（两列）；缺失显示「还没有」且不生成 <a>
const artifactItemsHtml = artifactEntries
  .map((a) => {
    const st = artifactState(a)
    const body = st.exists
      ? `<a class="art-path" href="${esc(st.href)}" target="_blank" rel="noopener" title="${esc(a.path)}">${esc(a.path)}</a>`
      : '<span class="art-path is-missing">还没有</span>'
    return `<li class="art"><span class="art-label">${esc(a.label)}</span>${body}</li>`
  })
  .join('')

// ---------------- v6.3.0 C3：头部版本迭代标题（解析失败显示「—」，不抛异常） ----------------
const skillText = readInRepo('ship-it/SKILL.md')
const changelogText = readInRepo('ship-it/CHANGELOG.md')
const curVersion = (skillText.match(/^version:\s*(\d+\.\d+\.\d+)\s*$/m) || [])[1] || ''
const versionBlocks = []
{
  let block = null
  for (const line of changelogText.split('\n')) {
    const m = line.match(/^##\s+(\d+\.\d+\.\d+)/)
    if (m) {
      block = { version: m[1], body: [] }
      versionBlocks.push(block)
    } else if (block) {
      block.body.push(line)
    }
  }
}
// 「当前版本块」= CHANGELOG 里与 SKILL frontmatter 同号的那块；还没写当前块时退回第一块。
// 「上一版」= 当前块之后的那一块；当前块还没进 CHANGELOG 时退回第一块。
const curBlockIdx = versionBlocks.findIndex((blk) => blk.version === curVersion)
const curBlock = curBlockIdx >= 0 ? versionBlocks[curBlockIdx] : versionBlocks[0]
const prevVersion = curBlockIdx >= 0
  ? (versionBlocks[curBlockIdx + 1] || {}).version || ''
  : (versionBlocks[0] || {}).version || ''
const changeSummary = curBlock
  ? (curBlock.body.map((s) => s.trim()).find(Boolean) || '')
      .replace(/\*\*/g, '')
      .replace(/[：:]\s*$/, '')
      .trim()
  : ''
const headTitle = `ship-it ${prevVersion || '—'} → ${curVersion || '—'} · ${changeSummary || '—'}`
const specHref = existsInRepo(meta.spec) ? relHref(meta.spec) : ''

const alert = conflicts.length
  ? `<section class="alert alert-error" role="alert">
  <span class="alert-icon" aria-hidden="true">!</span>
  <div class="alert-body">
    <h2 class="alert-title">有 ${conflicts.length} 个问题要处理</h2>
    <ul class="alert-list">${conflicts.map((c) => `<li>${esc(c.msg)}</li>`).join('')}</ul>
    <p class="alert-desc">看板只是投影，遇到冲突以契约为准。跑 <code>ledger.py derive</code> 重算，不要手改 <code>board.json</code>。</p>
  </div>
</section>`
  : ''

// ---------------- C3（#24）：工作区切换器 ----------------
// 只在 workspaces[] 长度 ≥2 时渲染；每个工作区一个 role="tab" 按钮，默认选中当前工作区。
// 点击后重绘概览的「状态条 / 进度卡 / 环进度 / 产出物」四块（C3 后置条件）。
//
// C2（2026-12-22）零选中回退：curWs 来自 git 运行时（分支名），可能不在 workspaces[] 名单里
// （在 worktree 里生成时分支名常是名单外的新分支）。旧写法 `curWs || wsList[0].name`
// 只在 curWs 为空时回退，非空但不在名单时匹配不到任何项 → 一个 is-active 都没有。
// 改为「名单里有 curWs 才用它，否则用第一项」：is-active 按钮恰好一个。
const activeWs = wsList.some((w) => w.name === curWs) ? curWs : (wsList[0]?.name ?? '')
const wsTabButtons = showWsPicker
  ? wsList
      .map((w) => {
        const active = w.name === activeWs
        return `<button type="button" role="tab" data-ws="${esc(w.name)}"${active ? ' class="is-active" aria-selected="true"' : ' aria-selected="false"'}>${esc(w.name)}</button>`
      })
      .join('')
  : ''
// 单工作区（无切换器）时一个 id 都不加：页面结构与改动前逐字节一致（C6 向后兼容）
const ovId = (name) => (showWsPicker ? ` id="${name}"` : '')
const wsPickerHtml = showWsPicker
  ? `<div class="ws-picker" id="ws-picker" role="tablist" aria-label="工作区切换">${wsTabButtons}</div>`
  : ''
const wsSegBar = (ws) => {
  const rs = Array.isArray(ws.rings) ? ws.rings : []
  const n = (pred) => rs.filter(pred).length
  const done = n((r) => r.state === 'done' || r.state === 'skip')
  const active = n((r) => ['active', 'concerns', 'stale', 'fail'].includes(r.state))
  const pending = rs.length - done - active
  const p = (k) => (rs.length ? Math.round((k / rs.length) * 100) : 0)
  return `<div class="segbar" role="img" aria-label="分段进度：完成 ${done}，进行 ${active}，待开始 ${pending}，阻塞 0">
  <i class="seg seg-done" style="width:${p(done)}%"></i>
  <i class="seg seg-active" style="width:${p(active)}%"></i>
  <i class="seg seg-pending" style="width:${p(pending)}%"></i>
  <i class="seg seg-blocked" style="width:0%"></i>
</div>
<div class="seglegend"><span><i class="dot seg-done"></i>完成 ${done}</span><span><i class="dot seg-active"></i>进行 ${active}</span><span><i class="dot seg-pending"></i>待开始 ${pending}</span><span><i class="dot seg-blocked"></i>阻塞 0</span></div>`
}
// 每个工作区一份概览数据，供页面切换时重绘（不发请求、不刷新页面）
const wsOverview = wsList.map((w) => {
  const rs = Array.isArray(w.rings) ? w.rings : []
  const d = rs.filter((r) => r.state === 'done' || r.state === 'skip').length
  const one = w.current ?? {}
  const delivered = rs.length > 0 && rs.every((r) => r.state === 'done' || r.state === 'skip')
  const rows = wsArtifactRows(w)
  return {
    name: w.name,
    path: w.path ?? '',
    spec: w.spec ?? '',
    step: one.step ?? '',
    stepName: one.name ?? '',
    gate: one.gate ?? '',
    gateState: one.gate_state ?? 'PENDING',
    next: one.next ?? '',
    delivered,
    done: d,
    total: rs.length || 9,
    pct: rs.length ? Math.round((d / rs.length) * 100) : 0,
    segbar: wsSegBar(w),
    events: (w.stats ?? {}).events ?? 0,
    decisions: (w.stats ?? {}).decisions ?? 0,
    gates: (w.stats ?? {}).gates ?? 0,
    artifacts: rows.map((r) => ({ label: r.label, rel: r.rel, href: r.href, exists: r.exists })),
    rings: rs.map((r) => ({ id: r.id, name: r.name ?? '', state: r.state ?? 'pending', gate: r.gate ?? '', elapsed: r.elapsed ?? '', text: stepOf(r.state).text, icon: stepOf(r.state).icon ?? '', kind: stepOf(r.state).kind })),
  }
})
// 首屏按当前工作区渲染；找不到时退回第一项（与切换器 is-active 同一口径，C2）
const firstWs = wsOverview.find((w) => w.name === activeWs) || wsOverview[0] || null

// ---------------- C9（v8.2.0）：首屏数据源改为 workspaces[] 中 activeWs 对应项 ----------------
// schema 3 的 board.json 顶层不再有 current / rings / conflicts / stats.done，全部改由
// firstWs 提供。legacy 形状（无 workspaces[]）时 firstWs 为 null，沿用顶层值，行为不变。
const hasWsView = Boolean(firstWs)
if (hasWsView) {
  // 覆写首屏数据源：后面的渲染代码全部读这些变量，无需逐处改
  cur = { step: firstWs.step, name: firstWs.stepName, gate: firstWs.gate, gate_state: firstWs.gateState, next: firstWs.next }
  rings = wsList.find((w) => w.name === firstWs.name)?.rings ?? []
  stats = { events: firstWs.events, decisions: firstWs.decisions, gates: firstWs.gates }
  // C9：meta 的 spec 四件套与 rounds 已下沉到 workspaces[]——把选中项的值补回 meta，
  // 让下游所有 meta.spec / meta.status / meta.rounds 引用自然读到正确值。
  const wsSpec = wsSpecInfo.get(firstWs.name) ?? {}
  const wsRound = wsList.find((w) => w.name === firstWs.name)?.rounds ?? 1
  meta.spec = firstWs.spec
  meta.status = wsSpec.status ?? ''
  meta.revision = wsSpec.revision ?? ''
  meta.sign_hash = wsSpec.sign_hash ?? ''
  meta.rounds = wsRound
  // rings 已换成选中项——所有由它派生的值都要重算（doneCount / pct / isDelivered / segCounts / segPct）
  refreshRingDerived()
}
// 轮次：新形状下它在 workspaces[] 每项里，不在 meta 里
const viewRounds = hasWsView ? (wsList.find((w) => w.name === firstWs.name)?.rounds ?? 1) : (meta.rounds ?? 1)
// spec 路径：新形状下每项自带，legacy 用 meta.spec
const viewSpecRel = hasWsView ? firstWs.spec : (meta.spec ?? '')

// C9：三类冲突构建期现算（判据与 ledger.compute_conflicts 逐类一致）——
//   status_step      spec.status 与 current.step 不在允许区间
//   sign_missing     spec 已 signed/accepted 但没有 sign_hash
//   ring_without_gate 某环标了 done/concerns，但之前没有 exit=0 且 step 匹配的门禁
// ring_at 从顶层全量 recent 里该工作区每环最后一条 ring 事件重建。
const STATUS_RANGE = { draft: [1, 2], signed: [3, 6], accepted: [7, 9] }
const atLe = (a, b) => {
  const da = Date.parse(a || '')
  const db = Date.parse(b || '')
  if (Number.isFinite(da) && Number.isFinite(db)) return da <= db
  return String(a || '') <= String(b || '')
}
const computeConflicts = () => {
  if (!hasWsView) return Array.isArray(b.conflicts) ? b.conflicts : []
  const out = []
  const wsName = firstWs.name
  const specInfo = wsSpecInfo.get(wsName) ?? {}
  const status = String(specInfo.status ?? '').trim()
  const step = Number(firstWs.step) || 0
  if (STATUS_RANGE[status]) {
    const [lo, hi] = STATUS_RANGE[status]
    if (!(step >= lo && step <= hi)) {
      out.push({ kind: 'status_step', msg: `spec 状态是 ${status}（允许 Step ${lo}–${hi}），看板停在 Step ${step}` })
    }
  }
  if ((status === 'signed' || status === 'accepted') && !String(specInfo.sign_hash ?? '').trim()) {
    out.push({ kind: 'sign_missing', msg: `spec 已经是 ${status}，但没有 sign_hash` })
  }
  // ring_at：该工作区每环最后一条 ring 事件的 at
  const ringAt = {}
  for (const ev of allRecent) {
    if (ev?.type !== 'ring') continue
    if (String(ev.workspace ?? '') !== wsName) continue
    const rid = Number(ev.id)
    if (rid >= 1 && rid <= 9) ringAt[rid] = String(ev.at ?? '')
  }
  const okGates = allRecent.filter((ev) => ev?.type === 'gate' && ev.exit === 0 && String(ev.workspace ?? '') === wsName)
  for (const r of rings) {
    if (r.state !== 'done' && r.state !== 'concerns') continue
    const at = ringAt[r.id] ?? ''
    const hit = okGates.some((g) => Number(g.step) === Number(r.id) && (!at || atLe(g.at, at)))
    if (!hit) {
      out.push({ kind: 'ring_without_gate', msg: `环 ${r.id}「${r.name}」标了 ${r.state}，但之前没有 exit=0 的门禁事件（gate 要带 --step ${r.id}）` })
    }
  }
  return out
}
conflicts = computeConflicts()

// ---------------- BOARD.md ----------------
const md = []
md.push(`# 看板 · ${meta.project ?? '未命名'}`)
md.push('')
md.push(`更新：${meta.updated ?? '—'} ｜ spec：${meta.spec || '未关联'} ｜ 状态：${meta.status || '—'} ｜ 修订：${meta.revision || '—'}`)
md.push('')
md.push('## 现在在哪')
md.push(`Step ${cur.step ?? '—'} ${cur.name ?? ''} ｜ 门禁：${cur.gate ?? '—'}（${cur.gate_state ?? 'PENDING'}）｜ 已用：${cur.elapsed ?? '—'} ｜ 下一步：${cur.next ?? '—'}`)
md.push('')
md.push(`进度：已完成 ${doneCount}/${rings.length} 步（${pct}%）· 当前第 ${cur.step ?? '—'} 步 ${cur.name ?? ''}${meta.rounds > 1 ? ` ｜ 第 ${meta.rounds} 轮` : ''} ｜ 事件 ${stats.events ?? 0} 条 ｜ 决策 ${stats.decisions ?? 0} 条 ｜ 门禁 ${stats.gates ?? 0} 次`)
md.push('')
if (degraded) {
  md.push(`> 退化模式（C2）：预估产物超 ${SIZE_LIMIT_KB}KB，各视图只保留最近 ${EMBED_LIMIT} 条，更早 ${droppedCount} 条未嵌入；全量见 docs/board/board.json。`)
  md.push('')
}
if (conflicts.length) {
  md.push('## 冲突')
  for (const c of conflicts) md.push(`- ⚠ ${c.msg}`)
  md.push('')
}
md.push('## 环进度')
md.push('| 步 | 名称 | 状态 | 门禁 | 用时 | 备注 |')
md.push('|---|---|---|---|---|---|')
for (const r of rings) md.push(`| ${r.id} | ${r.name ?? ''} | ${stepOf(r.state).text} | ${r.gate ?? ''} | ${r.elapsed ?? ''} | ${r.note ?? ''} |`)
md.push('')
{
  const mdDone = rings.filter((r) => r.state === 'done' || r.state === 'skip').length
  const mdActive = rings.filter((r) => ['active', 'concerns', 'stale', 'fail'].includes(r.state)).length
  const mdPending = rings.length - mdDone - mdActive
  md.push('## 任务树（权重 1）')
  for (const r of rings) {
    const ratio = r.state === 'done' || r.state === 'skip' ? 100 : r.state === 'active' ? 40 : 0
    md.push(`- ${r.name ?? ''} · 权重 1 · ${ratio}% · ${stepOf(r.state).text}${r.gate ? `（二级：${r.gate}）` : ''}`)
  }
  md.push('')
  md.push('## 定时摘要')
  md.push('| 窗口 | 门禁 | 决策 | 最近 3 条 |')
  md.push('|---|---|---|---|')
  const mdNow = Date.parse(meta.updated || '') || Date.now()
  for (const [label, ms] of [['最近 15m', 15 * 60 * 1000], ['最近 1h', 60 * 60 * 1000]]) {
    const inWin = (t) => { const d = Date.parse(String(t || '')); return !isNaN(d) && d >= mdNow - ms }
    const gs = gates.filter((g) => inWin(g.at))
    const ds = decisions.filter((d) => inWin(d.at))
    const titles = [...gs.slice(-3).map((g) => g.name), ...ds.slice(-3).map((d) => d.question)].filter(Boolean).slice(-3)
    md.push(`| ${label} | ${gs.length} | ${ds.length} | ${titles.length ? titles.join(' · ') : '无'} |`)
  }
  md.push('')
  md.push(`分段进度：完成 ${mdDone} / 进行 ${mdActive} / 待开始 ${mdPending} / 阻塞 0`)
  md.push('')
}
if (decisions.length) {
  md.push('## 决策台账')
  md.push('| 编号 | 步 | 问题 | 选择 | 由谁 | 讨论 | 依据 |')
  md.push('|---|---|---|---|---|---|---|')
  for (const d of decisions) md.push(`| ${d.id} | ${d.step ?? ''} | ${d.question ?? ''} | ${d.chosen ?? ''} | ${KIND[d.decided_by] ?? ''} | ${d.note ?? '—'} | ${(d.evidence ?? []).join('<br>')} |`)
  md.push('')
}
if (gates.length) {
  md.push('## 门禁留痕')
  md.push('| 检查 | 阶段 | 步 | 退出码 | 结果 | 时间 | 日志 |')
  md.push('|---|---|---|---|---|---|---|')
  for (const g of gates) md.push(`| ${g.name ?? ''} | ${g.stage ?? ''} | ${g.step ?? ''} | ${g.exit ?? ''} | ${g.result ?? ''} | ${g.at ?? ''} | ${g.log ?? ''} |`)
  md.push('')
}
if (patrol.length) {
  md.push('## 监察巡视')
  for (const p of patrol) md.push(`- 第 ${p.round ?? '—'} 轮 ${p.at ?? ''}：成员 ${(p.members ?? []).join('/')}，异常 ${p.abnormal ?? 0}`)
  md.push('')
}
if (tests.length) {
  md.push('## 测试')
  for (const t of tests) md.push(`- ${t.at ?? ''} 条款 ${(t.clauses ?? []).join('/')}：用例 ${t.cases ?? '—'}，通过 ${t.pass ?? '—'}，失败 ${t.fail ?? '—'}，跳过 ${t.skip ?? '—'}`)
  md.push('')
}
if (blocks.length || backlog.length || blocksClosed.length || backlogClosed.length) {
  md.push('## 待办与阻塞')
  for (const x of backlog) md.push(`- [待办] ${x.id}（${x.severity ?? '—'}）${x.desc}`)
  for (const x of blocks) md.push(`- [阻塞] ${x.id} ${x.desc}（自 ${x.since ?? '—'}，第 ${x.rounds ?? 0} 轮）`)
  for (const x of backlogClosed) md.push(`- [已完成] ${x.id} ${x.desc ?? ''}`)
  for (const x of blocksClosed) md.push(`- [已解除] ${x.id} ${x.desc ?? ''}`)
  md.push('')
}
const mdText = md.join('\n')

// Ant Steps：圆形序号 + 标题 + 描述
const steps = rings
  .map((r) => {
    const s = stepOf(r.state)
    // C4（v6.3.0）：全部完成时不再有「当前」环
    const isCur = !isDelivered && Number(r.id) === Number(cur.step)
    return `<li class="step" data-kind="${s.kind}${isCur ? ' is-current' : ''}">
  <span class="step-dot" aria-hidden="true">${s.icon ?? esc(r.id)}</span>
  <div class="step-body">
    <div class="step-title">${esc(r.name ?? '')}${isCur ? '<span class="step-now">当前</span>' : ''}</div>
    <div class="step-desc">${esc(s.text)}${r.gate ? ` · <code title="${esc(r.gate)}">${esc(r.gate)}</code>` : ''}${r.elapsed ? ` · ${esc(r.elapsed)}` : ''}</div>
  </div>
</li>`
  })
  .join('')

const treeRows = rings
  .map((r) => {
    const s = stepOf(r.state)
    const isCur = Number(r.id) === Number(cur.step)
    const done = isDone(r)
    const ratio = done ? 100 : r.state === 'active' ? 40 : 0
    return `<li class="tree-node" data-state="${esc(r.state || 'pending')}${isCur ? ' is-current' : ''}">
  <div class="tree-row"><span class="tree-dot" aria-hidden="true">${s.icon ?? esc(r.id)}</span><b>${esc(r.name ?? '')}</b>
  <span class="muted">权重 ${ringWeight} · ${ratio}%</span>${tag(s.text, done ? 'green' : r.state === 'active' ? 'blue' : 'default')}</div>
  ${r.gate ? `<div class="tree-sub">二级：<code>${esc(r.gate)}</code>${r.note ? ` · ${esc(clip(r.note))}` : ''}</div>` : ''}
</li>`
  })
  .join('')
const segBar = `<div class="segbar" role="img" aria-label="分段进度：完成 ${segCounts.done}，进行 ${segCounts.active}，待开始 ${segCounts.pending}，阻塞 ${segCounts.blocked}">
  <i class="seg seg-done" style="width:${segPct(segCounts.done)}%"></i>
  <i class="seg seg-active" style="width:${segPct(segCounts.active)}%"></i>
  <i class="seg seg-pending" style="width:${segPct(segCounts.pending)}%"></i>
  <i class="seg seg-blocked" style="width:${segPct(segCounts.blocked)}%"></i>
</div>
<div class="seglegend"><span><i class="dot seg-done"></i>完成 ${segCounts.done}</span><span><i class="dot seg-active"></i>进行 ${segCounts.active}</span><span><i class="dot seg-pending"></i>待开始 ${segCounts.pending}</span><span><i class="dot seg-blocked"></i>阻塞 ${segCounts.blocked}</span></div>`

const RECENT_LIMIT = 5 // C5（v6.3.0）：决策 / 测试 / 时间线默认各显示最近 5 条
// C5/C6（v6.3.0）：渲染层倒序（最新在上）；board.json 的数据顺序不变
const decisionsDesc = decisions.slice().reverse()
const decisionCards = decisions.length
  ? decisionsDesc
      .map((d, idx) => {
        const ev = (d.evidence ?? [])
          .map((p) => {
            if (existsInRepo(p)) return `<a class="path" href="${esc(relHref(p))}"><code>${esc(p)}</code></a>`
            // C15：越界路径按「缺失」处理，不生成 href
            return inRepo(p) ? `<code class="path">${esc(p)}</code>` : '<code class="path">还没有</code>'
          })
          .join(' ')
        const opts = (d.options ?? []).length
          ? `<div class="opts">${(d.options ?? [])
              .map((o) => `<span class="opt${String(o).startsWith(String(d.chosen)) ? ' is-selected' : ''}">${esc(clip(o))}</span>`)
              .join('')}</div>`
          : ''
        const folded = idx >= RECENT_LIMIT
        return `<article class="card" data-by="${d.decided_by === 'user' ? 'user' : 'agent'}"${folded ? ' hidden data-folded="1"' : ''}>
  <div class="card-head"><code class="card-id">${esc(d.id)}</code>${tag(KIND[d.decided_by] ?? '', d.decided_by === 'user' ? 'blue' : 'default')}</div>
  <p class="card-q">${esc(clip(d.question))}</p>
  ${opts}
  <div class="card-meta"><span>选 <b>${esc(clip(d.chosen))}</b></span>${d.step ? `<span>Step ${esc(d.step)}</span>` : ''}${d.at ? `<span>${esc(fmt(d.at))}</span>` : ''}${d.reversible === false ? tag('不可逆', 'red') : ''}</div>
  <p class="card-ev">讨论 ${d.note ? esc(clip(d.note)) : '—'} · 依据 ${ev || tag('缺依据', 'red')}</p>
</article>`
      })
      .join('')
  : '<p class="empty">还没有决策记录。</p>'
const decisionFold = decisionsDesc.length > RECENT_LIMIT
  ? `<div class="foldbar"><button type="button" id="df-old" aria-expanded="false" data-label="展开全部 ${decisionsDesc.length} 条">展开全部 ${decisionsDesc.length} 条</button></div>`
  : ''

const gateRows = gates.length
  ? gates
      .map(
        (g) => {
          const logOk = existsInRepo(g.log)
          // C15：越界日志路径按「缺失」处理，不生成 href
          const logCell = logOk ? `<a href="${esc(relHref(g.log))}">${esc(g.log)}</a>` : inRepo(g.log) ? esc(g.log ?? '—') : '还没有'
          return `<tr class="${g.result === 'FAIL' ? 'is-bad' : ''}">
  <td class="mono">${esc(g.name ?? '')}</td><td class="mono muted">${esc(g.stage ?? '')}</td><td class="num">${esc(g.step ?? '—')}</td>
  <td class="num">${esc(g.exit ?? '—')}</td><td>${tag(g.result ?? '—', tagType(g.result))}</td>
  <td class="mono muted">${esc(fmt(g.at))}</td><td class="mono muted path">${logCell}</td>
</tr>`
        },
      )
      .join('')
  : ''

// 时间线：全量事件 + 默认折叠更早的部分 + 环事件详细化（C1/C2/C4）
const TL_VISIBLE = RECENT_LIMIT // C5（v6.3.0）：时间线默认只展开最近 5 条
const ringNameOf = (id) => (rings.find((r) => r.id === id) || {}).name || `环 ${id}`
// C1（v5.5.0）：round 事件渲染成轮次分隔线；第 N 个 round 事件 = 开第 N+1 轮
const roundNumbers = new Map()
{
  // C2（v6.0.1）：用全量事件计数，避免退化/截断后轮次编号偏移
  let n = 1
  for (const e of allRecent) if ((e.type ?? '') === 'round') { n += 1; roundNumbers.set(e, n) }
}
const specShort = (s) => String(s ?? '').split('/').pop().replace(/\.md$/, '')
const renderEvent = (e) => {
  const k = e.type ?? '?'
  let what = ''
  if (k === 'ring') {
    const st = stepOf(e.state).text
    const extra = []
    if (e.gate) extra.push(`门禁 ${e.gate}`)
    if (e.elapsed) extra.push(`用时 ${e.elapsed}`)
    if (e.note) extra.push(e.note.length > 40 ? `${e.note.slice(0, 40)}…` : e.note)
    const detail = extra.length ? `（${extra.join('，')}）` : ''
    what = `环 ${e.id} ${esc(ringNameOf(Number(e.id)))} → ${st}${esc(detail)}`
    if (e.note && e.note.length > 40) what = `<span title="${esc(e.note)}">${what}</span>`
  } else if (k === 'gate') what = `${esc(e.name)} 退出码 ${esc(e.exit)} ${tag(e.exit === 0 ? 'PASS' : e.exit === 2 ? 'SKIP' : 'FAIL', e.exit === 0 ? 'green' : e.exit === 2 ? 'default' : 'red')}`
  else if (k === 'decision') what = `${esc(e.id)} 选 ${esc(e.chosen)} · ${esc(KIND[e.by === 'user' ? 'user' : 'agent'])}`
  else if (k === 'patrol') what = `第 ${esc(e.round)} 轮巡视，异常 ${esc(e.abnormal ?? 0)}`
  else if (k === 'pause') what = `暂停，快照 rev ${esc(e.spec_before_revision ?? '—')}`
  else if (k === 'review') what = `${esc(e.role ?? 'review')} ${esc(e.verdict)}（${esc(e.stage ?? '')}）`
  else if (k === 'test') what = `测试 ${esc(e.cases ?? '—')} 例，失败 ${esc(e.fail ?? 0)}，跳过 ${esc(e.skip ?? 0)}`
  else if (k === 'block') what = `阻塞 ${esc(e.id)}${e.state === 'resolved' ? '（已解除）' : ''}：${esc(e.desc ?? '')}`
  else if (k === 'backlog') what = `待办 ${esc(e.id)}${e.state === 'done' ? '（已完成）' : ''}：${esc(e.desc ?? '')}`
  else if (k === 'round') what = `<b>── 第 ${roundNumbers.get(e) ?? 2} 轮 · ${esc(specShort(e.spec))} ──</b>${e.note ? ` <span class="muted">（${esc(e.note.length > 40 ? `${e.note.slice(0, 40)}…` : e.note)}）</span>` : ''}`
  return `<li data-kind="${esc(k)}"><time>${esc(short(e.at))}</time><span class="tl-kind">${esc(k)}</span><span>${what}</span></li>`
}
// C6（v6.3.0）：渲染层倒序（最新在上）；board.json 的 recent 仍是追加序（不变式）
const tlDesc = recent.slice().reverse()
// C6 验收修复：跨天时插日期分隔行，否则「09:12 → 16:25」人眼像乱序（其实是前一天）。
// 约束：<time> 里仍只放 HH:MM（既有用例按 HH:MM 正则提取）；分隔行不带 data-kind
//（否则会污染 li[data-kind] 计数）；折叠时分隔行跟随它下方第一条事件一起显隐。
const dayKeyOf = (t) => {
  const d = toBeijing(t)
  if (!d) return String(t ?? '').slice(0, 10)
  return `${d.getUTCFullYear()}-${pad2(d.getUTCMonth() + 1)}-${pad2(d.getUTCDate())}`
}
const tlRows = []
{
  let lastDay = ''
  for (const e of tlDesc) {
    const dk = dayKeyOf(e.at)
    if (dk && dk !== lastDay) {
      tlRows.push({ day: dk })
      lastDay = dk
    }
    tlRows.push({ event: e })
  }
}
const visibleRows = []
const olderRows = []
{
  let seen = 0
  for (const row of tlRows) {
    const hidden = seen >= TL_VISIBLE
    if (row.event) seen += 1
    if (hidden) olderRows.push({ row, hidden })
    else visibleRows.push({ row, hidden })
  }
}
const tlRowHtml = ({ row, hidden }) => {
  if (row.day) {
    return `<li class="tl-day${hidden ? ' tl-early' : ''}"${hidden ? ' hidden' : ''}><b>── ${esc(row.day)} ──</b></li>`
  }
  const html = renderEvent(row.event)
  return hidden ? html.replace('<li ', '<li hidden class="tl-early" ') : html
}
const tlOlderCount = tlDesc.length - Math.min(TL_VISIBLE, tlDesc.length)
const toggleRow = tlOlderCount
  ? `<li class="tl-toggle-row" data-toggle-row="1"><button type="button" id="tl-toggle" aria-expanded="false" data-label="展开全部 ${recent.length} 条">展开全部 ${recent.length} 条</button></li>`
  : ''
const timeline = recent.length
  ? visibleRows.map(tlRowHtml).join('') + toggleRow + olderRows.map(tlRowHtml).join('')
  : '<li class="empty">还没有事件。</li>'

const closedRow = (x) => `<li><s>${esc(x.id)}</s> ${esc(x.desc ?? '')}</li>`
const backlogClosedItems = (backlogClosed ?? []).map(closedRow).join('')
const blockClosedItems = (blocksClosed ?? []).map(closedRow).join('')

const patrolRows = patrol.length
  ? patrol
      .map(
        (p) => `<tr><td class="num">${esc(p.round ?? '—')}</td><td class="mono muted">${esc(fmt(p.at))}</td>
  <td class="mono muted">${esc((p.members ?? []).join(', ') || '—')}</td>
  <td>${tag(p.abnormal ? `${p.abnormal} 异常` : '正常', p.abnormal ? 'red' : 'green')}</td>
  <td class="mono muted">${esc(p.last_active_at ? fmt(p.last_active_at) : '—')}</td></tr>`,
      )
      .join('')
  : ''

const reviewRows = reviews.length
  ? reviews
      .map(
        (r) => `<tr><td class="mono muted">${esc(fmt(r.at))}</td><td>${esc(r.role ?? '—')}</td><td class="mono">${esc(r.stage ?? '')}</td>
  <td>${tag(r.verdict ?? '—', r.verdict === 'PASS' ? 'green' : r.verdict === 'BLOCK' ? 'red' : 'gold')}</td>
  <td class="mono muted path">${esc(r.report ?? '—')}</td></tr>`,
      )
      .join('')
  : ''

const testsDesc = tests.slice().reverse()
const testRows = tests.length
  ? testsDesc
      .map(
        (t, idx) => `<tr class="test-row"${idx >= RECENT_LIMIT ? ' hidden data-folded="1"' : ''}><td class="mono muted">${esc(fmt(t.at))}</td><td class="mono">${esc((t.clauses ?? []).join(' '))}</td>
  <td class="num">${esc(t.cases ?? '—')}</td><td class="num">${esc(t.pass ?? '—')}</td>
  <td class="num is-error">${esc(t.fail ?? '—')}</td><td class="num">${esc(t.skip ?? '—')}</td>
  <td class="mono muted path">${esc(t.report ?? '—')}</td></tr>`,
      )
      .join('')
  : ''
const testFold = testsDesc.length > RECENT_LIMIT
  ? `<div class="foldbar"><button type="button" id="tf-old" aria-expanded="false" data-label="展开全部 ${testsDesc.length} 条">展开全部 ${testsDesc.length} 条</button></div>`
  : ''

const listHtml = (items, empty) => (items.length ? items.join('') : `<li class="empty">${empty}</li>`)
const backlogItems = listHtml(
  backlog.map((x) => `<li>${tag(x.severity ?? '—', String(x.severity).toLowerCase() === 'p0' ? 'red' : String(x.severity).toLowerCase() === 'p1' ? 'gold' : 'default')} <code>${esc(x.id)}</code> ${esc(x.desc)}</li>`),
  '没有待办。',
)
const blockItems = listHtml(
  blocks.map((x) => `<li><code>${esc(x.id)}</code> ${esc(x.desc)} <span class="muted">（自 ${esc(fmt(x.since))}，第 ${esc(x.rounds ?? 0)} 轮）</span></li>`),
  '没有阻塞。',
)
const pauseItems = listHtml(
  pauses.map((p) => `<li><time>${esc(fmt(p.at))}</time> 暂停，spec 快照 rev ${esc(p.spec_before_revision ?? '—')} → <code>${esc(p.snapshot ?? '—')}</code></li>`),
  '没有暂停记录。',
)

// C3（#24）：工作区切换器要的数据（每工作区的概览摘要 + 产出物链接）随 board 一起嵌入。
// 退化模式下也保留：它只是摘要，不含全量事件，体积可控。
// 只嵌 __wsOverview（已过 containment 的视图数据），**不嵌** board.json 里原始的 workspaces[]——
// 那里面是未清洗的路径字符串，被 containment 拒绝的越界路径会随 JSON 一起进产物（C4 实测踩过）。
const { workspaces: _rawWorkspaces, ...boardRest } = b
const wsPayload = wsOverview.length ? { ...boardRest, __wsOverview: wsOverview } : boardRest
const embeddedRaw = degraded
  ? JSON.stringify({ schema: b.schema, meta, current: cur, rings, conflicts, stats, recent,
      ...(wsOverview.length ? { current_workspace: curWs, __wsOverview: wsOverview } : {}),
      degraded: { dropped: droppedCount, limit_kb: SIZE_LIMIT_KB, full: 'docs/board/board.json' } })
  : JSON.stringify({ ...wsPayload, meta, current: cur, rings, gates, decisions, patrol, pauses, reviews, tests, blocks, backlog, conflicts })
// C14（v6.3.0）：JSON.stringify 之后再转义 < 与 U+2028/2029，避免备注里的 </script> 截断脚本块。
// 用 JSON 的 \uXXXX 转义（不用 HTML 实体——实体写进 JSON 字面量会破坏数据）。
const embedded = embeddedRaw
  .replace(/</g, '\\u003c')
  .replace(/\u2028/g, '\\u2028')
  .replace(/\u2029/g, '\\u2029')

// ---------------- 页面 ----------------
const html = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>看板 · ${esc(meta.project ?? '未命名')}</title>
<style>
${CSS}
</style>
<style>
.segbar{display:flex;height:12px;border-radius:9999px;overflow:hidden;background:var(--border-2)}
.seg{display:block;height:100%}
.seg-done{background:var(--color-success)}
.seg-active{background:var(--color-primary)}
.seg-pending{background:var(--border)}
.seg-blocked{background:var(--color-error)}
.seglegend{display:flex;gap:16px;margin-top:8px;font-size:12px;color:var(--text-3)}
.dot{display:inline-block;width:8px;height:8px;border-radius:9999px;margin-right:4px}
.tree{list-style:none;margin:0;padding:0}
.tree-node{border-left:2px solid var(--border-2);padding:8px 0 8px 12px;margin-left:8px}
.tree-node[data-state="done"]{border-left-color:var(--color-success)}
.tree-node.is-current{border-left-color:var(--color-primary)}
.tree-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.tree-dot{display:inline-flex;width:16px;height:16px;align-items:center;justify-content:center;border-radius:9999px;background:var(--fill-2);font-size:12px}
.tree-sub{margin-top:4px;font-size:12px;color:var(--text-3)}
.artifact-table td{padding:8px}
/* C6（v6.3.0 验收修复）：时间线日期分隔行——跨天时给人眼一个断点（不写死 px/颜色） */
.tl-day{padding-bottom:4px;color:var(--text-3)}
.tl-day::before{background:var(--border-2)}
.tl-day b{font-size:var(--fs-xs);font-weight:600;letter-spacing:.04em}
/* C1（v6.3.0）：图例整项换行，不拆词 */
.seglegend{flex-wrap:wrap;row-gap:4px}
.seglegend>span{white-space:nowrap}
/* C8（v6.3.0）：概览首屏 = 48px 状态条 + 三卡（样式只在本内联块里加，不动 board.css） */
.ov-top{margin-top:24px}
.ov-status{display:flex;align-items:center;gap:12px;flex-wrap:wrap;min-height:48px;padding:4px 16px;
  background:var(--bg-container);border:1px solid var(--border-2);border-radius:var(--radius-lg);font-size:var(--fs-md)}
.ov-status .ov-step{font-weight:600}
.ov-status .ov-sep{color:var(--text-4)}
.ov-cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:16px;align-items:stretch}
.ov-cards>.panel{padding:16px;min-width:0}
.ov-cards .segbar{margin-top:8px}
.ov-cards .seglegend{margin-top:8px;font-size:var(--fs-xs);line-height:20px}
.artlist{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;column-gap:12px;row-gap:4px}
.art{display:flex;flex-direction:column;min-width:0;line-height:20px}
.art-label{font-size:var(--fs-xs);color:var(--text-3)}
.art-path{font-family:var(--mono);font-size:var(--fs-xs);color:var(--text-2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
a.art-path{color:var(--color-primary)}
.art-path.is-missing{color:var(--text-4)}
.foldbar{margin-top:12px}
.toolbar .btn{display:inline-flex;align-items:center;height:32px;padding:0 15px;border:1px solid var(--border);
  border-radius:var(--radius);color:var(--text);text-decoration:none;font-size:var(--fs-md)}
.toolbar .btn:hover{color:var(--color-primary-hover);border-color:var(--color-primary-hover)}
@media (max-width:820px){.ov-cards{grid-template-columns:1fr}}
@media (max-width:600px){.artlist{grid-template-columns:1fr}}
/* C3（#24）：工作区切换器——复用 .tabs 的激活态口径（主色文字 + 2px 下划线，无背景） */
.ws-picker{display:flex;gap:var(--sp-5);flex-wrap:wrap;margin-top:24px;border-bottom:1px solid var(--border-2)}
.ws-picker button{border:0;background:transparent;height:40px;padding:0;border-radius:0;color:var(--text-2);
  border-bottom:2px solid transparent;position:relative;top:1px;font-size:var(--fs-md);cursor:pointer}
.ws-picker button:hover{color:var(--color-primary-hover)}
.ws-picker button.is-active{color:var(--color-primary);font-weight:600;border-bottom-color:var(--color-primary)}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="head-row">
    <div>
      <h1>${esc(headTitle)}</h1>
      <div class="meta-line">
        ${meta.spec && inRepo(meta.spec)
          ? `<span>spec ${specHref
              ? `<a class="mono" href="${esc(specHref)}" target="_blank" rel="noopener">${esc(meta.spec)}</a>`
              : `<b class="mono">${esc(meta.spec)}</b>`}</span>
        <span>状态 <b>${esc(meta.status || '—')}</b></span>
        <span>修订 <b>${esc(meta.revision ?? '—')}</b></span>`
          : '<span>未关联 spec（本看板只记事件，不做契约联动）</span>'}
        ${meta.sign_hash ? `<span>签名 <b class="mono">${esc(String(meta.sign_hash).slice(0, 12))}…</b></span>` : ''}
        ${meta.track ? `<span>轨道 <b>${esc(meta.track)}</b></span>` : ''}
        ${meta.mode ? `<span>形态 <b>${esc(meta.mode)}</b></span>` : ''}
        ${meta.issue ? `<span>issue <b>${esc(meta.issue)}</b></span>` : ''}
        ${meta.rounds > 1 ? `<span>轮次 <b>第 ${esc(meta.rounds)} 轮</b></span>` : ''}
        <span>更新 <b>${esc(fmt(meta.updated))}</b></span>
      </div>
    </div>
    <div class="toolbar">
      <a class="btn" href="BOARD.md" target="_blank" rel="noopener">导出 MD</a>
    </div>
  </div>
  <div class="tabs" id="tabs" role="tablist">
    <button type="button" role="tab" data-view="overview" class="is-active" aria-selected="true" aria-controls="panel-overview">概览</button>
    <button type="button" role="tab" data-view="tree" aria-selected="false" aria-controls="panel-tree">任务树</button>
    <button type="button" role="tab" data-view="contract" aria-selected="false" aria-controls="panel-contract">契约</button>
    <button type="button" role="tab" data-view="test" aria-selected="false" aria-controls="panel-test">测试</button>
    <button type="button" role="tab" data-view="supervise" aria-selected="false" aria-controls="panel-supervise">监督</button>
  </div>
</header>

${alert}

<section data-views="overview" id="panel-overview" role="tabpanel">
  ${wsPickerHtml}
  <div class="ov-top" id="ov-top">
    <div class="ov-status" id="ov-status">
      <span class="ov-step">${isDelivered ? '交付完成' : `Step ${esc(cur.step ?? '—')} ${esc(cur.name ?? '')}`}</span>
      <span class="ov-sep" aria-hidden="true">｜</span>
      <span>门禁 <code>${esc(cur.gate || '—')}</code> ${tag(cur.gate_state ?? 'PENDING', tagType(cur.gate_state))}</span>
      <span class="ov-sep" aria-hidden="true">｜</span>
      <span>下一步 ${esc(cur.next ?? '—')}</span>
    </div>
    <div class="ov-cards">
      <div class="panel ov-progress" id="ov-progress">
        <div class="k">进度</div>
        <div class="big"${ovId('ov-big')}>${doneCount}<small>/ ${rings.length} 步</small></div>
        <div${ovId('ov-segbar')}>${segBar}</div>
        <div class="stat stat-inset"><span class="muted">已完成</span><span${ovId('ov-done')}>${doneCount} / ${rings.length} 步（${pct}%）</span></div>
        <div class="stat"><span class="muted">当前第</span><span${ovId('ov-curstep')}>${isDelivered ? '—' : `${esc(cur.step ?? '—')} 步 · ${esc(cur.name ?? '')}`}</span></div>
      </div>
      <div class="panel ov-artifacts" id="ov-artifacts">
        <div class="k">交付物 · 快速链接</div>
        <ul class="artlist" id="artlist">${artifactItemsHtml}</ul>
      </div>
      <div class="panel ov-records" id="ov-records">
        <div class="k">记录量</div>
        <div class="stat"><span class="muted">事件</span><span${ovId('ov-events')}>${esc(stats.events ?? 0)} 条</span></div>
        <div class="stat"><span class="muted">决策</span><span${ovId('ov-decisions')}>${esc(stats.decisions ?? 0)} 条</span></div>
        <div class="stat"><span class="muted">门禁</span><span${ovId('ov-gates')}>${esc(stats.gates ?? 0)} 次</span></div>
      </div>
    </div>
  </div>

  <h2 class="section">环进度 <span class="n"${ovId('ov-ringcount')}>${rings.length} 步</span></h2>
  <ul class="steps"${ovId('ov-steps')}>${steps}</ul>

  <h2 class="section">事件时间线 <span class="n">最近 ${Math.min(TL_VISIBLE, recent.length)} 条 / 共 ${recent.length} 条</span></h2>
  <ul class="tl">${timeline}</ul>
</section>

<section data-views="tree" id="panel-tree" role="tabpanel">
  <h2 class="section">任务树 <span class="n">${rings.length} 环 · 权重 ${ringWeight}</span></h2>
  <ul class="tree">${treeRows}</ul>

  <h2 class="section">定时摘要 <span class="n">15m / 1h</span></h2>
  <table><thead><tr><th scope="col">窗口</th><th scope="col">门禁</th><th scope="col">决策</th><th scope="col">最近 3 条</th></tr></thead><tbody>${summaryRows}</tbody></table>
</section>

<section data-views="contract" id="panel-contract" role="tabpanel">
  <h2 class="section">决策台账 <span class="n">${decisions.length} 条</span></h2>
  <div class="filters" id="dfilter" role="group" aria-label="决策筛选">
    <button type="button" data-filter="all" class="is-active" aria-pressed="true">全部</button>
    <button type="button" data-filter="user" aria-pressed="false">我拍的板</button>
    <button type="button" data-filter="agent" aria-pressed="false">agent 自主</button>
  </div>
  <div class="grid2">${decisionCards}</div>
  ${decisionFold}

  <h2 class="section">交付物 <span class="n">${artifactEntries.length} 项</span></h2>
  <table class="artifact-table"><thead><tr><th scope="col">产物</th><th scope="col">路径</th><th scope="col">状态</th></tr></thead><tbody>${artifactRowHtml}</tbody></table>

  <h2 class="section">暂停记录 <span class="n">${pauses.length} 条</span></h2>
  <div class="box"><ul>${pauseItems}</ul></div>
</section>

<section data-views="test" id="panel-test" role="tabpanel">
  <h2 class="section">测试记录 <span class="n">${tests.length} 条</span></h2>
  ${tests.length ? `<table><thead><tr><th scope="col">时间</th><th scope="col">条款</th><th scope="col">用例</th><th scope="col">通过</th><th scope="col">失败</th><th scope="col">跳过</th><th scope="col">报告</th></tr></thead><tbody>${testRows}</tbody></table>${testFold}` : '<p class="empty">还没有测试记录。</p>'}

  <h2 class="section">门禁留痕 <span class="n">${gates.length} 次</span></h2>
  ${gates.length ? `<table><thead><tr><th scope="col">检查</th><th scope="col">阶段</th><th scope="col">步</th><th scope="col">退出码</th><th scope="col">结果</th><th scope="col">时间</th><th scope="col">日志</th></tr></thead><tbody>${gateRows}</tbody></table>` : '<p class="empty">还没有跑过闸门。</p>'}
</section>

<section data-views="supervise" id="panel-supervise" role="tabpanel">
  <h2 class="section">监察巡视 <span class="n">${patrol.length} 轮</span></h2>
  ${patrol.length ? `<table><thead><tr><th scope="col">轮次</th><th scope="col">时间</th><th scope="col">成员</th><th scope="col">异常</th><th scope="col">最后活跃</th></tr></thead><tbody>${patrolRows}</tbody></table>` : '<p class="empty">还没有巡视记录。</p>'}

  <h2 class="section">审查结论 <span class="n">${reviews.length} 条</span></h2>
  ${reviews.length ? `<table><thead><tr><th scope="col">时间</th><th scope="col">角色</th><th scope="col">阶段</th><th scope="col">结论</th><th scope="col">报告</th></tr></thead><tbody>${reviewRows}</tbody></table>` : '<p class="empty">还没有审查结论。</p>'}

  <h2 class="section">待办与阻塞</h2>
  <div class="cols">
    <div class="box"><div class="hd">待办 ${backlog.length}</div><ul>${backlogItems}</ul></div>
    <div class="box"><div class="hd">阻塞 ${blocks.length}</div><ul>${blockItems}</ul></div>
  </div>

  ${backlogClosed.length || blocksClosed.length
    ? `<h2 class="section">已完成 <span class="n">${backlogClosed.length + blocksClosed.length} 条</span></h2>
  <div class="box"><ul>${backlogClosedItems}${blockClosedItems}</ul></div>`
    : ''}
</section>

<div class="notice"><b>说明</b>：本页内容由 <code>ledger.jsonl + spec</code> 重算得出，手改会被覆盖。
状态标签只表示「动作发生过」，不表示「动作合法」——合法性看门禁退出码；不一致时顶部出现红色 Alert。</div>

<footer>
  <span>数据来源 <code>docs/board/ledger.jsonl</code> · 生成 <code>board/gen-board.mjs</code> · 事件 ${esc(stats.events ?? 0)} 条${degraded ? ` · <b>退化模式</b>：更早 ${droppedCount} 条未嵌入，全量见 <code>docs/board/board.json</code>` : ''}</span>
  <span>主题 Ant Design · 生成物，勿手改</span>
</footer>
</div>

<script>
const BOARD = ${embedded};
window.__boardExport = () => JSON.parse(JSON.stringify(BOARD));

const tabs = document.getElementById('tabs');
const views = document.querySelectorAll('[data-views]');
function show(name) {
  views.forEach((s) => s.classList.toggle('is-shown', s.dataset.views === name));
  tabs.querySelectorAll('button').forEach((b) => {
    b.classList.toggle('is-active', b.dataset.view === name);
    b.setAttribute('aria-selected', String(b.dataset.view === name));
  });
}
tabs.addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) show(b.dataset.view); });
show('overview');

const df = document.getElementById('dfilter');
df?.addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  df.querySelectorAll('button').forEach((x) => {
    x.classList.toggle('is-active', x === b);
    x.setAttribute('aria-pressed', String(x === b));
  });
  const f = b.dataset.filter;
  document.querySelectorAll('.grid2 .card').forEach((d) => {
    const folded = d.dataset.folded === '1';
    d.hidden = folded || (f !== 'all' && d.dataset.by !== f);
  });
});

// C5（v6.3.0）：决策 / 测试 / 时间线默认各显示最近 5 条，点一下展开全部
function bindFold(id, selector) {
  const btn = document.getElementById(id);
  if (!btn) return;
  let expanded = false;
  btn.addEventListener('click', () => {
    expanded = !expanded;
    document.querySelectorAll(selector).forEach((el) => {
      el.hidden = !expanded;
      if (el.dataset.folded) el.dataset.folded = expanded ? '0' : '1';
    });
    btn.setAttribute('aria-expanded', String(expanded));
    btn.textContent = expanded ? '收起' : btn.dataset.label;
  });
}
bindFold('df-old', '.grid2 .card[data-folded]');
bindFold('tf-old', '.test-row[data-folded]');
bindFold('tl-toggle', '.tl-early');

// C3（#24）：工作区切换器——点一下把概览的状态条 / 进度卡 / 环进度 / 产出物换成该工作区的数据。
// 数据全部来自页面内嵌的 BOARD.__wsOverview，不发请求、不刷新页面。
// 注意：这段在生成期位于模板字符串里，所以正文一律用字符串拼接，不写模板占位符。
const WS_OVERVIEW = BOARD.__wsOverview || [];
const wsPicker = document.getElementById('ws-picker');
if (wsPicker) {
  const NOW_CLASS = 'step' + '-now'
  const NOW_TEXT = '当' + '前'
  const escHtml = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const setText = (id, text) => { const el = document.getElementById(id); if (el) el.textContent = text; };
  const setHtml = (id, html) => { const el = document.getElementById(id); if (el) el.innerHTML = html; };
  const wsTag = (state) => {
    const kind = state === 'PASS' ? 'green' : state === 'FAIL' ? 'red' : state === 'SKIP' ? 'default' : 'gold';
    return '<span class="tag tag-' + kind + '">' + escHtml(state) + '</span>';
  };
  const dash = (v) => (String(v ?? '').trim() ? v : '—');
  const renderWs = (name) => {
    const w = WS_OVERVIEW.find((x) => x.name === name);
    if (!w) return;
    const statusHtml = w.delivered
      ? '<span class="ov-step">交付完成</span>'
      : '<span class="ov-step">Step ' + escHtml(dash(w.step)) + ' ' + escHtml(w.stepName) + '</span>'
        + '<span class="ov-sep" aria-hidden="true">｜</span>'
        + '<span>门禁 <code>' + escHtml(w.gate || '—') + '</code> ' + wsTag(w.gateState) + '</span>'
        + '<span class="ov-sep" aria-hidden="true">｜</span>'
        + '<span>下一步 ' + escHtml(w.next || '—') + '</span>';
    setHtml('ov-status', statusHtml);
    setHtml('ov-big', w.done + '<small>/ ' + w.total + ' 步</small>');
    setHtml('ov-segbar', w.segbar);
    setText('ov-done', w.done + ' / ' + w.total + ' 步（' + w.pct + '%）');
    setText('ov-curstep', w.delivered ? '—' : dash(w.step) + ' 步 · ' + w.stepName);
    setText('ov-events', w.events + ' 条');
    setText('ov-decisions', w.decisions + ' 条');
    setText('ov-gates', w.gates + ' 次');
    setText('ov-ringcount', w.rings.length + ' 步');
    setHtml('artlist', w.artifacts.map((a) => {
      const body = a.exists && a.href
        ? '<a class="art-path" href="' + escHtml(a.href) + '" target="_blank" rel="noopener" title="' + escHtml(a.rel) + '">' + escHtml(a.rel) + '</a>'
        : '<span class="art-path is-missing">还没有</span>';
      return '<li class="art"><span class="art-label">' + escHtml(a.label) + '</span>' + body + '</li>';
    }).join(''));
    setHtml('ov-steps', w.rings.map((r) => {
      const isCur = !w.delivered && Number(r.id) === Number(w.step);
      const icon = r.icon ? r.icon : escHtml(r.id);
      const nowBadge = '<span class="' + NOW_CLASS + '">' + NOW_TEXT + '</span>';
      const gate = r.gate ? ' · <code title="' + escHtml(r.gate) + '">' + escHtml(r.gate) + '</code>' : '';
      const elapsed = r.elapsed ? ' · ' + escHtml(r.elapsed) : '';
      return '<li class="step" data-kind="' + escHtml(r.kind) + (isCur ? ' is-current' : '') + '">'
        + '<span class="step-dot" aria-hidden="true">' + icon + '</span>'
        + '<div class="step-body">'
        + '<div class="step-title">' + escHtml(r.name) + (isCur ? nowBadge : '') + '</div>'
        + '<div class="step-desc">' + escHtml(r.text) + gate + elapsed + '</div>'
        + '</div></li>';
    }).join(''));
  };
  wsPicker.addEventListener('click', (e) => {
    const btn = e.target.closest('button');
    if (!btn) return;
    wsPicker.querySelectorAll('button').forEach((x) => {
      x.classList.toggle('is-active', x === btn);
      x.setAttribute('aria-selected', String(x === btn));
    });
    renderWs(btn.dataset.ws);
  });
}
</script>
</body>
</html>
`

// C2（v5.5.0）：预估可能失准——实际产物超阈值且未退化时，以 --degrade 强制重建第二遍（兜底）
if (!degraded && Buffer.byteLength(html) > SIZE_LIMIT_KB * 1024 && recentTotal > EMBED_LIMIT) {
  const pass2 = spawnSync(process.execPath,
    [fileURLToPath(import.meta.url), jsonPath, ...(outDir ? ['--out', outDir] : []), '--degrade'],
    { stdio: 'inherit' })
  process.exit(pass2.status ?? 1)
}
if (degraded && Buffer.byteLength(html) > SIZE_LIMIT_KB * 1024 * 1.05) {
  console.error(`FAIL：退化后产物仍 ${(Buffer.byteLength(html) / 1024).toFixed(0)}KB，超出 ${SIZE_LIMIT_KB}KB×105%（数据构成极端，见 README 阈值说明）`)
  process.exit(1)
}

mkdirSync(out, { recursive: true })
writeFileSync(join(out, 'BOARD.html'), html, 'utf8')
writeFileSync(join(out, 'BOARD.md'), mdText, 'utf8')
console.log(`wrote ${join(out, 'BOARD.html')}`)
console.log(`wrote ${join(out, 'BOARD.md')}`)
