const maps = new WeakMap();

function clock(second) {
  const s = Math.max(0, Math.min(86400, Math.floor(second || 0)));
  return [Math.floor(s / 3600), Math.floor(s / 60) % 60]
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
  const mapEl = root.querySelector(".replay-map");
  mapEl.tabIndex = 0;
  const project = ([latitude, longitude]) => ol.proj.fromLonLat([longitude, latitude]);
  const markers = new ol.source.Vector({wrapX: false});
  const legSource = new ol.source.Vector({wrapX: false});
  const shapes = new ol.source.Vector({wrapX: false});
  const matches = new ol.source.Vector({wrapX: false});
  const cursorSource = new ol.source.Vector({wrapX: false});
  const view = new ol.View({center: project([36.4, 127.5]), zoom: 7, maxZoom: 19});
  const map = new ol.Map({
    target: mapEl,
    view,
    layers: [
      new ol.layer.Tile({className: "replay-base", source: new ol.source.OSM()}),
      ...[markers, legSource, shapes, matches, cursorSource].map(source => new ol.layer.Vector({source})),
    ],
  });

  function pointStyle(color, radius, border = "white", width = 2) {
    return new ol.style.Style({
      image: new ol.style.Circle({
        radius,
        fill: new ol.style.Fill({color}),
        stroke: new ol.style.Stroke({color: border, width}),
      }),
    });
  }

  function lineStyle(color, width) {
    return new ol.style.Style({stroke: new ol.style.Stroke({color, width})});
  }

  function addFeature(source, geometry, style) {
    const feature = new ol.Feature(geometry);
    feature.setStyle(style);
    source.addFeature(feature);
    return feature;
  }

  const cursor = new ol.Feature(new ol.geom.Point(project([0, 0])));
  cursor.setStyle(pointStyle("#d94814", 8, "white", 3));
  const vtrack = root.querySelector(".replay-vtrack");
  const thumb = root.querySelector(".replay-thumb");
  const output = root.querySelector(".replay-clock");
  const bands = root.querySelector(".replay-bands");
  const listEl = root.querySelector(".gtl-list");
  const status = root.querySelector(".replay-status");
  const hint = root.querySelector(".replay-hint");
  const legend = root.querySelector(".replay-legend");
  const tool = mode => root.querySelector(`[data-mode="${mode}"]`);
  const stopColor = "#495057", pathColor = "#9aa5b1", selectedColor = "#067868";
  let data, mode, vertices = [], rectangleStart, dragged = false;
  let routes = [], stops = [], legs = [];
  let currentSecond = 0, sliderDisabled = false, selectedId = null;
  let camTarget = null, camRaf = null;

  function stopCameraFollow() {
    camTarget = null;
    if (camRaf !== null) {
      cancelAnimationFrame(camRaf);
      camRaf = null;
    }
  }

  function stepCameraFollow() {
    camRaf = null;
    if (!camTarget) return;
    const curCenter = view.getCenter();
    const curZoom = view.getZoom();
    if (!curCenter || curZoom === undefined) {
      camTarget = null;
      return;
    }
    const dx = camTarget.center[0] - curCenter[0];
    const dy = camTarget.center[1] - curCenter[1];
    const dz = camTarget.zoom - curZoom;
    if (Math.hypot(dx, dy) < 1 && Math.abs(dz) < 0.01) {
      view.setCenter(camTarget.center);
      view.setZoom(camTarget.zoom);
      camTarget = null;
      return;
    }
    view.setCenter([curCenter[0] + dx * 0.18, curCenter[1] + dy * 0.18]);
    view.setZoom(curZoom + dz * 0.12);
    camRaf = requestAnimationFrame(stepCameraFollow);
  }

  function followCameraTo(location, targetZoom) {
    camTarget = {center: location, zoom: targetZoom};
    if (camRaf === null) {
      camRaf = requestAnimationFrame(stepCameraFollow);
    }
  }

  function localSpeedKmh(point) {
    const pts = data?.timed;
    if (!point || !Array.isArray(pts) || pts.length < 2) return 5;
    let idx = -1;
    let low = 0, high = pts.length;
    while (low < high) {
      const mid = (low + high) >>> 1;
      if (pts[mid][0] < point[0]) low = mid + 1;
      else high = mid;
    }
    idx = Math.min(pts.length - 1, low);
    const a = pts[Math.max(0, idx - 1)];
    const b = pts[Math.min(pts.length - 1, idx + 1)];
    const dt = b[0] - a[0];
    if (dt <= 0) return 5;
    const cosLat = Math.cos(((a[1] + b[1]) * 0.5) * Math.PI / 180);
    const dLatM = (b[1] - a[1]) * 111320;
    const dLonM = (b[2] - a[2]) * 111320 * cosLat;
    const distM = Math.hypot(dLatM, dLonM);
    return (distM / dt) * 3.6;
  }

  function targetZoomFor(second, visit, move, point) {
    if (visit) return 16.0;
    const speedKmh = (move && typeof move[3] === "number" && move[3] > 0)
      ? move[3]
      : localSpeedKmh(point);
    const z = 16.2 - 1.3 * Math.log2(Math.max(1, speedKmh / 4));
    return Math.max(9.5, Math.min(16.2, z));
  }
  const styles = {
    route: lineStyle(pathColor, 3),
    routeActive: lineStyle(selectedColor, 9),
    endpoint: pointStyle(pathColor, 5, pathColor, 2),
    endpointActive: pointStyle(selectedColor, 7, selectedColor, 2),
    stop: pointStyle(stopColor, 6),
    stopActive: pointStyle(selectedColor, 8),
    match: pointStyle(selectedColor, 4, selectedColor, 1),
    area: new ol.style.Style({
      stroke: new ol.style.Stroke({color: "#087e70", width: 2}),
      fill: new ol.style.Fill({color: "rgba(8, 126, 112, .13)"}),
    }),
  };

  const fit = coords => {
    stopCameraFollow();
    if (!coords?.length) return;
    if (coords.every(point => point[0] === coords[0][0] && point[1] === coords[0][1])) {
      view.setCenter(project(coords[0]));
      view.setZoom(16);
    } else {
      view.fit(ol.extent.boundingExtent(coords.map(project)), {padding: [32, 32, 32, 32], maxZoom: 16});
    }
  };
  const overview = () => {
    fit(data?.bounds);
    updateSelection(null);
  };
  function updateSelection(focus) {
    routes.forEach((features, index) => features.forEach(feature => {
      const active = focus?.kind === "track" && focus.index === index;
      const isLine = feature.getGeometry().getType() === "LineString";
      feature.setStyle(isLine ? (active ? styles.routeActive : styles.route)
        : (active ? styles.endpointActive : styles.endpoint));
    }));
    legs.forEach((feature, index) => {
      const active = focus?.kind === "leg" && focus.index === index;
      const color = feature.get("color");
      // 선택한 이동 구간은 진한 테두리를 둘러 더 굵게 보인다.
      feature.setStyle(active ? [lineStyle("#1b1f24", 10), lineStyle(color, 6)] : lineStyle(color, 5));
    });
    stops.forEach((feature, index) => {
      const active = focus?.kind === "stop" && focus.index === index;
      feature.setStyle(active ? styles.stopActive : styles.stop);
    });
  }

  function position(follow, matchingPoint = null) {
    const second = currentSecond;
    const visit = data?.visits.find(item => item[0] <= second && second <= item[1]);
    const point = nearest(data?.timed ?? [], second);
    const coordinates = matchingPoint ?? visit?.slice(2) ?? (point && Math.abs(second - point[0]) <= 120 ? point.slice(1) : null);
    const move = data?.moves.find(item => item[0] <= second && second <= item[1]);
    const where = matchingPoint ? "영역 안 첫 위치" : visit ? "체류 지점" : "";
    status.textContent = !coordinates ? "이 시각에 표시할 위치가 없습니다."
      : move ? (where ? `${move[2]} · 평균 ${move[3]} km/h · ${where}` : `${move[2]} · 평균 ${move[3]} km/h`) : where;
    if (!coordinates) {
      if (cursorSource.hasFeature(cursor)) cursorSource.removeFeature(cursor);
      return;
    }
    const location = project(coordinates);
    cursor.getGeometry().setCoordinates(location);
    if (!cursorSource.hasFeature(cursor)) cursorSource.addFeature(cursor);
    if (follow) {
      followCameraTo(location, targetZoomFor(second, visit, move, point));
    }
  }

  function findItemAtSecond(second) {
    const items = data?.timelineItems;
    if (!Array.isArray(items) || !items.length) return null;
    let best = null;
    let bestSpan = Infinity;
    for (const item of items) {
      if (typeof item.second !== "number" || typeof item.endSecond !== "number") continue;
      if (item.second <= second && second <= item.endSecond) {
        const span = item.endSecond - item.second;
        if (span < bestSpan) {
          best = item;
          bestSpan = span;
        }
      }
    }
    return best;
  }

  function syncTimelineToSecond(second, scroll = true) {
    const active = findItemAtSecond(second);
    let activeBtn = null;
    for (const btn of listEl.querySelectorAll(".gtl-item")) {
      const match = Boolean(active && btn.dataset.id === active.id);
      btn.classList.toggle("is-active-time", match);
      if (match) activeBtn = btn;
    }
    if (scroll && activeBtn && listEl.clientHeight > 0) {
      const itemCenter = activeBtn.offsetTop + activeBtn.offsetHeight / 2;
      listEl.scrollTop = Math.max(0, itemCenter - listEl.clientHeight / 2);
    }
  }

  function setSecond(sec, follow, matchingPoint = null, scrollList = true) {
    const clamped = Math.max(0, Math.min(86400, Math.round(sec || 0)));
    currentSecond = clamped;
    thumb.style.top = `${(clamped / 86400) * 100}%`;
    output.value = clock(clamped);
    vtrack.setAttribute("aria-valuenow", String(clamped));
    vtrack.setAttribute("aria-valuetext", clock(clamped));
    position(follow, matchingPoint);
    syncTimelineToSecond(clamped, scrollList);
  }

  function secondFromClientY(clientY) {
    const rect = vtrack.getBoundingClientRect();
    if (!rect.height) return currentSecond;
    const ratio = Math.max(0, Math.min(1, (clientY - rect.top) / rect.height));
    return Math.round(ratio * 86400);
  }

  vtrack.addEventListener("pointerdown", event => {
    if (sliderDisabled || event.button !== 0) return;
    vtrack.focus();
    vtrack.setPointerCapture(event.pointerId);
    setSecond(secondFromClientY(event.clientY), true);
  });
  vtrack.addEventListener("pointermove", event => {
    if (sliderDisabled || !vtrack.hasPointerCapture(event.pointerId)) return;
    setSecond(secondFromClientY(event.clientY), true);
  });
  vtrack.addEventListener("pointerup", event => {
    if (vtrack.hasPointerCapture(event.pointerId)) vtrack.releasePointerCapture(event.pointerId);
  });
  vtrack.addEventListener("pointercancel", event => {
    if (vtrack.hasPointerCapture(event.pointerId)) vtrack.releasePointerCapture(event.pointerId);
  });
  vtrack.addEventListener("keydown", event => {
    if (sliderDisabled) return;
    let next = null;
    if (event.key === "ArrowUp") next = currentSecond - 60;
    else if (event.key === "ArrowDown") next = currentSecond + 60;
    else if (event.key === "PageUp") next = currentSecond - 1800;
    else if (event.key === "PageDown") next = currentSecond + 1800;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = 86400;
    if (next === null) return;
    event.preventDefault();
    setSecond(next, true);
  });

  function syncSelectedButtons() {
    for (const btn of listEl.querySelectorAll(".gtl-item")) {
      btn.classList.toggle("is-selected", btn.dataset.id === selectedId);
    }
  }

  function focusForItem(item) {
    if (!data || !item) return null;
    if (item.kind === "stop" && item.index < data.stops.length) {
      return {kind: "stop", index: item.index, coords: [data.stops[item.index]]};
    }
    if (item.kind === "leg" && item.index < data.legs.length) {
      return {kind: "leg", index: item.index, coords: data.legs[item.index].coords};
    }
    if (item.kind === "track" && item.index < data.routes.length) {
      return {kind: "track", index: item.index, coords: data.routes[item.index].coords};
    }
    return null;
  }

  function renderTimeline(items) {
    listEl.replaceChildren();
    if (!Array.isArray(items) || !items.length) {
      const empty = document.createElement("div");
      empty.className = "gtl-empty";
      empty.textContent = "이 날짜에 표시할 기록이 없습니다.";
      listEl.appendChild(empty);
      return;
    }
    for (const item of items) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.setAttribute("role", "listitem");
      btn.dataset.id = item.id;
      btn.className = "gtl-item " + (item.kind === "stop" ? "is-stop" : "is-move")
        + (selectedId === item.id ? " is-selected" : "");

      const rail = document.createElement("div");
      rail.className = "gtl-rail";
      const badge = document.createElement("span");
      badge.className = "gtl-badge";
      if (item.iconUrl) {
        const img = document.createElement("img");
        img.src = item.iconUrl;
        img.alt = "";
        badge.appendChild(img);
      } else {
        badge.textContent = item.icon || "•";
      }
      rail.appendChild(badge);

      const body = document.createElement("div");
      body.className = "gtl-body";
      const title = document.createElement("div");
      title.className = "gtl-title";
      title.textContent = item.title || "";
      body.appendChild(title);
      if (item.subtitle) {
        const sub = document.createElement("div");
        sub.className = "gtl-sub";
        sub.textContent = item.subtitle;
        body.appendChild(sub);
      }

      const time = document.createElement("div");
      time.className = "gtl-time";
      time.textContent = item.time || "";

      btn.appendChild(rail);
      btn.appendChild(body);
      btn.appendChild(time);
      btn.addEventListener("click", () => {
        if (selectedId === item.id) {
          selectedId = null;
          syncSelectedButtons();
          overview();
          return;
        }
        selectedId = item.id;
        syncSelectedButtons();
        const focus = focusForItem(item);
        if (focus) {
          updateSelection(focus);
          fit(focus.coords);
        }
        if (item.second !== null && item.second !== undefined) {
          setSecond(item.second, false);
        }
      });
      listEl.appendChild(btn);
    }
  }

  function drawDay() {
    selectedId = null;
    markers.clear();
    routes = data.routes.map(({coords, endpoints}) => {
      const points = coords.map(project);
      if (!endpoints && points.length > 1) {
        return [addFeature(markers, new ol.geom.LineString(points), styles.route)];
      }
      return points.map(point => addFeature(markers, new ol.geom.Point(point), styles.endpoint));
    });
    legSource.clear();
    legs = data.legs.map(({coords, color}) => {
      const feature = addFeature(legSource, new ol.geom.LineString(coords.map(project)), lineStyle(color, 5));
      feature.set("color", color);
      return feature;
    });
    stops = data.stops.map(coord => addFeature(markers, new ol.geom.Point(project(coord)), styles.stop));
    legend.replaceChildren(...data.legend.map(([label, color, iconUrl]) => {
      const item = document.createElement("span");
      item.style.setProperty("--mode-color", color);
      if (iconUrl) {
        const img = document.createElement("img");
        img.src = iconUrl;
        img.alt = "";
        item.appendChild(img);
      }
      item.append(document.createTextNode(label));
      return item;
    }));
    bands.replaceChildren();
    for (const [lo, hi, stay, color] of data.bands) {
      const band = document.createElement("i");
      if (stay) band.className = "stay";
      if (color) band.style.background = color;
      band.style.top = `${lo / 864}%`;
      band.style.height = `${Math.max(0.25, (hi - lo) / 864)}%`;
      bands.append(band);
    }
    sliderDisabled = !data.timed.length && !data.visits.length;
    vtrack.classList.toggle("is-disabled", sliderDisabled);
    vtrack.setAttribute("aria-disabled", String(sliderDisabled));
    fit(data.bounds);
    setSecond(data.first ?? 0, false);
  }

  function setMode(next) {
    mode = next;
    rectangleStart = null;
    for (const interaction of map.getInteractions().getArray()) {
      if (interaction instanceof ol.interaction.DragPan) interaction.setActive(mode !== "rectangle");
      if (interaction instanceof ol.interaction.DoubleClickZoom) interaction.setActive(!mode);
    }
    mapEl.classList.toggle("is-drawing", Boolean(mode));
    for (const option of ["rectangle", "polygon"]) tool(option).setAttribute("aria-pressed", String(mode === option));
    hint.textContent = mode === "rectangle" ? "지도에서 대각선 방향으로 드래그하세요."
      : mode === "polygon" ? "지도에서 꼭짓점을 세 곳 이상 누르세요."
      : "사각형이나 다각형을 그려 기록을 검색하세요.";
  }

  function drawShape() {
    shapes.clear();
    const points = vertices.map(project);
    if (points.length >= 3) {
      addFeature(shapes, new ol.geom.Polygon([[...points, points[0]]]), styles.area);
    } else {
      for (const point of points) addFeature(shapes, new ol.geom.Point(point), styles.match);
    }
    tool("search").disabled = vertices.length < 3;
    tool("clear").disabled = !vertices.length;
  }

  function rect(end) {
    const [latitude, longitude] = rectangleStart;
    return [[latitude, longitude], [latitude, end[1]], [end[0], end[1]], [end[0], longitude]];
  }

  function changeMode(next) {
    vertices = [];
    setMode(mode === next ? null : next);
    drawShape();
  }

  tool("overview").onclick = () => {
    selectedId = null;
    syncSelectedButtons();
    overview();
    matches.clear();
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
    matches.clear();
    setTrigger("area", {vertices: []});
  };
  const toLatLon = coordinate => ol.proj.toLonLat(coordinate).reverse();
  map.on("click", event => {
    if (mode !== "polygon" || vertices.length >= 100) return;
    vertices.push(toLatLon(event.coordinate));
    drawShape();
  });
  mapEl.addEventListener("pointerdown", event => {
    if (mode !== "rectangle" || event.button !== 0 || event.target.closest(".ol-control")) return;
    rectangleStart = toLatLon(map.getEventCoordinate(event));
    dragged = false;
    mapEl.setPointerCapture(event.pointerId);
  });
  mapEl.addEventListener("pointermove", event => {
    if (!rectangleStart || !mapEl.hasPointerCapture(event.pointerId)) return;
    dragged = true;
    vertices = rect(toLatLon(map.getEventCoordinate(event)));
    drawShape();
  });
  mapEl.addEventListener("pointerup", event => {
    if (!rectangleStart || !mapEl.hasPointerCapture(event.pointerId)) return;
    vertices = dragged ? rect(toLatLon(map.getEventCoordinate(event))) : [];
    setMode(null);
    drawShape();
  });
  mapEl.addEventListener("pointercancel", () => {
    if (!rectangleStart) return;
    vertices = [];
    setMode(null);
    drawShape();
  });

  map.on("pointerdrag", stopCameraFollow);
  mapEl.addEventListener("wheel", stopCameraFollow, {passive: true});

  const resize = new ResizeObserver(() => map.updateSize());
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
      const isNewDay = !old || old.dayKey !== data.dayKey;
      renderTimeline(data.timelineItems ?? []);
      if (isNewDay) {
        drawDay();
        requestAnimationFrame(() => syncTimelineToSecond(currentSecond, true));
      } else {
        syncTimelineToSecond(currentSecond, false);
      }
      if (!old || old.focusKey !== data.focusKey || old.dayKey !== data.dayKey) {
        matches.clear();
        updateSelection(data.focus);
        const focus = data.focus;
        if (focus?.kind === "area") {
          const stride = Math.max(1, Math.ceil(focus.coords.length / 350));
          focus.coords.forEach((coord, index) => {
            if (index % stride !== 0) return;
            addFeature(matches, new ol.geom.Point(project(coord)), styles.match);
          });
        }
        if (focus) {
          fit(focus.coords);
          if (focus.second !== null && focus.second !== undefined) {
            setSecond(focus.second, false, focus.kind === "area" ? focus.coords[0] : null);
          }
        }
      }
    },
    destroy() {
      stopCameraFollow();
      mapEl.removeEventListener("wheel", stopCameraFollow);
      resize.disconnect();
      map.dispose();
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
