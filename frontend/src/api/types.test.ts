import { describe, expect, it } from "vitest";
import {
  SCHEMA_VERSION,
  type AmbiguityTestResponse,
  type ErrorEnvelope,
} from "./types";

describe("shared TypeScript API contracts", () => {
  it("matches schema version and validates canonical error and ambiguity shapes", () => {
    expect(SCHEMA_VERSION).toBe("1.0.0");

    const errorPayload: ErrorEnvelope = {
      request_id: "req_stale_001",
      schema_version: SCHEMA_VERSION,
      error: {
        code: "STALE_REVISION",
        message: "Expected revision rev_001 is stale.",
        details: { expected_revision_id: "rev_001" },
      },
    };
    expect(errorPayload.error.code).toBe("STALE_REVISION");

    const ambiguity: AmbiguityTestResponse = {
      meta: {
        request_id: "req_amb_001",
        schema_version: SCHEMA_VERSION,
        is_synthetic: true,
        synthetic_label: "Synthetic data",
      },
      business_id: "biz_meera",
      revision_id: "rev_001",
      receipt_id: "RCPT-77",
      status: "WORKS_IN_ALL",
      is_hypothetical_override: false,
      states: [
        {
          state_id: "S1",
          label: "RCPT-77 settles INV-101; INV-102 remains open",
          allocations: [
            {
              receipt_id: "RCPT-77",
              invoice_id: "INV-101",
              amount_paise: 5_000_000,
              is_unapplied_or_advance: false,
            },
          ],
          open_residuals_paise: { "INV-101": 0, "INV-102": 5_000_000 },
          exclusion_evidence_ids: ["EV-REMIT-TYPE-77"],
        },
      ],
      information_sets: [],
      evaluations: [],
      cells: [],
      recommended_option_id: "OPT-EXTEND",
      decisive_evidence: [],
      cap_hit: null,
      policy_version: "decisions_v1",
    };
    expect(ambiguity.recommended_option_id).toBe("OPT-EXTEND");
  });
});
