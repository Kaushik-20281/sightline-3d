from __future__ import annotations

TWIN_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Sightline 3D // Spatial Vision Digital Twin</title>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
  <style>
    body { background:#0d1117; color:#e6edf3; font-family:ui-monospace,Consolas,monospace; margin:0; padding:20px; }
    h1 { color:#00ff41; margin:0 0 4px; font-size:22px; }
    .sub { color:#8b949e; font-size:13px; margin-bottom:16px; }
    .bar { display:flex; gap:10px; flex-wrap:wrap; background:#161b22; border:1px solid #30363d; padding:12px; border-radius:8px; margin-bottom:16px; align-items:center; }
    button, select, input { background:#21262d; color:#e6edf3; border:1px solid #30363d; padding:7px 11px; border-radius:6px; font-family:inherit; }
    button.primary { background:#00ff41; color:#0d1117; font-weight:700; cursor:pointer; }
    .grid { display:grid; grid-template-columns:1.4fr 1fr; gap:16px; }
    .card { background:#161b22; border:1px solid #30363d; border-radius:8px; padding:14px; }
    #viewport { width:100%; height:360px; background:#090d12; border:1px solid #30363d; border-radius:6px; overflow:hidden; }
    .NOMINAL { color:#00ff41; } .ELEVATED { color:#d29922; } .CRITICAL { color:#ff7b72; font-weight:700; }
    table { width:100%; border-collapse:collapse; font-size:12px; }
    th, td { border-bottom:1px solid #30363d; padding:6px; text-align:left; }
  </style>
</head>
<body>
  <h1>>_ Sightline 3D — Spatial Vision Digital Twin</h1>
  <div class="sub">2D Camera Homography → 4D Kalman Tracking → 30s Congestion Forecast → Dynamic Dijkstra Routing</div>
  <div class="bar">
    <select id="venue">
      <option value="metro_concourse">Central Metro Interchange Concourse</option>
      <option value="stadium_exit">Arena Lower Bowl & Gate Plaza</option>
    </select>
    <label><input type="checkbox" id="surge" /> Simulate Crowd Surge</label>
    <button class="primary" onclick="stepTwin()">Step Live Frame</button>
    <input id="user" placeholder="commander-demo" size="16" />
    <input id="pass" type="password" placeholder="password" size="14" />
    <button onclick="login()">Sign In</button>
    <span id="authInfo" style="color:#8b949e;font-size:12px;">Observer Mode</span>
  </div>
  <div class="grid">
    <div class="card">
      <div id="kpi" style="margin-bottom:10px;font-size:13px;color:#00ff41;"></div>
      <div id="viewport"></div>
      <h4 style="color:#00ff41;margin:12px 0 6px;">Dynamic Evacuation Routes (Dijkstra vs. Static)</h4>
      <div id="routes" style="font-size:12px;"></div>
    </div>
    <div class="card">
      <h3 style="margin-top:0;color:#00ff41;">Zone Density & Gate FSM</h3>
      <table>
        <thead><tr><th>Zone</th><th>Now / 30s</th><th>Alert</th><th>Gate Control</th></tr></thead>
        <tbody id="zones"></tbody>
      </table>
      <h4 style="color:#00ff41;margin:14px 0 6px;">Gate Control Audit Log</h4>
      <pre id="audit" style="font-size:11px;color:#8b949e;max-height:140px;overflow:auto;"></pre>
    </div>
  </div>
<script>
let token = "";
let scene, camera, renderer, agentGroup, zoneGroup;

function init3D() {
  const el = document.getElementById('viewport');
  if (!window.THREE) {
    el.innerHTML = '<canvas id="fallback2d" width="640" height="360"></canvas>';
    return;
  }
  scene = new THREE.Scene();
  scene.background = new THREE.Color(0x090d12);
  camera = new THREE.PerspectiveCamera(48, el.clientWidth / el.clientHeight, 0.1, 200);
  camera.position.set(0, 34, 36);
  camera.lookAt(0, 0, 14);
  renderer = new THREE.WebGLRenderer({antialias:true});
  renderer.setSize(el.clientWidth, el.clientHeight);
  el.appendChild(renderer.domElement);
  const grid = new THREE.GridHelper(50, 25, 0x00ff41, 0x1f2937);
  grid.position.set(0, 0, 15);
  scene.add(grid);
  agentGroup = new THREE.Group();
  zoneGroup = new THREE.Group();
  scene.add(agentGroup, zoneGroup);
}

async function login() {
  const res = await fetch('/api/auth', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({username:document.getElementById('user').value, password:document.getElementById('pass').value})
  });
  const d = await res.json();
  document.getElementById('authInfo').textContent = res.ok ? ('Role: ' + d.role) : 'Login failed';
  if (res.ok) token = d.token;
}

async function setGate(zoneId, status) {
  await fetch('/api/gate', {
    method:'POST',
    headers:{'Content-Type':'application/json', 'Authorization':'Bearer ' + token},
    body: JSON.stringify({zone_id: zoneId, status})
  });
  stepTwin();
}

async function stepTwin() {
  const venue = document.getElementById('venue').value;
  const surge = document.getElementById('surge').checked ? '1' : '0';
  const res = await fetch(`/api/frame?venue=${venue}&surge=${surge}`);
  const d = await res.json();
  document.getElementById('kpi').textContent =
    `Frame #${d.frame_index} | Tracked: ${d.total_entities} | Critical Zones: ${d.critical_zones} | Clearance: ${d.avg_clearance_seconds}s vs ${d.baseline_clearance_seconds}s (-${d.clearance_gain_pct}%) | ${d.latency_ms} ms`;

  const tbody = document.getElementById('zones');
  tbody.innerHTML = '';
  d.zones.forEach(z => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${z.zone_id}</td><td>${z.current_count} / ${z.predicted_count_30s}</td><td class="${z.alert}">${z.alert}</td>`;
    const td = document.createElement('td');
    ['OPEN','RESTRICTED','LOCKED'].forEach(st => {
      const b = document.createElement('button');
      b.textContent = st[0];
      b.title = 'Set ' + st;
      if (z.gate_status === st) b.style.borderColor = '#00ff41';
      b.onclick = () => setGate(z.zone_id, st);
      td.appendChild(b);
    });
    tr.appendChild(td);
    tbody.appendChild(tr);
  });

  const rBox = document.getElementById('routes');
  rBox.innerHTML = '';
  d.routes.forEach(r => {
    const div = document.createElement('div');
    div.textContent = `${r.from_zone} -> ${r.waypoints.join(' -> ')} (${r.estimated_seconds}s vs static ${r.baseline_seconds}s)`;
    rBox.appendChild(div);
  });

  document.getElementById('audit').textContent = JSON.stringify(d.audit_log, null, 2);

  if (scene && agentGroup && zoneGroup) {
    while (agentGroup.children.length) agentGroup.remove(agentGroup.children[0]);
    while (zoneGroup.children.length) zoneGroup.remove(zoneGroup.children[0]);
    const agentGeo = new THREE.CylinderGeometry(0.35, 0.35, 1.6, 8);
    const agentMat = new THREE.MeshBasicMaterial({color: 0x00ff41});
    d.entities.forEach(e => {
      const m = new THREE.Mesh(agentGeo, agentMat);
      m.position.set(e.x, 0.8, e.z);
      agentGroup.add(m);
    });
    d.node_coords.forEach(n => {
      const color = n.alert === 'CRITICAL' ? 0xff4444 : (n.alert === 'ELEVATED' ? 0xd29922 : 0x1f6feb);
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(1.4, 2.2, 24),
        new THREE.MeshBasicMaterial({color, side: THREE.DoubleSide})
      );
      ring.rotation.x = -Math.PI / 2;
      ring.position.set(n.x, 0.05, n.z);
      zoneGroup.add(ring);
    });
    renderer.render(scene, camera);
  }
}

init3D();
stepTwin();
</script>
</body>
</html>
"""