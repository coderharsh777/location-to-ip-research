"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");

const {
  buildCsv,
  buildCameraCsv,
  buildCandidateRangesCsv,
  createFilename,
  createCameraFilename,
  createCandidateRangesFilename,
} = require("../../web/frontend/csv-export.js");
const CandidateManagement = require("../../web/frontend/candidate-management.js");

const headers = [
  "search_id",
  "report_generated_at_utc",
  "search_latitude",
  "search_longitude",
  "search_radius_km",
  "dataset_name",
  "dataset_release_identifier",
  "source_path",
  "source_url",
  "source_sha256",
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
  "confidence",
  "confidence_basis",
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
    source_provenance: {
      source_path: "data/dbip-city-lite-2026-10.csv",
      source_url: "https://db-ip.com",
      sha256: "abc123",
    },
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
  }), new Date("2026-12-18T04:30:00.000Z"));
  const rows = parseCsv(csv);

  assert.deepEqual(rows[0], headers);
  assert.equal(rows.length, 3);
  assert.equal(rows[1][column("address_family")], "4");
  assert.equal(rows[1][column("ip_start")], "192.0.2.0");
  assert.equal(rows[2][column("address_family")], "6");
  assert.equal(rows[2][column("ip_start")], "2001:db8::");
  assert.equal(rows[1][column("search_id")], "search-123");
  assert.equal(rows[1][column("report_generated_at_utc")], "2026-12-18T04:30:00.000Z");
  assert.equal(rows[1][column("source_path")], "data/dbip-city-lite-2026-10.csv");
  assert.equal(rows[1][column("source_url")], "https://db-ip.com");
  assert.equal(rows[1][column("source_sha256")], "abc123");
  assert.equal(rows[1][column("geographic_accuracy_verified")], "false");
  assert.equal(rows[1][column("confidence")], "not_assessed");
  assert.match(rows[1][column("confidence_basis")], /not quantified/);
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

test("filters candidate ranges by country, family, and classification", () => {
  const resultValue = result({
    candidates: {
      ipv4: [
        candidate({ country: "US", ip_start: "10.0.0.0", ip_end: "10.255.255.255" }),
        candidate({ country: "PK", ip_start: "192.0.2.0", ip_end: "192.0.2.255" }),
      ],
      ipv6: [
        candidate({
          address_family: 6,
          country: "US",
          ip_start: "2001:db8::",
          ip_end: "2001:db8::ffff",
        }),
      ],
    },
  });
  const classifications = [
    { classification: "private" },
    { classification: "mixed" },
    { classification: "special_purpose" },
  ];
  const entries = CandidateManagement.flattenCandidates(resultValue, classifications);
  const filtered = CandidateManagement.filterCandidates(entries, {
    country: "US",
    family: "ipv6",
    classification: "special_purpose",
  });

  assert.equal(entries.length, 3);
  assert.equal(filtered.length, 1);
  assert.equal(filtered[0].candidate.ip_start, "2001:db8::");
});

test("selection and deselection retain separate family counts", () => {
  const entries = CandidateManagement.flattenCandidates(result({
    candidates: {
      ipv4: [candidate()],
      ipv6: [candidate({ address_family: 6, ip_start: "2001:db8::", ip_end: "2001:db8::ffff" })],
    },
  }));
  let selected = CandidateManagement.toggleSelection(new Set(), entries[0].id, true);
  selected = CandidateManagement.toggleSelection(selected, entries[1].id, true);
  assert.deepEqual(CandidateManagement.countSelected(entries, selected), {
    total: 2,
    ipv4: 1,
    ipv6: 1,
  });
  selected = CandidateManagement.toggleSelection(selected, entries[0].id, false);
  assert.deepEqual(CandidateManagement.countSelected(entries, selected), {
    total: 1,
    ipv4: 0,
    ipv6: 1,
  });
});

test("candidate CSV preserves large ranges and exports selected rows only", () => {
  const resultValue = result({
    candidates: {
      ipv4: [
        candidate({
          ip_start: "10.0.0.0",
          ip_end: "10.255.255.255",
          country: "US",
        }),
      ],
      ipv6: [
        candidate({
          address_family: 6,
          ip_start: "2001:db8::",
          ip_end: "2001:db8::ffff",
          country: "US",
        }),
      ],
    },
  });
  const entries = CandidateManagement.flattenCandidates(resultValue, [
    { classification: "private", categories: ["private"], authorization_to_scan: "not_assessed" },
    { classification: "special_purpose", categories: ["special_purpose"], authorization_to_scan: "not_assessed" },
  ]);
  const selectedIds = new Set([entries[0].id]);
  const selectedEntries = entries.filter((entry) => selectedIds.has(entry.id));
  const csv = buildCandidateRangesCsv(
    resultValue,
    selectedEntries,
    new Date("2026-12-18T04:30:00.000Z"),
  );
  const rows = parseCsv(csv);
  const headers = rows[0];

  assert.equal(rows.length, 2);
  assert.equal(rows[1][headers.indexOf("ip_start")], "10.0.0.0");
  assert.equal(rows[1][headers.indexOf("ip_end")], "10.255.255.255");
  assert.equal(rows[1][headers.indexOf("ip_version")], "4");
  assert.equal(rows[1][headers.indexOf("record_count")], "1");
  assert.equal(rows[1][headers.indexOf("classification")], "private");
  assert.equal(rows[1][headers.indexOf("authorization_to_scan")], "not_assessed");
  assert.equal(
    rows[1][headers.indexOf("report_generated_at_utc")],
    "2026-12-18T04:30:00.000Z",
  );
  assert.match(rows[1][headers.indexOf("geographic_limitations")], /Approximate IP geographic association/);
  assert.equal(
    createCandidateRangesFilename(
      { search_id: "search/unsafe" },
      new Date("2026-12-18T04:30:00.000Z"),
    ),
    "geographic-ip-candidates-search-unsafe.csv",
  );
});

test("candidate CSV escapes geographic text and neutralizes formula-leading fields", () => {
  const candidateRecord = candidate({
    ip_start: "192.0.2.0",
    ip_end: "192.0.2.255",
    region: 'North "Quarter"\nAnnex',
    city: "=HYPERLINK(\"https://example.invalid\")",
  });
  const entry = {
    family: "ipv4",
    candidate: candidateRecord,
    classification: {
      classification: "global",
      categories: ["global"],
      authorization_to_scan: "not_assessed",
      limitations: ["Global routability does not authorize scanning."],
    },
  };
  const rows = parseCsv(buildCandidateRangesCsv(
    result(),
    [entry],
    new Date("2026-12-18T04:30:00.000Z"),
  ));
  const headers = rows[0];

  assert.equal(rows[1][headers.indexOf("region")], 'North "Quarter"\nAnnex');
  assert.equal(
    rows[1][headers.indexOf("city")],
    "'=HYPERLINK(\"https://example.invalid\")",
  );
  assert.match(rows[1][headers.indexOf("security_limitations")], /does not authorize scanning/);
});

test("candidate CSV preserves mixed-range uncertainty and unassessed authorization", () => {
  const entry = {
    family: "ipv4",
    candidate: candidate({ ip_start: "192.0.1.255", ip_end: "192.0.2.1" }),
    classification: {
      classification: "mixed",
      categories: ["global", "special_purpose"],
      globally_routable: null,
      authorization_to_scan: "not_assessed",
      registry_version: "IANA snapshot",
      limitations: ["Global routability does not authorize scanning."],
      special_purpose_overlaps: [{ network: "192.0.2.0/24", name: "Documentation" }],
    },
  };
  const rows = parseCsv(buildCandidateRangesCsv(result(), [entry]));
  const headers = rows[0];

  assert.equal(rows[1][headers.indexOf("classification")], "mixed");
  assert.equal(rows[1][headers.indexOf("globally_routable")], "uncertain");
  assert.equal(rows[1][headers.indexOf("authorization_to_scan")], "not_assessed");
  assert.equal(rows[1][headers.indexOf("classification_registry_version")], "IANA snapshot");
  assert.match(rows[1][headers.indexOf("special_purpose_overlaps")], /192.0.2.0\/24/);
});

test("exports camera classification, IP classification, association, source, confidence, and limitations", () => {
  const rows = parseCsv(buildCameraCsv({
    target: "192.0.2.10",
    camera_identifications: [{
      ip_address: "192.0.2.10",
      result_label: "potential_camera",
      potential_manufacturer: "Hikvision",
      possible_model: "DS-2CD2043G2-I",
      detected_services: [{ port: 554, service: "rtsp" }],
      confidence: "high",
      confidence_reasons: ["RTSP service banner"],
      evidence_source: "Authorized Nmap service metadata",
      scan_timestamp: "2026-12-18T04:30:00+00:00",
      ip_classification: {
        classification: "mixed",
        categories: ["global", "private"],
        globally_routable: null,
        authorization_to_scan: "not_assessed",
        registry_version: "test-registry",
        special_purpose_overlaps: [{ network: "192.0.2.0/24", name: "documentation" }],
        limitations: ["Classification is not authorization."],
      },
      geographic_association: {
        source: "DB-IP",
        status: "resolved",
        ip_start: "192.0.2.0",
        ip_end: "192.0.2.255",
        country: "US",
        region: "Test region",
        city: "Test city",
        latitude: 1.25,
        longitude: 2.5,
        coordinate_interpretation: "Approximate IP geographic association.",
        geographic_accuracy_verified: false,
      },
      camera_location: {
        status: "not_established",
        latitude: null,
        longitude: null,
        interpretation: "Physical location is not established.",
      },
      limitations: ["Potential identification only."],
    }],
  }));
  const index = (name) => rows[0].indexOf(name);

  assert.equal(rows.length, 2);
  assert.equal(rows[1][index("camera_classification")], "potential_camera");
  assert.equal(rows[1][index("ip_classification")], "mixed");
  assert.equal(rows[1][index("authorization_to_scan")], "not_assessed");
  assert.equal(rows[1][index("geographic_association_source")], "DB-IP");
  assert.equal(rows[1][index("geographic_city")], "Test city");
  assert.equal(rows[1][index("camera_location_status")], "not_established");
  assert.equal(rows[1][index("evidence_source")], "Authorized Nmap service metadata");
  assert.equal(rows[1][index("scan_timestamp")], "2026-12-18T04:30:00+00:00");
  assert.deepEqual(JSON.parse(rows[1][index("limitations")]), ["Potential identification only."]);
  assert.deepEqual(
    JSON.parse(rows[1][index("ip_classification_special_purpose_overlaps")]),
    [{ network: "192.0.2.0/24", name: "documentation" }],
  );
});

test("camera CSV neutralizes formula-leading metadata and creates a safe filename", () => {
  const rows = parseCsv(buildCameraCsv({
    target: "2001:db8::1",
    camera_identifications: [{
      ip_address: "2001:db8::1",
      result_label: "potential_camera",
      possible_model: "=HYPERLINK(\"bad\")",
      geographic_association: { city: "+SUM(A1:A2)" },
    }],
  }));

  assert.equal(rows[1][rows[0].indexOf("possible_model")], `'=HYPERLINK("bad")`);
  assert.equal(rows[1][rows[0].indexOf("geographic_city")], "'+SUM(A1:A2)");
  assert.equal(
    createCameraFilename({ target: "2001:db8::1" }),
    "camera-identification-2001-db8-1.csv",
  );
});
