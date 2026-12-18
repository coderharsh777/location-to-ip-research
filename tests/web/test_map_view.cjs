"use strict";

const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const test = require("node:test");

const mapViewModule = require("../../web/frontend/map-view.js");

function fakeElement(tagName) {
  return {
    tagName: tagName.toUpperCase(),
    children: [],
    _text: "",
    hidden: false,
    className: "",
    attributes: {},
    listeners: {},
    get textContent() {
      return this._text + this.children.map((child) => child.textContent).join("");
    },
    set textContent(value) {
      this._text = String(value);
      this.children = [];
    },
    append(...children) {
      this.children.push(...children);
    },
    replaceChildren(...children) {
      this._text = "";
      this.children = children;
    },
    setAttribute(name, value) {
      this.attributes[name] = String(value);
    },
    addEventListener(name, callback) {
      this.listeners[name] = callback;
    },
    dispatch(name) {
      this.listeners[name]({ stopPropagation() {} });
    },
  };
}

function fakeDocument() {
  return { createElement: (tagName) => fakeElement(tagName) };
}

function fakeLeaflet({ withCountryLayer = false } = {}) {
  const state = {
    mapCreations: 0,
    mapOptions: null,
    setViews: [],
    fitBoundsCalls: [],
    invalidateCount: 0,
    zoomControlPosition: null,
    mapEvents: {},
    featureGroups: [],
    circleMarkers: [],
    searchMarkers: [],
    popups: [],
    renderer: { type: "canvas-renderer" },
    graticuleLines: 0,
    layerGroups: [],
    countryLabelMarkers: [],
    panes: {},
    currentCenter: [0, 0],
    currentZoom: 1,
    countryLayer: null,
    tileLayerCalls: 0,
  };
  const map = {
    setView(coordinates, zoom) {
      state.setViews.push({ coordinates, zoom });
      state.currentCenter = coordinates;
      state.currentZoom = zoom;
      return this;
    },
    fitBounds(bounds, options) {
      state.fitBoundsCalls.push({ bounds, options });
      state.currentZoom = options?.maxZoom || state.currentZoom;
      return this;
    },
    invalidateSize() {
      state.invalidateCount += 1;
      return this;
    },
    createPane(name) {
      state.panes[name] = { style: {} };
      return state.panes[name];
    },
    getZoom() {
      return state.currentZoom;
    },
    getSize() {
      return { x: 1000, y: 600 };
    },
    latLngToContainerPoint([latitude, longitude]) {
      const scale = 1.5 * (2 ** (state.currentZoom - 1));
      return {
        x: 500 + (longitude - state.currentCenter[1]) * scale,
        y: 300 - (latitude - state.currentCenter[0]) * scale,
      };
    },
    on(name, callback) {
      state.mapEvents[name] = callback;
      return this;
    },
  };

  function group() {
    const created = {
      layers: [],
      addTo() {
        return this;
      },
      addLayer(layer) {
        this.layers.push(layer);
        return this;
      },
      removeLayer(layer) {
        this.layers = this.layers.filter((current) => current !== layer);
        return this;
      },
      clearLayers() {
        this.layers = [];
      },
    };
    state.layerGroups.push(created);
    return created;
  }

  function marker(coordinates, options) {
    const created = {
      coordinates,
      options,
      popup: null,
      events: {},
      bindPopup(content) {
        this.popup = content;
        return this;
      },
      bindTooltip(content, options) {
        this.tooltip = content;
        this.tooltipOptions = options;
        return this;
      },
      unbindTooltip() {
        this.tooltip = null;
        this.tooltipOptions = null;
        return this;
      },
      on(eventName, callback) {
        this.events[eventName] = callback;
        return this;
      },
      setStyle(style) {
        this.style = style;
        return this;
      },
      setIcon(icon) {
        this.options.icon = icon;
        return this;
      },
    };
    return created;
  }

  const leaflet = {
    CRS: { EPSG4326: { code: "EPSG:4326" } },
    control: {
      zoom(options) {
        state.zoomControlPosition = options.position;
        return { addTo() { return this; } };
      },
    },
    map(_element, options) {
      state.mapCreations += 1;
      state.mapOptions = options;
      return map;
    },
    canvas() {
      return state.renderer;
    },
    layerGroup: group,
    featureGroup() {
      const layer = group();
      state.featureGroups.push(layer);
      return layer;
    },
    polyline(coordinates, options) {
      state.graticuleLines += 1;
      return { coordinates, options, addTo(layer) { layer.addLayer(this); return this; } };
    },
    divIcon(options) {
      return options;
    },
    marker(coordinates, options) {
      const created = marker(coordinates, options);
      if (options.pane === "country-labels") {
        state.countryLabelMarkers.push(created);
      } else {
        state.searchMarkers.push(created);
      }
      return created;
    },
    circleMarker(coordinates, options) {
      const created = marker(coordinates, options);
      state.circleMarkers.push(created);
      return created;
    },
    tileLayer() {
      state.tileLayerCalls += 1;
      return { addTo() { return this; } };
    },
    popup(options) {
      const popup = {
        options,
        coordinates: null,
        content: null,
        setLatLng(coordinates) {
          this.coordinates = coordinates;
          return this;
        },
        setContent(content) {
          this.content = content;
          return this;
        },
        openOn() {
          state.popups.push(this);
          return this;
        },
      };
      return popup;
    },
    latLngBounds(coordinates) {
      const latitudes = coordinates.map((point) => point[0]);
      const longitudes = coordinates.map((point) => point[1]);
      return {
        coordinates,
        getNorthEast() {
          return { lat: Math.max(...latitudes), lng: Math.max(...longitudes) };
        },
        getSouthWest() {
          return { lat: Math.min(...latitudes), lng: Math.min(...longitudes) };
        },
      };
    },
    state,
  };
  if (withCountryLayer) {
    leaflet.geoJSON = (data, options) => {
      const layer = {
        data,
        options,
        addTo() {
          state.countryLayer = this;
          return this;
        },
        setStyle(style) {
          this.style = style;
          return this;
        },
      };
      return layer;
    };
  }
  return leaflet;
}

function mapElements() {
  return {
    mapElement: fakeElement("div"),
    markerCountElement: fakeElement("span"),
    countsElement: fakeElement("div"),
    emptyElement: fakeElement("p"),
    basemapStatusElement: fakeElement("p"),
    statusElement: fakeElement("p"),
  };
}

function candidate(overrides = {}) {
  return {
    address_family: 4,
    ip_start: "192.0.2.0",
    ip_end: "192.0.2.255",
    country: "US",
    region: "Example region",
    city: "Example city",
    latitude: 0,
    longitude: 0,
    distance_km: 0,
    result_label: "CANDIDATE_GEOGRAPHIC_ASSOCIATION",
    ...overrides,
  };
}

function result(overrides = {}) {
  return {
    latitude: 1,
    longitude: 2,
    candidates_truncated: false,
    candidates: {
      ipv4: [candidate()],
      ipv6: [candidate({
        address_family: 6,
        ip_start: "2001:db8::",
        ip_end: "2001:db8::ffff",
        latitude: 3,
        longitude: 4,
      })],
    },
    ...overrides,
  };
}

function flattenText(element) {
  return element._text + element.children.map(flattenText).join("");
}

function findTags(element, tagName) {
  return [
    ...(element.tagName === tagName.toUpperCase() ? [element] : []),
    ...element.children.flatMap((child) => findTags(child, tagName)),
  ];
}

async function createMapView(leaflet, elements = mapElements()) {
  const collection = JSON.parse(readFileSync(
    require.resolve("../../web/frontend/data/ne_110m_admin_0_countries.geojson"),
    "utf8",
  ));
  const view = mapViewModule.create(
    elements,
    leaflet,
    fakeDocument(),
    (callback) => callback(),
    async () => ({ ok: true, json: async () => collection }),
  );
  assert.equal(await view.basemapReady, true);
  return { view, elements };
}

test("validates coordinate bounds and omits missing or malformed candidate coordinates", () => {
  assert.equal(mapViewModule.isValidCoordinate(-90, -180), true);
  assert.equal(mapViewModule.isValidCoordinate(90, 180), true);
  assert.equal(mapViewModule.isValidCoordinate(NaN, 0), false);
  assert.equal(mapViewModule.isValidCoordinate(0, Infinity), false);
  assert.equal(mapViewModule.isValidCoordinate(-90.01, 0), false);
  assert.equal(mapViewModule.isValidCoordinate(0, 180.01), false);

  const collected = mapViewModule.collectCandidateMarkers(result({
    candidates: {
      ipv4: [
        candidate(),
        candidate({ latitude: undefined }),
        candidate({ latitude: 91 }),
        null,
      ],
      ipv6: [
        candidate({ address_family: 6, longitude: -181 }),
        candidate({ address_family: 6, latitude: 5, longitude: 6 }),
      ],
    },
  }));
  assert.equal(collected.totalCount, 6);
  assert.equal(collected.candidates.length, 2);
  assert.equal(collected.omittedCount, 4);
  assert.deepEqual(collected.candidates.map((entry) => entry.family), ["ipv4", "ipv6"]);
});

test("uses small fixed-radius family dots, a separate search centre, and exact counts", () => {
  const leaflet = fakeLeaflet();
  const elements = mapElements();
  const view = mapViewModule.create(elements, leaflet, fakeDocument(), (callback) => callback());
  const counts = view.update(result({
    candidates: {
      ipv4: [candidate(), candidate({ longitude: 999 })],
      ipv6: [candidate({
        address_family: 6,
        ip_start: "2001:db8::",
        ip_end: "2001:db8::ffff",
        latitude: 3,
        longitude: 4,
      })],
    },
  }));

  assert.equal(counts.totalCount, 3);
  assert.equal(counts.plottedCount, 2);
  assert.equal(counts.omittedCount, 1);
  assert.equal(leaflet.state.mapCreations, 1);
  assert.equal(leaflet.state.mapOptions.crs, leaflet.CRS.EPSG4326);
  assert.equal(leaflet.state.mapOptions.preferCanvas, true);
  assert.equal(leaflet.state.mapOptions.minZoom, 1);
  assert.equal(leaflet.state.mapOptions.dragging, true);
  assert.equal(leaflet.state.mapOptions.touchZoom, true);
  assert.equal(leaflet.state.mapOptions.scrollWheelZoom, true);
  assert.equal(leaflet.state.zoomControlPosition, "bottomleft");
  assert.equal(leaflet.state.invalidateCount, 1);
  assert.equal(leaflet.state.graticuleLines, 0);
  assert.equal(leaflet.state.searchMarkers.length, 1);
  assert.deepEqual(leaflet.state.searchMarkers[0].coordinates, [1, 2]);
  assert.equal(leaflet.state.circleMarkers.length, 2);
  assert.deepEqual(leaflet.state.circleMarkers[0].coordinates, [0, 0]);
  assert.deepEqual(leaflet.state.circleMarkers[1].coordinates, [3, 4]);
  assert.equal(leaflet.state.circleMarkers[0].options.renderer, leaflet.state.renderer);
  assert.equal(leaflet.state.circleMarkers[1].options.renderer, leaflet.state.renderer);
  assert.equal(leaflet.state.circleMarkers[0].options.radius, 2.2);
  assert.equal(leaflet.state.circleMarkers[1].options.radius, 2.2);
  assert.equal(leaflet.state.circleMarkers[0].options.fillColor, "#38e1ff");
  assert.equal(leaflet.state.circleMarkers[1].options.fillColor, "#a78bfa");
  assert.notEqual(
    leaflet.state.circleMarkers[0].options.fillColor,
    leaflet.state.circleMarkers[1].options.fillColor,
  );
  assert.ok(leaflet.state.circleMarkers[0].options.weight < 1);
  assert.equal(
    elements.markerCountElement.textContent,
    "2 candidate records · 2 visible spots · 1 omitted",
  );
  assert.match(elements.statusElement.textContent, /1 IPv4, 1 IPv6/);
  assert.match(elements.statusElement.textContent, /1 omitted/);
  assert.equal(leaflet.state.fitBoundsCalls.length, 1);
  assert.equal(leaflet.state.fitBoundsCalls[0].bounds.coordinates.length, 3);

  view.update(result());
  assert.equal(leaflet.state.mapCreations, 1);
  assert.equal(leaflet.state.circleMarkers.length, 2);
  assert.equal(leaflet.state.featureGroups[0].layers.length, 2);
});

test("shows the centre for empty results and clears all markers when requested", () => {
  const leaflet = fakeLeaflet();
  const elements = mapElements();
  const view = mapViewModule.create(elements, leaflet, fakeDocument(), (callback) => callback());

  view.update({ latitude: 0, longitude: 0, candidates: { ipv4: [], ipv6: [] } });
  assert.equal(leaflet.state.searchMarkers.length, 1);
  assert.equal(leaflet.state.featureGroups[0].layers.length, 0);
  assert.equal(leaflet.state.featureGroups[1].layers.length, 1);
  assert.equal(elements.emptyElement.hidden, false);
  assert.match(elements.emptyElement.textContent, /No candidate associations were returned/);
  assert.match(elements.statusElement.textContent, /search centre is shown/i);

  view.clear();
  assert.equal(leaflet.state.featureGroups[0].layers.length, 0);
  assert.equal(leaflet.state.featureGroups[1].layers.length, 0);
  assert.equal(elements.emptyElement.hidden, false);
  assert.equal(elements.markerCountElement.textContent, "No search yet");
});

test("renders popup data through text nodes rather than interpreting dataset HTML", () => {
  const payload = '<img src=x onerror="alert(1)">';
  const popup = mapViewModule.createCandidatePopup(
    candidate({ city: payload }),
    "ipv4",
    fakeDocument(),
  );

  assert.match(flattenText(popup), new RegExp(payload.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
  assert.equal(findTags(popup, "img").length, 0);
  assert.match(flattenText(popup), /CANDIDATE_GEOGRAPHIC_ASSOCIATION/);
  assert.match(flattenText(popup), /192\.0\.2\.0/);
});

test("renders worldwide record popup dataset values as text nodes", () => {
  const payload = '<img src=x onerror="alert(1)">';
  const popup = mapViewModule.createWorldwideRecordPopup(
    {
      address_family: 4,
      ip_start: payload,
      city: payload,
    },
    fakeDocument(),
  );

  assert.match(flattenText(popup), new RegExp(payload.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
  assert.equal(findTags(popup, "img").length, 0);

  const leaflet = fakeLeaflet();
  const view = mapViewModule.create(mapElements(), leaflet, fakeDocument(), (callback) => callback());
  view.updateWorldwideRecords({
    records: [{
      address_family: 4,
      ip_start: payload,
      city: payload,
      latitude: 0,
      longitude: 0,
    }],
    total_count: 1,
  });
  assert.equal(typeof leaflet.state.circleMarkers.at(-1).popup, "object");
  assert.equal(findTags(leaflet.state.circleMarkers.at(-1).popup, "img").length, 0);
});

test("Pakistan search remains boundary-filtered and low zoom uses country summaries, not points", async () => {
  const leaflet = fakeLeaflet({ withCountryLayer: true });
  const { view } = await createMapView(leaflet);
  const inside = candidate({
    country: "PK",
    latitude: 24.8607,
    longitude: 67.0011,
  });
  const outside = candidate({
    country: "PK",
    latitude: 0,
    longitude: 0,
  });

  const counts = view.update({
    country: "PK",
    latitude: 24.8607,
    longitude: 67.0011,
    candidates: { ipv4: [inside, outside], ipv6: [] },
  });
  assert.equal(counts.plottedCount, 1);
  assert.equal(counts.omittedCount, 1);
  assert.deepEqual(leaflet.state.featureGroups[0].layers[0].coordinates, [
    inside.latitude,
    inside.longitude,
  ]);
  assert.equal(leaflet.state.featureGroups[0].layers[0].options.radius, 2.2);

  const circleMarkerCount = leaflet.state.circleMarkers.length;
  view.updateWorldwideCountrySummaries({
    country: "PK",
    family: "all",
    summaries: [
      { country_code: "PK", total_count: 9000, ipv4_count: 7000, ipv6_count: 2000 },
    ],
  });
  assert.equal(leaflet.state.circleMarkers.length, circleMarkerCount);
  assert.equal(leaflet.state.featureGroups[2].layers.length, 0);
  assert.equal(typeof leaflet.state.countryLayer.style, "function");
  const pakistan = leaflet.state.countryLayer.data.features.find(
    (feature) => feature.properties.iso2 === "PK",
  );
  assert.ok(leaflet.state.countryLayer.style(pakistan).fillOpacity > 0.64);
});

test("worldwide country selection zooms to real boundary bounds and preserves source aggregates", async () => {
  const leaflet = fakeLeaflet({ withCountryLayer: true });
  const { view, elements } = await createMapView(leaflet);

  assert.equal(view.zoomToCountry("IN"), true);
  assert.equal(leaflet.state.fitBoundsCalls.length, 1);
  assert.ok(leaflet.state.fitBoundsCalls[0].bounds.coordinates.length === 2);
  assert.equal(view.zoomToCountry("ZZ"), false);

  view.updateWorldwideCountrySummaries({
    family: "ipv4",
    database_record_count: 7_786_864,
    summaries: [
      { country_code: "IN", total_count: 100, ipv4_count: 70, ipv6_count: 30 },
    ],
  });
  assert.match(elements.countsElement.textContent, /DB records [\d,]+/);
  assert.match(elements.countsElement.textContent, /API returned 70/);
  assert.match(elements.countsElement.textContent, /visible spots 0/);
  assert.match(elements.statusElement.textContent, /DB-IP country aggregates/);
  assert.equal(leaflet.state.featureGroups[2].layers.length, 0);

  view.updateWorldwideCountrySummaries({
    country: "",
    summaries: [
      { country_code: "", total_count: 12, ipv4_count: 5, ipv6_count: 7 },
    ],
  });
  assert.match(elements.statusElement.textContent, /Unknown country: 1 country summaries/);
});

test("candidate focus uses its real DB-IP coordinates and updates selected marker styling", async () => {
  const leaflet = fakeLeaflet({ withCountryLayer: true });
  const { view, elements } = await createMapView(leaflet);
  const selected = candidate({ latitude: 28.6139, longitude: 77.209 });
  view.update({
    latitude: selected.latitude,
    longitude: selected.longitude,
    database_record_count: 7_786_864,
    returned_candidate_count: 1,
    candidates: { ipv4: [selected], ipv6: [] },
  });

  assert.equal(view.focusCandidate(selected), true);
  assert.deepEqual(leaflet.state.currentCenter, [selected.latitude, selected.longitude]);
  assert.equal(leaflet.state.currentZoom, 11);
  assert.equal(leaflet.state.circleMarkers.at(-1).style.color, "#e4fbff");
  assert.match(elements.countsElement.textContent, /API returned 1/);
  assert.equal(view.focusCandidate({ latitude: 100, longitude: 0 }), false);
});

test("groups co-located API records into one fixed-size dot and replaces old viewport dots", async () => {
  const leaflet = fakeLeaflet({ withCountryLayer: true });
  const { view, elements } = await createMapView(leaflet);
  const records = [
    {
      address_family: 4,
      ip_start: "203.0.113.1",
      country: "PK",
      latitude: 24.8607,
      longitude: 67.0011,
    },
    {
      address_family: 6,
      ip_start: "2001:db8::1",
      country: "PK",
      latitude: 24.8607,
      longitude: 67.0011,
    },
    {
      address_family: 4,
      ip_start: "198.51.100.1",
      country: "PK",
      latitude: 0,
      longitude: 0,
    },
  ];
  let selectedEntries = null;
  view.updateWorldwideRecords(
    {
      country: "PK",
      records,
      total_count: 100,
      ipv4_count: 60,
      ipv6_count: 40,
      database_record_count: 7_786_864,
    },
    (entries) => { selectedEntries = entries; },
  );

  const currentLayer = leaflet.state.featureGroups[2];
  assert.equal(currentLayer.layers.length, 1);
  assert.match(elements.countsElement.textContent, /filtered 100/);
  assert.match(elements.countsElement.textContent, /API returned 3/);
  assert.match(elements.countsElement.textContent, /clustered records 2/);
  const marker = currentLayer.layers[0];
  assert.deepEqual(marker.coordinates, [records[0].latitude, records[0].longitude]);
  assert.ok(marker.options.radius > 2.2);
  assert.equal(marker.tooltip, undefined);
  assert.match(flattenText(marker.popup), /2 candidate associations share these coordinates/);
  marker.events.click();
  assert.equal(selectedEntries.length, 2);

  const nextRecord = {
    address_family: 4,
    ip_start: "192.0.2.1",
    country: "PK",
    latitude: 33.6844,
    longitude: 73.0479,
  };
  view.updateWorldwideRecords({ country: "PK", records: [nextRecord] });
  assert.equal(currentLayer.layers.length, 1);
  assert.deepEqual(currentLayer.layers[0].coordinates, [
    nextRecord.latitude,
    nextRecord.longitude,
  ]);
  assert.equal(currentLayer.layers[0].options.radius, 2.2);
});

test("groups co-located IPv4 and IPv6 records and paginates safe popup details", () => {
  const leaflet = fakeLeaflet();
  const elements = mapElements();
  const view = mapViewModule.create(elements, leaflet, fakeDocument(), (callback) => callback());
  const records = Array.from({ length: 45 }, (_, index) =>
    candidate({
      address_family: index % 2 === 0 ? 4 : 6,
      ip_start: `198.51.100.${index}`,
    }),
  );
  view.update({
    latitude: 0,
    longitude: 0,
    candidates: {
      ipv4: records.filter((_, index) => index % 2 === 0),
      ipv6: records.filter((_, index) => index % 2 === 1),
    },
  });

  assert.equal(leaflet.state.circleMarkers.length, 1);
  assert.ok(leaflet.state.circleMarkers[0].options.radius > 2.2);
  leaflet.state.circleMarkers[0].events.click();

  const popup = leaflet.state.popups[0].content;
  assert.match(flattenText(popup), /45 candidate associations share these coordinates/);
  assert.match(flattenText(popup), /1-20 of 45/);
  const buttons = findTags(popup, "button");
  buttons[1].dispatch("click");
  assert.match(flattenText(popup), /21-40 of 45/);
  assert.match(flattenText(popup), /198\.51\.100\.1/);
});

test("satellite tiles stay disabled until a provider URL and attribution are configured", () => {
  const source = readFileSync(require.resolve("../../web/frontend/map-view.js"), "utf8");
  assert.match(source, /mapConfig\.satelliteEnabled\s*&&\s*mapConfig\.tileUrl\s*&&\s*mapConfig\.tileAttribution/);
  assert.equal(mapViewModule.mapConfig.tileUrl, "");
  assert.equal(mapViewModule.mapConfig.tileAttribution, "");
  assert.equal(mapViewModule.mapConfig.satelliteEnabled, false);
});

test("loads the full local country collection and retains Pakistan geometry", async () => {
  const assetPath = require.resolve(
    "../../web/frontend/data/ne_110m_admin_0_countries.geojson",
  );
  const collection = JSON.parse(readFileSync(assetPath, "utf8"));
  const leaflet = fakeLeaflet({ withCountryLayer: true });
  const elements = mapElements();
  const requests = [];
  const view = mapViewModule.create(
    elements,
    leaflet,
    fakeDocument(),
    (callback) => callback(),
    async (url, options) => {
      requests.push({ url, options });
      return { ok: true, json: async () => collection };
    },
  );

  assert.equal(await view.basemapReady, true);
  assert.deepEqual(requests.map((request) => request.url), [
    "/static/data/ne_110m_admin_0_countries.geojson",
  ]);
  assert.equal(requests[0].options.credentials, "same-origin");
  assert.equal(elements.basemapStatusElement.hidden, true);
  assert.equal(collection.features.length, 177);
  assert.equal(leaflet.state.countryLayer.data.features.length, 177);
  assert.ok(collection.features.some((feature) => feature.properties.iso2 === "PK"));
  assert.equal(leaflet.state.countryLayer.options.interactive, false);
  assert.match(leaflet.state.countryLayer.options.attribution, /Country boundaries.*Natural Earth/);
  assert.equal(leaflet.state.countryLayer.options.style.fillColor, "#0a1927");
  assert.equal(leaflet.state.panes["country-boundaries"].style.zIndex, "250");
  assert.equal(leaflet.state.panes["country-labels"], undefined);
  assert.equal(leaflet.state.countryLabelMarkers.length, 0);
  assert.equal(leaflet.state.graticuleLines, 0);
  assert.equal(leaflet.state.tileLayerCalls, 0);
  assert.equal(mapViewModule.mapConfig.tileUrl, "");
  assert.equal(mapViewModule.mapConfig.defaultCountry, "");
  assert.equal(mapViewModule.mapConfig.searchDefaultCountry, "");
  assert.deepEqual(mapViewModule.mapConfig.defaultCenter, [0, 0]);
  assert.equal(mapViewModule.mapConfig.defaultZoom, 1);
  assert.equal(mapViewModule.mapConfig.minZoom, 1);
  assert.equal(mapViewModule.mapConfig.satelliteEnabled, false);
});

test("defaults navigation to worldwide while retaining Pakistan as a country option", () => {
  const appSource = readFileSync(require.resolve("../../web/frontend/app.js"), "utf8");
  const htmlSource = readFileSync(require.resolve("../../web/frontend/index.html"), "utf8");

  assert.match(appSource, /let activeMode = "worldwide";/);
  assert.match(appSource, /let activeCountry = DEFAULT_WORLDWIDE_COUNTRY;/);
  assert.match(appSource, /params\.set\("country", activeCountry === "__unknown__" \? "" : activeCountry\)/);
  assert.match(htmlSource, /data-mode="worldwide" role="tab" aria-selected="true">WORLDWIDE/);
  assert.match(htmlSource, /<option value="" selected>All countries<\/option>/);
  assert.match(htmlSource, /<option value="PK">PK<\/option>/);
  assert.match(appSource, /unknownOption\.value = "__unknown__"/);
  assert.match(appSource, /activeCountry === "__unknown__" \? "" : activeCountry/);
  assert.equal(mapViewModule.mapConfig.defaultCountry, "");
  assert.equal(mapViewModule.mapConfig.searchDefaultCountry, "");
});

test("worldwide map refreshes on pan and zoom using bounded viewport data at higher detail", () => {
  const appSource = readFileSync(require.resolve("../../web/frontend/app.js"), "utf8");

  assert.match(appSource, /mapView\.map\.on\("moveend", scheduleWorldwideRefresh\)/);
  assert.match(appSource, /mapView\.map\.on\("zoomend", scheduleWorldwideRefresh\)/);
  assert.match(
    appSource,
    /const endpoint = detailed\s*\? "\/api\/worldwide\/records"\s*:\s*"\/api\/worldwide\/country-summaries"/,
  );
  assert.match(appSource, /limit: "500"/);
  assert.match(appSource, /params\.set\("country", activeCountry === "__unknown__" \? "" : activeCountry\)/);
});

test("uses worldwide map defaults and removes markers absent from a refreshed scope", () => {
  const leaflet = fakeLeaflet();
  const elements = mapElements();
  const view = mapViewModule.create(elements, leaflet, fakeDocument(), (callback) => callback());

  assert.deepEqual(mapViewModule.mapConfig.defaultCenter, [0, 0]);
  assert.equal(mapViewModule.mapConfig.defaultCountry, "");
  assert.equal(mapViewModule.mapConfig.defaultZoom, 1);
  assert.equal(leaflet.state.mapOptions.minZoom, 1);
  assert.equal(mapViewModule.mapConfig.satelliteEnabled, false);
  view.update(result());
  assert.equal(leaflet.state.featureGroups[0].layers.length, 2);

  view.update(result({
    candidates: {
      ipv4: [candidate()],
      ipv6: [],
    },
  }));
  assert.equal(leaflet.state.featureGroups[0].layers.length, 1);

  view.resetView();
  assert.deepEqual(
    leaflet.state.setViews.at(-1),
    { coordinates: [0, 0], zoom: 1 },
  );
});

test("renders all 10,000 retained candidates in scheduled Canvas batches", () => {
  const leaflet = fakeLeaflet();
  const elements = mapElements();
  let scheduledFrames = 0;
  const view = mapViewModule.create(
    elements,
    leaflet,
    fakeDocument(),
    (callback) => {
      scheduledFrames += 1;
      callback();
    },
  );
  const ipv4 = Array.from({ length: 5_000 }, (_, index) =>
    candidate({ latitude: (index % 80) - 40, longitude: (index % 170) - 85 }),
  );
  const ipv6 = Array.from({ length: 5_000 }, (_, index) =>
    candidate({
      address_family: 6,
      latitude: (index % 80) - 40,
      longitude: (index % 170) - 85,
    }),
  );

  const counts = view.update({
    latitude: 0,
    longitude: 0,
    candidates: { ipv4, ipv6 },
  });

  assert.equal(counts.plottedCount, 10_000);
  assert.equal(counts.omittedCount, 0);
  assert.equal(leaflet.state.circleMarkers.length, 1_360);
  assert.equal(scheduledFrames, 6);
  assert.equal(
    elements.markerCountElement.textContent,
    "10,000 candidate records · 1,360 visible spots · 0 omitted",
  );
});
