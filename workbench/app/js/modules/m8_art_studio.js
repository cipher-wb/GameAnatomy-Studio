/**
 * M8 · Unified Art Direction & Interactive 2D/3D Character, Animation, Scene & Asset Workbench
 * - Tab 1 (Unified Studio): Protagonist pinned at #1! Seamless auto-switching between 2D Sprite Sequence Player
 *   (with separated Action selector + Compass Direction buttons + Play/Pause/Frame-Step/Speed/Filmstrip)
 *   and Three.js 3D Model & Skeletal Animation Player (Bosses, Characters, Full 3D Towns/Arenas/Props).
 * - Tab 2: Categorized Visual Asset Galleries (Portraits & Expressions, Icons, UI, CGs/Scenes, VFX)
 * - Tab 3: Art Style, Color Palettes, VFX Techniques & Designer-Readable Tech Stack
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/controls/OrbitControls';
import { GLTFLoader } from 'three/loaders/GLTFLoader';

const CAT_GROUPS = [
  ['all', '全部资产'],
  ['protagonist', '主角'],
  ['weapon_moveset', '兵器模组'],
  ['boss', '全部 Boss'],
  ['enemy', '精英与敌兵'],
  ['npc', '主要 NPC'],
  ['terrain', '3D 场景与建筑'],
  ['vfx', '特效 / 道具'],
];

const CAT_BADGE = {
  protagonist: ['主角', 'badge-accent'],
  weapon_moveset: ['兵器模组', 'badge-blue'],
  npc: ['NPC', 'badge-green'],
  boss: ['Boss', 'badge-rose'],
  character: ['3D角色', 'badge-accent'],
  terrain: ['整图3D场景', 'badge-blue'],
  architecture: ['3D建筑', 'badge-blue'],
  prop: ['3D机关/道具', 'badge-purple'],
  vfx: ['3D特效', 'badge-purple'],
  enemy: ['怪物', 'badge-rose'],
};

export async function renderM8ArtStudio(root, data, ctx) {
  const { escapeHtml, assetUrl, openLightbox, openVaultDrawer, subContext } = ctx;
  const chars2d = (data.characters_2d || []).map(x => ({ ...x, _kind: '2d' }));
  const chars3d = (data.characters_3d || []).map(x => ({ ...x, _kind: '3d' }));
  const galleries = data.galleries || {};

  // Unified roster: Protagonist ALWAYS pinned at top, then Weapon Movesets, then NPCs, then ALL Bosses (2D+3D), then 3D Scenes/Buildings/Props/VFX
  const ORDER_WEIGHT = { protagonist: 0, character: 1, weapon_moveset: 2, npc: 3, boss: 4, enemy: 5, terrain: 6, architecture: 7, prop: 8, vfx: 9 };
  const unifiedRoster = [...chars2d, ...chars3d].sort((a, b) => {
    const wa = ORDER_WEIGHT[a.category] ?? 9;
    const wb = ORDER_WEIGHT[b.category] ?? 9;
    if (wa !== wb) return wa - wb;
    return 0;
  });

  let activeTab = subContext?.tab === 'gallery' ? 'gallery' : (subContext?.tab === 'direction' ? 'direction' : 'studio');
  let catFilter = 'all';
  let rosterQuery = '';
  let selectedId = subContext?.id || unifiedRoster[0]?.id || null;
  let initialAnimHint = subContext?.animName || null;
  let gallerySub = 'portraits';
  let localCleanup = null;

  function clearLocal() {
    if (typeof localCleanup === 'function') {
      try { localCleanup(); } catch {}
      localCleanup = null;
    }
  }
  ctx.setCleanup(clearLocal);

  const genericVfxUrl = `./vfx_studio.html?game=${encodeURIComponent(ctx.gameId || '')}`;
  root.innerHTML = `
    <div class="section-tabs" id="m8-tabs" style="display:flex;flex-wrap:wrap;align-items:center;gap:6px;">
      <button class="tab-btn ${activeTab === 'studio' ? 'active' : ''}" data-tab="studio">全角色与动作工作台（2D/3D 统一 · ${unifiedRoster.length} 组）</button>
      <button class="tab-btn ${activeTab === 'gallery' ? 'active' : ''}" data-tab="gallery">全美术资产画廊（立绘差分/道具/UI/插画/特效）</button>
      <button class="tab-btn ${activeTab === 'direction' ? 'active' : ''}" data-tab="direction">画风色板、特效技法与技术架构</button>
      <a id="m8-vfx-studio-link" href="${escapeHtml(genericVfxUrl)}" target="_blank" rel="noopener" class="tab-btn" style="display:none;margin-left:auto;background:var(--accent);color:#111;font-weight:800;text-decoration:none;border-color:var(--accent);">打开 3D 实时特效与刀光预制体预览台 ↗</a>
    </div>
    <div id="m8-stage"></div>
  `;

  // Auto-detect standard vfx_prefabs/vfx_studio_catalog.json (uses built-in universal /vfx_studio.html) or per-game custom vfx_studio.html
  fetch(assetUrl('vfx_prefabs/vfx_studio_catalog.json'), { method: 'HEAD' })
    .then(r => {
      const lk = root.querySelector('#m8-vfx-studio-link');
      if (r.ok && lk) {
        lk.href = genericVfxUrl;
        lk.style.display = 'inline-flex';
      } else {
        return fetch(assetUrl('vfx_studio.html'), { method: 'HEAD' }).then(r2 => {
          if (r2.ok && lk) {
            lk.href = assetUrl('vfx_studio.html');
            lk.style.display = 'inline-flex';
          }
        });
      }
    })
    .catch(() => {});

  const stage = root.querySelector('#m8-stage');
  root.querySelectorAll('#m8-tabs .tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      activeTab = btn.dataset.tab;
      root.querySelectorAll('#m8-tabs .tab-btn').forEach(b => b.classList.toggle('active', b === btn));
      renderTab();
    });
  });

  function renderTab() {
    clearLocal();
    if (activeTab === 'studio') renderUnifiedStudio();
    else if (activeTab === 'gallery') renderGallery();
    else renderArtDirection();
  }

  /* ===================== TAB 1: UNIFIED 2D + 3D CHARACTER, SCENE & ANIMATION STUDIO ===================== */
  function renderUnifiedStudio() {
    if (!unifiedRoster.length) {
      stage.innerHTML = '<div class="card"><p class="muted">当前导出包尚未提取 2D/3D 角色或场景资产。</p></div>';
      return;
    }
    const filtered = unifiedRoster.filter(item => {
      if (catFilter === 'protagonist' && !['protagonist', 'character'].includes(item.category)) return false;
      else if (catFilter === 'terrain' && !['terrain', 'architecture'].includes(item.category)) return false;
      else if (catFilter === 'vfx' && !['vfx', 'prop'].includes(item.category)) return false;
      else if (!['all', 'protagonist', 'terrain', 'vfx'].includes(catFilter) && item.category !== catFilter) return false;
      if (rosterQuery.trim()) {
        const q = rosterQuery.trim().toLowerCase();
        const pkTxt = (item.animation_packs || []).map(pk => `${pk.label || ''} ${pk.note || ''}`).join(' ');
        const blob = `${item.name} ${item.notes || ''} ${pkTxt} ${(item.animations || []).map(a => a.name).join(' ')}`.toLowerCase();
        if (!blob.includes(q)) return false;
      }
      return true;
    });
    if (!filtered.some(x => x.id === selectedId)) selectedId = filtered[0]?.id || null;
    const current = filtered.find(x => x.id === selectedId);

    stage.innerHTML = `
      <div class="studio-split" style="grid-template-columns: 295px minmax(0, 1fr);">
        <div class="card" style="padding:12px;">
          <input id="m8-search" class="input-text" style="width:100%;min-width:0;margin-bottom:8px;" placeholder="搜主角、Boss、动作名或 3D 场景..." value="${escapeHtml(rosterQuery)}" />
          <div style="display:flex;flex-wrap:wrap;gap:4px;margin-bottom:10px;">
            ${CAT_GROUPS.filter(([k]) => {
              if (k === 'all') return true;
              if (k === 'protagonist') return unifiedRoster.some(x => ['protagonist', 'character'].includes(x.category));
              if (k === 'terrain') return unifiedRoster.some(x => ['terrain', 'architecture'].includes(x.category));
              if (k === 'vfx') return unifiedRoster.some(x => ['vfx', 'prop'].includes(x.category));
              return unifiedRoster.some(x => x.category === k);
            }).map(([k, lbl]) => {
              let n = 0;
              if (k === 'all') n = unifiedRoster.length;
              else if (k === 'protagonist') n = unifiedRoster.filter(x => ['protagonist', 'character'].includes(x.category)).length;
              else if (k === 'terrain') n = unifiedRoster.filter(x => ['terrain', 'architecture'].includes(x.category)).length;
              else if (k === 'vfx') n = unifiedRoster.filter(x => ['vfx', 'prop'].includes(x.category)).length;
              else n = unifiedRoster.filter(x => x.category === k).length;
              return `<button class="u-cat-btn ${catFilter === k ? 'btn-primary' : ''}" data-cat="${k}" style="padding:4px 8px;font-size:11px;">${lbl} (${n})</button>`;
            }).join('')}
          </div>
          <div id="unified-list" class="roster-list" style="max-height:70vh;">
            ${filtered.map(item => {
              const [cbLbl, cbCls] = CAT_BADGE[item.category] || [item.category, ''];
              const packAnimSum = (item.animation_packs || []).reduce((s, pk) => s + (pk.count || 0), 0);
              const uniqueAnimCount = item.total_animation_count || (item._kind === '2d'
                ? new Set((item.animations || []).map(a => a.name)).size
                : ((item.animations || []).length + packAnimSum));
              const packTag = (item.animation_packs || []).length ? ` · ${item.animation_packs.length + ((item.animations || []).length ? 1 : 0)}套动作包` : '';
              return `
                <button class="roster-btn ${item.id === selectedId ? 'active' : ''}" data-id="${escapeHtml(item.id)}">
                  ${item.thumbnail_url
                    ? `<img class="char-avatar-sm" style="image-rendering:pixelated;object-fit:contain;" src="${escapeHtml(assetUrl(item.thumbnail_url))}" alt="" />`
                    : `<div class="char-avatar-sm" style="display:grid;place-items:center;font-weight:800;font-size:12px;color:${item._kind === '3d' ? 'var(--blue)' : 'var(--accent)'};">${item._kind.toUpperCase()}</div>`}
                  <div style="min-width:0;flex:1;">
                    <div style="font-weight:700;font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(item.name)}</div>
                    <div style="display:flex;gap:4px;align-items:center;margin-top:2px;">
                      <span class="badge ${cbCls}" style="padding:1px 6px;font-size:10px;">${cbLbl}</span>
                      <span class="muted" style="font-size:10.5px;">${item._kind === '3d' ? '3D模型' : '2D序列帧'} · ${uniqueAnimCount} 动作${packTag}</span>
                    </div>
                  </div>
                </button>`;
            }).join('')}
          </div>
        </div>

        <div id="unified-viewport-host"></div>
      </div>
    `;

    stage.querySelector('#m8-search').addEventListener('input', e => { rosterQuery = e.target.value; renderUnifiedStudio(); });
    stage.querySelectorAll('.u-cat-btn').forEach(b => b.addEventListener('click', () => { catFilter = b.dataset.cat; renderUnifiedStudio(); }));
    stage.querySelectorAll('#unified-list .roster-btn').forEach(b => {
      b.addEventListener('click', () => {
        selectedId = b.dataset.id;
        initialAnimHint = null;
        renderUnifiedStudio();
      });
    });

    const host = stage.querySelector('#unified-viewport-host');
    if (!current) {
      host.innerHTML = '<div class="card"><p class="muted">无匹配资产。</p></div>';
      return;
    }
    if (current._kind === '2d') mount2DPlayer(host, current);
    else mount3DPlayer(host, current);
  }

  /* ===================== 2D SPRITE SEQUENCE PLAYER (SEPARATED ACTION + DIRECTION COMPASS) ===================== */
  function mount2DPlayer(host, item) {
    // Group tracks cleanly by Action Name -> Map<direction, track>
    const actionGroups = [];
    const byName = new Map();
    for (const tr of item.animations || []) {
      if (!byName.has(tr.name)) {
        const grp = { name: tr.name, dirs: [] };
        byName.set(tr.name, grp);
        actionGroups.push(grp);
      }
      byName.get(tr.name).dirs.push(tr);
    }

    let actionIdx = 0;
    if (initialAnimHint) {
      const found = actionGroups.findIndex(g => g.name.includes(initialAnimHint));
      if (found >= 0) actionIdx = found;
      initialAnimHint = null;
    }
    let dirIdx = 0;
    let frameIdx = 0;
    let playing = true;
    let speed = 1.0;
    let zoom = item.frame_width <= 96 ? 3 : 2;
    let backdrop = 'checker';
    const imgCache = new Map();
    let rafId = 0;
    let lastTick = performance.now();
    let accMs = 0;

    host.innerHTML = `
      <div class="card" style="padding:16px;">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:start;gap:10px;margin-bottom:10px;">
          <div>
            <h2 style="margin:0 0 4px;">${escapeHtml(item.name)} <span class="badge badge-accent">2D 剥离序列帧</span></h2>
            <div class="muted" style="font-size:12px;">画布 ${item.frame_width}×${item.frame_height}px · 共 ${actionGroups.length} 套实测对齐动作 · ${escapeHtml(item.notes || '')}</div>
          </div>
          <div style="display:flex;gap:6px;align-items:center;">
            <label style="font-size:12px;">放大：</label>
            <select id="s2d-zoom" class="select-sm">
              <option value="1" ${zoom === 1 ? 'selected' : ''}>1×</option>
              <option value="2" ${zoom === 2 ? 'selected' : ''}>2×</option>
              <option value="3" ${zoom === 3 ? 'selected' : ''}>3×</option>
              <option value="4" ${zoom === 4 ? 'selected' : ''}>4×</option>
            </select>
            <select id="s2d-bg" class="select-sm">
              <option value="checker" selected>透明棋盘</option>
              <option value="dark">深色审图</option>
              <option value="light">浅色审图</option>
            </select>
          </div>
        </div>

        <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:10px;padding:9px 12px;background:var(--bg-soft);border-radius:9px;">
          <label style="font-size:12px;font-weight:700;color:var(--accent);">选择招式 / 动作：</label>
          <select id="s2d-action-sel" class="select-sm" style="flex:1;min-width:240px;font-weight:600;">
            ${actionGroups.map((g, i) => `<option value="${i}" ${i === actionIdx ? 'selected' : ''}>${escapeHtml(g.name)} (${g.dirs[0]?.frames?.length || 0}帧)</option>`).join('')}
          </select>
          <div id="s2d-dir-btns" style="display:flex;gap:4px;flex-wrap:wrap;align-items:center;"></div>
        </div>

        <div class="viewport-box" style="display:grid;place-items:center;height:390px;">
          <canvas id="s2d-canvas" width="700" height="370"></canvas>
          <div class="viewport-hud">
            <span class="badge badge-accent" id="s2d-frame-badge">帧 1 / 1</span>
            <span class="badge" id="s2d-tag-badge"></span>
          </div>
        </div>

        <div class="player-bar">
          <button id="s2d-play" class="btn-primary">暂停</button>
          <button id="s2d-prev">◀ 上一帧</button>
          <button id="s2d-next">下一帧 ▶</button>
          <input id="s2d-scrub" type="range" min="0" max="1" value="0" />
          <select id="s2d-speed" class="select-sm">
            <option value="0.25">0.25× 慢放查帧</option>
            <option value="0.5">0.5× 半速</option>
            <option value="1" selected>1.0× 原速</option>
            <option value="1.5">1.5×</option>
            <option value="2">2.0×</option>
          </select>
        </div>

        <div style="margin-top:10px;font-size:12px;color:var(--text-muted);">点击下方任意缩略帧可直接定格审查单帧姿态与轮廓：</div>
        <div id="s2d-filmstrip" style="display:flex;gap:6px;overflow-x:auto;padding:8px 2px 4px;"></div>
      </div>
    `;

    const canvas = host.querySelector('#s2d-canvas');
    const c2d = canvas.getContext('2d');
    const actionSel = host.querySelector('#s2d-action-sel');
    const dirBox = host.querySelector('#s2d-dir-btns');
    const playBtn = host.querySelector('#s2d-play');
    const scrub = host.querySelector('#s2d-scrub');
    const frameBadge = host.querySelector('#s2d-frame-badge');
    const tagBadge = host.querySelector('#s2d-tag-badge');
    const strip = host.querySelector('#s2d-filmstrip');

    function activeTrack() {
      const grp = actionGroups[actionIdx];
      return grp?.dirs?.[dirIdx] || grp?.dirs?.[0] || null;
    }

    function getImg(relUrl) {
      const full = assetUrl(relUrl);
      if (imgCache.has(full)) return imgCache.get(full);
      const im = new Image();
      im.src = full;
      imgCache.set(full, im);
      return im;
    }

    function refreshDirectionButtons() {
      const grp = actionGroups[actionIdx];
      const dirs = grp?.dirs || [];
      if (dirIdx >= dirs.length) dirIdx = 0;
      dirBox.innerHTML = `<span class="muted" style="font-size:11.5px;">朝向：</span>` + dirs.map((tr, i) => `
        <button class="d-btn ${i === dirIdx ? 'btn-primary' : ''}" data-di="${i}" style="padding:4px 8px;font-size:11.5px;">${escapeHtml(tr.direction || `方向${i}`)}</button>
      `).join('');
      dirBox.querySelectorAll('.d-btn').forEach(b => {
        b.addEventListener('click', () => {
          dirIdx = Number(b.dataset.di);
          refreshDirectionButtons();
          rebuildFilmstrip();
        });
      });
    }

    function rebuildFilmstrip() {
      const tr = activeTrack();
      const frames = tr?.frames || [];
      frameIdx = 0;
      accMs = 0;
      scrub.max = Math.max(0, frames.length - 1);
      scrub.value = 0;
      frames.forEach(f => getImg(f.url));
      strip.innerHTML = frames.map((f, i) => `
        <div class="strip-thumb" data-fi="${i}" style="flex-shrink:0;width:62px;text-align:center;cursor:pointer;padding:3px;border-radius:6px;border:2px solid ${i === 0 ? 'var(--accent)' : 'var(--border)'};background:var(--bg-soft);">
          <img src="${escapeHtml(assetUrl(f.url))}" style="width:52px;height:52px;object-fit:contain;image-rendering:pixelated;" />
          <div style="font-size:10px;color:var(--text-muted);">第${i + 1}帧</div>
        </div>
      `).join('');
      strip.querySelectorAll('.strip-thumb').forEach(el => {
        el.addEventListener('click', () => {
          playing = false;
          playBtn.textContent = '播放';
          frameIdx = Number(el.dataset.fi);
          draw2D();
        });
      });
      draw2D();
    }

    function draw2D() {
      const tr = activeTrack();
      const frames = tr?.frames || [];
      if (!frames.length) return;
      const fr = frames[frameIdx % frames.length];
      scrub.value = frameIdx;
      frameBadge.textContent = `帧 ${frameIdx + 1} / ${frames.length} · ${tr.fps || 12} fps`;
      tagBadge.textContent = `${tr.name} · ${tr.direction || ''}`;
      strip.querySelectorAll('.strip-thumb').forEach((el, i) => {
        el.style.borderColor = i === frameIdx ? 'var(--accent)' : 'var(--border)';
      });

      const cw = canvas.width, ch = canvas.height;
      c2d.imageSmoothingEnabled = false;
      if (backdrop === 'dark') { c2d.fillStyle = '#0d1118'; c2d.fillRect(0, 0, cw, ch); }
      else if (backdrop === 'light') { c2d.fillStyle = '#e2e8f0'; c2d.fillRect(0, 0, cw, ch); }
      else {
        for (let y = 0; y < ch; y += 16) {
          for (let x = 0; x < cw; x += 16) {
            c2d.fillStyle = ((x / 16 + y / 16) % 2 === 0) ? '#1f2735' : '#161c26';
            c2d.fillRect(x, y, 16, 16);
          }
        }
      }
      const im = getImg(fr.url);
      if (im.complete && im.naturalWidth > 0) {
        const dw = im.naturalWidth * zoom;
        const dh = im.naturalHeight * zoom;
        c2d.drawImage(im, (cw - dw) / 2, (ch - dh) / 2, dw, dh);
      }
    }

    function tick(now) {
      rafId = requestAnimationFrame(tick);
      const dt = now - lastTick;
      lastTick = now;
      const tr = activeTrack();
      const frames = tr?.frames || [];
      if (playing && frames.length > 1) {
        const fr = frames[frameIdx % frames.length];
        const ms = (fr.duration_ticks ? (fr.duration_ticks / 60) * 1000 : 1000 / (tr.fps || 12)) / speed;
        accMs += dt;
        if (accMs >= ms) { accMs = 0; frameIdx = (frameIdx + 1) % frames.length; }
      }
      draw2D();
    }

    actionSel.addEventListener('change', () => {
      actionIdx = Number(actionSel.value);
      refreshDirectionButtons();
      rebuildFilmstrip();
    });
    playBtn.addEventListener('click', () => { playing = !playing; playBtn.textContent = playing ? '暂停' : '播放'; });
    host.querySelector('#s2d-prev').addEventListener('click', () => {
      const len = activeTrack()?.frames?.length || 1;
      playing = false; playBtn.textContent = '播放';
      frameIdx = (frameIdx - 1 + len) % len;
      draw2D();
    });
    host.querySelector('#s2d-next').addEventListener('click', () => {
      const len = activeTrack()?.frames?.length || 1;
      playing = false; playBtn.textContent = '播放';
      frameIdx = (frameIdx + 1) % len;
      draw2D();
    });
    scrub.addEventListener('input', () => { playing = false; playBtn.textContent = '播放'; frameIdx = Number(scrub.value); draw2D(); });
    host.querySelector('#s2d-speed').addEventListener('change', e => { speed = Number(e.target.value) || 1; });
    host.querySelector('#s2d-zoom').addEventListener('change', e => { zoom = Number(e.target.value) || 2; draw2D(); });
    host.querySelector('#s2d-bg').addEventListener('change', e => { backdrop = e.target.value; draw2D(); });

    localCleanup = () => cancelAnimationFrame(rafId);
    refreshDirectionButtons();
    rebuildFilmstrip();
    rafId = requestAnimationFrame(tick);
  }

  /* ===================== 3D MODEL & SKELETAL ANIMATION PLAYER (THREE.JS) ===================== */
  function mount3DPlayer(host, item) {
    host.innerHTML = `
      <div class="card" style="padding:16px;">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:start;gap:10px;margin-bottom:10px;">
          <div>
            <h2 style="margin:0 0 4px;">${escapeHtml(item.name)} <span class="badge badge-blue">3D 实时交互视口</span></h2>
            <div class="muted" style="font-size:12px;">${escapeHtml(item.mesh_stats || '')}${item.notes ? ' · ' + escapeHtml(item.notes) : ''}</div>
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
            <select id="sel-3d-light" class="select-sm" title="切换影棚 IBL 环境光与主光氛围">
              <option value="studio" selected>影棚写实 (IBL+ACES)</option>
              <option value="portrait">柔光人脸检视</option>
              <option value="noir">暗黑冷调氛围</option>
            </select>
            <label class="muted" style="font-size:11px;display:inline-flex;align-items:center;gap:4px;" title="调整 ACES 电影色调曝光">
              曝光 <input id="rng-3d-exp" type="range" min="0.7" max="1.8" step="0.05" value="1.18" style="width:62px;" />
            </label>
            <button id="btn-3d-face" title="一键拉近镜头检视面部五官、发丝与材质">面部特写</button>
            <button id="btn-3d-wire">线框模式</button>
            <button id="btn-3d-spin">自动旋转</button>
            <button id="btn-3d-reset">重置镜头</button>
          </div>
        </div>

        <div class="viewport-box" id="three-viewport" style="height:470px;">
          <div class="viewport-hud">
            <span class="badge badge-blue" id="three-status">正在加载 3D 模型...</span>
            <span class="badge">左键旋转 · 右键平移 · 滚轮缩放</span>
          </div>
        </div>

        ${(item.animation_packs || []).length ? `
        <div id="three-pack-bar" style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:10px 0 6px;padding:8px 10px;background:var(--bg-soft);border-radius:8px;border:1px solid var(--border);">
          <span class="muted" style="font-size:11.5px;font-weight:700;">动作分类包：</span>
          ${(item.animations || []).length ? `<button class="pack-tab-btn btn-primary" data-pack-id="__base__" style="padding:3px 9px;font-size:11.5px;">基础核心 (${(item.animations || []).length})</button>` : ''}
          ${(item.animation_packs || []).map((pk, pi) => `
            <button class="pack-tab-btn ${!(item.animations || []).length && pi === 0 ? 'btn-primary' : ''}" data-pack-id="${escapeHtml(pk.id)}" title="${escapeHtml(pk.note || '')}" style="padding:3px 9px;font-size:11.5px;">
              ${escapeHtml(pk.label)}${pk.count ? ` (${pk.count})` : ''}
            </button>
          `).join('')}
        </div>` : ''}

        <div class="player-bar">
          <label style="font-size:12px;color:var(--text-muted);font-weight:700;">动作轨道：</label>
          <input id="three-clip-filter" type="text" class="input-text" style="width:195px;min-width:140px;padding:4px 8px;font-size:12px;display:none;" placeholder="跨包搜动作(待机/奔跑/跳跃/爬梯)..." />
          <select id="three-clip-sel" class="select-sm" style="min-width:240px;max-width:380px;"></select>
          <button id="three-play" class="btn-primary">暂停</button>
          <button id="three-prev">◀ 逐帧</button>
          <button id="three-next">逐帧 ▶</button>
          <input id="three-scrub" type="range" min="0" max="1000" value="0" />
          <select id="three-speed" class="select-sm">
            <option value="0.25">0.25×</option>
            <option value="0.5">0.5×</option>
            <option value="1" selected>1.0×</option>
            <option value="1.5">1.5×</option>
            <option value="2">2.0×</option>
          </select>
          <span id="three-time" class="muted" style="font-size:12px;min-width:95px;text-align:right;">0.00s / 0.00s</span>
        </div>
      </div>
    `;

    const vp = host.querySelector('#three-viewport');
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(vp.clientWidth || 720, vp.clientHeight || 470);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.18;
    vp.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, (vp.clientWidth || 720) / (vp.clientHeight || 470), 0.05, 1000);
    camera.position.set(0, 3, 8);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;

    // Pure offline Studio PMREM IBL Environment (zero external CDN/HDR dependency!)
    // Gives realistic PBR specular response on human skin, silk robes, steel blades, and armor across ALL 3D games.
    const pmremGen = new THREE.PMREMGenerator(renderer);
    pmremGen.compileEquirectangularShader();
    let envRT = null;

    function buildStudioEnvMap(preset) {
      const envScene = new THREE.Scene();
      const cfg = preset === 'portrait'
        ? { bg: 0x262933, top: 0xfff8f0, topI: 3.4, key: 0xfff2e4, keyI: 4.2, fill: 0xdbeafe, fillI: 2.6, rim: 0xc7e2ff, rimI: 2.2, floor: 0x2a2d36 }
        : preset === 'noir'
        ? { bg: 0x0f141e, top: 0x9db8d8, topI: 2.0, key: 0xe2ecff, keyI: 3.4, fill: 0x647da3, fillI: 1.5, rim: 0x7dd3fc, rimI: 3.8, floor: 0x101520 }
        : { bg: 0x1a202c, top: 0xfff5e8, topI: 2.8, key: 0xfff2e2, keyI: 4.5, fill: 0xcbd8ef, fillI: 2.2, rim: 0x8bd3ff, rimI: 3.2, floor: 0x1c2230 };

      envScene.background = new THREE.Color(cfg.bg);
      const panel = (color, intensity, w, h, pos, look) => {
        const m = new THREE.Mesh(
          new THREE.PlaneGeometry(w, h),
          new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(intensity), side: THREE.DoubleSide })
        );
        m.position.set(...pos);
        m.lookAt(...look);
        envScene.add(m);
      };
      // Overhead softbox, warm front-right key, cool front-left fill, crisp rear rim, soft ground bounce
      panel(cfg.top, cfg.topI, 12, 12, [0, 8, 0], [0, 0, 0]);
      panel(cfg.key, cfg.keyI, 8, 7, [7, 4.5, 7], [0, 1, 0]);
      panel(cfg.fill, cfg.fillI, 8, 6, [-7.5, 3.2, 6.5], [0, 1, 0]);
      panel(cfg.rim, cfg.rimI, 9, 5, [-3.5, 5.5, -8.5], [0, 1, 0]);
      panel(cfg.rim, cfg.rimI * 0.65, 7, 5, [5.5, 4.0, -7.5], [0, 1, 0]);
      panel(cfg.floor, 0.9, 18, 18, [0, -5, 0], [0, 0, 0]);

      if (envRT) { try { envRT.dispose(); } catch {} }
      envRT = pmremGen.fromScene(envScene, 0.04);
      scene.environment = envRT.texture;
      envScene.traverse(o => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) o.material.dispose();
      });
    }

    const hemiLight = new THREE.HemisphereLight(0xfff6eb, 0x2b3448, 0.95);
    scene.add(hemiLight);
    const keyLight = new THREE.DirectionalLight(0xfff5e8, 2.2);
    keyLight.position.set(5, 9, 8);
    scene.add(keyLight);
    const fillLight = new THREE.DirectionalLight(0xd4e2f4, 0.95);
    fillLight.position.set(-7, 4.5, 7);
    scene.add(fillLight);
    const rimLight = new THREE.DirectionalLight(0x8fd3ff, 1.35);
    rimLight.position.set(-5, 7, -9);
    scene.add(rimLight);
    scene.add(new THREE.GridHelper(24, 24, 0x3b4861, 0x232b3a));

    function applyLightPreset(preset) {
      buildStudioEnvMap(preset);
      if (preset === 'portrait') {
        hemiLight.intensity = 1.15;
        keyLight.color.setHex(0xfff7ee); keyLight.intensity = 2.05; keyLight.position.set(3.5, 5.5, 8.5);
        fillLight.color.setHex(0xe8eef8); fillLight.intensity = 1.35; fillLight.position.set(-5.5, 4.0, 7.5);
        rimLight.color.setHex(0xc8e4ff); rimLight.intensity = 0.95;
      } else if (preset === 'noir') {
        hemiLight.intensity = 0.55;
        keyLight.color.setHex(0xdce8ff); keyLight.intensity = 2.0; keyLight.position.set(6, 10, 6);
        fillLight.color.setHex(0x6b82a8); fillLight.intensity = 0.65; fillLight.position.set(-7, 4, 6);
        rimLight.color.setHex(0x67e8f9); rimLight.intensity = 2.1;
      } else {
        hemiLight.intensity = 0.95;
        keyLight.color.setHex(0xfff5e8); keyLight.intensity = 2.2; keyLight.position.set(5, 9, 8);
        fillLight.color.setHex(0xd4e2f4); fillLight.intensity = 0.95; fillLight.position.set(-7, 4.5, 7);
        rimLight.color.setHex(0x8fd3ff); rimLight.intensity = 1.35;
      }
    }
    applyLightPreset('studio');

    const loader = new GLTFLoader();
    let activeRoot = null, mixer = null, clips = [], activeAction = null;
    let baseClips = [], currentPackId = '__base__';
    const packCache = new Map();
    let playing = true, speed = 1.0, wireframe = false, autoSpin = false, rafId = 0;
    const clock = new THREE.Clock();

    const clipSel = host.querySelector('#three-clip-sel');
    const clipFilter = host.querySelector('#three-clip-filter');
    const playBtn = host.querySelector('#three-play');
    const scrub = host.querySelector('#three-scrub');
    const timeLbl = host.querySelector('#three-time');
    const statusLbl = host.querySelector('#three-status');
    const packBar = host.querySelector('#three-pack-bar');

    function fitCamera(obj, faceFocus = false) {
      const box = new THREE.Box3().setFromObject(obj);
      const size = box.getSize(new THREE.Vector3());
      const maxDim = Math.max(size.x, size.y, size.z, 0.5);
      if (!faceFocus) {
        obj.position.y -= box.min.y;
        box.setFromObject(obj);
      }
      const c2 = box.getCenter(new THREE.Vector3());
      if (faceFocus && size.y > 0.4) {
        // Focus neatly on head, crown hair & collar (~87.5% height) without clipping the top of hair
        const headY = box.min.y + size.y * 0.875;
        controls.target.set(c2.x, headY, c2.z);
        const fDist = Math.max(0.52, size.y * 0.43);
        camera.position.set(c2.x + fDist * 0.14, headY + fDist * 0.05, c2.z + fDist);
        camera.near = Math.max(0.01, fDist / 120);
        camera.far = Math.max(500, maxDim * 40);
        camera.updateProjectionMatrix();
        controls.update();
        return;
      }
      controls.target.copy(c2);
      const dist = maxDim * 1.55;
      camera.position.set(c2.x + dist * 0.36, c2.y + dist * 0.24, c2.z + dist);
      camera.near = Math.max(0.02, dist / 250);
      camera.far = Math.max(1000, dist * 40);
      camera.updateProjectionMatrix();
      controls.update();
    }

    function playClipIndex(idx) {
      if (!mixer || !clips[idx]) { activeAction = null; return; }
      mixer.stopAllAction();
      activeAction = mixer.clipAction(clips[idx]);
      activeAction.reset();
      activeAction.play();
      activeAction.paused = !playing;
    }

    let activeLabels = [];
    let pendingSearchQuery = '';
    function renderClipOptions(q = '', preferIdx = 0) {
      const ql = q.trim().toLowerCase();
      const opts = [];
      let matchedCount = 0;
      clips.forEach((cl, i) => {
        const lbl = activeLabels[i] || cl.name || `动作 ${i + 1}`;
        if (!ql || lbl.toLowerCase().includes(ql) || (cl.name || '').toLowerCase().includes(ql)) {
          opts.push(`<option value="${i}" ${matchedCount === 0 && ql ? 'selected' : (i === preferIdx && !ql ? 'selected' : '')}>${escapeHtml(lbl)} (${cl.duration.toFixed(2)}s)</option>`);
          matchedCount++;
        }
      });
      clipSel.innerHTML = opts.length ? opts.join('') : '<option value="">当前包无匹配（点上方高亮分类包切换）</option>';
      return matchedCount;
    }

    function updateCrossPackSearchBadges(q) {
      if (!packBar) return;
      const ql = q.trim().toLowerCase();
      let firstMatchedPackId = null;
      packBar.querySelectorAll('.pack-tab-btn').forEach(btn => {
        const pid = btn.dataset.packId;
        let baseTxt = btn.dataset.origLabel;
        if (!baseTxt) { baseTxt = btn.textContent.trim(); btn.dataset.origLabel = baseTxt; }
        if (!ql) {
          btn.textContent = baseTxt;
          btn.style.outline = '';
          return;
        }
        let hits = 0;
        if (pid === '__base__') {
          hits = baseClips.filter(cl => (cl.name || '').toLowerCase().includes(ql)).length;
        } else {
          const pk = (item.animation_packs || []).find(x => x.id === pid);
          if (pk && Array.isArray(pk.clip_names)) {
            hits = pk.clip_names.filter(n => n.toLowerCase().includes(ql)).length;
          } else if (pk && (pk.label || '').toLowerCase().includes(ql)) {
            hits = pk.count || 1;
          }
        }
        if (hits > 0) {
          btn.textContent = `${baseTxt} [命中${hits}]`;
          btn.style.outline = '1.5px solid var(--accent)';
          if (!firstMatchedPackId && pid !== currentPackId) firstMatchedPackId = pid;
        } else {
          btn.textContent = baseTxt;
          btn.style.outline = '';
        }
      });
      return firstMatchedPackId;
    }

    if (clipFilter) {
      clipFilter.addEventListener('input', () => {
        const q = clipFilter.value;
        const curHits = renderClipOptions(q, 0);
        const altPack = updateCrossPackSearchBadges(q);
        if (curHits > 0 && clipSel.value !== '') {
          playClipIndex(Number(clipSel.value));
        } else if (curHits === 0 && q.trim() && altPack) {
          pendingSearchQuery = q;
          activateAnimationPack(altPack);
        }
      });
    }

    function bindClipList(newClips, packLabel = '') {
      clips = newClips || [];
      const metaByClip = new Map();
      for (const a of (item.animations || [])) {
        if (a.clip_name) metaByClip.set(a.clip_name, a);
        if (a.name) metaByClip.set(a.name, a);
      }
      activeLabels = clips.map((cl, i) => {
        const meta = metaByClip.get(cl.name);
        return meta?.name || cl.name || `动作 ${i + 1}`;
      });
      if (clips.length) {
        if (!mixer && activeRoot) mixer = new THREE.AnimationMixer(activeRoot);
        let startIdx = 0;
        if (initialAnimHint) {
          const hint = initialAnimHint.toLowerCase();
          const hit = clips.findIndex((cl, i) =>
            activeLabels[i].toLowerCase().includes(hint) || (cl.name || '').toLowerCase().includes(hint)
          );
          if (hit >= 0) { startIdx = hit; initialAnimHint = null; }
        }
        const totalAll = item.total_animation_count || ((baseClips.length) + (item.animation_packs || []).reduce((s, pk) => s + (pk.count || 0), 0));
        if (clipFilter) {
          clipFilter.style.display = (clips.length > 5 || (item.animation_packs || []).length > 0) ? 'inline-block' : 'none';
          if (pendingSearchQuery) {
            clipFilter.value = pendingSearchQuery;
          }
        }
        const activeQ = pendingSearchQuery || '';
        pendingSearchQuery = '';
        renderClipOptions(activeQ, startIdx);
        updateCrossPackSearchBadges(activeQ);
        clipSel.disabled = false;
        playing = true;
        playBtn.textContent = '暂停';
        playClipIndex(clipSel.value !== '' ? Number(clipSel.value) : startIdx);
        statusLbl.textContent = packLabel
          ? `已加载 [${packLabel}] · ${clips.length} 条轨道（全角共 ${totalAll} 动作）`
          : `已加载 · ${clips.length} 条骨骼动作轨道${totalAll > clips.length ? `（全角共 ${totalAll} 动作，可切换下方分类包）` : ''}`;
      } else {
        clipSel.innerHTML = '<option>静态 3D 场景 / 构件（支持 360° 自由漫游）</option>';
        clipSel.disabled = true;
        timeLbl.textContent = '静态 3D 模型';
        statusLbl.textContent = '已加载 · 3D 静态场景/模型';
      }
    }

    function activateAnimationPack(packId) {
      if (!activeRoot) return;
      currentPackId = packId;
      if (packBar) {
        packBar.querySelectorAll('.pack-tab-btn').forEach(b => b.classList.toggle('btn-primary', b.dataset.packId === packId));
      }
      if (packId === '__base__') {
        bindClipList(baseClips, '基础核心');
        return;
      }
      const pk = (item.animation_packs || []).find(x => x.id === packId);
      if (!pk) return;
      if (packCache.has(packId)) {
        bindClipList(packCache.get(packId), pk.label);
        return;
      }
      statusLbl.textContent = `正在按需加载动作包「${pk.label}」...`;
      loader.load(
        assetUrl(pk.glb_url),
        agltf => {
          const pClips = agltf.animations || [];
          packCache.set(packId, pClips);
          if (currentPackId === packId) bindClipList(pClips, pk.label);
        },
        undefined,
        err => { statusLbl.textContent = `动作包加载失败：${err.message || err}`; }
      );
    }

    if (packBar) {
      packBar.querySelectorAll('.pack-tab-btn').forEach(btn => {
        btn.addEventListener('click', () => activateAnimationPack(btn.dataset.packId));
      });
    }

    const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy ? renderer.capabilities.getMaxAnisotropy() : 4);
    loader.load(
      assetUrl(item.glb_url),
      gltf => {
        activeRoot = gltf.scene;
        activeRoot.traverse(o => {
          if (o.isMesh && o.material) {
            const mats = Array.isArray(o.material) ? o.material : [o.material];
            for (const m of mats) {
              m.wireframe = wireframe;
              const mName = (m.name || '').toLowerCase();
              const isEye = mName.includes('eye') && !mName.includes('brow') && !mName.includes('lash');
              const isSkin = mName.includes('head') || mName.includes('skin') || mName.includes('face');
              const isHair = mName.includes('hair') || mName.includes('brow') || mName.includes('lash');
              if (!isEye) m.side = THREE.DoubleSide;
              if (m.envMapIntensity !== undefined) {
                m.envMapIntensity = isEye ? 1.35 : (isSkin ? 0.72 : (isHair ? 0.85 : 1.05));
              }
              for (const tk of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap']) {
                if (m[tk]) m[tk].anisotropy = maxAniso;
              }
              m.needsUpdate = true;
            }
          }
        });
        scene.add(activeRoot);
        fitCamera(activeRoot);
        baseClips = (gltf.animations || []).slice();
        const orderIdx = new Map((item.animations || []).map((a, idx) => [a.clip_name || a.name, idx]));
        baseClips.sort((a, b) => (orderIdx.get(a.name) ?? 9999) - (orderIdx.get(b.name) ?? 9999));
        if (baseClips.length) {
          bindClipList(baseClips, (item.animation_packs || []).length ? '基础核心' : '');
        } else if ((item.animation_packs || []).length) {
          activateAnimationPack(item.animation_packs[0].id);
        } else {
          bindClipList([], '');
        }
      },
      undefined,
      err => { statusLbl.textContent = `加载失败：${err.message || err}`; }
    );

    clipSel.addEventListener('change', () => playClipIndex(Number(clipSel.value)));
    playBtn.addEventListener('click', () => { playing = !playing; playBtn.textContent = playing ? '暂停' : '播放'; if (activeAction) activeAction.paused = !playing; });
    host.querySelector('#three-speed').addEventListener('change', e => { speed = Number(e.target.value) || 1; });
    host.querySelector('#three-prev').addEventListener('click', () => step3D(-1 / 30));
    host.querySelector('#three-next').addEventListener('click', () => step3D(1 / 30));
    scrub.addEventListener('input', () => {
      if (!activeAction || !mixer) return;
      const dur = activeAction.getClip().duration || 1;
      playing = false; playBtn.textContent = '播放';
      activeAction.paused = false; mixer.setTime((Number(scrub.value) / 1000) * dur); activeAction.paused = true;
    });
    function step3D(dt) {
      if (!activeAction || !mixer) return;
      const dur = activeAction.getClip().duration || 1;
      playing = false; playBtn.textContent = '播放';
      activeAction.paused = false; mixer.setTime((activeAction.time + dt + dur) % dur); activeAction.paused = true;
    }
    host.querySelector('#sel-3d-light').addEventListener('change', e => applyLightPreset(e.target.value));
    host.querySelector('#rng-3d-exp').addEventListener('input', e => { renderer.toneMappingExposure = Number(e.target.value) || 1.18; });
    host.querySelector('#btn-3d-face').addEventListener('click', () => { if (activeRoot) fitCamera(activeRoot, true); });
    host.querySelector('#btn-3d-wire').addEventListener('click', () => { wireframe = !wireframe; if (activeRoot) activeRoot.traverse(o => { if (o.isMesh && o.material) { (Array.isArray(o.material) ? o.material : [o.material]).forEach(m => m.wireframe = wireframe); } }); });
    host.querySelector('#btn-3d-spin').addEventListener('click', () => { autoSpin = !autoSpin; });
    host.querySelector('#btn-3d-reset').addEventListener('click', () => { if (activeRoot) fitCamera(activeRoot, false); });

    const onResize = () => {
      const w = vp.clientWidth || 720, h = vp.clientHeight || 470;
      camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h);
    };
    window.addEventListener('resize', onResize);

    function animate() {
      rafId = requestAnimationFrame(animate);
      const dt = clock.getDelta();
      if (mixer && playing) mixer.update(dt * speed);
      if (activeAction) {
        const dur = activeAction.getClip().duration || 0.001;
        const t = activeAction.time % dur;
        scrub.value = Math.round((t / dur) * 1000);
        timeLbl.textContent = `${t.toFixed(2)}s / ${dur.toFixed(2)}s`;
      }
      if (autoSpin && activeRoot) activeRoot.rotation.y += dt * 0.55;
      controls.update();
      renderer.render(scene, camera);
    }
    animate();

    localCleanup = () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('resize', onResize);
      controls.dispose();
      if (envRT) { try { envRT.dispose(); } catch {} }
      try { pmremGen.dispose(); } catch {}
      renderer.dispose();
    };
  }

  /* ===================== TAB 2: VISUAL ASSET GALLERIES ===================== */
  function renderGallery() {
    const subTabs = [
      ['portraits', '角色立绘与表情差分'],
      ['items_icons', '道具与装备图标'],
      ['ui_hud', 'UI 界面与 Boss 名牌'],
      ['architecture_terrain', '剧情插画与天空盒'],
      ['vfx', '特效粒子与刀光贴图'],
    ];
    let gQuery = '';
    const items = galleries[gallerySub] || [];

    stage.innerHTML = `
      <div class="card">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;align-items:center;margin-bottom:14px;">
          <div style="display:flex;flex-wrap:wrap;gap:6px;">
            ${subTabs.map(([k, lbl]) => `
              <button class="gsub-btn ${gallerySub === k ? 'btn-primary' : ''}" data-sub="${k}">${lbl} (${(galleries[k] || []).length})</button>
            `).join('')}
          </div>
          <input id="gal-search" class="input-text" style="max-width:260px;" placeholder="筛选资产名称..." value="${escapeHtml(gQuery)}" />
        </div>
        <div id="gal-grid" class="gallery-grid"></div>
      </div>
    `;
    function drawItems() {
      const grid = stage.querySelector('#gal-grid');
      const filtered = items.filter(it => !gQuery.trim() || `${it.name} ${it.tag || ''}`.toLowerCase().includes(gQuery.trim().toLowerCase()));
      grid.innerHTML = filtered.length ? filtered.map(it => `
        <div class="gallery-item" data-url="${escapeHtml(assetUrl(it.image_url))}" data-cap="${escapeHtml(it.name + (it.dimensions ? ' · ' + it.dimensions : ''))}">
          <img loading="lazy" src="${escapeHtml(assetUrl(it.image_url))}" alt="${escapeHtml(it.name)}" />
          <div class="cap" title="${escapeHtml(it.name)}">${escapeHtml(it.name)}</div>
          ${it.tag ? `<div class="muted" style="font-size:10.5px;">${escapeHtml(it.tag)}</div>` : ''}
        </div>
      `).join('') : '<div class="muted" style="grid-column:1/-1;padding:30px;text-align:center;">暂无匹配资产。</div>';
      grid.querySelectorAll('.gallery-item').forEach(card => card.addEventListener('click', () => openLightbox(card.dataset.url, card.dataset.cap)));
    }
    stage.querySelectorAll('.gsub-btn').forEach(b => b.addEventListener('click', () => { gallerySub = b.dataset.sub; renderGallery(); }));
    stage.querySelector('#gal-search').addEventListener('input', e => { gQuery = e.target.value; drawItems(); });
    drawItems();
  }

  /* ===================== TAB 3: ART DIRECTION & TECH STACK ===================== */
  function renderArtDirection() {
    const ad = data.art_direction || {};
    const ts = data.tech_stack_summary || {};
    stage.innerHTML = `
      <div class="card">
        <h2>画风美学定位与视觉支柱</h2>
        <p>${escapeHtml(ad.style_summary || '')}</p>
        <div class="grid-2">
          <div><h3>核心视觉支柱</h3><ul>${(ad.visual_pillars || []).map(p => `<li>${escapeHtml(p)}</li>`).join('')}</ul></div>
          <div><h3>动作与特效表现技法</h3><ul>${(ad.vfx_techniques || []).map(v => `<li>${escapeHtml(v)}</li>`).join('')}</ul></div>
        </div>
      </div>
      <div class="card">
        <h3>代表区域色彩剧本（Color Script）</h3>
        <div class="grid-3">
          ${(ad.color_palettes || []).map(cp => `
            <div style="background:var(--bg-soft);padding:12px;border-radius:10px;">
              <div style="font-weight:700;">${escapeHtml(cp.zone)}</div>
              <div class="muted" style="font-size:12px;">${escapeHtml(cp.mood)}</div>
              <div class="palette-row">${(cp.colors || []).map(hex => `<div class="swatch" style="background:${escapeHtml(hex)};">${escapeHtml(hex)}</div>`).join('')}</div>
            </div>
          `).join('')}
        </div>
      </div>
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
          <h3 style="margin:0;">技术栈与现代引擎复刻架构（策划可读版）</h3>
          ${ts.vault_ref ? `<button class="btn-vault" id="m8-open-vault">打开底层渲染工程仓</button>` : ''}
        </div>
        <div class="grid-2" style="margin-top:12px;">
          <div style="background:var(--bg-soft);padding:12px;border-radius:8px;"><strong>底层引擎：</strong>${escapeHtml(ts.engine_name || '')}<p style="margin:6px 0 0;">${escapeHtml(ts.rendering_pipeline || '')}</p></div>
          <div style="background:var(--bg-soft);padding:12px;border-radius:8px;"><strong>动作与特效管线：</strong><p style="margin:6px 0 0;">${escapeHtml(ts.animation_approach || '')}</p>${ts.vfx_pipeline ? `<p style="margin:6px 0 0;" class="muted">${escapeHtml(ts.vfx_pipeline)}</p>` : ''}</div>
        </div>
        <div style="margin-top:12px;padding:12px;background:var(--accent-soft);border-radius:8px;border-left:3px solid var(--accent);"><strong>独立游戏复刻建议：</strong>${escapeHtml(ts.replication_notes || '')}</div>
      </div>
    `;
    const vb = stage.querySelector('#m8-open-vault');
    if (vb) vb.addEventListener('click', () => openVaultDrawer(ts.vault_ref));
  }

  renderTab();
}
