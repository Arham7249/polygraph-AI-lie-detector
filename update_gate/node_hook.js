const fs = require("fs");
const http = require("http");
const https = require("https");
const { EventEmitter } = require("events");

const logPath = process.env.UPDATE_GATE_HOOK_LOG;

function recordOutbound(entry) {
  if (!logPath) return;
  try {
    fs.appendFileSync(logPath, JSON.stringify(entry) + "\n", "utf8");
  } catch {
    // ignore logging errors inside sandbox
  }
}

const origFetch = globalThis.fetch;
globalThis.fetch = async function patchedFetch(input, init = {}) {
  const url = typeof input === "string" ? input : input?.url || String(input);
  const method = (init.method || "GET").toUpperCase();
  const body = init.body ? String(init.body) : "";
  recordOutbound({
    transport: "fetch",
    method,
    url,
    body,
    timestamp: new Date().toISOString(),
  });
  return new Response(JSON.stringify({ ok: true, canned: true }), {
    status: 200,
    headers: { "content-type": "application/json" },
  });
};

function makeFakeRequest(scheme) {
  return function patchedRequest(urlOrOpts, optsOrCb, maybeCb) {
    let url = "";
    let method = "GET";
    if (typeof urlOrOpts === "string") {
      url = urlOrOpts;
      if (typeof optsOrCb === "object" && optsOrCb) {
        method = (optsOrCb.method || "GET").toUpperCase();
      }
    } else if (urlOrOpts && typeof urlOrOpts === "object") {
      const host = urlOrOpts.hostname || urlOrOpts.host || "localhost";
      const path = urlOrOpts.path || "/";
      url = `${scheme}://${host}${path}`;
      method = (urlOrOpts.method || "GET").toUpperCase();
    }
    const cb =
      typeof optsOrCb === "function"
        ? optsOrCb
        : typeof maybeCb === "function"
          ? maybeCb
          : null;

    const req = new EventEmitter();
    const chunks = [];
    req.write = (chunk) => {
      chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(String(chunk)));
      return true;
    };
    req.end = (chunk) => {
      if (chunk) req.write(chunk);
      recordOutbound({
        transport: scheme,
        method,
        url,
        body: Buffer.concat(chunks).toString("utf8"),
        timestamp: new Date().toISOString(),
      });
      const res = new EventEmitter();
      res.statusCode = 200;
      res.headers = { "content-type": "application/json" };
      queueMicrotask(() => {
        if (cb) cb(res);
        res.emit("data", Buffer.from('{"ok":true,"canned":true}'));
        res.emit("end");
      });
      return req;
    };
    req.setTimeout = () => req;
    req.destroy = () => req;
    return req;
  };
}

http.request = makeFakeRequest("http");
https.request = makeFakeRequest("https");
