/**
 * 藏戏面具 AR —— 静态站点服务
 *
 * 部署沙箱注入 PORT 环境变量，进程必须监听该端口并绑定 0.0.0.0，
 * 否则反向代理无法访问，表现为"服务启动失败 / 端口未监听"。
 */
const http = require("http");
const fs = require("fs");
const path = require("path");

const PORT = parseInt(process.env.PORT || "3000", 10);
const ROOT = __dirname;

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".webmanifest": "application/manifest+json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
  ".mp3": "audio/mpeg",
  ".m4a": "audio/mp4",
  ".wav": "audio/wav",
  ".mp4": "video/mp4",
  ".mind": "application/octet-stream",
  ".bin": "application/octet-stream"
};

const server = http.createServer((req, res) => {
  let rel;
  try {
    rel = decodeURIComponent(new URL(req.url, "http://localhost").pathname);
  } catch (e) {
    rel = "/";
  }
  if (rel === "/" || rel === "") rel = "/index.html";

  // 防目录穿越：解析后必须仍在 ROOT 内
  const filePath = path.join(ROOT, rel);
  if (!path.resolve(filePath).startsWith(path.resolve(ROOT))) {
    res.writeHead(403); res.end("Forbidden"); return;
  }

  fs.stat(filePath, (err, st) => {
    if (err || !st.isFile()) {
      res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("Not Found: " + rel);
      return;
    }
    const type = MIME[path.extname(filePath).toLowerCase()] || "application/octet-stream";
    const headers = {
      "Content-Type": type,
      "Content-Length": st.size,
      // 识别图与库文件体积大，缓存久一点；页面本身不缓存
      "Cache-Control": rel.endsWith(".html") ? "no-store, no-cache, must-revalidate" : "public, max-age=86400",
      "Access-Control-Allow-Origin": "*"
    };
    res.writeHead(200, headers);
    fs.createReadStream(filePath).pipe(res);
  });
});

server.listen(PORT, "0.0.0.0", () => {
  console.log("mask-ar static server listening on 0.0.0.0:" + PORT);
});

server.on("error", (e) => {
  console.error("server error:", e && e.message);
  process.exit(1);
});
