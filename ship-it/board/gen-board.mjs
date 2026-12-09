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

import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync } from 'node:fs'
import { dirname, join, resolve, relative } from 'node:path'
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
const cur = b.current ?? {}
const rings = Array.isArray(b.rings) ? b.rings : []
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
const conflicts = Array.isArray(b.conflicts) ? b.conflicts : []
const allRecent = Array.isArray(b.recent) ? b.recent : []
let recent = allRecent
const stats = b.stats ?? {}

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
const doneCount = rings.filter((r) => r.state === 'done' || r.state === 'skip').length
const pct = rings.length ? Math.round((doneCount / rings.length) * 100) : 0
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
  for (const x of backlogClosed) md.push(`- [已完成] ${x.id} ${x.desc}`)
  for (const x of blocksClosed) md.push(`- [已解除] ${x.id} ${x.desc}`)
  md.push('')
}
const mdText = md.join('\n')

// ---------------- 片段 ----------------
const tag = (text, type) => `<span class="tag tag-${esc(type)}">${esc(text)}</span>`

// ---------------- v6.1.0 C8/C9：任务树 / 四段进度 / 定时摘要 / 交付物 ----------------
const repoRoot = process.cwd()
const ringWeight = 1
const isDone = (r) => r.state === 'done' || r.state === 'skip'
const segCounts = {
  done: rings.filter(isDone).length,
  active: rings.filter((r) => ['active', 'concerns', 'stale', 'fail'].includes(r.state)).length,
  pending: rings.filter((r) => !r.state || r.state === 'pending').length,
  blocked: 0,
}
const segPct = (n) => (rings.length ? Math.round((n / rings.length) * 100) : 0)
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

// 交付物发现（C9）：spec / 分析页 / preview / 测试报告 / 最近 gate 日志
let specText = ''
try {
  if (meta.spec) specText = readFileSync(resolve(repoRoot, String(meta.spec)), 'utf8')
} catch {
  specText = ''
}
const pickArtifact = (re) => {
  const m = specText.match(re)
  return m ? m[1] : ''
}
const analysisPath = pickArtifact(/(docs\/reviews\/[^\s`"')\]]+\.html)/)
const previewPath = pickArtifact(/(docs\/specs\/[^\s`"')\]]*preview[^\s`"')\]]*\.html)/)
let testReportPath = ''
try {
  const reports = readdirSync(resolve(repoRoot, 'docs/reviews')).filter((f) => /-test-report\.md$/.test(f)).sort()
  if (reports.length) testReportPath = `docs/reviews/${reports[reports.length - 1]}`
} catch {
  testReportPath = ''
}
const artifactEntries = [
  { label: '契约 spec', path: String(meta.spec || '') },
  { label: '方案分析', path: analysisPath },
  { label: '前端演示', path: previewPath },
  { label: '测试报告', path: testReportPath },
  ...gates.slice(-5).map((g) => ({ label: `门禁日志 ${g.name || ''}`, path: String(g.log || '') })),
]
const relHref = (p) => {
  let rel = relative(out, resolve(repoRoot, p)).replace(/\\/g, '/')
  if (!rel.startsWith('.')) rel = './' + rel
  return rel
}
const artifactRowHtml = artifactEntries
  .map((a) => {
    const exists = Boolean(a.path) && existsSync(resolve(repoRoot, a.path))
    const cell = exists ? `<a href="${esc(relHref(a.path))}">${esc(a.path)}</a>` : esc(a.path || '未声明')
    return `<tr><td>${esc(a.label)}</td><td class="mono path">${cell}</td><td>${exists ? tag('存在', 'green') : tag('缺失', 'gold')}</td></tr>`
  })
  .join('')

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

// Ant Steps：圆形序号 + 标题 + 描述
const steps = rings
  .map((r) => {
    const s = stepOf(r.state)
    const isCur = Number(r.id) === Number(cur.step)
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

const decisionCards = decisions.length
  ? decisions
      .map((d) => {
        const ev = (d.evidence ?? [])
          .map((p) => {
            const exists = existsSync(resolve(repoRoot, p))
            return exists ? `<a class="path" href="${esc(relHref(p))}"><code>${esc(p)}</code></a>` : `<code class="path">${esc(p)}</code>`
          })
          .join(' ')
        const opts = (d.options ?? []).length
          ? `<div class="opts">${(d.options ?? [])
              .map((o) => `<span class="opt${String(o).startsWith(String(d.chosen)) ? ' is-selected' : ''}">${esc(clip(o))}</span>`)
              .join('')}</div>`
          : ''
        return `<article class="card">
  <div class="card-head"><code class="card-id">${esc(d.id)}</code>${tag(KIND[d.decided_by] ?? '', d.decided_by === 'user' ? 'blue' : 'default')}</div>
  <p class="card-q">${esc(clip(d.question))}</p>
  ${opts}
  <div class="card-meta"><span>选 <b>${esc(clip(d.chosen))}</b></span>${d.step ? `<span>Step ${esc(d.step)}</span>` : ''}${d.at ? `<span>${esc(fmt(d.at))}</span>` : ''}${d.reversible === false ? tag('不可逆', 'red') : ''}</div>
  <p class="card-ev">讨论 ${d.note ? esc(clip(d.note)) : '—'} · 依据 ${ev || tag('缺依据', 'red')}</p>
</article>`
      })
      .join('')
  : '<p class="empty">还没有决策记录。</p>'

const gateRows = gates.length
  ? gates
      .map(
        (g) => {
          const logOk = Boolean(g.log) && existsSync(resolve(repoRoot, g.log))
          const logCell = logOk ? `<a href="${esc(relHref(g.log))}">${esc(g.log)}</a>` : esc(g.log ?? '—')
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
const TL_VISIBLE = 20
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
// recent 已是时间正序（追加序）；更早的部分默认折叠，展开后全部可见
const tlOlder = recent.slice(0, Math.max(0, recent.length - TL_VISIBLE))
const tlNewest = recent.slice(Math.max(0, recent.length - TL_VISIBLE))
const olderItems = tlOlder.map((e) => renderEvent(e).replace('<li ', '<li hidden class="tl-early" ')).join('')
const toggleRow = tlOlder.length
  ? `<li class="tl-toggle-row" data-toggle-row="1"><button type="button" id="tl-toggle" aria-expanded="false">展开更早的 ${tlOlder.length} 条</button></li>`
  : ''
const timeline = recent.length
  ? olderItems + toggleRow + tlNewest.map(renderEvent).join('')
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

const testRows = tests.length
  ? tests
      .map(
        (t) => `<tr><td class="mono muted">${esc(fmt(t.at))}</td><td class="mono">${esc((t.clauses ?? []).join(' '))}</td>
  <td class="num">${esc(t.cases ?? '—')}</td><td class="num">${esc(t.pass ?? '—')}</td>
  <td class="num is-error">${esc(t.fail ?? '—')}</td><td class="num">${esc(t.skip ?? '—')}</td>
  <td class="mono muted path">${esc(t.report ?? '—')}</td></tr>`,
      )
      .join('')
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

const embedded = degraded
  ? JSON.stringify({ schema: b.schema, meta, current: cur, rings, conflicts, stats, recent,
      degraded: { dropped: droppedCount, limit_kb: SIZE_LIMIT_KB, full: 'docs/board/board.json' } })
  : JSON.stringify({ ...b, meta, current: cur, rings, gates, decisions, patrol, pauses, reviews, tests, blocks, backlog, conflicts })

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
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="head-row">
    <div>
      <h1>ship-it 看板 <span class="light">· ${esc(meta.project ?? '未命名')}</span></h1>
      <div class="meta-line">
        ${meta.spec
          ? `<span>spec <b class="mono">${esc(meta.spec)}</b></span>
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
      <button type="button" onclick="window.print()">打印 / PDF</button>
      <button type="button" id="copy">复制 __boardExport()</button>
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
  <div class="overview">
    <div class="panel">
      <div class="k">现在在哪</div>
      <div class="big">Step ${esc(cur.step ?? '—')} <small>${esc(cur.name ?? '')}</small></div>
      <div class="now-line"><span class="muted">门禁</span><code>${esc(cur.gate || '—')}</code>
        ${tag(cur.gate_state ?? 'PENDING', tagType(cur.gate_state))}
        ${cur.elapsed ? `<span class="muted">已用 ${esc(cur.elapsed)}</span>` : ''}</div>
    </div>
    <div class="panel">
      <div class="k">进度</div>
      <div class="big">${doneCount}<small>/ ${rings.length} 步</small></div>
      ${segBar}
      <div class="stat stat-inset"><span class="muted">已完成</span><span>${doneCount} / ${rings.length} 步（${pct}%）</span></div>
      <div class="stat"><span class="muted">当前第</span><span>${esc(cur.step ?? '—')} 步 · ${esc(cur.name ?? '')}</span></div>
      <div class="stat"><span class="muted">下一步</span><span>${esc(cur.next ?? '—')}</span></div>
    </div>
    <div class="panel">
      <div class="k">记录量</div>
      <div class="stat"><span class="muted">事件</span><span>${esc(stats.events ?? 0)} 条</span></div>
      <div class="stat"><span class="muted">决策</span><span>${esc(stats.decisions ?? 0)} 条</span></div>
      <div class="stat"><span class="muted">门禁</span><span>${esc(stats.gates ?? 0)} 次</span></div>
    </div>
  </div>

  <h2 class="section">环进度 <span class="n">${rings.length} 步</span></h2>
  <ul class="steps">${steps}</ul>

  <h2 class="section">事件时间线 <span class="n">最近 ${recent.length} 条</span></h2>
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

  <h2 class="section">交付物 <span class="n">${artifactEntries.length} 项</span></h2>
  <table class="artifact-table"><thead><tr><th scope="col">产物</th><th scope="col">路径</th><th scope="col">状态</th></tr></thead><tbody>${artifactRowHtml}</tbody></table>

  <h2 class="section">暂停记录 <span class="n">${pauses.length} 条</span></h2>
  <div class="box"><ul>${pauseItems}</ul></div>
</section>

<section data-views="test" id="panel-test" role="tabpanel">
  <h2 class="section">测试记录 <span class="n">${tests.length} 条</span></h2>
  ${tests.length ? `<table><thead><tr><th scope="col">时间</th><th scope="col">条款</th><th scope="col">用例</th><th scope="col">通过</th><th scope="col">失败</th><th scope="col">跳过</th><th scope="col">报告</th></tr></thead><tbody>${testRows}</tbody></table>` : '<p class="empty">还没有测试记录。</p>'}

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
  document.querySelectorAll('.card').forEach((d) => { d.hidden = f !== 'all' && d.dataset.by !== f; });
});

const cp = document.getElementById('copy');
cp?.addEventListener('click', () => {
  const text = JSON.stringify(window.__boardExport(), null, 2);
  if (navigator.clipboard) navigator.clipboard.writeText(text);
  const t = cp.textContent; cp.textContent = '已复制';
  setTimeout(() => (cp.textContent = t), 1400);
});

// 时间线折叠：默认只展开最近 20 条，点一下展开更早的（C4）
const tlToggle = document.getElementById('tl-toggle');
if (tlToggle) {
  const moreText = tlToggle.textContent;
  let expanded = false;
  tlToggle.addEventListener('click', () => {
    expanded = !expanded;
    document.querySelectorAll('.tl-early').forEach((li) => { li.hidden = !expanded; });
    tlToggle.setAttribute('aria-expanded', String(expanded));
    tlToggle.textContent = expanded ? '收起更早的事件' : moreText;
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
