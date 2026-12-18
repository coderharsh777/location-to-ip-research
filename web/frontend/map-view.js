"use strict";

const GeographicMapView = (() => {
  const mapConfig = Object.freeze({
    tileUrl: "",
    tileAttribution: "",
    countryGeoJsonUrl: "/static/data/ne_110m_admin_0_countries.geojson",
    defaultCenter: [0, 0],
    defaultCountry: "",
    searchDefaultCountry: "",
    minZoom: 1,
    defaultZoom: 1,
    maxZoom: 12,
    satelliteEnabled: false,
    satelliteUnavailableMessage: "Satellite imagery unavailable · no provider configured",
  });
  const coordinateLimits = {
    latitude: [-90, 90],
    longitude: [-180, 180],
  };
  const familyStyles = {
    ipv4: {
      radius: 2.2,
      color: "#38e1ff",
      fillColor: "#38e1ff",
      opacity: 0.92,
      fillOpacity: 0.82,
      weight: 0.9,
    },
    ipv6: {
      radius: 2.2,
      color: "#a78bfa",
      fillColor: "#a78bfa",
      opacity: 0.92,
      fillOpacity: 0.82,
      weight: 0.9,
    },
  };
  const mixedFamilyStyle = {
    radius: 2.2,
    color: "#b9f4f4",
    fillColor: "#4caeb2",
    opacity: 0.75,
    fillOpacity: 0.8,
    weight: 0.65,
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

  function ringContainsCoordinate(ring, longitude, latitude) {
    if (!Array.isArray(ring) || ring.length < 4) {
      return false;
    }

    let inside = false;
    for (let index = 0, previous = ring.length - 1; index < ring.length; previous = index, index += 1) {
      const [x1, y1] = ring[previous];
      const [x2, y2] = ring[index];
      const cross = (longitude - x1) * (y2 - y1) - (latitude - y1) * (x2 - x1);
      if (
        Math.abs(cross) < 1e-10 &&
        longitude >= Math.min(x1, x2) - 1e-10 &&
        longitude <= Math.max(x1, x2) + 1e-10 &&
        latitude >= Math.min(y1, y2) - 1e-10 &&
        latitude <= Math.max(y1, y2) + 1e-10
      ) {
        return true;
      }

      if ((y1 > latitude) !== (y2 > latitude)) {
        const crossingLongitude = ((x2 - x1) * (latitude - y1)) / (y2 - y1) + x1;
        if (longitude < crossingLongitude) {
          inside = !inside;
        }
      }
    }
    return inside;
  }

  function geometryContainsCoordinate(geometry, latitude, longitude) {
    if (!isValidCoordinate(latitude, longitude) || !geometry) {
      return false;
    }
    const polygons = geometry.type === "Polygon"
      ? [geometry.coordinates]
      : geometry.type === "MultiPolygon"
        ? geometry.coordinates
        : [];
    return polygons.some((polygon) =>
      Array.isArray(polygon) &&
      polygon.length > 0 &&
      ringContainsCoordinate(polygon[0], longitude, latitude) &&
      !polygon.slice(1).some((hole) => ringContainsCoordinate(hole, longitude, latitude)),
    );
  }

  function geometryBounds(geometry) {
    const bounds = { west: 180, south: 90, east: -180, north: -90 };
    function visit(coordinates) {
      if (!Array.isArray(coordinates)) {
        return;
      }
      if (
        coordinates.length >= 2 &&
        typeof coordinates[0] === "number" &&
        typeof coordinates[1] === "number"
      ) {
        bounds.west = Math.min(bounds.west, coordinates[0]);
        bounds.east = Math.max(bounds.east, coordinates[0]);
        bounds.south = Math.min(bounds.south, coordinates[1]);
        bounds.north = Math.max(bounds.north, coordinates[1]);
        return;
      }
      for (const child of coordinates) {
        visit(child);
      }
    }
    visit(geometry?.coordinates);
    return bounds.west <= bounds.east && bounds.south <= bounds.north
      ? bounds
      : null;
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

  function createWorldwideRecordPopup(record, documentRef = globalThis.document) {
    const content = documentRef.createElement("div");
    const heading = documentRef.createElement("strong");
    heading.textContent = `${record.address_family === 6 ? "IPv6" : "IPv4"} ${record.ip_start || ""}`;
    content.append(heading);
    const location = documentRef.createElement("div");
    location.textContent =
      record.city || record.region || record.country || "Coordinate association";
    content.append(location);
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

  function clusterCellSize(zoom) {
    if (zoom < 4) {
      return 48;
    }
    if (zoom < 7) {
      return 34;
    }
    if (zoom < 9) {
      return 20;
    }
    if (zoom < 11) {
      return 12;
    }
    return 0;
  }

  function groupCandidatesAtZoom(candidates, map, zoom) {
    const cellSize = clusterCellSize(zoom);
    if (cellSize === 0 || typeof map.latLngToContainerPoint !== "function") {
      return groupCandidatesByCoordinate(candidates);
    }

    const groups = new Map();
    for (const entry of candidates) {
      const { latitude, longitude } = entry.candidate;
      const point = map.latLngToContainerPoint([latitude, longitude]);
      const key = Number.isFinite(point?.x) && Number.isFinite(point?.y)
        ? `${Math.floor(point.x / cellSize)}:${Math.floor(point.y / cellSize)}`
        : `coordinate:${latitude},${longitude}`;
      let group = groups.get(key);
      if (!group) {
        group = { latitude, longitude, entries: [] };
        groups.set(key, group);
      }
      group.entries.push(entry);
    }
    return [...groups.values()];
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
    const base = families.size > 1
      ? mixedFamilyStyle
      : familyStyles[group.entries[0].family];
    if (group.entries.length <= 1) {
      return { ...base };
    }
    return {
      ...base,
      radius: Math.min(13, 3.5 + Math.sqrt(group.entries.length) * 1.4),
      weight: 1.2,
      fillOpacity: Math.min(0.94, base.fillOpacity + 0.08),
    };
  }

  function groupCountLabel(group) {
    const ipv4 = group.entries.filter((entry) => entry.family === "ipv4").length;
    const ipv6 = group.entries.length - ipv4;
    return `${group.entries.length.toLocaleString()} DB-IP records · IPv4 ${ipv4.toLocaleString()} · IPv6 ${ipv6.toLocaleString()}`;
  }

  function formatCount(value) {
    return Number.isSafeInteger(value) && value >= 0
      ? value.toLocaleString()
      : "Unknown";
  }

  function updateCountDisplay(element, counts) {
    if (!element) {
      return;
    }
    element.textContent =
      `DB records ${formatCount(counts.databaseRecordCount)} · ` +
      `API returned ${formatCount(counts.apiReturnedCount)} · ` +
      `filtered ${formatCount(counts.filteredCount)} · ` +
      `visible spots ${formatCount(counts.visibleSpots)} · ` +
      `clustered records ${formatCount(counts.clusteredRecords)}`;
  }

  function candidateIdentity(candidate, family) {
    const ipStart = hasValue(candidate?.ip_start) ? String(candidate.ip_start) : "";
    const ipEnd = hasValue(candidate?.ip_end) ? String(candidate.ip_end) : "";
    const latitude = candidate?.latitude;
    const longitude = candidate?.longitude;
    return `${family}:${ipStart}:${ipEnd}:${latitude}:${longitude}`;
  }

  function create(
    options,
    leaflet = globalThis.L || globalThis.leaflet,
    documentRef = globalThis.document,
    requestFrame = (callback) => globalThis.requestAnimationFrame(callback),
    fetchImpl = typeof leaflet?.geoJSON === "function"
      ? globalThis.fetch?.bind(globalThis)
      : undefined,
  ) {
    const map = leaflet.map(options.mapElement, {
      crs: leaflet.CRS.EPSG4326,
      preferCanvas: true,
      minZoom: mapConfig.minZoom,
      maxZoom: mapConfig.maxZoom,
      zoomControl: false,
      dragging: true,
      touchZoom: true,
      scrollWheelZoom: true,
      doubleClickZoom: true,
    });
    const countryPane = map.createPane("country-boundaries");
    countryPane.style.zIndex = "250";
    countryPane.style.pointerEvents = "none";
    const candidatePane = map.createPane("candidate-markers");
    candidatePane.style.zIndex = "450";
    if (
      mapConfig.satelliteEnabled &&
      mapConfig.tileUrl &&
      mapConfig.tileAttribution &&
      typeof leaflet.tileLayer === "function"
    ) {
      leaflet.tileLayer(mapConfig.tileUrl, {
        attribution: mapConfig.tileAttribution,
        maxZoom: mapConfig.maxZoom,
      }).addTo(map);
    }
    if (leaflet.control && typeof leaflet.control.zoom === "function") {
      leaflet.control.zoom({ position: "bottomleft" }).addTo(map);
    }
    const candidateRenderer = leaflet.canvas({
      padding: 0.5,
      pane: "candidate-markers",
    });
    const candidateLayer = leaflet.featureGroup().addTo(map);
    const searchCentreLayer = leaflet.featureGroup().addTo(map);
    const worldwideLayer = leaflet.featureGroup().addTo(map);
    let renderGeneration = 0;
    let pakistanGeometry = null;
    let countryBoundaryLayer = null;
    let countrySummaries = new Map();
    let summaryFamily = "all";
    let summaryMaximum = 1;
    const coordinateMarkers = new Map();
    const markerStates = new Map();
    let selectedCoordinate = null;
    let lastSearchResult = null;
    const countryBounds = new Map();
    candidatePane.style.filter =
      "drop-shadow(0 0 4px rgba(56, 225, 255, 0.4)) drop-shadow(0 0 5px rgba(167, 139, 250, 0.22))";

    map.setView(mapConfig.defaultCenter, mapConfig.defaultZoom);

    function showBasemapError(error) {
      console.error("The local country boundaries could not be loaded.", error);
      if (options.basemapStatusElement) {
        options.basemapStatusElement.textContent =
          "Worldwide country boundaries are unavailable. Check the bundled local asset.";
        options.basemapStatusElement.hidden = false;
      }
    }

    function initializeCountryBoundaries(collection) {
      if (
        collection?.type !== "FeatureCollection" ||
        !Array.isArray(collection.features) ||
        collection.features.length === 0
      ) {
        throw new Error("The local country boundaries are not a GeoJSON FeatureCollection.");
      }

      const pakistan = collection.features.find(
        (feature) => feature?.properties?.iso2 === "PK",
      );
      if (!pakistan) {
        throw new Error("The local boundaries do not contain Pakistan.");
      }
      pakistanGeometry = pakistan.geometry;
      for (const feature of collection.features) {
        const code = feature?.properties?.iso2;
        const bounds = geometryBounds(feature?.geometry);
        if (typeof code === "string" && bounds) {
          countryBounds.set(code, bounds);
        }
      }

      countryBoundaryLayer = leaflet.geoJSON(collection, {
        pane: "country-boundaries",
        style: {
          color: "#344b60",
          opacity: 0.76,
          weight: 0.55,
          fillColor: "#0a1927",
          fillOpacity: 0.64,
        },
        interactive: false,
        bubblingMouseEvents: false,
        attribution: "Country boundaries: Natural Earth (public domain)",
      }).addTo(map);
    }

    const basemapReady = (async () => {
      try {
        if (typeof leaflet.geoJSON !== "function" && typeof fetchImpl !== "function") {
          return false;
        }
        if (typeof fetchImpl !== "function" || typeof leaflet.geoJSON !== "function") {
          throw new Error("Local GeoJSON loading is unavailable in this browser.");
        }
        const response = await fetchImpl(mapConfig.countryGeoJsonUrl, {
          credentials: "same-origin",
        });
        if (!response.ok) {
          throw new Error(`Local basemap request failed with HTTP ${response.status}.`);
        }
        initializeCountryBoundaries(await response.json());
        if (options.basemapStatusElement) {
          options.basemapStatusElement.hidden = true;
        }
        return true;
      } catch (error) {
        showBasemapError(error);
        return false;
      }
    })();

    if (typeof map.on === "function") {
      map.on("click", () => {
        if (selectedCoordinate && typeof coordinateMarkers.get(selectedCoordinate)?.setStyle === "function") {
          const previousGroup = markerStates.get(selectedCoordinate)?.group;
          if (previousGroup) {
            coordinateMarkers.get(selectedCoordinate).setStyle(styleForGroup(previousGroup));
          }
        }
        selectedCoordinate = null;
        if (typeof options.onEmptyClick === "function") {
          options.onEmptyClick();
        }
      });
      map.on("zoomend", () => {
        if (lastSearchResult) {
          update(lastSearchResult, false);
        }
      });
    }

    function setEmptyState(message, visible) {
      options.emptyElement.textContent = message;
      options.emptyElement.hidden = !visible;
    }

    function isPakistanPoint(payload, latitude, longitude) {
      return payload?.country !== "PK" ||
        geometryContainsCoordinate(pakistanGeometry, latitude, longitude);
    }

    function fitMap(coordinates) {
      if (coordinates.length === 0) {
        map.setView(mapConfig.defaultCenter, mapConfig.defaultZoom);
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
      lastSearchResult = null;
      candidateLayer.clearLayers();
      searchCentreLayer.clearLayers();
      coordinateMarkers.clear();
      markerStates.clear();
      selectedCoordinate = null;
      options.markerCountElement.textContent = "No search yet";
      options.statusElement.textContent = "Map is ready for a geographic search.";
      setEmptyState("Run a search to plot the user-provided centre and candidate associations.", true);
      updateCountDisplay(options.countsElement, {
        databaseRecordCount: null,
        apiReturnedCount: 0,
        filteredCount: 0,
        visibleSpots: 0,
        clusteredRecords: 0,
      });
      map.setView(mapConfig.defaultCenter, mapConfig.defaultZoom);
    }

    function update(result, fitBounds = true) {
      if (!result) {
        clear();
        return { totalCount: 0, plottedCount: 0, omittedCount: 0 };
      }

      renderGeneration += 1;
      const generation = renderGeneration;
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
      const candidates = result.country === "PK"
        ? collected.candidates.filter(({ candidate }) =>
          geometryContainsCoordinate(pakistanGeometry, candidate.latitude, candidate.longitude),
        )
        : collected.candidates;
      const omittedCount = collected.omittedCount + collected.candidates.length - candidates.length;
      for (const entry of candidates) {
        boundsCoordinates.push([entry.candidate.latitude, entry.candidate.longitude]);
      }
      if (fitBounds) {
        fitMap(boundsCoordinates);
      }
      const coordinateGroups = groupCandidatesAtZoom(candidates, map, map.getZoom());
      const activeCoordinateKeys = new Set(
        coordinateGroups.map((group) => `${group.latitude},${group.longitude}`),
      );
      for (const [key, marker] of coordinateMarkers) {
        if (!activeCoordinateKeys.has(key)) {
          if (typeof candidateLayer.removeLayer === "function") {
            candidateLayer.removeLayer(marker);
          }
          coordinateMarkers.delete(key);
          markerStates.delete(key);
        }
      }
      const familyCounts = { ipv4: 0, ipv6: 0 };
      for (const entry of candidates) {
        familyCounts[entry.family] += 1;
      }
      const plottedCount = candidates.length;
      const coordinateMarkerCount = coordinateGroups.length;
      options.markerCountElement.textContent = plottedCount > 0
        ? `Plotting ${plottedCount.toLocaleString()} records at ${coordinateMarkerCount.toLocaleString()} spots`
        : `0 candidate markers · ${omittedCount} omitted`;

      const centreMessage = centreValid
        ? "The search centre is shown."
        : "The search-centre coordinates are invalid and were not plotted.";
      if (plottedCount === 0) {
        const emptyMessage = collected.totalCount === 0
          ? `No candidate associations were returned. ${centreMessage}`
          : `No candidate coordinates are valid or inside the selected country; ${omittedCount} candidate records were omitted. ${centreMessage}`;
        setEmptyState(emptyMessage, true);
      } else {
        setEmptyState("", false);
      }

      const truncationNote = result.candidates_truncated
        ? " This truncated response contains retained candidates only."
        : "";
      options.statusElement.textContent =
        `${plottedCount} valid candidate records (${familyCounts.ipv4} IPv4, ${familyCounts.ipv6} IPv6); ` +
        `${omittedCount} omitted. ${centreMessage}${truncationNote}`;

      lastSearchResult = result;
      const clusteredRecords = coordinateGroups.reduce(
        (count, group) => count + (group.entries.length > 1 ? group.entries.length : 0),
        0,
      );
      updateCountDisplay(options.countsElement, {
        databaseRecordCount: result.database_record_count,
        apiReturnedCount: result.returned_candidate_count ?? collected.totalCount,
        filteredCount: collected.totalCount,
        visibleSpots: coordinateMarkerCount,
        clusteredRecords,
      });
      if (plottedCount === 0) {
        options.markerCountElement.textContent =
          `0 candidate markers · ${omittedCount} omitted`;
        return {
          totalCount: collected.totalCount,
          plottedCount,
          omittedCount,
          visibleSpots: coordinateMarkerCount,
          clusteredRecords,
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
          const key = `${group.latitude},${group.longitude}`;
          let marker = coordinateMarkers.get(key);
          if (!marker) {
                const markerState = { group };
            marker = leaflet.circleMarker(
              coordinates,
              {
                ...styleForGroup(group),
                renderer: candidateRenderer,
                bubblingMouseEvents: false,
              },
            );
            marker.on("click", () => {
              const previousMarker = coordinateMarkers.get(selectedCoordinate);
              const previousGroup = markerStates.get(selectedCoordinate)?.group;
              if (previousMarker && previousGroup && typeof previousMarker.setStyle === "function") {
                previousMarker.setStyle(styleForGroup(previousGroup));
              }
              selectedCoordinate = key;
              if (typeof marker.setStyle === "function") {
                marker.setStyle({
                  ...styleForGroup(markerState.group),
                  color: "#38e1ff",
                  weight: 1.2,
                });
              }
              if (typeof options.onCandidateSelect === "function") {
                options.onCandidateSelect(markerState.group.entries, markerState.group);
              }
              leaflet.popup({ maxWidth: 390, maxHeight: 420 })
                .setLatLng(coordinates)
                .setContent(createGroupedCandidatePopup(markerState.group.entries, documentRef))
                .openOn(map);
            });
            candidateLayer.addLayer(marker);
            coordinateMarkers.set(key, marker);
            markerStates.set(key, markerState);
          } else {
            markerStates.get(key).group = group;
            if (typeof marker.setStyle === "function") {
              const style = styleForGroup(group);
              marker.setStyle(selectedCoordinate === key
                ? { ...style, color: "#e4fbff", weight: 1.2 }
                : style);
            }
          }
          if (group.entries.length >= 10) {
            if (typeof marker.setTooltipContent === "function") {
              marker.setTooltipContent(groupCountLabel(group));
            } else if (typeof marker.bindTooltip === "function") {
              marker.bindTooltip(groupCountLabel(group), {
                permanent: true,
                direction: "center",
                className: "map-cluster-tooltip",
              });
            }
          } else if (typeof marker.unbindTooltip === "function") {
            marker.unbindTooltip();
          }
        }

        if (nextIndex < coordinateMarkerCount) {
          requestFrame(renderNextBatch);
          return;
        }
        options.markerCountElement.textContent =
          `${plottedCount.toLocaleString()} candidate records · ${coordinateMarkerCount.toLocaleString()} visible spots · ${omittedCount.toLocaleString()} omitted`;
        options.statusElement.textContent =
          `Map ready: ${plottedCount} filtered records at ${coordinateMarkerCount} visible spots ` +
          `(${familyCounts.ipv4} IPv4, ${familyCounts.ipv6} IPv6); ` +
          `${clusteredRecords.toLocaleString()} records clustered · ${omittedCount} omitted. ` +
          `${centreMessage}${truncationNote}`;
      }

      requestFrame(renderNextBatch);
      return {
        totalCount: collected.totalCount,
        plottedCount,
        omittedCount,
        visibleSpots: coordinateMarkerCount,
        clusteredRecords,
      };
    }

    function clearWorldwide() {
      worldwideLayer.clearLayers();
      countrySummaries = new Map();
      countryBoundaryLayer?.setStyle({
        color: "#344b60",
        opacity: 0.76,
        weight: 0.55,
        fillColor: "#0a1927",
        fillOpacity: 0.64,
      });
      options.markerCountElement.textContent = "Worldwide map mode";
      setEmptyState("", false);
    }

    function updateWorldwideCountrySummaries(payload) {
      worldwideLayer.clearLayers();
      setEmptyState("", false);
      countrySummaries = new Map(
        (Array.isArray(payload?.summaries) ? payload.summaries : [])
          .map((summary) => [String(summary.country_code), summary]),
      );
      summaryFamily = payload?.family || "all";
      const summaryValue = (summary) => summaryFamily === "ipv4"
        ? summary.ipv4_count
        : summaryFamily === "ipv6"
          ? summary.ipv6_count
          : summary.total_count;
      summaryMaximum = Math.max(
        1,
        ...[...countrySummaries.values()].map((summary) => summaryValue(summary) || 0),
      );
      countryBoundaryLayer?.setStyle((feature) => {
        const summary = countrySummaries.get(String(feature?.properties?.iso2 || ""));
        const count = summary ? summaryValue(summary) || 0 : 0;
        if (!count) {
          return {
            color: "#344b60",
            opacity: 0.76,
            weight: 0.55,
            fillColor: "#0a1927",
            fillOpacity: 0.64,
          };
        }
        const intensity = Math.log1p(count) / Math.log1p(summaryMaximum);
        return {
          color: "#4b8aa1",
          opacity: 0.86,
          weight: 0.7,
          fillColor: "#1687a5",
          fillOpacity: 0.18 + intensity * 0.52,
        };
      });
      const countryLabel = payload?.country === ""
        ? "Unknown country"
        : payload?.country === "PK"
          ? "Pakistan"
          : payload?.country || "Worldwide";
      const countryCount = [...countrySummaries.values()].filter(
        (summary) => summaryValue(summary) > 0,
      ).length;
      options.markerCountElement.textContent =
        `${countryCount.toLocaleString()} ${countryLabel} country summaries`;
      const ipv4Count = [...countrySummaries.values()].reduce(
        (total, summary) => total + (summary.ipv4_count || 0),
        0,
      );
      const ipv6Count = [...countrySummaries.values()].reduce(
        (total, summary) => total + (summary.ipv6_count || 0),
        0,
      );
      const aggregateRecordCount = summaryFamily === "ipv4"
        ? ipv4Count
        : summaryFamily === "ipv6"
          ? ipv6Count
          : ipv4Count + ipv6Count;
      updateCountDisplay(options.countsElement, {
        databaseRecordCount: payload?.database_record_count,
        apiReturnedCount: aggregateRecordCount,
        filteredCount: aggregateRecordCount,
        visibleSpots: 0,
        clusteredRecords: 0,
      });
      options.statusElement.textContent =
        `${countryLabel}: ${countryCount.toLocaleString()} country summaries · ` +
        `${ipv4Count.toLocaleString()} IPv4 · ${ipv6Count.toLocaleString()} IPv6 · ` +
        `DB-IP country aggregates; individual spots load at zoom 9+`;
    }

    function updateWorldwideRecords(payload, onRecordSelect) {
      worldwideLayer.clearLayers();
      setEmptyState("", false);
      const countryLabel = payload?.country === ""
        ? "Unknown country"
        : payload?.country === "PK"
          ? "Pakistan"
          : payload?.country || "All countries";
      const records = Array.isArray(payload?.records) ? payload.records : [];
      const visibleEntries = [];
      for (const record of records) {
        if (
          !isValidCoordinate(record.latitude, record.longitude) ||
          !isPakistanPoint(payload, record.latitude, record.longitude)
        ) {
          continue;
        }
        const family = record.address_family === 6 ? "ipv6" : "ipv4";
        visibleEntries.push({ candidate: record, family });
      }

      const coordinateGroups = groupCandidatesAtZoom(visibleEntries, map, map.getZoom());
      for (const group of coordinateGroups) {
        const marker = leaflet.circleMarker(
          [group.latitude, group.longitude],
          {
            ...styleForGroup(group),
            renderer: candidateRenderer,
            bubblingMouseEvents: false,
          },
        );
        if (typeof marker.bindPopup === "function") {
          marker.bindPopup(createGroupedCandidatePopup(group.entries, documentRef));
        }
        if (group.entries.length >= 10 && typeof marker.bindTooltip === "function") {
          marker.bindTooltip(groupCountLabel(group), {
            permanent: true,
            direction: "center",
            className: "map-cluster-tooltip",
          });
        }
        marker.on("click", () => {
          if (typeof onRecordSelect === "function") {
            onRecordSelect(group.entries, group);
          }
        });
        worldwideLayer.addLayer(marker);
      }
      const ipv4Count = payload?.ipv4_count ?? visibleEntries.filter(
        (entry) => entry.family === "ipv4",
      ).length;
      const ipv6Count = payload?.ipv6_count ?? (
        visibleEntries.length - visibleEntries.filter((entry) => entry.family === "ipv4").length
      );
      const filteredRecordCount = payload?.total_count ?? records.length;
      const clusteredRecords = coordinateGroups.reduce(
        (count, group) => count + (group.entries.length > 1 ? group.entries.length : 0),
        0,
      );
      const omittedOutsideBoundary = records.length - visibleEntries.length;
      updateCountDisplay(options.countsElement, {
        databaseRecordCount: payload?.database_record_count,
        apiReturnedCount: records.length,
        filteredCount: filteredRecordCount,
        visibleSpots: coordinateGroups.length,
        clusteredRecords,
      });
      options.markerCountElement.textContent =
        `${coordinateGroups.length.toLocaleString()} visible spots · ` +
        `${visibleEntries.length.toLocaleString()} of ${records.length.toLocaleString()} returned ${countryLabel} records`;
      options.statusElement.textContent =
        `${countryLabel} viewport: ${filteredRecordCount.toLocaleString()} matching DB-IP records; ` +
        `${visibleEntries.length.toLocaleString()} returned records at ` +
        `${coordinateGroups.length.toLocaleString()} visible spots · ` +
        `${ipv4Count.toLocaleString()} IPv4 · ${ipv6Count.toLocaleString()} IPv6` +
        ` · ${clusteredRecords.toLocaleString()} records clustered` +
        (omittedOutsideBoundary > 0
          ? ` · ${omittedOutsideBoundary.toLocaleString()} ${payload?.country === "PK" ? "invalid or outside the Pakistan boundary" : "invalid-coordinate"} records omitted`
          : "") +
        (payload?.truncated ? " · response capped; zoom in to load finer detail" : "");
    }

    function zoomToCountry(country) {
      const bounds = countryBounds.get(country);
      if (!bounds) {
        return false;
      }
      map.fitBounds(
        leaflet.latLngBounds([
          [bounds.south, bounds.west],
          [bounds.north, bounds.east],
        ]),
        { padding: [28, 28], maxZoom: 6 },
      );
      return true;
    }

    function focusCandidate(candidate) {
      if (!candidate || !isValidCoordinate(candidate.latitude, candidate.longitude)) {
        return false;
      }
      selectedCoordinate = `${candidate.latitude},${candidate.longitude}`;
      const zoom = Math.max(map.getZoom(), 11);
      map.setView([candidate.latitude, candidate.longitude], zoom, { animate: true });
      if (lastSearchResult) {
        update(lastSearchResult, false);
      }
      return true;
    }

    function resetView() {
      map.setView(mapConfig.defaultCenter, mapConfig.defaultZoom);
    }

    clear();
    const invalidateSize = () => {
      if (typeof map.invalidateSize === "function") {
        map.invalidateSize({ pan: false });
      }
    };
    if (typeof globalThis.ResizeObserver === "function") {
      const resizeObserver = new globalThis.ResizeObserver(invalidateSize);
      resizeObserver.observe(options.mapElement);
    }
    if (typeof globalThis.addEventListener === "function") {
      globalThis.addEventListener("resize", invalidateSize);
      globalThis.addEventListener("orientationchange", invalidateSize);
    }
    if (typeof globalThis.requestAnimationFrame === "function") {
      globalThis.requestAnimationFrame(invalidateSize);
    } else {
      invalidateSize();
    }
    return Object.freeze({
      clear,
      update,
      focusCandidate,
      zoomToCountry,
      clearWorldwide,
      updateWorldwideRecords,
      updateWorldwideCountrySummaries,
      resetView,
      basemapReady,
      map,
    });
  }

  return Object.freeze({
    candidateIdentity,
    collectCandidateMarkers,
    create,
    createCandidatePopup,
    createWorldwideRecordPopup,
    isValidCoordinate,
    mapConfig,
  });
})();

globalThis.GeographicMapView = GeographicMapView;
if (typeof module === "object" && module.exports) {
  module.exports = GeographicMapView;
}
