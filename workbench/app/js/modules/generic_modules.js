/**
 * V2 Interactive Designer Renderers for M0, M2, M3, M4, M6, M7, M9.
 * Pure vanilla ES Module — zero external CDN dependencies, rich interactive SVG charts,
 * cross-module navigation links, vault drawers, and live OGG/MP3 audio playback.
 */

export function renderGenericModule(root, mid, data, ctx) {
  const { escapeHtml, assetUrl, openVaultDrawer, navigateTo } = ctx;

  /* ===================== M0 · OVERVIEW, MDA & TAKEAWAYS ===================== */
  if (mid === 'm0') {
    const mda = data.mda_breakdown || {};
    const items = data.design_takeaways || [];
    const verdictMeta = {
      must_adopt: { label: '必抄护城河', cls: 'badge-green' },
      adapt_carefully: { label: '择优改良', cls: 'badge-accent' },
      era_trap_avoid: { label: '时代陷阱·避坑', cls: 'badge-rose' },
    };
    let activeVerdict = 'all';

    function drawM0() {
      const counts = {
        all: items.length,
        must_adopt: items.filter(x => x.verdict === 'must_adopt').length,
        adapt_carefully: items.filter(x => x.verdict === 'adapt_carefully').length,
        era_trap_avoid: items.filter(x => x.verdict === 'era_trap_avoid').length,
      };
      const shown = activeVerdict === 'all' ? items : items.filter(x => x.verdict === activeVerdict);

      root.innerHTML = `
        <div class="hero-banner">
          <div class="hero-logline">${escapeHtml(data.core_pillar_summary)}</div>
          ${data.target_audience ? `<p class="muted" style="margin:8px 0 0;font-size:13px;"><strong>目标玩家与参考定位：</strong>${escapeHtml(data.target_audience)}</p>` : ''}
          ${(data.unique_selling_points || []).length ? `<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;">${data.unique_selling_points.map(u => `<span class="badge badge-accent">${escapeHtml(u)}</span>`).join('')}</div>` : ''}
        </div>

        <div class="grid-3">
          <div class="card" style="border-top:3px solid var(--accent);"><h3>机制层 (Mechanics)</h3><ul style="padding-left:18px;margin:8px 0;">${(mda.mechanics || []).map(x => `<li style="margin-bottom:5px;">${escapeHtml(x)}</li>`).join('')}</ul></div>
          <div class="card" style="border-top:3px solid var(--blue);"><h3>动态层 (Dynamics)</h3><ul style="padding-left:18px;margin:8px 0;">${(mda.dynamics || []).map(x => `<li style="margin-bottom:5px;">${escapeHtml(x)}</li>`).join('')}</ul></div>
          <div class="card" style="border-top:3px solid var(--green);"><h3>体验美学层 (Aesthetics)</h3><ul style="padding-left:18px;margin:8px 0;">${(mda.aesthetics || []).map(x => `<li style="margin-bottom:5px;">${escapeHtml(x)}</li>`).join('')}</ul></div>
        </div>

        <div class="card">
          <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;">
            <h2 style="margin:0;">现代独立游戏「必抄护城河 vs 时代陷阱」鉴戒录</h2>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              ${[
                ['all', `全部 (${counts.all})`],
                ['must_adopt', `必抄护城河 (${counts.must_adopt})`],
                ['adapt_carefully', `择优改良 (${counts.adapt_carefully})`],
                ['era_trap_avoid', `时代陷阱·避坑 (${counts.era_trap_avoid})`],
              ].map(([k, lbl]) => `<button class="m0-v-btn ${activeVerdict === k ? 'btn-primary' : ''}" data-v="${k}" style="padding:5px 11px;font-size:12px;">${lbl}</button>`).join('')}
            </div>
          </div>
          <table class="data-table">
            <thead><tr><th style="width:20%;">设计项</th><th style="width:11%;">定论</th><th style="width:12%;">维度</th><th style="width:29%;">为何奏效 / 存在隐患</th><th>现代立项改编建议</th></tr></thead>
            <tbody>
              ${shown.map(t => {
                const vm = verdictMeta[t.verdict] || { label: t.verdict, cls: '' };
                return `<tr>
                  <td><strong>${escapeHtml(t.title)}</strong></td>
                  <td><span class="badge ${vm.cls}">${vm.label}</span></td>
                  <td>${escapeHtml(t.category)}</td>
                  <td>${escapeHtml(t.why_it_works)}</td>
                  <td>${escapeHtml(t.modern_adaptation)}</td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>`;

      root.querySelectorAll('.m0-v-btn').forEach(b => b.addEventListener('click', () => { activeVerdict = b.dataset.v; drawM0(); }));
    }
    drawM0();
    return;
  }

  /* ===================== M2 · PROGRESSION FLOW & TOWN REFRESH ===================== */
  if (mid === 'm2') {
    const ms = data.milestones || [];
    const totalMin = ms.reduce((a, b) => a + (Number(b.estimated_minutes) || 0), 0);
    let cumMin = 0;

    root.innerHTML = `
      <div class="card">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:8px;">
          <h2 style="margin:0;">宏观游戏推进链（城镇 → 地图 → NPC → 触发事件 → 下一步）</h2>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            ${data.structure_type ? `<span class="badge badge-blue">${escapeHtml(data.structure_type)}</span>` : ''}
            <span class="badge badge-accent">共 ${ms.length} 阶段 · 预计主线 ${(totalMin / 60).toFixed(1)} 小时 (${totalMin} 分钟)</span>
          </div>
        </div>
        <p>${escapeHtml(data.progression_summary)}</p>

        <div style="display:flex;gap:3px;height:14px;border-radius:8px;overflow:hidden;margin:12px 0 6px;background:var(--bg-soft);">
          ${ms.map((m, idx) => {
            const pct = totalMin > 0 ? Math.max(3, ((Number(m.estimated_minutes) || 30) / totalMin) * 100) : (100 / Math.max(1, ms.length));
            const colors = ['#38bdf8', '#22c55e', '#f59e0b', '#fb7185', '#a78bfa'];
            return `<div title="${escapeHtml(m.stage_name)} (约 ${m.estimated_minutes || 0} 分钟)" style="width:${pct.toFixed(1)}%;background:${colors[idx % colors.length]};opacity:0.85;"></div>`;
          }).join('')}
        </div>
        <div class="muted" style="font-size:11.5px;margin-bottom:4px;">上方色带按各阶段耗时占比切分，悬停可查单阶段时长；点击下方卡片可快速聚焦关键解锁与城镇换血细节。</div>
      </div>

      <div style="display:flex;flex-direction:column;gap:12px;">
        ${ms.map(m => {
          const mins = Number(m.estimated_minutes) || 0;
          cumMin += mins;
          return `
            <div class="card" style="margin-bottom:0;border-left:4px solid var(--accent);">
              <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;">
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                  <span class="badge badge-accent" style="font-size:12px;">阶段 ${m.order}</span>
                  <strong style="font-size:15.5px;">${escapeHtml(m.stage_name)}</strong>
                  <span class="badge badge-blue">${escapeHtml(m.location)}</span>
                </div>
                <div class="muted" style="font-size:12px;">本段约 ${mins} 分钟 · 累计 ${(cumMin / 60).toFixed(1)}h</div>
              </div>

              <div class="grid-3" style="gap:10px;margin-bottom:8px;">
                <div style="background:var(--bg-soft);padding:10px;border-radius:8px;">
                  <div class="muted" style="font-size:11px;margin-bottom:3px;">核心目标 & 接触 NPC</div>
                  <div style="font-size:13px;">${escapeHtml(m.objective)}</div>
                  ${(m.key_npcs || []).length ? `<div style="margin-top:5px;font-size:11.5px;color:var(--blue);"><strong>关键 NPC：</strong>${escapeHtml(m.key_npcs.join('、'))}</div>` : ''}
                </div>
                <div style="background:var(--bg-soft);padding:10px;border-radius:8px;">
                  <div class="muted" style="font-size:11px;margin-bottom:3px;">触发条件 & 阶段高潮战</div>
                  <div style="font-size:13px;">${escapeHtml(m.trigger_condition)}</div>
                  ${m.climax_encounter ? `<div style="margin-top:5px;font-size:11.5px;color:var(--rose);"><strong>高潮遭遇：</strong>${escapeHtml(m.climax_encounter)}</div>` : ''}
                </div>
                <div style="background:var(--bg-soft);padding:10px;border-radius:8px;">
                  <div class="muted" style="font-size:11px;margin-bottom:3px;">解锁内容 & 下一步流向</div>
                  <div style="font-size:13px;color:var(--green);">${escapeHtml(m.next_unlock)}</div>
                </div>
              </div>

              ${m.town_refresh_note ? `
                <div style="background:rgba(56,189,248,0.09);border-left:3px solid var(--blue);padding:7px 11px;border-radius:6px;font-size:12.5px;">
                  <strong>本阶段城镇动态演进：</strong>${escapeHtml(m.town_refresh_note)}
                </div>` : ''}
            </div>`;
        }).join('')}
      </div>`;
    return;
  }

  /* ===================== M3 · LEVEL DESIGN & HUB-AND-SPOKE TOPOLOGY ===================== */
  if (mid === 'm3') {
    const zones = data.zones || [];
    const totalRooms = zones.reduce((a, z) => a + (Number(z.room_count) || 0), 0);
    const totalChests = zones.reduce((a, z) => a + (Number(z.chest_count) || 0), 0);
    const totalSaves = zones.reduce((a, z) => a + (Number(z.save_points) || 0), 0);

    // Interactive Hub-and-Spoke radial topology SVG
    const svgW = 860, svgH = 340, cx = 430, cy = 170;
    const hub = zones[0];
    const spokes = zones.slice(1);
    const spokeNodes = spokes.map((z, i) => {
      const ang = (-Math.PI / 2) + (2 * Math.PI * i) / Math.max(1, spokes.length);
      return {
        z,
        x: cx + Math.cos(ang) * 305,
        y: cy + Math.sin(ang) * 128,
      };
    });

    root.innerHTML = `
      <div class="card">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;">
          <h2 style="margin:0;">关卡空间设计哲学与世界拓扑总览</h2>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <span class="badge badge-blue">有效房间 ${totalRooms} 间</span>
            <span class="badge badge-accent">世界宝箱 ${totalChests} 个</span>
            <span class="badge badge-green">存档石碑 ${totalSaves} 处</span>
          </div>
        </div>
        <p style="margin-top:8px;">${escapeHtml(data.design_philosophy)}</p>

        ${zones.length > 1 ? `
          <div style="background:var(--bg-soft);border-radius:10px;padding:10px;margin-top:10px;overflow-x:auto;">
            <div class="muted" style="font-size:11.5px;margin-bottom:4px;">轴辐式枢纽拓扑示意图（点击任意区域节点自动定位至下方区域详解卡片）</div>
            <svg width="100%" viewBox="0 0 ${svgW} ${svgH}" style="max-height:330px;">
              ${spokeNodes.map(n => `
                <line x1="${cx}" y1="${cy}" x2="${n.x}" y2="${n.y}" stroke="rgba(148,163,184,0.45)" stroke-width="2" stroke-dasharray="5 4" />
              `).join('')}
              <g class="m3-node" data-zid="${escapeHtml(hub.id)}" style="cursor:pointer;">
                <rect x="${cx - 94}" y="${cy - 30}" width="188" height="60" rx="12" fill="rgba(245,158,11,0.2)" stroke="#f59e0b" stroke-width="2.4" />
                <text x="${cx}" y="${cy - 4}" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="700">${escapeHtml(hub.name.split('（')[0])}</text>
                <text x="${cx}" y="${cy + 15}" text-anchor="middle" fill="#fbbf24" font-size="10.5">${hub.room_count}房 · 核心安全枢纽</text>
              </g>
              ${spokeNodes.map(n => {
                const shortName = n.z.name.split('（')[0];
                const isBossZero = (n.z.save_points === 1 && n.z.room_count >= 12);
                const stroke = isBossZero ? '#fb7185' : '#38bdf8';
                return `
                  <g class="m3-node" data-zid="${escapeHtml(n.z.id)}" style="cursor:pointer;">
                    <rect x="${n.x - 84}" y="${n.y - 25}" width="168" height="50" rx="9" fill="rgba(30,41,59,0.92)" stroke="${stroke}" stroke-width="1.8" />
                    <text x="${n.x}" y="${n.y - 3}" text-anchor="middle" fill="#f8fafc" font-size="11.5" font-weight="700">${escapeHtml(shortName.slice(0, 12))}</text>
                    <text x="${n.x}" y="${n.y + 13}" text-anchor="middle" fill="#94a3b8" font-size="10">${n.z.room_count}房 · ${n.z.chest_count}箱 · ${n.z.save_points}碑</text>
                  </g>`;
              }).join('')}
            </svg>
          </div>` : ''}
      </div>

      ${(data.ability_gates || []).length ? `
        <div class="card">
          <h3>能力与钥匙锁闭环矩阵（共 ${data.ability_gates.length} 项）</h3>
          <table class="data-table">
            <thead><tr><th style="width:22%;">解锁能力 / 钥匙</th><th style="width:20%;">获取地点</th><th style="width:30%;">打开的新区域 / 机制语法</th><th>回溯探索收益</th></tr></thead>
            <tbody>
              ${data.ability_gates.map(g => `<tr><td><strong>${escapeHtml(g.ability)}</strong></td><td>${escapeHtml(g.acquired_at)}</td><td>${escapeHtml(g.unlocks)}</td><td>${escapeHtml(g.backtrack_reward || '')}</td></tr>`).join('')}
            </tbody>
          </table>
        </div>` : ''}

      <div class="card">
        <h3>全部区域空间动线、机关语法与节拍指标（共 ${zones.length} 大区）</h3>
        <div class="grid-2">
          ${zones.map(z => {
            const cadence = (z.room_count && z.save_points) ? (z.room_count / z.save_points).toFixed(1) : '-';
            return `
              <div id="zone-card-${escapeHtml(z.id)}" style="background:var(--bg-soft);padding:13px;border-radius:10px;border-left:3px solid var(--blue);transition:box-shadow 0.25s;">
                <div style="display:flex;justify-content:space-between;gap:8px;align-items:start;">
                  <strong style="font-size:14.5px;">${escapeHtml(z.name)}</strong>
                  <span class="badge badge-blue">${escapeHtml(z.role)}</span>
                </div>
                <div style="display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 8px;">
                  <span class="badge">房间 ${z.room_count ?? '-'}</span>
                  <span class="badge">宝箱 ${z.chest_count ?? '-'}</span>
                  <span class="badge">石碑 ${z.save_points ?? '-'}</span>
                  <span class="badge badge-accent">节拍 ${cadence} 房/碑</span>
                </div>
                <div style="font-size:13px;"><strong>空间结构：</strong>${escapeHtml(z.flow_pattern)}</div>
                ${(z.signature_gimmicks || []).length ? `<div style="margin-top:6px;font-size:12.5px;"><strong>代表机关与生态：</strong><ul style="margin:4px 0 0;padding-left:18px;">${z.signature_gimmicks.map(gm => `<li>${escapeHtml(gm)}</li>`).join('')}</ul></div>` : ''}
                ${z.pacing_notes ? `<div class="muted" style="font-size:12px;margin-top:6px;border-top:1px dashed var(--border);padding-top:6px;">${escapeHtml(z.pacing_notes)}</div>` : ''}
              </div>`;
          }).join('')}
        </div>
      </div>`;

    root.querySelectorAll('.m3-node').forEach(node => {
      node.addEventListener('click', () => {
        const el = document.getElementById(`zone-card-${node.dataset.zid}`);
        if (el) {
          el.scrollIntoView({ behavior: 'smooth', block: 'center' });
          el.style.boxShadow = '0 0 0 2px #f59e0b';
          setTimeout(() => { el.style.boxShadow = ''; }, 1600);
        }
      });
    });
    return;
  }

  /* ===================== M4 · CORE LOOPS, 3C & GAME-FEEL SECRETS ===================== */
  if (mid === 'm4') {
    const cl = data.core_loops || {};
    const tc = data.three_c || {};
    root.innerHTML = `
      <div class="grid-3">
        <div class="card" style="border-top:3px solid var(--accent);"><h3>微观循环（3–15 秒操作）</h3><p style="font-size:13.5px;">${escapeHtml(cl.micro)}</p></div>
        <div class="card" style="border-top:3px solid var(--blue);"><h3>中观循环（单迷宫探索）</h3><p style="font-size:13.5px;">${escapeHtml(cl.meso)}</p></div>
        <div class="card" style="border-top:3px solid var(--green);"><h3>宏观循环（章节推进）</h3><p style="font-size:13.5px;">${escapeHtml(cl.macro)}</p></div>
      </div>

      ${[
        ['character', '角色 (Character · 攻击/体积/表现)', 'var(--accent)'],
        ['controls', '操作 (Controls · 零惯性/容错/物理响应)', 'var(--blue)'],
        ['camera', '镜头 (Camera · 446 镜头区实证参数带)', 'var(--green)'],
      ].map(([k, lbl, color]) => `
        <div class="card" style="border-left:3px solid ${color};">
          <h3>${lbl}</h3>
          <table class="data-table">
            <thead><tr><th style="width:22%;">设计维度</th><th style="width:42%;">策划设计规则（无代码口径）</th><th>玩家最终体感</th></tr></thead>
            <tbody>
              ${(tc[k] || []).map(r => `<tr><td><strong>${escapeHtml(r.aspect)}</strong></td><td>${escapeHtml(r.design_rule)}</td><td>${escapeHtml(r.player_feel)}</td></tr>`).join('')}
            </tbody>
          </table>
        </div>
      `).join('')}

      <div class="card">
        <h3>顶级手感微妙设计精要（共 ${(data.feel_secrets || []).length} 项）</h3>
        <div class="grid-2">
          ${(data.feel_secrets || []).map(f => `
            <div style="background:var(--bg-soft);padding:13px;border-radius:10px;border-left:3px solid var(--accent);display:flex;flex-direction:column;justify-content:space-between;gap:8px;">
              <div>
                <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;">
                  <strong style="font-size:14.5px;">${escapeHtml(f.name)}</strong>
                  ${f.vault_ref ? `<button class="btn-vault m4-vault-btn" data-ref="${escapeHtml(f.vault_ref)}" style="padding:3px 8px;font-size:11px;">底层实证</button>` : ''}
                </div>
                <p style="margin:6px 0;font-size:13px;">${escapeHtml(f.mechanism)}</p>
              </div>
              <div style="font-size:12.5px;color:var(--green);background:rgba(34,197,94,0.08);padding:7px 9px;border-radius:6px;">
                <strong>为何爽快：</strong>${escapeHtml(f.why_it_feels_good)}
              </div>
            </div>
          `).join('')}
        </div>
      </div>`;

    root.querySelectorAll('.m4-vault-btn').forEach(btn => {
      btn.addEventListener('click', () => openVaultDrawer(btn.dataset.ref));
    });
    return;
  }

  /* ===================== M6 · ECONOMY, PLAYTIME & INTERACTIVE LV1-60 CURVE ===================== */
  if (mid === 'm6') {
    const curve = data.progression_curve || [];
    const segs = data.playtime_segments || [];
    const maxHrs = Math.max(...segs.map(s => Number(s.cumulative_hours) || 0), 12);
    let selectedPtIdx = Math.min(curve.length - 1, Math.max(0, curve.findIndex(x => x.level >= 18)));
    if (selectedPtIdx < 0) selectedPtIdx = 0;

    function drawM6() {
      const maxVal = Math.max(...curve.map(x => Math.max(x.hp || 0, x.atk || 0, x.def || 0)), 400);
      const w = 820, h = 250, padL = 46, padR = 24, padT = 20, padB = 34;
      const plotW = w - padL - padR;
      const plotH = h - padT - padB;
      const xAt = i => padL + (plotW * i) / Math.max(1, curve.length - 1);
      const yAt = val => padT + plotH - (plotH * (val || 0)) / maxVal;

      const ptsHp = curve.map((p, i) => `${xAt(i).toFixed(1)},${yAt(p.hp).toFixed(1)}`).join(' ');
      const ptsAtk = curve.map((p, i) => `${xAt(i).toFixed(1)},${yAt(p.atk).toFixed(1)}`).join(' ');
      const ptsDef = curve.map((p, i) => `${xAt(i).toFixed(1)},${yAt(p.def).toFixed(1)}`).join(' ');
      const sel = curve[selectedPtIdx] || {};

      root.innerHTML = `
        <div class="card">
          <h2>游玩时长、数值成长曲线与经济平衡总览</h2>
          <p>${escapeHtml(data.pacing_overview)}</p>
        </div>

        ${segs.length ? `
          <div class="card">
            <h3>全流程推进时长与数值压迫感分布（共 ${segs.length} 段）</h3>
            <table class="data-table">
              <thead><tr><th style="width:22%;">流程阶段</th><th style="width:13%;">推荐等级</th><th style="width:15%;">累计时长</th><th style="width:18%;">压迫感等级</th><th>当期关键质变装备 / 节点</th></tr></thead>
              <tbody>
                ${segs.map(s => {
                  const pct = Math.min(100, ((Number(s.cumulative_hours) || 0) / maxHrs) * 100);
                  return `<tr>
                    <td><strong>${escapeHtml(s.stage)}</strong></td>
                    <td><span class="badge badge-accent">${escapeHtml(s.target_level)}</span></td>
                    <td>
                      <div style="font-weight:700;font-size:12.5px;">${s.cumulative_hours} h</div>
                      <div style="height:6px;background:var(--bg-soft);border-radius:4px;overflow:hidden;margin-top:3px;"><div style="width:${pct.toFixed(0)}%;height:100%;background:var(--blue);"></div></div>
                    </td>
                    <td>${escapeHtml(s.tension_level)}</td>
                    <td>${escapeHtml(s.key_upgrade || '')}</td>
                  </tr>`;
                }).join('')}
              </tbody>
            </table>
          </div>` : ''}

        ${curve.length ? `
          <div class="card">
            <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;">
              <h3 style="margin:0;">Lv 1 → Lv 60 交互式成长曲线（点击任意等级圆点查详单）</h3>
              <div style="display:flex;gap:10px;font-size:12px;">
                <span style="color:#22c55e;">● 基础 MaxHP</span>
                <span style="color:#f59e0b;">● 含当期剑总攻 STR</span>
                <span style="color:#38bdf8;">● 含当期盾铠总防 DEF</span>
              </div>
            </div>
            <svg width="100%" viewBox="0 0 ${w} ${h}" style="max-height:260px;">
              ${[0, 100, 200, 300, 400].map(gv => {
                const gy = yAt(gv);
                return `<line x1="${padL}" y1="${gy}" x2="${w - padR}" y2="${gy}" stroke="rgba(148,163,184,0.16)" stroke-dasharray="3 3" />
                        <text x="${padL - 8}" y="${gy + 4}" text-anchor="end" fill="#94a3b8" font-size="10">${gv}</text>`;
              }).join('')}
              <polyline fill="none" stroke="#22c55e" stroke-width="2.3" points="${ptsHp}" />
              <polyline fill="none" stroke="#f59e0b" stroke-width="2.6" points="${ptsAtk}" />
              <polyline fill="none" stroke="#38bdf8" stroke-width="2.3" points="${ptsDef}" />
              ${curve.map((p, i) => {
                const cx = xAt(i);
                const active = i === selectedPtIdx;
                return `
                  <g class="m6-pt" data-idx="${i}" style="cursor:pointer;">
                    ${active ? `<line x1="${cx}" y1="${padT}" x2="${cx}" y2="${h - padB}" stroke="#f59e0b" stroke-width="1.4" stroke-dasharray="3 3" />` : ''}
                    <circle cx="${cx}" cy="${yAt(p.hp)}" r="${active ? 5 : 3}" fill="#22c55e" />
                    <circle cx="${cx}" cy="${yAt(p.atk)}" r="${active ? 5.5 : 3.5}" fill="#f59e0b" stroke="#0f172a" stroke-width="1" />
                    <circle cx="${cx}" cy="${yAt(p.def)}" r="${active ? 5 : 3}" fill="#38bdf8" />
                    <text x="${cx}" y="${h - 10}" text-anchor="middle" fill="${active ? '#fbbf24' : '#94a3b8'}" font-weight="${active ? '700' : '400'}" font-size="10">Lv${p.level}</text>
                  </g>`;
              }).join('')}
            </svg>
            <div style="margin-top:8px;padding:10px 14px;background:var(--bg-soft);border-radius:8px;border-left:3px solid var(--accent);display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;align-items:center;">
              <div>
                <strong style="font-size:15px;">Lv ${sel.level}</strong>
                <span class="badge badge-green" style="margin-left:8px;">HP ${sel.hp}</span>
                <span class="badge badge-accent">总攻 ${sel.atk}</span>
                <span class="badge badge-blue">总防 ${sel.def}</span>
                ${sel.exp_to_next ? `<span class="badge">升下级需 ${sel.exp_to_next.toLocaleString()} EXP</span>` : '<span class="badge">满级上限</span>'}
              </div>
              <div style="font-size:13px;"><strong>对应 Boss / 流程锚点：</strong>${escapeHtml(sel.milestone || '-')}</div>
            </div>
          </div>` : ''}

        <div class="card">
          <h3>核心数值公式与机制原理（纯策划通俗语义版）</h3>
          <div class="grid-2">
            ${(data.formula_explanations || []).map(f => `
              <div style="background:var(--bg-soft);padding:12px 14px;border-radius:9px;border-left:3px solid var(--accent);">
                <div style="font-weight:700;font-size:14px;">${escapeHtml(f.name)}</div>
                <div style="margin:6px 0;color:var(--accent);font-weight:600;font-size:12.5px;">${escapeHtml(f.plain_formula)}</div>
                <div class="muted" style="font-size:12.5px;line-height:1.55;">${escapeHtml(f.designer_insight)}</div>
              </div>
            `).join('')}
          </div>
        </div>

        <div class="card">
          <h3>经济双轨投放、回收与柔和防逃课闭环</h3>
          <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px;">
            ${(data.economy_loop?.currencies || []).map(c => `<span class="badge badge-accent">${escapeHtml(c)}</span>`).join('')}
          </div>
          <div class="grid-2">
            <div style="background:var(--bg-soft);padding:12px;border-radius:8px;">
              <strong style="color:var(--green);">主要产出与探索配给：</strong>
              <ul style="padding-left:18px;margin:6px 0 0;">${(data.economy_loop?.sources || []).map(s => `<li style="margin-bottom:5px;font-size:13px;">${escapeHtml(s)}</li>`).join('')}</ul>
            </div>
            <div style="background:var(--bg-soft);padding:12px;border-radius:8px;">
              <strong style="color:var(--rose);">主要回收与价值锚点：</strong>
              <ul style="padding-left:18px;margin:6px 0 0;">${(data.economy_loop?.sinks || []).map(s => `<li style="margin-bottom:5px;font-size:13px;">${escapeHtml(s)}</li>`).join('')}</ul>
            </div>
          </div>
          <div style="margin-top:12px;padding:11px 14px;background:rgba(245,158,11,0.12);border-left:3px solid var(--accent);border-radius:8px;font-size:13px;">
            <strong>防刷级 / 防囤药逃课设计：</strong>${escapeHtml(data.economy_loop?.anti_exploit_design || '')}
          </div>
        </div>`;

      root.querySelectorAll('.m6-pt').forEach(el => {
        el.addEventListener('click', () => {
          selectedPtIdx = Number(el.dataset.idx);
          drawM6();
        });
      });
    }
    drawM6();
    return;
  }

  /* ===================== M7 · META SYSTEMS & UI/UX ARCHITECTURE ===================== */
  if (mid === 'm7') {
    const ui = data.ui_ux_architecture || {};
    root.innerHTML = `
      <div class="card">
        <h2>外围系统架构总览（共 ${(data.meta_systems || []).length} 大核心系统）</h2>
        <p>${escapeHtml(data.systems_overview)}</p>
      </div>

      <div class="grid-2">
        ${(data.meta_systems || []).map((ms, idx) => `
          <div class="card" style="margin-bottom:0;border-top:3px solid ${idx % 2 === 0 ? 'var(--accent)' : 'var(--blue)'};">
            <h3 style="margin-top:0;">${idx + 1}. ${escapeHtml(ms.name)}</h3>
            <p style="font-size:13px;"><strong>系统目的：</strong>${escapeHtml(ms.purpose)}</p>
            <p style="font-size:13px;"><strong>核心规则：</strong>${escapeHtml(ms.core_rules)}</p>
            <div style="font-size:12.5px;color:var(--green);background:rgba(34,197,94,0.08);padding:7px 10px;border-radius:6px;">
              <strong>驱动成长钩子：</strong>${escapeHtml(ms.progression_hook)}
            </div>
          </div>
        `).join('')}
      </div>

      <div class="card" style="margin-top:16px;">
        <h3>战斗 HUD 屏幕布局示意 & UI/UX 反馈体验</h3>
        <div style="background:var(--bg-soft);border-radius:10px;padding:12px;margin-bottom:14px;">
          <svg width="100%" viewBox="0 0 760 230" style="max-height:220px;">
            <rect x="8" y="8" width="744" height="214" rx="10" fill="#0b1220" stroke="#334155" stroke-width="2" />
            <text x="380" y="114" text-anchor="middle" fill="#475569" font-size="14" font-weight="600">主 2.5D 高速战斗主视野区（无多余遮挡）</text>
            <rect x="22" y="20" width="210" height="58" rx="6" fill="rgba(245,158,11,0.16)" stroke="#f59e0b" />
            <text x="32" y="40" fill="#fbbf24" font-size="11.5" font-weight="700">左上：HP / MP残影条 / Boost / 手环</text>
            <text x="32" y="58" fill="#cbd5e1" font-size="10">眼角余光直读残影冷却与爆气就绪</text>
            <rect x="536" y="20" width="200" height="52" rx="6" fill="rgba(56,189,248,0.16)" stroke="#38bdf8" />
            <text x="546" y="40" fill="#38bdf8" font-size="11.5" font-weight="700">右上：连击 HIT × 经验倍率</text>
            <text x="546" y="57" fill="#cbd5e1" font-size="10">叠加临时攻/防/回蓝水晶倒计时</text>
            <rect x="300" y="128" width="160" height="26" rx="13" fill="rgba(34,197,94,0.18)" stroke="#22c55e" stroke-dasharray="4 3" />
            <text x="380" y="145" text-anchor="middle" fill="#4ade80" font-size="10.5">世界空间：错峰 2 帧弹跳伤害数字</text>
            <rect x="140" y="176" width="480" height="34" rx="6" fill="rgba(244,63,94,0.18)" stroke="#fb7185" />
            <text x="380" y="197" text-anchor="middle" fill="#fda4af" font-size="12" font-weight="700">底部居中：Boss 徽记字标 + 血量压迫条（防遮挡上方跳跃空间）</text>
          </svg>
        </div>

        <div class="grid-2">
          <div>
            <strong>HUD 信息层级：</strong>
            <ul style="padding-left:18px;margin-top:6px;">${(ui.hud_hierarchy || []).map(x => `<li style="margin-bottom:5px;font-size:13px;">${escapeHtml(x)}</li>`).join('')}</ul>
          </div>
          <div>
            <strong>视听微反馈（Juice）：</strong>
            <ul style="padding-left:18px;margin-top:6px;">${(ui.feedback_juice || []).map(x => `<li style="margin-bottom:5px;font-size:13px;">${escapeHtml(x)}</li>`).join('')}</ul>
          </div>
        </div>
        ${ui.menu_flow_notes ? `<div style="margin-top:10px;padding:10px 12px;background:var(--bg-soft);border-radius:8px;font-size:13px;"><strong>菜单流转与现代改良建议：</strong>${escapeHtml(ui.menu_flow_notes)}</div>` : ''}
      </div>`;
    return;
  }

  /* ===================== M9 · AUDIO SOUNDSCAPE & PLAYABLE BGM ARCHIVE ===================== */
  if (mid === 'm9') {
    const tracks = data.bgm_tracks || [];
    let query = '';
    let activeAudio = null;

    ctx.setCleanup(() => {
      if (activeAudio) {
        try { activeAudio.pause(); } catch {}
        activeAudio = null;
      }
    });

    function drawM9() {
      const filtered = tracks.filter(t => {
        if (!query.trim()) return true;
        const q = query.trim().toLowerCase();
        return `${t.title} ${t.scene_usage} ${t.emotional_role}`.toLowerCase().includes(q);
      });

      root.innerHTML = `
        <div class="card">
          <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;">
            <h2 style="margin:0;">音频声景策略与采样级无缝循环架构</h2>
            <span class="badge badge-accent">已挂载 ${tracks.filter(x => x.audio_url).length} / ${tracks.length} 首原声 BGM 实机试听轨</span>
          </div>
          <p style="margin-top:8px;">${escapeHtml(data.audio_direction)}</p>
        </div>

        <div class="card">
          <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;">
            <h3 style="margin:0;">核心 BGM 情绪切点与本地实机试听</h3>
            <input id="m9-search" class="input-text" style="min-width:240px;" placeholder="搜曲名、区域（如 巴雷斯坦 / Boss / 小镇）..." value="${escapeHtml(query)}" />
          </div>
          <table class="data-table">
            <thead><tr><th style="width:23%;">曲目名称</th><th style="width:18%;">出现场景</th><th style="width:31%;">情绪职责与循环结构</th><th style="width:28%;">本地原声试听 & 剧情直连</th></tr></thead>
            <tbody>
              ${filtered.map(t => `
                <tr>
                  <td><strong>${escapeHtml(t.title)}</strong></td>
                  <td>${escapeHtml(t.scene_usage)}</td>
                  <td style="font-size:12.5px;">${escapeHtml(t.emotional_role)}</td>
                  <td>
                    ${t.audio_url ? `<audio class="m9-audio" controls preload="none" src="${escapeHtml(assetUrl(t.audio_url))}" style="height:30px;width:100%;max-width:260px;"></audio>` : '<span class="muted">未挂载音频</span>'}
                    ${(t.linked_beat_ids || []).length ? `<div style="margin-top:5px;display:flex;gap:4px;flex-wrap:wrap;">${t.linked_beat_ids.map(bid => `<button class="m9-beat-jump" data-bid="${escapeHtml(bid)}" style="padding:2px 7px;font-size:11px;">跳转 M1 剧情 ${escapeHtml(bid.toUpperCase())}</button>`).join('')}</div>` : ''}
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>

        <div class="card">
          <h3>SFX 战斗预警、材质脚步与多巴胺反馈分层（共 ${(data.sfx_layers || []).length} 层）</h3>
          <table class="data-table">
            <thead><tr><th style="width:22%;">声效分层</th><th style="width:34%;">典型代表音效</th><th>核心玩法与手感功能</th></tr></thead>
            <tbody>
              ${(data.sfx_layers || []).map(s => `<tr><td><strong>${escapeHtml(s.layer)}</strong></td><td>${escapeHtml((s.examples || []).join('、'))}</td><td>${escapeHtml(s.gameplay_function)}</td></tr>`).join('')}
            </tbody>
          </table>
        </div>`;

      root.querySelector('#m9-search').addEventListener('input', e => { query = e.target.value; drawM9(); });
      // Auto-pause previous BGM when playing a new track
      root.querySelectorAll('.m9-audio').forEach(au => {
        au.addEventListener('play', () => {
          if (activeAudio && activeAudio !== au) {
            try { activeAudio.pause(); } catch {}
          }
          activeAudio = au;
        });
      });
      root.querySelectorAll('.m9-beat-jump').forEach(btn => {
        btn.addEventListener('click', () => navigateTo('m1', { tab: 'spine', beatId: btn.dataset.bid }));
      });
    }
    drawM9();
  }
}
