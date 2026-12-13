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
  const slider = root.querySelector("input");
  const output = root.querySelector("output");
  const bands = root.querySelector(".replay-bands");
  const status = root.querySelector(".replay-status");
  const hint = root.querySelector(".replay-hint");
  const legend = root.querySelector(".replay-legend");
  const tool = mode => root.querySelector(`[data-mode="${mode}"]`);
  const stopColor = "#495057", pathColor = "#9aa5b1", selectedColor = "#067868";
  let data, mode, vertices = [], rectangleStart, dragged = false;
  let routes = [], stops = [], legs = [];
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
    const second = Number(slider.value);
    output.value = clock(second);
    slider.setAttribute("aria-valuetext", clock(second));
    const visit = data?.visits.find(item => item[0] <= second && second <= item[1]);
    const point = nearest(data?.timed ?? [], second);
    const coordinates = matchingPoint ?? visit?.slice(2) ?? (point && Math.abs(second - point[0]) <= 120 ? point.slice(1) : null);
    const move = data?.moves.find(item => item[0] <= second && second <= item[1]);
    const where = matchingPoint ? "영역 안 첫 기록점" : visit ? "체류 지점" : point ? `가까운 기록점 ${clock(point[0])}` : "";
    status.textContent = !coordinates ? "이 시각에 표시할 위치가 없습니다."
      : move ? `${move[2]} · 평균 ${move[3]} km/h · ${where}` : where;
    if (!coordinates) {
      if (cursorSource.hasFeature(cursor)) cursorSource.removeFeature(cursor);
      return;
    }
    const location = project(coordinates);
    cursor.getGeometry().setCoordinates(location);
    if (!cursorSource.hasFeature(cursor)) cursorSource.addFeature(cursor);
    const pixel = map.getPixelFromCoordinate(location);
    const size = map.getSize();
    if (follow && pixel && size && pixel.some((value, index) => value < size[index] * .12 || value > size[index] * .88)) {
      view.setCenter(location);
    }
  }

  function drawDay() {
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
    legend.replaceChildren(...data.legend.map(([label, color]) => {
      const item = document.createElement("span");
      item.style.setProperty("--mode-color", color);
      item.textContent = label;
      return item;
    }));
    bands.replaceChildren();
    for (const [lo, hi, stay, color] of data.bands) {
      const band = document.createElement("i");
      if (stay) band.className = "stay";
      if (color) band.style.background = color;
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
  slider.oninput = () => position(true);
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

  const resize = new ResizeObserver(() => map.updateSize());
  resize.observe(mapEl);
  const onExternalTime = event => {
    const detail = event?.detail;
    if (!data || !detail || detail.dayKey !== data.dayKey) return;
    slider.value = detail.second;
    position(true);
  };
  window.addEventListener("day-replay:time", onExternalTime);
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
          if (focus.second !== null) {
            slider.value = focus.second;
            position(false, focus.kind === "area" ? focus.coords[0] : null);
          }
        }
      }
    },
    destroy() {
      window.removeEventListener("day-replay:time", onExternalTime);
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
