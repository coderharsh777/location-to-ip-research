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

function fakeLeaflet() {
  const state = {
    mapCreations: 0,
    mapOptions: null,
    setViews: [],
    fitBoundsCalls: [],
    featureGroups: [],
    circleMarkers: [],
    searchMarkers: [],
    popups: [],
    renderer: { type: "canvas-renderer" },
    graticuleLines: 0,
  };
  const map = {
    setView(coordinates, zoom) {
      state.setViews.push({ coordinates, zoom });
      return this;
    },
    fitBounds(bounds, options) {
      state.fitBoundsCalls.push({ bounds, options });
      return this;
    },
  };

  function group() {
    return {
      layers: [],
      addTo() {
        return this;
      },
      addLayer(layer) {
        this.layers.push(layer);
        return this;
      },
      clearLayers() {
        this.layers = [];
      },
    };
  }

  function marker(coordinates, options) {
    return {
      coordinates,
      options,
      popup: null,
      events: {},
      bindPopup(content) {
        this.popup = content;
        return this;
      },
      on(eventName, callback) {
        this.events[eventName] = callback;
        return this;
      },
    };
  }

  const leaflet = {
    CRS: { EPSG4326: { code: "EPSG:4326" } },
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
      state.searchMarkers.push(created);
      return created;
    },
    circleMarker(coordinates, options) {
      const created = marker(coordinates, options);
      state.circleMarkers.push(created);
      return created;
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
  return leaflet;
}

function mapElements() {
  return {
    mapElement: fakeElement("div"),
    markerCountElement: fakeElement("span"),
    emptyElement: fakeElement("p"),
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

test("creates differentiated Canvas markers, a separate search centre, and exact counts", () => {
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
  assert.equal(leaflet.state.graticuleLines, 20);
  assert.equal(leaflet.state.searchMarkers.length, 1);
  assert.deepEqual(leaflet.state.searchMarkers[0].coordinates, [1, 2]);
  assert.equal(leaflet.state.circleMarkers.length, 2);
  assert.deepEqual(leaflet.state.circleMarkers[0].coordinates, [0, 0]);
  assert.deepEqual(leaflet.state.circleMarkers[1].coordinates, [3, 4]);
  assert.equal(leaflet.state.circleMarkers[0].options.renderer, leaflet.state.renderer);
  assert.equal(leaflet.state.circleMarkers[1].options.renderer, leaflet.state.renderer);
  assert.notEqual(leaflet.state.circleMarkers[0].options.radius, leaflet.state.circleMarkers[1].options.radius);
  assert.ok(leaflet.state.circleMarkers[1].options.dashArray);
  assert.equal(
    elements.markerCountElement.textContent,
    "2 candidate records · 2 coordinate markers · 1 omitted",
  );
  assert.match(elements.statusElement.textContent, /1 IPv4, 1 IPv6/);
  assert.match(elements.statusElement.textContent, /1 omitted/);
  assert.equal(leaflet.state.fitBoundsCalls.length, 1);
  assert.equal(leaflet.state.fitBoundsCalls[0].bounds.coordinates.length, 3);

  view.update(result());
  assert.equal(leaflet.state.mapCreations, 1);
  assert.equal(leaflet.state.circleMarkers.length, 4);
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
  assert.equal(leaflet.state.circleMarkers[0].options.radius, 9);
  assert.ok(leaflet.state.circleMarkers[0].options.dashArray);
  leaflet.state.circleMarkers[0].events.click();

  const popup = leaflet.state.popups[0].content;
  assert.match(flattenText(popup), /45 candidate associations share these coordinates/);
  assert.match(flattenText(popup), /1-20 of 45/);
  const buttons = findTags(popup, "button");
  buttons[1].dispatch("click");
  assert.match(flattenText(popup), /21-40 of 45/);
  assert.match(flattenText(popup), /198\.51\.100\.1/);
});

test("map source has no tile layer or external URL configuration", () => {
  const source = readFileSync(require.resolve("../../web/frontend/map-view.js"), "utf8");
  assert.doesNotMatch(source, /tileLayer|https?:\/\//i);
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
    "10,000 candidate records · 1,360 coordinate markers · 0 omitted",
  );
});
