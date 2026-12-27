/**
 * M1 · Narrative & Story Bible Module
 * 1. Full-Canvas Interactive Avatar Relationship Graph (faction clusters, labeled edges, story-phase evolution slider, drag/zoom/pan)
 * 2. Dual-Axis Story Spine x Player Emotion Curve x BGM Cue Sync + 1-Click Main-Story-Only / Side-Quest Toggle
 * 3. Character Personality & Arc Cards (with avatars/portraits + 1-click dialogue lookup)
 * 4. Chunked Full-Dialogue Search Engine (scales cleanly from Ys to Trails' tens of thousands of lines)
 */

const REL_COLORS = {
  family: '#f59e0b',
  bond: '#34d399',
  romance: '#f472b6',
  rivalry: '#fb923c',
  hostile: '#f43f5e',
  mentor: '#38bdf8',
  command: '#a78bfa',
  secret: '#e879f9',
  ally: '#22d3ee',
};

const REL_CN = {
  family: '亲属/兄妹',
  bond: '羁绊/挚友',
  romance: '爱慕/情愫',
  rivalry: '宿敌/对抗',
  hostile: '敌对/利用',
  mentor: '师徒/守护',
  command: '主仆/从属',
  secret: '暗线/监视',
  ally: '同盟/协力',
};

const STRUCTURE_CN = {
  hero_journey: '英雄之旅 12 节拍',
  five_act: '经典五幕结构',
  save_the_cat: '救猫咪 15 节拍',
  multi_chapter_rpg: '多章回群像结构',
};

export async function renderM1Narrative(root, data, ctx) {
  const { escapeHtml, assetUrl, fetchGameJson, openLightbox, subContext } = ctx;
  const ct = data.core_theme || {};
  const factions = data.factions || [];
  const factionMap = Object.fromEntries(factions.map(f => [f.id, f]));
  const chars = data.characters || [];
  const charMap = Object.fromEntries(chars.map(c => [c.id, c]));
  const rels = data.relationships || [];
  const phases = data.story_phases || [{ id: 'all', label: '全篇总览' }];

  let activeTab = ['graph', 'spine', 'cards', 'dialogue'].includes(subContext?.tab) ? subContext.tab : 'graph';
  let pendingBeatId = subContext?.beatId || null;
  let selectedCharId = chars[0]?.id || null;
  let activeFaction = 'all';
  let activePhaseIdx = phases.length > 0 ? phases.length - 1 : 0;
  let spineMode = 'all'; // 'main_only' | 'all' | 'side_only'
  let spineCharFilter = 'all';
  let dialogueFilterSpeaker = 'all';
  let dialogueHideTown = false;
  let dialogueQuery = '';
  let loadedChunks = new Map();

  root.innerHTML = `
    <div class="hero-banner">
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;align-items:center;margin-bottom:8px;">
        <span class="badge badge-accent">${escapeHtml(STRUCTURE_CN[ct.structure_model] || ct.structure_model || '剧作主轴')}</span>
        <span class="muted" style="font-size:12px;">角色档案 ${chars.length} 人 · 关系连线 ${rels.length} 条 · 剧情节拍 ${(data.story_beats || []).length} 个 · 全量台词 ${data.dialogue_index?.total_lines || 0} 句</span>
      </div>
      <div class="hero-logline">${escapeHtml(ct.logline || '')}</div>
      <div class="grid-2" style="margin-top:10px;">
        <div><strong>核心思想：</strong>${escapeHtml(ct.central_theme || '')}</div>
        <div><strong>情感母题：</strong>${escapeHtml(ct.emotional_core || '')}</div>
      </div>
    </div>

    <div class="section-tabs" id="m1-tabs">
      <button class="tab-btn ${activeTab === 'graph' ? 'active' : ''}" data-tab="graph">全景头像人物关系图</button>
      <button class="tab-btn ${activeTab === 'spine' ? 'active' : ''}" data-tab="spine">故事主轴 × 情绪曲线（主支线剥离）</button>
      <button class="tab-btn ${activeTab === 'cards' ? 'active' : ''}" data-tab="cards">人物性格与弧光卡（${chars.length}）</button>
      <button class="tab-btn ${activeTab === 'dialogue' ? 'active' : ''}" data-tab="dialogue">全量台词剧本检索（${data.dialogue_index?.total_lines || 0}）</button>
    </div>
    <div id="m1-stage"></div>
  `;

  const stage = root.querySelector('#m1-stage');
  root.querySelectorAll('#m1-tabs .tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      activeTab = btn.dataset.tab;
      root.querySelectorAll('#m1-tabs .tab-btn').forEach(b => b.classList.toggle('active', b === btn));
      renderTab();
    });
  });

  function renderTab() {
    if (activeTab === 'graph') renderRelationshipGraph();
    else if (activeTab === 'spine') renderStorySpineAndEmotion();
    else if (activeTab === 'cards') renderCharacterCards();
    else renderDialogueExplorer();
  }

  /* ===================== TAB 1: FULL AVATAR RELATIONSHIP GRAPH ===================== */
  function renderRelationshipGraph() {
    const phaseObj = phases[activePhaseIdx] || { id: 'all', label: '全篇' };
    stage.innerHTML = `
      <div class="rel-toolbar">
        <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
          <span class="muted" style="font-size:12px;">阵营筛选：</span>
          <button class="btn-ghost fac-btn ${activeFaction === 'all' ? 'btn-primary' : ''}" data-fac="all">全势力 (${chars.length})</button>
          ${factions.map(f => `
            <button class="btn-ghost fac-btn ${activeFaction === f.id ? 'btn-primary' : ''}" data-fac="${escapeHtml(f.id)}">
              <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${escapeHtml(f.color)};margin-right:4px;"></span>${escapeHtml(f.name)}
            </button>
          `).join('')}
        </div>
        <div style="display:flex;align-items:center;gap:10px;">
          <span class="muted" style="font-size:12px;">剧情演变阶段：</span>
          <input id="phase-slider" type="range" min="0" max="${Math.max(0, phases.length - 1)}" value="${activePhaseIdx}" style="width:140px;accent-color:var(--accent);" />
          <span class="badge badge-accent" id="phase-label">${escapeHtml(phaseObj.label)}</span>
        </div>
      </div>

      <div class="rel-workspace">
        <div class="rel-canvas-wrap">
          <svg id="rel-svg" class="rel-svg" viewBox="0 0 1120 640"></svg>
          <div class="rel-controls">
            <button id="rel-zoom-in" title="放大">+</button>
            <button id="rel-zoom-out" title="缩小">−</button>
            <button id="rel-reset" title="重置视图">重置视图</button>
          </div>
          <div class="rel-legend">
            ${Object.entries(REL_CN).map(([k, v]) => `<span><i style="display:inline-block;width:10px;height:3px;background:${REL_COLORS[k]};vertical-align:middle;margin-right:4px;"></i>${v}</span>`).join('')}
          </div>
        </div>
        <div class="card char-detail-panel" id="rel-char-panel"></div>
      </div>
    `;

    stage.querySelectorAll('.fac-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        activeFaction = btn.dataset.fac;
        renderRelationshipGraph();
      });
    });

    const slider = stage.querySelector('#phase-slider');
    if (slider) {
      slider.addEventListener('input', () => {
        activePhaseIdx = Number(slider.value);
        stage.querySelector('#phase-label').textContent = phases[activePhaseIdx]?.label || '';
        drawGraphSvg();
        renderSelectedCharPanel();
      });
    }

    // Compute clean, strictly NON-OVERLAPPING faction-compartment layout
    const visibleChars = activeFaction === 'all' ? chars : chars.filter(c => c.faction_id === activeFaction);
    const visSet = new Set(visibleChars.map(c => c.id));
    const nodePos = new Map();

    const facBuckets = new Map();
    visibleChars.forEach(c => {
      if (!facBuckets.has(c.faction_id)) facBuckets.set(c.faction_id, []);
      facBuckets.get(c.faction_id).push(c);
    });
    const facKeys = [...facBuckets.keys()];

    // Check if authored graph_hint boxes are genuinely overlap-free; otherwise use deterministic compartment layout
    function hintsAreClean() {
      if (activeFaction !== 'all' || facKeys.length <= 1) return false;
      if (!visibleChars.every(c => c.graph_hint && Number.isFinite(c.graph_hint.x) && Number.isFinite(c.graph_hint.y))) return false;
      const boxes = facKeys.map(fk => {
        const pts = facBuckets.get(fk).map(c => c.graph_hint);
        return {
          minX: Math.min(...pts.map(p => p.x)) - 68, maxX: Math.max(...pts.map(p => p.x)) + 68,
          minY: Math.min(...pts.map(p => p.y)) - 64, maxY: Math.max(...pts.map(p => p.y)) + 68,
        };
      });
      for (let i = 0; i < boxes.length; i++) {
        for (let j = i + 1; j < boxes.length; j++) {
          const a = boxes[i], b = boxes[j];
          if (a.minX < b.maxX + 20 && a.maxX + 20 > b.minX && a.minY < b.maxY + 20 && a.maxY + 20 > b.minY) return false;
        }
      }
      return true;
    }

    if (hintsAreClean()) {
      visibleChars.forEach(c => nodePos.set(c.id, { x: c.graph_hint.x, y: c.graph_hint.y }));
    } else {
      // Arrange each faction as a clean internal grid compartment, with generous corridors between compartments
      const CELL_X = 148, CELL_Y = 128, PAD_X = 72, PAD_TOP = 68, PAD_BOT = 64, GAP_X = 88, GAP_Y = 82;
      const compMeta = facKeys.map(fk => {
        const list = facBuckets.get(fk);
        const cols = list.length <= 1 ? 1 : (list.length <= 4 ? 2 : (list.length <= 9 ? 3 : 4));
        const rows = Math.ceil(list.length / cols);
        const w = (cols - 1) * CELL_X + PAD_X * 2;
        const h = (rows - 1) * CELL_Y + PAD_TOP + PAD_BOT;
        const isCoreProtag = list.some(c => c.role_tier === 'protagonist') && list.length <= 2;
        return { fk, list, cols, rows, w, h, isCoreProtag };
      });

      if (compMeta.length === 1) {
        const m = compMeta[0];
        m.list.forEach((c, i) => {
          const col = i % m.cols, row = Math.floor(i / m.cols);
          nodePos.set(c.id, { x: col * CELL_X, y: row * CELL_Y });
        });
      } else {
        // Place core protagonist faction centered in a dedicated middle row/hub if present, else tidy multi-row grid
        const core = compMeta.find(m => m.isCoreProtag);
        const others = compMeta.filter(m => m !== core);
        const placeCompartment = (m, leftX, topY) => {
          const startX = leftX + PAD_X;
          const startY = topY + PAD_TOP;
          m.list.forEach((c, i) => {
            const row = Math.floor(i / m.cols);
            const rowItems = Math.min(m.cols, m.list.length - row * m.cols);
            const col = i % m.cols;
            const rowOffset = ((m.cols - rowItems) * CELL_X) / 2;
            nodePos.set(c.id, { x: startX + rowOffset + col * CELL_X, y: startY + row * CELL_Y });
          });
        };

        const topRow = others.slice(0, Math.ceil(others.length / 2));
        const botRow = others.slice(Math.ceil(others.length / 2));

        const topW = topRow.reduce((s, m) => s + m.w, 0) + Math.max(0, topRow.length - 1) * GAP_X;
        const botW = botRow.reduce((s, m) => s + m.w, 0) + Math.max(0, botRow.length - 1) * GAP_X;
        const maxRowW = Math.max(topW, botW, core ? core.w : 0);

        const topH = topRow.reduce((mx, m) => Math.max(mx, m.h), 0);
        let curX = (maxRowW - topW) / 2;
        topRow.forEach(m => {
          placeCompartment(m, curX, topH - m.h);
          curX += m.w + GAP_X;
        });

        let nextY = topH + GAP_Y;
        if (core) {
          placeCompartment(core, (maxRowW - core.w) / 2, nextY);
          nextY += core.h + GAP_Y;
        }

        curX = (maxRowW - botW) / 2;
        botRow.forEach(m => {
          placeCompartment(m, curX, nextY);
          curX += m.w + GAP_X;
        });
      }
    }

    let panX = 0, panY = 0, scale = 1;
    let draggingCanvas = false, dragNodeId = null, hoveredRelId = null, lastPt = { x: 0, y: 0 };
    const svg = stage.querySelector('#rel-svg');

    function fitGraphToViewport() {
      const pts = [...nodePos.values()];
      if (!pts.length) { panX = 0; panY = 0; scale = 1; return; }
      const minX = Math.min(...pts.map(p => p.x)) - 95;
      const maxX = Math.max(...pts.map(p => p.x)) + 95;
      const minY = Math.min(...pts.map(p => p.y)) - 85;
      const maxY = Math.max(...pts.map(p => p.y)) + 90;
      const gw = Math.max(200, maxX - minX);
      const gh = Math.max(200, maxY - minY);
      const pad = 28;
      scale = Math.min((1120 - pad * 2) / gw, (640 - pad * 2) / gh, 1.12);
      panX = (1120 - gw * scale) / 2 - minX * scale;
      panY = (640 - gh * scale) / 2 - minY * scale;
    }
    fitGraphToViewport();

    function resolveRelForPhase(r) {
      const pid = phases[activePhaseIdx]?.id;
      if (pid && Array.isArray(r.phases) && r.phases.length) {
        const hit = r.phases.find(p => p.phase_id === pid);
        if (hit) return { ...r, label: hit.label, relation_type: hit.relation_type || r.relation_type, note: hit.note || r.note };
      }
      return r;
    }

    function drawGraphSvg() {
      const visRels = rels
        .filter(r => visSet.has(r.from_id) && visSet.has(r.to_id))
        .map(resolveRelForPhase);

      const neighbors = new Set();
      if (selectedCharId) {
        neighbors.add(selectedCharId);
        visRels.forEach(r => {
          if (r.from_id === selectedCharId) neighbors.add(r.to_id);
          if (r.to_id === selectedCharId) neighbors.add(r.from_id);
        });
      }

      const defs = `
        <defs>
          ${Object.entries(REL_COLORS).map(([k, col]) => `
            <marker id="arr-${k}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="${col}" />
            </marker>
          `).join('')}
          ${visibleChars.map(c => `
            <clipPath id="clip-${escapeHtml(c.id)}">
              <circle cx="0" cy="0" r="28"></circle>
            </clipPath>
          `).join('')}
        </defs>
      `;

      // Faction soft background zones (cleanly padded around each compartment)
      const factionZones = facKeys.map(fk => {
        const pts = facBuckets.get(fk).map(c => nodePos.get(c.id));
        const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
        const minX = Math.min(...xs) - 66, maxX = Math.max(...xs) + 66;
        const minY = Math.min(...ys) - 60, maxY = Math.max(...ys) + 66;
        const f = factionMap[fk] || { name: fk, color: '#64748b' };
        return `
          <g class="faction-zone">
            <rect x="${minX}" y="${minY}" width="${maxX - minX}" height="${maxY - minY}" rx="18"
              fill="${escapeHtml(f.color)}" fill-opacity="0.07" stroke="${escapeHtml(f.color)}" stroke-opacity="0.34" stroke-width="1.5" stroke-dasharray="6 4" />
            <text x="${minX + 14}" y="${minY + 20}" fill="${escapeHtml(f.color)}" font-size="13" font-weight="800">${escapeHtml(f.name)}</text>
          </g>
        `;
      }).join('');

      // Curved edges: highlight selected character's edges cleanly with staggered label pills so labels never pile up
      const pairCount = new Map();
      const placedLabels = [];
      // Render dimmed edges first, highlighted edges on top so active pills stay crisp
      const orderedRels = visRels.slice().sort((a, b) => {
        const ha = (!selectedCharId || a.from_id === selectedCharId || a.to_id === selectedCharId || a.id === hoveredRelId) ? 1 : 0;
        const hb = (!selectedCharId || b.from_id === selectedCharId || b.to_id === selectedCharId || b.id === hoveredRelId) ? 1 : 0;
        return ha - hb;
      });
      const edgesHtml = orderedRels.map((r, rIdx) => {
        const p1 = nodePos.get(r.from_id);
        const p2 = nodePos.get(r.to_id);
        const pairKey = [r.from_id, r.to_id].sort().join('::');
        const idx = pairCount.get(pairKey) || 0;
        pairCount.set(pairKey, idx + 1);

        const dx = p2.x - p1.x, dy = p2.y - p1.y;
        const dist = Math.hypot(dx, dy) || 1;
        const nx = -dy / dist, ny = dx / dist;
        const bend = idx === 0 ? ((rIdx % 2 === 0 ? 1 : -1) * Math.min(36, dist * 0.08)) : (idx % 2 === 1 ? -42 : 50);
        const mx = (p1.x + p2.x) / 2 + nx * bend;
        const my = (p1.y + p2.y) / 2 + ny * bend;

        const sx = p1.x + (dx / dist) * 34, sy = p1.y + (dy / dist) * 34;
        const ex = p2.x - (dx / dist) * 34, ey = p2.y - (dy / dist) * 34;
        const col = REL_COLORS[r.relation_type] || '#94a3b8';
        const isHi = !selectedCharId || r.from_id === selectedCharId || r.to_id === selectedCharId || r.id === hoveredRelId;
        const op = isHi ? 0.96 : 0.14;
        const labelW = Math.max(54, r.label.length * 11.5 + 16);

        // Pick a non-overlapping point t along quadratic curve for the pill label
        let lx = 0.25 * sx + 0.5 * mx + 0.25 * ex;
        let ly = 0.25 * sy + 0.5 * my + 0.25 * ey;
        if (isHi) {
          for (const t of [0.5, 0.36, 0.64, 0.28, 0.72]) {
            const cx = (1 - t) * (1 - t) * sx + 2 * (1 - t) * t * mx + t * t * ex;
            const cy = (1 - t) * (1 - t) * sy + 2 * (1 - t) * t * my + t * t * ey;
            const clash = placedLabels.some(pl => Math.abs(pl.x - cx) < (pl.w + labelW) * 0.48 && Math.abs(pl.y - cy) < 23);
            if (!clash) { lx = cx; ly = cy; break; }
          }
          placedLabels.push({ x: lx, y: ly, w: labelW });
        }

        const showPill = isHi;
        return `
          <g class="rel-edge" opacity="${op}" data-rel="${escapeHtml(r.id)}" style="cursor:pointer;">
            <path d="M ${sx} ${sy} Q ${mx} ${my} ${ex} ${ey}" fill="none" stroke="${col}" stroke-width="${isHi ? 2.4 : 1.3}"
              marker-end="url(#arr-${r.relation_type in REL_COLORS ? r.relation_type : 'ally'})"
              ${r.bidirectional ? `marker-start="url(#arr-${r.relation_type in REL_COLORS ? r.relation_type : 'ally'})"` : ''} />
            ${showPill ? `
              <rect x="${lx - labelW / 2}" y="${ly - 11}" width="${labelW}" height="22" rx="11"
                fill="#0f1522" stroke="${col}" stroke-width="1.2" />
              <text x="${lx}" y="${ly + 4}" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="700">${escapeHtml(r.label)}</text>
            ` : ''}
          </g>
        `;
      }).join('');

      // Avatar Nodes
      const nodesHtml = visibleChars.map(c => {
        const p = nodePos.get(c.id);
        const f = factionMap[c.faction_id] || { color: '#f59e0b' };
        const isSel = c.id === selectedCharId;
        const isDim = selectedCharId && !neighbors.has(c.id);
        const initials = (c.name || '?').slice(0, 2);
        const imgUrl = c.avatar_url ? assetUrl(c.avatar_url) : '';
        const nameW = Math.max(82, c.name.length * 12 + 16);
        return `
          <g class="rel-node" data-cid="${escapeHtml(c.id)}" transform="translate(${p.x}, ${p.y})" opacity="${isDim ? 0.30 : 1}" style="cursor:pointer;">
            ${isSel ? `<circle cx="0" cy="0" r="36" fill="none" stroke="#f59e0b" stroke-width="3" stroke-dasharray="5 3" />` : ''}
            <circle cx="0" cy="0" r="30" fill="#1c222e" stroke="${escapeHtml(f.color)}" stroke-width="${isSel ? 3.5 : 2.5}" />
            ${imgUrl
              ? `<image href="${escapeHtml(imgUrl)}" x="-28" y="-28" width="56" height="56" preserveAspectRatio="xMidYMin slice" clip-path="url(#clip-${escapeHtml(c.id)})" />`
              : `<text x="0" y="6" text-anchor="middle" fill="#f8fafc" font-size="15" font-weight="700">${escapeHtml(initials)}</text>`}
            <rect x="${-nameW / 2}" y="34" width="${nameW}" height="21" rx="6" fill="rgba(15,18,24,0.92)" stroke="${isSel ? '#f59e0b' : 'rgba(255,255,255,0.18)'}" />
            <text x="0" y="48.5" text-anchor="middle" fill="#f8fafc" font-size="11.5" font-weight="700">${escapeHtml(c.name)}</text>
          </g>
        `;
      }).join('');

      svg.innerHTML = `${defs}<g id="rel-viewport" transform="translate(${panX},${panY}) scale(${scale})">${factionZones}${edgesHtml}${nodesHtml}</g>`;

      svg.querySelectorAll('.rel-node').forEach(g => {
        g.addEventListener('mousedown', e => {
          e.stopPropagation();
          dragNodeId = g.dataset.cid;
          selectedCharId = dragNodeId;
          lastPt = { x: e.clientX, y: e.clientY };
          drawGraphSvg();
          renderSelectedCharPanel();
        });
      });
      svg.querySelectorAll('.rel-edge').forEach(g => {
        g.addEventListener('mouseenter', () => { if (hoveredRelId !== g.dataset.rel) { hoveredRelId = g.dataset.rel; drawGraphSvg(); } });
        g.addEventListener('mouseleave', () => { if (hoveredRelId === g.dataset.rel) { hoveredRelId = null; drawGraphSvg(); } });
      });
    }

    svg.onmousedown = e => {
      draggingCanvas = true;
      lastPt = { x: e.clientX, y: e.clientY };
    };
    window.addEventListener('mousemove', onMouseMove);
    window.addEventListener('mouseup', onMouseUp);
    svg.addEventListener('wheel', e => {
      e.preventDefault();
      scale = Math.max(0.45, Math.min(2.4, scale * (e.deltaY < 0 ? 1.1 : 0.91)));
      drawGraphSvg();
    }, { passive: false });

    function onMouseMove(e) {
      if (!draggingCanvas && !dragNodeId) return;
      const rect = svg.getBoundingClientRect();
      const sx = 1120 / rect.width;
      const sy = 640 / rect.height;
      const dx = (e.clientX - lastPt.x) * sx;
      const dy = (e.clientY - lastPt.y) * sy;
      lastPt = { x: e.clientX, y: e.clientY };
      if (dragNodeId) {
        const p = nodePos.get(dragNodeId);
        if (p) { p.x += dx / scale; p.y += dy / scale; }
      } else {
        panX += dx; panY += dy;
      }
      drawGraphSvg();
    }
    function onMouseUp() { draggingCanvas = false; dragNodeId = null; }
    ctx.setCleanup(() => {
      window.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('mouseup', onMouseUp);
    });

    stage.querySelector('#rel-zoom-in').onclick = () => { scale = Math.min(2.4, scale * 1.18); drawGraphSvg(); };
    stage.querySelector('#rel-zoom-out').onclick = () => { scale = Math.max(0.45, scale * 0.84); drawGraphSvg(); };
    stage.querySelector('#rel-reset').onclick = () => { fitGraphToViewport(); drawGraphSvg(); };

    function renderSelectedCharPanel() {
      const panel = stage.querySelector('#rel-char-panel');
      const c = charMap[selectedCharId];
      if (!c) {
        panel.innerHTML = '<p class="muted">点击左侧任意人物头像，即可高亮其全部关系链并查看性格档案与台词。</p>';
        return;
      }
      const f = factionMap[c.faction_id] || { name: c.faction_id, color: '#94a3b8' };
      const myRels = rels
        .filter(r => r.from_id === c.id || r.to_id === c.id)
        .map(resolveRelForPhase);
      panel.innerHTML = `
        <div style="display:flex;gap:12px;align-items:center;margin-bottom:12px;">
          ${c.avatar_url
            ? `<img class="char-avatar-lg" src="${escapeHtml(assetUrl(c.avatar_url))}" alt="${escapeHtml(c.name)}" />`
            : `<div class="char-avatar-lg" style="display:grid;place-items:center;font-size:20px;font-weight:800;">${escapeHtml(c.name.slice(0, 2))}</div>`}
          <div>
            <h3 style="margin:0;">${escapeHtml(c.name)}</h3>
            <div style="margin-top:4px;display:flex;flex-wrap:wrap;gap:4px;">
              <span class="badge" style="border-color:${escapeHtml(f.color)};color:${escapeHtml(f.color)};">${escapeHtml(f.name)}</span>
              ${c.archetype ? `<span class="badge">${escapeHtml(c.archetype)}</span>` : ''}
            </div>
          </div>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:10px;">
          ${(c.personality_tags || []).map(t => `<span class="badge badge-accent">${escapeHtml(t)}</span>`).join('')}
        </div>
        <p style="margin:6px 0;"><strong>性格速写：</strong>${escapeHtml(c.personality_summary)}</p>
        ${c.motivation ? `<p style="margin:6px 0;"><strong>核心动机：</strong>${escapeHtml(c.motivation)}</p>` : ''}
        ${c.character_arc ? `<p style="margin:6px 0;"><strong>人物弧光：</strong>${escapeHtml(c.character_arc)}</p>` : ''}
        <hr style="border:none;border-top:1px solid var(--border);margin:12px 0;" />
        <div style="font-weight:700;margin-bottom:6px;">关联关系（${myRels.length} 条）</div>
        <div style="display:flex;flex-direction:column;gap:6px;margin-bottom:12px;">
          ${myRels.map(r => {
            const otherId = r.from_id === c.id ? r.to_id : r.from_id;
            const other = charMap[otherId];
            return `
              <div style="padding:7px 9px;background:var(--bg-soft);border-radius:7px;font-size:12.5px;border-left:3px solid ${REL_COLORS[r.relation_type] || '#94a3b8'};">
                <div><strong>${escapeHtml(r.label)}</strong> · <a href="#" class="jump-node" data-cid="${escapeHtml(otherId)}" style="color:var(--blue);text-decoration:none;">${escapeHtml(other?.name || otherId)}</a></div>
                ${r.note ? `<div class="muted" style="font-size:11.5px;margin-top:2px;">${escapeHtml(r.note)}</div>` : ''}
              </div>`;
          }).join('')}
        </div>
        <button id="btn-jump-char-lines" class="btn-primary" style="width:100%;">查看「${escapeHtml(c.name)}」全部台词</button>
      `;
      panel.querySelectorAll('.jump-node').forEach(a => {
        a.addEventListener('click', e => {
          e.preventDefault();
          selectedCharId = a.dataset.cid;
          drawGraphSvg();
          renderSelectedCharPanel();
        });
      });
      panel.querySelector('#btn-jump-char-lines').addEventListener('click', () => {
        dialogueFilterSpeaker = c.name;
        activeTab = 'dialogue';
        root.querySelectorAll('#m1-tabs .tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === 'dialogue'));
        renderTab();
      });
    }

    drawGraphSvg();
    renderSelectedCharPanel();
  }

  /* ===================== TAB 2: STORY SPINE + EMOTION CURVE + SIDEQUEST TOGGLE ===================== */
  function renderStorySpineAndEmotion() {
    const allBeats = (data.story_beats || []).slice().sort((a, b) => a.order - b.order);
    const filtered = allBeats.filter(b => {
      if (spineMode === 'main_only' && !b.is_main) return false;
      if (spineMode === 'side_only' && b.is_main) return false;
      if (spineCharFilter !== 'all' && !(b.involved_character_ids || []).includes(spineCharFilter)) return false;
      return true;
    });

    const w = Math.max(900, filtered.length * 95);
    const h = 250;
    const padL = 46, padR = 30, padT = 28, padB = 56;
    const plotW = w - padL - padR, plotH = h - padT - padB;
    const pts = filtered.map((b, i) => {
      const x = padL + (filtered.length <= 1 ? plotW / 2 : (plotW * i) / (filtered.length - 1));
      const y = padT + plotH * (1 - (b.emotion_score || 50) / 100);
      return { ...b, x, y };
    });
    const pathD = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');
    const areaD = pts.length ? `${pathD} L ${pts[pts.length - 1].x} ${padT + plotH} L ${pts[0].x} ${padT + plotH} Z` : '';

    stage.innerHTML = `
      ${ct.main_story_only_synopsis ? `
        <div class="card" style="border-left:4px solid var(--accent);">
          <h3 style="margin-bottom:6px;">主线纯净版梗概（砍掉全部支线后的完整故事骨架）</h3>
          <p style="margin:0;">${escapeHtml(ct.main_story_only_synopsis)}</p>
        </div>` : ''}

      <div class="card">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;">
          <h3 style="margin:0;">故事主轴 × 玩家情绪起伏曲线 × BGM 同步</h3>
          <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
            <button class="spine-mode-btn ${spineMode === 'main_only' ? 'btn-primary' : ''}" data-mode="main_only">仅看主线（剥离支线）</button>
            <button class="spine-mode-btn ${spineMode === 'all' ? 'btn-primary' : ''}" data-mode="all">主线 + 支线全景</button>
            <button class="spine-mode-btn ${spineMode === 'side_only' ? 'btn-primary' : ''}" data-mode="side_only">仅看支线</button>
            <select id="spine-char-sel" class="select-sm">
              <option value="all">全部角色视角</option>
              ${chars.map(c => `<option value="${escapeHtml(c.id)}" ${spineCharFilter === c.id ? 'selected' : ''}>${escapeHtml(c.name)}</option>`).join('')}
            </select>
          </div>
        </div>

        <div class="emotion-chart-wrap">
          <svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
            <defs>
              <linearGradient id="emoGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#f59e0b" stop-opacity="0.42" />
                <stop offset="100%" stop-color="#f59e0b" stop-opacity="0.02" />
              </linearGradient>
            </defs>
            ${[20, 40, 60, 80, 100].map(val => {
              const y = padT + plotH * (1 - val / 100);
              return `<line x1="${padL}" y1="${y}" x2="${w - padR}" y2="${y}" stroke="rgba(148,163,184,0.18)" stroke-dasharray="4 4" />
                      <text x="${padL - 8}" y="${y + 4}" text-anchor="end" fill="#94a3b8" font-size="10">${val}</text>`;
            }).join('')}
            ${areaD ? `<path d="${areaD}" fill="url(#emoGrad)" />` : ''}
            ${pathD ? `<path d="${pathD}" fill="none" stroke="#f59e0b" stroke-width="2.6" />` : ''}
            ${pts.map(p => `
              <g class="emo-pt" data-bid="${escapeHtml(p.id)}" style="cursor:pointer;">
                <circle cx="${p.x}" cy="${p.y}" r="${p.is_main ? 6.5 : 5}" fill="${p.is_main ? '#f59e0b' : '#38bdf8'}" stroke="#0f1218" stroke-width="2" />
                <text x="${p.x}" y="${p.y - 11}" text-anchor="middle" fill="#e2e8f0" font-size="10" font-weight="700">${p.emotion_score}</text>
                <text x="${p.x}" y="${padT + plotH + 16}" text-anchor="middle" fill="#cbd5e1" font-size="10">${escapeHtml(p.title.slice(0, 7))}</text>
                <text x="${p.x}" y="${padT + plotH + 31}" text-anchor="middle" fill="#94a3b8" font-size="9">${escapeHtml(p.beat_tag.slice(0, 7))}</text>
              </g>
            `).join('')}
          </svg>
        </div>
      </div>

      <div class="card">
        <h3>剧情节拍逐幕拆解（共 ${filtered.length} 个节点）</h3>
        ${filtered.map(b => `
          <div class="beat-card ${b.is_main ? '' : 'side'}" id="beat-${escapeHtml(b.id)}">
            <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;margin-bottom:5px;">
              <div>
                <span class="badge ${b.is_main ? 'badge-accent' : 'badge-blue'}">${b.is_main ? '主线' : '支线'}</span>
                <span class="badge">${escapeHtml(b.chapter)}</span>
                <span class="badge badge-purple">${escapeHtml(b.beat_tag)}</span>
                <strong style="margin-left:6px;font-size:14.5px;">${escapeHtml(b.title)}</strong>
              </div>
              <div style="display:flex;gap:6px;align-items:center;">
                <span class="badge badge-rose">情绪张力 ${b.emotion_score} · ${escapeHtml(b.emotion_tone || '')}</span>
                ${b.bgm_cue ? `<span class="badge badge-green">BGM: ${escapeHtml(b.bgm_cue)}</span>` : ''}
              </div>
            </div>
            <p style="margin:6px 0;line-height:1.7;">${escapeHtml(b.summary)}</p>
            ${b.emotional_intent ? `<div style="font-size:12.5px;padding:7px 10px;background:rgba(245,158,11,0.09);border-radius:6px;margin:6px 0;"><strong>节奏与情绪操盘拆解：</strong>${escapeHtml(b.emotional_intent)}</div>` : ''}
            ${b.reward_or_shift ? `<div class="muted" style="font-size:12px;margin:4px 0;"><strong>推进变化 / 玩法解锁：</strong>${escapeHtml(b.reward_or_shift)}</div>` : ''}
            <div style="margin-top:8px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px;">
              <div style="display:flex;flex-wrap:wrap;gap:5px;">${(b.involved_character_ids || []).map(cid => `<span class="badge">${escapeHtml(charMap[cid]?.name || cid)}</span>`).join('')}</div>
              ${b.location ? `<button class="btn-beat-script" data-bid="${escapeHtml(b.id)}" data-loc="${escapeHtml(b.location)}" data-chars="${escapeHtml((b.involved_character_ids || []).map(cid => charMap[cid]?.name || '').join(','))}" style="padding:4px 10px;font-size:11.5px;">展开本幕中文原声台词</button>` : ''}
            </div>
            <div class="beat-script-box" id="beat-script-${escapeHtml(b.id)}" style="display:none;margin-top:10px;padding:10px;background:var(--bg-card);border:1px solid var(--border);border-radius:8px;max-height:260px;overflow-y:auto;"></div>
          </div>
        `).join('')}
      </div>

      ${(data.side_quests || []).length && spineMode !== 'main_only' ? `
        <div class="card">
          <h3>支线任务专题清单（${data.side_quests.length} 项 · 开启「仅看主线」时自动剥离）</h3>
          <table class="data-table">
            <thead><tr><th>支线名</th><th>开放阶段</th><th>内容与叙事价值</th><th>奖励</th></tr></thead>
            <tbody>
              ${data.side_quests.map(sq => `
                <tr>
                  <td><strong>${escapeHtml(sq.title)}</strong>${sq.missable_window ? `<div class="muted" style="font-size:11px;">时限：${escapeHtml(sq.missable_window)}</div>` : ''}</td>
                  <td>${escapeHtml(sq.available_chapter)}</td>
                  <td>${escapeHtml(sq.summary)}${sq.narrative_value ? `<div class="muted" style="font-size:12px;">叙事价值：${escapeHtml(sq.narrative_value)}</div>` : ''}</td>
                  <td>${escapeHtml(sq.reward || '')}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>` : ''}
    `;

    stage.querySelectorAll('.spine-mode-btn').forEach(btn => {
      btn.addEventListener('click', () => { spineMode = btn.dataset.mode; renderStorySpineAndEmotion(); });
    });
    stage.querySelector('#spine-char-sel').addEventListener('change', e => {
      spineCharFilter = e.target.value; renderStorySpineAndEmotion();
    });
    stage.querySelectorAll('.emo-pt').forEach(g => {
      g.addEventListener('click', () => {
        const el = document.getElementById(`beat-${g.dataset.bid}`);
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      });
    });

    if (pendingBeatId) {
      const targetEl = document.getElementById(`beat-${pendingBeatId}`);
      pendingBeatId = null;
      if (targetEl) {
        setTimeout(() => {
          targetEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
          targetEl.style.boxShadow = '0 0 0 2px #f59e0b';
          setTimeout(() => { targetEl.style.boxShadow = ''; }, 1800);
        }, 60);
      }
    }

    // Inline original Chinese script loader per Story Beat!
    stage.querySelectorAll('.btn-beat-script').forEach(btn => {
      btn.addEventListener('click', async () => {
        const box = document.getElementById(`beat-script-${btn.dataset.bid}`);
        if (!box) return;
        if (box.style.display !== 'none') { box.style.display = 'none'; btn.textContent = '展开本幕中文原声台词'; return; }
        box.style.display = 'block';
        btn.textContent = '收起原声台词';
        box.innerHTML = '<div class="muted" style="font-size:12px;">正在检索对应场景的实解中文剧本...</div>';
        const chunks = data.dialogue_index?.chunks || [];
        const loc = btn.dataset.loc || '';
        const names = (btn.dataset.chars || '').split(',').filter(Boolean);
        // Pick best matching chunk(s) by location keyword
        const locWords = loc.replace(/[（）()·→\s]/g, ' ').split(' ').filter(w => w.length >= 2);
        let matchChunks = chunks.filter(ch => locWords.some(w => ch.title.includes(w.slice(0, 3))));
        if (!matchChunks.length) matchChunks = chunks.slice(0, 3);
        const picked = [];
        for (const ch of matchChunks.slice(0, 2)) {
          let rows = loadedChunks.get(ch.id);
          if (!rows) { rows = await fetchGameJson(ch.file); loadedChunks.set(ch.id, rows); }
          for (const r of rows) {
            if (!names.length || names.some(n => (r.speaker || '').includes(n) || (r.text || '').includes(n))) {
              picked.push({ ...r, _ch: ch.title });
            }
          }
        }
        const finalRows = (picked.length ? picked : []).slice(0, 30);
        if (!finalRows.length) {
          box.innerHTML = '<div class="muted" style="font-size:12px;">该场景以纯动作探索/过场演出为主，可切换至「全量台词剧本检索」页签搜索全作 3,784 句对白。</div>';
          return;
        }
        box.innerHTML = `<div class="muted" style="font-size:11.5px;margin-bottom:6px;">匹配自实解中文脚本（展示前 ${finalRows.length} 句）：</div>` + finalRows.map(r => `
          <div style="display:flex;gap:8px;padding:5px 0;border-bottom:1px solid var(--border);font-size:12.5px;">
            <strong style="color:var(--accent);min-width:74px;">${escapeHtml(r.speaker)}</strong>
            <span style="white-space:pre-wrap;">${escapeHtml(r.text)}</span>
          </div>
        `).join('');
      });
    });
  }

  /* ===================== TAB 3: CHARACTER PERSONALITY & ARC CARDS ===================== */
  function renderCharacterCards() {
    stage.innerHTML = `
      <div class="grid-auto">
        ${chars.map(c => {
          const f = factionMap[c.faction_id] || { name: c.faction_id, color: '#94a3b8' };
          return `
            <div class="card" style="margin-bottom:0;display:flex;flex-direction:column;gap:8px;">
              <div style="display:flex;gap:12px;align-items:center;">
                ${c.avatar_url
                  ? `<img class="char-avatar-lg" style="cursor:pointer;" src="${escapeHtml(assetUrl(c.avatar_url))}" alt="${escapeHtml(c.name)}" data-zoom="${escapeHtml(assetUrl(c.avatar_url))}" />`
                  : `<div class="char-avatar-lg" style="display:grid;place-items:center;font-size:18px;font-weight:800;">${escapeHtml(c.name.slice(0, 2))}</div>`}
                <div>
                  <h3 style="margin:0;">${escapeHtml(c.name)}</h3>
                  <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px;">
                    <span class="badge" style="color:${escapeHtml(f.color)};border-color:${escapeHtml(f.color)};">${escapeHtml(f.name)}</span>
                    ${c.archetype ? `<span class="badge">${escapeHtml(c.archetype)}</span>` : ''}
                  </div>
                </div>
              </div>
              ${(c.portrait_urls || []).length > 1 ? `
                <div style="display:flex;gap:5px;overflow-x:auto;padding:2px 0;">
                  ${c.portrait_urls.map((pu, pi) => `<img src="${escapeHtml(assetUrl(pu))}" data-swap-card="${escapeHtml(c.id)}" data-src="${escapeHtml(assetUrl(pu))}" title="表情差分 ${pi + 1}" style="width:36px;height:36px;border-radius:6px;object-fit:cover;cursor:pointer;border:1px solid var(--border);background:var(--bg-soft);" />`).join('')}
                </div>` : ''}
              <div style="display:flex;flex-wrap:wrap;gap:4px;">
                ${(c.personality_tags || []).map(t => `<span class="badge badge-accent">${escapeHtml(t)}</span>`).join('')}
              </div>
              <div style="font-size:13px;">${escapeHtml(c.personality_summary)}</div>
              ${c.motivation ? `<div class="muted" style="font-size:12px;"><strong>动机：</strong>${escapeHtml(c.motivation)}</div>` : ''}
              ${c.character_arc ? `<div class="muted" style="font-size:12px;"><strong>弧光：</strong>${escapeHtml(c.character_arc)}</div>` : ''}
              ${(c.signature_quotes || []).length ? `<blockquote style="margin:4px 0;padding:6px 10px;border-left:3px solid var(--accent);background:var(--bg-soft);font-size:12px;border-radius:4px;">“${escapeHtml(c.signature_quotes[0])}”</blockquote>` : ''}
              <div style="margin-top:auto;display:flex;gap:6px;padding-top:6px;">
                <button class="btn-card-rel" data-cid="${escapeHtml(c.id)}" style="flex:1;">在关系图定位</button>
                <button class="btn-primary btn-card-lines" data-name="${escapeHtml(c.name)}" style="flex:1;">全部台词</button>
              </div>
            </div>`;
        }).join('')}
      </div>
    `;

    stage.querySelectorAll('img[data-zoom]').forEach(img => {
      img.addEventListener('click', () => openLightbox(img.dataset.zoom, img.alt));
    });
    stage.querySelectorAll('img[data-swap-card]').forEach(th => {
      th.addEventListener('click', () => {
        const card = th.closest('.card');
        const mainImg = card?.querySelector('.char-avatar-lg');
        if (mainImg) { mainImg.src = th.dataset.src; mainImg.dataset.zoom = th.dataset.src; }
      });
    });
    stage.querySelectorAll('.btn-card-rel').forEach(btn => {
      btn.addEventListener('click', () => {
        selectedCharId = btn.dataset.cid;
        activeTab = 'graph';
        root.querySelectorAll('#m1-tabs .tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === 'graph'));
        renderTab();
      });
    });
    stage.querySelectorAll('.btn-card-lines').forEach(btn => {
      btn.addEventListener('click', () => {
        dialogueFilterSpeaker = btn.dataset.name;
        activeTab = 'dialogue';
        root.querySelectorAll('#m1-tabs .tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === 'dialogue'));
        renderTab();
      });
    });
  }

  /* ===================== TAB 4: CHUNKED FULL-DIALOGUE SEARCH ENGINE ===================== */
  async function renderDialogueExplorer() {
    const chunks = data.dialogue_index?.chunks || [];
    let activeChunkId = chunks[0]?.id || 'all';

    stage.innerHTML = `
      <div class="card">
        <div class="dialogue-toolbar">
          <input id="dlg-search" class="input-text" type="text" placeholder="全文检索任意台词关键词、角色名或场景..." value="${escapeHtml(dialogueQuery)}" />
          <select id="dlg-chunk" class="select-sm">
            <option value="all">全部章节/场景（跨分片检索）</option>
            ${chunks.map(ch => `<option value="${escapeHtml(ch.id)}" ${ch.id === activeChunkId ? 'selected' : ''}>${escapeHtml(ch.title)} (${ch.line_count}句)</option>`).join('')}
          </select>
          <select id="dlg-speaker" class="select-sm">
            <option value="all">全部说话人</option>
            ${chars.map(c => `<option value="${escapeHtml(c.name)}" ${dialogueFilterSpeaker === c.name ? 'selected' : ''}>${escapeHtml(c.name)}</option>`).join('')}
          </select>
          <label style="display:flex;align-items:center;gap:5px;font-size:12.5px;cursor:pointer;">
            <input id="dlg-hide-town" type="checkbox" ${dialogueHideTown ? 'checked' : ''} /> 隐藏普通城镇闲聊
          </label>
        </div>
        <div id="dlg-status" class="muted" style="font-size:12px;margin-bottom:8px;">正在加载台词分片...</div>
        <div id="dlg-list" class="dialogue-list"></div>
      </div>
    `;

    // If navigated from a specific character card, search across all chunks automatically
    if (dialogueFilterSpeaker !== 'all') {
      activeChunkId = 'all';
      stage.querySelector('#dlg-chunk').value = 'all';
    }

    async function ensureChunk(ch) {
      if (loadedChunks.has(ch.id)) return loadedChunks.get(ch.id);
      const arr = await fetchGameJson(ch.file);
      loadedChunks.set(ch.id, arr);
      return arr;
    }

    async function refreshLines() {
      const statusEl = stage.querySelector('#dlg-status');
      const listEl = stage.querySelector('#dlg-list');
      const targetChunks = activeChunkId === 'all' ? chunks : chunks.filter(c => c.id === activeChunkId);
      const allLines = [];
      for (const ch of targetChunks) {
        const rows = await ensureChunk(ch);
        for (const r of rows) allLines.push({ ...r, _chunkTitle: ch.title });
      }
      const q = dialogueQuery.trim().toLowerCase();
      const hits = allLines.filter(row => {
        if (dialogueHideTown && row.is_town_chatter) return false;
        if (dialogueFilterSpeaker !== 'all') {
          const sp = (row.speaker || '').toLowerCase();
          if (!sp.includes(dialogueFilterSpeaker.toLowerCase())) return false;
        }
        if (q) {
          const blob = `${row.speaker || ''} ${row.scene || ''} ${row.text || ''}`.toLowerCase();
          if (!blob.includes(q)) return false;
        }
        return true;
      });

      const capped = hits.slice(0, 250);
      statusEl.textContent = `命中 ${hits.length} 句台词${hits.length > 250 ? '（展示前 250 条，输入关键词可进一步精确筛选）' : ''}`;
      if (!capped.length) {
        listEl.innerHTML = '<div class="muted" style="padding:24px;text-align:center;">未匹配到台词，请清空筛选或更换关键词。</div>';
        return;
      }
      listEl.innerHTML = capped.map(row => `
        <div class="dialogue-row">
          <div class="dialogue-speaker">${escapeHtml(row.speaker || '旁白/系统')}</div>
          <div style="flex:1;">
            <div style="font-size:13.5px;white-space:pre-wrap;">${escapeHtml(row.text)}</div>
            <div class="muted" style="font-size:11px;margin-top:3px;">${escapeHtml(row.scene || row._chunkTitle)}${row.is_town_chatter ? ' · 城镇动态对话' : ' · 剧情演出'}</div>
          </div>
        </div>
      `).join('');
    }

    stage.querySelector('#dlg-search').addEventListener('input', e => {
      dialogueQuery = e.target.value;
      if (dialogueQuery.trim().length >= 2 && activeChunkId !== 'all') {
        activeChunkId = 'all';
        stage.querySelector('#dlg-chunk').value = 'all';
      }
      refreshLines();
    });
    stage.querySelector('#dlg-chunk').addEventListener('change', e => { activeChunkId = e.target.value; refreshLines(); });
    stage.querySelector('#dlg-speaker').addEventListener('change', e => { dialogueFilterSpeaker = e.target.value; refreshLines(); });
    stage.querySelector('#dlg-hide-town').addEventListener('change', e => { dialogueHideTown = e.target.checked; refreshLines(); });

    await refreshLines();
  }

  renderTab();
}
