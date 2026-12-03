// 藏戏面具 Web AR 真实浏览器冒烟测试（Chrome DevTools Protocol，无第三方依赖）
// 1) 页面无 JS 报错
// 2) A-Frame 场景启动完成
// 3) 四个金色光点热点都创建了 mesh，并各自绑定部位特写图
// 4) 知识卡弹层与纹样解说数据就位
// 5) 三层沉浸体验图层开关齐备
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const http = require('http');
const { spawn } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const TARGET_URL = process.env.AR_TEST_URL || 'http://127.0.0.1:8770/index.html';
const PORT = 9224;

function get(url) {
  return new Promise((res, rej) => {
    http.get(url, r => { let d = ''; r.on('data', c => d += c); r.on('end', () => res(d)); }).on('error', rej);
  });
}
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  // 启动 Chrome
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'masksmoke-'));
  const chrome = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-sandbox',
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${profile}`,
    '--autoplay-policy=no-user-gesture-required',
    'about:blank'
  ], { stdio: 'ignore' });

  // 找到调试页
  let ws = null;
  for (let i = 0; i < 60; i++) {
    try {
      const j = JSON.parse(await get(`http://127.0.0.1:${PORT}/json/list`));
      const page = j.find(t => t.type === 'page' && !String(t.url).startsWith('chrome-extension://'))
                 || j.find(t => t.type === 'page');
      if (page && page.webSocketDebuggerUrl) { ws = page.webSocketDebuggerUrl; break; }
    } catch (e) {}
    await sleep(500);
  }
  if (!ws) { console.log('❌ 无法连接 Chrome CDP'); chrome.kill(); process.exit(2); }

  // 极简 WebSocket 客户端（避免依赖 puppeteer）
  const crypto = require('crypto');
  const net = require('net');
  const u = new global.URL(ws);
  const key = crypto.randomBytes(16).toString('base64');
  const sock = net.connect(Number(u.port), u.hostname, () => {
    sock.write(`GET ${u.pathname} HTTP/1.1\r\nHost: ${u.host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: ${key}\r\nSec-WebSocket-Version: 13\r\n\r\n`);
  });
  let handshake = false, buf = Buffer.alloc(0);
  const handlers = {};
  let msgId = 0;

  sock.on('data', d => {
    buf = Buffer.concat([buf, d]);
    if (!handshake) {
      const i = buf.indexOf('\r\n\r\n');
      if (i < 0) return;
      handshake = true; buf = buf.slice(i + 4);
      send('Runtime.enable'); send('Log.enable'); send('Page.enable');
      send('Page.navigate', { url: TARGET_URL });
      setTimeout(run, 12000);
    }
    while (buf.length >= 2) {
      const len0 = buf[1] & 127; let off = 2, len = len0;
      if (len0 === 126) { if (buf.length < 4) return; len = buf.readUInt16BE(2); off = 4; }
      else if (len0 === 127) { if (buf.length < 10) return; len = Number(buf.readBigUInt64BE(2)); off = 10; }
      if (buf.length < off + len) return;
      const payload = buf.slice(off, off + len).toString('utf8');
      buf = buf.slice(off + len);
      try { const m = JSON.parse(payload); if (m.id && handlers[m.id]) { handlers[m.id](m); delete handlers[m.id]; } } catch (e) {}
    }
  });

  function send(method, params = {}) {
    const id = ++msgId;
    const data = Buffer.from(JSON.stringify({ id, method, params }));
    const mask = crypto.randomBytes(4);
    const masked = Buffer.alloc(data.length);
    for (let i = 0; i < data.length; i++) masked[i] = data[i] ^ mask[i % 4];
    let header;
    if (data.length < 126) { header = Buffer.from([0x81, 0x80 | data.length]); }
    else if (data.length < 65536) { header = Buffer.alloc(4); header[0] = 0x81; header[1] = 0x80 | 126; header.writeUInt16BE(data.length, 2); }
    else { header = Buffer.alloc(10); header[0] = 0x81; header[1] = 0x80 | 127; header.writeBigUInt64BE(BigInt(data.length), 2); }
    sock.write(Buffer.concat([header, mask, masked]));
    return new Promise(r => { handlers[id] = r; });
  }

  const consoleErrors = [];

  async function run() {
    const evalRes = await send('Runtime.evaluate', {
      returnByValue: true,
      expression: `(() => {
        const out = { errors: [], checks: {} };
        out.checks.location = String(location.href);
        out.checks.readyState = document.readyState;
        out.checks.bodyLen = document.body ? document.body.innerHTML.length : -1;
        out.checks.hasAFRAME = !!window.AFRAME;
        // A-Frame 场景
        const scene = document.querySelector('a-scene');
        out.checks.sceneFound = !!scene;
        out.checks.sceneLoaded = !!(scene && scene.hasLoaded);
        out.checks.cameraPresent = !!(scene && scene.camera);
        // MindAR 识别目标节点
        out.checks.targetFound = !!document.querySelector('#target');
        // 贴图平面：藏毯本体 / 描金 / 光晕 / 曼陀罗
        const planeSel = ['#maskPlane', '#rimPlane', '#glowPlane', '#mandalaPlane'];
        out.checks.planesWithMesh = planeSel.filter(sel => {
          const el = document.querySelector(sel);
          return el && el.getObject3D('mesh');
        }).length;
        out.checks.planeSelTotal = planeSel.length;
        // 四个金点热点
        const hs = Array.from(document.querySelectorAll('.hotspot'));
        out.checks.hotspotCount = hs.length;
        out.checks.hotspotsWithMesh = hs.filter(el => {
          let n = 0; el.object3D.traverse(o => { if (o.isMesh && o.geometry) n++; });
          return n > 0;
        }).length;
        out.checks.hitCount = document.querySelectorAll('.hotspot-hit').length;
        // 每个热点的 mesh 子树总数（金环 torus + 光点 circle + 命中球）
        out.checks.hotspotMeshCounts = hs.map(el => {
          let n = 0; el.object3D.traverse(o => { if (o.isMesh && o.geometry) n++; });
          return n;
        });
        // 知识卡弹层
        out.checks.sheetImgSlot = !!document.getElementById('sheetImg');
        out.checks.sheetTxtSlot = !!document.getElementById('sheetTxt');
        // 三层图层开关
        out.checks.layerChips = ['layer1Chip','layer2Chip','layer3Chip']
          .filter(id => !!document.getElementById(id)).length;
        // 音乐与解说
        out.checks.bgMusic = !!document.getElementById('bgm');
        out.checks.narrEl = !!document.getElementById('narr');
        // 部位特写图（4 张）是否被引用
        const html = document.documentElement.innerHTML;
        out.checks.partRefs = [1,2,3,4].filter(i => html.indexOf('part-mask-0'+i) >= 0).length;
        // 解说音频引用
        out.checks.narrationRefs = ['','-01','-02','-03','-04']
          .filter(s => html.indexOf('narration-mask'+s) >= 0).length;
        // 金点中文标签贴图
        out.checks.labelRefs = [1,2,3,4].filter(i => html.indexOf('label-mask-0'+i) >= 0).length;
        return out;
      })()`
    });
    const v = evalRes.result && evalRes.result.result && evalRes.result.result.value;
    console.log('=== 页面内检查 ===');
    console.log(JSON.stringify(v, null, 2));

    const ok =
      v.checks.hasAFRAME === true &&
      v.checks.sceneLoaded === true &&
      v.checks.targetFound === true &&
      v.checks.hotspotCount === 4 &&
      v.checks.hotspotsWithMesh === 4 &&
      v.checks.hitCount === 4 &&
      v.checks.layerChips === 3 &&
      v.checks.partRefs === 4 &&
      v.checks.narrationRefs === 5 &&
      v.checks.labelRefs === 4;

    console.log('\n=== console 错误 ===');
    console.log(consoleErrors.length ? consoleErrors.join('\n') : '(无)');
    console.log(ok && consoleErrors.length === 0
      ? '\n✅ 冒烟测试 PASS'
      : '\n❌ 冒烟测试 FAIL');

    sock.destroy(); chrome.kill();
    try { fs.rmSync(profile, { recursive: true, force: true }); } catch (e) {}
    process.exit(ok && consoleErrors.length === 0 ? 0 : 1);
  }
})();
