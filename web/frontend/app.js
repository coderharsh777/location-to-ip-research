"use strict";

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
const candidateManagementToggle = document.getElementById("candidate-management-toggle");
const candidateManagementPanel = document.getElementById("candidate-management-panel");
const candidateTableBody = document.getElementById("candidate-table-body");
const candidateCountryFilter = document.getElementById("candidate-country-filter");
const candidateClassificationFilter = document.getElementById("candidate-classification-filter");
const candidateSelectionCount = document.getElementById("candidate-selection-count");
const candidateManagementStatus = document.getElementById("candidate-management-status");
const candidateExportMessage = document.getElementById("candidate-export-message");
const candidateSelectPage = document.getElementById("candidate-select-page");
const candidateExportButton = document.getElementById("candidate-export-csv");
const candidatePageStatus = document.getElementById("candidate-page-status");
const candidatePagePrevious = document.getElementById("candidate-page-previous");
const candidatePageNext = document.getElementById("candidate-page-next");
const candidateReviewTargetButton = document.getElementById("candidate-review-target");
const authorizedTargetReviewPanel = document.getElementById("authorized-target-review-panel");
const authorizedTargetReviewForm = document.getElementById("authorized-target-review-form");
const authorizedTargetIpInput = document.getElementById("authorized-target-ip");
const authorizedTargetScopeInput = document.getElementById("authorized-target-scope");
const authorizedTargetConfirmedInput = document.getElementById("authorized-target-confirmed");
const authorizedTargetReviewStatus = document.getElementById("authorized-target-review-status");
const authorizedTargetReviewContext = document.getElementById("authorized-target-review-context");
const authorizedTargetReviewDetails = document.getElementById("authorized-target-review-details");
const authorizedTargetAssessment = document.getElementById("authorized-target-assessment");
const authorizedTargetReviewSubmit = document.getElementById("authorized-target-review-submit");
const authorizedTargetOpenNmap = document.getElementById("authorized-target-open-nmap");
const requestMessage = document.getElementById("request-message");
const liveStatus = document.getElementById("live-status");
const intelligencePanel = document.getElementById("intelligence-panel");
const intelligenceToggle = document.getElementById("intelligence-toggle");
const nmapStatus = document.getElementById("nmap-tool-status");
const nmapAllowlist = document.getElementById("nmap-allowlist");
const nmapForm = document.getElementById("nmap-form");
const nmapTargetInput = document.getElementById("nmap-target");
const nmapScopeInput = document.getElementById("nmap-authorization-scope");
const nmapAuthorizationInput = document.getElementById("nmap-authorization-confirmed");
const nmapStartButton = document.getElementById("nmap-start");
const nmapSpinner = document.getElementById("nmap-spinner");
const nmapStartLabel = document.getElementById("nmap-start-label");
const nmapScanStatus = document.getElementById("nmap-scan-status");
const nmapResults = document.getElementById("nmap-results");
const cameraIdentificationResults = document.getElementById("camera-identification-results");
const cameraExportButton = document.getElementById("camera-export-csv");
const cameraExportMessage = document.getElementById("camera-export-message");
const spiderFootStatus = document.getElementById("spiderfoot-tool-status");
const spiderFootAllowlist = document.getElementById("spiderfoot-allowlist");
const spiderFootForm = document.getElementById("spiderfoot-form");
const spiderFootTargetInput = document.getElementById("spiderfoot-target");
const spiderFootScopeInput = document.getElementById("spiderfoot-authorization-scope");
const spiderFootAuthorizationInput = document.getElementById("spiderfoot-authorization-confirmed");
const spiderFootStartButton = document.getElementById("spiderfoot-start");
const spiderFootSpinner = document.getElementById("spiderfoot-spinner");
const spiderFootStartLabel = document.getElementById("spiderfoot-start-label");
const spiderFootScanStatus = document.getElementById("spiderfoot-scan-status");
const spiderFootResults = document.getElementById("spiderfoot-results");
const spiderFootRefreshButton = document.getElementById("spiderfoot-refresh");
const apiStatus = document.getElementById("api-status");
const apiStatusText = document.getElementById("api-status-text");
const datasetStatus = document.getElementById("dataset-status");
const datasetStatusText = document.getElementById("dataset-status-text");
const searchPanel = document.getElementById("geographic-discovery");
const searchToggle = document.getElementById("search-toggle");
const worldwideFilterPanel = document.getElementById("worldwide-filter-panel");
const countryFilter = document.getElementById("country-filter");
const worldwideCountryFilter = document.getElementById("worldwide-country-filter");
const detailsPanel = document.getElementById("candidate-details-panel");
const detailsContent = document.getElementById("candidate-details-content");
const satelliteNote = document.getElementById("satellite-note");
const mapVisualizationCounts = document.getElementById("map-visualization-counts");
const mapView = GeographicMapView.create({
  mapElement: document.getElementById("discovery-map"),
  markerCountElement: document.getElementById("map-marker-count"),
  countsElement: mapVisualizationCounts,
  emptyElement: document.getElementById("map-empty-state"),
  basemapStatusElement: document.getElementById("map-basemap-error"),
  statusElement: document.getElementById("map-status"),
  onCandidateSelect: (entries) => openCandidateDetails(entries),
  onEmptyClick: closeCandidateDetails,
});
const leaflet = globalThis.L || globalThis.leaflet;
const DEFAULT_COUNTRY = GeographicMapView.mapConfig.searchDefaultCountry;
const DEFAULT_WORLDWIDE_COUNTRY = GeographicMapView.mapConfig.defaultCountry;
const searchRadiusPane = mapView.map.createPane("search-radius");
searchRadiusPane.style.zIndex = "350";

let currentResult = null;
let activeFamily = "all";
let activeCountry = DEFAULT_WORLDWIDE_COUNTRY;
let isLoading = false;
let searchRadiusCircle = null;
let requestSerial = 0;
let focusBeforeSearch = null;
let focusBeforeDetails = null;
let activeMode = "worldwide";
let worldwideSerial = 0;
let worldwideCountriesSerial = 0;
let worldwideTimer = null;
let nmapCanStart = false;
let spiderFootCanStart = false;
let activeSpiderFootScanId = null;
let currentNmapResult = null;
let nmapAssessmentAttempt = null;
let candidateFamilyFilter = "all";
let candidatePage = 0;
let candidateClassifications = [];
let candidateClassificationState = "idle";
let candidateClassificationMessage = "";
let candidateClassificationSerial = 0;
let selectedCandidateIds = new Set();
let highlightedCandidateId = null;
let targetReviewEntry = null;
let targetReviewResult = null;
let targetReviewScope = "";
let targetReviewSerial = 0;
let nmapStatusSnapshot = { enabled: false, available: false };
const CANDIDATE_PAGE_SIZE = 50;

mapView.basemapReady.then((ready) => {
  if (!ready) {
    return;
  }
  if (activeMode === "worldwide") {
    loadWorldwideCountries();
    refreshWorldwide();
  } else {
    updateFilteredMap();
  }
});

function setApiStatus(state, message) {
  apiStatus.dataset.state = state;
  apiStatusText.textContent = message;
}

function setSearchState(state) {
  const searchState = document.getElementById("search-state");
  const shortLabels = {
    ready: "RDY",
    searching: "RUN",
    completed: "DONE",
    error: "ERR",
  };
  searchState.dataset.state = state;
  searchState.setAttribute("aria-label", `Search state: ${state}`);
  const stateText = document.getElementById("search-state-text");
  stateText.textContent = state.toUpperCase();
  document.getElementById("search-state-short").textContent =
    shortLabels[state] || state.toUpperCase();
}

function updateTopCandidateCounts(result) {
  const candidates = result?.candidates || {};
  const ipv4 = Array.isArray(candidates.ipv4) ? candidates.ipv4.length : 0;
  const ipv6 = Array.isArray(candidates.ipv6) ? candidates.ipv6.length : 0;
  const total = typeof result?.total_candidate_count === "number"
    ? result.total_candidate_count
    : ipv4 + ipv6;
  const totalIpv4 = typeof result?.ipv4_candidates === "number"
    ? result.ipv4_candidates
    : ipv4;
  const totalIpv6 = typeof result?.ipv6_candidates === "number"
    ? result.ipv6_candidates
    : ipv6;
  document.getElementById("top-candidate-total").textContent = total.toLocaleString();
  document.getElementById("top-candidate-ipv4").textContent = totalIpv4.toLocaleString();
  document.getElementById("top-candidate-ipv6").textContent = totalIpv6.toLocaleString();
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

function setRequestMessage(message, state = "error") {
  requestMessage.textContent = message;
  requestMessage.dataset.state = state;
  requestMessage.hidden = !message;
}

function setToolStatus(element, state, message) {
  element.dataset.state = state;
  element.textContent = message;
}

function setIntelligencePanelOpen(open) {
  if (open && !candidateManagementPanel.hidden) {
    setCandidateManagementOpen(false);
  }
  if (open && !authorizedTargetReviewPanel.hidden) {
    setAuthorizedTargetReviewOpen(false);
  }
  if (open && !searchPanel.hidden) {
    setSearchPanelOpen(false);
  }
  intelligencePanel.hidden = !open;
  intelligenceToggle.setAttribute("aria-expanded", String(open));
  if (open) {
    nmapTargetInput.focus();
  }
  globalThis.requestAnimationFrame(() => mapView.map.invalidateSize({ pan: false }));
}

function setCandidateManagementOpen(open) {
  if (open && !currentResult) {
    return;
  }
  if (open) {
    if (!authorizedTargetReviewPanel.hidden) {
      setAuthorizedTargetReviewOpen(false);
    }
    if (!searchPanel.hidden) {
      setSearchPanelOpen(false);
    }
    if (!intelligencePanel.hidden) {
      setIntelligencePanelOpen(false);
    }
    closeCandidateDetails(false);
  }
  candidateManagementPanel.hidden = !open;
  candidateManagementToggle.setAttribute("aria-expanded", String(open));
  if (open) {
    document.getElementById("candidate-management-close").focus();
  }
  globalThis.requestAnimationFrame(() => mapView.map.invalidateSize({ pan: false }));
}

function setAuthorizedTargetReviewOpen(open) {
  if (open && !targetReviewEntry) {
    return;
  }
  if (open) {
    if (!candidateManagementPanel.hidden) {
      setCandidateManagementOpen(false);
    }
    if (!intelligencePanel.hidden) {
      setIntelligencePanelOpen(false);
    }
    if (!searchPanel.hidden) {
      setSearchPanelOpen(false);
    }
    closeCandidateDetails(false);
  }
  authorizedTargetReviewPanel.hidden = !open;
  if (open) {
    authorizedTargetIpInput.focus();
  }
  globalThis.requestAnimationFrame(() => mapView.map.invalidateSize({ pan: false }));
}

async function loadNmapStatus() {
  setToolStatus(nmapStatus, "checking", "Checking local Nmap configuration.");
  try {
    const response = await fetch("/api/intelligence/nmap/status", {
      headers: { Accept: "application/json" },
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(typeof payload?.detail === "string"
        ? payload.detail
        : "Nmap configuration is unavailable.");
    }
    nmapCanStart = Boolean(payload.enabled && payload.available &&
      Array.isArray(payload.allowed_targets) && payload.allowed_targets.length > 0);
    nmapStatusSnapshot = {
      enabled: Boolean(payload.enabled),
      available: Boolean(payload.available),
      allowedTargets: Array.isArray(payload.allowed_targets) ? payload.allowed_targets : [],
    };
    nmapStartButton.disabled = !nmapCanStart;
    nmapAllowlist.textContent = payload.allowed_targets?.length
      ? `Server allowlist: ${payload.allowed_targets.join(", ")}`
      : "No NMAP_ALLOWED_TARGETS are configured; scans are unavailable.";
    if (!payload.enabled) {
      setToolStatus(nmapStatus, "error", "Nmap integration is disabled.");
    } else if (!payload.available) {
      setToolStatus(nmapStatus, "error", "Nmap executable is unavailable.");
    } else if (!nmapCanStart) {
      setToolStatus(nmapStatus, "error", "Configure an explicit single-IP allowlist before scanning.");
    } else {
      setToolStatus(
        nmapStatus,
        "ready",
        `Ready · ${payload.executable} · conservative profile: top 20 TCP ports, light version probes, no scripts.`,
      );
    }
    renderAuthorizedTargetReview();
  } catch (error) {
    nmapCanStart = false;
    nmapStatusSnapshot = { enabled: false, available: false, allowedTargets: [] };
    nmapStartButton.disabled = true;
    setToolStatus(nmapStatus, "error", error.message || "Nmap configuration could not be checked.");
    nmapAllowlist.textContent = "";
    renderAuthorizedTargetReview();
  }
}

function renderNmapResults(result) {
  nmapResults.replaceChildren();
  if (!Array.isArray(result.hosts) || result.hosts.length === 0) {
    const message = document.createElement("p");
    message.textContent = "The scan completed without host records.";
    nmapResults.append(message);
    return;
  }
  for (const host of result.hosts) {
    const section = document.createElement("section");
    const heading = document.createElement("h3");
    const addresses = (host.addresses || [])
      .map((address) => address.address)
      .filter(Boolean)
      .join(", ") || result.target;
    heading.textContent = `${addresses} · ${host.status}`;
    section.append(heading);
    if (Array.isArray(host.hostnames) && host.hostnames.length > 0) {
      const names = document.createElement("p");
      names.textContent = `Hostnames: ${host.hostnames.join(", ")}`;
      section.append(names);
    }
    const ports = document.createElement("ul");
    for (const port of host.ports || []) {
      const item = document.createElement("li");
      const service = [port.service, port.product, port.version, port.extra_info]
        .filter(Boolean)
        .join(" ");
      item.textContent = `${port.port}/${port.protocol} · ${port.state}` +
        (service ? ` · ${service}` : "");
      ports.append(item);
    }
    if (!ports.children.length) {
      const item = document.createElement("li");
      item.textContent = "No open ports were discovered on this scan profile.";
      ports.append(item);
    }
    section.append(ports);
    nmapResults.append(section);
  }
}

function renderCameraIdentifications(results) {
  cameraIdentificationResults.replaceChildren();
  cameraExportButton.disabled = !Array.isArray(results) || results.length === 0;
  if (!Array.isArray(results) || results.length === 0) {
    const message = document.createElement("p");
    message.textContent = "No host metadata was available for camera identification.";
    cameraIdentificationResults.append(message);
    return;
  }

  for (const result of results) {
    const section = document.createElement("section");
    section.className = "camera-identification-result";
    const heading = document.createElement("h3");
    heading.textContent = `${result.ip_address || "Unknown IP"} · ${result.result_label || "insufficient_evidence"}`;
    section.append(heading);

    const details = document.createElement("dl");
    const geographicAssociation = result.geographic_association || {};
    const ipClassification = result.ip_classification || {};
    const fields = [
      ["IP address", result.ip_address || "Unavailable"],
      [
        "IP geographic association (DB-IP)",
        geographicAssociation.status === "resolved"
          ? [
            `Range ${geographicAssociation.ip_start || "unknown"}–${geographicAssociation.ip_end || "unknown"}`,
            geographicAssociation.city,
            geographicAssociation.region,
            geographicAssociation.country,
            `Coordinates ${geographicAssociation.latitude}, ${geographicAssociation.longitude}`,
            geographicAssociation.coordinate_interpretation,
          ].filter(Boolean).join(" · ")
          : `${geographicAssociation.status || "unresolved"}: ${
            geographicAssociation.reason || "No valid DB-IP geographic association."
          }`,
      ],
      [
        "IP classification",
        [
          ipClassification.classification || "Unavailable",
          `Globally routable: ${ipClassification.globally_routable === null || ipClassification.globally_routable === undefined
            ? "indeterminate"
            : ipClassification.globally_routable}`,
          `Scan authorization: ${ipClassification.authorization_to_scan || "not_assessed"}`,
        ].join(" · "),
      ],
      [
        "Camera location",
        result.camera_location?.interpretation ||
          "Physical camera location is not established by scan metadata or IP geographic association.",
      ],
      ["Potential manufacturer", result.potential_manufacturer || "Unknown"],
      ["Possible model", result.possible_model || "Unknown"],
      [
        "Detected services",
        Array.isArray(result.detected_services) && result.detected_services.length
          ? result.detected_services.map((service) => [
            `${service.port ?? "?"}/${service.protocol || "?"}`,
            service.service,
            service.product,
            service.version,
            service.extra_info,
          ].filter(Boolean).join(" ")).join("; ")
          : "None returned",
      ],
      [
        "Confidence",
        [
          result.confidence || "low",
          ...(Array.isArray(result.confidence_reasons) ? result.confidence_reasons : []),
        ].join(" — "),
      ],
      ["Evidence source", result.evidence_source || "Nmap service metadata"],
      ["Scan timestamp", result.scan_timestamp || "Unavailable"],
    ];

    for (const [label, value] of fields) {
      const term = document.createElement("dt");
      term.textContent = label;
      const description = document.createElement("dd");
      description.textContent = value;
      details.append(term, description);
    }
    section.append(details);

    const limitations = document.createElement("ul");
    for (const limitation of Array.isArray(result.limitations) ? result.limitations : []) {
      const item = document.createElement("li");
      item.textContent = limitation;
      limitations.append(item);
    }
    section.append(limitations);
    cameraIdentificationResults.append(section);
  }
}

function candidateAssociationText(candidate) {
  return [
    candidate?.city,
    candidate?.region,
    candidate?.country,
    `Coordinates ${formatNumber(candidate?.latitude)}, ${formatNumber(candidate?.longitude)} (approximate DB-IP association)`,
  ].filter(Boolean).join(" · ");
}

function renderAuthorizedTargetAssessment() {
  authorizedTargetAssessment.replaceChildren();
  if (!targetReviewResult) {
    const message = document.createElement("p");
    message.textContent =
      "No exact IP has been approved in this review panel. Opening the panel does not initiate a scan.";
    authorizedTargetAssessment.append(message);
    return;
  }
  if (!currentNmapResult || currentNmapResult.target !== targetReviewResult.target) {
    const message = document.createElement("p");
    if (nmapAssessmentAttempt?.target === targetReviewResult.target &&
        nmapAssessmentAttempt.status === "running") {
      message.textContent = "A manually initiated Nmap assessment for this exact IP is in progress.";
    } else if (nmapAssessmentAttempt?.target === targetReviewResult.target &&
        nmapAssessmentAttempt.status === "failed") {
      message.textContent =
        "The manually initiated Nmap assessment did not complete; no completed camera result is available.";
    } else {
      message.textContent =
        "No completed Nmap assessment is associated with this exact reviewed IP. Target review does not start a scan.";
    }
    authorizedTargetAssessment.append(message);
    return;
  }

  const identification = Array.isArray(currentNmapResult.camera_identifications)
    ? currentNmapResult.camera_identifications.find(
      (item) => item.ip_address === targetReviewResult.target,
    )
    : null;
  if (!identification) {
    authorizedTargetAssessment.append(
      makeDetailsSection("Completed assessment", [
        ["Target IP", currentNmapResult.target],
        ["Assessment timestamp", currentNmapResult.completed_at],
        ["Potential device classification", "insufficient_evidence"],
        ["Evidence", "No host-specific camera classification was returned."],
        ["Physical device location", "Not established."],
      ]),
    );
    return;
  }

  const geographic = identification.geographic_association || {};
  const services = Array.isArray(identification.detected_services)
    ? identification.detected_services.map((service) => [
      `${service.port ?? "?"}/${service.protocol || "?"}`,
      service.service,
      service.product,
      service.version,
      service.extra_info,
    ].filter(Boolean).join(" ")).join("; ")
    : "None returned";
  authorizedTargetAssessment.append(
    makeDetailsSection("Completed authorized Nmap assessment", [
      ["Candidate geographic range", `${targetReviewEntry.candidate.ip_start} – ${targetReviewEntry.candidate.ip_end}`],
      ["Exact target IP", identification.ip_address],
      ["Potential device classification", identification.result_label],
      ["Potential manufacturer", identification.potential_manufacturer || "Unknown"],
      ["Possible model", identification.possible_model || "Unknown"],
      ["Detected services", services],
      ["Confidence and reasons", [
        identification.confidence,
        ...(Array.isArray(identification.confidence_reasons)
          ? identification.confidence_reasons
          : []),
      ].filter(Boolean).join(" — ")],
      ["Evidence source", identification.evidence_source],
      ["Assessment timestamp", identification.scan_timestamp || currentNmapResult.completed_at],
      ["Candidate geographic association", candidateAssociationText(targetReviewEntry.candidate)],
      ["Exact-IP DB-IP association", geographic.status === "resolved"
        ? [
          geographic.city,
          geographic.region,
          geographic.country,
          `Coordinates ${geographic.latitude}, ${geographic.longitude} (approximate IP association)`,
        ].filter(Boolean).join(" · ")
        : `${geographic.status || "unresolved"}: ${geographic.reason || "No exact-IP association resolved."}`],
      ["Physical device location", identification.camera_location?.interpretation ||
        "Not established by scan metadata or IP geographic association."],
    ]),
  );
}

function renderAuthorizedTargetReview() {
  if (!targetReviewEntry) {
    authorizedTargetReviewContext.replaceChildren();
    authorizedTargetReviewDetails.replaceChildren();
    authorizedTargetOpenNmap.disabled = true;
    renderAuthorizedTargetAssessment();
    return;
  }

  const candidate = targetReviewEntry.candidate || {};
  const rangeClassification = targetReviewEntry.classification;
  const review = targetReviewResult;
  const currentNmapStatus = review
    ? review.scan_status.replace(/_/g, " ")
    : !nmapStatusSnapshot.enabled
      ? "Nmap disabled"
      : !nmapStatusSnapshot.available
        ? "Nmap unavailable"
        : "Nmap ready for separate manual initiation";
  authorizedTargetReviewContext.replaceChildren(
    makeDetailsSection("Selected candidate range", [
      ["Candidate geographic range", `${valueOrMissing(candidate.ip_start)} – ${valueOrMissing(candidate.ip_end)}`],
      ["Address family", targetReviewEntry.family === "ipv6" ? "IPv6" : "IPv4"],
      ["Candidate IP classification", rangeClassification?.classification || "unavailable"],
      ["Classification certainty", rangeClassification?.globally_routable === null ||
        rangeClassification?.globally_routable === undefined
        ? "Global routability uncertain"
        : `Globally routable: ${rangeClassification.globally_routable}`],
      ["Candidate geographic association", candidateAssociationText(candidate)],
      ["Geographic interpretation", "Approximate DB-IP association; not physical device location."],
      ["Nmap status", currentNmapStatus],
    ]),
  );

  if (review) {
    const ipClassification = review.ip_classification || {};
    authorizedTargetReviewDetails.replaceChildren(
      makeDetailsSection("Exact-IP preflight (no scan performed)", [
        ["Individual target IP", review.target],
        ["Exact allowlist status", review.allowlist_status],
        ["Authorization status", review.authorization_status.replace(/_/g, " ")],
        ["Target IP classification", ipClassification.classification || "unavailable"],
        ["Global routability", ipClassification.globally_routable === null ||
          ipClassification.globally_routable === undefined
          ? "uncertain"
          : ipClassification.globally_routable],
        ["Authorization to scan", ipClassification.authorization_to_scan || "not_assessed"],
        ["Nmap status", review.scan_status.replace(/_/g, " ")],
        ["Fixed scan profile", review.profile],
        ["Scan performed", review.scan_performed ? "Yes" : "No"],
      ]),
    );
    authorizedTargetOpenNmap.disabled = !review.scan_can_be_started;
  } else {
    authorizedTargetReviewDetails.replaceChildren(
      makeDetailsSection("Exact-IP preflight", [
        ["Individual target IP", valueOrMissing(authorizedTargetIpInput.value)],
        ["Authorization status", "Not reviewed; no authorization decision made."],
        ["Nmap status", currentNmapStatus],
        ["Scan performed", "No"],
      ]),
    );
    authorizedTargetOpenNmap.disabled = true;
  }
  renderAuthorizedTargetAssessment();
}

function openTargetReviewForSelectedCandidate() {
  const selectedEntries = getCandidateEntries().filter(
    (entry) => selectedCandidateIds.has(entry.id),
  );
  if (selectedEntries.length !== 1) {
    return;
  }
  targetReviewEntry = selectedEntries[0];
  targetReviewResult = null;
  targetReviewScope = "";
  targetReviewSerial += 1;
  authorizedTargetReviewForm.reset();
  authorizedTargetReviewStatus.dataset.state = "ready";
  authorizedTargetReviewStatus.textContent =
    "Enter one exact IP, document the scope, and confirm authorization. This review does not scan.";
  renderAuthorizedTargetReview();
  setCandidateManagementOpen(false);
  setAuthorizedTargetReviewOpen(true);
}

function invalidateTargetReview() {
  if (!targetReviewResult) {
    return;
  }
  targetReviewSerial += 1;
  targetReviewResult = null;
  targetReviewScope = "";
  authorizedTargetOpenNmap.disabled = true;
  setToolStatus(
    authorizedTargetReviewStatus,
    "ready",
    "Target or authorization changed. Review the exact target again; no scan was performed.",
  );
  renderAuthorizedTargetReview();
}

function clearAuthorizedTargetReview() {
  targetReviewSerial += 1;
  targetReviewEntry = null;
  targetReviewResult = null;
  targetReviewScope = "";
  authorizedTargetReviewForm.reset();
  authorizedTargetOpenNmap.disabled = true;
  authorizedTargetReviewStatus.dataset.state = "ready";
  authorizedTargetReviewStatus.textContent =
    "No exact target reviewed. No scan has been started from this panel.";
  if (!authorizedTargetReviewPanel.hidden) {
    setAuthorizedTargetReviewOpen(false);
  }
  renderAuthorizedTargetReview();
}

async function submitTargetReview(event) {
  event.preventDefault();
  if (!targetReviewEntry) {
    setToolStatus(authorizedTargetReviewStatus, "error", "Select one candidate range before reviewing a target.");
    return;
  }
  const target = authorizedTargetIpInput.value.trim();
  const authorizationScope = authorizedTargetScopeInput.value.trim();
  if (!target || !authorizationScope || !authorizedTargetConfirmedInput.checked) {
    setToolStatus(
      authorizedTargetReviewStatus,
      "error",
      "Enter one exact IP and authorization scope, then confirm authorization.",
    );
    return;
  }

  const serial = ++targetReviewSerial;
  authorizedTargetReviewSubmit.disabled = true;
  authorizedTargetReviewSubmit.textContent = "Reviewing exact IP…";
  setToolStatus(authorizedTargetReviewStatus, "checking", "Checking the exact allowlist and candidate range locally.");
  try {
    const response = await fetch("/api/intelligence/nmap/target-review", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        target,
        candidate_ip_start: targetReviewEntry.candidate.ip_start,
        candidate_ip_end: targetReviewEntry.candidate.ip_end,
        authorization_scope: authorizationScope,
        authorization_confirmed: true,
      }),
    });
    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    if (!response.ok) {
      throw new Error(typeof payload?.detail === "string"
        ? payload.detail
        : "The exact target review was rejected.");
    }
    if (payload?.scan_performed !== false ||
        payload?.allowlist_status !== "exact_ip_allowlisted") {
      throw new Error("The target review response was incomplete; no scan was initiated.");
    }
    if (serial !== targetReviewSerial) {
      return;
    }
    targetReviewResult = payload;
    targetReviewScope = authorizationScope;
    setToolStatus(
      authorizedTargetReviewStatus,
      payload.scan_can_be_started ? "ready" : "error",
      payload.scan_can_be_started
        ? "Exact target is allowlisted and within the selected range. No scan was performed; use the separate Nmap controls to initiate one manually."
        : `Exact target is allowlisted, but ${payload.scan_status.replace(/_/g, " ")}. No scan was performed.`,
    );
  } catch (error) {
    if (serial !== targetReviewSerial) {
      return;
    }
    targetReviewResult = null;
    targetReviewScope = "";
    authorizedTargetOpenNmap.disabled = true;
    setToolStatus(
      authorizedTargetReviewStatus,
      "error",
      `${error instanceof Error ? error.message : "Target review failed"} No scan was performed.`,
    );
  } finally {
    if (serial === targetReviewSerial) {
      authorizedTargetReviewSubmit.disabled = false;
      authorizedTargetReviewSubmit.textContent = "Review target only";
      renderAuthorizedTargetReview();
    }
  }
}

function openExistingNmapControls() {
  if (
    !targetReviewResult ||
    !targetReviewResult.scan_can_be_started ||
    !targetReviewScope
  ) {
    return;
  }
  nmapTargetInput.value = targetReviewResult.target;
  nmapScopeInput.value = targetReviewScope;
  nmapAuthorizationInput.checked = false;
  setToolStatus(
    nmapScanStatus,
    "ready",
    "Target was reviewed; confirm authorization again and manually start any assessment.",
  );
  setAuthorizedTargetReviewOpen(false);
  setIntelligencePanelOpen(true);
}

async function submitNmapScan(event) {
  event.preventDefault();
  if (nmapStartButton.disabled) {
    return;
  }
  const target = nmapTargetInput.value.trim();
  const authorizationScope = nmapScopeInput.value.trim();
  if (!target || !authorizationScope || !nmapAuthorizationInput.checked) {
    setToolStatus(
      nmapScanStatus,
      "error",
      "Enter a target and authorization scope, then confirm authorization.",
    );
    return;
  }

  nmapStartButton.disabled = true;
  nmapSpinner.hidden = false;
  nmapStartLabel.textContent = "Scanning…";
  setToolStatus(nmapScanStatus, "running", `Nmap is scanning ${target}.`);
  nmapAssessmentAttempt = { target, status: "running" };
  nmapResults.replaceChildren();
  cameraIdentificationResults.replaceChildren();
  currentNmapResult = null;
  renderAuthorizedTargetReview();
  cameraExportButton.disabled = true;
  cameraExportMessage.textContent = "";
  try {
    const response = await fetch("/api/intelligence/nmap/scans", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        target,
        authorization_scope: authorizationScope,
        authorization_confirmed: true,
      }),
    });
    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    if (!response.ok) {
      throw new Error(typeof payload?.detail === "string"
        ? payload.detail
        : "Nmap scan failed.");
    }
    currentNmapResult = payload;
    nmapAssessmentAttempt = { target: payload.target, status: "completed" };
    renderNmapResults(payload);
    renderCameraIdentifications(payload.camera_identifications);
    renderAuthorizedTargetReview();
    setToolStatus(
      nmapScanStatus,
      "completed",
      `Completed · ${payload.target} · ${payload.elapsed_seconds}s`,
    );
  } catch (error) {
    nmapAssessmentAttempt = { target, status: "failed" };
    setToolStatus(nmapScanStatus, "error", error.message || "Nmap scan failed.");
  } finally {
    renderAuthorizedTargetReview();
    nmapSpinner.hidden = true;
    nmapStartLabel.textContent = "Start Nmap scan";
    nmapStartButton.disabled = !nmapCanStart;
  }
}

async function loadSpiderFootStatus() {
  setToolStatus(spiderFootStatus, "checking", "Checking local SpiderFoot configuration.");
  try {
    const response = await fetch("/api/intelligence/spiderfoot/status", {
      headers: { Accept: "application/json" },
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(typeof payload?.detail === "string"
        ? payload.detail
        : "SpiderFoot configuration is unavailable.");
    }
    spiderFootCanStart = Boolean(payload.enabled && payload.available &&
      Array.isArray(payload.allowed_targets) && payload.allowed_targets.length > 0);
    spiderFootStartButton.disabled = !spiderFootCanStart;
    spiderFootAllowlist.textContent = payload.allowed_targets?.length
      ? `Server allowlist: ${payload.allowed_targets.join(", ")}`
      : "No SPIDERFOOT_ALLOWED_TARGETS are configured; investigations are unavailable.";
    if (!payload.enabled) {
      setToolStatus(spiderFootStatus, "error", "SpiderFoot integration is disabled.");
    } else if (!payload.available) {
      setToolStatus(
        spiderFootStatus,
        "error",
        `SpiderFoot ${payload.expected_version} is unavailable at the configured path.`,
      );
    } else if (!spiderFootCanStart) {
      setToolStatus(spiderFootStatus, "error", "Configure an explicit target allowlist first.");
    } else {
      setToolStatus(
        spiderFootStatus,
        "ready",
        `Configured · SpiderFoot ${payload.version} · local service is checked only after you submit an investigation.`,
      );
    }
  } catch (error) {
    spiderFootCanStart = false;
    spiderFootStartButton.disabled = true;
    setToolStatus(
      spiderFootStatus,
      "error",
      error.message || "SpiderFoot configuration could not be checked.",
    );
    spiderFootAllowlist.textContent = "";
  }
}

function renderSpiderFootResults(result) {
  spiderFootResults.replaceChildren();
  const findings = Array.isArray(result.findings) ? result.findings : [];
  if (findings.length === 0) {
    const message = document.createElement("p");
    message.textContent = "The investigation completed without returned findings.";
    spiderFootResults.append(message);
    return;
  }
  const list = document.createElement("ul");
  for (const finding of findings) {
    const item = document.createElement("li");
    const fields = [
      finding.observed_at,
      finding.event_type,
      finding.module,
      finding.value,
    ].filter((value) => value !== null && value !== undefined && String(value) !== "");
    item.textContent = fields.join(" · ");
    list.append(item);
  }
  spiderFootResults.append(list);
  if (result.findings_truncated) {
    const note = document.createElement("p");
    note.textContent = "Only the first 500 findings are displayed.";
    spiderFootResults.append(note);
  }
}

function delay(milliseconds) {
  return new Promise((resolve) => globalThis.setTimeout(resolve, milliseconds));
}

async function pollSpiderFootInvestigation(scanId) {
  activeSpiderFootScanId = scanId;
  spiderFootRefreshButton.hidden = true;
  spiderFootSpinner.hidden = false;
  spiderFootStartButton.disabled = true;
  spiderFootStartLabel.textContent = "Investigation running";
  while (activeSpiderFootScanId === scanId) {
    await delay(2500);
    try {
      const response = await fetch(
        `/api/intelligence/spiderfoot/investigations/${encodeURIComponent(scanId)}`,
        { headers: { Accept: "application/json" } },
      );
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(typeof payload?.detail === "string"
          ? payload.detail
          : "Investigation status is unavailable.");
      }
      const status = String(payload.status || "UNKNOWN");
      if (["FINISHED", "ABORTED", "ERROR-FAILED"].includes(status)) {
        renderSpiderFootResults(payload);
        setToolStatus(
          spiderFootScanStatus,
          status === "FINISHED" ? "completed" : "error",
          `${status} · ${payload.target} · ${scanId}`,
        );
        activeSpiderFootScanId = null;
        spiderFootRefreshButton.hidden = true;
        break;
      }
      setToolStatus(spiderFootScanStatus, "running", `${status} · ${payload.target} · ${scanId}`);
    } catch (error) {
      setToolStatus(
        spiderFootScanStatus,
        "error",
        `Could not retrieve status for ${scanId}; the investigation may still be running. ${error.message || ""}`,
      );
      spiderFootRefreshButton.hidden = false;
      break;
    }
  }
  spiderFootSpinner.hidden = true;
  spiderFootStartLabel.textContent = "Start SpiderFoot investigation";
  spiderFootStartButton.disabled = !spiderFootCanStart || Boolean(activeSpiderFootScanId);
}

async function submitSpiderFootInvestigation(event) {
  event.preventDefault();
  if (spiderFootStartButton.disabled) {
    return;
  }
  const target = spiderFootTargetInput.value.trim();
  const authorizationScope = spiderFootScopeInput.value.trim();
  const modules = Array.from(
    spiderFootForm.querySelectorAll('input[name="modules"]:checked'),
    (input) => input.value,
  );
  if (!target || !authorizationScope || !spiderFootAuthorizationInput.checked) {
    setToolStatus(
      spiderFootScanStatus,
      "error",
      "Enter a target and authorization scope, select one reviewed module, and confirm authorization.",
    );
    return;
  }
  if (modules.length !== 1) {
    setToolStatus(spiderFootScanStatus, "error", "Select exactly one reviewed module.");
    return;
  }

  spiderFootStartButton.disabled = true;
  spiderFootSpinner.hidden = false;
  spiderFootStartLabel.textContent = "Starting investigation";
  spiderFootResults.replaceChildren();
  setToolStatus(spiderFootScanStatus, "running", `Starting ${modules[0]} for ${target}.`);
  try {
    const response = await fetch("/api/intelligence/spiderfoot/investigations", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        target,
        modules,
        authorization_scope: authorizationScope,
        authorization_confirmed: true,
      }),
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(typeof payload?.detail === "string"
        ? payload.detail
        : "SpiderFoot could not start the investigation.");
    }
    setToolStatus(
      spiderFootScanStatus,
      "running",
      `Started ${payload.scan_id} · ${payload.target} · ${payload.modules.join(", ")}`,
    );
    await pollSpiderFootInvestigation(payload.scan_id);
  } catch (error) {
    setToolStatus(
      spiderFootScanStatus,
      "error",
      error.message || "SpiderFoot investigation could not be started.",
    );
    spiderFootSpinner.hidden = true;
    spiderFootStartLabel.textContent = "Start SpiderFoot investigation";
    spiderFootStartButton.disabled = !spiderFootCanStart;
  }
}

function setMode(mode) {
  worldwideSerial += 1;
  worldwideCountriesSerial += 1;
  if (worldwideTimer) {
    globalThis.clearTimeout(worldwideTimer);
    worldwideTimer = null;
  }
  activeMode = mode === "worldwide" ? "worldwide" : "search";
  document.querySelectorAll("#mode-selector [data-mode]").forEach((button) => {
    const selected = button.dataset.mode === activeMode;
    button.setAttribute("aria-selected", String(selected));
  });
  closeCandidateDetails(false);
  setSearchPanelOpen(false);
  if (activeMode === "search") {
    worldwideFilterPanel.hidden = true;
    activeCountry = DEFAULT_COUNTRY;
    countryFilter.value = activeCountry;
    worldwideCountryFilter.value = activeCountry;
    mapView.clearWorldwide();
    if (currentResult) {
      updateCountryOptions(currentResult);
    }
    updateExportButton();
    setSearchState(currentResult ? "completed" : "ready");
    if (currentResult) {
      updateFilteredMap();
      updateSearchRadius(currentResult);
    } else {
      mapView.clear();
      updateSearchRadius(null);
    }
    setRequestMessage("");
    return;
  }
  activeCountry = DEFAULT_WORLDWIDE_COUNTRY;
  worldwideFilterPanel.hidden = false;
  countryFilter.value = activeCountry;
  worldwideCountryFilter.value = activeCountry;
  if (searchRadiusCircle) {
    mapView.map.removeLayer(searchRadiusCircle);
    searchRadiusCircle = null;
  }
  exportCsvButton.disabled = true;
  mapView.clearWorldwide();
  loadWorldwideCountries();
  refreshWorldwide();
}

async function loadWorldwideCountries() {
  const submittedSerial = ++worldwideCountriesSerial;
  try {
    const response = await fetch("/api/worldwide/countries", {
      headers: { Accept: "application/json" },
    });
    const payload = await response.json();
    if (submittedSerial !== worldwideCountriesSerial || activeMode !== "worldwide") {
      return;
    }
    if (!response.ok || !Array.isArray(payload?.countries)) {
      throw new Error("Country filter options are unavailable.");
    }
    replaceCountryOptions(
      worldwideCountryFilter,
      payload.countries,
      DEFAULT_COUNTRY,
      activeCountry,
    );
  } catch {
    if (submittedSerial === worldwideCountriesSerial && activeMode === "worldwide") {
      setRequestMessage("Country filter options are unavailable.", "error");
    }
  }
}

async function refreshWorldwide() {
  if (activeMode !== "worldwide") {
    return;
  }
  worldwideSerial += 1;
  const submittedSerial = worldwideSerial;
  const bounds = mapView.map.getBounds();
  const zoom = mapView.map.getZoom();
  const west = bounds.getWest();
  const south = bounds.getSouth();
  const east = bounds.getEast();
  const north = bounds.getNorth();
  const family = activeFamily;
  setSearchState("searching");
  const mapScope = activeCountry === "__unknown__"
    ? "Unknown country"
    : activeCountry === "PK"
      ? "Pakistan"
      : activeCountry || "Worldwide";
  setRequestMessage(`Loading ${mapScope} viewport…`, "info");
  try {
    if (activeCountry === "PK" && !(await mapView.basemapReady)) {
      if (submittedSerial !== worldwideSerial) {
        return;
      }
      setSearchState("error");
      setRequestMessage("Country boundary data is unavailable; map records were not displayed.", "error");
      mapView.clearWorldwide();
      return;
    }
    if (submittedSerial !== worldwideSerial || activeMode !== "worldwide") {
      return;
    }
    const detailed = zoom >= 9;
    const endpoint = detailed
      ? "/api/worldwide/records"
      : "/api/worldwide/country-summaries";
    const params = detailed
      ? new URLSearchParams({
        west: String(west),
        south: String(south),
        east: String(east),
        north: String(north),
        family,
        limit: "500",
      })
      : new URLSearchParams({ family });
    if (activeCountry) {
      params.set("country", activeCountry === "__unknown__" ? "" : activeCountry);
    }
    if (detailed) {
      params.set("offset", "0");
    }
    const response = await fetch(`${endpoint}?${params.toString()}`, {
      headers: { Accept: "application/json" },
    });
    if (submittedSerial !== worldwideSerial) {
      return;
    }
    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    if (submittedSerial !== worldwideSerial) {
      return;
    }
    if (!response.ok) {
      if (response.status === 503) {
        setSearchState("error");
        setRequestMessage("Worldwide map index unavailable.", "error");
        mapView.clearWorldwide();
        return;
      }
      setSearchState("error");
      setRequestMessage(
        typeof payload?.detail === "string"
          ? `Map query rejected: ${payload.detail}`
          : "Map query rejected.",
        "error",
      );
      return;
    }
    setSearchState("completed");
    setRequestMessage("", "info");
    if (detailed) {
      mapView.updateWorldwideRecords(payload, (entries) => openCandidateDetails(entries));
      const worldwideIpv4 = payload.ipv4_count;
      const worldwideIpv6 = payload.ipv6_count;
      document.getElementById("top-candidate-total").textContent =
        Number(payload.total_count || 0).toLocaleString();
      document.getElementById("top-candidate-ipv4").textContent =
        worldwideIpv4.toLocaleString();
      document.getElementById("top-candidate-ipv6").textContent =
        worldwideIpv6.toLocaleString();
    } else {
      mapView.updateWorldwideCountrySummaries(payload);
      const aggregateIpv4 = payload.summaries.reduce(
        (count, summary) => count + (summary.ipv4_count || 0),
        0,
      );
      const aggregateIpv6 = payload.summaries.reduce(
        (count, summary) => count + (summary.ipv6_count || 0),
        0,
      );
      const aggregateTotal = family === "ipv4"
        ? aggregateIpv4
        : family === "ipv6"
          ? aggregateIpv6
          : aggregateIpv4 + aggregateIpv6;
      document.getElementById("top-candidate-total").textContent =
        aggregateTotal.toLocaleString();
      document.getElementById("top-candidate-ipv4").textContent =
        (family === "ipv6" ? 0 : aggregateIpv4).toLocaleString();
      document.getElementById("top-candidate-ipv6").textContent =
        (family === "ipv4" ? 0 : aggregateIpv6).toLocaleString();
    }
  } catch {
    if (submittedSerial !== worldwideSerial) {
      return;
    }
    setSearchState("error");
    setRequestMessage("The local API is unavailable for map data.", "error");
  }
}

function scheduleWorldwideRefresh() {
  if (activeMode !== "worldwide") {
    return;
  }
  if (worldwideTimer) {
    globalThis.clearTimeout(worldwideTimer);
  }
  worldwideTimer = globalThis.setTimeout(() => {
    worldwideTimer = null;
    refreshWorldwide();
  }, 350);
}

function setExportMessage(message) {
  exportMessage.textContent = message;
}

function setSearchPanelOpen(open) {
  if (open && !intelligencePanel.hidden) {
    setIntelligencePanelOpen(false);
  }
  if (open && !authorizedTargetReviewPanel.hidden) {
    setAuthorizedTargetReviewOpen(false);
  }
  if (open) {
    closeCandidateDetails(false);
  }
  searchPanel.hidden = !open;
  searchToggle.setAttribute("aria-expanded", String(open));
  if (open) {
    focusBeforeSearch = document.activeElement;
    globalThis.requestAnimationFrame(() => latitudeInput.focus());
  } else if (focusBeforeSearch && typeof focusBeforeSearch.focus === "function") {
    focusBeforeSearch.focus();
    focusBeforeSearch = null;
  }
  globalThis.requestAnimationFrame(() => mapView.map.invalidateSize({ pan: false }));
}

function valueOrMissing(value) {
  if (value === null || value === undefined || String(value).trim() === "") {
    return "–";
  }
  const text = String(value);
  return text === "Unspecified dataset" || text === "Unspecified release"
    ? "–"
    : text;
}

function formatNumber(value, digits = 4) {
  return typeof value === "number" && Number.isFinite(value)
    ? value.toFixed(digits)
    : valueOrMissing(value);
}

function validateForm() {
  for (const input of [latitudeInput, longitudeInput, radiusInput]) {
    input.removeAttribute("aria-invalid");
  }
  const issues = [];
  const coordinates = [
    { input: latitudeInput, label: "Latitude", min: -90, max: 90 },
    { input: longitudeInput, label: "Longitude", min: -180, max: 180 },
  ];
  for (const field of coordinates) {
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
      return firstIssue
        ? `Invalid search: ${firstIssue.msg}`
        : "Invalid search parameters. Check the coordinate and radius values.";
    }
    return "Invalid search parameters. Check the coordinate and radius values.";
  }
  if (status === 503) {
    return "The read-only geographic index is unavailable.";
  }
  if (status >= 500) {
    return "The local API could not complete this search.";
  }
  return "The local API rejected this request.";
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
      color: "#38e1ff",
      fillColor: "#38e1ff",
      fillOpacity: 0.045,
      weight: 1.5,
      dashArray: "6 6",
      interactive: false,
    },
  ).addTo(mapView.map);
}

function updateCountryOptions(result) {
  const countries = new Set();
  for (const family of ["ipv4", "ipv6"]) {
    for (const candidate of result.candidates[family] || []) {
      if (candidate?.country !== null && candidate?.country !== undefined &&
          String(candidate.country).trim() !== "") {
        countries.add(String(candidate.country));
      }
    }
  }
  replaceCountryOptions(
    countryFilter,
    [...countries].sort((a, b) => a.localeCompare(b)),
    DEFAULT_COUNTRY,
    activeCountry,
  );
}

function replaceCountryOptions(select, countries, fallbackCountry, selectedCountry) {
  select.replaceChildren();
  const allOption = document.createElement("option");
  allOption.value = "";
  allOption.textContent = "All countries";
  select.append(allOption);
  const options = new Set(countries.map(String));
  const hasUnknown = options.delete("");
  if (fallbackCountry) {
    options.add(fallbackCountry);
  }
  if (hasUnknown) {
    const unknownOption = document.createElement("option");
    unknownOption.value = "__unknown__";
    unknownOption.textContent = "Unknown country";
    select.append(unknownOption);
  }
  for (const country of [...options].sort((a, b) => a.localeCompare(b))) {
    const option = document.createElement("option");
    option.value = country;
    option.textContent = country;
    select.append(option);
  }
  if (
    selectedCountry &&
    selectedCountry !== "__unknown__" &&
    !options.has(selectedCountry)
  ) {
    selectedCountry = fallbackCountry;
  }
  select.value = selectedCountry;
}

function getCandidateEntries() {
  return CandidateManagement.flattenCandidates(currentResult, candidateClassifications);
}

function updateCandidateCountryOptions(entries) {
  const selectedCountry = candidateCountryFilter.value;
  const countries = new Set(
    entries
      .map((entry) => String(entry.candidate?.country || ""))
      .filter(Boolean),
  );
  const hasUnknown = entries.some((entry) => !String(entry.candidate?.country || ""));
  candidateCountryFilter.replaceChildren();

  const allOption = document.createElement("option");
  allOption.value = "";
  allOption.textContent = "All countries";
  candidateCountryFilter.append(allOption);
  if (hasUnknown) {
    const unknownOption = document.createElement("option");
    unknownOption.value = "__unknown__";
    unknownOption.textContent = "Unknown country";
    candidateCountryFilter.append(unknownOption);
  }
  for (const country of [...countries].sort((a, b) => a.localeCompare(b))) {
    const option = document.createElement("option");
    option.value = country;
    option.textContent = country;
    candidateCountryFilter.append(option);
  }
  const availableValues = new Set(
    [...candidateCountryFilter.options].map((option) => option.value),
  );
  candidateCountryFilter.value = availableValues.has(selectedCountry) ? selectedCountry : "";
}

function setCandidateClassificationStatus(entries) {
  if (entries.length === 0) {
    candidateManagementStatus.textContent = "No returned candidate ranges to classify.";
    return;
  }
  if (candidateClassificationState === "loading") {
    candidateManagementStatus.textContent =
      `Classifying ${entries.length.toLocaleString()} returned ranges with the pinned IP registry.`;
    return;
  }
  if (candidateClassificationState === "error") {
    candidateManagementStatus.textContent =
      `Classification unavailable: ${candidateClassificationMessage} Candidate records remain listed; security status is not assessed.` +
      (currentResult?.candidates_truncated
        ? " The discovery response is truncated; only retained rows are available."
        : "");
    return;
  }
  const registry = candidateClassifications[0]?.registry_version;
  candidateManagementStatus.textContent =
    `${entries.length.toLocaleString()} returned ranges · ${registry || "IP registry version unavailable"} · authorization to scan is not assessed.` +
    (currentResult?.candidates_truncated
      ? " Discovery results are truncated; only retained rows are available."
      : "");
}

function createCandidateCell(text, className = "") {
  const cell = document.createElement("td");
  if (className) {
    cell.className = className;
  }
  cell.textContent = text;
  return cell;
}

function renderCandidateRow(entry) {
  const candidate = entry.candidate || {};
  const row = document.createElement("tr");
  row.dataset.candidateId = entry.id;
  row.tabIndex = 0;
  row.setAttribute(
    "aria-label",
    `Zoom to ${entry.family} range ${valueOrMissing(candidate.ip_start)} through ${valueOrMissing(candidate.ip_end)}`,
  );
  row.classList.toggle("candidate-row-highlighted", entry.id === highlightedCandidateId);
  const selectCell = document.createElement("td");
  selectCell.className = "candidate-select-column";
  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.dataset.candidateId = entry.id;
  checkbox.checked = selectedCandidateIds.has(entry.id);
  checkbox.setAttribute(
    "aria-label",
    `Select ${entry.family} range ${valueOrMissing(candidate.ip_start)} through ${valueOrMissing(candidate.ip_end)}`,
  );
  selectCell.append(checkbox);
  row.append(
    selectCell,
    createCandidateCell(entry.family === "ipv6" ? "IPv6" : "IPv4", "candidate-family-cell"),
    createCandidateCell(
      `${valueOrMissing(candidate.ip_start)} – ${valueOrMissing(candidate.ip_end)}`,
      "candidate-range-cell",
    ),
    createCandidateCell(valueOrMissing(candidate.country)),
    createCandidateCell(
      [candidate.region, candidate.city].filter(Boolean).map(String).join(" · ") || "–",
    ),
    createCandidateCell(
      `${formatNumber(candidate.latitude)}°, ${formatNumber(candidate.longitude)}°`,
      "candidate-number-cell",
    ),
    createCandidateCell(
      typeof candidate.distance_km === "number" && Number.isFinite(candidate.distance_km)
        ? `${candidate.distance_km.toFixed(2)} km`
        : "–",
      "candidate-number-cell",
    ),
    createCandidateCell("1", "candidate-number-cell"),
  );

  const classificationCell = document.createElement("td");
  const classification = entry.classification;
  const classificationLabel = classification?.classification ||
    (candidateClassificationState === "loading" ? "Classifying…" : "Unavailable");
  const classificationName = document.createElement("strong");
  classificationName.className = classification
    ? `candidate-classification candidate-classification-${classification.classification}`
    : "candidate-classification candidate-classification-unavailable";
  classificationName.textContent = classificationLabel.replace(/_/g, " ");
  const classificationDetail = document.createElement("span");
  classificationDetail.className = "candidate-classification-detail";
  classificationDetail.textContent = classification
    ? `${classification.globally_routable === true
      ? "Global routability: yes"
      : classification.globally_routable === false
        ? "Global routability: no"
        : "Global routability: uncertain"} · ` +
      `${classification.has_special_purpose_overlap ? "Special-purpose overlap · " : ""}` +
      `Authorization: ${classification.authorization_to_scan || "not assessed"}`
    : "Security status not assessed";
  classificationCell.append(classificationName, classificationDetail);
  classificationCell.title = classification
    ? `${(classification.categories || []).join(", ")}. Global routability does not authorize scanning.`
    : "The candidate range is retained, but its security classification is unavailable.";
  row.append(classificationCell);
  return row;
}

let visibleCandidatePageEntries = [];

function updateCandidateSelectionSummary(entries) {
  const counts = CandidateManagement.countSelected(entries, selectedCandidateIds);
  candidateSelectionCount.textContent =
    `${counts.total.toLocaleString()} selected ranges · IPv4 ${counts.ipv4.toLocaleString()} · IPv6 ${counts.ipv6.toLocaleString()}`;
  candidateSelectionCount.title =
    "Selection persists across pages and filters; export includes every selected retained range.";
  candidateExportButton.disabled = counts.total === 0;
  candidateReviewTargetButton.disabled = counts.total !== 1;
  const selectedOnPage = visibleCandidatePageEntries.filter(
    (entry) => selectedCandidateIds.has(entry.id),
  ).length;
  candidateSelectPage.checked =
    visibleCandidatePageEntries.length > 0 &&
    selectedOnPage === visibleCandidatePageEntries.length;
  candidateSelectPage.indeterminate =
    selectedOnPage > 0 && selectedOnPage < visibleCandidatePageEntries.length;
  candidateSelectPage.disabled = visibleCandidatePageEntries.length === 0;
}

function renderCandidateTable() {
  const entries = getCandidateEntries();
  candidateManagementToggle.disabled = entries.length === 0;
  updateCandidateCountryOptions(entries);
  setCandidateClassificationStatus(entries);
  const filtered = CandidateManagement.filterCandidates(entries, {
    country: candidateCountryFilter.value,
    family: candidateFamilyFilter,
    classification: candidateClassificationFilter.value,
  });
  const pageCount = Math.max(1, Math.ceil(filtered.length / CANDIDATE_PAGE_SIZE));
  candidatePage = Math.min(candidatePage, pageCount - 1);
  const start = candidatePage * CANDIDATE_PAGE_SIZE;
  visibleCandidatePageEntries = filtered.slice(start, start + CANDIDATE_PAGE_SIZE);
  candidateTableBody.replaceChildren(
    ...visibleCandidatePageEntries.map(renderCandidateRow),
  );
  candidatePageStatus.textContent = filtered.length === 0
    ? `0 matching ranges · ${entries.length.toLocaleString()} total`
    : `${(start + 1).toLocaleString()}–${(start + visibleCandidatePageEntries.length).toLocaleString()} of ${filtered.length.toLocaleString()} filtered · ${entries.length.toLocaleString()} total`;
  candidatePagePrevious.disabled = candidatePage === 0;
  candidatePageNext.disabled = candidatePage >= pageCount - 1;
  updateCandidateSelectionSummary(entries);
}

async function classifyCandidateRanges(result) {
  const serial = ++candidateClassificationSerial;
  const entries = CandidateManagement.flattenCandidates(result);
  candidateClassifications = [];
  candidateClassificationMessage = "";
  if (entries.length === 0) {
    candidateClassificationState = "ready";
    renderCandidateTable();
    return;
  }
  candidateClassificationState = "loading";
  renderCandidateTable();
  try {
    const response = await fetch("/api/classification/ranges", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        ranges: entries.map((entry) => ({
          record_index: entry.recordIndex,
          ip_start: entry.candidate?.ip_start,
          ip_end: entry.candidate?.ip_end,
        })),
      }),
    });
    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    if (!response.ok) {
      throw new Error(
        typeof payload?.detail === "string"
          ? payload.detail
          : "The local classification service returned an error.",
      );
    }
    if (!Array.isArray(payload?.ranges) || payload.ranges.length !== entries.length) {
      throw new Error("The classification response did not match the candidate count.");
    }
    const ordered = Array(entries.length).fill(null);
    for (const classification of payload.ranges) {
      const index = classification?.record_index;
      if (
        !Number.isInteger(index) ||
        index < 0 ||
        index >= entries.length ||
        ordered[index] !== null ||
        classification.ip_start !== entries[index].candidate?.ip_start ||
        classification.ip_end !== entries[index].candidate?.ip_end
      ) {
        throw new Error("The classification response did not match the returned ranges.");
      }
      ordered[index] = classification;
    }
    if (ordered.some((classification) => classification === null)) {
      throw new Error("A candidate range was missing from the classification response.");
    }
    if (serial !== candidateClassificationSerial || currentResult !== result) {
      return;
    }
    candidateClassifications = ordered;
    candidateClassificationState = "ready";
  } catch (error) {
    if (serial !== candidateClassificationSerial || currentResult !== result) {
      return;
    }
    candidateClassifications = Array(entries.length).fill(null);
    candidateClassificationState = "error";
    candidateClassificationMessage = error instanceof Error
      ? error.message
      : "Unknown classification error";
  }
  renderCandidateTable();
}

function getVisibleCandidates() {
  if (!currentResult) {
    return [];
  }
  const result = [];
  for (const family of ["ipv4", "ipv6"]) {
    if (activeFamily !== "all" && activeFamily !== family) {
      continue;
    }
    for (const candidate of currentResult.candidates[family] || []) {
      if (!activeCountry || String(candidate.country || "") === activeCountry) {
        result.push({ candidate, family });
      }
    }
  }
  return result;
}

function updateFilteredMap() {
  if (activeMode === "worldwide" || !currentResult) {
    return;
  }
  const visible = getVisibleCandidates();
  mapView.update({
    ...currentResult,
    country: activeCountry,
    candidates: {
      ipv4: visible.filter((entry) => entry.family === "ipv4").map((entry) => entry.candidate),
      ipv6: visible.filter((entry) => entry.family === "ipv6").map((entry) => entry.candidate),
    },
  });
}

function makeDetailsSection(title, fields) {
  const section = document.createElement("section");
  const heading = document.createElement("h3");
  heading.textContent = title;
  const list = document.createElement("dl");
  for (const [label, value] of fields) {
    const term = document.createElement("dt");
    term.textContent = label;
    const description = document.createElement("dd");
    description.textContent = value === null || value === undefined || String(value).trim() === ""
      ? "Unknown"
      : valueOrMissing(value);
    list.append(term, description);
  }
  section.append(heading, list);
  return section;
}

function openCandidateDetails(entries) {
  if (!entries || entries.length === 0) {
    closeCandidateDetails();
    return;
  }
  const { candidate, family } = entries[0];
  setSearchPanelOpen(false);
  focusBeforeDetails = document.activeElement;
  const scrollTop = detailsContent.scrollTop;
  const geographicFields = [
    ["Geographic source", "DB-IP"],
    ["Latitude", candidate.latitude],
    ["Longitude", candidate.longitude],
    ["Country", candidate.country],
    ["Region", candidate.region],
    ["City", candidate.city],
  ];
  if (activeMode === "search" && typeof candidate.distance_km === "number") {
    geographicFields.push([
      "Distance from search centre",
      `${candidate.distance_km.toFixed(3)} km`,
    ]);
  } else if (activeMode === "worldwide") {
    geographicFields.push([
      "Distance from search centre",
      "Not applicable; no geographic discovery centre",
    ]);
  }
  const networkFields = [
    ["IP start", candidate.ip_start],
    ["IP end", candidate.ip_end],
    ["Address family", family === "ipv6" ? "IPv6" : "IPv4"],
  ];
  if (candidate.result_label) {
    networkFields.push(["Candidate classification", candidate.result_label]);
  }
  const evidenceFields = activeMode === "worldwide"
    ? [
        ["Association classification", "Candidate geographic association"],
        ["Verified physical location", "No"],
        ["Evidence limitations", "DB-IP dataset coordinates are approximate and do not establish a device, subscriber, or physical location."],
        ["Matching method", candidate.matching_method],
      ]
    : provenanceFields(candidate);
  detailsContent.replaceChildren(
    makeDetailsSection("Geographic information", geographicFields),
    makeDetailsSection("Network information", networkFields),
    makeDetailsSection("Evidence and provenance", evidenceFields),
  );
  document.getElementById("candidate-details-title").textContent =
    `${family === "ipv6" ? "IPv6" : "IPv4"} · ${valueOrMissing(candidate.ip_start)}`;
  detailsPanel.hidden = false;
  document.body.classList.add("details-open");
  detailsContent.scrollTop = scrollTop;
  document.getElementById("candidate-details-close").focus();
  highlightCandidateRow(candidate, family);
  globalThis.requestAnimationFrame(() => mapView.map.invalidateSize({ pan: false }));
}

function highlightCandidateRow(candidate, family) {
  if (activeMode !== "search" || !currentResult) {
    return;
  }
  const entries = getCandidateEntries();
  const entry = entries.find((candidateEntry) =>
    candidateEntry.family === family && candidateEntry.candidate === candidate,
  );
  if (!entry) {
    return;
  }
  highlightedCandidateId = entry.id;
  candidateCountryFilter.value = String(candidate.country || "") || "__unknown__";
  candidateFamilyFilter = family;
  candidateClassificationFilter.value = "all";
  const filtered = CandidateManagement.filterCandidates(entries, {
    country: candidateCountryFilter.value,
    family: candidateFamilyFilter,
    classification: "all",
  });
  const entryIndex = filtered.findIndex((candidateEntry) => candidateEntry.id === entry.id);
  candidatePage = Math.max(0, Math.floor(entryIndex / CANDIDATE_PAGE_SIZE));
  document.querySelectorAll("[data-candidate-family]").forEach((button) => {
    button.setAttribute(
      "aria-pressed",
      String(button.dataset.candidateFamily === candidateFamilyFilter),
    );
  });
  renderCandidateTable();
}

function focusCandidateEntry(entry) {
  if (!entry) {
    return;
  }
  setCandidateManagementOpen(false);
  if (activeMode !== "search") {
    setMode("search");
  }
  activeFamily = entry.family;
  activeCountry = String(entry.candidate?.country || "");
  countryFilter.value = activeCountry;
  worldwideCountryFilter.value = activeCountry;
  document.querySelectorAll("[data-family]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.family === activeFamily));
  });
  document.querySelectorAll("[data-world-family]").forEach((button) => {
    button.setAttribute(
      "aria-pressed",
      String(button.dataset.worldFamily === activeFamily),
    );
  });
  highlightedCandidateId = entry.id;
  updateFilteredMap();
  mapView.focusCandidate(entry.candidate);
}

function provenanceFields(candidate = null) {
  const provenance = candidate?.source_provenance || currentResult?.source_provenance || {};
  return [
    ["Dataset source", currentResult?.dataset_name || provenance.source_url],
    ["Dataset release", currentResult?.dataset_release_identifier],
    ["Manifest status", currentResult?.provenance_status || provenance.provenance_status],
    ["Local provenance", provenance.local_provenance_status],
    ["SHA-256", provenance.sha256],
    ["Checksum verification", provenance.checksum_verification_status],
    ["License status", provenance.license_status],
    ["Attribution status", provenance.attribution_status],
    ["Matching method", candidate?.matching_method],
    ["Evidence limitations", Array.isArray(candidate?.evidence_limitations)
      ? candidate.evidence_limitations.join("; ")
      : null],
  ];
}

function openProvenanceDetails() {
  if (!currentResult) {
    setRequestMessage("Run a discovery search to view dataset provenance.", "info");
    return;
  }
  setSearchPanelOpen(false);
  focusBeforeDetails = document.activeElement;
  detailsContent.replaceChildren(makeDetailsSection("Dataset provenance", provenanceFields()));
  document.getElementById("candidate-details-title").textContent = "Dataset provenance";
  detailsPanel.hidden = false;
  document.body.classList.add("details-open");
  document.getElementById("candidate-details-close").focus();
}

function closeCandidateDetails(restoreFocus = true) {
  const wasOpen = !detailsPanel.hidden;
  detailsPanel.hidden = true;
  document.body.classList.remove("details-open");
  if (restoreFocus && wasOpen && focusBeforeDetails && typeof focusBeforeDetails.focus === "function") {
    focusBeforeDetails.focus();
  }
  focusBeforeDetails = null;
  globalThis.requestAnimationFrame(() => mapView.map.invalidateSize({ pan: false }));
}

function renderResult(result) {
  clearAuthorizedTargetReview();
  currentResult = result;
  activeFamily = "all";
  activeCountry = DEFAULT_COUNTRY;
  candidateFamilyFilter = "all";
  candidatePage = 0;
  candidateClassifications = [];
  candidateClassificationMessage = "";
  candidateClassificationState = "loading";
  selectedCandidateIds = new Set();
  candidateCountryFilter.value = "";
  candidateClassificationFilter.value = "all";
  candidateExportMessage.textContent = "";
  updateTopCandidateCounts(result);
  updateCountryOptions(result);
  updateExportButton();
  updateFilteredMap();
  updateSearchRadius(result);
  datasetStatusText.textContent =
    `${valueOrMissing(result.dataset_name)} · ${valueOrMissing(result.provenance_status)}`;
  datasetStatus.title =
    `${valueOrMissing(result.dataset_name)} · ${valueOrMissing(result.dataset_release_identifier)} · ` +
    `${valueOrMissing(result.provenance_status)}. Select to view provenance details.`;
  datasetStatus.dataset.state = result.provenance_status === "PATH_MATCH" ? "reported" : "warning";
  document.querySelectorAll("[data-family]").forEach((button) => {
    const selected = button.dataset.family === activeFamily;
    button.setAttribute("aria-pressed", String(selected));
  });
  document.querySelectorAll("[data-world-family]").forEach((button) => {
    const selected = button.dataset.worldFamily === activeFamily;
    button.setAttribute("aria-pressed", String(selected));
  });
  document.querySelectorAll("[data-candidate-family]").forEach((button) => {
    const selected = button.dataset.candidateFamily === candidateFamilyFilter;
    button.setAttribute("aria-pressed", String(selected));
  });
  renderCandidateTable();
  classifyCandidateRanges(result);
}

function updateExportButton() {
  const candidates = currentResult?.candidates;
  exportCsvButton.disabled = !(
    (Array.isArray(candidates?.ipv4) && candidates.ipv4.length > 0) ||
    (Array.isArray(candidates?.ipv6) && candidates.ipv6.length > 0)
  );
}

function clearResult() {
  requestSerial += 1;
  candidateClassificationSerial += 1;
  currentResult = null;
  clearAuthorizedTargetReview();
  candidateClassifications = [];
  candidateClassificationState = "idle";
  candidateClassificationMessage = "";
  selectedCandidateIds = new Set();
  candidatePage = 0;
  candidateFamilyFilter = "all";
  setCandidateManagementOpen(false);
  candidateExportMessage.textContent = "";
  candidateClassificationFilter.value = "all";
  candidateCountryFilter.value = "";
  document.querySelectorAll("[data-candidate-family]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.candidateFamily === "all"));
  });
  renderCandidateTable();
  activeFamily = "all";
  activeCountry = DEFAULT_COUNTRY;
  form.reset();
  for (const input of [latitudeInput, longitudeInput, radiusInput]) {
    input.removeAttribute("aria-invalid");
  }
  mapView.clear();
  updateSearchRadius(null);
  updateTopCandidateCounts(null);
  datasetStatus.dataset.state = "pending";
  datasetStatusText.textContent = "Awaiting search";
  exportCsvButton.disabled = true;
  setExportMessage("");
  setRequestMessage("");
  setSearchState("ready");
  closeCandidateDetails();
  countryFilter.value = DEFAULT_COUNTRY;
  worldwideCountryFilter.value = DEFAULT_COUNTRY;
  document.querySelectorAll("[data-family]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.family === "all"));
  });
  document.querySelectorAll("[data-world-family]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.worldFamily === "all"));
  });
  liveStatus.textContent = "Displayed search result cleared.";
}

function exportCurrentResult() {
  if (exportCsvButton.disabled || !currentResult) {
    return;
  }
  try {
    const csv = GeographicDiscoveryCsv.buildCsv(currentResult);
    downloadCsvFile(csv, GeographicDiscoveryCsv.createFilename(currentResult));
    setExportMessage(currentResult.candidates_truncated
      ? "CSV downloaded with retained candidates only; the result is truncated."
      : "CSV downloaded with all retained candidates.");
  } catch {
    setExportMessage("CSV export could not be prepared. The search result is unchanged.");
  }
}

function exportSelectedCandidateRanges() {
  const selectedEntries = getCandidateEntries().filter(
    (entry) => selectedCandidateIds.has(entry.id),
  );
  if (selectedEntries.length === 0 || !currentResult) {
    return;
  }
  try {
    const csv = GeographicDiscoveryCsv.buildCandidateRangesCsv(
      currentResult,
      selectedEntries,
    );
    downloadCsvFile(
      csv,
      GeographicDiscoveryCsv.createCandidateRangesFilename(currentResult),
    );
    candidateExportMessage.textContent =
      `CSV downloaded with ${selectedEntries.length.toLocaleString()} selected ranges.`;
  } catch {
    candidateExportMessage.textContent =
      "Candidate CSV export could not be prepared; the selection is unchanged.";
  }
}

function downloadCsvFile(csv, filename) {
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = filename;
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
  globalThis.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
}

function exportCameraResults() {
  if (cameraExportButton.disabled || !currentNmapResult) {
    return;
  }
  try {
    const csv = GeographicDiscoveryCsv.buildCameraCsv(currentNmapResult);
    downloadCsvFile(
      csv,
      GeographicDiscoveryCsv.createCameraFilename(currentNmapResult),
    );
    cameraExportMessage.textContent = "Camera identification CSV downloaded.";
  } catch {
    cameraExportMessage.textContent = "Camera CSV export could not be prepared.";
  }
}

async function submitSearch(event) {
  event.preventDefault();
  if (activeMode !== "search") {
    setMode("search");
  }
  if (isLoading) {
    return;
  }
  setRequestMessage("");
  const issues = validateForm();
  if (issues.length > 0) {
    const message = issues.join(" ");
    setRequestMessage(message);
    liveStatus.textContent = "Search input needs attention.";
    return;
  }

  const request = {
    latitude: latitudeInput.valueAsNumber,
    longitude: longitudeInput.valueAsNumber,
    radius_km: radiusInput.valueAsNumber,
  };
  requestSerial += 1;
  const submittedSerial = requestSerial;
  setLoading(true);
  setSearchState("searching");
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
    if (submittedSerial !== requestSerial) {
      return;
    }
    if (!response.ok) {
      const message = showApiFailure(response.status, payload);
      setSearchState("error");
      setRequestMessage(currentResult
        ? `${message} The last successful result remains displayed.`
        : message);
      liveStatus.textContent = message;
      return;
    }
    if (!payload || !payload.candidates ||
        !Array.isArray(payload.candidates.ipv4) ||
        !Array.isArray(payload.candidates.ipv6)) {
      setSearchState("error");
      setRequestMessage("The API response did not contain the expected discovery result.");
      return;
    }
    setApiStatus("connected", "Local API reachable");
    renderResult(payload);
    setSearchState("completed");
    setRequestMessage(payload.total_candidate_count === 0
      ? "Search completed with no matching candidate ranges."
      : `${payload.returned_candidate_count} candidate ranges returned.`, "info");
    liveStatus.textContent = payload.total_candidate_count === 0
      ? "Search completed with no matching candidate ranges."
      : `Search ${payload.search_id} completed.`;
    setSearchPanelOpen(false);
  } catch {
    if (submittedSerial !== requestSerial) {
      return;
    }
    setSearchState("error");
    const message = currentResult
      ? "The local API is unavailable. The last successful result remains displayed."
      : "The local API is unavailable.";
    setRequestMessage(message);
    liveStatus.textContent = message;
    setApiStatus("unavailable", "Local API unavailable");
  } finally {
    if (submittedSerial === requestSerial) {
      setLoading(false);
    }
  }
}

form.addEventListener("submit", submitSearch);
nmapForm.addEventListener("submit", submitNmapScan);
spiderFootForm.addEventListener("submit", submitSpiderFootInvestigation);
spiderFootRefreshButton.addEventListener("click", () => {
  if (activeSpiderFootScanId) {
    pollSpiderFootInvestigation(activeSpiderFootScanId);
  }
});
intelligenceToggle.addEventListener("click", () => {
  setIntelligencePanelOpen(intelligencePanel.hidden);
});
document.getElementById("intelligence-close").addEventListener("click", () => {
  setIntelligencePanelOpen(false);
});
clearButton.addEventListener("click", clearResult);
exportCsvButton.addEventListener("click", exportCurrentResult);
candidateManagementToggle.addEventListener("click", () => {
  setCandidateManagementOpen(candidateManagementPanel.hidden);
});
document.getElementById("candidate-management-close").addEventListener(
  "click",
  () => setCandidateManagementOpen(false),
);
candidateExportButton.addEventListener("click", exportSelectedCandidateRanges);
candidateReviewTargetButton.addEventListener("click", openTargetReviewForSelectedCandidate);
document.getElementById("authorized-target-review-close").addEventListener(
  "click",
  () => setAuthorizedTargetReviewOpen(false),
);
document.getElementById("authorized-target-return").addEventListener("click", () => {
  setAuthorizedTargetReviewOpen(false);
  setCandidateManagementOpen(true);
});
authorizedTargetOpenNmap.addEventListener("click", openExistingNmapControls);
authorizedTargetReviewForm.addEventListener("submit", submitTargetReview);
for (const input of [
  authorizedTargetIpInput,
  authorizedTargetScopeInput,
  authorizedTargetConfirmedInput,
]) {
  input.addEventListener("input", invalidateTargetReview);
  input.addEventListener("change", invalidateTargetReview);
}
candidateCountryFilter.addEventListener("change", () => {
  candidatePage = 0;
  renderCandidateTable();
});
candidateClassificationFilter.addEventListener("change", () => {
  candidatePage = 0;
  renderCandidateTable();
});
document.querySelectorAll("[data-candidate-family]").forEach((button) => {
  button.addEventListener("click", () => {
    candidateFamilyFilter = button.dataset.candidateFamily;
    candidatePage = 0;
    document.querySelectorAll("[data-candidate-family]").forEach((filterButton) => {
      filterButton.setAttribute(
        "aria-pressed",
        String(filterButton.dataset.candidateFamily === candidateFamilyFilter),
      );
    });
    renderCandidateTable();
  });
});
candidateSelectPage.addEventListener("change", () => {
  const nextSelection = new Set(selectedCandidateIds);
  for (const entry of visibleCandidatePageEntries) {
    if (candidateSelectPage.checked) {
      nextSelection.add(entry.id);
    } else {
      nextSelection.delete(entry.id);
    }
  }
  selectedCandidateIds = nextSelection;
  renderCandidateTable();
});
candidateTableBody.addEventListener("change", (event) => {
  const checkbox = event.target;
  const candidateId = checkbox?.dataset?.candidateId;
  if (!candidateId) {
    return;
  }
  selectedCandidateIds = CandidateManagement.toggleSelection(
    selectedCandidateIds,
    candidateId,
    checkbox.checked,
  );
  updateCandidateSelectionSummary(getCandidateEntries());
});
candidateTableBody.addEventListener("click", (event) => {
  if (event.target?.closest?.("input, button, a, select")) {
    return;
  }
  const row = event.target?.closest?.("tr[data-candidate-id]");
  const entry = visibleCandidatePageEntries.find(
    (candidateEntry) => candidateEntry.id === row?.dataset?.candidateId,
  );
  if (entry) {
    focusCandidateEntry(entry);
  }
});
candidateTableBody.addEventListener("keydown", (event) => {
  if (
    (event.key !== "Enter" && event.key !== " ") ||
    event.target?.closest?.("input, button, a, select")
  ) {
    return;
  }
  const row = event.target?.closest?.("tr[data-candidate-id]");
  const entry = visibleCandidatePageEntries.find(
    (candidateEntry) => candidateEntry.id === row?.dataset?.candidateId,
  );
  if (entry) {
    event.preventDefault();
    focusCandidateEntry(entry);
  }
});
candidatePagePrevious.addEventListener("click", () => {
  candidatePage = Math.max(0, candidatePage - 1);
  renderCandidateTable();
});
candidatePageNext.addEventListener("click", () => {
  candidatePage += 1;
  renderCandidateTable();
});
cameraExportButton.addEventListener("click", exportCameraResults);
searchToggle.addEventListener("click", () => {
  if (activeMode !== "search") {
    setMode("search");
  }
  setSearchPanelOpen(searchPanel.hidden);
});
document.getElementById("search-close").addEventListener("click", () => setSearchPanelOpen(false));
document.getElementById("candidate-details-close").addEventListener("click", closeCandidateDetails);
datasetStatus.addEventListener("click", openProvenanceDetails);
document.getElementById("reset-map-view").addEventListener("click", () => {
  mapView.resetView();
  const { defaultCenter, defaultZoom } = GeographicMapView.mapConfig;
  setRequestMessage(
    `Map view reset to ${defaultCenter[0]}, ${defaultCenter[1]} · zoom ${defaultZoom}.`,
    "info",
  );
});
for (const select of [countryFilter, worldwideCountryFilter]) {
  select.addEventListener("change", (event) => {
    activeCountry = event.target.value;
    countryFilter.value = activeCountry;
    worldwideCountryFilter.value = activeCountry;
    updateFilteredMap();
    if (activeMode === "worldwide") {
      if (activeCountry) {
        mapView.zoomToCountry(activeCountry);
      }
      scheduleWorldwideRefresh();
    }
  });
}
document.querySelectorAll("[data-family]").forEach((button) => {
  button.addEventListener("click", () => {
    activeFamily = button.dataset.family;
    document.querySelectorAll("[data-family]").forEach((filterButton) => {
      filterButton.setAttribute(
        "aria-pressed",
        String(filterButton.dataset.family === activeFamily),
      );
    });
    document.querySelectorAll("[data-world-family]").forEach((filterButton) => {
      filterButton.setAttribute(
        "aria-pressed",
        String(filterButton.dataset.worldFamily === activeFamily),
      );
    });
    updateFilteredMap();
    if (activeMode === "worldwide") {
      scheduleWorldwideRefresh();
    }
  });
});
document.querySelectorAll("[data-world-family]").forEach((button) => {
  button.addEventListener("click", () => {
    activeFamily = button.dataset.worldFamily;
    document.querySelectorAll("[data-family]").forEach((filterButton) => {
      filterButton.setAttribute(
        "aria-pressed",
        String(filterButton.dataset.family === activeFamily),
      );
    });
    document.querySelectorAll("[data-world-family]").forEach((filterButton) => {
      filterButton.setAttribute(
        "aria-pressed",
        String(filterButton.dataset.worldFamily === activeFamily),
      );
    });
    updateFilteredMap();
    if (activeMode === "worldwide") {
      scheduleWorldwideRefresh();
    }
  });
});
document.querySelectorAll("#mode-selector [data-mode]").forEach((button) => {
  button.addEventListener("click", () => setMode(button.dataset.mode));
});
if (typeof mapView.map.on === "function") {
  mapView.map.on("moveend", scheduleWorldwideRefresh);
  mapView.map.on("zoomend", scheduleWorldwideRefresh);
}
for (const input of [latitudeInput, longitudeInput, radiusInput]) {
  input.addEventListener("input", () => input.removeAttribute("aria-invalid"));
}
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    if (!authorizedTargetReviewPanel.hidden) {
      setAuthorizedTargetReviewOpen(false);
    }
    if (!candidateManagementPanel.hidden) {
      setCandidateManagementOpen(false);
    }
    if (!intelligencePanel.hidden) {
      setIntelligencePanelOpen(false);
    }
    if (!searchPanel.hidden) {
      setSearchPanelOpen(false);
    }
    closeCandidateDetails();
  }
});

setSearchState("ready");
updateTopCandidateCounts(null);
loadNmapStatus();
loadSpiderFootStatus();
satelliteNote.setAttribute(
  "aria-label",
  GeographicMapView.mapConfig.satelliteUnavailableMessage,
);
checkApiStatus();
