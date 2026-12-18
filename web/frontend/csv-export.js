"use strict";

const GeographicDiscoveryCsv = (() => {
  const columns = [
    { header: "search_id", source: "result", key: "search_id", text: true },
    { header: "report_generated_at_utc", source: "generated", key: "report_generated_at_utc", text: true },
    { header: "search_latitude", source: "result", key: "latitude" },
    { header: "search_longitude", source: "result", key: "longitude" },
    { header: "search_radius_km", source: "result", key: "search_radius_km" },
    { header: "dataset_name", source: "result", key: "dataset_name", text: true },
    { header: "dataset_release_identifier", source: "result", key: "dataset_release_identifier", text: true },
    { header: "source_path", source: "provenance", key: "source_path", text: true },
    { header: "source_url", source: "provenance", key: "source_url", text: true },
    { header: "source_sha256", source: "provenance", key: "sha256", text: true },
    { header: "geographic_accuracy_verified", source: "result", key: "geographic_accuracy_verified" },
    { header: "candidates_truncated", source: "result", key: "candidates_truncated" },
    { header: "total_candidate_count", source: "result", key: "total_candidate_count" },
    { header: "returned_candidate_count", source: "result", key: "returned_candidate_count" },
    { header: "address_family", source: "candidate", key: "address_family" },
    { header: "ip_start", source: "candidate", key: "ip_start", text: true },
    { header: "ip_end", source: "candidate", key: "ip_end", text: true },
    { header: "continent", source: "candidate", key: "continent", text: true },
    { header: "country", source: "candidate", key: "country", text: true },
    { header: "region", source: "candidate", key: "region", text: true },
    { header: "city", source: "candidate", key: "city", text: true },
    { header: "latitude", source: "candidate", key: "latitude" },
    { header: "longitude", source: "candidate", key: "longitude" },
    { header: "distance_km", source: "candidate", key: "distance_km" },
    { header: "matching_method", source: "candidate", key: "matching_method", text: true },
    { header: "geographic_granularity", source: "candidate", key: "geographic_granularity", text: true },
    { header: "evidence_limitations", source: "candidate", key: "evidence_limitations", format: "json", text: true },
    { header: "result_label", source: "candidate", key: "result_label", text: true },
    { header: "confidence", source: "literal", key: "not_assessed", text: true },
    {
      header: "confidence_basis",
      source: "literal",
      key: "Geographic confidence is not quantified; DB-IP coordinates are approximate associations.",
      text: true,
    },
  ];
  const cameraColumns = [
    { header: "ip_address", key: "ip_address", text: true },
    { header: "camera_classification", key: "result_label", text: true },
    { header: "potential_manufacturer", key: "potential_manufacturer", text: true },
    { header: "possible_model", key: "possible_model", text: true },
    { header: "detected_services", key: "detected_services", format: "json", text: true },
    { header: "confidence", key: "confidence", text: true },
    { header: "confidence_reasons", key: "confidence_reasons", format: "json", text: true },
    { header: "evidence_source", key: "evidence_source", text: true },
    { header: "scan_timestamp", key: "scan_timestamp", text: true },
    { header: "ip_classification", key: "ip_classification.classification", text: true },
    { header: "ip_classification_categories", key: "ip_classification.categories", format: "json", text: true },
    { header: "globally_routable", key: "ip_classification.globally_routable" },
    { header: "authorization_to_scan", key: "ip_classification.authorization_to_scan", text: true },
    { header: "ip_classification_registry", key: "ip_classification.registry_version", text: true },
    { header: "ip_classification_special_purpose_overlaps", key: "ip_classification.special_purpose_overlaps", format: "json", text: true },
    { header: "ip_classification_limitations", key: "ip_classification.limitations", format: "json", text: true },
    { header: "geographic_association_source", key: "geographic_association.source", text: true },
    { header: "geographic_association_status", key: "geographic_association.status", text: true },
    { header: "geographic_ip_start", key: "geographic_association.ip_start", text: true },
    { header: "geographic_ip_end", key: "geographic_association.ip_end", text: true },
    { header: "geographic_country", key: "geographic_association.country", text: true },
    { header: "geographic_region", key: "geographic_association.region", text: true },
    { header: "geographic_city", key: "geographic_association.city", text: true },
    { header: "geographic_latitude", key: "geographic_association.latitude" },
    { header: "geographic_longitude", key: "geographic_association.longitude" },
    { header: "geographic_coordinate_interpretation", key: "geographic_association.coordinate_interpretation", text: true },
    { header: "geographic_accuracy_verified", key: "geographic_association.geographic_accuracy_verified" },
    { header: "camera_location_status", key: "camera_location.status", text: true },
    { header: "camera_location_latitude", key: "camera_location.latitude" },
    { header: "camera_location_longitude", key: "camera_location.longitude" },
    { header: "camera_location_interpretation", key: "camera_location.interpretation", text: true },
    { header: "limitations", key: "limitations", format: "json", text: true },
  ];
  const candidateRangeColumns = [
    { header: "ip_start", path: "candidate.ip_start", text: true },
    { header: "ip_end", path: "candidate.ip_end", text: true },
    { header: "ip_version", path: "family_version" },
    { header: "country", path: "candidate.country", text: true },
    { header: "region", path: "candidate.region", text: true },
    { header: "city", path: "candidate.city", text: true },
    { header: "latitude", path: "candidate.latitude" },
    { header: "longitude", path: "candidate.longitude" },
    { header: "distance_km", path: "candidate.distance_km" },
    { header: "record_count", path: "record_count" },
    { header: "classification", path: "classification.classification", text: true },
    { header: "classification_categories", path: "classification.categories", format: "json", text: true },
    { header: "classification_registry_version", path: "classification.registry_version", text: true },
    { header: "globally_routable", path: "classification.globally_routable" },
    { header: "contains_globally_routable_addresses", path: "classification.contains_globally_routable_addresses" },
    { header: "has_special_purpose_overlap", path: "classification.has_special_purpose_overlap" },
    { header: "special_purpose_overlaps", path: "classification.special_purpose_overlaps", format: "json", text: true },
    { header: "authorization_to_scan", path: "classification.authorization_to_scan", text: true },
    { header: "source", path: "source", text: true },
    { header: "dataset_name", path: "result.dataset_name", text: true },
    { header: "dataset_release_identifier", path: "result.dataset_release_identifier", text: true },
    { header: "source_url", path: "result.source_provenance.source_url", text: true },
    { header: "source_sha256", path: "result.source_provenance.sha256", text: true },
    { header: "report_generated_at_utc", path: "generated_at", text: true },
    { header: "geographic_limitations", path: "geographic_limitations", format: "json", text: true },
    { header: "security_limitations", path: "security_limitations", format: "json", text: true },
  ];
  const formulaPrefix = /^[\s\u0000-\u001f\u007f-\u009f]*[=+\-@]/;
  const quoteRequired = /[",\r\n\u0000-\u001f\u007f-\u009f]/;

  function csvCell(value, protectText) {
    if (value === null || value === undefined) {
      return "";
    }
    if (typeof value !== "string" && typeof value !== "number" && typeof value !== "boolean") {
      return "";
    }

    let text = String(value);
    if (protectText && typeof value === "string" && formulaPrefix.test(text)) {
      text = `'${text}`;
    }
    if (quoteRequired.test(text)) {
      return `"${text.replace(/"/g, '""')}"`;
    }
    return text;
  }

  function serializeRow(values) {
    return values.map((value) => csvCell(value.value, value.text)).join(",");
  }

  function getValue(source, key, format, result, candidate, generatedAt) {
    let value;
    if (source === "result") {
      value = result?.[key];
    } else if (source === "provenance") {
      value = result?.source_provenance?.[key];
    } else if (source === "literal") {
      value = key;
    } else if (source === "generated") {
      value = generatedAt;
    } else {
      value = candidate[key];
    }
    if (format === "json" && Array.isArray(value)) {
      return JSON.stringify(value);
    }
    return value;
  }

  function buildCsv(result, generatedAt = new Date()) {
    const reportTimestamp = generatedAt.toISOString();
    const records = [];
    for (const family of ["ipv4", "ipv6"]) {
      const candidates = result?.candidates?.[family];
      if (!Array.isArray(candidates)) {
        continue;
      }
      for (const candidate of candidates) {
        if (!candidate || typeof candidate !== "object" || Array.isArray(candidate)) {
          continue;
        }
        records.push(
          columns.map((column) => ({
            value: getValue(
              column.source,
              column.key,
              column.format,
              result,
              candidate,
              reportTimestamp,
            ),
            text: Boolean(column.text),
          })),
        );
      }
    }

    const header = columns.map((column) => ({ value: column.header, text: false }));
    const rows = [serializeRow(header), ...records.map(serializeRow)];
    return `\uFEFF${rows.join("\r\n")}\r\n`;
  }

  function getCameraValue(camera, column) {
    const value = column.key.split(".").reduce(
      (current, key) => (current && typeof current === "object" ? current[key] : undefined),
      camera,
    );
    if (column.format === "json" && Array.isArray(value)) {
      return JSON.stringify(value);
    }
    return value;
  }

  function buildCameraCsv(scanResult) {
    const identifications = Array.isArray(scanResult?.camera_identifications)
      ? scanResult.camera_identifications
      : [];
    const records = identifications
      .filter((camera) => camera && typeof camera === "object" && !Array.isArray(camera))
      .map((camera) => cameraColumns.map((column) => ({
        value: getCameraValue(camera, column),
        text: Boolean(column.text),
      })));
    const header = cameraColumns.map((column) => ({ value: column.header, text: false }));
    return `\uFEFF${[serializeRow(header), ...records.map(serializeRow)].join("\r\n")}\r\n`;
  }

  function candidateRangeValue(entry, column, result, generatedAt) {
    const values = {
      family_version: entry.family === "ipv6" ? 6 : 4,
      record_count: 1,
      source: "DB-IP via geographic discovery",
      result,
      generated_at: generatedAt,
      geographic_limitations: [
        ...(Array.isArray(entry.candidate?.evidence_limitations)
          ? entry.candidate.evidence_limitations
          : []),
        "Approximate IP geographic association; not a verified physical device location.",
      ],
      security_limitations: Array.isArray(entry.classification?.limitations)
        ? entry.classification.limitations
        : ["IP range classification unavailable; security status is not assessed."],
      candidate: entry.candidate,
      classification: entry.classification,
    };
    const value = column.path.split(".").reduce(
      (current, key) => (current && typeof current === "object" ? current[key] : undefined),
      values,
    );
    if (column.path === "classification.classification" && !value) {
      return "unclassified";
    }
    if (column.path === "classification.globally_routable" && value == null) {
      return "uncertain";
    }
    if (column.path === "classification.authorization_to_scan" && !value) {
      return "not_assessed";
    }
    if (column.path === "classification.registry_version" && !value) {
      return "unavailable";
    }
    if (
      (column.path === "classification.categories" ||
        column.path === "classification.special_purpose_overlaps") &&
      !Array.isArray(value)
    ) {
      return "[]";
    }
    if (column.format === "json" && Array.isArray(value)) {
      return JSON.stringify(value);
    }
    return value;
  }

  function buildCandidateRangesCsv(result, selectedEntries, generatedAt = new Date()) {
    const reportTimestamp = generatedAt.toISOString();
    const header = candidateRangeColumns.map((column) => ({
      value: column.header,
      text: false,
    }));
    const rows = selectedEntries.map((entry) =>
      serializeRow(candidateRangeColumns.map((column) => ({
        value: candidateRangeValue(entry, column, result, reportTimestamp),
        text: Boolean(column.text),
      }))),
    );
    return `\uFEFF${[serializeRow(header), ...rows].join("\r\n")}\r\n`;
  }

  function createFilename(result, now = new Date()) {
    const searchId = typeof result?.search_id === "string" ? result.search_id.trim() : "";
    const safeSearchId = searchId
      .replace(/[^A-Za-z0-9._-]+/g, "-")
      .replace(/^[.-]+|[.-]+$/g, "");
    const timestamp = now.toISOString().replace(/[.:]/g, "-");
    const identifier = safeSearchId || timestamp;
    return `geographic-discovery-${identifier}.csv`;
  }

  function createCameraFilename(scanResult, now = new Date()) {
    const target = typeof scanResult?.target === "string" ? scanResult.target.trim() : "";
    const safeTarget = target
      .replace(/[^A-Za-z0-9._-]+/g, "-")
      .replace(/^[.-]+|[.-]+$/g, "");
    const timestamp = now.toISOString().replace(/[.:]/g, "-");
    return `camera-identification-${safeTarget || timestamp}.csv`;
  }

  function createCandidateRangesFilename(result, now = new Date()) {
    const searchId = typeof result?.search_id === "string" ? result.search_id.trim() : "";
    const safeSearchId = searchId
      .replace(/[^A-Za-z0-9._-]+/g, "-")
      .replace(/^[.-]+|[.-]+$/g, "");
    const timestamp = now.toISOString().replace(/[.:]/g, "-");
    return `geographic-ip-candidates-${safeSearchId || timestamp}.csv`;
  }

  return Object.freeze({
    buildCsv,
    buildCameraCsv,
    buildCandidateRangesCsv,
    createFilename,
    createCameraFilename,
    createCandidateRangesFilename,
  });
})();

if (typeof module === "object" && module.exports) {
  module.exports = GeographicDiscoveryCsv;
}
globalThis.GeographicDiscoveryCsv = GeographicDiscoveryCsv;
