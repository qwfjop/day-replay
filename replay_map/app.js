const maps = new WeakMap();

function clock(second) {
  return [Math.floor(second / 3600), Math.floor(second / 60) % 60]
    .map(value => String(value).padStart(2, "0")).join(":");
}

function nearest(points, second) {
  let low = 0, high = points.length;
  while (low < high) {
    const mid = (low + high) >>> 1;
    if (points[mid][0] < second) low = mid + 1;
    else high = mid;
  }
  const before = points[low - 1], after = points[low];
  if (!before) return after;
  if (!after || second - before[0] <= after[0] - second) return before;
  return after;
}

function mount(root, setTrigger) {
  const L = globalThis.L ?? globalThis.leaflet;
  const mapEl = root.querySelector(".replay-map");
  const map = L.map(mapEl, {preferCanvas: true}).setView([36.4, 127.5], 7);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);
  const markers = L.layerGroup().addTo(map);
  const shapes = L.layerGroup().addTo(map);
  const matches = L.layerGroup().addTo(map);
  const cursor = L.circleMarker([0, 0], {radius: 8, color: "white", weight: 3, fillColor: "#d94814", fillOpacity: 1, interactive: false});
  const slider = root.querySelector("input");
  const output = root.querySelector("output");
  const bands = root.querySelector(".replay-bands");
  const status = root.querySelector(".replay-status");
  const hint = root.querySelector(".replay-hint");
  const tool = mode => root.querySelector(`[data-mode="${mode}"]`);
  const stopColor = "#8b5cf6", pathColor = "#376add", selectedColor = "#067868";
  let data, mode, vertices = [], rectangleStart, dragged = false;
  let routes = [], stops = [];
  const fit = coords => {
    if (!coords?.length) return;
    if (coords.every(point => point[0] === coords[0][0] && point[1] === coords[0][1])) {
      map.setView(coords[0], 16, {animate: false});
    } else {
      map.fitBounds(coords, {padding: [32, 32], maxZoom: 16, animate: false});
    }
  };
  const overview = () => {
    fit(data?.bounds);
    updateSelection(null);
  };
  function updateSelection(focus) {
    routes.forEach((layers, index) => layers.forEach(layer => {
      const active = focus?.kind === "track" && focus.index === index;
      layer.setStyle({color: active ? selectedColor : pathColor, weight: active ? 6 : 3});
    }));
    stops.forEach((marker, index) => {
      const active = focus?.kind === "stop" && focus.index === index;
      marker.setStyle({fillColor: active ? selectedColor : stopColor});
      marker.setRadius(active ? 8 : 6);
    });
  }

  function position(follow, matchingPoint = null) {
    const second = Number(slider.value);
    output.value = clock(second);
    slider.setAttribute("aria-valuetext", clock(second));
    const visit = data?.visits.find(item => item[0] <= second && second <= item[1]);
    const point = nearest(data?.timed ?? [], second);
    const coordinates = matchingPoint ?? visit?.slice(2) ?? (point && Math.abs(second - point[0]) <= 120 ? point.slice(1) : null);
    status.textContent = matchingPoint ? "영역 안 첫 기록점" : coordinates ? (visit ? "체류 지점" : `가까운 기록점 ${clock(point[0])}`) : "이 시각에 표시할 위치가 없습니다.";
    if (!coordinates) {
      cursor.remove();
      return;
    }
    cursor.setLatLng(coordinates).addTo(map).bringToFront();
    if (follow && !map.getBounds().pad(-0.12).contains(coordinates)) map.panTo(coordinates, {animate: false});
  }

  function drawDay() {
    markers.clearLayers();
    const pointMark = (coord, color) => L.circleMarker(coord, {radius: 5, weight: 3, color, fillOpacity: 0.8}).addTo(markers);
    routes = data.routes.map(route => {
      const {coords, endpoints} = route;
      if (!endpoints && coords.length > 1) return [L.polyline(coords, {color: pathColor, weight: 3}).addTo(markers)];
      return coords.map(coord => pointMark(coord, pathColor));
    });
    stops = data.stops.map(coord => L.circleMarker(coord, {radius: 6, color: "white", weight: 2, fillColor: stopColor, fillOpacity: 1}).addTo(markers));
    bands.replaceChildren();
    for (const [lo, hi, stay] of data.bands) {
      const band = document.createElement("i");
      if (stay) band.className = "stay";
      band.style.left = `${lo / 864}%`;
      band.style.width = `${(hi - lo) / 864}%`;
      bands.append(band);
    }
    slider.disabled = !data.timed.length && !data.visits.length;
    slider.value = data.first ?? 0;
    fit(data.bounds);
    position(false);
  }

  function setMode(next) {
    mode = next;
    rectangleStart = null;
    if (map.dragging) (mode === "rectangle" ? map.dragging.disable() : map.dragging.enable());
    mapEl.classList.toggle("is-drawing", Boolean(mode));
    for (const option of ["rectangle", "polygon"]) tool(option).setAttribute("aria-pressed", String(mode === option));
    hint.textContent = mode === "rectangle" ? "지도에서 대각선 방향으로 드래그하세요."
      : mode === "polygon" ? "지도에서 꼭짓점을 세 곳 이상 누르세요."
      : "사각형이나 다각형을 그려 기록을 검색하세요.";
  }

  function drawShape() {
    shapes.clearLayers();
    if (vertices.length >= 3) {
      L.polygon(vertices, {color: "#087e70", weight: 2, fillOpacity: 0.13, interactive: false}).addTo(shapes);
    } else {
      vertices.forEach(point => L.circleMarker(point, {color: "#087e70", radius: 4, interactive: false}).addTo(shapes));
    }
    tool("search").disabled = vertices.length < 3;
    tool("clear").disabled = !vertices.length;
  }

  function rect(end) {
    const start = rectangleStart;
    return [[start.lat, start.lng], [start.lat, end.lng], [end.lat, end.lng], [end.lat, start.lng]];
  }

  function changeMode(next) {
    vertices = [];
    setMode(mode === next ? null : next);
    drawShape();
  }

  tool("overview").onclick = () => {
    overview();
    matches.clearLayers();
    setTrigger("overview", true);
  };
  tool("polygon").onclick = () => changeMode("polygon");
  tool("rectangle").onclick = () => changeMode("rectangle");
  tool("search").onclick = () => {
    if (vertices.length < 3) return;
    setMode(null);
    setTrigger("area", {vertices});
  };
  tool("clear").onclick = () => {
    vertices = [];
    setMode(null);
    drawShape();
    matches.clearLayers();
    setTrigger("area", {vertices: []});
  };
  slider.oninput = () => position(true);
  map.on("click", event => {
    if (mode !== "polygon" || vertices.length >= 100) return;
    vertices.push([event.latlng.lat, event.latlng.lng]);
    drawShape();
  });
  mapEl.addEventListener("pointerdown", event => {
    if (mode !== "rectangle" || event.button !== 0 || event.target.closest(".leaflet-control")) return;
    rectangleStart = map.mouseEventToLatLng(event);
    dragged = false;
    mapEl.setPointerCapture(event.pointerId);
  });
  mapEl.addEventListener("pointermove", event => {
    if (!rectangleStart || !mapEl.hasPointerCapture(event.pointerId)) return;
    dragged = true;
    vertices = rect(map.mouseEventToLatLng(event));
    drawShape();
  });
  mapEl.addEventListener("pointerup", event => {
    if (!rectangleStart || !mapEl.hasPointerCapture(event.pointerId)) return;
    vertices = dragged ? rect(map.mouseEventToLatLng(event)) : [];
    setMode(null);
    drawShape();
  });
  mapEl.addEventListener("pointercancel", () => {
    if (!rectangleStart) return;
    vertices = [];
    setMode(null);
    drawShape();
  });

  const resize = new ResizeObserver(() => map.invalidateSize({pan: false}));
  resize.observe(mapEl);
  return {
    update(next) {
      const old = data;
      data = next;
      if (!old || old.dataset !== data.dataset) {
        vertices = data.vertices ?? [];
        setMode(null);
        drawShape();
      }
      if (!old || old.dayKey !== data.dayKey) drawDay();
      if (!old || old.focusKey !== data.focusKey || old.dayKey !== data.dayKey) {
        matches.clearLayers();
        updateSelection(data.focus);
        const focus = data.focus;
        if (focus?.kind === "area") {
          const stride = Math.max(1, Math.ceil(focus.coords.length / 350));
          focus.coords.forEach((coord, index) => {
            if (index % stride !== 0) return;
            L.circleMarker(coord, {radius: 4, color: selectedColor, fillOpacity: 0.9, interactive: false}).addTo(matches);
          });
        }
        if (focus) {
          fit(focus.coords);
          if (focus.second !== null) {
            slider.value = focus.second;
            position(false, focus.kind === "area" ? focus.coords[0] : null);
          }
        }
      }
    },
    destroy() {
      resize.disconnect();
      map.remove();
    },
  };
}

export default function render({parentElement, data, setTriggerValue}) {
  const root = parentElement.querySelector(".replay");
  if (!root || !data) return;
  let state = maps.get(root);
  if (!state) {
    state = mount(root, setTriggerValue);
    maps.set(root, state);
    const removal = new MutationObserver(() => {
      if (root.isConnected) return;
      state.destroy();
      maps.delete(root);
      removal.disconnect();
    });
    removal.observe(document.body, {childList: true, subtree: true});
    // Streamlit uses a shadow root for inline components.
    removal.observe(parentElement, {childList: true, subtree: true});
  }
  state.update(data);
}
