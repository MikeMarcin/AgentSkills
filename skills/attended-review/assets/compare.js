/* Picture comparison: wipe, flip and difference views of same-sized pictures.
   Shared by the review page and AttendedReviewHub, which serves a checked copy:
   edit it here. It reads pixels in the browser and sends nothing anywhere. */
const PictureCompare = (() => {
  "use strict";
  const PATCHES = [9, 17, 33, 65, 129, 257];
  const ZOOMS = [0, 1, 2, 4, 8];

  // The size of a change is the largest of its red, green and blue differences.
  function difference(left, right) {
    const size = new Uint8Array(left.length / 4), counts = new Uint32Array(256);
    for (let i = 0, j = 0; i < size.length; i++, j += 4) {
      const value = Math.max(Math.abs(left[j] - right[j]), Math.abs(left[j + 1] - right[j + 1]), Math.abs(left[j + 2] - right[j + 2]));
      size[i] = value;
      counts[value]++;
    }
    return { size, counts };
  }

  function above(counts, limit) {
    let total = 0;
    for (let value = limit + 1; value < 256; value++) total += counts[value];
    return total;
  }

  function largest(counts) {
    let value = 255;
    while (value && !counts[value]) value--;
    return value;
  }

  // The strongest changed areas, kept apart so each step goes somewhere new.
  function changedSpots(size, width, height, limit) {
    const tile = 24, columns = Math.ceil(width / tile), cells = columns * Math.ceil(height / tile);
    const sum = new Float64Array(cells), top = new Uint8Array(cells), where = new Uint32Array(cells);
    for (let y = 0, i = 0; y < height; y++) {
      for (let x = 0; x < width; x++, i++) {
        const value = size[i];
        if (value <= limit) continue;
        const cell = Math.floor(y / tile) * columns + Math.floor(x / tile);
        sum[cell] += value - limit;
        if (value > top[cell]) { top[cell] = value; where[cell] = i; }
      }
    }
    const spots = [];
    const order = [...sum.keys()].filter((cell) => sum[cell]).sort((a, b) => sum[b] - sum[a]);
    for (const cell of order) {
      if (spots.length === 12 || sum[cell] < sum[order[0]] * .03) break;
      const column = cell % columns, row = Math.floor(cell / columns);
      if (spots.every((spot) => Math.hypot(spot.column - column, spot.row - row) >= 3)) {
        spots.push({ column, row, x: where[cell] % width, y: Math.floor(where[cell] / width) });
      }
    }
    return spots;
  }

  // Colours one area of the difference at up to one output pixel per picture
  // pixel. Smaller output keeps the largest change under each output pixel, so
  // a single changed pixel stays visible.
  function shade(size, under, width, area, ratio, limit, strength) {
    const columns = Math.max(1, Math.ceil((area.right - area.left) * ratio));
    const rows = Math.max(1, Math.ceil((area.bottom - area.top) * ratio));
    const peak = new Uint8Array(columns * rows), grey = new Uint8Array(columns * rows);
    for (let y = area.top; y < area.bottom; y++) {
      const start = Math.min(rows - 1, Math.floor((y - area.top) * ratio)) * columns;
      for (let x = area.left, i = y * width + area.left; x < area.right; x++, i++) {
        const out = start + Math.min(columns - 1, Math.floor((x - area.left) * ratio));
        if (size[i] > peak[out]) peak[out] = size[i];
        grey[out] = (under[i * 4] * .3 + under[i * 4 + 1] * .59 + under[i * 4 + 2] * .11) * .42;
      }
    }
    const pixels = new Uint8ClampedArray(columns * rows * 4);
    for (let i = 0, j = 0; i < peak.length; i++, j += 4) {
      const base = grey[i], heat = Math.min(1, (peak[i] - limit) * strength / 255);
      const mix = peak[i] > limit ? .45 + .55 * Math.min(1, heat * 2) : 0, bright = Math.max(0, heat * 2 - 1);
      pixels[j] = base * (1 - mix) + 255 * mix;
      pixels[j + 1] = base * (1 - mix) + (122 + 118 * bright) * mix;
      pixels[j + 2] = base * (1 - mix) + (26 + 140 * bright) * mix;
      pixels[j + 3] = 255;
    }
    return { columns, rows, pixels };
  }

  function node(tag, className, text) {
    const made = document.createElement(tag);
    if (className) made.className = className;
    if (text !== undefined) made.textContent = text;
    return made;
  }

  function load(picture) {
    return new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error(`Could not read the picture “${picture.label}”.`));
      image.src = picture.src;
    });
  }

  function control(label, action) {
    const made = node("button", "", label);
    made.type = "button";
    made.addEventListener("click", action);
    return made;
  }

  function labelled(text, ...fields) {
    const made = node("label", "", text);
    made.append(...fields);
    return made;
  }

  function segments(name, entries, choose) {
    const group = node("span", "segments");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", name);
    const buttons = entries.map(([label, value]) => {
      const made = control(label, () => choose(value));
      group.append(made);
      return [made, value];
    });
    return { group, show: (current) => { for (const [made, value] of buttons) made.setAttribute("aria-pressed", String(value === current)); } };
  }

  function range(low, high, value, change) {
    const input = node("input"), shown = node("output");
    input.type = "range";
    input.min = low;
    input.max = high;
    input.value = value;
    input.addEventListener("input", () => change(Number(input.value)));
    return { input, shown };
  }

  /* pictures: [{src, label}, …], two or more of one pixel size. */
  function mount(host, pictures) {
    const root = node("div", "picture-compare");
    const status = node("p", "measured", "Loading pictures…");
    status.setAttribute("role", "status");
    root.append(status);
    host.replaceChildren(root);
    const view = { left: 0, right: 1, mode: "wipe", line: .5, zoom: 0, x: 0, y: 0, limit: 3, strength: 10, flipped: false, patch: 1, spot: -1 };
    let compared = null, coloured = null;
    let images = [], width = 0, height = 0, wide = 0, tall = 0, density = 1, spots = [], probe = null;
    let timer = null, frame = 0, drag = null, watcher = null, stopped = false;

    const pictureSelect = (side) => {
      const made = node("select");
      made.append(...pictures.map((picture, index) => new Option(picture.label, index)));
      made.addEventListener("change", () => { view[side] = Number(made.value); changePair(); });
      return made;
    };
    const left = pictureSelect("left"), right = pictureSelect("right");
    const modes = segments("Comparison view", [["Wipe", "wipe"], ["Flip", "flip"], ["Diff", "diff"]], (mode) => {
      view.mode = mode;
      if (mode !== "flip") stopFlipping();
      draw();
    });
    const zooms = segments("Zoom", ZOOMS.map((zoom) => [zoom ? `${zoom}×` : "Fit", zoom]), (zoom) => {
      if (zoom && !view.zoom) { view.x = probe.x; view.y = probe.y; }
      view.zoom = zoom;
      draw();
    });
    const next = control("Next difference", () => {
      view.spot = (view.spot + 1) % spots.length;
      const spot = spots[view.spot];
      Object.assign(view, { x: spot.x, y: spot.y, line: .5, zoom: Math.max(4, view.zoom) });
      probe = { x: spot.x, y: spot.y };
      draw();
    });
    const fill = control("Fill window", () => setFilling(!root.classList.contains("filling")));
    fill.setAttribute("aria-pressed", "false");
    const limit = range(0, 40, view.limit, (value) => { view.limit = value; findSpots(); draw(); });
    const strength = range(1, 40, view.strength, (value) => { view.strength = value; draw(); });
    const flipping = control("Flip automatically", () => {
      if (timer) return stopFlipping();
      timer = setInterval(() => { view.flipped = !view.flipped; draw(); }, 600);
      flipping.setAttribute("aria-pressed", "true");
    });
    flipping.setAttribute("aria-pressed", "false");
    const closer = control("Zoom in", () => { view.patch--; draw(); });
    const farther = control("Zoom out", () => { view.patch++; draw(); });
    const patchSize = node("span", "patch-size");

    const bar = (...items) => { const made = node("div", "compare-bar"); made.append(...items); return made; };
    const swap = control("Swap", () => { [view.left, view.right] = [view.right, view.left]; changePair(); });
    const diffBar = bar(labelled("Ignore up to", limit.input, limit.shown), labelled("Strength", strength.input, strength.shown));
    const flipBar = bar(flipping, node("span", "", "Click the picture or press Space to swap."));
    const stage = node("div", "stage"), canvas = node("canvas"), context = canvas.getContext("2d");
    const leftName = node("span", "name left"), rightName = node("span", "name right");
    stage.tabIndex = 0;
    stage.append(canvas, leftName, rightName);
    const moved = node("p", "moved");
    const patches = node("div", "spots");

    function stopFlipping() {
      clearInterval(timer);
      timer = null;
      flipping.setAttribute("aria-pressed", "false");
    }

    function setFilling(on) {
      root.classList.toggle("filling", on);
      fill.setAttribute("aria-pressed", String(on));
      measure();
    }

    function pairDifference() {
      const key = `${view.left}/${view.right}`;
      if (compared?.key !== key) compared = { key, ...difference(images[view.left].pixels, images[view.right].pixels) };
      return compared;
    }

    function findSpots() {
      spots = changedSpots(pairDifference().size, width, height, view.limit);
      view.spot = -1;
    }

    function changePair() {
      left.value = view.left;
      right.value = view.right;
      findSpots();
      draw();
    }

    function measure() {
      density = window.devicePixelRatio || 1;
      wide = stage.clientWidth;
      const most = root.classList.contains("filling") ? Math.max(260, window.innerHeight - 190) : 640;
      tall = Math.round(Math.min(Math.max(wide * height / width, 200), most));
      canvas.width = Math.round(wide * density);
      canvas.height = Math.round(tall * density);
      canvas.style.width = `${wide}px`;
      canvas.style.height = `${tall}px`;
      draw();
    }

    function placement() {
      const scale = view.zoom || Math.min(wide / width, tall / height);
      const across = wide / 2 / scale, down = tall / 2 / scale;
      view.x = width <= across * 2 ? width / 2 : Math.min(Math.max(view.x, across), width - across);
      view.y = height <= down * 2 ? height / 2 : Math.min(Math.max(view.y, down), height - down);
      return { scale, left: wide / 2 - view.x * scale, top: tall / 2 - view.y * scale };
    }

    function paint(picture, place) {
      context.imageSmoothingEnabled = place.scale * density < 2;
      context.imageSmoothingQuality = "high";
      context.drawImage(picture.canvas, place.left, place.top, width * place.scale, height * place.scale);
    }

    function paintWipe(place) {
      const line = view.line * wide;
      for (const [picture, start, span] of [[images[view.left], 0, line], [images[view.right], line, wide - line]]) {
        context.save();
        context.beginPath();
        context.rect(start, 0, span, tall);
        context.clip();
        paint(picture, place);
        context.restore();
      }
      context.fillStyle = "rgba(0,0,0,.55)";
      context.fillRect(line - 2, 0, 4, tall);
      context.fillStyle = "#fff";
      context.fillRect(line - 1, 0, 2, tall);
      context.beginPath();
      context.arc(line, tall / 2, 15, 0, 7);
      context.fill();
      context.fillStyle = "#22262c";
      for (const side of [-1, 1]) {
        context.beginPath();
        context.moveTo(line + side * 10, tall / 2);
        context.lineTo(line + side * 4, tall / 2 - 5);
        context.lineTo(line + side * 4, tall / 2 + 5);
        context.fill();
      }
    }

    function paintDifference(place) {
      const area = {
        left: Math.max(0, Math.floor(-place.left / place.scale)), top: Math.max(0, Math.floor(-place.top / place.scale)),
        right: Math.min(width, Math.ceil((wide - place.left) / place.scale)), bottom: Math.min(height, Math.ceil((tall - place.top) / place.scale)),
      };
      // Colouring a whole 4K picture is slow, and following the pointer redraws without changing it.
      const pair = pairDifference(), ratio = Math.min(1, place.scale * density);
      const key = [pair.key, area.left, area.top, area.right, area.bottom, ratio, view.limit, view.strength].join();
      if (coloured?.key !== key) {
        const shaded = shade(pair.size, images[view.right].pixels, width, area, ratio, view.limit, view.strength), layer = node("canvas");
        layer.width = shaded.columns;
        layer.height = shaded.rows;
        layer.getContext("2d").putImageData(new ImageData(shaded.pixels, shaded.columns, shaded.rows), 0, 0);
        coloured = { key, layer };
      }
      context.imageSmoothingEnabled = false;
      context.drawImage(coloured.layer, place.left + area.left * place.scale, place.top + area.top * place.scale,
        (area.right - area.left) * place.scale, (area.bottom - area.top) * place.scale);
    }

    function paintSpots() {
      const patch = PATCHES[view.patch], half = (patch - 1) / 2;
      closer.disabled = !view.patch;
      farther.disabled = view.patch === PATCHES.length - 1;
      patchSize.textContent = `${patch} × ${patch} pixels`;
      [...patches.children].forEach((figure, index) => {
        const target = figure.firstChild, brush = target.getContext("2d"), pixel = target.width / patch;
        brush.imageSmoothingEnabled = pixel < 1;
        brush.clearRect(0, 0, target.width, target.height);
        brush.drawImage(images[index].canvas, probe.x - half, probe.y - half, patch, patch, 0, 0, target.width, target.height);
        const box = Math.max(pixel, 10), start = (target.width - box) / 2;
        brush.lineWidth = 2;
        brush.strokeStyle = "#000";
        brush.strokeRect(start - 1, start - 1, box + 2, box + 2);
        brush.strokeStyle = "#fff";
        brush.strokeRect(start - 3, start - 3, box + 6, box + 6);
        const at = (probe.y * width + probe.x) * 4, pixels = images[index].pixels;
        figure.querySelector("small").textContent = `RGB ${pixels[at]}, ${pixels[at + 1]}, ${pixels[at + 2]}`;
      });
    }

    function describe() {
      const { counts } = pairDifference(), total = width * height, changed = above(counts, view.limit), most = largest(counts);
      const share = changed / total * 100;
      status.textContent = changed
        ? `${changed.toLocaleString()} of ${total.toLocaleString()} pixels (${share < .01 ? "under 0.01" : share.toFixed(2)}%) differ by more than ${view.limit} of 255. Largest difference: ${most}.`
        : most ? `No pixel differs by more than ${view.limit} of 255. Largest difference: ${most}.` : "These two pictures are identical.";
      const large = above(counts, 12) / total;
      moved.hidden = large < .25;
      moved.textContent = `${Math.round(large * 100)}% of the picture changed. If the camera or scene moved between captures, this comparison will mislead.`;
    }

    function draw() {
      if (!frame && images.length) frame = requestAnimationFrame(render);
    }

    function render() {
      frame = 0;
      if (stopped || !wide) return;
      const place = placement(), first = images[view.left], second = images[view.right];
      context.setTransform(density, 0, 0, density, 0, 0);
      context.clearRect(0, 0, wide, tall);
      if (view.mode === "wipe") paintWipe(place);
      else if (view.mode === "flip") paint(view.flipped ? second : first, place);
      else paintDifference(place);
      leftName.textContent = view.mode === "diff" ? `${first.label} against ${second.label}`
        : view.mode === "flip" && view.flipped ? second.label : first.label;
      rightName.textContent = second.label;
      rightName.hidden = view.mode !== "wipe";
      modes.show(view.mode);
      zooms.show(view.zoom);
      diffBar.hidden = view.mode !== "diff";
      flipBar.hidden = view.mode !== "flip";
      limit.shown.textContent = view.limit;
      strength.shown.textContent = `${view.strength}×`;
      next.disabled = !spots.length;
      next.textContent = view.spot < 0 ? "Next difference" : `Next difference (${view.spot + 1} of ${spots.length})`;
      stage.style.touchAction = view.zoom ? "none" : "pan-y";
      stage.style.cursor = view.zoom ? "grab" : { wipe: "ew-resize", flip: "pointer", diff: "crosshair" }[view.mode];
      stage.setAttribute("aria-label", `${first.label} compared with ${second.label}`);
      stage.setAttribute("role", view.mode === "wipe" ? "slider" : view.mode === "flip" ? "button" : "img");
      for (const [name, value] of [["aria-valuemin", 0], ["aria-valuemax", 100], ["aria-valuenow", Math.round(view.line * 100)]]) {
        if (view.mode === "wipe") stage.setAttribute(name, value);
        else stage.removeAttribute(name);
      }
      describe();
      paintSpots();
    }

    function under(event) {
      const box = stage.getBoundingClientRect(), place = placement(), x = event.clientX - box.left, y = event.clientY - box.top;
      const within = (value, size) => Math.min(size - 1, Math.max(0, Math.floor(value)));
      return { x, y, pixel: { x: within((x - place.left) / place.scale, width), y: within((y - place.top) / place.scale, height) } };
    }

    stage.addEventListener("pointerdown", (event) => {
      if (event.button) return;
      const at = under(event), line = view.mode === "wipe" && (!view.zoom || Math.abs(at.x - view.line * wide) < 24);
      stage.setPointerCapture(event.pointerId);
      drag = { line, x: at.x, y: at.y, centre: { x: view.x, y: view.y }, moved: false };
      probe = at.pixel;
      if (line) view.line = at.x / wide;
      draw();
    });
    stage.addEventListener("pointermove", (event) => {
      const at = under(event);
      if (!drag) {
        if (event.pointerType === "mouse") { probe = at.pixel; draw(); }
        return;
      }
      drag.moved ||= Math.hypot(at.x - drag.x, at.y - drag.y) > 4;
      if (drag.line) {
        view.line = Math.min(1, Math.max(0, at.x / wide));
        probe = at.pixel;
      } else if (view.zoom && drag.moved) {
        view.x = drag.centre.x - (at.x - drag.x) / view.zoom;
        view.y = drag.centre.y - (at.y - drag.y) / view.zoom;
      }
      draw();
    });
    stage.addEventListener("pointerup", () => {
      if (drag && !drag.moved && view.mode === "flip") view.flipped = !view.flipped;
      drag = null;
      draw();
    });
    stage.addEventListener("pointercancel", () => { drag = null; });
    stage.addEventListener("keydown", (event) => {
      const step = { ArrowLeft: -.02, ArrowRight: .02 }[event.key];
      if (view.mode === "wipe" && step) view.line = Math.min(1, Math.max(0, view.line + step));
      else if (view.mode === "flip" && [" ", "Enter"].includes(event.key)) view.flipped = !view.flipped;
      else return;
      event.preventDefault();
      draw();
    });
    root.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && root.classList.contains("filling")) { setFilling(false); fill.focus(); }
    });

    function plain(message) {
      status.textContent = message;
      const figures = node("div", "spots");
      figures.append(...pictures.map((picture) => {
        const figure = node("figure"), image = node("img");
        image.src = picture.src;
        image.alt = picture.label;
        image.style.maxWidth = "100%";
        figure.append(image, node("figcaption", "", picture.label));
        return figure;
      }));
      root.append(figures);
    }

    Promise.all(pictures.map(load)).then((loaded) => {
      if (stopped) return;
      width = loaded[0].naturalWidth;
      height = loaded[0].naturalHeight;
      if (loaded.some((image) => image.naturalWidth !== width || image.naturalHeight !== height)) {
        return plain("These pictures have different sizes, so they cannot be overlaid.");
      }
      images = loaded.map((image, index) => {
        const copy = node("canvas");
        copy.width = width;
        copy.height = height;
        const brush = copy.getContext("2d", { willReadFrequently: true });
        brush.drawImage(image, 0, 0);
        const figure = node("figure"), patch = node("canvas"), caption = node("figcaption", "", pictures[index].label);
        patch.width = patch.height = 272;
        caption.append(node("small"));
        figure.append(patch, caption);
        patches.append(figure);
        return { label: pictures[index].label, canvas: copy, pixels: brush.getImageData(0, 0, width, height).data };
      });
      root.replaceChildren(bar(labelled("Left", left), swap, labelled("Right", right)), bar(modes.group, zooms.group, next, fill), diffBar, flipBar,
        stage, moved, status, bar(node("h4", "", "Same spot in every version"), closer, farther, patchSize), patches);
      view.x = width / 2;
      view.y = height / 2;
      changePair();
      probe = spots.length ? { x: spots[0].x, y: spots[0].y } : { x: width >> 1, y: height >> 1 };
      watcher = new ResizeObserver(() => { if (stage.clientWidth !== wide) measure(); });
      watcher.observe(stage);
      measure();
    }).catch((error) => { if (!stopped) plain(error.message); });

    return {
      destroy() {
        stopped = true;
        stopFlipping();
        cancelAnimationFrame(frame);
        watcher?.disconnect();
        root.remove();
      },
    };
  }

  return { mount, difference, above, largest, changedSpots, shade };
})();
if (typeof module === "object") module.exports = PictureCompare;
