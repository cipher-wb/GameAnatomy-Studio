/**
 * M5 · Cross-Genre Combat & Skill Encyclopedia
 * Supports Realtime Action (Ys / God of War), Turn-Based AT (Trails), and Hybrid paradigms.
 * Features playable skill frame timelines, drag-drop local gameplay clip slots,
 * deep-links to M8 3D/2D Animation Studio, and on-demand hidden engineering vault references.
 */

const CAT_CN = {
  playable_hero: '主角',
  hero_weapon_moveset: '兵器模组',
  party_member: '小队同伴',
  boss: 'Boss',
  elite_enemy: '精英怪',
  regular_enemy: '常规怪',
};

const PHASE_COLOR_CLASS = {
  startup: 'tl-startup',
  telegraph: 'tl-telegraph',
  active: 'tl-active',
  recovery: 'tl-recovery',
  invincible: 'tl-invincible',
  cancel: 'tl-cancel',
};

export async function renderM5Combat(root, data, ctx) {
  const { escapeHtml, assetUrl, navigateTo, openVaultDrawer, gameId } = ctx;
  const combatants = data.combatants || [];
  let filterCat = 'all';
  let query = '';
  let selectedId = combatants[0]?.id || null;
  let activeTimers = [];

  ctx.setCleanup(() => {
    activeTimers.forEach(t => cancelAnimationFrame(t));
    activeTimers = [];
  });

  function render() {
    activeTimers.forEach(t => cancelAnimationFrame(t));
    activeTimers = [];

    const filtered = combatants.filter(c => {
      if (filterCat !== 'all' && c.category !== filterCat) return false;
      if (query.trim()) {
        const q = query.trim().toLowerCase();
        const blob = `${c.name} ${c.subtitle || ''} ${c.role_design_intent || ''} ${(c.skills || []).map(s => s.name).join(' ')}`.toLowerCase();
        if (!blob.includes(q)) return false;
      }
      return true;
    });
    if (!filtered.some(c => c.id === selectedId)) selectedId = filtered[0]?.id || null;
    const current = filtered.find(c => c.id === selectedId);

    root.innerHTML = `
      <div class="card">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;align-items:center;margin-bottom:8px;">
          <h2 style="margin:0;">战斗设计哲学与全局铁律</h2>
          <span class="badge badge-blue">战斗范式：${escapeHtml(data.combat_paradigm)} · 共收录 ${combatants.length} 名战斗角色 / ${combatants.reduce((a, b) => a + (b.skills || []).length, 0)} 项技能</span>
        </div>
        <p style="margin:6px 0 12px;">${escapeHtml(data.combat_philosophy || '')}</p>
        ${(data.global_rules || []).length ? `
          <div class="grid-3">
            ${data.global_rules.map(r => `
              <div style="background:var(--bg-soft);padding:10px 12px;border-radius:8px;border-left:3px solid var(--accent);">
                <div style="font-weight:700;margin-bottom:4px;">${escapeHtml(r.rule)}</div>
                <div style="font-size:12.5px;">${escapeHtml(r.explanation)}</div>
                <div class="muted" style="font-size:11.5px;margin-top:4px;">设计目的：${escapeHtml(r.design_purpose)}</div>
              </div>
            `).join('')}
          </div>` : ''}
      </div>

      <div class="combat-layout">
        <div>
          <div class="card" style="padding:12px;">
            <input id="m5-search" class="input-text" style="width:100%;min-width:0;margin-bottom:8px;" placeholder="搜角色、Boss 或技能名..." value="${escapeHtml(query)}" />
            <div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:10px;">
              ${[
                ['all', `全部 (${combatants.length})`],
                ['playable_hero', '主角'],
                ...(combatants.some(x => x.category === 'hero_weapon_moveset') ? [['hero_weapon_moveset', `兵器模组 (${combatants.filter(x => x.category === 'hero_weapon_moveset').length})`]] : []),
                ['boss', `Boss (${combatants.filter(x => x.category === 'boss').length})`],
              ].map(([k, v]) => `
                <button class="m5-cat-btn ${filterCat === k ? 'btn-primary' : ''}" data-cat="${k}" style="padding:4px 9px;font-size:11.5px;">${v}</button>
              `).join('')}
            </div>
            <div class="roster-list">
              ${filtered.map(c => `
                <button class="roster-btn ${c.id === selectedId ? 'active' : ''}" data-id="${escapeHtml(c.id)}">
                  ${c.avatar_url
                    ? `<img class="char-avatar-sm" src="${escapeHtml(assetUrl(c.avatar_url))}" alt="" />`
                    : `<div class="char-avatar-sm" style="display:grid;place-items:center;font-weight:700;">${escapeHtml(c.name.slice(0, 1))}</div>`}
                  <div style="min-width:0;flex:1;">
                    <div style="font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(c.name)}</div>
                    <div class="muted" style="font-size:11px;">${escapeHtml(CAT_CN[c.category] || c.category)} · ${(c.skills || []).length} 技能</div>
                  </div>
                </button>
              `).join('')}
            </div>
          </div>
        </div>

        <div id="m5-detail">
          ${current ? renderCombatantDetail(current) : '<div class="card"><p class="muted">无匹配角色。</p></div>'}
        </div>
      </div>
    `;

    root.querySelector('#m5-search').addEventListener('input', e => { query = e.target.value; render(); });
    root.querySelectorAll('.m5-cat-btn').forEach(b => b.addEventListener('click', () => { filterCat = b.dataset.cat; render(); }));
    root.querySelectorAll('.roster-btn').forEach(b => b.addEventListener('click', () => { selectedId = b.dataset.id; render(); }));

    if (current) wireDetailInteractions(current);
  }

  function renderCombatantDetail(c) {
    return `
      <div class="card">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;align-items:start;">
          <div>
            <h2 style="margin:0 0 6px;">${escapeHtml(c.name)} ${c.subtitle ? `<span class="muted" style="font-size:13px;font-weight:500;">· ${escapeHtml(c.subtitle)}</span>` : ''}</h2>
            <div style="display:flex;flex-wrap:wrap;gap:6px;">
              <span class="badge badge-accent">${escapeHtml(CAT_CN[c.category] || c.category)}</span>
              ${c.chapter_or_location ? `<span class="badge">${escapeHtml(c.chapter_or_location)}</span>` : ''}
            </div>
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            ${c.linked_3d_id ? `<button class="btn-jump-3d" data-id="${escapeHtml(c.linked_3d_id)}">在 3D 动作工作台查看</button>` : ''}
            ${c.linked_2d_id ? `<button class="btn-jump-2d" data-id="${escapeHtml(c.linked_2d_id)}">在 2D 序列帧工作台查看</button>` : ''}
            ${c.vault_ref ? `<button class="btn-vault btn-open-vault" data-ref="${escapeHtml(c.vault_ref)}">查看底层代码与复刻架构</button>` : ''}
          </div>
        </div>

        <div class="grid-2" style="margin-top:14px;">
          <div style="background:var(--bg-soft);padding:12px;border-radius:8px;">
            <div style="font-weight:700;color:var(--accent);margin-bottom:4px;">角色/Boss 核心设计定位（为什么要这样设计）</div>
            <div>${escapeHtml(c.role_design_intent)}</div>
          </div>
          <div style="background:var(--bg-soft);padding:12px;border-radius:8px;">
            <div style="font-weight:700;color:var(--blue);margin-bottom:4px;">强度定位与属性克制</div>
            <div>${escapeHtml(c.stats_summary || '')}</div>
            ${c.weaknesses_and_resistances ? `<div class="muted" style="font-size:12.5px;margin-top:4px;">${escapeHtml(c.weaknesses_and_resistances)}</div>` : ''}
          </div>
        </div>

        ${c.ai_behavior_summary ? `<p style="margin:12px 0 6px;"><strong>AI 决策节奏与反制机制：</strong>${escapeHtml(c.ai_behavior_summary)}</p>` : ''}
        ${c.difficulty_scaling ? `<p style="margin:6px 0;"><strong>高难度质变设计：</strong>${escapeHtml(c.difficulty_scaling)}</p>` : ''}
        ${c.counterplay_summary ? `<p style="margin:6px 0;"><strong>玩家实战破招思路：</strong>${escapeHtml(c.counterplay_summary)}</p>` : ''}

        ${(c.phases || []).length ? `
          <div style="margin-top:12px;">
            <strong>阶段演化逻辑：</strong>
            <div class="grid-3" style="margin-top:8px;">
              ${c.phases.map(p => `
                <div style="background:var(--bg-soft);padding:10px;border-radius:8px;border-top:3px solid var(--rose);">
                  <div style="font-weight:700;">${escapeHtml(p.phase_name)}</div>
                  <div class="muted" style="font-size:11.5px;margin:2px 0 5px;">触发：${escapeHtml(p.trigger)}</div>
                  <div style="font-size:12.5px;">${escapeHtml(p.behavior_shift)}</div>
                </div>
              `).join('')}
            </div>
          </div>` : ''}
      </div>

      <div class="card">
        <h3>全技能逐招拆解（共 ${(c.skills || []).length} 项）</h3>
        ${(c.skills || []).map((sk, idx) => renderSkillCard(c, sk, idx)).join('')}
      </div>
    `;
  }

  function renderSkillCard(c, sk, idx) {
    const m = sk.metrics || {};
    const fps = m.fps || 60;
    const pills = [];
    if (m.startup_frames != null) pills.push(`前摇 ${(m.startup_frames / fps).toFixed(2)}s (${m.startup_frames}帧)`);
    if (m.active_frames != null) pills.push(`生效 ${(m.active_frames / fps).toFixed(2)}s (${m.active_frames}帧)`);
    if (m.recovery_frames != null) pills.push(`收招 ${(m.recovery_frames / fps).toFixed(2)}s (${m.recovery_frames}帧)`);
    if (m.total_frames != null) pills.push(`总长 ${(m.total_frames / fps).toFixed(2)}s (${m.total_frames}帧)`);
    if (m.range_or_shape) pills.push(`范围：${m.range_or_shape}`);
    if (m.damage_rating) pills.push(`威力：${m.damage_rating}`);
    if (m.resource_cost) pills.push(`消耗：${m.resource_cost}`);
    if (m.at_delay) pills.push(`AT硬直：${m.at_delay}`);
    if (m.cooldown) pills.push(`冷却：${m.cooldown}`);

    const segs = sk.timeline_segments || [];
    const maxF = segs.reduce((mx, s) => Math.max(mx, s.end_f || 0), m.total_frames || 60);

    return `
      <div class="skill-card" data-skill-idx="${idx}">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;align-items:center;">
          <div>
            <strong style="font-size:15px;">${escapeHtml(sk.name)}</strong>
            <span class="badge badge-accent" style="margin-left:6px;">${escapeHtml(sk.skill_type)}</span>
            ${sk.element_or_tag ? `<span class="badge badge-blue">${escapeHtml(sk.element_or_tag)}</span>` : ''}
            ${sk.unlock_condition ? `<span class="badge">条件：${escapeHtml(sk.unlock_condition)}</span>` : ''}
          </div>
          <div style="display:flex;gap:6px;align-items:center;">
            ${(sk.linked_animation_name && (c.linked_2d_id || c.linked_3d_id)) ? `<button class="btn-skill-play-anim" data-charid="${escapeHtml(c.linked_2d_id || c.linked_3d_id)}" data-anim="${escapeHtml(sk.linked_animation_name)}" style="padding:4px 10px;font-size:11.5px;">播对应真实动作</button>` : ''}
            ${segs.length ? `<button class="btn-play-tl" data-idx="${idx}" data-maxf="${maxF}" data-fps="${fps}" style="padding:4px 10px;font-size:11.5px;">▶ 模拟播放节奏</button>` : ''}
          </div>
        </div>

        <div style="display:flex;flex-wrap:wrap;gap:6px;margin:8px 0;">
          ${pills.map(p => `<span class="badge">${escapeHtml(p)}</span>`).join('')}
          ${(m.special_properties || []).map(sp => `<span class="badge badge-rose">${escapeHtml(sp)}</span>`).join('')}
        </div>

        ${segs.length ? `
          <div class="timeline-bar" id="tl-bar-${idx}" title="黄=前摇 / 橙=预警 / 红=判定生效 / 蓝=收招 / 绿=无敌">
            ${segs.map(s => {
              const pct = Math.max(4, (((s.end_f - s.start_f) / maxF) * 100));
              return `<div class="tl-seg ${PHASE_COLOR_CLASS[s.phase] || 'tl-startup'}" style="width:${pct.toFixed(1)}%;" title="${escapeHtml(s.label)}: ${s.start_f}–${s.end_f}帧">${escapeHtml(s.label)}</div>`;
            }).join('')}
            <div class="tl-playhead" id="tl-head-${idx}" style="left:0%;display:none;"></div>
          </div>` : ''}

        <p style="margin:8px 0 4px;"><strong>技能机制与运行逻辑：</strong>${escapeHtml(sk.logic_summary)}</p>
        <div style="background:rgba(245,158,11,0.10);border-left:3px solid var(--accent);padding:8px 10px;border-radius:6px;margin:6px 0;font-size:13px;">
          <strong>设计意图（为什么要这么设计）：</strong>${escapeHtml(sk.design_intent)}
        </div>
        ${sk.counterplay ? `<div class="muted" style="font-size:12.5px;"><strong>破解要点：</strong>${escapeHtml(sk.counterplay)}</div>` : ''}

        <div class="clip-dropzone" data-clipname="${escapeHtml(`${c.id}_${sk.id}`)}">
          ${sk.video_clip_url
            ? (sk.video_clip_url.endsWith('.mp4') || sk.video_clip_url.endsWith('.webm')
              ? `<video src="${escapeHtml(assetUrl(sk.video_clip_url))}" controls loop muted style="max-height:200px;border-radius:6px;"></video>`
              : `<img src="${escapeHtml(assetUrl(sk.video_clip_url))}" style="max-height:180px;border-radius:6px;" alt="技能演示" />`)
            : `实机技能录屏槽位：拖入本地 MP4 / WebM / GIF 文件至此即可自动保存到 <code>media/clips/${escapeHtml(`${c.id}_${sk.id}`)}.mp4</code> 并立刻预览`}
        </div>
      </div>
    `;
  }

  function wireDetailInteractions(c) {
    root.querySelectorAll('.btn-jump-3d').forEach(btn => {
      btn.addEventListener('click', () => navigateTo('m8', { tab: 'studio', id: btn.dataset.id }));
    });
    root.querySelectorAll('.btn-jump-2d').forEach(btn => {
      btn.addEventListener('click', () => navigateTo('m8', { tab: 'studio', id: btn.dataset.id }));
    });
    root.querySelectorAll('.btn-skill-play-anim').forEach(btn => {
      btn.addEventListener('click', () => navigateTo('m8', { tab: 'studio', id: btn.dataset.charid, animName: btn.dataset.anim }));
    });
    root.querySelectorAll('.btn-open-vault').forEach(btn => {
      btn.addEventListener('click', () => openVaultDrawer(btn.dataset.ref));
    });

    // Playable skill rhythm timeline scrubber
    root.querySelectorAll('.btn-play-tl').forEach(btn => {
      btn.addEventListener('click', () => {
        const idx = btn.dataset.idx;
        const maxF = Number(btn.dataset.maxf) || 60;
        const fps = Number(btn.dataset.fps) || 60;
        const durMs = (maxF / fps) * 1000 * 1.5; // 1.5x slight slow-mo for designer readability
        const head = document.getElementById(`tl-head-${idx}`);
        if (!head) return;
        head.style.display = 'block';
        const start = performance.now();
        function step(now) {
          const p = Math.min(1, (now - start) / durMs);
          head.style.left = `${(p * 100).toFixed(2)}%`;
          if (p < 1) activeTimers.push(requestAnimationFrame(step));
          else setTimeout(() => { if (head) head.style.display = 'none'; }, 350);
        }
        activeTimers.push(requestAnimationFrame(step));
      });
    });

    // Drag & drop local MP4/WebM/GIF into media/clips/
    root.querySelectorAll('.clip-dropzone').forEach(zone => {
      zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('dragover'); });
      zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));
      zone.addEventListener('drop', async e => {
        e.preventDefault();
        zone.classList.remove('dragover');
        const file = e.dataTransfer?.files?.[0];
        if (!file) return;
        const ext = (file.name.match(/\.[a-z0-9]+$/i)?.[0] || '.mp4').toLowerCase();
        const safeName = `${zone.dataset.clipname.replace(/[^a-zA-Z0-9_-]/g, '_')}${ext}`;
        zone.textContent = `正在保存 ${safeName} ...`;
        const res = await fetch(`/api/upload-clip/${encodeURIComponent(gameId)}/${encodeURIComponent(safeName)}`, {
          method: 'POST',
          body: await file.arrayBuffer(),
        });
        if (res.ok) {
          const info = await res.json();
          const url = assetUrl(info.url);
          zone.innerHTML = ext === '.mp4' || ext === '.webm'
            ? `<video src="${escapeHtml(url)}" controls loop muted autoplay style="max-height:200px;border-radius:6px;"></video>`
            : `<img src="${escapeHtml(url)}" style="max-height:180px;border-radius:6px;" />`;
        } else {
          zone.textContent = '上传失败：仅支持 MP4 / WebM / GIF / PNG / JPG。';
        }
      });
    });
  }

  render();
}
