"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");

const { buildCsv, createFilename } = require("../../web/frontend/csv-export.js");

const headers = [
  "search_id",
  "search_latitude",
  "search_longitude",
  "search_radius_km",
  "dataset_name",
  "dataset_release_identifier",
  "geographic_accuracy_verified",
  "candidates_truncated",
  "total_candidate_count",
  "returned_candidate_count",
  "address_family",
  "ip_start",
  "ip_end",
  "continent",
  "country",
  "region",
  "city",
  "latitude",
  "longitude",
  "distance_km",
  "matching_method",
  "geographic_granularity",
  "evidence_limitations",
  "result_label",
];

function column(name) {
  return headers.indexOf(name);
}

function candidate(overrides = {}) {
  return {
    address_family: 4,
    ip_start: "192.0.2.0",
    ip_end: "192.0.2.255",
    continent: "North America",
    country: "US",
    region: "Test region",
    city: "Test city",
    latitude: -1.25,
    longitude: 2.5,
    distance_km: 4.75,
    matching_method: "haversine_radius",
    geographic_granularity: "city",
    evidence_limitations: ["Approximate dataset coordinates", "Not verified device location"],
    result_label: "CANDIDATE_GEOGRAPHIC_ASSOCIATION",
    ...overrides,
  };
}

function result(overrides = {}) {
  return {
    search_id: "search-123",
    latitude: -1,
    longitude: 2,
    search_radius_km: 5,
    dataset_name: "Synthetic DB",
    dataset_release_identifier: "test-release",
    geographic_accuracy_verified: false,
    candidates_truncated: false,
    total_candidate_count: 1,
    returned_candidate_count: 1,
    candidates: {
      ipv4: [candidate()],
      ipv6: [],
    },
    ...overrides,
  };
}

function parseCsv(csv) {
  const input = csv.replace(/^\uFEFF/, "");
  const rows = [];
  let row = [];
  let field = "";
  let quoted = false;

  for (let index = 0; index < input.length; index += 1) {
    const character = input[index];
    if (quoted) {
      if (character === '"' && input[index + 1] === '"') {
        field += '"';
        index += 1;
      } else if (character === '"') {
        quoted = false;
      } else {
        field += character;
      }
    } else if (character === '"') {
      quoted = true;
    } else if (character === ",") {
      row.push(field);
      field = "";
    } else if (character === "\r" && input[index + 1] === "\n") {
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
      index += 1;
    } else {
      field += character;
    }
  }

  if (field !== "" || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  return rows;
}

test("exports stable metadata columns and both retained address families", () => {
  const ipv6 = candidate({
    address_family: 6,
    ip_start: "2001:db8::",
    ip_end: "2001:db8::ff",
  });
  const csv = buildCsv(result({
    candidates: { ipv4: [candidate()], ipv6: [ipv6] },
    total_candidate_count: 2,
    returned_candidate_count: 2,
  }));
  const rows = parseCsv(csv);

  assert.deepEqual(rows[0], headers);
  assert.equal(rows.length, 3);
  assert.equal(rows[1][column("address_family")], "4");
  assert.equal(rows[1][column("ip_start")], "192.0.2.0");
  assert.equal(rows[2][column("address_family")], "6");
  assert.equal(rows[2][column("ip_start")], "2001:db8::");
  assert.equal(rows[1][column("search_id")], "search-123");
  assert.equal(rows[1][column("geographic_accuracy_verified")], "false");
  assert.deepEqual(
    JSON.parse(rows[1][column("evidence_limitations")]),
    ["Approximate dataset coordinates", "Not verified device location"],
  );
});

test("exports every retained candidate, independent of visible pagination", () => {
  const retained = Array.from({ length: 57 }, (_, index) =>
    candidate({ ip_start: `192.0.2.${index}` }),
  );
  const csv = buildCsv(result({
    candidates: { ipv4: retained, ipv6: [] },
    total_candidate_count: 57,
    returned_candidate_count: 57,
  }));

  const rows = parseCsv(csv);
  assert.equal(rows.length, 58);
  assert.equal(rows[57][column("ip_start")], "192.0.2.56");
});

test("escapes commas, quotes, and embedded newlines while preserving UTF-8", () => {
  const csv = buildCsv(result({
    dataset_name: "Research, DB",
    candidates: {
      ipv4: [candidate({
        country: "US, test",
        region: 'North "Quarter"\nAnnex',
        city: "München\r\nDistrict",
      })],
      ipv6: [],
    },
  }));
  const rows = parseCsv(csv);
  const bytes = Buffer.from(csv, "utf8");

  assert.equal(rows[0][column("dataset_name")], "dataset_name");
  assert.equal(rows[1][column("dataset_name")], "Research, DB");
  assert.equal(rows[1][column("country")], "US, test");
  assert.equal(rows[1][column("region")], 'North "Quarter"\nAnnex');
  assert.equal(rows[1][column("city")], "München\r\nDistrict");
  assert.deepEqual([...bytes.subarray(0, 3)], [0xef, 0xbb, 0xbf]);
  assert.equal(bytes.toString("utf8").includes("München"), true);
});

test("neutralizes formula-leading untrusted text without changing IPs or numbers", () => {
  const dangerous = ["=1+1", "+SUM(A1:A2)", "-formula", "@cmd", " \t=2+2", "\u0001@evil"];
  const candidates = dangerous.map((city) => candidate({ city }));
  const rows = parseCsv(buildCsv(result({ candidates: { ipv4: candidates, ipv6: [] } })));

  for (const [index, value] of dangerous.entries()) {
    assert.equal(rows[index + 1][column("city")], `'${value}`);
    assert.equal(rows[index + 1][column("ip_start")], "192.0.2.0");
    assert.equal(rows[index + 1][column("latitude")], "-1.25");
    assert.equal(rows[index + 1][column("longitude")], "2.5");
  }
});

test("leaves cells blank when optional candidate fields are absent", () => {
  const rows = parseCsv(buildCsv(result({
    candidates: { ipv4: [{ ip_start: "192.0.2.1" }], ipv6: [] },
  })));

  assert.equal(rows[1][column("ip_start")], "192.0.2.1");
  assert.equal(rows[1][column("ip_end")], "");
  assert.equal(rows[1][column("continent")], "");
  assert.equal(rows[1][column("city")], "");
  assert.equal(rows[1][column("evidence_limitations")], "");
  assert.equal(rows[1][column("result_label")], "");
});

test("repeats truncation and total metadata on each exported candidate", () => {
  const csv = buildCsv(result({
    candidates_truncated: true,
    total_candidate_count: 8,
    returned_candidate_count: 2,
    candidates: { ipv4: [candidate()], ipv6: [candidate({ address_family: 6 })] },
  }));
  const rows = parseCsv(csv);

  assert.equal(rows[1][column("candidates_truncated")], "true");
  assert.equal(rows[1][column("total_candidate_count")], "8");
  assert.equal(rows[1][column("returned_candidate_count")], "2");
  assert.equal(rows[2][column("candidates_truncated")], "true");
  assert.equal(rows[2][column("result_label")], "CANDIDATE_GEOGRAPHIC_ASSOCIATION");
});

test("creates a safe descriptive filename with a timestamp fallback", () => {
  assert.equal(
    createFilename({ search_id: "search/unsafe id" }),
    "geographic-discovery-search-unsafe-id.csv",
  );
  assert.equal(
    createFilename({}, new Date("2026-12-15T12:30:45.123Z")),
    "geographic-discovery-2026-12-15T12-30-45-123Z.csv",
  );
});
