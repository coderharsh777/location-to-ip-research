"use strict";

const CandidateManagement = (() => {
  function flattenCandidates(result, classifications = []) {
    const entries = [];
    let recordIndex = 0;
    for (const family of ["ipv4", "ipv6"]) {
      const candidates = Array.isArray(result?.candidates?.[family])
        ? result.candidates[family]
        : [];
      candidates.forEach((candidate, familyIndex) => {
        entries.push({
          id: `${family}:${familyIndex}`,
          family,
          familyIndex,
          recordIndex,
          candidate,
          classification: classifications[recordIndex] || null,
        });
        recordIndex += 1;
      });
    }
    return entries;
  }

  function filterCandidates(entries, filters = {}) {
    return entries.filter((entry) => {
      if (filters.family && filters.family !== "all" && entry.family !== filters.family) {
        return false;
      }
      if (filters.country) {
        const country = String(entry.candidate?.country || "");
        if (filters.country === "__unknown__" ? country !== "" : country !== filters.country) {
          return false;
        }
      }
      if (filters.classification && filters.classification !== "all") {
        const classification = entry.classification?.classification || "unclassified";
        if (classification !== filters.classification) {
          return false;
        }
      }
      return true;
    });
  }

  function toggleSelection(selectedIds, id, selected) {
    const next = new Set(selectedIds);
    if (selected) {
      next.add(id);
    } else {
      next.delete(id);
    }
    return next;
  }

  function countSelected(entries, selectedIds) {
    const counts = { total: 0, ipv4: 0, ipv6: 0 };
    for (const entry of entries) {
      if (!selectedIds.has(entry.id)) {
        continue;
      }
      counts.total += 1;
      counts[entry.family] += 1;
    }
    return counts;
  }

  return Object.freeze({
    flattenCandidates,
    filterCandidates,
    toggleSelection,
    countSelected,
  });
})();

if (typeof module === "object" && module.exports) {
  module.exports = CandidateManagement;
}
globalThis.CandidateManagement = CandidateManagement;
