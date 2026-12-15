"use strict";

const PAGE_SIZE = 50;
const form = document.getElementById("discovery-form");
const latitudeInput = document.getElementById("latitude");
const longitudeInput = document.getElementById("longitude");
const radiusInput = document.getElementById("radius-km");
const searchButton = document.getElementById("search-button");
const searchButtonLabel = document.getElementById("search-button-label");
const searchSpinner = document.getElementById("search-spinner");
const clearButton = document.getElementById("clear-result");
const exportCsvButton = document.getElementById("export-csv");
const exportMessage = document.getElementById("export-message");
const requestMessage = document.getElementById("request-message");
const liveStatus = document.getElementById("live-status");
const apiStatus = document.getElementById("api-status");
const apiStatusText = document.getElementById("api-status-text");
const datasetStatus = document.getElementById("dataset-status");
const datasetStatusText = document.getElementById("dataset-status-text");
const sidebar = document.getElementById("primary-sidebar");
const sidebarToggle = document.getElementById("sidebar-toggle");
const mapView = GeographicMapView.create({
  mapElement: document.getElementById("discovery-map"),
  markerCountElement: document.getElementById("map-marker-count"),
  emptyElement: document.getElementById("map-empty-state"),
  statusElement: document.getElementById("map-status"),
});
const leaflet = globalThis.L || globalThis.leaflet;
const searchRadiusPane = mapView.map.createPane("search-radius");
searchRadiusPane.style.zIndex = "350";

let currentResult = null;
let activeFamily = "ipv4";
let currentPage = 1;
let isLoading = false;
let searchRadiusCircle = null;

function setApiStatus(state, message) {
  apiStatus.dataset.state = state;
  apiStatusText.textContent = message;
}

async function checkApiStatus() {
  try {
    const response = await fetch("/api/health", { headers: { Accept: "application/json" } });
    if (!response.ok) {
      throw new Error("Health check failed");
    }
    setApiStatus("connected", "Local API reachable");
  } catch {
    setApiStatus("unavailable", "Local API unavailable");
  }
}

function setRequestMessage(message) {
  requestMessage.textContent = message;
  requestMessage.hidden = !message;
}

function setExportMessage(message, state = "success") {
  exportMessage.textContent = message;
  exportMessage.dataset.state = state;
  exportMessage.hidden = !message;
}

function updateExportButton() {
  const candidates = currentResult?.candidates;
  const hasRetainedCandidates =
    (Array.isArray(candidates?.ipv4) && candidates.ipv4.length > 0) ||
    (Array.isArray(candidates?.ipv6) && candidates.ipv6.length > 0);
  exportCsvButton.disabled = !hasRetainedCandidates;
}

function clearFieldErrors() {
  for (const input of [latitudeInput, longitudeInput, radiusInput]) {
    input.removeAttribute("aria-invalid");
  }
}

function validateForm() {
  clearFieldErrors();
  const issues = [];
  const values = [
    { input: latitudeInput, label: "Latitude", min: -90, max: 90 },
    { input: longitudeInput, label: "Longitude", min: -180, max: 180 },
  ];

  for (const field of values) {
    const value = field.input.valueAsNumber;
    if (field.input.value.trim() === "" || !Number.isFinite(value)) {
      issues.push(`${field.label} is required and must be a finite number.`);
      field.input.setAttribute("aria-invalid", "true");
    } else if (value < field.min || value > field.max) {
      issues.push(`${field.label} must be between ${field.min} and ${field.max}.`);
      field.input.setAttribute("aria-invalid", "true");
    }
  }

  const radius = radiusInput.valueAsNumber;
  if (radiusInput.value.trim() === "" || !Number.isFinite(radius)) {
    issues.push("Search radius is required and must be a finite number.");
    radiusInput.setAttribute("aria-invalid", "true");
  } else if (radius <= 0 || radius > 500) {
    issues.push("Search radius must be greater than 0 and no more than 500 km.");
    radiusInput.setAttribute("aria-invalid", "true");
  }

  return issues;
}

function setLoading(loading) {
  isLoading = loading;
  searchButton.disabled = loading;
  clearButton.disabled = loading;
  searchSpinner.hidden = !loading;
  searchButtonLabel.textContent = loading ? "Searching…" : "Start discovery";
  searchButton.setAttribute("aria-busy", String(loading));
}

function showApiFailure(status, payload) {
  if (status === 422) {
    if (typeof payload?.detail === "string") {
      return `Invalid search: ${payload.detail}`;
    }
    if (Array.isArray(payload?.detail)) {
      const firstIssue = payload.detail.find((issue) => typeof issue?.msg === "string");
      return firstIssue ? `Invalid search: ${firstIssue.msg}` : "Invalid search parameters. Check the coordinate and radius values.";
    }
    return "Invalid search parameters. Check the coordinate and radius values.";
  }
  if (status === 503) {
    return "The discovery dataset is unavailable. Check the local dataset file and try again.";
  }
  if (status >= 500) {
    return "The local API could not complete this search.";
  }
  return "The local API rejected this request.";
}

function retainPreviousResultMessage(message) {
  return currentResult ? `${message} The last successful result remains displayed.` : message;
}

function valueOrUnavailable(value) {
  if (value === null || value === undefined || String(value).trim() === "") {
    return "Unavailable";
  }
  const text = String(value);
  if (text === "Unspecified dataset" || text === "Unspecified release") {
    return "Unavailable";
  }
  return text;
}

function formatNumber(value, digits = 4) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return valueOrUnavailable(value);
  }
  return value.toFixed(digits);
}

function setText(id, value) {
  document.getElementById(id).textContent = valueOrUnavailable(value);
}

function renderSummary(result) {
  setText("current-search-id", result.search_id);
  document.getElementById("current-search-point").textContent =
    ` · ${formatNumber(result.latitude)}, ${formatNumber(result.longitude)}`;
  setText("summary-total", result.total_candidate_count);
  setText("summary-returned", result.returned_candidate_count);
  setText("summary-ipv4-total", result.ipv4_candidates);
  setText("summary-ipv6-total", result.ipv6_candidates);
  setText("summary-ipv4-returned", `${result.candidates.ipv4.length} returned`);
  setText("summary-ipv6-returned", `${result.candidates.ipv6.length} returned`);
  setText("summary-radius", `${formatNumber(result.search_radius_km, 2)} km`);
  setText("summary-duration", `${formatNumber(result.processing_duration_seconds, 3)} s`);
  setText("summary-records", result.records_examined);
  setText("summary-truncation", result.candidates_truncated ? "Retention limit reached" : "Complete retained result");
  document.getElementById("truncation-warning").hidden = !result.candidates_truncated;

  document.getElementById("tab-ipv4-count").textContent = String(result.candidates.ipv4.length);
  document.getElementById("tab-ipv6-count").textContent = String(result.candidates.ipv6.length);
}

function renderProvenance(result) {
  const provenance = result.source_provenance || {};
  const status = valueOrUnavailable(result.provenance_status);
  datasetStatusText.textContent = `${valueOrUnavailable(result.dataset_name)} · ${status}`;
  datasetStatus.dataset.state = status === "PATH_MATCH" ? "reported" : "warning";
  setText("prov-dataset-name", result.dataset_name);
  setText("prov-release", result.dataset_release_identifier);
  setText("prov-path-status", result.provenance_status);
  setText("prov-release-source", provenance.local_provenance_status);
  setText("prov-sha", provenance.sha256);
  setText("prov-checksum", provenance.checksum_verification_status);
  setText("prov-license", provenance.license_status);
  setText("prov-attribution", provenance.attribution_status);

  const chip = document.getElementById("provenance-chip");
  chip.textContent = status;
  chip.dataset.state = status === "PATH_MATCH" ? "reported" : "warning";
  const caveat = document.querySelector(".provenance-caveat");
  if (status === "MANIFEST_UNAVAILABLE") {
    caveat.textContent = "Manifest metadata is unavailable; provenance is not verified.";
  } else if (status === "PATH_MISMATCH") {
    caveat.textContent = "The recorded and configured dataset paths differ; this does not establish authenticity.";
  } else if (status === "PATH_UNAVAILABLE") {
    caveat.textContent = "The dataset path could not be verified against the manifest.";
  } else {
    caveat.textContent = "A matching path is not proof of dataset authenticity or geographic accuracy.";
  }
}

function updateSearchRadius(result) {
  if (searchRadiusCircle) {
    mapView.map.removeLayer(searchRadiusCircle);
    searchRadiusCircle = null;
  }
  if (
    !result ||
    !GeographicMapView.isValidCoordinate(result.latitude, result.longitude) ||
    typeof result.search_radius_km !== "number" ||
    !Number.isFinite(result.search_radius_km) ||
    result.search_radius_km <= 0 ||
    typeof leaflet.circle !== "function"
  ) {
    return;
  }

  searchRadiusCircle = leaflet.circle(
    [result.latitude, result.longitude],
    {
      radius: result.search_radius_km * 1000,
      pane: "search-radius",
      color: "#45d9e8",
      fillColor: "#45d9e8",
      fillOpacity: 0.045,
      weight: 1.5,
      dashArray: "6 6",
      interactive: false,
    },
  ).addTo(mapView.map);
  mapView.map.fitBounds(searchRadiusCircle.getBounds(), { padding: [32, 32], maxZoom: 10 });
}

function makeCell(value, className = "") {
  const cell = document.createElement("td");
  if (className) {
    cell.className = className;
  }
  cell.textContent = valueOrUnavailable(value);
  return cell;
}

function renderCandidateRows() {
  const rows = currentResult?.candidates?.[activeFamily] || [];
  const tableBody = document.getElementById("candidate-table-body");
  const emptyState = document.getElementById("candidate-empty");
  const tableRegion = document.getElementById("candidate-table-region");
  const pagination = document.getElementById("pagination");
  const pageCount = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  currentPage = Math.min(currentPage, pageCount);

  tableBody.replaceChildren();
  document.getElementById("candidate-panel").setAttribute(
    "aria-labelledby",
    activeFamily === "ipv4" ? "tab-ipv4" : "tab-ipv6",
  );
  document.getElementById("candidate-family-count").textContent =
    `${rows.length} returned · ${activeFamily.toUpperCase()}`;

  if (rows.length === 0) {
    emptyState.hidden = false;
    tableRegion.hidden = true;
    pagination.hidden = true;
    document.getElementById("empty-title").textContent =
      currentResult.total_candidate_count === 0 ? "No matching candidate ranges" : `No returned ${activeFamily.toUpperCase()} candidates`;
    document.getElementById("empty-copy").textContent =
      currentResult.total_candidate_count === 0
        ? "The engine found no candidate ranges within this search radius."
        : "There are no retained candidates for this address family in the current result.";
    return;
  }

  emptyState.hidden = true;
  tableRegion.hidden = false;
  const first = (currentPage - 1) * PAGE_SIZE;
  for (const candidate of rows.slice(first, first + PAGE_SIZE)) {
    const row = document.createElement("tr");
    const coordinates = `${formatNumber(candidate.latitude)}, ${formatNumber(candidate.longitude)}`;
    row.append(
      makeCell(candidate.ip_start),
      makeCell(candidate.ip_end),
      makeCell(candidate.country),
      makeCell(candidate.region),
      makeCell(candidate.city),
      makeCell(coordinates),
      makeCell(`${formatNumber(candidate.distance_km, 3)} km`),
      makeCell(candidate.result_label, "classification"),
    );
    tableBody.append(row);
  }

  pagination.hidden = rows.length <= PAGE_SIZE;
  document.getElementById("page-info").textContent =
    `Page ${currentPage} of ${pageCount} · ${rows.length} returned`;
  document.getElementById("previous-page").disabled = currentPage <= 1;
  document.getElementById("next-page").disabled = currentPage >= pageCount;
}

function setFamily(family) {
  activeFamily = family;
  currentPage = 1;
  for (const tab of document.querySelectorAll(".family-tab")) {
    const selected = tab.dataset.family === family;
    tab.classList.toggle("is-active", selected);
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
  }
  renderCandidateRows();
}

function renderResult(result) {
  currentResult = result;
  document.getElementById("results-section").hidden = false;
  clearButton.hidden = false;
  setExportMessage("");
  updateExportButton();
  mapView.update(result);
  updateSearchRadius(result);
  renderSummary(result);
  renderProvenance(result);
  setFamily("ipv4");
}

function clearResult() {
  currentResult = null;
  document.getElementById("results-section").hidden = true;
  document.getElementById("candidate-table-body").replaceChildren();
  form.reset();
  clearFieldErrors();
  exportCsvButton.disabled = true;
  setExportMessage("");
  setRequestMessage("");
  mapView.clear();
  updateSearchRadius(null);
  for (const id of ["summary-total", "summary-ipv4-total", "summary-ipv6-total", "summary-duration"]) {
    document.getElementById(id).textContent = "—";
  }
  document.getElementById("summary-ipv4-returned").textContent = "From the latest result";
  document.getElementById("summary-ipv6-returned").textContent = "From the latest result";
  document.getElementById("current-search-id").textContent = "";
  document.getElementById("current-search-point").textContent = "";
  datasetStatus.dataset.state = "pending";
  datasetStatusText.textContent = "Awaiting search";
  liveStatus.textContent = "Displayed search result cleared.";
}

function exportCurrentResult() {
  if (exportCsvButton.disabled || !currentResult) {
    return;
  }
  try {
    const csv = GeographicDiscoveryCsv.buildCsv(currentResult);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const objectUrl = URL.createObjectURL(blob);
    const downloadLink = document.createElement("a");
    downloadLink.href = objectUrl;
    downloadLink.download = GeographicDiscoveryCsv.createFilename(currentResult);
    downloadLink.hidden = true;
    document.body.append(downloadLink);
    downloadLink.click();
    downloadLink.remove();
    window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);

    const message = currentResult.candidates_truncated
      ? "CSV downloaded with retained candidates only; this truncated result is not exhaustive."
      : "CSV downloaded with the retained candidates from this search.";
    setExportMessage(message, currentResult.candidates_truncated ? "warning" : "success");
  } catch {
    setExportMessage("CSV export could not be prepared. The search result is unchanged.", "error");
  }
}

async function submitSearch(event) {
  event.preventDefault();
  if (isLoading) {
    return;
  }
  setRequestMessage("");
  const issues = validateForm();
  if (issues.length > 0) {
    setRequestMessage(issues.join(" "));
    liveStatus.textContent = "Search input needs attention.";
    return;
  }

  const request = {
    latitude: latitudeInput.valueAsNumber,
    longitude: longitudeInput.valueAsNumber,
    radius_km: radiusInput.valueAsNumber,
  };
  setLoading(true);
  liveStatus.textContent = "Geographic discovery is running.";

  try {
    const response = await fetch("/api/geographic-discovery", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(request),
    });
    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    if (!response.ok) {
      const message = retainPreviousResultMessage(showApiFailure(response.status, payload));
      setRequestMessage(message);
      liveStatus.textContent = message;
      return;
    }
    if (!payload || !payload.candidates || !Array.isArray(payload.candidates.ipv4) || !Array.isArray(payload.candidates.ipv6)) {
      const message = "The API response did not contain the expected discovery result.";
      const failureMessage = retainPreviousResultMessage(message);
      setRequestMessage(failureMessage);
      liveStatus.textContent = failureMessage;
      return;
    }
    setApiStatus("connected", "Local API reachable");
    renderResult(payload);
    const successMessage = payload.total_candidate_count === 0
      ? "Search completed with no matching candidate ranges."
      : `Search ${payload.search_id} completed.`;
    liveStatus.textContent = successMessage;
  } catch {
    const message = retainPreviousResultMessage("The local API is unavailable.");
    setRequestMessage(message);
    liveStatus.textContent = message;
    setApiStatus("unavailable", "Local API unavailable");
  } finally {
    setLoading(false);
  }
}

form.addEventListener("submit", submitSearch);
clearButton.addEventListener("click", clearResult);
exportCsvButton.addEventListener("click", exportCurrentResult);
for (const tab of document.querySelectorAll(".family-tab")) {
  tab.addEventListener("click", () => setFamily(tab.dataset.family));
  tab.addEventListener("keydown", (event) => {
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      const nextFamily = activeFamily === "ipv4" ? "ipv6" : "ipv4";
      document.querySelector(`[data-family="${nextFamily}"]`).focus();
      setFamily(nextFamily);
    }
  });
}
document.getElementById("previous-page").addEventListener("click", () => {
  currentPage = Math.max(1, currentPage - 1);
  renderCandidateRows();
});
document.getElementById("next-page").addEventListener("click", () => {
  currentPage += 1;
  renderCandidateRows();
});

for (const input of [latitudeInput, longitudeInput, radiusInput]) {
  input.addEventListener("input", () => input.removeAttribute("aria-invalid"));
}

function setNavigationOpen(open) {
  sidebar.classList.toggle("is-open", open);
  sidebarToggle.setAttribute("aria-expanded", String(open));
  sidebarToggle.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
}

sidebarToggle.addEventListener("click", () => {
  setNavigationOpen(sidebarToggle.getAttribute("aria-expanded") !== "true");
});
for (const link of document.querySelectorAll("[data-nav-target]")) {
  link.addEventListener("click", () => {
    const target = link.dataset.navTarget;
    for (const navigationLink of document.querySelectorAll("[data-nav-target]")) {
      if (navigationLink.closest(".sidebar-nav") || navigationLink.closest(".mobile-bottom-nav")) {
        const selected = navigationLink.dataset.navTarget === target;
        navigationLink.classList.toggle("is-active", selected);
        if (selected) {
          navigationLink.setAttribute("aria-current", "page");
        } else {
          navigationLink.removeAttribute("aria-current");
        }
      }
    }
    setNavigationOpen(false);
  });
}
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    setNavigationOpen(false);
  }
});

checkApiStatus();
