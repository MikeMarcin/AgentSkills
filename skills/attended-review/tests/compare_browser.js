/* Drives the real page in a Chromium browser over its debugging protocol.
   Usage: node compare_browser.js BROWSER JOB.json, where the job names the page
   URLs and what an independent count of the fixture pictures expects. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawn } = require("node:child_process");

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function launch(binary) {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "compare-browser-"));
  const process_ = spawn(binary, ["--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--remote-debugging-port=0",
    "--window-size=1200,1400", "--hide-scrollbars", `--user-data-dir=${profile}`, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  const endpoint = await new Promise((resolve, reject) => {
    let text = "";
    process_.stderr.on("data", (chunk) => { text += chunk; const found = /ws:\/\/\S+/.exec(text); if (found) resolve(found[0]); });
    process_.on("exit", () => reject(new Error(text)));
  });
  const port = new URL(endpoint).port;
  const target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((entry) => entry.type === "page");
  const socket = new WebSocket(target.webSocketDebuggerUrl), calls = new Map(), errors = [];
  await new Promise((resolve) => socket.addEventListener("open", resolve));
  let serial = 0;
  socket.addEventListener("message", ({ data }) => {
    const message = JSON.parse(data);
    if (message.id) { const [resolve, reject] = calls.get(message.id); calls.delete(message.id); message.error ? reject(new Error(message.error.message)) : resolve(message.result); }
    else if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails.exception?.description || message.params.exceptionDetails.text);
    else if (message.method === "Log.entryAdded" && message.params.entry.level === "error" && !message.params.entry.url?.endsWith("/favicon.ico")) errors.push(`${message.params.entry.text} ${message.params.entry.url}`);
  });
  const send = (method, params = {}) => new Promise((resolve, reject) => { calls.set(++serial, [resolve, reject]); socket.send(JSON.stringify({ id: serial, method, params })); });
  const run = async (expression) => {
    const reply = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (reply.exceptionDetails) throw new Error(reply.exceptionDetails.exception?.description || reply.exceptionDetails.text);
    return reply.result.value;
  };
  await Promise.all(["Page.enable", "Runtime.enable", "Log.enable"].map((method) => send(method)));
  return { send, run, errors, async close() {
    socket.close();
    process_.kill();
    await new Promise((resolve) => process_.on("exit", resolve));
    fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
  } };
}

// Reads the page the way a reviewer sees it; every value comes from the DOM.
const HELPERS = `(() => {
  const root = () => document.querySelector('.picture-compare');
  const button = (text) => [...root().querySelectorAll('button')].find((node) => node.textContent.startsWith(text));
  const frame = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  const pixels = (canvas) => canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
  const mark = (canvas) => { let hash = 7; for (const value of pixels(canvas)) hash = (hash * 31 + value) | 0; return hash; };
  window.check = {
    ready: () => Boolean(root()?.querySelector('.stage canvas')),
    press: async (text) => { button(text).click(); await frame(); },
    set: async (label, value) => { const input = [...root().querySelectorAll('label')].find((node) => node.textContent.startsWith(label)).querySelector('input,select');
      input.value = value; input.dispatchEvent(new Event(input.tagName === 'SELECT' ? 'change' : 'input')); await frame(); },
    state: async () => { await frame(); const stage = root().querySelector('.stage'), canvas = stage.querySelector('canvas'), box = stage.getBoundingClientRect();
      return { pressed: [...root().querySelectorAll('[aria-pressed="true"]')].map((node) => node.textContent), left: root().querySelector('.name.left').textContent,
        right: root().querySelector('.name.right').hidden ? null : root().querySelector('.name.right').textContent, line: stage.getAttribute('aria-valuenow'),
        status: root().querySelector('.measured').textContent, warned: !root().querySelector('.moved').hidden, next: button('Next difference').textContent,
        nextDisabled: button('Next difference').disabled, box: { x: box.x, y: box.y, width: box.width, height: box.height }, scroll: scrollY,
        mark: mark(canvas), spots: [...root().querySelectorAll('.spots canvas')].map(mark), patch: root().querySelector('.patch-size').textContent,
        rgb: [...root().querySelectorAll('.spots small')].map((node) => node.textContent), captions: [...root().querySelectorAll('.spots figcaption')].map((node) => node.firstChild.textContent) }; },
    hot: () => { const canvas = root().querySelector('.stage canvas'), data = pixels(canvas), found = [];
      for (let i = 0; i < data.length; i += 4) if (data[i] - data[i + 2] > 60) found.push([(i / 4) % canvas.width, Math.floor(i / 4 / canvas.width)]); return found; },
    at: (x, y) => { const canvas = root().querySelector('.stage canvas'), scale = canvas.width / canvas.clientWidth; return [...canvas.getContext('2d').getImageData(Math.round(x * scale), Math.round(y * scale), 1, 1).data].slice(0, 3); },
    whole: () => { const box = root().getBoundingClientRect(); return [box.width, box.height, innerWidth, innerHeight]; },
    wide: () => document.documentElement.scrollWidth - innerWidth,
  };
})()`;

async function open(browser, url) {
  await browser.send("Page.navigate", { url: "about:blank" });
  await browser.send("Page.navigate", { url });
  for (let i = 0; i < 200; i++) {
    if (await browser.run("document.readyState==='complete'&&Boolean(document.querySelector('.picture-compare .stage canvas'))")) break;
    await wait(50);
  }
  await browser.run(HELPERS);
  assert.ok(await browser.run("check.ready()"), `${url.split("#")[0]} shows the comparison`);
}

async function drag(browser, from, to) {
  const mouse = (type, [x, y], buttons) => browser.send("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons, clickCount: 1 });
  await mouse("mousePressed", from, 1);
  await mouse("mouseMoved", [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2], 1);
  await mouse("mouseMoved", to, 1);
  await mouse("mouseReleased", to, 0);
}

async function tour(browser, expected) {
  const state = () => browser.run("check.state()"), press = (text) => browser.run(`check.press(${JSON.stringify(text)})`);
  const set = (label, value) => browser.run(`check.set(${JSON.stringify(label)},${JSON.stringify(value)})`);
  await browser.run("document.querySelector('.picture-compare .stage').scrollIntoView({block:'center'})");
  let now = await state();
  assert.deepEqual(now.pressed, ["Wipe", "Fit"], "opens on Wipe, fitted");
  assert.deepEqual([now.left, now.right, now.line], ["Before", "After", "50"], "opens with the first two pictures");
  assert.deepEqual(now.captions, ["Before", "After", "Render"]);
  assert.ok(now.status.startsWith(`${expected.changed.toLocaleString()} of ${expected.total.toLocaleString()} pixels`), now.status);
  assert.ok(now.status.endsWith(`Largest difference: ${expected.largest}.`), now.status);
  assert.equal(now.warned, false);

  const { box } = now, middle = box.y + box.height / 2;
  await drag(browser, [box.x + box.width / 2, middle], [box.x + box.width * .8, middle]);
  let after = await state();
  assert.equal(after.line, "80", "the line follows the pointer");
  assert.notEqual(after.mark, now.mark);
  // The changed block sits in the middle: left of the line it is the first picture.
  assert.deepEqual(await browser.run(`check.at(${box.width / 2 - 4},${box.height / 2 - 30})`), expected.block[0]);
  await drag(browser, [box.x + box.width * .8, middle], [box.x + box.width * .2, middle]);
  assert.deepEqual(await browser.run(`check.at(${box.width / 2 - 4},${box.height / 2 - 30})`), expected.block[1]);

  await press("Flip");
  now = await state();
  assert.deepEqual([now.left, now.right], ["Before", null]);
  const centre = [box.x + box.width / 2, (await state()).box.y + box.height / 2];
  await drag(browser, centre, centre);
  after = await state();
  assert.equal(after.left, "After", "a click swaps the picture in place");
  assert.notEqual(after.mark, now.mark);
  await browser.run("document.querySelector('.picture-compare .stage').focus()");
  await browser.send("Input.dispatchKeyEvent", { type: "keyDown", key: " ", text: " " });
  assert.equal((await state()).left, "Before", "Space swaps it back");
  await press("Flip automatically");
  await wait(750);
  assert.equal((await state()).left, "After", "automatic flipping swaps it");

  await press("Diff");
  now = await state();
  assert.equal(now.left, "Before against After");
  const hot = await browser.run("check.hot().length");
  assert.ok(hot > 0, "changed pixels are coloured");
  await set("Ignore up to", 40);
  assert.ok((await browser.run("check.hot().length")) < hot, "ignoring more colours less");
  await set("Ignore up to", 3);

  await press("Next difference");
  now = await state();
  assert.match(now.next, /\(1 of \d+\)/);
  assert.ok(now.pressed.includes("4×"), "Next difference zooms to the change");
  const [red, redder] = now.rgb.map((text) => Number(/\d+/.exec(text)[0]));
  assert.equal(redder - red, expected.largest, "the patches show one pixel, the strongest change, in each picture");
  assert.equal(now.patch, "17 × 17 pixels");
  await press("Zoom out");
  after = await state();
  assert.equal(after.patch, "33 × 33 pixels");
  assert.equal(after.mark, now.mark, "zooming the patches leaves the main view alone");
  assert.ok(after.spots.every((mark, index) => mark !== now.spots[index]), "every patch zoomed out");
  await press("Zoom in");
  assert.deepEqual((await state()).spots, now.spots);
  await press("Zoom in");
  assert.equal((await state()).patch, "9 × 9 pixels");
  await press("Zoom out");

  await press("Wipe");
  await press("8×");
  now = await state();
  const stage = now.box;
  await drag(browser, [stage.x + stage.width * .25, stage.y + 60], [stage.x + stage.width * .25 + 80, stage.y + 60]);
  after = await state();
  assert.equal(after.line, now.line, "away from the line a zoomed drag pans");
  assert.notEqual(after.mark, now.mark);

  await set("Right", 2);
  now = await state();
  assert.equal(now.right, "Render");
  assert.notEqual(now.status, after.status);
  assert.equal(now.warned, true, "a wholly different picture is called out");
  await set("Right", 0);
  now = await state();
  assert.equal(now.status, "These two pictures are identical.");
  assert.equal(now.nextDisabled, true);
  await set("Right", 1);

  await press("Fill window");
  const [width, height, innerWidth, innerHeight] = await browser.run("check.whole()");
  assert.deepEqual([width, height], [innerWidth, innerHeight]);
  await browser.send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape" });
  assert.ok((await browser.run("check.whole()"))[0] < innerWidth, "Escape leaves the filled window");
}

async function main() {
  const [binary, jobPath] = process.argv.slice(2), job = JSON.parse(fs.readFileSync(jobPath, "utf8"));
  const browser = await launch(binary);
  try {
    if (job.offline) {
      await open(browser, job.offline);
      await tour(browser, job.expected);
    }
    await open(browser, job.live);
    await tour(browser, job.expected);
    if (job.refresh) {
      // The answer is saved and the session re-read; the reviewer's view stays.
      await browser.run("check.press('Diff')");
      const before = await browser.run("check.state()");
      await browser.run("window.sameStage=document.querySelector('.picture-compare .stage');document.getElementById('accept').click()");
      for (let i = 0; i < 100 && !(await browser.run("document.getElementById('accept').textContent.includes('Accepted')")); i++) await wait(50);
      assert.ok(await browser.run("document.getElementById('accept').textContent.includes('Accepted')"), "the answer was saved");
      const after = await browser.run("check.state()");
      assert.ok(await browser.run("sameStage===document.querySelector('.picture-compare .stage')"));
      assert.deepEqual([after.pressed, after.mark], [before.pressed, before.mark], "a refresh keeps the view");
    }
    if (job.phone) {
      await browser.send("Emulation.setDeviceMetricsOverride", { width: 390, height: 800, deviceScaleFactor: 3, mobile: true });
      await browser.send("Emulation.setTouchEmulationEnabled", { enabled: true });
      await open(browser, job.offline);
      assert.ok((await browser.run("check.wide()")) <= 0, "the comparison fits a phone");
      await browser.run("document.querySelector('.picture-compare .stage').scrollIntoView({block:'center'})");
      const { box, scroll } = await browser.run("check.state()"), x = box.x + box.width / 2, y = box.y + box.height / 2;
      await browser.send("Input.synthesizeScrollGesture", { x: Math.round(x), y: Math.round(y), yDistance: -150, gestureSourceType: "touch" });
      assert.ok((await browser.run("scrollY")) > scroll, "a vertical swipe scrolls past the picture");
      const place = (await browser.run("check.state()")).box, touch = (type, points) => browser.send("Input.dispatchTouchEvent", { type, touchPoints: points });
      const row = place.y + place.height / 2;
      await touch("touchStart", [{ x: place.x + place.width / 2, y: row }]);
      for (const part of [.45, .35, .25]) await touch("touchMove", [{ x: place.x + place.width * part, y: row }]);
      await touch("touchEnd", []);
      assert.equal((await browser.run("check.state()")).line, "25", "a horizontal drag moves the line");
      await browser.send("Emulation.clearDeviceMetricsOverride");
      await browser.send("Emulation.setTouchEmulationEnabled", { enabled: false });
    }
    if (job.large) {
      await open(browser, job.large);
      await browser.run("check.press('Diff')");
      const state = await browser.run("check.state()");
      assert.ok(state.status.startsWith(`1 of ${(3840 * 2160).toLocaleString()} pixels (under 0.01%)`), state.status);
      assert.equal(await browser.run("check.hot().length"), 1, "one changed pixel stays visible in a fitted 4K picture");
    }
    if (job.screenshot) {
      await open(browser, job.offline || job.live);
      const { data } = await browser.send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
      fs.writeFileSync(job.screenshot, Buffer.from(data, "base64"));
    }
    assert.deepEqual(browser.errors, [], "the page reported no errors");
    console.log("PASS: comparison view");
  } finally {
    await browser.close();
  }
}

main().catch((error) => { console.error(error); process.exit(1); });
