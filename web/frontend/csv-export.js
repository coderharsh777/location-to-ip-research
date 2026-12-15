"use strict";

const GeographicDiscoveryCsv = (() => {
  const columns = [
    { header: "search_id", source: "result", key: "search_id", text: true },
    { header: "search_latitude", source: "result", key: "latitude" },
    { header: "search_longitude", source: "result", key: "longitude" },
    { header: "search_radius_km", source: "result", key: "search_radius_km" },
    { header: "dataset_name", source: "result", key: "dataset_name", text: true },
    { header: "dataset_release_identifier", source: "result", key: "dataset_release_identifier", text: true },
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

  function getValue(source, key, format, result, candidate) {
    const value = source === "result" ? result?.[key] : candidate[key];
    if (format === "json" && Array.isArray(value)) {
      return JSON.stringify(value);
    }
    return value;
  }

  function buildCsv(result) {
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
            value: getValue(column.source, column.key, column.format, result, candidate),
            text: Boolean(column.text),
          })),
        );
      }
    }

    const header = columns.map((column) => ({ value: column.header, text: false }));
    const rows = [serializeRow(header), ...records.map(serializeRow)];
    return `\uFEFF${rows.join("\r\n")}\r\n`;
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

  return Object.freeze({ buildCsv, createFilename });
})();

if (typeof module === "object" && module.exports) {
  module.exports = GeographicDiscoveryCsv;
}
globalThis.GeographicDiscoveryCsv = GeographicDiscoveryCsv;
