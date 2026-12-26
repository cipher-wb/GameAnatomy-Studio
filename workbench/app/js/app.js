import { renderM1Narrative } from './modules/m1_narrative.js';
import { renderM5Combat } from './modules/m5_combat.js';
import { renderM8ArtStudio } from './modules/m8_art_studio.js';
import { renderGenericModule } from './modules/generic_modules.js';

const MODULE_ORDER = ['m0', 'm1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm9'];

const PARADIGM_CN = {
  realtime_action: '即时动作',
  turn_based_at: '回合指令 / AT',
  hybrid_action_turn: '即时+回合混合',
  strategy_tactics: '策略战棋',
};

const VISUAL_CN = {
  '2d_sprite': '2D 精灵',
  '2.5d_hybrid': '2.5D 混合',
  '3d_stylized': '3D 风格化',
  '3d_pbr_aaa': '3D 次世代 PBR',
};

const STATUS_CN = {
  complete: '已完备',
  skeleton: '一期骨架',
  planned: '二期待补',
};

export const AppState = {
  games: [],
  gameId: null,
  manifest: null,
  activeModule: 'm1',
  vaultEnabled: false,
  vaultCache: null,
  moduleCache: new Map(),
  cleanupFn: null,
};

export function assetUrl(relPath) {
  if (!relPath) return '';
  if (relPath.startsWith('http://') || relPath.startsWith('https://') || relPath.startsWith('data:')) {
    return relPath;
  }
  const clean = relPath.replace(/^\/+/, '');
  return `/api/game/${encodeURIComponent(AppState.gameId)}/${clean.split('/').map(encodeURIComponent).join('/')}`;
}

export function vaultUrl(relPath) {
  const clean = relPath.replace(/^_ai_engineering_vault\/?/, '').replace(/^\/+/, '');
  return `/api/vault/${encodeURIComponent(AppState.gameId)}/${clean.split('/').map(encodeURIComponent).join('/')}`;
}

export function escapeHtml(str) {
  return String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

export function openLightbox(src, caption = '') {
  const lb = document.getElementById('lightbox');
  document.getElementById('lightbox-img').src = src;
  document.getElementById('lightbox-caption').textContent = caption;
  lb.classList.remove('hidden');
}

export async function fetchGameJson(relPath) {
  const key = `${AppState.gameId}:${relPath}`;
  if (AppState.moduleCache.has(key)) return AppState.moduleCache.get(key);
  const res = await fetch(assetUrl(relPath));
  if (!res.ok) throw new Error(`加载失败 (${res.status}): ${relPath}`);
  const data = await res.json();
  AppState.moduleCache.set(key, data);
  return data;
}

export async function navigateTo(moduleId, subContext = null) {
  AppState.activeModule = moduleId;
  renderSidebarNav();
  await renderActiveModule(subContext);
}

export async function openVaultDrawer(focusDocId = null) {
  AppState.vaultEnabled = true;
  updateVaultButton();
  const drawer = document.getElementById('vault-drawer');
  drawer.classList.remove('hidden');
  drawer.setAttribute('aria-hidden', 'false');
  const body = document.getElementById('vault-body');
  body.innerHTML = '<div class="loading-state">正在读取隐藏工程与复刻仓索引...</div>';

  try {
    if (!AppState.vaultCache) {
      const vFile = AppState.manifest?.vault_index_file || '_ai_engineering_vault/vault_index.json';
      const res = await fetch(vaultUrl(vFile));
      if (!res.ok) throw new Error('该游戏导出包未配置工程仓索引');
      AppState.vaultCache = await res.json();
    }
    const v = AppState.vaultCache;
    body.innerHTML = `
      <div class="card">
        <h3>工程取证摘要</h3>
        <p>${escapeHtml(v.target_summary || '')}</p>
        ${(v.rea_evidence_ids || []).length ? `<div class="muted" style="font-size:12px;">REA Evidence IDs: ${(v.rea_evidence_ids || []).map(x => `<code>${escapeHtml(x)}</code>`).join(' · ')}</div>` : ''}
      </div>
      <div class="card">
        <h3>面向 AI / 引擎移植的复刻蓝图（${(v.replication_blueprints || []).length}）</h3>
        ${(v.replication_blueprints || []).map(bp => `
          <div style="border-left:3px solid var(--purple);padding:8px 12px;margin-bottom:10px;background:var(--bg-soft);border-radius:6px;">
            <div style="font-weight:700;">${escapeHtml(bp.system)}
              <span class="badge badge-purple" style="margin-left:6px;">${escapeHtml((bp.target_engines || []).join(' / '))}</span>
            </div>
            <p style="margin:6px 0 4px;">${escapeHtml(bp.architecture_notes)}</p>
            ${bp.reference_path ? `<button class="btn-ghost btn-open-vdoc" data-path="${escapeHtml(bp.reference_path)}" data-title="${escapeHtml(bp.system)}">查看底层源码/报告文档</button>` : ''}
          </div>
        `).join('')}
      </div>
      <div class="card">
        <h3>底层归档文档清单（${(v.documents || []).length}）</h3>
        <div style="display:flex;flex-direction:column;gap:8px;">
          ${(v.documents || []).map(doc => `
            <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;padding:8px 10px;background:var(--bg-soft);border-radius:8px;">
              <div>
                <div style="font-weight:600;">${escapeHtml(doc.title)} <span class="badge">${escapeHtml(doc.category)}</span></div>
                <div class="muted" style="font-size:12px;">${escapeHtml(doc.summary || doc.path)}</div>
              </div>
              <button class="btn-open-vdoc" data-id="${escapeHtml(doc.id)}" data-path="${escapeHtml(doc.path)}" data-title="${escapeHtml(doc.title)}">预览</button>
            </div>
          `).join('')}
        </div>
      </div>
      <div id="vault-doc-viewer"></div>
    `;

    const loadDoc = async (docPath, docTitle) => {
      const viewer = document.getElementById('vault-doc-viewer');
      viewer.innerHTML = `<div class="card"><h3>${escapeHtml(docTitle)}</h3><div class="muted">读取中...</div></div>`;
      try {
        const r = await fetch(vaultUrl(docPath));
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        const txt = await r.text();
        const preview = txt.length > 36000 ? txt.slice(0, 36000) + '\n\n... [内容较长，已截断预览，完整文件见导出包 _ai_engineering_vault/]' : txt;
        viewer.innerHTML = `<div class="card"><h3>${escapeHtml(docTitle)} <span class="muted" style="font-size:12px;">(${escapeHtml(docPath)})</span></h3><pre class="vault-doc-pre">${escapeHtml(preview)}</pre></div>`;
        viewer.scrollIntoView({ behavior: 'smooth' });
      } catch (e) {
        viewer.innerHTML = `<div class="card"><h3>${escapeHtml(docTitle)}</h3><p class="muted">无法预览：${escapeHtml(e.message)}</p></div>`;
      }
    };

    body.querySelectorAll('.btn-open-vdoc').forEach(btn => {
      btn.addEventListener('click', () => loadDoc(btn.dataset.path, btn.dataset.title));
    });
    if (focusDocId) {
      const hit = (v.documents || []).find(d => d.id === focusDocId || d.path === focusDocId);
      if (hit) loadDoc(hit.path, hit.title);
    }
  } catch (err) {
    body.innerHTML = `<div class="card"><p class="muted">${escapeHtml(err.message)}</p></div>`;
  }
}

function closeVaultDrawer() {
  const drawer = document.getElementById('vault-drawer');
  drawer.classList.add('hidden');
  drawer.setAttribute('aria-hidden', 'true');
  AppState.vaultEnabled = false;
  updateVaultButton();
}

function updateVaultButton() {
  const btn = document.getElementById('btn-vault-toggle');
  btn.classList.toggle('active', AppState.vaultEnabled);
  btn.textContent = AppState.vaultEnabled ? '工程与 AI 复刻透视：已开启' : '工程与 AI 复刻透视：关闭';
}

function renderSidebarNav() {
  const nav = document.getElementById('module-nav');
  const mods = AppState.manifest?.modules || {};
  nav.innerHTML = MODULE_ORDER.map(mid => {
    const info = mods[mid] || { title: mid.toUpperCase(), status: 'planned' };
    const active = AppState.activeModule === mid ? 'active' : '';
    return `
      <button class="nav-item ${active}" data-mid="${mid}">
        <span>${escapeHtml(info.title)}</span>
        <span class="nav-dot ${escapeHtml(info.status)}" title="${STATUS_CN[info.status] || info.status}"></span>
      </button>
    `;
  }).join('');
  nav.querySelectorAll('.nav-item').forEach(btn => {
    btn.addEventListener('click', () => navigateTo(btn.dataset.mid));
  });
}

async function renderActiveModule(subContext = null) {
  if (typeof AppState.cleanupFn === 'function') {
    try { AppState.cleanupFn(); } catch {}
    AppState.cleanupFn = null;
  }

  const mid = AppState.activeModule;
  const info = AppState.manifest?.modules?.[mid];
  document.getElementById('active-module-title').textContent = info?.title || mid.toUpperCase();
  const statusChip = document.getElementById('active-module-status');
  statusChip.textContent = STATUS_CN[info?.status] || info?.status || '';

  const root = document.getElementById('module-root');
  if (!info || info.status === 'planned') {
    root.innerHTML = `<div class="card"><h2>${escapeHtml(info?.title || mid)}</h2><p class="muted">该模块当前标记为「二期待补」，模板与前端视图已就绪，灌入对应 JSON 数据后将自动渲染。</p></div>`;
    return;
  }

  root.innerHTML = '<div class="loading-state">正在渲染模块视图...</div>';
  try {
    const data = await fetchGameJson(info.data_file);
    const ctx = {
      gameId: AppState.gameId,
      manifest: AppState.manifest,
      assetUrl,
      escapeHtml,
      openLightbox,
      fetchGameJson,
      navigateTo,
      openVaultDrawer,
      subContext,
      setCleanup: (fn) => { AppState.cleanupFn = fn; },
    };
    if (mid === 'm1') {
      await renderM1Narrative(root, data, ctx);
    } else if (mid === 'm5') {
      await renderM5Combat(root, data, ctx);
    } else if (mid === 'm8') {
      await renderM8ArtStudio(root, data, ctx);
    } else {
      renderGenericModule(root, mid, data, ctx);
    }
  } catch (err) {
    root.innerHTML = `<div class="card"><h3>加载模块出错</h3><p class="muted">${escapeHtml(err.message)}</p></div>`;
  }
}

async function loadGame(gameId) {
  AppState.gameId = gameId;
  AppState.vaultCache = null;
  AppState.manifest = await fetchGameJson('game_manifest.json');
  const m = AppState.manifest;
  document.title = `${m.title} · GameAnatomy Studio`;

  const badges = document.getElementById('game-meta-badges');
  badges.innerHTML = [
    `<span class="badge badge-accent">${escapeHtml(m.genre || '')}</span>`,
    `<span class="badge badge-blue">${escapeHtml(PARADIGM_CN[m.combat_paradigm] || m.combat_paradigm)}</span>`,
    `<span class="badge">${escapeHtml(VISUAL_CN[m.visual_mode] || m.visual_mode || '')}</span>`,
  ].join('');

  // Default to M1 Narrative if available, else first complete module
  const firstReady = MODULE_ORDER.find(id => m.modules?.[id]?.status === 'complete') || 'm0';
  AppState.activeModule = m.modules?.m1?.status === 'complete' ? 'm1' : firstReady;
  renderSidebarNav();
  await renderActiveModule();
}

async function boot() {
  document.getElementById('btn-theme').addEventListener('click', () => {
    document.body.classList.toggle('theme-light');
  });
  document.getElementById('btn-vault-toggle').addEventListener('click', () => {
    if (AppState.vaultEnabled) closeVaultDrawer();
    else openVaultDrawer();
  });
  document.getElementById('btn-vault-close').addEventListener('click', closeVaultDrawer);
  document.getElementById('vault-backdrop').addEventListener('click', closeVaultDrawer);
  document.getElementById('lightbox-close').addEventListener('click', () => {
    document.getElementById('lightbox').classList.add('hidden');
  });

  const res = await fetch('/api/games');
  const payload = await res.json();
  AppState.games = payload.games || [];

  const sel = document.getElementById('game-select');
  if (!AppState.games.length) {
    document.getElementById('module-root').innerHTML = `
      <div class="card">
        <h2>尚未挂载游戏导出包</h2>
        <p class="muted">请使用 <code>python workbench/server/serve.py --library &lt;exports_dir&gt;</code> 启动工作台。</p>
      </div>`;
    return;
  }
  sel.innerHTML = AppState.games.map(g => `<option value="${escapeHtml(g.game_id)}">${escapeHtml(g.title)}</option>`).join('');
  sel.value = payload.default_game || AppState.games[0].game_id;
  sel.addEventListener('change', () => loadGame(sel.value));

  await loadGame(sel.value);
}

boot().catch(err => {
  document.getElementById('module-root').innerHTML = `<div class="card"><h3>启动失败</h3><p>${escapeHtml(err.message)}</p></div>`;
});
