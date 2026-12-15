"use strict";

const GeographicMapView = (() => {
  const coordinateLimits = {
    latitude: [-90, 90],
    longitude: [-180, 180],
  };
  const familyStyles = {
    ipv4: {
      radius: 6,
      color: "#c5e1ff",
      fillColor: "#398eff",
      fillOpacity: 0.95,
      weight: 2,
    },
    ipv6: {
      radius: 8,
      color: "#e2d5ff",
      fillColor: "#875ce8",
      fillOpacity: 0.95,
      weight: 2,
      dashArray: "2 2",
    },
  };
  const mixedFamilyStyle = {
    radius: 9,
    color: "#d5fbff",
    fillColor: "#258fa2",
    fillOpacity: 0.95,
    weight: 3,
    dashArray: "3 2",
  };
  const renderBatchSize = 250;
  const popupPageSize = 20;

  function isValidCoordinate(latitude, longitude) {
    return (
      typeof latitude === "number" &&
      Number.isFinite(latitude) &&
      latitude >= coordinateLimits.latitude[0] &&
      latitude <= coordinateLimits.latitude[1] &&
      typeof longitude === "number" &&
      Number.isFinite(longitude) &&
      longitude >= coordinateLimits.longitude[0] &&
      longitude <= coordinateLimits.longitude[1]
    );
  }

  function collectCandidateMarkers(result) {
    const candidates = [];
    let totalCount = 0;
    let omittedCount = 0;

    for (const family of ["ipv4", "ipv6"]) {
      const familyCandidates = result?.candidates?.[family];
      if (!Array.isArray(familyCandidates)) {
        continue;
      }

      for (const candidate of familyCandidates) {
        totalCount += 1;
        if (
          !candidate ||
          typeof candidate !== "object" ||
          Array.isArray(candidate) ||
          !isValidCoordinate(candidate.latitude, candidate.longitude)
        ) {
          omittedCount += 1;
          continue;
        }
        candidates.push({ candidate, family });
      }
    }

    return { candidates, totalCount, omittedCount };
  }

  function hasValue(value) {
    return value !== null && value !== undefined && String(value).trim() !== "";
  }

  function formatCoordinate(value) {
    return typeof value === "number" && Number.isFinite(value)
      ? value.toFixed(5)
      : String(value);
  }

  function formatDistance(value) {
    return typeof value === "number" && Number.isFinite(value)
      ? `${value.toFixed(3)} km`
      : String(value);
  }

  function createCandidatePopup(candidate, family, documentRef = globalThis.document) {
    const familyName = family === "ipv4" ? "IPv4" : "IPv6";
    const content = documentRef.createElement("div");
    content.className = "candidate-map-popup";

    const heading = documentRef.createElement("strong");
    heading.className = "candidate-map-popup-title";
    heading.textContent = `${familyName} candidate association`;
    content.append(heading);

    const details = documentRef.createElement("dl");
    const fields = [
      ["Address family", hasValue(candidate.address_family)
        ? `${familyName} (${candidate.address_family})`
        : familyName],
      ["IP start", candidate.ip_start],
      ["IP end", candidate.ip_end],
      ["Country", candidate.country],
      ["Region", candidate.region],
      ["City", candidate.city],
      ["Dataset latitude", formatCoordinate(candidate.latitude)],
      ["Dataset longitude", formatCoordinate(candidate.longitude)],
      ["Distance", hasValue(candidate.distance_km)
        ? formatDistance(candidate.distance_km)
        : candidate.distance_km],
      ["Result classification", candidate.result_label],
    ];

    for (const [label, value] of fields) {
      if (!hasValue(value)) {
        continue;
      }
      const term = documentRef.createElement("dt");
      term.textContent = label;
      const description = documentRef.createElement("dd");
      description.textContent = String(value);
      details.append(term, description);
    }

    content.append(details);
    return content;
  }

  function groupCandidatesByCoordinate(candidates) {
    const groupsByCoordinate = new Map();
    for (const entry of candidates) {
      const { latitude, longitude } = entry.candidate;
      const key = `${latitude},${longitude}`;
      let group = groupsByCoordinate.get(key);
      if (!group) {
        group = { latitude, longitude, entries: [] };
        groupsByCoordinate.set(key, group);
      }
      group.entries.push(entry);
    }
    return [...groupsByCoordinate.values()];
  }

  function createGroupedCandidatePopup(entries, documentRef) {
    if (entries.length === 1) {
      return createCandidatePopup(entries[0].candidate, entries[0].family, documentRef);
    }

    const content = documentRef.createElement("div");
    content.className = "candidate-map-popup-group";
    const heading = documentRef.createElement("strong");
    heading.className = "candidate-map-popup-title";
    heading.textContent = `${entries.length.toLocaleString()} candidate associations share these coordinates`;
    content.append(heading);

    const recordList = documentRef.createElement("div");
    recordList.className = "candidate-map-popup-records";
    const controls = documentRef.createElement("div");
    controls.className = "candidate-map-popup-pagination";
    const previousButton = documentRef.createElement("button");
    previousButton.type = "button";
    previousButton.textContent = "Previous";
    previousButton.setAttribute("aria-label", "Show previous candidate records");
    const pageStatus = documentRef.createElement("span");
    const nextButton = documentRef.createElement("button");
    nextButton.type = "button";
    nextButton.textContent = "Next";
    nextButton.setAttribute("aria-label", "Show next candidate records");

    let page = 0;
    function renderPage() {
      const start = page * popupPageSize;
      const currentEntries = entries.slice(start, start + popupPageSize);
      recordList.replaceChildren();
      for (const entry of currentEntries) {
        recordList.append(
          createCandidatePopup(entry.candidate, entry.family, documentRef),
        );
      }
      const end = Math.min(start + currentEntries.length, entries.length);
      pageStatus.textContent = `${start + 1}-${end} of ${entries.length.toLocaleString()}`;
      previousButton.disabled = page === 0;
      nextButton.disabled = end >= entries.length;
    }

    previousButton.addEventListener("click", (event) => {
      event.stopPropagation();
      page = Math.max(0, page - 1);
      renderPage();
    });
    nextButton.addEventListener("click", (event) => {
      event.stopPropagation();
      page = Math.min(Math.ceil(entries.length / popupPageSize) - 1, page + 1);
      renderPage();
    });
    controls.append(previousButton, pageStatus, nextButton);
    content.append(recordList, controls);
    renderPage();
    return content;
  }

  function styleForGroup(group) {
    const families = new Set(group.entries.map((entry) => entry.family));
    if (families.size > 1) {
      return { ...mixedFamilyStyle };
    }
    const family = group.entries[0].family;
    const base = familyStyles[family];
    return {
      ...base,
      radius: group.entries.length > 1
        ? Math.min(12, base.radius + 2)
        : base.radius,
    };
  }

  function create(
    options,
    leaflet = globalThis.L || globalThis.leaflet,
    documentRef = globalThis.document,
    requestFrame = (callback) => globalThis.requestAnimationFrame(callback),
  ) {
    const map = leaflet.map(options.mapElement, {
      crs: leaflet.CRS.EPSG4326,
      preferCanvas: true,
      maxZoom: 12,
    });
    const candidateRenderer = leaflet.canvas({ padding: 0.5 });
    const graticule = leaflet.layerGroup().addTo(map);
    const candidateLayer = leaflet.featureGroup().addTo(map);
    const searchCentreLayer = leaflet.featureGroup().addTo(map);
    let renderGeneration = 0;

    for (let latitude = -90; latitude <= 90; latitude += 30) {
      leaflet.polyline(
        [[latitude, -180], [latitude, 180]],
        { color: "#41565b", opacity: 0.48, weight: 1, interactive: false },
      ).addTo(graticule);
    }
    for (let longitude = -180; longitude <= 180; longitude += 30) {
      leaflet.polyline(
        [[-90, longitude], [90, longitude]],
        { color: "#41565b", opacity: 0.48, weight: 1, interactive: false },
      ).addTo(graticule);
    }

    function setEmptyState(message, visible) {
      options.emptyElement.textContent = message;
      options.emptyElement.hidden = !visible;
    }

    function fitMap(coordinates) {
      if (coordinates.length === 0) {
        map.setView([0, 0], 1);
        return;
      }
      if (coordinates.length === 1) {
        map.setView(coordinates[0], 6);
        return;
      }

      const bounds = leaflet.latLngBounds(coordinates);
      const northEast = bounds.getNorthEast();
      const southWest = bounds.getSouthWest();
      const latitudeSpan = Math.abs(northEast.lat - southWest.lat);
      const longitudeSpan = Math.abs(northEast.lng - southWest.lng);
      if (latitudeSpan < 0.02 && longitudeSpan < 0.02) {
        map.setView(coordinates[0], 8);
        return;
      }
      map.fitBounds(bounds, { padding: [28, 28], maxZoom: 10 });
    }

    function clear() {
      renderGeneration += 1;
      candidateLayer.clearLayers();
      searchCentreLayer.clearLayers();
      options.markerCountElement.textContent = "No search yet";
      options.statusElement.textContent = "Map is ready for a geographic search.";
      setEmptyState("Run a search to plot the user-provided centre and candidate associations.", true);
      map.setView([0, 0], 1);
    }

    function update(result) {
      if (!result) {
        clear();
        return { totalCount: 0, plottedCount: 0, omittedCount: 0 };
      }

      renderGeneration += 1;
      const generation = renderGeneration;
      candidateLayer.clearLayers();
      searchCentreLayer.clearLayers();

      const centreValid = isValidCoordinate(result.latitude, result.longitude);
      const boundsCoordinates = [];
      if (centreValid) {
        const centre = [result.latitude, result.longitude];
        const centreIcon = leaflet.divIcon({
          className: "search-centre-icon",
          html: '<span aria-hidden="true"></span>',
          iconSize: [24, 24],
          iconAnchor: [12, 12],
        });
        const marker = leaflet.marker(centre, {
          icon: centreIcon,
          title: "Search centre — coordinates supplied by the user",
          alt: "Search centre supplied by the user",
          keyboard: true,
        });
        marker.bindPopup("Search centre: coordinates supplied by the user.");
        searchCentreLayer.addLayer(marker);
        boundsCoordinates.push(centre);
      }

      const collected = collectCandidateMarkers(result);
      const coordinateGroups = groupCandidatesByCoordinate(collected.candidates);
      const familyCounts = { ipv4: 0, ipv6: 0 };
      for (const entry of collected.candidates) {
        familyCounts[entry.family] += 1;
      }
      for (const group of coordinateGroups) {
        boundsCoordinates.push([group.latitude, group.longitude]);
      }

      const plottedCount = collected.candidates.length;
      const coordinateMarkerCount = coordinateGroups.length;
      options.markerCountElement.textContent = plottedCount > 0
        ? `Plotting ${plottedCount.toLocaleString()} candidates at ${coordinateMarkerCount.toLocaleString()} coordinates`
        : `0 candidate markers · ${collected.omittedCount} omitted`;

      const centreMessage = centreValid
        ? "The search centre is shown."
        : "The search-centre coordinates are invalid and were not plotted.";
      if (plottedCount === 0) {
        const emptyMessage = collected.totalCount === 0
          ? `No candidate associations were returned. ${centreMessage}`
          : `No candidate coordinates are valid; ${collected.omittedCount} candidate records were omitted. ${centreMessage}`;
        setEmptyState(emptyMessage, true);
      } else {
        setEmptyState("", false);
      }

      const truncationNote = result.candidates_truncated
        ? " This truncated response contains retained candidates only."
        : "";
      options.statusElement.textContent =
        `${plottedCount} valid candidate coordinates (${familyCounts.ipv4} IPv4, ${familyCounts.ipv6} IPv6); ` +
        `${collected.omittedCount} omitted. ${centreMessage}${truncationNote}`;

      fitMap(boundsCoordinates);
      if (plottedCount === 0) {
        options.markerCountElement.textContent =
          `0 candidate markers · ${collected.omittedCount} omitted`;
        return {
          totalCount: collected.totalCount,
          plottedCount,
          omittedCount: collected.omittedCount,
        };
      }

      let nextIndex = 0;
      function renderNextBatch() {
        if (generation !== renderGeneration) {
          return;
        }
        const batchEnd = Math.min(nextIndex + renderBatchSize, coordinateMarkerCount);
        for (; nextIndex < batchEnd; nextIndex += 1) {
          const group = coordinateGroups[nextIndex];
          const coordinates = [group.latitude, group.longitude];
          const marker = leaflet.circleMarker(
            coordinates,
            {
              ...styleForGroup(group),
              renderer: candidateRenderer,
              bubblingMouseEvents: false,
            },
          );
          marker.on("click", () => {
            leaflet.popup({ maxWidth: 390, maxHeight: 420 })
              .setLatLng(coordinates)
              .setContent(createGroupedCandidatePopup(group.entries, documentRef))
              .openOn(map);
          });
          candidateLayer.addLayer(marker);
        }

        if (nextIndex < coordinateMarkerCount) {
          requestFrame(renderNextBatch);
          return;
        }
        options.markerCountElement.textContent =
          `${plottedCount.toLocaleString()} candidate records · ${coordinateMarkerCount.toLocaleString()} coordinate markers · ${collected.omittedCount} omitted`;
        options.statusElement.textContent =
          `Map ready: ${plottedCount} candidate records at ${coordinateMarkerCount} coordinate markers ` +
          `(${familyCounts.ipv4} IPv4, ${familyCounts.ipv6} IPv6); ` +
          `${collected.omittedCount} omitted. ${centreMessage}${truncationNote}`;
      }

      requestFrame(renderNextBatch);
      return {
        totalCount: collected.totalCount,
        plottedCount,
        omittedCount: collected.omittedCount,
      };
    }

    clear();
    return Object.freeze({ clear, update, map });
  }

  return Object.freeze({
    collectCandidateMarkers,
    create,
    createCandidatePopup,
    isValidCoordinate,
  });
})();

globalThis.GeographicMapView = GeographicMapView;
if (typeof module === "object" && module.exports) {
  module.exports = GeographicMapView;
}
